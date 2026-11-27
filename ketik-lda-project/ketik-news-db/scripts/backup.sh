#!/usr/bin/env bash
# Backup harian database (jalankan dari VM). Contoh cron (tiap hari 02:30):
#   30 2 * * * /home/USER/ketik-news-db/scripts/backup.sh >> /home/USER/backup.log 2>&1
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
file="backups/ketik_media_$(date +%Y%m%d_%H%M).sql.gz"
docker compose exec -T db sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction --quick ketik_media' | gzip > "$file"
find backups -name '*.sql.gz' -mtime +14 -delete   # simpan 14 hari terakhir
echo "Backup selesai: $file"
