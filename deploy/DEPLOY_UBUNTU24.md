# Ubuntu 24.04（4核4G）部署指南：AIFriends + QQ Bot

## 1. 系统准备与开启 2GB Swap（防峰值 OOM）

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip nginx ffmpeg git docker.io docker-compose-v2
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

同时在腾讯云控制台放行入站端口：轻量应用服务器在「防火墙」，云服务器 CVM 在「安全组」，各添加一条 **TCP 80** 和 **TCP 443**（来源 `0.0.0.0/0`）。不先放行，后面 HTTPS 会一直卡在握手阶段。

## 2. 上传项目并准备环境

将本地项目同步到服务器 `/opt/aifriends`（务必包含 `backend/models/bge-base-zh-v1.5`、`backend/static/frontend`、`backend/media` 及数据库文件（如需保留现有数据））：

```bash
cd /opt/aifriends
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r backend/requirements.txt -r qqbot/requirements.txt
cp .env.example .env
# 编辑 .env：填写 DJANGO_SECRET_KEY、公网 IP/域名、API_KEY、BOT_API_SECRET、ADMIN_QQ_IDS
nano .env
```

执行数据库迁移与静态文件收集：

```bash
cd /opt/aifriends/backend
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py collectstatic --noinput
# 如无管理员账号，创建一个用于登录 /admin/
../.venv/bin/python manage.py createsuperuser
```

## 3. 启动 NapCatQQ 并扫码登录

```bash
cd /opt/aifriends/deploy
sudo docker compose up -d
```

1. 本机通过 SSH 端口转发访问 NapCat WebUI（避免 6099 直接暴露公网）：
   ```bash
   ssh -L 6099:127.0.0.1:6099 root@你的服务器IP
   ```
2. 浏览器打开 `http://127.0.0.1:6099` 扫码登录你的 Bot QQ 号。
3. 在 NapCat 网络配置中启用 **OneBot v11 WebSocket 服务端**，监听端口 `3001`，Token 填 `.env` 里的 `NAPCAT_TOKEN`。

## 4. 启动 AIFriends 后端、Redis、QQ Bot、SearXNG 与 Nginx

如需启用生产级共享缓存、原子限流与重启可恢复任务队列（推荐，不填 `REDIS_URL` 时自动无缝降级为单机内存/文件），安装并限制本机 Redis（仅绑定 `127.0.0.1`、128 MB 上限、`noeviction` 保护持久化任务列表与安全计数器不被静默淘汰）：

```bash
sudo apt install -y redis-server
sudo tee /etc/redis/redis.conf.d/aifriends.conf >/dev/null <<'EOF'
bind 127.0.0.1 ::1
maxmemory 128mb
maxmemory-policy noeviction
appendonly yes
EOF
# 若 /etc/redis/redis.conf 未 include redis.conf.d，可直接将上述配置追加到 /etc/redis/redis.conf 末尾
sudo systemctl enable --now redis-server
redis-cli PING
```

并在 `/opt/aifriends/.env` 配置：

```bash
REDIS_URL=redis://127.0.0.1:6379/0
REDIS_KEY_PREFIX=aifriends
```

如需将 Django 主库（35 张表）与 LangGraph 对话检查点库从本地 SQLite 升级为本机 **PostgreSQL**（推荐，留空 `DATABASE_URL` 时自动无缝降级回 SQLite；在 4 核 4G 上限制 `shared_buffers=128MB`、`max_connections=40` 仅占几十 MB 内存）：

```bash
sudo apt install -y postgresql postgresql-client
sudo -u postgres psql -c "CREATE USER aifriends WITH PASSWORD '换成强随机密码';"
sudo -u postgres psql -c "CREATE DATABASE aifriends OWNER aifriends ENCODING 'UTF8';"
# 仅监听 localhost，按 4C4G 收紧内存参数后重启 postgresql
# 并在 /opt/aifriends/.env 设置：
# DATABASE_URL=postgresql://aifriends:换成强随机密码@127.0.0.1:5432/aifriends
#
# 迁移 Django 表结构与已有 SQLite 历史数据（按需执行）：
# cd /opt/aifriends/backend
# ../.venv/bin/python manage.py migrate --noinput
# ../.venv/bin/python manage.py migrate_checkpoints_to_postgres
```

如需启用内网实时联网搜索（`search_web`），先在本地回环启动轻量 SearXNG 容器（仅监听 `127.0.0.1:8080`，只读根文件系统）：

```bash
sudo bash /opt/aifriends/deploy/searxng/start_searxng.sh
```

启动后端与 QQ Bot 服务并应用 Nginx 配置：

