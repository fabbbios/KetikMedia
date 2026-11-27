# Deployment tanpa Docker

Ada dua jalur. **Jalur 1** paling mudah dan cukup untuk demo ke dosen. **Jalur 2** menaruh aplikasi di server cloud agar bisa dibuka kapan saja dari internet (lebih memenuhi indikator "deployment aplikasi" pada RPS).

---

## Jalur 1 — Dijalankan di laptop sendiri (Windows + XAMPP)

Tidak butuh server, tidak butuh biaya. Aplikasi memakai database `ketik_media` yang sama dengan DBeaver.

1. **Start MySQL** di XAMPP Control Panel.
2. Siapkan database sesuai **README bagian A** (skrip `db/` lewat DBeaver) dan jalankan pipeline LDA (**bagian B**) sampai `python pipeline\04_load_results.py` berhasil.
3. Di `.env` pastikan `SECRET_KEY` dan `DATABASE_URL` terisi (lihat README bagian C).
4. Buat akun login (sekali saja), di Command Prompt pada folder proyek setelah `.venv\Scripts\activate`:
   ```bat
   python scripts\create_user.py admin --role admin
   ```
5. **Klik dua kali `jalankan_aplikasi.bat`** (atau `python serve.py`). Buka http://127.0.0.1:8000.

Server `serve.py` memakai *waitress* (server produksi), bukan server percobaan Flask.

**Opsional, membagikan alamat sementara ke dosen** selama laptop menyala: pasang `cloudflared` dari situs resmi Cloudflare, lalu `cloudflared tunnel --url http://localhost:8000` akan menampilkan alamat `https://….trycloudflare.com`. Alamat berubah tiap kali dijalankan, dan semua orang yang punya alamat itu bisa membuka halaman login, jadi pastikan password akun kuat. Jangan lupa matikan setelah selesai.

---

## Jalur 2 — Cloud VM Ubuntu (tanpa Docker)

Hasil: `http://IP_VM` (atau domain + HTTPS) → nginx → aplikasi → MySQL di VM yang sama. MySQL tidak dibuka ke internet.

### 1. Buat VM
Ubuntu 22.04/24.04, **minimal 2 GB RAM (disarankan 4 GB), disk 30 GB**. Di firewall/Security Group buka port **22, 80, 443**; **jangan buka 3306**. Hentikan atau hapus VM bila tidak dipakai agar tidak ditagih.

### 2. Unggah dan pasang
Dari laptop (ganti nama pengguna dan IP):
```bat
scp ketik-lda-project.zip ubuntu@IP_VM:~
```
Di VM (lewat SSH):
```bash
unzip ketik-lda-project.zip && cd ketik-news-db
bash deploy/1_setup_ubuntu.sh
```
Skrip ini memasang MySQL, Python, nginx; membuat database `ketik_media` kosong, akun `ketik_app`, file `.env` berisi password acak, dan layanan `ketik-app`.

### 3. Pindahkan data dari laptop ke VM
**Di laptop**, setelah pipeline LDA selesai dan hasilnya termuat, ekspor seluruh database dari XAMPP:
```bat
C:\xampp\mysql\bin\mysqldump -u root -p --single-transaction --quick --default-character-set=utf8mb4 ketik_media > ketik_media.sql
```
Kompres `ketik_media.sql` menjadi `ketik_media.sql.gz` (mis. dengan 7-Zip, format gzip), lalu:
```bat
scp ketik_media.sql.gz ubuntu@IP_VM:~/ketik-news-db/
```
Salin juga paket model untuk halaman **Prediksi Topik** (dibuat oleh langkah 3 pipeline):
```bat
scp -r pipeline\models ubuntu@IP_VM:~/ketik-news-db/pipeline/
```
Tanpa folder ini aplikasi tetap jalan; hanya halaman Prediksi yang menampilkan petunjuk.

**Di VM** (perintah `sed` mengganti collation khusus MariaDB bila ada):
```bash
zcat ketik_media.sql.gz \
 | sed -e 's/utf8mb4_uca1400_ai_ci/utf8mb4_unicode_ci/g' -e 's/utf8mb4_general_nopad_ci/utf8mb4_general_ci/g' \
 | sudo mysql --max_allowed_packet=256M ketik_media
```
Proses memakan beberapa menit. Bila muncul `Unknown collation: '...'`, ganti nama itu di `sed` dengan `utf8mb4_unicode_ci` dan ulangi (hapus dulu isi database: `sudo mysql -e "DROP DATABASE ketik_media; CREATE DATABASE ketik_media CHARACTER SET utf8mb4"`).

Cek: `sudo mysql ketik_media -e "SELECT COUNT(*) FROM posts; SELECT * FROM v_lda_aktif;"`

### 4. Selesaikan dan nyalakan
```bash
bash deploy/3_finish.sh
.venv/bin/python scripts/create_user.py admin --role admin
```
`3_finish.sh` mempersempit hak akun aplikasi (hanya membaca data, plus menulis ke `app_users` dan `audit_log`), menyalakan layanan, dan mengecek `/healthz`. Buka `http://IP_VM`.

### 5. HTTPS (disarankan, bila punya domain)
Arahkan record **A** domain ke IP VM, lalu:
```bash
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d domainmu.my.id
sed -i 's/^COOKIE_SECURE=0/COOKIE_SECURE=1/' .env && sudo systemctl restart ketik-app
```
Ubah `COOKIE_SECURE=1` **hanya setelah HTTPS aktif**, jika tidak login tidak akan berfungsi.

### 6. Pemeliharaan
- Log aplikasi: `sudo journalctl -u ketik-app -n 50 --no-pager`
- Mulai ulang: `sudo systemctl restart ketik-app`
- Backup: `sudo mysqldump --single-transaction ketik_media | gzip > backup_$(date +%F).sql.gz`
- Memperbarui model LDA: jalankan pipeline di laptop, lalu ekspor dan pulihkan ulang database (langkah 3).

### Daftar periksa (untuk laporan)
- [ ] Aplikasi terbuka dari internet dan butuh login
- [ ] Port 3306 tertutup dari luar (`nc -zv IP_VM 3306` dari laptop harus gagal)
- [ ] `SHOW GRANTS FOR 'ketik_app'@'localhost';` hanya menunjukkan hak minimum
- [ ] `.env` tidak ikut ke GitHub
- [ ] Aplikasi menyala lagi setelah `sudo reboot` (layanan systemd)

> **Catatan:** skrip VM ini belum pernah saya jalankan di server sungguhan, hanya diperiksa sintaksnya. Bila ada langkah yang gagal, kirim pesan error-nya agar saya perbaiki.
