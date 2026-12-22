#!/usr/bin/env bash
set -euo pipefail

CONF_DIR="/opt/aifriends/deploy/searxng"
SECRET_FILE="/etc/aifriends-searxng.secret"

if [ ! -f "$SECRET_FILE" ]; then
  python3 -c "import secrets; print(secrets.token_hex(32))" > "$SECRET_FILE"
  chmod 600 "$SECRET_FILE"
fi
SEARXNG_SECRET="$(cat "$SECRET_FILE")"

docker rm -f aifriends-searxng >/dev/null 2>&1 || true

docker run -d \
  --name aifriends-searxng \
  --restart=unless-stopped \
  -p 127.0.0.1:8080:8080 \
  --cap-drop=ALL \
  --security-opt=no-new-privileges \
  --memory=512m \
  --cpus=1 \
  --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --tmpfs /var/cache/searxng:rw,noexec,nosuid,size=32m \
  -e "SEARXNG_SECRET=${SEARXNG_SECRET}" \
  -e "SEARXNG_SETTINGS_PATH=/etc/searxng/settings.yml" \
  -v "${CONF_DIR}/settings.yml:/etc/searxng/settings.yml:ro" \
  searxng/searxng:latest

for i in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:8080/healthz" >/dev/null 2>&1 || curl -fsS "http://127.0.0.1:8080/" >/dev/null 2>&1; then
    echo "SearXNG 已在内网 127.0.0.1:8080 就绪"
    ss -tlnp | grep 8080 || true
    exit 0
  fi
  sleep 1
done

echo "SearXNG 启动超时，日志如下：" >&2
docker logs --tail 40 aifriends-searxng >&2 || true
exit 1
