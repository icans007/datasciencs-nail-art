"""Bangun notebooks/analisis_reservasi.ipynb dari sel-sel di file ini.

Jalankan:  .venv/bin/python notebooks/_build_notebook.py
Lalu eksekusi: .venv/bin/jupyter nbconvert --to notebook --execute --inplace notebooks/analisis_reservasi.ipynb
Sumber kebenaran isi notebook adalah file ini (supaya diff mudah direview).
"""
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).resolve().parent
cells = []

# Jawaban & interpretasi. Ditulis dari hasil eksekusi notebook (data dummy v2, 292 booking).
# Bila data berubah (mis. dijalankan dengan ekspor aplikasi), angka di sel kode akan berubah,
# sementara teks ini perlu diperbarui manual.
ANS = {}
ANS["P1"] = r"""
**Jawaban P1**
- **Sabtu** menampung **28%** booking (83), hampir dua kali hari kerja (32–46 per hari). Minggu hanya 1 booking (BK-0141, tanggalnya masih `perlu_dicek`), sesuai dengan studio yang tutup di hari Minggu.
- **Jam mulai favorit** adalah **13:00** (72 booking, 25%), disusul 15:00 (52) dan 10:00 (46). Slot terpadat: **Sabtu 13:00** (21). Jam 11:00 jarang dipakai (8), karena layanan lebih dari 60 menit yang mulai jam 11:00 akan menabrak istirahat 12:00. Jam 18:00 hampir kosong, karena hanya layanan ≤60 menit yang muat sebelum tutup.
- **Tren bulanan:** naik dari April (26) ke puncak **Juni (52)**, stabil Juli–Agustus (49), turun September (33), lalu naik lagi Oktober (43). Paket wisuda/bridal (8 booking) muncul di Juni dan Oktober, bertepatan dengan musim wisuda.

**Untuk aplikasi:**
- Semua jam favorit sudah ada di grid 30 menit dari 10:00, jadi `SLOT_STEP_MINUTES` tidak perlu diubah.
- Frontend bisa menandai **Sabtu sebagai hari ramai** dan menganjurkan booking H-3, sesuai catatan jam operasional owner.
- Seed demo dibuat dengan kepadatan Sabtu ±2× hari kerja, terpusat di 13:00–15:00.
"""
ANS["P2"] = r"""
**Jawaban P2**
- **96,6%** booking (282 dari 292) sudah sesuai aturan slot aplikasi. Sisanya 10 booking: 4 tanpa durasi, 3 melewati jam istirahat, 2 lewat jam tutup, dan 1 di hari Minggu. Booking seperti ini akan **ditolak** oleh `GET /availability` / `POST /bookings`, dan memang itulah kekacauan pencatatan manual yang ingin dicegah.
- **Grid 30 menit:** 100% jam mulai jatuh di :00 atau :30, jadi `SLOT_STEP_MINUTES = 30` sudah sesuai.
- **Durasi**, dihitung dari 128 booking yang durasinya asli:
  - 68% selesai dalam durasi katalog;
  - **83,6%** selesai dalam katalog + jeda 15 menit;
  - **100%** selesai dalam katalog + 30 menit.
- **Layanan yang bukti lebih lamanya cukup kuat** hanya **Gel Polish + Nail Art Simple (S05)**: median 97,5 menit dan p75 120 menit, padahal katalog 90 menit. 5 dari 16 booking melebihi katalog + 15. Usulan: **105 menit** (perlu konfirmasi owner).
  - Layanan lain dipertahankan.
  - Layanan dengan data riil < 10, misalnya S13 Remove Extension (median 60 vs katalog 45, n = 5), dipantau lagi dengan data aplikasi.
- **Kapasitas** per hari aktif: median 2 booking (maksimum 4). Utilisasi median **36%**, p90 62%, maksimum 81%, jadi satu artist belum pernah benar-benar penuh. Sabtu paling padat, dengan median 44%.
- **Jarak antar booking:** dari 117 pasangan booking berurutan, 2 tumpang tindih dan 5 tanpa jeda sama sekali (0 menit).

**Untuk aplikasi:**
- `SLOT_STEP_MINUTES` 30 dan `BOOKING_BUFFER_MINUTES` 15 sesuai dengan data.
- Jeda 15 menit akan menolak 5 pola *back-to-back* yang dulu dilakukan owner secara manual. Ini *trade-off* yang perlu dijelaskan ke owner: diterima, atau buffer diturunkan bila owner memang biasa langsung lanjut.
- Usulan durasi per layanan ada di `durasi_layanan.csv`.
"""
ANS["P3"] = r"""
**Jawaban P3**
- Di pencatatan manual (v2), **15 dari 300 baris (5%)** ditandai bentrok. Setelah ditelusuri, ada **15 kasus**:
  - **8 input dobel**: booking yang sama tercatat dua kali;
  - **2 tumpang tindih jam**;
  - **5 booking berikutnya mulai tepat saat booking sebelumnya selesai** (jeda 0).
- **Sabtu** menyumbang **6 dari 15** kasus. Hari paling ramai adalah hari paling rawan bentrok, sesuai cerita owner saat interview.
- 15 kasus dalam ±8 bulan berarti ±0,5 kasus per minggu, sedangkan owner menyebut 1–4 kali per minggu. Dengan kata lain, data dummy cenderung **konservatif**.

**Untuk aplikasi:**
- Ke-15 kasus menjadi `skenario_uji_bentrok.csv` (UJI-BENTROK-01 s.d. 15). Hasil yang diharapkan: permintaan kedua ditolak `409 SLOT_UNAVAILABLE`, termasuk saat dikirim serentak.
- Kasus input dobel juga cocok untuk menguji *double submit* di frontend.
"""
ANS["P4"] = r"""
**Jawaban P4**
- Lead time: median **3 hari**, 90% booking ≤ 13 hari, maksimum 60 hari. Artinya **100%** booking berada dalam `MAX_ADVANCE_DAYS = 60`.
- **23%** booking dibuat di hari H, tetapi hampir seluruhnya walk-in (100% walk-in adalah hari H). Untuk WhatsApp/Instagram, booking di hari H hanya 9–11%.
- Booking hari Sabtu dipesan dengan median 3 hari sebelumnya, dibanding 2 hari untuk hari lain. Anjuran H-3 untuk Sabtu sejalan dengan pola ini.
- Paket wisuda/bridal **tidak** dipesan jauh hari di data dummy (median kategori paket 1 hari, maksimum 14). Ini berbeda dari dugaan awal, dan perlu dikonfirmasi owner karena dalam kenyataan biasanya dipesan lebih awal.

**Untuk aplikasi:**
- `MAX_ADVANCE_DAYS = 60` cukup, bahkan longgar.
- Booking di hari yang sama lewat website sebaiknya tetap diizinkan selama slot masih tersedia, karena ±10% kebutuhan WhatsApp/Instagram berupa booking hari H.
- `CANCEL_MIN_HOURS_BEFORE` belum bisa ditentukan dari data dummy, karena data tidak mencatat jam pemesanan. Pakai default 0, lalu evaluasi dengan `lead_time_hours` dari aplikasi.
"""
ANS["P5"] = r"""
**Jawaban P5**
- `no_show_rate` (definisi dashboard) = **5,3%**: 14 dari 266, 95% CI 3,2–8,6%.
  - Batal 5,5% dan dijadwalkan ulang 3,4%, sehingga total **13,7%** booking tidak berjalan sesuai jadwal awal.
  - Customer yang tidak hadir menghilangkan ±**23,5 jam kerja** (5,5% dari menit yang terpakai).
- **Indikasi pola:**
  - Booking dari **Instagram** punya no-show lebih tinggi (12,3%, CI 6,6–21,8%) dibanding WhatsApp (3,4%, CI 1,4–7,6%). Walk-in 0%.
  - Booking hari H jarang no-show (1,5%), dibanding booking yang dipesan ≥1 hari sebelumnya (6–7%).
  - Interval kepercayaannya masih bertumpuk, jadi ini **indikasi, bukan kesimpulan**.
- Per hari dan per kategori, semua kelompok kecil dan intervalnya lebar, sehingga tidak disimpulkan.

**Untuk aplikasi:**
- Status `no_show`, `cancelled` (alasan wajib), dan fitur jadwal ulang sudah tersedia di backend.
- Baseline 5,3% disimpan di `baseline_metrik.json`.
- *Pengembangan lanjutan* (di luar scope MVP): pengingat H-1 untuk booking yang dipesan ≥1 hari sebelumnya, terutama yang berasal dari Instagram.
- Catatan: di data dummy, booking yang tidak hadir umumnya tidak punya harga. Aplikasi mengatasinya dengan `total_price` yang disalin saat booking.
"""
ANS["P6"] = r"""
**Jawaban P6**
- **Layanan teratas:** Gel Polish + Nail Art Simple (49), Gel Polish + Nail Art Full (47), Gel Polish Polos (41). Kategori gel polish + nail art menyumbang **58%** booking.
- **Kesesuaian harga.** Dari 234 harga asli: **82,9%** dalam rentang katalog, 10,3% di atas, 6,8% di bawah. Layanan berharga tetap pun bervariasi (Manicure + Pedicure hanya 50% sesuai, Manicure Basic 69%), yang menandakan ada diskon atau tambahan yang tidak tercatat.
- **Layanan berkisaran.** Harga riilnya umumnya **di atas harga minimum** (mis. S05 median Rp175.000, sama dengan harga maksimum; S06 Rp225.000). Kalau `price` = harga minimum, `revenue_completed` di dashboard akan tercatat **±9% lebih rendah** dari harga riil.

**Untuk aplikasi:**
- `price` = harga minimum aman untuk customer, karena tidak ada kejutan harga lebih murah dari yang tampil. Tambahkan label **"mulai dari"** dan kisaran harga di deskripsi.
- Sampaikan ke owner bahwa pendapatan di dashboard adalah **estimasi bawah**.
- Kalau owner perlu mencatat harga akhir per reservasi, tim backend perlu menambah kemampuan mengubah `total_price` (saat ini nilainya hanya disalin dari `price`).
- Urutan katalog: gel polish dan nail art di posisi teratas.
"""
ANS["P7"] = r"""
**Jawaban P7**
- **WhatsApp 56,5%** (165), **Instagram 28,4%** (83), **walk-in 15,1%** (44). Semuanya reservasi manual, jadi baseline `online_booking_ratio` = **0%**.
- Tingkat selesai: walk-in 100%, WhatsApp 87%, **Instagram 77%** (paling rendah, sejalan dengan temuan P5).

**Untuk aplikasi:**
- Reservasi dari WhatsApp/Instagram/walk-in diinput owner sebagai `source = admin`. Kenaikan `online_booking_ratio` di dashboard menjadi indikator adopsi website.
- Pasang tautan website di bio Instagram dan di template balasan WhatsApp, karena **85%** customer sudah datang dari kanal digital.
"""
ANS["SENS"] = r"""
**Interpretasi uji sensitivitas**
- **Stabil.** Porsi Sabtu, lead time, grid 30 menit, kesesuaian harga, dan `no_show_rate` hanya bergeser ≤1 poin persen saat baris bertanggal hasil perbaikan dikeluarkan (no-show 5,2% vs 5,3%). Jadi temuan P1, P2, P4, P5, dan P6 **kokoh** terhadap perbaikan tanggal.
- **Turun drastis.** `no_show_rate` dan `cancel_rate` anjlok (ke 0,9% dan 2,1%) saat baris berharga estimasi dikeluarkan. Ini **bukan** tanda temuannya rapuh: booking yang tidak hadir atau batal memang tidak punya harga transaksi, sehingga harganya diisi estimasi. Filter itu bias untuk metrik status dan tidak dipakai. Metrik status tetap dihitung dari semua baris.
- **Filter "hanya baris tanpa flag"** otomatis membuat harga 100% dalam rentang, karena baris berflag harga di luar katalog ikut terbuang. Filter ini hanya dipakai sebagai pembanding, bukan dasar kesimpulan.
"""
ANS["KESIMPULAN"] = r"""
**Validasi parameter backend**

| Parameter | Nilai | Bukti | Kesimpulan |
|---|---|---|---|
| `SLOT_STEP_MINUTES` | 30 | 100% jam mulai di grid 30 menit dari 10:00 | ✅ Sesuai |
| `BOOKING_BUFFER_MINUTES` | 15 | 83,6% durasi riil ≤ katalog + 15; 100% ≤ katalog + 30 | ✅ Sesuai. Usulkan S05 90 → 105 menit; jelaskan ke owner bahwa 5 pola *back-to-back* lama akan ditolak |
| `MAX_ADVANCE_DAYS` | 60 | Lead time maksimum 60 hari, p90 13 hari | ✅ Sesuai |
| Jam operasional & istirahat | 10–19, istirahat 12–13 (Jumat 11:30) | 96,6% booking sudah patuh; 10 sisanya adalah kasus pencatatan manual | ✅ Sesuai |
| Satu `price` per layanan | harga minimum | 83% harga riil dalam rentang; pendapatan tercatat −9% | ⚠️ Perlu persetujuan owner + label "mulai dari" |

**Jawaban singkat P1–P7**
1. **P1.** Permintaan terpadat ada di Sabtu (28%) dan jam 13:00 (25%), dengan puncak bulanan di Juni.
2. **P2.** Satu artist rata-rata hanya terpakai 36% per hari. Durasi katalog sudah cocok, kecuali S05.
3. **P3.** Ada 15 kasus bentrok di pencatatan manual (8 input dobel), paling banyak di hari Sabtu. Semuanya dijadikan skenario uji.
4. **P4.** Lead time median 3 hari dan 100% ≤ 60 hari. Booking hari H didominasi walk-in.
5. **P5.** `no_show_rate` 5,3%, dan 13,7% booking tidak berjalan sesuai jadwal awal. Ada indikasi no-show lebih tinggi dari Instagram.
6. **P6.** Gel polish + nail art = 58% booking. Harga riil layanan berkisaran umumnya di atas harga minimum.
7. **P7.** 85% reservasi datang lewat WhatsApp/Instagram, dan baseline `online_booking_ratio` = 0%.

**Serah terima ke tim** (lihat bagian 7): `validasi_parameter_slot.json`, `durasi_layanan.csv`, `kepadatan_hari_jam.csv`, `skenario_uji_bentrok.csv`, dan `baseline_metrik.json`. Setelah aplikasi dipakai, jalankan ulang notebook dengan `SUMBER = "aplikasi"` untuk membandingkan hasilnya dengan baseline dummy ini.
"""


