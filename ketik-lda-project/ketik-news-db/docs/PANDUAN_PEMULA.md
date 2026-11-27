# Panduan Pemula: dari Nol sampai Aplikasi Jalan

Ikuti **berurutan**. Jangan lompat. Di setiap langkah ada bagian **"Berhasil jika"**; kalau belum begitu, berhenti dan perbaiki dulu (lihat tabel masalah di akhir).

Perkiraan waktu: persiapan 1 jam, pipeline LDA 1–beberapa jam (tergantung jumlah berita), sisanya 1–2 jam.

---

## Langkah 0 — Pasang yang dibutuhkan

1. **Python 3.12** dari python.org → Downloads. Saat memasang, **centang "Add python.exe to PATH"** di jendela pertama.
   Cek: buka *Command Prompt* (tekan Windows, ketik `cmd`), ketik `python --version`. Harus muncul `Python 3.12.x` (3.11 juga boleh; hindari 3.13 untuk pipeline karena paket gensim kadang belum siap).
2. **XAMPP** dan **DBeaver** sudah kamu pakai, jadi tidak perlu pasang ulang.
3. **Ekstrak `ketik-lda-project.zip`** ke `C:\ketik-news-db` (klik kanan → Extract All). Pilih folder pendek tanpa spasi. Mulai sekarang kita sebut ini **folder proyek**.

**Berhasil jika:** di dalam `C:\ketik-news-db` ada folder `app`, `db`, `pipeline`, `docs`, dan berkas `README.md`.

---

## Langkah 1 — Siapkan database lewat DBeaver

1. Buka XAMPP Control Panel → klik **Start** di baris **MySQL** (warna jadi hijau).
2. Buka DBeaver → klik dua kali koneksi `localhost` → buka **Databases → ketik_media**. Pastikan 8 tabel (`posts`, `post_tag`, dst.) terlihat dan ada isinya.
3. Klik kanan `ketik_media` → **SQL Editor → Open SQL script** (atau menu **File → Open File**), pilih `db\01_reference_tables.sql`.
4. Pastikan di toolbar atas editor database aktifnya **ketik_media** (kalau tertulis lain, klik tulisan itu dan pilih `ketik_media`).
5. Tekan **Alt+X** (Execute SQL Script). Jangan Ctrl+Enter, karena itu hanya menjalankan satu perintah.

Ulangi langkah 3–5 untuk berkas ini **berurutan**:

| Urutan | Berkas | Catatan |
|---|---|---|
| 1 | `01_reference_tables.sql` | Membuat tabel `categories` dan `tags` cadangan. Jika kamu sudah punya tabel `categories`/`tags` asli, **lewati**. |
| 2 | `02_integrity_checks.sql` | Hanya membaca (cek data). Lihat hasilnya di tab bawah. |
| 3 | `04_indexes.sql` | Mempercepat query. Bisa makan beberapa menit pada tabel besar. Bila muncul `Duplicate key name`, abaikan saja. |
| 4 | `06_app_tables.sql` | Membuat tabel pengguna dan tabel hasil LDA. |
| 5 | `05_views.sql` | Membuat view. **Wajib setelah 06.** |

**Lewati** `03_foreign_keys.sql` dan `07_security_grants.sql` untuk sekarang (opsional, dipakai nanti di server).

**Berhasil jika:** jalankan ini di DBeaver (Ctrl+Enter) dan keluar angka:
```sql
SELECT COUNT(*) FROM v_berita;
```
Angka ini jumlah berita terbit. Catat untuk laporan. Jika hasilnya **0**, lihat hasil `02_integrity_checks.sql` (bagian hitungan `status`). Mungkin nilai status di datamu bukan `PUBLISH`; beri tahu saya hasilnya.

---

## Langkah 2 — Siapkan Python dan berkas `.env`

Di Command Prompt:

```bat
cd C:\ketik-news-db
python -m venv .venv
.venv\Scripts\activate
```
Di awal baris harus muncul `(.venv)`. Itu artinya lingkungan Python proyek aktif. (Setiap membuka Command Prompt baru, ulangi dua baris `cd` dan `activate`.)

```bat
pip install -r requirements.txt
pip install -r pipeline\requirements-pipeline.txt
```
Tunggu sampai selesai (bisa 5–10 menit, ada pengunduhan gensim).