```bash
sudo cp /opt/aifriends/deploy/aifriends-backend.service /etc/systemd/system/
sudo cp /opt/aifriends/deploy/aifriends-qqbot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now aifriends-backend aifriends-qqbot

sudo cp /opt/aifriends/deploy/nginx.conf /etc/nginx/sites-available/aifriends
sudo ln -sf /etc/nginx/sites-available/aifriends /etc/nginx/sites-enabled/aifriends
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

首次部署且证书还没就绪时，`nginx -t` 会因为 443 引用的证书文件不存在而失败：先按第 5 节签发证书，或暂时注释掉配置里 443 的 server 块。

## 5. 配置 HTTPS（Let's Encrypt）

首次部署时，`deploy/nginx.conf` 里引用的证书还不存在，`nginx -t` 会直接报错。正确顺序是先拿证书、再套完整配置。

1）签发证书（已有证书可跳过）：

```bash
sudo apt install -y certbot
sudo mkdir -p /var/www/certbot
# 需要 80 的 server 块里已有 ACME 校验 location；先用只含 80 的临时配置起 nginx
sudo certbot certonly --webroot -w /var/www/certbot -d lorrie.ltd --agree-tos -m 你的邮箱 --no-eff-email
```

证书产物在 `/etc/letsencrypt/live/lorrie.ltd/`。

2）套用带 443 的完整配置：

```bash
sudo cp /opt/aifriends/deploy/nginx.conf /etc/nginx/sites-available/aifriends
sudo nginx -t && sudo systemctl reload nginx
```

3）Django 侧同步改 `.env`（不改会 403 或刷新掉登录）：

```bash
DJANGO_ALLOWED_HOSTS=lorrie.ltd
DJANGO_CORS_ORIGINS=https://lorrie.ltd
DJANGO_CSRF_TRUSTED_ORIGINS=https://lorrie.ltd
DJANGO_COOKIE_SECURE=True
DJANGO_BEHIND_HTTPS_PROXY=True
```

改完 `sudo systemctl restart aifriends-backend`。

4）续期与验证：

```bash
sudo certbot renew --dry-run           # 先演练一次
sudo systemctl status certbot.timer    # Ubuntu 的 certbot 包自带自动续期 timer
curl -I http://lorrie.ltd              # 期望 301 跳 https
curl -I https://lorrie.ltd             # 期望 200，证书链正常
```

## 6. 日常运维常用命令

```bash
# 查看后端与 QQ Bot 运行日志
sudo journalctl -u aifriends-backend -f
sudo journalctl -u aifriends-qqbot -f

# 查看内存占用
free -h

# 手动跑一次检查点库瘦身（每会话保留最近 5 份快照并回收空间）
sudo /opt/aifriends/.venv/bin/python /opt/aifriends/backend/manage.py compact_checkpoints --keep-last 5

# 手动跑一次全量数据热备份（SQLite WAL 快照 + 三套 LanceDB + media + .env）
sudo bash /opt/aifriends/deploy/backup_data.sh
```

建议加两条每日凌晨自动定时维护任务（`sudo crontab -e`，先裁剪检查点快照再执行全量热备份，保留最近 14 天）：

```cron
45 3 * * * /opt/aifriends/.venv/bin/python /opt/aifriends/backend/manage.py compact_checkpoints --keep-last 5 >> /var/log/aifriends_compact.log 2>&1
0 4 * * * /bin/bash /opt/aifriends/deploy/backup_data.sh >> /var/log/aifriends_backup.log 2>&1
```

如需同时把每日归档异地备份到对象存储（兼容腾讯云 COS、阿里云 OSS 的 S3 兼容域名或 Cloudflare R2），只需在 `.env` 填入 `BACKUP_S3_ENDPOINT`、`BACKUP_S3_REGION`、`BACKUP_S3_BUCKET`、`BACKUP_S3_ACCESS_KEY`、`BACKUP_S3_SECRET_KEY`；`backup_data.sh` 会自动调用 `deploy/sync_backup_s3.py` 上传。也可按需配置 `BACKUP_SYNC_CMD` 调用 `coscli` / `ossutil`。

## 7. 发布、健康检查与回滚

### 7.1 本地打包

```powershell
# 1) 构建前端产物（写入 backend/static/frontend）
npm --prefix frontend run build

# 2) 打包源码 + 构建产物（不含数据库、media、模型权重、.env 与运行时文件）
tar -czf aifriends-<版本>.tar.gz -C . `
  backend/backend backend/web backend/static/frontend `
  backend/check_repo_guardrails.py backend/manage.py backend/requirements.txt `
  qqbot/bot.py qqbot/requirements.txt .env.example `
  deploy docs .github AGENTS.md GLOSSARY.md README.md