def md(s):
    for k, v in ANS.items():
        s = s.replace("{{" + k + "}}", v.strip("\n"))
    cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    cells.append(nbf.v4.new_code_cell(s.strip("\n")))


# =============================================================================
md(r"""
# Analisis Reservasi The Nail Palace

**Capstone Asah 2026 (Dicoding x GoTo) · Tim A26-CS032 · Data Science**

> **Sumber data:** data reservasi disusun tim berdasarkan flow bisnis The Nail Palace dan **disetujui langsung oleh owner**. Studio dijalankan sendiri oleh owner, sehingga pencatatan data belum menjadi kebutuhan; data inilah yang dipakai sebagai acuan. Katalog layanan, harga, dan jam operasional adalah fakta usaha. Hasil analisis dipakai sebagai **masukan desain dan pengujian aplikasi reservasi**.

**Tujuan.** Menjawab pertanyaan bisnis P1–P7 dari [docs/01_masalah_dan_pertanyaan.md](../docs/01_masalah_dan_pertanyaan.md). Hasilnya dipakai untuk memvalidasi aturan yang sudah ditetapkan di backend aplikasi (`backend-nail-art-app`):

| Parameter backend | Nilai |
|---|---|
| `SLOT_STEP_MINUTES` | 30 |
| `BOOKING_BUFFER_MINUTES` | 15 |
| `MAX_ADVANCE_DAYS` | 60 |
| 1 artist, durasi kelipatan 15, satu `price` per layanan | |

**Isi notebook**
1. Persiapan & pemuatan data
2. Ringkasan data wrangling
3. EDA umum
4. P1–P7
5. Uji ketepatan & sensitivitas
6. Kesimpulan
7. Ekspor hasil untuk tim

Notebook ini bisa dijalankan ulang dengan **data reservasi asli dari aplikasi** (ekspor `GET /admin/export/bookings.csv`): cukup ganti `SUMBER` di bagian 1.
""")