Buat berkas pengaturan:
```bat
copy .env.example .env
notepad .env
```
Di Notepad, ubah menjadi seperti ini (hapus tanda `#` di depan dua baris DATABASE):
```
SECRET_KEY=isi_dengan_teks_acak_panjang_apa_saja_minimal_32_karakter
DATABASE_URL=mysql+pymysql://root:@127.0.0.1:3306/ketik_media?charset=utf8mb4
DATABASE_URL_ADMIN=mysql+pymysql://root:@127.0.0.1:3306/ketik_media?charset=utf8mb4
```
- Pada `root:@` bagian setelah titik dua adalah password. Jika root XAMPP-mu **tanpa password** (bawaan), biarkan kosong seperti di atas. Jika ada password `abc123`, tulis `root:abc123@`.
- Baris `MYSQL_ROOT_PASSWORD`, `DB_APP_PASSWORD`, `DOMAIN` boleh dibiarkan (hanya untuk Docker).

**Berhasil jika:** perintah ini tidak error dan mencetak angka:
```bat
python -c "from pipeline.common import get_engine; from sqlalchemy import text; print(get_engine().connect().execute(text('select count(*) from v_berita')).scalar())"
```
(Jalankan dari folder proyek. Angkanya sama dengan di Langkah 1.)

---

## Langkah 3 — Jalankan pipeline LDA

Semua perintah dari folder proyek dengan `(.venv)` aktif.

**3a. Coba kecil dulu** (memastikan semuanya benar sebelum proses panjang):
```bat
python pipeline\01_extract_clean.py --limit 2000
python pipeline\02_preprocess.py
```
Jika muncul statistik seperti "Dokumen dipertahankan: …", aman. Untuk uji kecil tidak perlu lanjut ke langkah 3, kita lanjut ke penuh.

**3b. Jalankan penuh:**
```bat
python pipeline\01_extract_clean.py
python pipeline\02_preprocess.py
```
Langkah 02 (stemming) bisa memakan waktu lama pada banyak berita. Biarkan jalan, jangan tutup jendelanya. Jika terlalu lama, batasi periode: `python pipeline\01_extract_clean.py --since 2025-01-01 --until 2025-10-31` lalu ulangi 02.

**3c. Latih LDA dan pilih jumlah topik:**
```bat
python pipeline\03_train_lda.py --k-list 8,10,12,15 --sweep-sample 10000
```
Skrip mencoba 4 pilihan jumlah topik (K), menghitung skor **koherensi c_v** masing-masing, memilih yang tertinggi, lalu melatih model akhir. Hasilnya ada di `pipeline\outputs\`. Jika komputer terasa berat/lama, kecilkan `--sweep-sample` (mis. 5000).

**3d. Beri nama topik (manual, ini bagian "analisis"-mu):**
1. Buka `pipeline\outputs\topics_preview.csv` di Excel. Tiap baris = satu topik dengan kata kuncinya.
2. Buka `pipeline\outputs\topic_labels.csv`. Isi kolom `label` dengan nama topik hasil tafsiranmu, mis. `Politik dan Pilkada`, `Olahraga`, `Bencana Alam`. Jika ragu, kosongkan.
3. **Simpan tetap sebagai CSV** (di Excel: Save As → *CSV UTF-8*). Jangan ubah nama berkas dan kolomnya.

**3e. Masukkan hasil ke database:**
```bat
python pipeline\04_load_results.py
```
**Berhasil jika:** tercetak `Run #1 aktif: … topik, … berita`. Di DBeaver: klik kanan `ketik_media` → Refresh, lalu `SELECT * FROM lda_runs;` menampilkan 1 baris dengan `is_active = 1`.

Jika hasil topik kurang masuk akal (campur aduk), itu normal pada percobaan pertama. Tambahkan kata yang mengganggu ke `pipeline\stopwords_id.txt` (satu kata per baris), lalu ulangi langkah 3b (mulai dari 02) sampai 3e. Catat setiap perubahan untuk laporan.

---

## Langkah 4 — Jalankan aplikasi

Buat akun login (sekali saja):
```bat
python scripts\create_user.py admin --role admin
```
Ketik password (minimal 10 karakter; saat mengetik tidak terlihat, itu normal), ulangi sekali.

Jalankan:
```bat
python serve.py
```
Buka browser ke **http://127.0.0.1:8000** dan masuk dengan akun tadi. (Lain kali cukup klik dua kali `jalankan_aplikasi.bat`. Hentikan dengan Ctrl+C.)

