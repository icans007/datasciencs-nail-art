"""Bangun notebooks/model_prediksi.ipynb.

Jalankan:  .venv/bin/python notebooks/_build_notebook_model.py
Eksekusi:  cd notebooks && ../.venv/bin/jupyter nbconvert --to notebook --execute --inplace model_prediksi.ipynb
Logika model ada di scripts/model_prediksi.py; notebook ini menampilkan proses, hasil, dan interpretasinya.
"""
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).resolve().parent
cells = []


def md(s):
    cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    cells.append(nbf.v4.new_code_cell(s.strip("\n")))


md(r"""
# Model Prediksi untuk Fitur Aplikasi: The Nail Palace
**Capstone Asah 2026 · Tim A26-CS032 · Data Science (Side Quest)**

> **DATA DUMMY.** 292 reservasi Mar–Okt 2026 yang disusun tim dan disetujui owner. Notebook ini membuktikan **metode** (fitur, split, metrik, perbandingan, ekspor ke aplikasi). Angka metriknya **bukan** performa produksi; jalankan ulang dengan ekspor reservasi aplikasi (FR-15).

| # | Jenis | Target | Fitur aplikasi |
|---|---|---|---|
| 1 | Klasifikasi | Reservasi tidak berjalan (batal / tidak hadir / dijadwalkan ulang) | Badge "perlu konfirmasi ulang" di daftar reservasi admin |
| 2 | Regresi | Durasi riil pengerjaan (menit) | Usulan durasi slot per layanan di katalog |
| 3 | Forecasting | Jumlah reservasi per hari buka | Penanda hari ramai/normal/sepi di kalender reservasi |

Aturan yang dipakai di ketiga model:
- **Hanya informasi saat reservasi dibuat.** Harga yang dibayar, metode bayar, rating, status, dan catatan kejadian (mis. "tdk hadir", "cancel H-1") **tidak** dipakai sebagai fitur.
- **Split waktu:** latih ≤ 31 Agu 2026, uji Sep–Okt 2026 (tidak pernah dilihat saat training). Pemilihan model memakai *repeated K-fold* di data latih saja.
- **Selalu dibandingkan dengan baseline sederhana.** Model hanya dipakai bila mengalahkan baseline.
""")

code(r"""
# Persiapan Google Colab: ambil kode & data dari GitHub (dilewati bila dijalankan lokal).
import os, sys
REPO = "https://github.com/icans007/datasciencs-nail-art.git"  # ganti bila nama repo berbeda
if "google.colab" in sys.modules and not os.path.exists("scripts/model_prediksi.py"):
    if not os.path.exists("/content/datasciencs-nail-art"):
        os.system(f"git clone -q {REPO} /content/datasciencs-nail-art")
    os.chdir("/content/datasciencs-nail-art/notebooks")
print("folder kerja:", os.getcwd())
""")

code(r"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "scripts"))
import model_prediksi as mp

FIG = ROOT / "reports" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False})
pd.set_option("display.width", 200)

b = mp.load_booking()
f = mp.fitur_reservasi(b)
libur = mp.load_libur()
print(len(b), "reservasi |", b.tanggal_layanan.min().date(), "s/d", b.tanggal_layanan.max().date())
""")

md(r"""
## 1. Feature engineering
Fitur dibuat dari kolom yang juga tersedia di ekspor aplikasi (FR-15):

| Fitur | Cara membuat | Alasan |
|---|---|---|
| `log_jeda`, `pesan_mendadak` | jarak hari reservasi dibuat → hari layanan | lead time menentukan peluang berubah rencana |
| `is_sabtu`, `sore`, `jam_mulai` | dari tanggal & jam mulai | Sabtu hari tersibuk (P1) |
| `harga_katalog_rb`, `durasi_katalog`, `harga_variabel` | dari katalog layanan, **bukan** harga dibayar | harga dibayar baru diketahui setelah layanan |
| `kunjungan_sebelumnya`, `pelanggan_baru`, `pernah_gagal` | riwayat customer yang **hari layanannya sudah lewat** saat reservasi dicatat | anti-leakage: hasil reservasi lain baru diketahui setelah hari-H |
| `desain_rumit`, `kuku_pendek` | kata kunci di catatan permintaan customer | desain 3D/charm/karakter diduga menambah durasi |
| `sumber` | `walk_in` → `admin`, WA/IG → `online` | aplikasi hanya punya `source` online/admin |

