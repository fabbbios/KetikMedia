# Kerangka Laporan Proyek Basis Data (SD221205)

Struktur bab di bawah mengikuti RPS Proyek Basis Data (minggu 10–15, metode PjBL). **Template laporan PjBL dari dosen tetap yang utama**; jika berbeda, ikuti template dosen dan pindahkan isinya. Untuk mata kuliah Deployment Aplikasi, lihat `docs/PEMETAAN_RPS.md`.

| Bab | Isi menurut RPS | Bahan dari proyek ini |
|---|---|---|
| **Bab 1** Pendahuluan | Latar belakang, permasalahan, tujuan, manfaat | Konteks Ketik.com, data 8 tabel, rumusan masalah (lihat bawah) |
| **Bab 2** Metodologi Penelitian | Tahapan kerja | Sumber data, kualitas data, ER model, rancangan tabel `lda_*`, pipeline LDA 01→04, rancangan aplikasi, keamanan, deployment, landasan teori singkat (basis data, LDA, c_v) |
| **Bab 3** Hasil dan Pembahasan | Implementasi dan temuan | Query SQL, view dan indeks, hasil pipeline, grafik K vs koherensi, tabel topik, topik per kanal dan per bulan, screenshot aplikasi, hasil deployment, hasil uji, keterbatasan |
| **Bab 4** Kesimpulan | Kesimpulan | Jawaban atas tiap rumusan masalah, saran |
| Daftar Pustaka, Lampiran | | Kode SQL penting, ERD, kamus data, daftar periksa deployment |

## Rumusan masalah (contoh)
1. Bagaimana merancang basis data relasional untuk menyimpan data berita Ketik.com dan hasil pemodelan topik LDA?
2. Bagaimana topik pemberitaan terdistribusi pada tiap kanal?
3. Bagaimana distribusi topik berubah menurut bulan publikasi?
4. Bagaimana aplikasi web analisis topik diamankan dan di-deploy agar dapat diakses?

## Pemetaan indikator penilaian (6.1–6.9) ke bukti

| Indikator RPS | Bukti di proyek |
|---|---|
| 6.1 Kesesuaian pemilihan topik | Bab 1: urgensi di Ketik Media + keterkaitan dengan SCPMK 1–5 |
| 6.2 Ketepatan rancangan desain sistem/arsitektur | `docs/ERD.md`, diagram arsitektur (data → pipeline → tabel `lda_*` → aplikasi → server) |
| 6.3 Ketepatan implementasi | Basis data berjalan, aplikasi berjalan, hasil `pytest` |
| 6.4 Kompleksitas berpikir | Pipeline LDA, pemilihan K dengan c_v, view analisis kanal × topik × bulan, keamanan |
| 6.5–6.6 Sistematika, tata tulis, kerapian | Ikuti template dosen |
| 6.7 Penguasaan materi | Mampu menjelaskan setiap query, tabel, dan keputusan desain saat presentasi |
| 6.8 Ketepatan waktu | Jadwal per minggu |
| 6.9 Efektivitas presentasi perangkat lunak | Demo langsung aplikasi, dengan cadangan screenshot |

## Pemetaan Sub-CPMK
SCPMK1 ER model → ERD. SCPMK2 relational model → skema, kunci, foreign key. SCPMK3 SQL → view dan query analisis. SCPMK4 Python database → pipeline dan aplikasi Flask (SQLAlchemy). SCPMK5 keamanan → akun berhak minimum, hash password, CSRF, query berparameter, log audit.

## Etika dan privasi
Data dipakai untuk keperluan akademik atas izin tempat magang; hanya berita terbit yang dianalisis; tidak ada data pembaca; data penilaian koreksi (`juru_ketiks`) sengaja tidak dianalisis; akses aplikasi lewat login dan dicatat di log audit. Pastikan izin PT Ketik Media Siber untuk memakai dan menerbitkan hasil analisis.