md(r"""
## 1. Persiapan & pemuatan data

**Menjalankan notebook**

| Lingkungan | Cara |
|---|---|
| **Lokal** (Jupyter / VS Code) | `.venv/bin/jupyter lab notebooks/analisis_reservasi.ipynb` dari root proyek. Data dibaca langsung dari folder `output/` |
| **Google Colab** | 1. Di root proyek, jalankan `python3 scripts/buat_paket_colab.py` untuk membuat `colab_bundle.zip`<br>2. Buka [colab.research.google.com](https://colab.research.google.com) → *File › Upload notebook* → pilih `notebooks/analisis_reservasi.ipynb`<br>3. Jalankan sel di bawah, lalu unggah `colab_bundle.zip` saat diminta. Atau simpan zip di Google Drive dan set `PAKAI_DRIVE = True`<br>4. *Runtime › Run all*. Hasil analisis bisa diunduh di sel terakhir |

Colab sudah menyediakan pandas, numpy, matplotlib, dan seaborn, jadi tidak perlu instalasi tambahan.
""")
code(r"""
# Persiapan lingkungan: lokal atau Google Colab
import sys
import zipfile
from pathlib import Path

DI_COLAB = "google.colab" in sys.modules
PAKAI_DRIVE = False                                     # Colab: True bila zip disimpan di Google Drive
DRIVE_ZIP = "/content/drive/MyDrive/nail-art/colab_bundle.zip"

if DI_COLAB:
    ROOT = Path("/content/nail-art")
    if not (ROOT / "output" / "csv" / "booking.csv").exists():
        if PAKAI_DRIVE:
            from google.colab import drive
            drive.mount("/content/drive")
            zip_path = Path(DRIVE_ZIP)
        else:
            from google.colab import files
            print("Unggah colab_bundle.zip (dibuat dengan: python3 scripts/buat_paket_colab.py)")
            unggahan = files.upload()
            zip_path = Path("/content") / next(iter(unggahan))
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(ROOT)
else:
    ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()

assert (ROOT / "output" / "csv" / "booking.csv").exists(), f"Data tidak ditemukan di {ROOT}/output/csv"
print(f"Lingkungan: {'Google Colab' if DI_COLAB else 'lokal'} | ROOT = {ROOT}")
""")
code(r"""
import json
import math

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns

DATA = ROOT / "output" / "csv"
FIG = ROOT / "reports" / "figures"
OUT = ROOT / "output" / "analisis"
FIG.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))

# Parameter yang berlaku di backend aplikasi (backend-nail-art-app, PRD bagian konfigurasi)
APP = {"SLOT_STEP_MINUTES": 30, "BOOKING_BUFFER_MINUTES": 15, "MAX_ADVANCE_DAYS": 60}
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MENEMPATI_SLOT = ["selesai", "tidak_hadir"]   # status yang benar-benar memakai slot

# Gaya grafik: palet referensi dataviz (biru satu seri, ramp biru sekuensial, teks netral)
BIRU, ORANYE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
TEKS, TEKS2, GRID, SURF = "#0b0b0b", "#52514e", "#e6e5e0", "#fcfcfb"
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 140, "savefig.bbox": "tight",
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.edgecolor": GRID, "axes.labelcolor": TEKS2, "axes.titlecolor": TEKS,
    "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlelocation": "left",
    "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "xtick.color": TEKS2, "ytick.color": TEKS2, "font.size": 9.5,
    "legend.frameon": False,
})
SEQ = sns.blend_palette(["#cde2fb", "#6da7ec", "#2a78d6", "#184f95", "#0d366b"], as_cmap=True)


def simpan(nama):
    # Simpan grafik ke reports/figures lalu tampilkan.
    plt.savefig(FIG / f"{nama}.png")
    plt.show()


def wilson(k, n, z=1.96):
    # Interval kepercayaan 95% Wilson untuk proporsi k/n.
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def ke_menit(s):
    if pd.isna(s):
        return np.nan
    h, m = str(s).split(":")
    return int(h) * 60 + int(m)
""")

md(r"""
`load_data()` menyatukan dua sumber ke satu skema:
- `"dummy"`: hasil pipeline `scripts/clean.py` (`output/csv/booking.csv`).
- `"aplikasi"`: ekspor reservasi aplikasi (FR-15), dengan pemetaan status `completed → selesai`, `cancelled → batal`, `no_show → tidak_hadir`, dan `source` sebagai kanal (`online` / `admin`).
""")
code(r"""
STATUS_APP = {"completed": "selesai", "cancelled": "batal", "no_show": "tidak_hadir",
              "confirmed": "dikonfirmasi", "pending": "menunggu"}


def dari_ekspor_aplikasi(df):
    # Petakan kolom ekspor GET /admin/export/bookings.csv ke skema analisis.
    start = pd.to_datetime(df["start_at"], utc=True).dt.tz_convert("Asia/Jakarta").dt.tz_localize(None)
    end = pd.to_datetime(df["end_at"], utc=True).dt.tz_convert("Asia/Jakarta").dt.tz_localize(None)
    created = pd.to_datetime(df["created_at"], utc=True).dt.tz_convert("Asia/Jakarta").dt.tz_localize(None)
    status = df["status"].map(STATUS_APP)
    out = pd.DataFrame({
        "booking_id": df["booking_id"],
        "customer_id": df["customer_ref"],
        "tanggal_catat": created.dt.normalize(),
        "tanggal_layanan": start.dt.normalize(),
        "jam_mulai": start.dt.strftime("%H:%M"),
        "jam_selesai": end.dt.strftime("%H:%M"),
        "jeda_hari": (df["lead_time_hours"] // 24).astype("Int64"),
        "service_id": df["service_id"],
        "nama_layanan": df["service_name"],
        "kategori_layanan": df["service_category"],
        "durasi_menit": df["duration_minutes"],
        "harga": df["total_price"],
        "kanal": df["source"],
        "status": status,
        "pendapatan": np.where(status == "selesai", df["total_price"], 0),
    })
    for k in ("status_harga", "status_tanggal", "status_tanggal_catat", "status_durasi"):
        out[k] = "asli"
    out["flags"] = ""
    return out


def load_data(sumber="dummy", path=None):
    if sumber == "dummy":
        b = pd.read_csv(DATA / "booking.csv", keep_default_na=True)
        b["tanggal_catat"] = pd.to_datetime(b["tanggal_catat"])
        b["tanggal_layanan"] = pd.to_datetime(b["tanggal_layanan"])
    elif sumber == "aplikasi":
        b = dari_ekspor_aplikasi(pd.read_csv(path))
    else:
        raise ValueError("sumber harus 'dummy' atau 'aplikasi'")
    b["flags"] = b["flags"].fillna("")
    b["hari"] = pd.Categorical(b["tanggal_layanan"].dt.dayofweek.map(dict(enumerate(HARI))), HARI, ordered=True)
    b["bulan"] = b["tanggal_layanan"].dt.to_period("M")
    b["mulai_m"] = b["jam_mulai"].map(ke_menit)
    b["selesai_m"] = b["jam_selesai"].map(ke_menit)
    b["jam"] = (b["mulai_m"] // 60).astype("Int64")
    return b.sort_values(["tanggal_layanan", "mulai_m"]).reset_index(drop=True)


SUMBER = "dummy"     # ganti ke "aplikasi" + path ekspor CSV setelah aplikasi dipakai
b = load_data(SUMBER)
layanan = pd.read_csv(DATA / "layanan.csv")
jam = pd.read_csv(DATA / "jam_operasional.csv")
libur = pd.read_csv(DATA / "hari_libur.csv", parse_dates=["tanggal"])
ringkasan = json.loads((ROOT / "output" / "json" / "ringkasan.json").read_text())

JAM = {r.hari: dict(buka=r.buka, open=ke_menit(r.jam_buka), close=ke_menit(r.jam_tutup),
                    ist_a=ke_menit(r.istirahat_mulai), ist_b=ke_menit(r.istirahat_selesai),
                    efektif=r.menit_efektif) for r in jam.itertuples()}
LIBUR = set(libur["tanggal"].dt.normalize())
print(f"Jenis data : {ringkasan['jenis_data']}")
print(f"Booking    : {len(b)} baris, {b.tanggal_layanan.min():%d %b %Y} – {b.tanggal_layanan.max():%d %b %Y}")
print(f"Layanan    : {len(layanan)} | hari libur: {len(libur)}")
b.head(3)
""")

