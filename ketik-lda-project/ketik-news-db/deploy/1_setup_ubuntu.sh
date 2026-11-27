#!/usr/bin/env bash
# LANGKAH 1 (VM Ubuntu 22.04/24.04): pasang MySQL, Python, nginx, buat database kosong dan akun aplikasi.
# Jalankan dari folder proyek sebagai pengguna biasa (bukan root):   bash deploy/1_setup_ubuntu.sh
set -euo pipefail
cd "$(dirname "$0")/.."
APP_DIR="$(pwd)"; APP_USER="$(whoami)"
[ "$APP_USER" != "root" ] || { echo "Jalankan sebagai pengguna biasa (mis. ubuntu), bukan root."; exit 1; }

sudo apt-get update
sudo apt-get install -y python3-venv python3-pip mysql-server nginx unzip

# --- .env (dibuat sekali; password acak) ---
if [ ! -f .env ]; then
  DBPASS="$(openssl rand -hex 16)"
  cat > .env <<EOF
SECRET_KEY=$(openssl rand -hex 32)
DB_APP_PASSWORD=$DBPASS
DATABASE_URL=mysql+pymysql://ketik_app:$DBPASS@127.0.0.1:3306/ketik_media?charset=utf8mb4
HOST=127.0.0.1
PORT=8000
TRUST_PROXY=1
COOKIE_SECURE=0
EOF
  chmod 600 .env
fi
DBPASS="$(grep '^DB_APP_PASSWORD=' .env | cut -d= -f2)"

# --- database dan akun (hak akses diberikan di langkah 3, setelah data masuk) ---
sudo mysql <<SQL
CREATE DATABASE IF NOT EXISTS ketik_media CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'ketik_app'@'localhost'; CREATE USER IF NOT EXISTS 'ketik_app'@'127.0.0.1';
ALTER USER 'ketik_app'@'localhost' IDENTIFIED BY '$DBPASS'; ALTER USER 'ketik_app'@'127.0.0.1' IDENTIFIED BY '$DBPASS';
SQL

# --- lingkungan Python ---
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -r requirements-model.txt   # halaman Prediksi Topik (gensim, Sastrawi)

# --- layanan systemd (aplikasi hidup otomatis, menyala lagi setelah reboot) ---
sudo tee /etc/systemd/system/ketik-app.service >/dev/null <<EOF
[Unit]
Description=Aplikasi analisis topik Ketik.com (LDA)
After=network.target mysql.service

[Service]
User=$APP_USER
WorkingDirectory=$APP_DIR
ExecStart=$APP_DIR/.venv/bin/python serve.py
Restart=on-failure
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable ketik-app

# --- nginx sebagai pintu depan (port 80) ---
sudo tee /etc/nginx/sites-available/ketik-app >/dev/null <<'EOF'
server {
    listen 80 default_server;
    server_name _;
    client_max_body_size 1m;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/ketik-app /etc/nginx/sites-enabled/ketik-app
sudo nginx -t && sudo systemctl reload nginx

echo
echo "Langkah 1 selesai. Lanjut: masukkan data (lihat docs/DEPLOY_TANPA_DOCKER.md, langkah 3), lalu jalankan deploy/3_finish.sh"
