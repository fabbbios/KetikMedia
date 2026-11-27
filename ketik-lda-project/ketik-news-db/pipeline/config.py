"""Parameter pipeline LDA di satu tempat. Setiap nilai bisa ditimpa lewat argumen CLI.
Catat nilai yang dipakai di laporan (Bab 2: metodologi) agar penelitian dapat direproduksi."""

# Pembersihan dan praproses
MIN_CHARS = 200          # berita lebih pendek dari ini (setelah dibersihkan) dibuang
MIN_TOKEN_LEN = 3        # token lebih pendek dari 3 huruf dibuang
MIN_DOC_TOKENS = 20      # dokumen dengan token kurang dari ini dibuang
MIN_DF_STEM = 5          # hanya kata yang muncul di >= 5 dokumen yang di-stem (menghemat waktu)

# Kamus
NO_BELOW = 10            # kata harus muncul di >= 10 dokumen
NO_ABOVE = 0.5           # kata yang muncul di > 50% dokumen dibuang
KEEP_N = 50000           # batas ukuran kamus

# Pelatihan
K_LIST = [5, 8, 10, 12, 15, 20]
PASSES = 10
ITERATIONS = 100
CHUNKSIZE = 2000
SEED = 42
SWEEP_SAMPLE = 20000     # jumlah dokumen untuk uji tiap K (0 = semua dokumen)
COH_SAMPLE = 10000       # jumlah dokumen untuk menghitung koherensi c_v

# Keluaran
TOPN_WORDS = 15
MIN_WEIGHT = 0.05        # bobot topik minimal yang disimpan per berita (topik dominan selalu disimpan)