md(r"""
Uji kecil pemetaan ekspor aplikasi memakai **2 baris contoh sintetis** (bukan data aplikasi), untuk memastikan `load_data("aplikasi")` siap dipakai nanti.
""")
code(r"""
contoh_ekspor = pd.DataFrame({
    "booking_id": ["u1", "u2"], "status": ["completed", "no_show"], "source": ["online", "admin"],
    "service_id": ["s1", "s2"], "service_name": ["Gel Polish Polos", "Cat Eye / Chrome"],
    "service_category": ["gel_polish", "nail_art"], "artist_id": ["a1", "a1"],
    "start_at": ["2027-01-09T13:00:00+07:00", "2027-01-09T15:00:00+07:00"],
    "end_at": ["2027-01-09T14:00:00+07:00", "2027-01-09T16:30:00+07:00"],
    "duration_minutes": [60, 90], "total_price": [100000, 170000],
    "created_at": ["2027-01-06T09:00:00+07:00", "2027-01-08T20:00:00+07:00"],
    "lead_time_hours": [76, 19], "customer_ref": ["ab12", "cd34"],
})
uji = dari_ekspor_aplikasi(contoh_ekspor)
assert list(uji["status"]) == ["selesai", "tidak_hadir"] and list(uji["jam_mulai"]) == ["13:00", "15:00"]
assert list(uji["pendapatan"]) == [100000, 0] and list(uji["jeda_hari"]) == [3, 0]
uji[["booking_id", "tanggal_layanan", "jam_mulai", "jam_selesai", "status", "kanal", "jeda_hari", "pendapatan"]]
""")

# =============================================================================
md(r"""
## 2. Ringkasan data wrangling

Detail aturan ada di [README](../README.md) dan `scripts/clean.py`. Bagian ini hanya merangkum dan membuktikan hasilnya.

| Tahap | Yang dilakukan |
|---|---|
| **Gathering** | `dataset baru.xlsx` (v2): data dummy yang disetujui owner, 7 sheet. Diekstrak dengan pembaca xlsx stdlib (`scripts/xlsx_reader.py`) |
| **Assessing** | Setiap baris diberi `flag_kualitas`: tanggal tidak logis/tertukar, duplikat, harga kosong/salah skala, metode bayar kosong, jadwal bentrok, di luar jam buka |
| **Cleaning** | Format ISO, enum snake_case, tanggal tertukar diperbaiki (tukar hari↔bulan bila logis), 8 duplikat dihapus, harga kosong diisi harga katalog (ditandai), flag dihitung ulang |
| **Validasi** | `scripts/validate.py`: 36 cek (ID unik, enum, tanggal, pendapatan = ringkasan, CSV = JSON) |

Masalah-masalah ini **sengaja ada di data dummy**, karena memang meniru pencatatan manual yang dikeluhkan owner. Jadi hasil assessing sekaligus menjadi bukti masalah.
""")
code(r"""
from xlsx_reader import read_workbook

v2 = pd.DataFrame(read_workbook(str(ROOT / "dataset baru.xlsx"))["booking"])
flag_v2 = v2["flag_kualitas"].str.split(",").explode().str.strip()
flag_v2 = flag_v2[flag_v2 != ""]
perubahan = pd.read_csv(ROOT / "output" / "log" / "perubahan.csv")
dihapus = pd.read_csv(ROOT / "output" / "log" / "booking_dihapus.csv")

kualitas = pd.DataFrame({
    "indikator": ["Baris booking", "Baris dengan ≥1 masalah kualitas", "Kasus jadwal bentrok (flag)",
                  "Duplikat (input dobel)", "Masalah tanggal (tidak logis / tertukar / di luar periode)", "Harga kosong / salah skala",
                  "Metode bayar kosong (status selesai)"],
    "v2 (mentah)": [len(v2), (v2["flag_kualitas"].str.strip() != "").sum(),
                    v2["flag_kualitas"].str.contains("jadwal_bentrok").sum(),
                    v2["flag_kualitas"].str.contains("kemungkinan_duplikat").sum(),
                    v2["flag_kualitas"].str.contains("tanggal_").sum(),
                    v2["flag_kualitas"].str.contains("harga_kosong|harga_skala").sum(),
                    v2["flag_kualitas"].str.contains("pembayaran_kosong").sum()],
    "bersih": [len(b), (b["flags"] != "").sum(), b["flags"].str.contains("jadwal_bentrok").sum(), 0,
               (b["status_tanggal"] == "perlu_dicek").sum(),
               "ditandai (estimasi katalog)", "ditandai (belum_tercatat)"],
})
print(f"Perubahan nilai tercatat: {len(perubahan)} | baris dihapus: {len(dihapus)} "
      f"({', '.join(dihapus['alasan'].value_counts().index)})")
kualitas
""")

# =============================================================================
md("## 3. EDA umum")
code(r"""
fig, axes = plt.subplots(2, 2, figsize=(11, 7))

st = b["status"].value_counts()
ax = axes[0, 0]
ax.barh(st.index[::-1], st.values[::-1], color=BIRU, height=0.6)
for i, v in enumerate(st.values[::-1]):
    ax.text(v + 3, i, f"{v} ({v/len(b):.0%})", va="center", color=TEKS2)
ax.set_title("Status booking"); ax.grid(axis="y", visible=False); ax.set_xlim(0, st.max() * 1.25)

kat = b["kategori_layanan"].value_counts()
ax = axes[0, 1]
ax.barh(kat.index[::-1], kat.values[::-1], color=BIRU, height=0.6)
ax.set_title("Booking per kategori layanan"); ax.grid(axis="y", visible=False)

ax = axes[1, 0]
dur = b["durasi_menit"].dropna().astype(int).value_counts().sort_index()
ax.bar(dur.index.astype(str), dur.values, color=BIRU, width=0.7)
ax.set_title("Durasi layanan (menit)"); ax.set_xlabel("menit"); ax.set_ylabel("booking")
ax.grid(axis="x", visible=False)

mingguan = b.set_index("tanggal_layanan").resample("W-MON")["booking_id"].count()
mingguan = mingguan[mingguan.index >= "2026-04-06"]          # Maret hanya 1 booking
ax = axes[1, 1]
ax.plot(mingguan.index, mingguan.values, color=BIRU, linewidth=2)
ax.set_title("Booking per minggu"); ax.set_ylabel("booking")
ax.tick_params(axis="x", rotation=30)
plt.tight_layout()
simpan("eda_umum")
print(f"Rata-rata {mingguan.mean():.1f} booking/minggu (Apr–Okt); "
      f"pelanggan unik {b.customer_id.nunique()}, berulang (≥2 booking) {(b.customer_id.value_counts() >= 2).sum()}")
""")

# =============================================================================
md(r"""
## 4. Menjawab pertanyaan bisnis

### P1. Kapan permintaan slot paling tinggi?
Permintaan dihitung dari **semua booking**, termasuk yang batal, karena setiap booking adalah permintaan slot.
""")
code(r"""
heat = (b.pivot_table(index="hari", columns="jam", values="booking_id", aggfunc="count", observed=False)
          .reindex(index=HARI[:6]).fillna(0).astype(int))
fig, ax = plt.subplots(figsize=(9, 3.6))
sns.heatmap(heat, cmap=SEQ, annot=True, fmt="d", linewidths=2, linecolor=SURF, cbar=False, ax=ax,
            annot_kws={"fontsize": 9})
ax.set_title("P1 · Jumlah booking per hari × jam mulai")
ax.set_xlabel("jam mulai"); ax.set_ylabel(""); ax.grid(False)
ax.set_xticklabels([f"{int(c):02d}:00" for c in heat.columns], rotation=0)
ax.tick_params(axis="y", rotation=0)
simpan("p1_heatmap_hari_jam")

per_hari = b["hari"].value_counts().reindex(HARI)
per_hari_df = pd.DataFrame({"booking": per_hari, "porsi": (per_hari / len(b)).round(3)})
per_jam = b["jam"].value_counts().sort_index()
print("Per hari:\n", per_hari_df.to_string())
print("\nPer jam mulai:", per_jam.to_dict())
""")
code(r"""
bulanan = b.groupby("bulan").agg(booking=("booking_id", "count"),
                                 bridal_wisuda=("service_id", lambda s: (s == "S15").sum()))
fig, ax = plt.subplots(figsize=(8, 3))
ax.bar(bulanan.index.astype(str), bulanan["booking"], color=BIRU, width=0.6)
for i, v in enumerate(bulanan["booking"]):
    ax.text(i, v + 1, str(v), ha="center", color=TEKS2)
ax.set_title("P1 · Booking per bulan"); ax.grid(axis="x", visible=False)
ax.set_ylim(0, bulanan["booking"].max() * 1.15)
simpan("p1_booking_bulanan")
bulanan.T
""")
md("{{P1}}")