**Berhasil jika** halaman ini terbuka dan berisi data:
- **Dashboard** — jumlah berita, jumlah topik, grafik per bulan
- **Topik** — daftar topik + kata kunci; klik satu topik untuk detail
- **Per Kanal** — tabel warna topik × kanal
- **Per Waktu** — grafik topik per bulan (centang topik lalu Tampilkan)
- **Evaluasi Model** — grafik K vs koherensi
- **Prediksi Topik** — tempel teks berita apa saja, lalu lihat topiknya (memakai model hasil Langkah 3; kalau muncul "Berkas model belum ditemukan", Langkah 3c belum selesai)
- **Berita** — pencarian dan filter topik; klik judul untuk melihat topik berita itu

**Ambil screenshot** tiap halaman ini untuk laporan Bab 4.

---

## Langkah 5 — Deployment

Pilih sesuai kebutuhan, detailnya di `docs\DEPLOY_TANPA_DOCKER.md`:

- **Jalur 1 (laptop):** yang sudah kamu lakukan di Langkah 4 sudah termasuk. Untuk presentasi cukup jalankan `jalankan_aplikasi.bat` dan tunjukkan di browser. Ambil screenshot terminal dan browser sebagai bukti.
- **Jalur 2 (cloud server):** tempatkan di VM Ubuntu agar bisa dibuka dari internet. Ini yang paling kuat untuk penilaian "deployment", tetapi butuh akun penyedia cloud (biasanya perlu kartu) dan bisa berbayar. Konfirmasi dulu ke dosen apakah demo lokal sudah cukup.

Bila memilih Jalur 2, kerjakan persis sesuai panduan itu. Pesan error apa pun, salin lengkap dan kirim ke saya.

---

## Langkah 6 — Laporan

Pakai template dari dosen, isi dengan bahan dari `docs\LAPORAN_OUTLINE.md` dan `docs\ERD.md`. Angka yang harus kamu ambil dari hasil sendiri:

| Bahan | Cara mendapatkan |
|---|---|
| Jumlah baris tiap tabel | `SELECT COUNT(*) FROM nama_tabel;` di DBeaver |
| Jumlah berita terbit | `SELECT COUNT(*) FROM v_berita;` |
| Jumlah dokumen dianalisis, kosakata, K, c_v | Halaman **Evaluasi Model** |
| Grafik K vs koherensi | Screenshot halaman Evaluasi Model |
| Tabel topik + label | Halaman **Topik** |
| Pola per kanal dan per bulan | Halaman **Per Kanal** dan **Per Waktu** |
| ERD | Gambar dari `docs\ERD.md` (tempel kode ke mermaid.live) atau ERD dari DBeaver |

Tafsir pola dari hasilmu sendiri, jangan menyalin contoh. Kutip jurnal/buku yang kamu baca dan verifikasi sendiri.

---

## Jika ada masalah

| Pesan / gejala | Penyebab dan solusi |
|---|---|
| `'python' is not recognized` | Python belum masuk PATH. Pasang ulang dan centang "Add python.exe to PATH". |
| `'pip' ...` / `ModuleNotFoundError` | `(.venv)` belum aktif atau paket belum dipasang. Jalankan `.venv\Scripts\activate` lalu ulang `pip install` Langkah 2. |
| `Access denied for user 'root'` | Password di `.env` salah. Cocokkan dengan password koneksi DBeaver. |
| `Can't connect to MySQL server` | MySQL XAMPP belum Start. |
| `Table '...v_berita' doesn't exist` | Langkah 1 belum lengkap (cek urutan 06 sebelum 05). |
| `v_berita` hasilnya 0 | Cek hitungan `status` di hasil `02_integrity_checks.sql` dan kirim ke saya. |
| `Unknown column 'deleted_at'` | Tabel `posts` tidak punya kolom itu. Kirim hasil `DESCRIBE posts;` ke saya. |
| Pemasangan gensim gagal | Gunakan Python 3.11 atau 3.12 (bukan 3.13). |
| `Sastrawi belum terpasang` | `pip install Sastrawi`. |
| `MemoryError` / komputer macet | Batasi data: `--since`/`--until` atau `--limit` di langkah 01, dan kecilkan `--sweep-sample`. |
| Topik hasil campur aduk | Tambah stopword, coba `--k-list` lain, jalankan ulang 02–04. |
| Prediksi Topik: "gensim belum terpasang" | `pip install -r requirements-model.txt` di lingkungan `(.venv)`. |
| Port 8000 dipakai | Tambah `PORT=8001` di `.env`. |
| Login terus gagal | Pastikan `COOKIE_SECURE=0` di `.env` (diubah 1 hanya setelah HTTPS aktif). Atau reset password: `python scripts\create_user.py admin --reset`. |
| Halaman Topik kosong | Langkah 3e belum berhasil atau belum Refresh. Cek `SELECT * FROM lda_runs;`. |
