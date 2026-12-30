#!/usr/bin/env bash
# AIFriends 线上发布脚本（在服务器上以 root 执行）
#
# 用法：
#   sudo bash /opt/aifriends/deploy/deploy.sh <bundle.tar.gz> <version> [选项]
#
# 选项：
#   --with-tests   解包后跑完整后端测试（约 1 分钟）
#   --seed-demo    更新官方演示角色与示例知识库（seed_demo_data，幂等）
#   --backfill     给缺少 persona_spec 的角色补全结构化人设（调用模型，耗时）
#
# bundle 由本地打包：backend/backend、backend/web、构建好的 backend/static/frontend、
# deploy/、docs/、.github/ 等源码与配置，具体命令见 deploy/DEPLOY_UBUNTU24.md
# 的「发布与回滚」一节（注意 .github 要带上，守门脚本会核对 CI 测试清单）。
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/aifriends}"
BACKUP_ROOT="${BACKUP_ROOT:-/opt/aifriends_backups}"
PYTHON="${PYTHON:-$APP_DIR/.venv/bin/python}"
SERVICES=("aifriends-backend" "aifriends-qqbot")
TEST_MODULES=(
  web.tests web.test_chat_reliability web.test_chat_cancellation
  web.test_knowledge_publication web.test_gap_closure web.test_demo_and_trace
  web.test_persona_prompt web.test_voice_emotion web.test_repo_guardrails
  web.test_health web.test_native_knowledge_publication web.test_mcp_server
  web.test_web_search web.test_redis_integration web.test_postgres_integration
  web.documents.utils.test_grounding web.documents.utils.test_generation_eval
  web.documents.utils.test_replay_generation
)

usage() {
  sed -n '2,14p' "$0"
  exit 2
}

[[ $# -ge 2 ]] || usage
BUNDLE="$1"
VERSION="$2"
shift 2

WITH_TESTS=0
SEED_DEMO=0
BACKFILL=0
for arg in "$@"; do
  case "$arg" in
    --with-tests) WITH_TESTS=1 ;;
    --seed-demo) SEED_DEMO=1 ;;
    --backfill) BACKFILL=1 ;;
    *) echo "未知选项：$arg"; usage ;;
  esac
done

[[ -f "$BUNDLE" ]] || { echo "找不到 bundle：$BUNDLE"; exit 1; }
[[ "$(id -u)" -eq 0 ]] || { echo "请用 root / sudo 执行"; exit 1; }
tar -tzf "$BUNDLE" >/dev/null 2>&1 || { echo "bundle 不是有效的 tar.gz：$BUNDLE"; exit 1; }

TS="$(date +%Y%m%d_%H%M%S)"
BK="$BACKUP_ROOT/$TS"

rollback_hint() {
  local code=$?
  echo
  echo "!! 发布中断（exit $code）。回滚命令："
  echo "   tar -xzf $BK/before.tar.gz -C $APP_DIR && systemctl restart ${SERVICES[*]}"
}
trap rollback_hint ERR

echo "== 备份 -> $BK =="
mkdir -p "$BK/snap_stage/backend"
cd "$APP_DIR"
# 使用 SQLite 在线 .backup() 与可选 pg_dump 备份发布前状态，确保可完整回滚
PG_DSN="$(grep -E '^DATABASE_URL=' "$APP_DIR/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '[:space:]' || true)"
if [[ "$PG_DSN" == postgres://* || "$PG_DSN" == postgresql://* ]] && command -v pg_dump >/dev/null 2>&1; then
  mkdir -p "$BK/snap_stage/postgres"
  pg_dump "$PG_DSN" --format=custom --no-owner --no-privileges -f "$BK/snap_stage/postgres/main.dump" || true
fi
"$PYTHON" - "$APP_DIR/backend" "$BK/snap_stage/backend" <<'PY' || true
import sqlite3, sys
from pathlib import Path
bdir, bkdir = Path(sys.argv[1]), Path(sys.argv[2])
for name in ('db.sqlite3', 'checkpoints.sqlite3'):
    src = bdir / name
    if src.exists():
        with sqlite3.connect(str(src), timeout=30.0) as sc, sqlite3.connect(str(bkdir / name)) as dc:
            sc.backup(dc)
PY
tar -czf "$BK/before.tar.gz" -C "$APP_DIR" backend/web backend/backend backend/static/frontend .env -C "$BK/snap_stage" . 2>/dev/null || true
rm -rf "$BK/snap_stage"

echo "== 解包 =="
rm -rf backend/static/frontend
tar -xzf "$BUNDLE" -C "$APP_DIR"

ENV_FILE="$APP_DIR/.env"
if grep -q '^APP_VERSION=' "$ENV_FILE"; then
  sed -i "s|^APP_VERSION=.*|APP_VERSION=$VERSION|" "$ENV_FILE"
else
  printf '\nAPP_VERSION=%s\n' "$VERSION" >> "$ENV_FILE"
fi
echo "== 版本：$VERSION =="

cd backend
export PYTHONPATH="$APP_DIR/backend"

echo "== migrate =="
"$PYTHON" manage.py migrate --noinput | tail -3

echo "== 静态守门 =="
"$PYTHON" check_repo_guardrails.py

if [[ "$SEED_DEMO" -eq 1 ]]; then
  echo "== seed_demo_data =="
  "$PYTHON" manage.py seed_demo_data
fi

if [[ "$BACKFILL" -eq 1 ]]; then
  echo "== backfill_persona_specs =="
  "$PYTHON" manage.py backfill_persona_specs
fi

if [[ "$WITH_TESTS" -eq 1 ]]; then
  echo "== 后端测试 =="
  API_THROTTLE_ENABLED=False "$PYTHON" manage.py test "${TEST_MODULES[@]}" --noinput | tail -6
fi

echo "== 重启服务 =="
systemctl restart "${SERVICES[@]}"
sleep 3
systemctl is-active "${SERVICES[@]}"

echo "== 健康检查 =="
PUBLIC_HOST="$(grep -E '^DJANGO_ALLOWED_HOSTS=' "$ENV_FILE" | head -1 | cut -d= -f2- | tr ',' '\n' | head -1 | tr -d '[:space:]')"
HEALTH_OK=0
for _ in $(seq 1 20); do
  BODY="$(curl -fsS -H "Host: ${PUBLIC_HOST:-localhost}" http://127.0.0.1:8000/api/health/ 2>/dev/null || true)"
  if [[ -n "$BODY" ]]; then
    echo "$BODY"
    HEALTH_OK=1
    break
  fi
  sleep 1
done
if [[ "$HEALTH_OK" -ne 1 ]]; then
  echo "健康检查失败：/api/health/ 未在 20 秒内返回 200"
  exit 1
fi

echo "== 发布完成：version=$VERSION 备份=$BK =="
