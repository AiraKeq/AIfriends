#!/usr/bin/env python3
"""通用 S3 协议对象存储异地备份上传器（零额外 SDK 依赖）。

兼容腾讯云 COS、阿里云 OSS（S3 兼容域名）、Cloudflare R2 与 MinIO：
通过标准 AWS Signature V4 对归档文件流式执行 HTTPS PUT 上传。

用法：
  python deploy/sync_backup_s3.py /opt/aifriends_backups/daily/aifriends_data_xxx.tar.gz
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import os
from pathlib import Path
import sys
import time
from urllib.parse import quote, urlparse

import requests


def _read_dotenv(env_path: Path) -> dict[str, str]:
    if not env_path.exists():
        return {}
    try:
        from dotenv import dotenv_values
        return {k: str(v) for k, v in dotenv_values(env_path).items() if v is not None}
    except ImportError:
        parsed: dict[str, str] = {}
        for raw_line in env_path.read_text(encoding='utf-8').splitlines():
            line = raw_line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, val = line.split('=', 1)
            parsed[key.strip()] = val.strip().strip('"').strip("'")
        return parsed


def load_s3_config(env_file: Path | str | None = None) -> dict[str, str]:
    """读取环境变量及 .env 中的对象存储配置（真实环境变量优先）。"""
    path = Path(env_file) if env_file is not None else (Path(__file__).resolve().parent.parent / '.env')
    file_vals = _read_dotenv(path)

    def _get(name: str, default: str = '') -> str:
        val = os.getenv(name)
        if val is None or not val.strip():
            val = file_vals.get(name, default)
        return str(val or default).strip()

    return {
        'endpoint': _get('BACKUP_S3_ENDPOINT'),
        'region': _get('BACKUP_S3_REGION', 'ap-guangzhou') or 'ap-guangzhou',
        'bucket': _get('BACKUP_S3_BUCKET'),
        'access_key': _get('BACKUP_S3_ACCESS_KEY'),
        'secret_key': _get('BACKUP_S3_SECRET_KEY'),
        'prefix': _get('BACKUP_S3_PREFIX', 'aifriends-backups/'),
        'addressing_style': _get('BACKUP_S3_ADDRESSING_STYLE', 'virtual').lower() or 'virtual',
    }


def _file_sha256_hex(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open('rb') as fp:
        while chunk := fp.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _sign_hmac(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()


def build_signed_put_request(
    file_path: Path | str,
    cfg: dict[str, str],
    *,
    payload_sha256: str | None = None,
    now_utc: datetime | None = None,
) -> tuple[str, dict[str, str]]:
    """构造带 AWS4-HMAC-SHA256 签名的 PUT 请求 URL 与请求头。"""
    file_path = Path(file_path)
    endpoint = cfg['endpoint'].rstrip('/')
    bucket = cfg['bucket'].strip('/')
    region = cfg['region']
    access_key = cfg['access_key']
    secret_key = cfg['secret_key']
    prefix = cfg.get('prefix', '').strip('/')
    style = cfg.get('addressing_style', 'virtual')

    parsed = urlparse(endpoint)
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        raise ValueError(f'无效的 BACKUP_S3_ENDPOINT：{endpoint}')

    key_name = f'{prefix}/{file_path.name}' if prefix else file_path.name
    quoted_key = quote(key_name, safe='/~-._')
    base_path = parsed.path.rstrip('/')

    if style == 'path':
        host = parsed.netloc
        canonical_uri = f'{base_path}/{quote(bucket, safe="~-._")}/{quoted_key}'
    else:
        host = parsed.netloc if parsed.netloc.startswith(f'{bucket}.') else f'{bucket}.{parsed.netloc}'
        canonical_uri = f'{base_path}/{quoted_key}'
    if not canonical_uri.startswith('/'):
        canonical_uri = '/' + canonical_uri

    url = f'{parsed.scheme}://{host}{canonical_uri}'
    dt = now_utc or datetime.now(timezone.utc)
    amz_date = dt.strftime('%Y%m%dT%H%M%SZ')
    date_stamp = dt.strftime('%Y%m%d')
    digest = payload_sha256 or _file_sha256_hex(file_path)

    canonical_headers = (
        f'host:{host}\n'
        f'x-amz-content-sha256:{digest}\n'
        f'x-amz-date:{amz_date}\n'
    )
    signed_headers = 'host;x-amz-content-sha256;x-amz-date'
    canonical_request = (
        f'PUT\n'
        f'{canonical_uri}\n'
        f'\n'
        f'{canonical_headers}\n'
        f'{signed_headers}\n'
        f'{digest}'
    )

    credential_scope = f'{date_stamp}/{region}/s3/aws4_request'
    string_to_sign = (
        f'AWS4-HMAC-SHA256\n'
        f'{amz_date}\n'
        f'{credential_scope}\n'
        f'{hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()}'
    )

    k_date = _sign_hmac(('AWS4' + secret_key).encode('utf-8'), date_stamp)
    k_region = _sign_hmac(k_date, region)
    k_service = _sign_hmac(k_region, 's3')
    k_signing = _sign_hmac(k_service, 'aws4_request')
    signature = hmac.new(k_signing, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()

    headers = {
        'Host': host,
        'x-amz-date': amz_date,
        'x-amz-content-sha256': digest,
        'Authorization': (
            f'AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, '
            f'SignedHeaders={signed_headers}, Signature={signature}'
        ),
        'Content-Type': 'application/gzip',
        'Content-Length': str(file_path.stat().st_size),
    }
    return url, headers


def upload_backup_file(file_path: Path | str, cfg: dict[str, str], *, max_attempts: int = 3) -> str:
    """流式上传本地备份压缩包至对象存储，失败自动指数退避重试。"""
    file_path = Path(file_path)
    required = ('endpoint', 'bucket', 'access_key', 'secret_key')
    missing = [name for name in required if not cfg.get(name)]
    if missing:
        raise RuntimeError(f'缺少对象存储备份配置：{", ".join(missing)}')
    if not file_path.is_file():
        raise FileNotFoundError(f'备份文件不存在：{file_path}')

    digest = _file_sha256_hex(file_path)
    last_err: Exception | None = None
    for attempt in range(1, max(1, max_attempts) + 1):
        url, headers = build_signed_put_request(file_path, cfg, payload_sha256=digest)
        try:
            with file_path.open('rb') as fp:
                resp = requests.put(url, headers=headers, data=fp, timeout=(15, 300))
            if 200 <= resp.status_code < 300:
                return url
            err_body = (resp.text or '')[:300].strip()
            last_err = RuntimeError(f'HTTP {resp.status_code}: {err_body}')
            if 400 <= resp.status_code < 500:
                break
        except requests.RequestException as exc:
            last_err = exc
        if attempt < max_attempts:
            time.sleep(2 * attempt)
    raise RuntimeError(f'异地备份上传失败：{last_err}')


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print('用法: sync_backup_s3.py <archive_path>', file=sys.stderr)
        return 2
    target = Path(args[0]).resolve()
    cfg = load_s3_config()
    url = upload_backup_file(target, cfg)
    print(f'[backup] 异地同步完成：{url}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
