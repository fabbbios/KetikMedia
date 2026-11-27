# Pemetaan Proyek ke RPS Proyek Basis Data (SD221205) dan Deployment Aplikasi (SD221235)

Satu proyek, dua mata kuliah, **dua penekanan berbeda**. Kedua mata kuliah diampu dosen berbeda, jadi **konfirmasikan ke masing-masing dosen** bahwa satu proyek boleh dipakai untuk keduanya, dan tunjukkan tabel penekanan di bawah ini.

## Judul

- **Judul gabungan (disarankan):** *Rancang Bangun Basis Data dan Deployment Aplikasi Web Analisis Topik Pemberitaan Portal KETIK.com Berdasarkan Kanal dan Waktu Publikasi Menggunakan Latent Dirichlet Allocation (LDA)*
- Bila dosen minta judul per mata kuliah:
  - Proyek Basis Data: *Rancang Bangun Sistem Basis Data untuk Analisis Topik Pemberitaan KETIK.com Berdasarkan Kanal dan Waktu Publikasi Menggunakan LDA*
  - Deployment Aplikasi: *Deployment Model LDA Berbasis Browser melalui Data Pipeline ETL untuk Analisis Topik Pemberitaan KETIK.com Berdasarkan Kanal dan Waktu Publikasi*
- Jurnal tetap: *Analisis Topik Pemberitaan Portal KETIK.com Berdasarkan Kanal dan Waktu Publikasi Menggunakan LDA*

## Penekanan per luaran

| | Proyek Basis Data | Deployment Aplikasi | Jurnal / PKL |
|---|---|---|---|
| Pertanyaan | Bagaimana data dirancang, disimpan, diamankan? | Bagaimana model dan data sampai ke pengguna lewat pipeline dan server? | Topik apa dan bagaimana polanya? |
| Inti pembahasan | ER model, skema relasional, SQL, view, indeks, keamanan basis data | Arsitektur ETL → model → produksi, model deployment browser/device, server | Metode LDA, hasil, tafsir topik |
| Bukti utama | ERD, `db/*.sql`, kamus data, hak akses | Diagram pipeline, `pipeline/`, halaman Prediksi, VM/hosting, uji | Tabel topik, grafik, tafsir |

Jangan menyalin paragraf yang sama antar luaran. Bila merujuk luaran lain, sitasi sebagai sumber.

## A. Proyek Basis Data (SD221205): bobot proyek 50%

Indikator 6.1–6.9 dan Sub-CPMK 1–5 sudah dipetakan di `docs/LAPORAN_OUTLINE.md`. Ringkasan bukti: ERD (SCPMK1), skema + foreign key (SCPMK2), view dan query analisis (SCPMK3), Python–MySQL lewat SQLAlchemy (SCPMK4), keamanan basis data (SCPMK5), laporan Bab 1–4 + presentasi (SCPMK6).

## B. Deployment Aplikasi (SD221235)

Komponen nilai: 10% partisipasi, 30% tugas (RTM), 30% UTS, 30% UAS. Proyek ditagih di minggu 9–16: draft penyusunan projek (5%) dan presentasi projek (25%).

| Sub-CPMK (bobot) | Yang dinilai | Bukti di proyek |
|---|---|---|
| **1** (17,5%) Model deployment berbasis browser dan device | Menjelaskan macam-macam model deployment; HTML/JavaScript | Aplikasi berbasis browser (Flask + HTML/CSS/JavaScript, grafik Chart.js). Tata letak responsif sehingga bisa dibuka di browser HP. Di laporan, bandingkan model deployment (browser/web, server/API, batch, device/edge) dan jelaskan mengapa LDA dilayani di server lewat browser. **Deployment "device" (aplikasi di perangkat, edge) tidak diimplementasikan**; bahas sebagai perbandingan, jangan klaim. |
| **2** (32,5%) Proses data pipeline pada deployment model | Konsep ETL, pipeline untuk produksi | Pipeline `pipeline/`: **Extract** (01, SQL dari MySQL), **Transform** (02, pembersihan HTML, tokenisasi, stopword, stemming), **model** (03, LDA + pemilihan K), **Load** (04, ke tabel `lda_*`). Buat diagram alurnya. |
| **3** (22,5%) Merancang dan membuat data pipeline untuk deployment | ETL berbasis browser/device, ETL pada database | `run_all.py` (satu perintah, bisa dijadwalkan), load transaksional dengan run berversi dan satu run aktif, paket artefak model di `pipeline/models/`. **Draft projek (5%)**: kumpulkan Bab 1 + diagram arsitektur. |
| **4** (27,5%) Merancang dan membuat model deployment, ETL hingga produksi | Desain deployment end-to-end, **presentasi projek (25%)** | Arsitektur end-to-end: MySQL → pipeline → `lda_*` → aplikasi Flask (+ halaman **Prediksi Topik**, model dilayani langsung) → server (laptop/VM + nginx). Demo langsung. Keamanan dan privasi di desain (CPMK deployment menyebut privasi, keamanan, integritas data). |

### Hal yang perlu kamu konfirmasi ke dosen Deployment Aplikasi
- Bahan kajian di RPS menyebut TensorFlow, jaringan syaraf tiruan, dan deteksi objek. Proyek ini memakai **LDA (gensim)**, model pembelajaran mesin tanpa pengawasan. Tanyakan apakah model non-TensorFlow diterima. Bahan kajian juga mencantumkan "pembelajaran mesin" secara umum.
- Bentuk "device" yang diharapkan (mis. aplikasi mobile). Bila perlu, jelaskan bahwa akses dilakukan lewat browser perangkat.

## Alur deployment yang bisa dijelaskan saat presentasi

```
MySQL (ketik_media)
   │  Extract: SQL (status PUBLISH, tidak dihapus)
   ▼
Transform: bersihkan HTML → token → stopword → stemming
   ▼
Model: LDA (gensim), pilih K lewat koherensi c_v
   ├── Load: tabel lda_* di MySQL (run aktif)  ──►  dashboard (topik, kanal, waktu, evaluasi)
   └── Artefak model (pipeline/models/)        ──►  halaman Prediksi Topik (inference)
                                                    │
                                      Flask + waitress → nginx → browser (laptop / HP)
```

## Jadwal saran (sesuaikan dengan kalender kuliah)
- Minggu 9–12 (draft projek, 5%): Bab 1, ERD, diagram pipeline, hasil uji pipeline pada sampel.
- Minggu 10–15 (Proyek Basis Data): Bab 2 → Bab 4 bertahap; screenshot setiap hasil.
- Minggu 13–16 (presentasi projek, 25%): demo aplikasi + deployment, cadangan screenshot.
