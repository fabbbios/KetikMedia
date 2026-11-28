# Analisis Topik Pemberitaan Ketik.com (LDA) — Proyek Basis Data

Aplikasi web + basis data MySQL untuk menganalisis **topik pemberitaan portal Ketik.com berdasarkan kanal dan waktu publikasi** memakai **Latent Dirichlet Allocation (LDA)**. Tema ini sama dengan jurnal; proyek ini fokus pada sisi **basis data, aplikasi, keamanan, dan deployment**.

> **Mata kuliah:** lihat `docs/PEMETAAN_RPS.md` untuk kaitan proyek dengan Proyek Basis Data dan Deployment Aplikasi.
>
> **Pemula? Mulai dari `docs/PANDUAN_PEMULA.md`** (langkah demi langkah dengan penjelasan lengkap).

## Gambaran alur

```
MySQL (ketik_media)  ──►  pipeline/ (Python)  ──►  tabel lda_* di MySQL  ──►  Aplikasi Flask  ──►  Deploy (Docker + Cloud VM)
 posts, categories…      01 ambil+bersihkan         (hasil model disimpan       dashboard topik,
                         02 praproses+stemming       di database)               per kanal, per waktu,
                         03 latih LDA, pilih K                                  evaluasi model
                         04 muat hasil ke DB
```

## Isi folder

| Folder / berkas | Fungsi |
|---|---|
| `db/` | Skrip SQL berurutan 01–07 (tabel referensi, cek integritas, foreign key, indeks, tabel aplikasi + LDA, view, hak akses) |
| `pipeline/` | Pipeline ETL + LDA: ambil (Extract) → praproses (Transform) → latih → muat (Load); `run_all.py` menjalankan semuanya |
| `app/` | Aplikasi Flask (dashboard, topik, analisis kanal & waktu, evaluasi, **prediksi topik berita baru**, log audit) |
| `scripts/` | `create_user.py` (buat akun login), `backup.sh` (backup harian) |
| `tests/` | Pengujian otomatis aplikasi, prediksi, dan konfigurasi database (pytest) |
| `docs/` | Panduan pemula, deploy, ERD, kerangka laporan, **pemetaan ke RPS Basis Data dan Deployment Aplikasi** |
| `serve.py`, `jalankan_aplikasi.bat`, `deploy/` | Menjalankan dan men-deploy aplikasi tanpa Docker |
| `Dockerfile`, `docker-compose.yml`, `Caddyfile` | Pilihan deployment dengan Docker |
| `docs/DEPLOY_RAILWAY.md` | Panduan deploy ke Railway |

## A. Persiapan database (sekali saja)

Data `ketik_media` sudah ada di MySQL/DBeaver. Buka DBeaver → pilih database `ketik_media` → **SQL Editor → Execute SQL Script (Alt+X)** untuk setiap berkas, **berurutan**:

1. `db/01_reference_tables.sql` — tabel `categories`, `tags`, dst. **Lewati jika tabel aslinya sudah Anda impor** (lihat catatan di bawah).
2. `db/02_integrity_checks.sql` — hanya membaca. Lihat hasil hitungan `status` di akhir. Aplikasi memakai berita dengan `status = 'PUBLISH'`, `published_at` terisi, dan `deleted_at` kosong (sesuai sampel `posts` yang kamu kirim). Bila hitungan menunjukkan nilai status lain yang juga berita terbit, ubah kondisinya di `db/05_views.sql` dan `pipeline/01_extract_clean.py`.
3. `db/03_foreign_keys.sql` — jalankan hanya relasi yang hasil cek di langkah 2 bernilai 0.
4. `db/04_indexes.sql`
5. `db/06_app_tables.sql` — tabel `app_users`, `audit_log`, dan `lda_*`
6. `db/05_views.sql` — view yang dibaca aplikasi (**harus setelah 06**)
7. `db/07_security_grants.sql` — akun `ketik_app` berhak minimum (opsional di laptop, wajib di server)

> **Nama kanal & tag.** Di ERD, `posts.category_id` dan `post_tag.tag_id` merujuk ke tabel `categories` dan `tags` yang tidak ada di 8 berkas SQL. Jika kamu punya datanya, ekspor dari sumber aslinya dan impor sebagai `categories(id, name, slug)` dan `tags(id, name, slug)` sebelum langkah 1 (lewati `01`). Bila tidak, aplikasi tetap jalan dan menampilkan **"Kanal 3"** / **"Tag #12"** sebagai nama cadangan.

## B. Menjalankan pipeline LDA (di laptop)