Setiap model diuji dengan dua set fitur, **dasar** dan **rekayasa**, untuk mengukur pengaruh feature engineering.
""")
code(r"""
f.describe().T[["mean", "min", "max"]].round(2)
""")

md("## 2. Klasifikasi: risiko reservasi tidak berjalan")
code(r"""
t1, i1, y, latih = mp.jalankan_klasifikasi(b, f)
print(i1)
t1
""")
code(r"""
cols = mp.FITUR_KLAS["rekayasa"]; X = f[cols["num"] + cols["cat"]]
fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
for a, nama in zip(ax, ["Logistic Regression", "Random Forest"]):
    m = mp.model_klasifikasi(cols["num"], cols["cat"])[nama].fit(X[latih], y[latih])
    p = m.predict_proba(X[~latih])[:, 1]
    a.hist([p[y[~latih] == 0], p[y[~latih] == 1]], bins=12, label=["berjalan", "tidak berjalan"],
           color=["#9db9d9", "#d9534f"])
    a.set_title(f"{nama}: skor di data uji (Sep–Okt)"); a.set_xlabel("skor risiko"); a.legend()
plt.tight_layout(); plt.savefig(FIG / "m1_skor_risiko.png"); plt.show()
""")
md(r"""
**Interpretasi**
- Kelas positif hanya **13,7%** (40 dari 292), dan data uji hanya punya **14** kasus positif. Karena itu metrik utama adalah **PR-AUC** (lebih jujur dari akurasi untuk kelas tidak seimbang), didampingi ROC-AUC dan *recall/precision* pada 20% skor tertinggi (kapasitas follow-up owner).
- Di CV data latih, LogReg dan Random Forest sedikit di atas baseline (PR-AUC ±0,23–0,29 vs 0,12), tetapi **di data uji Sep–Okt keduanya tidak lebih baik dari baseline** (ROC-AUC < 0,5). Artinya pola yang dipelajari tidak bertahan ke periode berikutnya.
- Feature engineering (riwayat pelanggan, lead time log, Sabtu, sore) **tidak memperbaiki** hasil uji secara berarti.
- Penyebab paling mungkin: di data dummy, status gagal disisipkan tanpa pola kuat terhadap fitur yang tersedia saat reservasi. Ini temuan, bukan kegagalan pipeline.

**Keputusan:** model LogReg tetap diekspor (`risiko_reservasi_model.json`) agar integrasinya siap, tetapi `siap_produksi = false`. Badge hanya dinyalakan setelah dilatih ulang dengan data aplikasi dan lolos gerbang (ROC-AUC uji ≥ 0,65 dan PR-AUC > baseline).
""")

md("## 3. Regresi: durasi riil pengerjaan")
code(r"""
t2, i2, bb, ff = mp.jalankan_regresi(b, f)
print(i2)
t2
""")
code(r"""
cols = mp.FITUR_REG["dasar"]; X = ff[cols["num"] + cols["cat"]]; yy = bb["durasi_menit"].astype(float)
lt = bb["tanggal_layanan"] <= mp.TGL_POTONG
est = mp._SelisihKatalog(mp._pipe(mp.Ridge(alpha=3.0), cols["num"], cols["cat"])).fit(X[lt], yy[lt])
p = est.predict(X[~lt])
fig, ax = plt.subplots(figsize=(5.5, 4.5))
ax.scatter(yy[~lt], X[~lt]["durasi_katalog"] + np.random.default_rng(1).normal(0, 1.5, (~lt).sum()),
           label="baseline katalog", alpha=.6, color="#9db9d9")
