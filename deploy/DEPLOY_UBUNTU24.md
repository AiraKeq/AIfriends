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

## 2. 上传项目并准备环境

将本地项目同步到服务器 `/opt/AIFriends`（务必包含 `backend/models/bge-base-zh-v1.5`、`backend/static/frontend`、`backend/media` 及数据库文件（如需保留现有数据））：

```bash
cd /opt/AIFriends
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r backend/requirements.txt -r qqbot/requirements.txt
cp .env.example .env
# 编辑 .env：填写 DJANGO_SECRET_KEY、公网 IP/域名、API_KEY、BOT_API_SECRET、ADMIN_QQ_IDS
nano .env
```

执行数据库迁移与静态文件收集：

```bash
cd /opt/AIFriends/backend
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py collectstatic --noinput
# 如无管理员账号，创建一个用于登录 /admin/
../.venv/bin/python manage.py createsuperuser
```

## 3. 启动 NapCatQQ 并扫码登录

```bash
cd /opt/AIFriends/deploy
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
sudo cp /opt/AIFriends/deploy/aifriends-backend.service /etc/systemd/system/
sudo cp /opt/AIFriends/deploy/aifriends-qqbot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now aifriends-backend aifriends-qqbot

sudo cp /opt/AIFriends/deploy/nginx.conf /etc/nginx/sites-available/aifriends
sudo ln -sf /etc/nginx/sites-available/aifriends /etc/nginx/sites-enabled/aifriends
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

## 5. 日常运维常用命令

```bash
# 查看后端与 QQ Bot 运行日志
sudo journalctl -u aifriends-backend -f
sudo journalctl -u aifriends-qqbot -f

# 查看内存占用
free -h
```
