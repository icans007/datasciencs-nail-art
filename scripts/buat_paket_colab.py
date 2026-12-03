"""Buat colab_bundle.zip: semua file yang dibutuhkan notebook analisis di Google Colab.

Jalankan dari root proyek (setelah clean.py & buat_seed_backend.py):
    python3 scripts/buat_paket_colab.py
Unggah zip ini saat sel persiapan notebook memintanya, atau simpan di Google Drive.
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP = os.path.join(ROOT, "colab_bundle.zip")
ISI = [
    "dataset baru.xlsx",
    "scripts/xlsx_reader.py",
    "output/csv",
    "output/json/ringkasan.json",
    "output/log",
    "output/seed_backend/services.csv",
    "output/seed_backend/jam_operasional.csv",
    "notebooks/analisis_reservasi.ipynb",
]


def main():
    n = 0
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in ISI:
            path = os.path.join(ROOT, rel)
            if not os.path.exists(path):
                raise SystemExit(f"Tidak ada: {rel}. Jalankan clean.py dan buat_seed_backend.py dulu.")
            files = ([os.path.join(dp, f) for dp, _, fs in os.walk(path) for f in fs]
                     if os.path.isdir(path) else [path])
            for f in sorted(files):
                z.write(f, os.path.relpath(f, ROOT))
                n += 1
    print(f"{ZIP}: {n} file, {os.path.getsize(ZIP) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
