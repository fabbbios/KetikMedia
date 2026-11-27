# Deploy ke Cloud VM dengan Docker

> Pilihan tambahan. Halaman **Prediksi Topik** belum didukung di image Docker ini (butuh gensim dan folder model); gunakan jalur tanpa Docker bila ingin fitur itu.

Hasil: aplikasi bisa dibuka dari internet lewat alamat IP atau domain, dengan database MySQL di container yang tidak terbuka ke luar.

**Arsitektur:** `Internet → Caddy (port 80/443) → Flask+gunicorn (web) → MySQL (db)`. Hanya Caddy yang membuka port ke luar.

## 1. Siapkan VM

- Penyedia bebas (AWS EC2/Lightsail, Google Cloud, DigitalOcean, Azure, Biznet Gio, dll.). Cek apakah kampus punya kredit cloud / GitHub Student Pack.
- Spesifikasi yang disarankan: **Ubuntu 22.04/24.04, 2 vCPU, 4 GB RAM, disk 40 GB** (data posts ±285 MB, MySQL butuh ruang beberapa kali lipat saat impor). 2 GB RAM masih mungkin tetapi mepet.
- Firewall / Security Group: buka **22 (SSH, idealnya hanya IP-mu), 80, 443**. **Jangan buka 3306.**
- Hapus atau hentikan VM bila tidak dipakai agar tidak ditagih.

## 2. Pasang Docker

Sambungkan lewat SSH, lalu:

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER      # keluar dan masuk SSH lagi agar berlaku
docker compose version             # harus tampil versinya
```

## 3. Unggah proyek

Dari laptop (PowerShell/CMD; ganti IP dan nama pengguna):

```bat
scp ketik-lda-project.zip ubuntu@IP_VM:~
```

Di VM:

```bash
sudo apt-get install -y unzip && unzip ketik-lda-project.zip && cd ketik-news-db
cp .env.example .env
nano .env
```

Isi di `.env` (buat nilai acak dengan `openssl rand -hex 24`; **password database hanya huruf/angka**):

```
MYSQL_ROOT_PASSWORD=...
DB_APP_PASSWORD=...
SECRET_KEY=...            # panjang, acak
DOMAIN=:80                # sementara HTTP; HTTPS lihat langkah 7
COOKIE_SECURE=0
```

Hapus baris `ANON_SALT` bila masih ada. Jangan pernah mengunggah `.env` ke GitHub.

## 4. Jalankan database dan pindahkan datanya

```bash
docker compose up -d db
docker compose ps        # tunggu status db: healthy
```

**Di laptop** (setelah pipeline LDA selesai dan hasil sudah dimuat ke MySQL lokal), buat dump seluruh database. XAMPP memakai MariaDB, jadi gunakan `mysqldump` dari `C:\xampp\mysql\bin`:

```bat
C:\xampp\mysql\bin\mysqldump -u root -p --single-transaction --quick --default-character-set=utf8mb4 ketik_media > ketik_media.sql
```

Kompres lalu unggah (cara mengompres di Windows: 7-Zip, atau PowerShell `Compress-Archive`). Contoh bila sudah menjadi `ketik_media.sql.gz`:

```bat
scp ketik_media.sql.gz ubuntu@IP_VM:~/ketik-news-db/
```

Di VM, perbaiki collation khusus MariaDB (jika ada) sambil memuat:

```bash
zcat ketik_media.sql.gz \
 | sed -e 's/utf8mb4_uca1400_ai_ci/utf8mb4_unicode_ci/g' -e 's/utf8mb4_general_nopad_ci/utf8mb4_general_ci/g' \
 | docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" ketik_media'
```

Pemuatan memakan beberapa menit. Bila muncul error `Unknown collation` untuk nama lain, ganti nama itu di perintah `sed` dengan `utf8mb4_unicode_ci`. Bila muncul `Got a packet bigger than 'max_allowed_packet'`, nilainya sudah 256M di `docker-compose.yml`; naikkan lalu `docker compose up -d db`.

Verifikasi:

```bash
docker compose exec db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" ketik_media -e "SELECT COUNT(*) FROM posts; SELECT * FROM v_lda_aktif;"'
```

## 5. Batasi hak akun aplikasi

Akun `ketik_app` dibuat otomatis oleh Docker dengan hak penuh pada `ketik_media`. Persempit:

```bash
docker compose exec db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' <<'SQL'
REVOKE ALL PRIVILEGES ON ketik_media.* FROM 'ketik_app'@'%';
GRANT SELECT ON ketik_media.* TO 'ketik_app'@'%';
GRANT INSERT, UPDATE ON ketik_media.app_users TO 'ketik_app'@'%';
GRANT INSERT ON ketik_media.audit_log TO 'ketik_app'@'%';
FLUSH PRIVILEGES;
SQL
```

## 6. Jalankan aplikasi

```bash
docker compose up -d --build
docker compose ps                       # db, web, caddy harus Up
docker compose exec web python scripts/create_user.py admin --role admin
```

Buka `http://IP_VM` di browser dan masuk. Bila gagal: `docker compose logs web --tail 50`.

> `create_user.py` meminta password (minimal 10 karakter). Akun ini ditulis ke tabel `app_users`, dan `ketik_app` berhak INSERT di tabel tersebut.

## 7. HTTPS dengan domain (disarankan)

1. Arahkan record **A** domain/subdomain (mis. `ketik.namadomain.my.id`) ke IP VM.
2. Di `.env`: `DOMAIN=ketik.namadomain.my.id` dan `COOKIE_SECURE=1`.
3. `docker compose up -d` → Caddy mengurus sertifikat Let's Encrypt otomatis.

Atur `COOKIE_SECURE=1` **hanya setelah HTTPS jalan**; bila diatur lebih dulu, login tidak akan berfungsi lewat HTTP.

## 8. Backup dan pemeliharaan

```bash
chmod +x scripts/backup.sh
crontab -e     # tambahkan: 30 2 * * * /home/ubuntu/ketik-news-db/scripts/backup.sh >> /home/ubuntu/backup.log 2>&1
```

- Perbarui model LDA: jalankan pipeline di laptop → dump tabel `lda_*` ke VM, atau dump ulang seluruh database.
- Perbarui aplikasi: unggah berkas baru lalu `docker compose up -d --build`.
- Lihat log: `docker compose logs -f web`.

## Daftar periksa deployment (untuk laporan)

- [ ] Aplikasi terbuka dari internet (`http(s)://…`) dan butuh login
- [ ] Port 3306 tidak dapat diakses dari luar (uji dengan `nc -zv IP_VM 3306` dari laptop)
- [ ] Akun `ketik_app` hanya punya hak minimum (`SHOW GRANTS FOR 'ketik_app'@'%';`)
- [ ] `.env` tidak ada di repositori
- [ ] Backup terjadwal berhasil dibuat dan dapat dipulihkan
- [ ] HTTPS aktif dan `COOKIE_SECURE=1`
