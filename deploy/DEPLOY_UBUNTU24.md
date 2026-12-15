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

## 4. 启动 AIFriends 后端、QQ Bot 与 Nginx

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
```

## 7. 发布、健康检查与回滚

### 7.1 本地打包

```powershell
# 1) 构建前端产物（写入 backend/static/frontend）
npm --prefix frontend run build

# 2) 打包源码 + 构建产物（不含数据库、media、模型权重、.env 与运行时文件）
tar -czf aifriends-<版本>.tar.gz -C . `
  backend/backend backend/web backend/static/frontend `
  backend/check_repo_guardrails.py backend/manage.py backend/requirements.txt `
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

- `GET /api/health/` 返回 `{"status":"ok","version":"…","db":true}`；数据库不可用时返回 503 与 `"status":"degraded"`。
- 首页 `index.html` 由 Django 返回并带 `Cache-Control: no-cache, no-store, must-revalidate` 与 `X-App-Version` 头；`/static/frontend/assets/*` 带内容 hash，Nginx 侧配 `immutable` 长缓存（见 `deploy/nginx.conf`）。更新 Nginx 配置后执行 `sudo nginx -t && sudo systemctl reload nginx`。

### 7.4 回滚

```bash
sudo tar -xzf /opt/aifriends_backups/<时间戳>/before.tar.gz -C /opt/aifriends
sudo systemctl restart aifriends-backend aifriends-qqbot
```

回滚包同样包含 `.env`（版本号会一并回退）。
