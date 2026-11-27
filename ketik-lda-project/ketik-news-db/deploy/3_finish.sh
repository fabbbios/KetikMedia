#!/usr/bin/env bash
# LANGKAH 3 (setelah data dipulihkan ke MySQL di VM): batasi hak akun aplikasi, nyalakan aplikasi.
#   bash deploy/3_finish.sh
set -euo pipefail
cd "$(dirname "$0")/.."

for t in posts lda_runs app_users audit_log; do
  sudo mysql -N ketik_media -e "SELECT 1 FROM $t LIMIT 1" >/dev/null 2>&1 || \
    { echo "Tabel '$t' belum ada di database ketik_media. Pulihkan dump dulu (langkah 3 panduan)."; exit 1; }
done

sudo mysql <<'SQL'
REVOKE ALL PRIVILEGES ON ketik_media.* FROM 'ketik_app'@'localhost';
REVOKE ALL PRIVILEGES ON ketik_media.* FROM 'ketik_app'@'127.0.0.1';
GRANT SELECT ON ketik_media.* TO 'ketik_app'@'localhost', 'ketik_app'@'127.0.0.1';
GRANT INSERT, UPDATE ON ketik_media.app_users TO 'ketik_app'@'localhost', 'ketik_app'@'127.0.0.1';
GRANT INSERT ON ketik_media.audit_log TO 'ketik_app'@'localhost', 'ketik_app'@'127.0.0.1';
FLUSH PRIVILEGES;
SQL

sudo systemctl restart ketik-app
sleep 2
curl -fsS http://127.0.0.1:8000/healthz && echo
echo "Aplikasi berjalan. Buat akun login:  .venv/bin/python scripts/create_user.py admin --role admin"
echo "Lalu buka http://IP_VM di browser."
