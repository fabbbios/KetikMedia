"""Menjalankan seluruh pipeline ETL + LDA berurutan: ambil -> praproses -> latih -> muat.

    python pipeline/run_all.py
    python pipeline/run_all.py --since 2025-01-01 --k-list 8,10,12
    python pipeline/run_all.py --no-stem --k 10

Argumen yang dikenali diteruskan ke skrip yang sesuai. Cocok untuk dijadwalkan (Task Scheduler / cron)
agar hasil model diperbarui berkala. Label topik di outputs/topic_labels.csv tidak ditimpa.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUTES = {  # argumen -> skrip tujuan
    "01_extract_clean.py": {"--since", "--until", "--limit", "--min-chars"},
    "02_preprocess.py": {"--no-stem"},
    "03_train_lda.py": {"--k", "--k-list", "--sweep-sample", "--passes", "--workers"},
    "04_load_results.py": {"--purge-old"},
}
FLAGS = {"--no-stem", "--purge-old"}   # argumen tanpa nilai


def split_args(argv):
    out = {name: [] for name in ROUTES}
    i = 0
    while i < len(argv):
        a = argv[i]
        target = next((n for n, opts in ROUTES.items() if a in opts), None)
        if target is None:
            raise SystemExit(f"Argumen tidak dikenal: {a}")
        out[target].append(a)
        if a not in FLAGS:
            i += 1
            if i >= len(argv):
                raise SystemExit(f"Argumen {a} butuh nilai.")
            out[target].append(argv[i])
        i += 1
    return out


def main():
    plan = split_args(sys.argv[1:])
    for script, args in plan.items():
        print(f"\n=== {script} {' '.join(args)}")
        if subprocess.call([sys.executable, str(HERE / script), *args]) != 0:
            raise SystemExit(f"Gagal pada {script}. Pipeline dihentikan.")
    print("\nSelesai. Muat ulang aplikasi tidak perlu; buka halaman Evaluasi Model untuk melihat run baru.")


if __name__ == "__main__":
    main()