Butuh Python 3.11 atau 3.12. Di Command Prompt, dari folder proyek:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r pipeline\requirements-pipeline.txt
copy .env.example .env
```

Buka `.env`, hapus tanda `#` pada `DATABASE_URL_ADMIN` dan isi password MySQL-mu (akun `root` XAMPP tanpa password: `mysql+pymysql://root:@127.0.0.1:3306/ketik_media?charset=utf8mb4`).

```bat
python pipeline\01_extract_clean.py --limit 2000
```

Coba dulu dengan `--limit 2000` untuk memastikan semuanya benar. Setelah itu jalankan penuh:

```bat
python pipeline\01_extract_clean.py
python pipeline\02_preprocess.py
python pipeline\03_train_lda.py
```

- Langkah 3 menguji beberapa jumlah topik (`K_LIST` di `pipeline/config.py`), memilih **K dengan koherensi c_v tertinggi**, lalu melatih model akhir. Pada ratusan ribu berita ini bisa memakan waktu lama; kurangi `SWEEP_SAMPLE` di `config.py` atau jalankan `--k 12` untuk melewati sapuan.
- Buka `pipeline\outputs\topics_preview.csv` (lihat kata teratas tiap topik), lalu isi nama topik di `pipeline\outputs\topic_labels.csv` (mis. `Politik & Pilkada`). Label ini **penafsiran manusia**; kosongkan bila ragu, aplikasi akan menampilkan "Topik N".

```bat
python pipeline\04_load_results.py
```

(Atau satu perintah untuk keempat langkah: `python pipeline\run_all.py`.)

Hasil masuk ke tabel `lda_*` dan menjadi model **aktif**. Jalankan ulang langkah 3–4 kapan saja; run lama tetap tersimpan sebagai riwayat (`--purge-old` untuk menghapusnya).

## C. Menjalankan aplikasi di laptop

```bat
pip install -r requirements.txt
```

Di `.env` isi `SECRET_KEY` (nilai acak: `python -c "import secrets; print(secrets.token_hex(32))"`) dan hapus `#` pada `DATABASE_URL`. Lalu:

```bat
python scripts\create_user.py admin --role admin
python serve.py
```

Buka http://127.0.0.1:8000 dan masuk. Halaman **Prediksi Topik** memakai model hasil langkah 3 (folder `pipeline/models/`), jadi jalankan pipeline dulu. Untuk seterusnya cukup klik dua kali **`jalankan_aplikasi.bat`**. Akun `--role viewer` hanya bisa melihat; `admin` juga bisa membuka **Log Audit**.

## Deployment ke Railway

Ikuti [panduan deploy Railway](docs/DEPLOY_RAILWAY.md). Railway menggunakan service MySQL terpisah; aplikasi membaca `MYSQL_URL` atau variabel koneksi MySQL Railway, dan mendengarkan port yang disediakan melalui `PORT`.

## E. Deployment (tanpa Docker)

Lihat **`docs/DEPLOY_TANPA_DOCKER.md`**: Jalur 1 (di laptop, + alamat sementara), Jalur 2 (Cloud VM Ubuntu dengan skrip `deploy/`). Docker (`docker-compose.yml`, `docs/DEPLOY_CLOUD_VM.md`) tetap disertakan sebagai pilihan tambahan, tidak wajib.

## Pengujian

```bat
pip install -r requirements-dev.txt
python -m pytest -q
```

Pengujian memakai SQLite agar tidak perlu server MySQL; view MySQL diterjemahkan otomatis dengan `sqlglot`.

## Keamanan yang diterapkan

Query berparameter (anti SQL injection) · password di-hash · CSRF token · header keamanan + CSP tanpa skrip inline · pembatasan percobaan login · peran admin/viewer · log audit · akun database berhak minimum · isi berita ditampilkan sebagai teks biasa (anti XSS) · database tidak dibuka ke internet · secret hanya di `.env`.

## Batasan yang perlu diketahui

- SQL dan aplikasi **diuji dengan SQLite + data sintetis**, belum dengan MySQL asli dan teks berita Ketik.com. Jalankan langkah A dan perhatikan pesan error; kirim ke saya bila ada yang gagal.
- Struktur `categories` belum terlihat dari 8 berkas, lihat catatan langkah A. Sampel `posts` memuat kolom `content`, `has_change_position`, `custom_author_role` yang tidak ada di `00_schema`; tidak dipakai analisis, tetapi bila `DESCRIBE posts` di DBeaver tidak menampilkannya, tidak masalah.
- Hasil LDA nyata baru ada setelah pipeline dijalankan di datamu. Angka koherensi dan topik di laporan harus berasal dari hasil itu, bukan dari contoh.
