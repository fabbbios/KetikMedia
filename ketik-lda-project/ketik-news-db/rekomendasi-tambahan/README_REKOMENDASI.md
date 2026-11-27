# Tambahan: analisis topik dan waktu publikasi terbaik

File di folder ini ditambahkan ke proyek `ketik-news-db` yang sudah ada:

| File di sini | Salin ke |
|---|---|
| `db/08_rekomendasi.sql` | `ketik-news-db/db/` |
| `pipeline/05_analisis_publikasi.py` | `ketik-news-db/pipeline/` |
| `tests/test_rekomendasi.py` | `ketik-news-db/tests/` |

## Langkah menjalankan (pemula)
1. **Buat tabel hasil.** Di DBeaver, File → Open File → pilih `08_rekomendasi.sql`, pastikan database `ketik_media` aktif, lalu tekan **Alt+X**. Tabel `rek_info`, `rek_slot`, `rek_topik`, `rek_topik_waktu` akan muncul.
2. **Pastikan model LDA sudah jalan** (ada satu run aktif di `lda_runs`).
3. Buka terminal di folder `pipeline`, aktifkan venv, lalu jalankan:
   ```
   python 05_analisis_publikasi.py
   ```
   Skrip memakai `DATABASE_URL_ADMIN` seperti skrip pipeline lain. Untuk mencoba tanpa menulis ke database: `python 05_analisis_publikasi.py --no-db`.
4. Baca `out_rekomendasi/ringkasan.md`. Tabel lengkapnya ada di file CSV pada folder yang sama dan di tabel `rek_*`.

## Cara membaca hasil
- Ukuran kinerja: `r = ln(1+views) − ln(1+median views kohort)`, kohort = kanal + bulan terbit. `selisih_persen` = berapa persen di atas/bawah norma kohort.
- `rekomendasi = 1` berarti lebih tinggi dari norma secara bermakna (q < 0,05 setelah koreksi Benjamini–Hochberg), `-1` lebih rendah, `0` tidak bermakna.
- Bila uji Kruskal–Wallis (p) di bagian atas ringkasan besar, jangan menyimpulkan ada "jam terbaik".
- Ini analisis observasional: hasilnya keterkaitan, bukan sebab-akibat.

## Asumsi yang perlu kamu cek
- Kolom `posts.views` berisi jumlah pembaca per berita, dan `published_at` tercatat dalam WIB.
- `status = 'PUBLISH'` adalah penanda berita terbit (sama seperti pada `v_berita`).
- Ambang di bagian atas skrip (`MIN_AGE_DAYS=30`, `MIN_N=30`) dapat diubah.

Uji: `pytest tests/test_rekomendasi.py` (5 tes pada data sintetis; semuanya lulus).
