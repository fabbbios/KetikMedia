# Deploy ke Railway

Panduan ini menggunakan satu service aplikasi dari GitHub dan satu service MySQL Railway. Aplikasi memakai Dockerfile, membaca kredensial MySQL dari environment, dan bind ke port dinamis Railway.

## 1. Rapikan sumber sebelum push

- Pastikan `.env` lokal tidak masuk Git. `.gitignore` mengabaikan `.env`, virtualenv, dump database, data pipeline, dan output pipeline.
- Jangan commit password, `MYSQL_URL`, dump database, atau data berita. File `.env.example` hanya berisi placeholder.
- Source aplikasi berada di `ketik-lda-project/ketik-news-db` relatif terhadap root repository.

Jika virtualenv atau dump sebelumnya pernah dicommit, aturan ignore saja tidak menghapusnya dari riwayat Git. Hapus file tersebut dari tracking pada commit baru; bila pernah terunggah, ganti/rotasi kredensial yang terkait. Hindari rewrite riwayat tanpa memahami dampaknya pada kolaborator.

## 2. Buat service di Railway

1. Buat project Railway dan tambahkan service **MySQL**.
2. Tambahkan service aplikasi dari repository GitHub yang berisi proyek ini.
3. Di pengaturan source aplikasi, isi **Root Directory** dengan `/ketik-lda-project/ketik-news-db`. Railway kemudian mendeteksi `Dockerfile` dari folder tersebut.
4. Deploy MySQL dan tunggu hingga siap.

Jangan memakai `docker-compose.yml` sebagai cara deploy aplikasi di Railway. Railway menjalankan service aplikasi dan database sebagai dua service terpisah.

## 3. Atur environment aplikasi

Pada service aplikasi, tambahkan:

| Variable | Nilai |
|---|---|
| `MYSQL_URL` | Reference ke variable `MYSQL_URL` pada service MySQL (pilih dari menu variable references Railway) |
| `SECRET_KEY` | Nilai acak yang panjang dan rahasia, dibuat misalnya dengan `python -c "import secrets; print(secrets.token_hex(32))"` |
| `COOKIE_SECURE` | `1` untuk domain Railway yang menggunakan HTTPS |
| `TRUST_PROXY` | `1` agar aplikasi membaca informasi request dari reverse proxy Railway |

`MYSQL_URL` harus merujuk ke URL privat antar-service Railway; jangan menggunakan `MYSQL_PUBLIC_URL` untuk koneksi aplikasi-ke-database. Aplikasi juga mendukung lima variable individual `MYSQLHOST`, `MYSQLPORT`, `MYSQLUSER`, `MYSQLPASSWORD`, dan `MYSQLDATABASE` jika tidak menggunakan `MYSQL_URL`. Bila `DATABASE_URL` diisi, nilainya mengalahkan opsi Railway lainnya.

Jangan menambahkan `HOST` atau mengunci port ke `8000`. Dockerfile mendengarkan `0.0.0.0:$PORT` (fallback lokal `8000`), sesuai port yang disediakan Railway.

## 4. Siapkan isi database

Service MySQL baru masih kosong. Aplikasi **tidak membuat atau memigrasikan skema secara otomatis**. Sebelum aplikasi dianggap siap, database harus berisi tabel sumber berita (`posts`, `categories`, dan tabel terkait), tabel aplikasi/LDA, serta view yang dibaca aplikasi.

Cara yang disarankan adalah memindahkan database `ketik_media` yang sudah berisi data dan hasil pipeline:

1. Buat backup/dump database dari MySQL sumber menggunakan DBeaver atau `mysqldump`. Simpan file dump hanya di komputer lokal, bukan dalam repository.
2. Untuk koneksi dari laptop ke Railway, aktifkan sementara TCP Proxy/public networking pada service MySQL dan gunakan host, port, username, password, serta nama database dari `MYSQL_PUBLIC_URL`. Gunakan DBeaver atau klien MySQL untuk mengimpor dump ke database Railway. Batasi akses proxy bila memungkinkan dan nonaktifkan kembali setelah impor.
3. Pastikan tabel dan view aplikasi ikut dimigrasikan. Bila hanya memindahkan tabel sumber dan skema aplikasi belum ada, jalankan `db/06_app_tables.sql` lalu `db/05_views.sql` pada database Railway. Jangan jalankan `db/07_security_grants.sql` tanpa menyesuaikannya untuk akun Railway.
4. Verifikasi pada database Railway bahwa `posts` memiliki data dan view `v_berita`, `v_lda_aktif`, serta tabel `app_users` dapat dibaca.

`/healthz` mengecek koneksi database dan keberadaan skema minimum. Railway akan menandai deployment belum sehat bila database belum siap atau variabel koneksi salah.

> Dump dari MySQL/MariaDB versi berbeda mungkin memuat collation yang tidak didukung versi tujuan. Jika impor gagal karena collation, ubah collation dump ke collation yang tersedia pada MySQL Railway sebelum mengulang impor.

## 5. Deploy dan buat akun

Pada pengaturan service aplikasi, isi **Healthcheck Path** dengan `/healthz`, lalu deploy. Setelah berstatus sehat, jalankan pembuatan akun admin dari shell/terminal yang menggunakan environment milik service aplikasi:

```bash
python scripts/create_user.py admin --role admin
```

Masukkan password minimal 10 karakter. Jangan menaruh password admin di environment atau source code.

## 6. Periksa deployment

- Buka domain Railway dan pastikan halaman login tampil.
- Masuk memakai akun admin dan pastikan dashboard dapat membaca data.
- Coba halaman Prediksi Topik; Docker image menyertakan model LDA dan dependensi prediksi.
- Pastikan `.env`, dump database, dan kredensial tidak ada dalam commit Git.
- Aktifkan backup berkala untuk service MySQL dan jangan mengaktifkan akses publik permanen jika tidak diperlukan.