# -----------------------------------------------------------------------------
md(r"""
### P2. Kapasitas 1 nail artist, kesesuaian durasi, dan aturan slot
Ada tiga hal yang diuji terhadap aturan backend:
1. **Grid 30 menit dan jam operasional:** apakah slot yang dipesan customer akan ditawarkan oleh `GET /availability`?
2. **Durasi katalog vs riil:** dihitung dari booking yang durasinya tercatat asli (`status_durasi = asli`).
3. **Jeda 15 menit dan kapasitas harian.**
""")
code(r"""
def cek_aturan(r):
    j = JAM[r.hari]
    if not j["buka"]:
        return "hari_tutup"
    if r.tanggal_layanan in LIBUR:
        return "hari_libur"
    if pd.isna(r.selesai_m):
        return "durasi_tidak_diketahui"
    if r.mulai_m < j["open"]:
        return "sebelum_jam_buka"
    if r.selesai_m > j["close"]:
        return "lewat_jam_tutup"
    if r.mulai_m < j["ist_b"] and r.selesai_m > j["ist_a"]:
        return "melewati_istirahat"
    if (r.mulai_m - j["open"]) % APP["SLOT_STEP_MINUTES"]:
        return "di_luar_grid_30"
    return "sesuai"


b["aturan_slot"] = b.apply(cek_aturan, axis=1)
aturan = b["aturan_slot"].value_counts()
grid_ok = ((b["mulai_m"] - 600) % 30 == 0).mean()
print(f"Jam mulai di grid 30 menit dari 10:00: {grid_ok:.1%}")
aturan.to_frame("booking").assign(porsi=lambda d: (d.booking / len(b)).round(3))
""")
code(r"""
kat_durasi = layanan.set_index("service_id")["durasi_menit"]
d = b[(b["status_durasi"] == "asli") & b["service_id"].notna()].copy()
d["durasi_katalog"] = d["service_id"].map(kat_durasi)
d["selisih"] = d["durasi_menit"] - d["durasi_katalog"]
d["dalam_buffer"] = d["selisih"] <= APP["BOOKING_BUFFER_MINUTES"]

durasi = (d.groupby("service_id")
            .agg(n=("selisih", "size"), durasi_katalog=("durasi_katalog", "first"),
                 median_riil=("durasi_menit", "median"), maks_riil=("durasi_menit", "max"),
                 rata_selisih=("selisih", "mean"), pct_lebih_lama=("selisih", lambda s: (s > 0).mean()),
                 pct_dalam_katalog_plus_buffer=("dalam_buffer", "mean"),
                 p75_riil=("durasi_menit", lambda s: s.quantile(.75)),
                 n_lebih_dari_buffer=("dalam_buffer", lambda s: int((~s).sum())))
            .join(layanan.set_index("service_id")["nama_layanan"]))
# Aturan usulan (konservatif): naikkan +15 menit hanya bila bukti cukup: n >= 10 dan >= 25% durasi riil
# melebihi katalog + jeda 15. Selain itu pertahankan durasi katalog owner dan pantau dengan data aplikasi.
naik = (durasi["n"] >= 10) & (durasi["n_lebih_dari_buffer"] / durasi["n"] >= 0.25)
durasi["durasi_usulan"] = np.where(naik, durasi["durasi_katalog"] + 15, durasi["durasi_katalog"]).astype(int)
durasi = durasi[["nama_layanan", "n", "durasi_katalog", "median_riil", "p75_riil", "maks_riil", "rata_selisih",
                 "pct_lebih_lama", "pct_dalam_katalog_plus_buffer", "n_lebih_dari_buffer", "durasi_usulan"]].round(2)

fig, ax = plt.subplots(figsize=(9, 3.2))
cnt = d["selisih"].value_counts().sort_index()
ax.bar(cnt.index.astype(int).astype(str), cnt.values, color=BIRU, width=0.6)
for i, v in enumerate(cnt.values):
    ax.text(i, v + 1, str(v), ha="center", color=TEKS2)
ax.set_title(f"P2 · Durasi riil − durasi katalog (menit), n = {len(d)} booking berdurasi asli")
ax.set_xlabel("selisih (menit); positif = lebih lama dari katalog"); ax.grid(axis="x", visible=False)
ax.set_ylim(0, cnt.max() * 1.15)
simpan("p2_selisih_durasi")
print(f"Durasi riil ≤ katalog + jeda {APP['BOOKING_BUFFER_MINUTES']} menit: {d['dalam_buffer'].mean():.1%} "
      f"| lebih lama dari katalog: {(d['selisih'] > 0).mean():.1%} | > katalog+15: {(~d['dalam_buffer']).sum()} booking "
      f"| ≤ katalog+30: {(d['selisih'] <= 30).mean():.1%}")
print("Usulan durasi naik:", {k: f"{r.durasi_katalog}→{r.durasi_usulan}" for k, r in durasi[naik].iterrows()} or "tidak ada")
durasi
""")
code(r"""
aktif = b[b["status"].isin(MENEMPATI_SLOT) & b["selesai_m"].notna()].copy()


def jarak_berurutan(g):
    g = g.sort_values("mulai_m")
    return pd.DataFrame({"booking_a": g["booking_id"].values[:-1], "booking_b": g["booking_id"].values[1:],
                         "jarak": g["mulai_m"].values[1:] - g["selesai_m"].values[:-1]})


jarak = aktif.groupby("tanggal_layanan").apply(jarak_berurutan, include_groups=False).reset_index(level=0)
harian = aktif.groupby("tanggal_layanan").agg(booking=("booking_id", "count"), menit=("durasi_menit", "sum"),
                                             hari=("hari", "first"))
harian["efektif"] = harian["hari"].map(lambda h: JAM[h]["efektif"]).astype(float)
harian = harian[harian["efektif"] > 0]          # booking di hari tutup (Minggu) tidak dihitung kapasitasnya
harian["utilisasi"] = harian["menit"] / harian["efektif"]
harian["utilisasi_plus_buffer"] = (harian["menit"] + APP["BOOKING_BUFFER_MINUTES"] * (harian["booking"] - 1)) / harian["efektif"]

fig, axes = plt.subplots(1, 2, figsize=(11, 3.4))
ax = axes[0]
u = harian.groupby("hari", observed=True)["utilisasi"].median().reindex(HARI[:6])
ax.bar(u.index, u.values, color=BIRU, width=0.6)
ax.yaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(axis="x", visible=False)
ax.set_title("P2 · Median utilisasi kapasitas per hari aktif")
ax = axes[1]
bins = [-1000, -0.5, 14.5, 59.5, 10_000]
lbl = ["tumpang tindih (<0)", "jeda 0–14 mnt", "15–59 mnt", "≥60 mnt"]
jc = pd.cut(jarak["jarak"], bins=bins, labels=lbl).value_counts().reindex(lbl)
ax.barh(lbl[::-1], jc.values[::-1], color=BIRU, height=0.6)
for i, v in enumerate(jc.values[::-1]):
    ax.text(v + 1, i, str(v), va="center", color=TEKS2)
ax.set_title("P2 · Jarak antar booking berurutan di hari yang sama"); ax.grid(axis="y", visible=False)
plt.tight_layout()
simpan("p2_kapasitas_jarak")

print(f"Hari dengan booking: {len(harian)} | booking/hari: median {harian.booking.median():.0f}, maks {harian.booking.max()}")
print(f"Utilisasi (durasi ÷ menit efektif): median {harian.utilisasi.median():.0%}, p90 {harian.utilisasi.quantile(.9):.0%}, maks {harian.utilisasi.max():.0%}")
print(f"Pasangan berurutan: {len(jarak)} | tumpang tindih {(jarak.jarak < 0).sum()} | jeda < 15 mnt {((jarak.jarak >= 0) & (jarak.jarak < 15)).sum()}")
""")
md("{{P2}}")

