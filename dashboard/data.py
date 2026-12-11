"""Pemuat data & metrik untuk dasbor reservasi The Nail Palace.

Menerima tiga format CSV (dikenali otomatis dari kolomnya) dan menyatukannya ke satu skema:
  - "dummy"    : output/csv/booking.csv hasil scripts/clean.py (data dummy disetujui owner)
  - "demo"     : output/seed_demo/reservasi.csv (seed reservasi demo; nama/HP fiktif)
  - "aplikasi" : ekspor GET /admin/export/bookings.csv dari backend (FR-15)
Metrik memakai definisi dashboard backend (FR-10), sehingga angkanya bisa dibandingkan.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
STATUS_URUT = ["selesai", "tidak_hadir", "batal", "dijadwalkan_ulang", "dikonfirmasi", "menunggu"]
STATUS_APP = {"completed": "selesai", "no_show": "tidak_hadir", "cancelled": "batal",
              "confirmed": "dikonfirmasi", "pending": "menunggu"}
LABEL_STATUS = {"selesai": "Selesai", "tidak_hadir": "Tidak hadir", "batal": "Batal",
                "dijadwalkan_ulang": "Dijadwalkan ulang", "dikonfirmasi": "Dikonfirmasi", "menunggu": "Menunggu"}
LABEL_KANAL = {"whatsapp": "WhatsApp", "instagram": "Instagram", "walk_in": "Datang langsung",
               "online": "Website (online)", "admin": "Dicatat admin"}
KOLOM = ["id", "tanggal", "jam_mulai", "jam", "hari", "minggu", "bulan", "status", "kanal", "layanan",
         "kategori", "durasi_menit", "harga", "pendapatan", "lead_hari", "jenis_data"]


class FormatTidakDikenal(ValueError):
    pass


class CsvKosong(ValueError):
    """File CSV 0 byte / hanya spasi, atau hanya header tanpa baris data."""


def kenali_format(df: pd.DataFrame) -> str:
    c = set(df.columns)
    if {"booking_code", "start_at", "service_code"} <= c:
        return "demo"
    if {"booking_id", "start_at", "lead_time_hours", "service_category"} <= c:
        return "aplikasi"
    if {"booking_id", "tanggal_layanan", "jam_mulai", "status", "kanal"} <= c:
        return "dummy"
    raise FormatTidakDikenal(
        "Kolom CSV tidak dikenali. Gunakan output/csv/booking.csv, output/seed_demo/reservasi.csv, "
        "atau ekspor reservasi dari admin aplikasi (Ekspor CSV).")


def _wib(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, utc=True).dt.tz_convert("Asia/Jakarta").dt.tz_localize(None)


def _lengkapi(out: pd.DataFrame, jenis: str) -> pd.DataFrame:
    out["tanggal"] = pd.to_datetime(out["tanggal"]).dt.normalize()
    out["hari"] = pd.Categorical(out["tanggal"].dt.dayofweek.map(dict(enumerate(HARI))), HARI, ordered=True)
    out["minggu"] = out["tanggal"].dt.to_period("W-SUN").dt.start_time
    out["bulan"] = out["tanggal"].dt.to_period("M").astype(str)
    out["jam"] = pd.to_numeric(out["jam_mulai"].str[:2], errors="coerce").astype("Int64")
    out["harga"] = pd.to_numeric(out["harga"], errors="coerce")
    out["pendapatan"] = out["harga"].where(out["status"] == "selesai", 0).fillna(0)
    out["jenis_data"] = jenis
    return out[KOLOM].sort_values(["tanggal", "jam_mulai"]).reset_index(drop=True)


def dari_dummy(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({
        "id": df["booking_id"], "tanggal": df["tanggal_layanan"], "jam_mulai": df["jam_mulai"],
        "status": df["status"], "kanal": df["kanal"], "layanan": df["nama_layanan"].fillna("(tidak diketahui)"),
        "kategori": df["kategori_layanan"].fillna("(tidak diketahui)"), "durasi_menit": df["durasi_menit"],
        "harga": df["harga"], "lead_hari": df["jeda_hari"],
    })
    return _lengkapi(out, "dummy")


def dari_demo(df: pd.DataFrame) -> pd.DataFrame:
    svc_path = ROOT / "output" / "seed_backend" / "services.json"
    kat = {s["service_code"]: s["category"] for s in json.loads(svc_path.read_text())} if svc_path.exists() else {}
    start, end, created = _wib(df["start_at"]), _wib(df["end_at"]), _wib(df["created_at"])
    out = pd.DataFrame({
        "id": df["booking_code"], "tanggal": start, "jam_mulai": start.dt.strftime("%H:%M"),
        "status": df["status"].map(STATUS_APP), "kanal": df["source"], "layanan": df["service_name"],
        "kategori": df["service_code"].map(kat).fillna("(tidak diketahui)"),
        "durasi_menit": (end - start).dt.total_seconds() / 60, "harga": df["total_price"],
        "lead_hari": (start.dt.normalize() - created.dt.normalize()).dt.days,
    })
    return _lengkapi(out, "demo")


def dari_aplikasi(df: pd.DataFrame) -> pd.DataFrame:
    start = _wib(df["start_at"])
    out = pd.DataFrame({
        "id": df["booking_id"], "tanggal": start, "jam_mulai": start.dt.strftime("%H:%M"),
        "status": df["status"].map(STATUS_APP), "kanal": df["source"], "layanan": df["service_name"],
        "kategori": df["service_category"], "durasi_menit": df["duration_minutes"], "harga": df["total_price"],
        "lead_hari": (pd.to_numeric(df["lead_time_hours"], errors="coerce") // 24),
    })
    return _lengkapi(out, "aplikasi")


def muat(sumber) -> pd.DataFrame:
    """`sumber`: path atau file-like (unggahan Streamlit)."""
    try:
        df = pd.read_csv(sumber)
    except pd.errors.EmptyDataError:
        raise CsvKosong("File CSV kosong. Unggah file yang berisi data.") from None
    except (UnicodeDecodeError, pd.errors.ParserError):
        raise FormatTidakDikenal("Isi file tidak bisa dibaca sebagai CSV. Pastikan file disimpan sebagai CSV, "
                                 "bukan Excel atau format lain yang diganti namanya.") from None
    fmt = kenali_format(df)
    if df.empty:
        raise CsvKosong("File CSV hanya berisi header, belum ada baris reservasi. Unggah file yang berisi data.")
    return {"dummy": dari_dummy, "demo": dari_demo, "aplikasi": dari_aplikasi}[fmt](df)


def metrik(df: pd.DataFrame) -> dict:
    """Definisi sama dengan dashboard backend (FR-10)."""
    n = len(df)
    sel = int((df["status"] == "selesai").sum())
    nsh = int((df["status"] == "tidak_hadir").sum())
    batal = int((df["status"] == "batal").sum())
    minggu = df["minggu"].nunique()
    return {
        "total": n,
        "selesai": sel,
        "no_show_rate": nsh / (sel + nsh) if sel + nsh else None,
        "cancel_rate": batal / n if n else None,
        "online_ratio": float((df["kanal"] == "online").mean()) if n else None,
        "pendapatan": int(df["pendapatan"].sum()),
        "per_minggu": n / minggu if minggu else None,
    }


def rupiah(x) -> str:
    return "Rp" + f"{int(x):,}".replace(",", ".")