ax.scatter(yy[~lt], p, label="Ridge", alpha=.7, color="#2a78d6")
lim = [20, 200]; ax.plot(lim, lim, "k--", lw=.8)
ax.set_xlabel("durasi riil (menit)"); ax.set_ylabel("prediksi (menit)"); ax.legend(); ax.set_title("Data uji Sep–Okt")
plt.tight_layout(); plt.savefig(FIG / "m2_durasi_prediksi.png"); plt.show()
""")
code(r"""
usul = mp.usulan_durasi(bb, ff); usul
""")
md(r"""
**Interpretasi**
- Hanya **128** reservasi punya durasi asli (sisanya diisi estimasi katalog, jadi tidak dipakai sebagai target).
- **Baseline durasi katalog adalah yang terbaik** (MAE uji ±9 menit, 85% dalam ±15 menit). Ridge dan Random Forest tidak mengalahkannya; menambah fitur rekayasa (kata kunci desain, pelanggan baru, Sabtu, sore) juga tidak membantu. Durasi riil di data ini selisihnya kelipatan 15 menit dari katalog dan sebagian besar acak terhadap fitur.
- Karena itu model dipakai sebagai **pendukung keputusan**, bukan pengganti katalog: durasi diusulkan naik +15 menit hanya bila prediksi model ≥ +5 menit **dan** rata-rata riil ≥ +7,5 menit **dan** datanya ≥ 10. Hasilnya hanya **S05 Gel Polish + Nail Art Simple: 90 → 105 menit**, sama dengan temuan P2 di notebook analisis. Layanan dengan n < 10 berstatus "pantau".
""")

md("## 4. Forecasting: jumlah reservasi per hari buka")
code(r"""
d = mp.deret_harian(b, libur)
t3, det3, i3 = mp.jalankan_forecast(d)
print(i3)
t3
""")
code(r"""
fc = mp.prakiraan_ke_depan(d, libur, "dasar")
fig, ax = plt.subplots(figsize=(11, 3.6))
ax.plot(d["tanggal"], d["jumlah"], color="#bbb", lw=.8, label="aktual")
ax.plot(det3["tanggal"], det3["Poisson (dasar)"], color="#2a78d6", lw=1.6, label="Poisson (walk-forward)")
ax.plot(pd.to_datetime(fc["tanggal"]), fc["prakiraan_reservasi"], color="#d9534f", lw=1.6, label="prakiraan ke depan")
ax.axhline(i3["ambang_hari_ramai"], ls=":", color="k", lw=.8, label="ambang ramai (p75)")
ax.set_ylabel("reservasi / hari"); ax.legend(ncol=4, fontsize=8)
plt.tight_layout(); plt.savefig(FIG / "m3_forecast_harian.png"); plt.show()
print("prakiraan:", fc.tanggal.iloc[0], "s/d", fc.tanggal.iloc[-1]); fc.head(12)
""")
md(r"""
**Interpretasi**
- Deret: **174 hari buka** Apr–Okt (Minggu dan hari libur dikeluarkan; Maret dilewati karena hanya ada 1 reservasi), rata-rata ±1,7 reservasi per hari. Evaluasi **walk-forward 8 minggu**: setiap minggu model dilatih ulang hanya dengan data sebelumnya, lalu memprakirakan minggu itu.
- **Poisson dengan fitur hari** paling akurat (MAE ±0,90 reservasi/hari vs 0,99 rata-rata naif dan 1,14 *seasonal naive*; RMSE terendah 1,08) dan menangkap 4 dari 6 hari ramai dengan presisi tertinggi. Rata-rata per hari 8 minggu terakhir hampir setara (MAE 0,91), jadi keunggulannya tipis.
- Fitur rekayasa (tren mingguan, musim wisuda, awal bulan) **memperburuk** prakiraan: tren yang diekstrapolasi dari puncak Juni terlalu agresif untuk deret sependek ini. Model dasar yang dipakai.
- Hasilnya pada dasarnya "Sabtu ramai, hari lain normal". Ini konsisten dengan P1, dan sudah cukup untuk penanda kalender. Prakiraan perlu dihitung ulang mingguan begitu data aplikasi masuk.
""")

md(r"""
## 5. Perbandingan & keterbatasan

| Model | Terbaik di data uji | Mengalahkan baseline? | Status |
|---|---|---|---|
| Klasifikasi risiko | baseline rasio kelas | **Tidak** | Ekspor siap, `siap_produksi = false` |
| Regresi durasi | baseline durasi katalog | **Tidak** | Dipakai sebagai pendukung keputusan (S05 → 105) |
| Forecast harian | Poisson (hari) | **Ya**, tipis | Dipakai untuk penanda kalender |

**Keterbatasan**
1. Data dummy, satu nail artist, 8 bulan. Data uji kecil (76 reservasi, 14 positif; 34 durasi; 46 hari), sehingga selisih metrik antarmodel tidak signifikan.
2. Kanal WA/IG dilebur menjadi `online` agar sesuai aplikasi, sehingga informasi kanal asli hilang.
3. Belum ada satu musim Idulfitri penuh dan libur akhir tahun, jadi pola musiman belum bisa dipelajari.
4. Skor risiko memakai `class_weight=balanced`, jadi hanya bisa dipakai sebagai peringkat, bukan peluang.

**Langkah berikutnya:** setelah ±3 bulan data aplikasi, jalankan `scripts/model_prediksi.py` dengan ekspor FR-15, cek gerbang `siap_produksi`, lalu perbarui file JSON di `output/model/`.
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, HERE / "model_prediksi.ipynb")
print("ok:", HERE / "model_prediksi.ipynb")