# -----------------------------------------------------------------------------
md(r"""
### P3. Seberapa sering jadwal bentrok terjadi pada pencatatan manual, dan seperti apa polanya?
Ada tiga jenis bentrok yang **akan ditolak** aplikasi (`409 SLOT_UNAVAILABLE`):
1. **Input dobel:** booking yang sama tercatat dua kali.
2. **Tumpang tindih:** jam dua booking saling menimpa.
3. **Jeda < 15 menit:** booking berikutnya mulai sebelum jeda wajib berakhir.

Kasus nyata dari ketiga jenis ini dikumpulkan sebagai **skenario uji** untuk tim pengujian.
""")
code(r"""
v2_bentrok = v2["flag_kualitas"].str.contains("jadwal_bentrok")
v2b = v2[v2_bentrok]
dup = dihapus[dihapus["alasan"] == "duplikat"]

idx = b.set_index("booking_id")
kasus = []
for r in dup.itertuples():
    a = idx.loc[r.duplikat_dari]
    kasus.append(dict(jenis="input_dobel", booking_a=r.duplikat_dari, booking_b=r.booking_id,
                      tanggal=r.tanggal_layanan, a_mulai=a.jam_mulai, a_selesai=a.jam_selesai,
                      b_mulai=r.jam_mulai, b_selesai=a.jam_selesai, service_a=a.service_id,
                      service_b=r.service_id if isinstance(r.service_id, str) else None,
                      jarak_menit=(ke_menit(r.jam_mulai) - a.selesai_m) if pd.notna(a.selesai_m) else None))
for r in jarak[jarak["jarak"] < APP["BOOKING_BUFFER_MINUTES"]].itertuples():
    a, c = idx.loc[r.booking_a], idx.loc[r.booking_b]
    kasus.append(dict(jenis="tumpang_tindih" if r.jarak < 0 else "jeda_kurang_15",
                      booking_a=r.booking_a, booking_b=r.booking_b, tanggal=f"{r.tanggal_layanan:%Y-%m-%d}",
                      a_mulai=a.jam_mulai, a_selesai=a.jam_selesai, b_mulai=c.jam_mulai, b_selesai=c.jam_selesai,
                      service_a=a.service_id, service_b=c.service_id, jarak_menit=int(r.jarak)))
skenario = pd.DataFrame(kasus)
skenario.insert(0, "id_skenario", [f"UJI-BENTROK-{i+1:02d}" for i in range(len(skenario))])
skenario["hasil_diharapkan"] = ("Booking A berhasil (201); booking B pada slot itu ditolak 409 SLOT_UNAVAILABLE, "
                                "termasuk saat dikirim serentak")
skenario["tanggal_hari"] = pd.to_datetime(skenario["tanggal"]).dt.dayofweek.map(dict(enumerate(HARI)))

print(f"v2: {v2_bentrok.sum()} baris ditandai jadwal_bentrok dari {len(v2)} ({v2_bentrok.mean():.1%})")
print(f"Kasus untuk diuji: {len(skenario)} → {skenario['jenis'].value_counts().to_dict()}")
print("Hari terjadinya:", skenario["tanggal_hari"].value_counts().to_dict())
skenario[["id_skenario", "jenis", "booking_a", "booking_b", "tanggal", "tanggal_hari", "a_mulai", "a_selesai",
          "b_mulai", "b_selesai", "jarak_menit"]]
""")
md("{{P3}}")

# -----------------------------------------------------------------------------
md(r"""
### P4. Berapa hari sebelumnya customer memesan (lead time)?
Lead time = `tanggal_layanan − tanggal_catat` dalam hari. Booking berstatus `perlu_dicek` dan yang lead time-nya negatif dikeluarkan dari analisis ini.
""")
code(r"""
lt = b[(b["status_tanggal"] != "perlu_dicek") & (b["jeda_hari"] >= 0)].copy()
lt["kelompok"] = pd.cut(lt["jeda_hari"], [-1, 0, 3, 7, 14, 30, 60, 10_000],
                        labels=["hari H", "1–3", "4–7", "8–14", "15–30", "31–60", ">60"])
kel = lt["kelompok"].value_counts().reindex(lt["kelompok"].cat.categories)

fig, ax = plt.subplots(figsize=(8, 3))
ax.bar(kel.index.astype(str), kel.values, color=BIRU, width=0.6)
for i, v in enumerate(kel.values):
    ax.text(i, v + 1, f"{v/len(lt):.0%}", ha="center", color=TEKS2)
ax.set_title(f"P4 · Lead time booking (hari sebelum layanan), n = {len(lt)}")
ax.set_xlabel("hari"); ax.grid(axis="x", visible=False)
ax.set_ylim(0, kel.max() * 1.15)
simpan("p4_lead_time")

per_kat = lt.groupby("kategori_layanan")["jeda_hari"].describe(percentiles=[.5, .9])[["count", "50%", "90%", "max"]]
per_kanal = lt.groupby("kanal")["jeda_hari"].agg(n="size", median="median", hari_H=lambda s: (s == 0).mean())
sabtu = lt.groupby(lt["hari"] == "Sabtu")["jeda_hari"].median()
print(f"Median {lt.jeda_hari.median():.0f} hari | p90 {lt.jeda_hari.quantile(.9):.0f} | maks {lt.jeda_hari.max()} | "
      f"≤ {APP['MAX_ADVANCE_DAYS']} hari: {(lt.jeda_hari <= APP['MAX_ADVANCE_DAYS']).mean():.1%} | hari H: {(lt.jeda_hari == 0).mean():.1%}")
print(f"Median lead time Sabtu {sabtu.get(True):.0f} hari vs hari lain {sabtu.get(False):.0f} hari")
display(per_kanal.round(2))
per_kat.round(1)
""")
md("{{P4}}")

# -----------------------------------------------------------------------------
md(r"""
### P5. Batal, tidak hadir, dan jadwal ulang
`no_show_rate` memakai **definisi dashboard aplikasi (FR-10)**: `no_show ÷ (completed + no_show)`, sehingga baseline ini bisa dibandingkan langsung dengan angka di dashboard. Setiap rasio disertai `n` dan interval kepercayaan 95% (Wilson). Kelompok dengan **n < 20** tidak boleh disimpulkan.
""")
code(r"""
def rasio(df):
    sel, nsh = (df["status"] == "selesai").sum(), (df["status"] == "tidak_hadir").sum()
    bt = (df["status"] == "batal").sum()
    lo, hi = wilson(nsh, sel + nsh)
    return pd.Series({"n": len(df), "no_show_rate": nsh / (sel + nsh) if sel + nsh else np.nan,
                      "ci_bawah": lo, "ci_atas": hi, "cancel_rate": bt / len(df) if len(df) else np.nan,
                      "jadwal_ulang": (df["status"] == "dijadwalkan_ulang").mean()})


total = rasio(b)
print(f"no_show_rate (FR-10) = {total.no_show_rate:.1%} [95% CI {total.ci_bawah:.1%}–{total.ci_atas:.1%}] | "
      f"batal {total.cancel_rate:.1%} | dijadwalkan ulang {total.jadwal_ulang:.1%} | "
      f"tidak sesuai jadwal awal (batal+tidak hadir+ulang) {(b.status != 'selesai').mean():.1%}")

lt_b = b.assign(lead=pd.cut(b["jeda_hari"].clip(lower=0), [-1, 0, 3, 7, 10_000], labels=["hari H", "1–3", "4–7", ">7"]))
tabel = {
    "kanal": b.groupby("kanal").apply(rasio, include_groups=False),
    "lead time (hari)": lt_b.groupby("lead", observed=True).apply(rasio, include_groups=False),
    "hari": b.groupby("hari", observed=True).apply(rasio, include_groups=False),
    "kategori": b.groupby("kategori_layanan").apply(rasio, include_groups=False),
}
fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
for ax, key in zip(axes, ["kanal", "lead time (hari)"]):
    t = tabel[key]
    x = np.arange(len(t))
    ax.bar(x, t["no_show_rate"], color=BIRU, width=0.55)
    err = np.clip([t["no_show_rate"] - t["ci_bawah"], t["ci_atas"] - t["no_show_rate"]], 0, None)
    ax.errorbar(x, t["no_show_rate"], yerr=err, fmt="none", ecolor=TEKS2, elinewidth=1, capsize=3)
    ax.set_xticks(x, [f"{i}\nn={int(n)}" for i, n in zip(t.index, t["n"])])
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(axis="x", visible=False)
    ax.set_title(f"P5 · no_show_rate per {key} (95% CI)")
plt.tight_layout()
simpan("p5_no_show")

menit_hilang = b[b["status"] == "tidak_hadir"]["durasi_menit"].sum()
print(f"Slot hilang karena tidak hadir: {menit_hilang:.0f} menit ≈ {menit_hilang/60:.1f} jam kerja "
      f"({menit_hilang / b[b.status.isin(MENEMPATI_SLOT)].durasi_menit.sum():.1%} dari menit terpakai)")
pd.concat(tabel, names=["dimensi", "kelompok"]).round(3)
""")
md("{{P5}}")

