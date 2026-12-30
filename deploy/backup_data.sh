#!/usr/bin/env bash
# AIFriends 线上全量容灾热备份脚本（建议每日通过 cron 自动执行）
#
# 说明：
#   1. 对 db.sqlite3 与 checkpoints.sqlite3 使用 SQLite 在线 .backup() 拍一致性快照，
#      可在不停服、不断开 WAL 日志的前提下安全备份。
#   2. 同步归档三套 LanceDB（知识库 / 海量记忆池 / 安全向量库）、media/ 上传媒体与 .env。
#   3. 默认保留最近 RETENTION_DAYS（14）份归档，可选通过 BACKUP_SYNC_CMD 推送至 OSS/COS。
#
# 用法：
#   sudo bash /opt/aifriends/deploy/backup_data.sh
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/aifriends}"
BACKUP_ROOT="${BACKUP_ROOT:-/opt/aifriends_backups/daily}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
PYTHON="${PYTHON:-$APP_DIR/.venv/bin/python}"

TS="$(date +%Y%m%d_%H%M%S)"
STAGE_DIR="$(mktemp -d "/tmp/aifriends_backup_${TS}_XXXX")"
OUT_FILE="$BACKUP_ROOT/aifriends_data_${TS}.tar.gz"

cleanup() {
  rm -rf "$STAGE_DIR"
}
trap cleanup EXIT

mkdir -p "$BACKUP_ROOT"

# 1. 在线热备份关系型数据库（若配置 PostgreSQL 则执行 pg_dump，保留 SQLite 在线快照兼容）
"$PYTHON" - "$APP_DIR/.env" <<'PY' | while IFS=$'\t' read -r kind dsn; do
import os, sys
from pathlib import Path

env_path = Path(sys.argv[1])
file_vals = {}
if env_path.exists():
    try:
        from dotenv import dotenv_values
        file_vals = {k: str(v) for k, v in dotenv_values(env_path).items() if v is not None}
    except ImportError:
        for line in env_path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                file_vals[k.strip()] = v.strip().strip('"').strip("'")

def pick(name: str) -> str:
    val = os.getenv(name)
    if val is None or not val.strip():
        val = file_vals.get(name, '')
    return str(val or '').strip()

db_url = pick('DATABASE_URL')
ckpt_url = pick('CHECKPOINT_DATABASE_URL')
if ckpt_url.lower() == 'sqlite':
    ckpt_url = ''
elif not ckpt_url and db_url.lower().startswith(('postgres://', 'postgresql://')):
    ckpt_url = db_url

emitted = set()
for label, candidate in (('main', db_url), ('checkpoints', ckpt_url)):
    if candidate.lower().startswith(('postgres://', 'postgresql://')) and candidate not in emitted:
        emitted.add(candidate)
        print(f'{label}\t{candidate}')
PY
  [[ -n "$dsn" ]] || continue
  mkdir -p "$STAGE_DIR/postgres"
  if command -v pg_dump >/dev/null 2>&1; then
    pg_dump "$dsn" --format=custom --no-owner --no-privileges -f "$STAGE_DIR/postgres/${kind}.dump"
    echo "[backup] PostgreSQL 热备份完成：${kind}.dump"
  else
    echo "[backup] 警告：未安装 pg_dump，跳过 PostgreSQL 备份（${kind}）" >&2
  fi
done

"$PYTHON" - "$APP_DIR/backend" "$STAGE_DIR" <<'PY'
import sqlite3
import sys
from pathlib import Path

backend_dir = Path(sys.argv[1])
stage_dir = Path(sys.argv[2])

for name in ('db.sqlite3', 'checkpoints.sqlite3'):
    src = backend_dir / name
    if not src.exists():
        continue
    dst = stage_dir / name
    with sqlite3.connect(str(src), timeout=30.0) as src_conn:
        with sqlite3.connect(str(dst)) as dst_conn:
            src_conn.backup(dst_conn)
    print(f'[backup] sqlite 热快照完成：{name}')
PY

# 2. 复制三套 LanceDB、媒体目录与运行环境配置
copy_if_exists() {
  local rel="$1"
  local full="$APP_DIR/$rel"
  if [[ -e "$full" ]]; then
    local parent_rel
    parent_rel="$(dirname "$rel")"
    mkdir -p "$STAGE_DIR/$parent_rel"
    cp -a "$full" "$STAGE_DIR/$rel"
  fi
}

copy_if_exists ".env"
copy_if_exists "backend/media"
copy_if_exists "backend/web/documents/lancedb_storage"
copy_if_exists "backend/memory_lancedb"
copy_if_exists "backend/safety_lancedb"
copy_if_exists "qqbot/.qqbot_state.json"

tar -czf "$OUT_FILE" -C "$STAGE_DIR" .
chmod 600 "$OUT_FILE"
echo "[backup] 归档完成：$OUT_FILE ($(du -h "$OUT_FILE" | cut -f1))"

# 3. 清理过期归档，避免撑满系统盘
find "$BACKUP_ROOT" -maxdepth 1 -type f -name 'aifriends_data_*.tar.gz' -mtime +"$RETENTION_DAYS" -delete

# 4. 可选异地同步（优先读取环境变量或 .env 中的 BACKUP_SYNC_CMD；否则检查 S3 兼容对象存储参数）
SYNC_MODE="$("$PYTHON" - "$APP_DIR/.env" <<'PY'
import os, sys
from pathlib import Path

env_path = Path(sys.argv[1])
file_vals = {}
if env_path.exists():
    try:
        from dotenv import dotenv_values
        file_vals = {k: str(v) for k, v in dotenv_values(env_path).items() if v is not None}
    except ImportError:
        for line in env_path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                file_vals[k.strip()] = v.strip().strip('"').strip("'")

def pick(name: str) -> str:
    val = os.getenv(name)
    if val is None or not val.strip():
        val = file_vals.get(name, '')
    return str(val or '').strip()

cmd = pick('BACKUP_SYNC_CMD')
if cmd:
    print(f'CMD:{cmd}')
elif all(pick(k) for k in ('BACKUP_S3_ENDPOINT', 'BACKUP_S3_BUCKET', 'BACKUP_S3_ACCESS_KEY', 'BACKUP_S3_SECRET_KEY')):
    print('S3')
else:
    print('NONE')
PY
)"

case "$SYNC_MODE" in
  CMD:*)
    CMD_STR="${SYNC_MODE#CMD:}"
    echo "[backup] 执行自定义异地同步命令..."
    sh -c "$CMD_STR \"\$1\"" _ "$OUT_FILE"
    ;;
  S3)
    echo "[backup] 执行 S3 兼容对象存储异地同步..."
    "$PYTHON" "$APP_DIR/deploy/sync_backup_s3.py" "$OUT_FILE"
    ;;
  *)
    echo "[backup] 未配置 BACKUP_SYNC_CMD 或 BACKUP_S3_*，仅保留本地归档"
    ;;
esac