```

`.github` 记得一并带上：服务器上的 `deploy.sh` 会跑 `check_repo_guardrails.py`，它会核对 `checks.yml` 是否覆盖了所有测试模块，漏打包会在发布中途被拦下。

### 7.2 服务器发布

```bash
scp aifriends-<版本>.tar.gz ubuntu@<服务器IP>:/tmp/
ssh ubuntu@<服务器IP>

# --with-tests 可选：解包后跑完整后端测试（约 1 分钟）
sudo bash /opt/aifriends/deploy/deploy.sh /tmp/aifriends-<版本>.tar.gz <版本> --with-tests
```

`deploy.sh` 会依次：备份（`/opt/aifriends_backups/<时间戳>/before.tar.gz`，含 `backend/web`、`backend/backend`、`backend/static/frontend`、`db.sqlite3`、`.env`）→ 解包 → 把版本号写入 `.env` 的 `APP_VERSION` → `migrate` → 静态守门 → 重启服务 → 轮询 `/api/health/` 直到返回 200。

其它可选开关：

- `--seed-demo`：更新官方演示角色与示例知识库（`seed_demo_data`，幂等）；
- `--backfill`：给 `persona_spec` 为空的角色调用模型补全（`backfill_persona_specs`，耗时且会产生模型费用）。

### 7.3 健康检查与缓存头

- `GET /api/health/` 只返回 `{"status":"ok"}` 或 `{"status":"degraded"}`（503），不再向匿名调用者暴露版本号与数据库细节；版本号由发布脚本写入的 `APP_VERSION` 保存。
- 首页 `index.html` 由 Django 返回并带 `Cache-Control: no-cache, no-store, must-revalidate`，不再附带版本响应头；`/static/frontend/assets/*` 带内容 hash，Nginx 侧配 `immutable` 长缓存（见 `deploy/nginx.conf`）。更新 Nginx 配置后执行 `sudo nginx -t && sudo systemctl reload nginx`。

### 7.4 回滚

```bash
sudo tar -xzf /opt/aifriends_backups/<时间戳>/before.tar.gz -C /opt/aifriends
sudo systemctl restart aifriends-backend aifriends-qqbot
```

回滚包同样包含 `.env`（版本号会一并回退）。

### 7.5 安全加固清单（按渗透测试复查）

- `.env` 必须保持 `DJANGO_DEBUG=False`、强 `DJANGO_SECRET_KEY`、`DJANGO_COOKIE_SECURE=True`、`DJANGO_BEHIND_HTTPS_PROXY=True`；`DJANGO_ALLOWED_HOSTS`、CORS/CSRF 只写正式域名。HTTPS 请求下登录、注册、刷新和登出都会给 Cookie 加 `Secure`。
- 启用 `REDIS_URL` 后，限流（`Lua + ZSET`）、注册验证码（`GETDEL`）、Refresh Token 120s 轮换宽限、邮箱防刷冷却、情景路由缓存、跨进程 SSE 取消信号、QQ Bot 30m 确认态及知识库/摘要轻量持久化列表均通过 Redis 协同；未配置时自动零依赖退回单 worker 内存实现。
- Redis 仅监听 `127.0.0.1 ::1`，且线上配置 `maxmemory 128mb` + `maxmemory-policy noeviction`（所有缓存键均有明确 TTL，防止持久化任务队列与安全频控键被随机驱逐）。
- SSH 只保留公钥认证，并在云防火墙/UFW 里把 22 端口限制到自己的管理 IP；不要在服务器上为测试账号设置弱口令。
- 历史遗留的弱口令账号（例如用户名和密码相同的测试账号）会被登录接口拦截；请在部署后通过管理员重置或删除这些测试账号，不要继续保留。注册与改密继续使用 Django 密码校验器。
- 入库文件只允许 `.md/.markdown/.txt/.pdf`，限制 20MB，会校验 PDF 头和文本二进制特征；目录穿越与 `%2f/%5c` 文件名会被拒绝。知识库原文件只能经本人/管理员下载接口读取，`/media/knowledge/` 直连恒为 404。
- 公开接口白名单是首页角色、用户空间角色列表与关注/粉丝列表；它们有独立限流并服从用户隐私开关，管理员账号对普通用户不公开。`/api/observability/overview/` 对普通用户只返回本人汇总指标和检索基线，完整 Trace、Langfuse 配置与生成评测细节仅管理员可见。
- QQ 绑定码本来就是给本人在 QQ 侧发送 `/绑定 <绑定码>` 的自助凭据，必须返回给当前登录用户；它是一次性、短有效期、生成接口限频的，不等同于应只发到邮箱的验证码。