# -----------------------------------------------------------------------------
md(r"""
### P6. Layanan paling diminati dan kesesuaian harga dengan katalog
Kesesuaian harga hanya dihitung dari booking yang **harganya asli** (`status_harga = asli`). Harga yang merupakan estimasi katalog akan selalu "sesuai", sehingga bisa menyesatkan.
""")
code(r"""
kat = layanan.set_index("service_id")
pop = (b.groupby("service_id").agg(booking=("booking_id", "count"), selesai=("status", lambda s: (s == "selesai").sum()))
         .join(kat[["nama_layanan", "kategori", "harga_min", "harga_maks"]]).sort_values("booking", ascending=False))
pop["porsi"] = (pop["booking"] / len(b)).round(3)

h = b[(b["status_harga"] == "asli") & b["service_id"].notna() & (b["harga"] > 0)].copy()
h = h.join(kat[["harga_min", "harga_maks"]], on="service_id")
h["posisi"] = np.select([h.harga < h.harga_min, h.harga > h.harga_maks], ["di bawah", "di atas"], "dalam rentang")
h["vs_min"] = h["harga"] / h["harga_min"] - 1
harga = (h.groupby("service_id").agg(n=("harga", "size"), median_harga=("harga", "median"),
                                    dalam_rentang=("posisi", lambda s: (s == "dalam rentang").mean()),
                                    di_atas=("posisi", lambda s: (s == "di atas").mean()),
                                    di_bawah=("posisi", lambda s: (s == "di bawah").mean()))
           .join(kat[["nama_layanan", "harga_min", "harga_maks"]]))

fig, ax = plt.subplots(figsize=(9, 4.2))
top = pop.iloc[::-1]
ax.barh(top["nama_layanan"], top["booking"], color=BIRU, height=0.6)
for i, v in enumerate(top["booking"]):
    ax.text(v + 0.5, i, str(v), va="center", color=TEKS2, fontsize=8.5)
ax.set_title("P6 · Booking per layanan"); ax.grid(axis="y", visible=False)
simpan("p6_layanan")

pos = h["posisi"].value_counts(normalize=True)
print(f"Harga asli (n={len(h)}): dalam rentang {pos.get('dalam rentang', 0):.1%}, di atas {pos.get('di atas', 0):.1%}, "
      f"di bawah {pos.get('di bawah', 0):.1%} | median selisih vs harga minimum {h.vs_min.median():+.1%}")
rentang = h[h["harga_maks"] > h["harga_min"]]
kurang = 1 - rentang["harga_min"].sum() / rentang["harga"].sum()
print(f"Layanan berkisaran (n={len(rentang)}): bila total_price = harga minimum, pendapatan tercatat "
      f"{kurang:.1%} lebih rendah dari harga riil")
print("Top-3 layanan:", ", ".join(f"{r.nama_layanan} ({r.booking})" for r in pop.head(3).itertuples()))
harga.round(2).sort_values("n", ascending=False)
""")
md("{{P6}}")

# -----------------------------------------------------------------------------
md(r"""
### P7. Dari kanal mana reservasi datang?
Dalam aplikasi, reservasi lewat WA/IG/walk-in dicatat owner sebagai `source = admin`, sedangkan reservasi dari website `source = online`. Karena semua reservasi saat ini manual, baseline `online_booking_ratio` (FR-10) adalah **0%**.
""")
code(r"""
kanal = b.groupby("kanal").agg(booking=("booking_id", "count"),
                               selesai=("status", lambda s: (s == "selesai").mean()),
                               median_lead=("jeda_hari", "median"))
kanal["porsi"] = kanal["booking"] / len(b)
kanal = kanal.sort_values("booking", ascending=False)
fig, ax = plt.subplots(figsize=(7, 2.6))
ax.barh(kanal.index[::-1], kanal["porsi"][::-1], color=BIRU, height=0.55)
for i, (p, n) in enumerate(zip(kanal["porsi"][::-1], kanal["booking"][::-1])):
    ax.text(p + 0.01, i, f"{p:.0%} (n={n})", va="center", color=TEKS2)
ax.xaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.set_xlim(0, 0.75); ax.grid(axis="y", visible=False)
ax.set_title("P7 · Porsi booking per kanal (semua manual → online_booking_ratio = 0%)")
simpan("p7_kanal")
baseline_online = 0.0
kanal.round(3)
""")
md("{{P7}}")

# =============================================================================
md(r"""
## 5. Uji ketepatan & sensitivitas

**Ketepatan.** Angka di notebook harus sama dengan `ringkasan.json` hasil pipeline, dan seed backend harus sama dengan katalog.

**Sensitivitas.** Metrik utama dihitung ulang dengan mengeluarkan baris yang nilainya hasil perbaikan atau estimasi. Kalau kesimpulan tidak berubah, temuan dianggap **kokoh**.
""")
code(r"""
au = ringkasan["angka_utama"]
assert len(b) == au["total_booking"], "jumlah booking tidak sama dengan ringkasan"
assert b["status"].value_counts().to_dict() == au["per_status"], "per status tidak sama"
assert int(b["pendapatan"].sum()) == au["pendapatan_selesai"], "pendapatan tidak sama"
assert b["customer_id"].nunique() == au["pelanggan_unik"], "pelanggan unik tidak sama"
assert b["booking_id"].is_unique

seed = pd.read_csv(ROOT / "output" / "seed_backend" / "services.csv").set_index("service_code")
assert (seed["price"] == kat["harga_min"]).all() and (seed["duration_minutes"] == kat["durasi_menit"]).all()
assert (seed["duration_minutes"] % 15 == 0).all()
seed_jam = pd.read_csv(ROOT / "output" / "seed_backend" / "jam_operasional.csv")
assert set(seed_jam["day_of_week"]) == set(range(7))
print("✔ Semua angka cocok dengan ringkasan.json, dan seed backend konsisten dengan katalog.")
""")
code(r"""
def metrik(df):
    r = rasio(df)
    l = df[(df["status_tanggal"] != "perlu_dicek") & (df["jeda_hari"] >= 0)]["jeda_hari"]
    hh = df[(df["status_harga"] == "asli") & df["service_id"].notna() & (df["harga"] > 0)].join(
        kat[["harga_min", "harga_maks"]], on="service_id")
    return pd.Series({
        "n": len(df),
        "porsi Sabtu": (df["hari"] == "Sabtu").mean(),
        "no_show_rate": r.no_show_rate,
        "cancel_rate": r.cancel_rate,
        "median lead time (hari)": l.median(),
        "lead ≤ 60 hari": (l <= 60).mean(),
        "harga dalam rentang": ((hh.harga >= hh.harga_min) & (hh.harga <= hh.harga_maks)).mean(),
        "jam mulai di grid 30": ((df["mulai_m"] - 600) % 30 == 0).mean(),
    })


skenario_sens = {
    "semua data": b,
    "tanpa tanggal hasil perbaikan": b[(b.status_tanggal == "asli") & (b.status_tanggal_catat == "asli")],
    "tanpa harga estimasi": b[b.status_harga == "asli"],
    "hanya baris tanpa flag": b[b["flags"] == ""],
}
sens = pd.DataFrame({k: metrik(v) for k, v in skenario_sens.items()})
sens["selisih maks"] = sens.drop(columns="semua data").sub(sens["semua data"], axis=0).abs().max(axis=1)
sens.round(3)
""")
md("{{SENS}}")

md(r"""
**Keterbatasan**
- **Sumber data.** Data reservasi disetujui owner (bukan hasil pencatatan sistem). Dampak aplikasi diukur nanti dengan data dari aplikasi.
- **Cakupan.** 1 nail artist, Mar–Okt 2026 (Maret hanya 1 booking), dan belum memuat satu musim Idulfitri penuh.
- **Sampel kecil.** Rasio per kelompok kecil (n < 20) tidak disimpulkan. Interval kepercayaannya lebar.
- **Lead time dalam hari.** Data dummy hanya mencatat tanggal, sedangkan aplikasi nanti mencatat `lead_time_hours` dan `confirmation_minutes` dengan lebih presisi.
- **Durasi riil** hanya tersedia untuk 129 booking. Sisanya memakai durasi katalog.
""")

# =============================================================================
md("## 6. Kesimpulan\n\n{{KESIMPULAN}}")

# =============================================================================
md(r"""
## 7. Ekspor hasil untuk tim → `output/analisis/`

| File | Untuk | Isi |
|---|---|---|
| `validasi_parameter_slot.json` | Backend (Thoha, Arief) | Bukti data untuk tiap parameter slot + kesimpulan |
| `durasi_layanan.csv` | Backend / owner | Durasi katalog vs riil per layanan |
| `kepadatan_hari_jam.csv` | Frontend (penanda hari ramai), demo | Jumlah booking per hari × jam |
| `skenario_uji_bentrok.csv` | Pengujian (Bima, Ashyfa) | Kasus bentrok nyata → hasil yang diharapkan |
| `baseline_metrik.json` | Seluruh tim / evaluasi MVP | Baseline metrik dengan definisi FR-10 |
""")
code(r"""
validasi = {
    "jenis_data": ringkasan["jenis_data"],
    "sumber": "notebooks/analisis_reservasi.ipynb",
    "parameter": {
        "SLOT_STEP_MINUTES": {
            "nilai_backend": APP["SLOT_STEP_MINUTES"],
            "bukti": {"pct_jam_mulai_di_grid_30": round(float(grid_ok), 4)},
            "kesimpulan": "sesuai" if grid_ok >= 0.95 else "tinjau",
        },
        "BOOKING_BUFFER_MINUTES": {
            "nilai_backend": APP["BOOKING_BUFFER_MINUTES"],
            "bukti": {"pct_durasi_riil_dalam_katalog_plus_buffer": round(float(d["dalam_buffer"].mean()), 4),
                      "n_durasi_asli": int(len(d)),
                      "pasangan_jeda_kurang_15": int(((jarak.jarak >= 0) & (jarak.jarak < 15)).sum()),
                      "pasangan_tumpang_tindih": int((jarak.jarak < 0).sum())},
            "durasi_usulan_naik": {k: {"katalog": int(r.durasi_katalog), "usulan": int(r.durasi_usulan)}
                                   for k, r in durasi[naik].iterrows()},
            "kesimpulan": ("sesuai" if d["dalam_buffer"].mean() >= 0.9 else
                           "sesuai dengan penyesuaian durasi layanan tertentu (lihat durasi_usulan_naik); "
                           "semua durasi riil masih <= katalog + 30 menit"),
        },
        "MAX_ADVANCE_DAYS": {
            "nilai_backend": APP["MAX_ADVANCE_DAYS"],
            "bukti": {"pct_lead_time_dalam_batas": round(float((lt.jeda_hari <= APP["MAX_ADVANCE_DAYS"]).mean()), 4),
                      "lead_time_maks_hari": int(lt.jeda_hari.max()),
                      "lead_time_p90_hari": round(float(lt.jeda_hari.quantile(.9)), 1),
                      "pct_hari_H": round(float((lt.jeda_hari == 0).mean()), 4)},
            "kesimpulan": "sesuai" if (lt.jeda_hari <= APP["MAX_ADVANCE_DAYS"]).mean() >= 0.99 else "tinjau",
        },
        "jam_operasional": {
            "bukti": {"pct_booking_sesuai_aturan_slot": round(float((b.aturan_slot == "sesuai").mean()), 4),
                      "pelanggaran": {k: int(v) for k, v in aturan.drop("sesuai", errors="ignore").items()}},
            "kesimpulan": "sesuai; pelanggaran adalah kasus pencatatan manual yang akan ditolak aplikasi",
        },
    },
}
(OUT / "validasi_parameter_slot.json").write_text(json.dumps(validasi, ensure_ascii=False, indent=2) + "\n")

durasi_out = durasi.reset_index().rename(columns={"index": "service_id"})
durasi_out = layanan[["service_id", "nama_layanan", "durasi_menit"]].rename(columns={"durasi_menit": "durasi_katalog"}).merge(
    durasi_out.drop(columns=["nama_layanan", "durasi_katalog"]), on="service_id", how="left")
durasi_out["durasi_usulan"] = durasi_out["durasi_usulan"].fillna(durasi_out["durasi_katalog"]).astype(int)
durasi_out["rekomendasi"] = np.select(
    [durasi_out["durasi_usulan"] > durasi_out["durasi_katalog"], durasi_out["n"].fillna(0) < 10],
    ["naikkan +15 menit (konfirmasi owner)", "pertahankan; data riil < 10, pantau dengan data aplikasi"],
    "pertahankan")
durasi_out.to_csv(OUT / "durasi_layanan.csv", index=False)

heat.reset_index().melt(id_vars="hari", var_name="jam_mulai", value_name="booking").assign(
    jam_mulai=lambda x: x.jam_mulai.map(lambda j: f"{int(j):02d}:00")).to_csv(OUT / "kepadatan_hari_jam.csv", index=False)

skenario.to_csv(OUT / "skenario_uji_bentrok.csv", index=False)

baseline = {
    "jenis_data": ringkasan["jenis_data"],
    "catatan": "Baseline dari data reservasi yang disetujui owner; pembanding definisi metrik dashboard aplikasi (FR-10), bukan target.",
    "periode": f"{b.tanggal_layanan.min():%Y-%m-%d} s/d {b.tanggal_layanan.max():%Y-%m-%d}",
    "metrik": {
        "no_show_rate": {"nilai": round(float(total.no_show_rate), 4), "ci95": [round(float(total.ci_bawah), 4), round(float(total.ci_atas), 4)],
                         "definisi": "no_show / (completed + no_show)"},
        "online_booking_ratio": {"nilai": baseline_online, "definisi": "reservasi source=online / seluruh reservasi"},
        "cancel_rate": {"nilai": round(float(total.cancel_rate), 4), "definisi": "cancelled / seluruh reservasi"},
        "jadwal_bentrok_manual": {"nilai": int(v2_bentrok.sum()), "definisi": "baris v2 bertanda jadwal_bentrok (pencatatan manual)"},
        "booking_per_minggu": {"nilai": round(float(mingguan.mean()), 1)},
        "lead_time_median_hari": {"nilai": float(lt.jeda_hari.median())},
    },
}
(OUT / "baseline_metrik.json").write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n")
print("Ditulis:", ", ".join(sorted(p.name for p in OUT.iterdir())))
print("Grafik :", ", ".join(sorted(p.name for p in FIG.iterdir())))
""")
code(r"""
# Google Colab: unduh hasil (output/analisis + reports/figures) sebagai zip. Di lokal, sel ini tidak melakukan apa-apa.
if DI_COLAB:
    import shutil
    from google.colab import files
    paket = Path("/content/hasil_analisis")
    shutil.rmtree(paket, ignore_errors=True)
    shutil.copytree(OUT, paket / "output" / "analisis")
    shutil.copytree(FIG, paket / "reports" / "figures")
    files.download(shutil.make_archive("/content/hasil_analisis", "zip", paket))
else:
    print(f"Lokal: hasil sudah tersimpan di {OUT} dan {FIG}")
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                  "language_info": {"name": "python"}}
nbf.write(nb, HERE / "analisis_reservasi.ipynb")
print("Ditulis:", HERE / "analisis_reservasi.ipynb", f"({len(cells)} sel)")
