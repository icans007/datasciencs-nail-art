"""Buat seed data usaha untuk backend (`../backend-nail-art-app/prisma/seed.ts`).

Jalankan setelah scripts/clean.py:  python3 scripts/buat_seed_backend.py
Output: output/seed_backend/{services,jam_operasional,blocked_slots}.csv
Format mengikuti model Prisma (Service, BusinessHour, BlockedSlot) dan konvensi ekspor backend:
UTF-8 tanpa BOM, pemisah koma, header snake_case, kosong = null, boolean true/false, waktu ISO 8601 +07:00.
"""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean import write_csv  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "output", "json")
OUT = os.path.join(ROOT, "output", "seed_backend")

# day_of_week backend: 0 = Minggu ... 6 = Sabtu
DOW = {"Minggu": 0, "Senin": 1, "Selasa": 2, "Rabu": 3, "Kamis": 4, "Jumat": 5, "Sabtu": 6}


def load(name):
    with open(os.path.join(SRC, f"{name}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def rupiah(n):
    return "Rp" + f"{n:,}".replace(",", ".")


# Merapikan singkatan di catatan katalog agar layak tampil ke customer (makna tidak diubah).
RAPIKAN = [(r"\bmaks\b", "maksimal"), (r"\bext\b", "extension"), (r"\bkalau\b", "jika"),
           (r"\bmempengaruhi\b", "memengaruhi"), (r"\bcharm/3D\b", "charm atau 3D")]


def rapikan(teks):
    t = teks.strip()
    for pola, ganti in RAPIKAN:
        t = re.sub(pola, ganti, t, flags=re.IGNORECASE)
    return t[0].upper() + t[1:]


def services(layanan):
    rows = []
    for l in layanan:
        parts = []
        if not l["harga_tetap"]:
            parts.append(f"Kisaran harga {rupiah(l['harga_min'])}–{rupiah(l['harga_maks'])}")
        if l["catatan"]:
            parts.append(rapikan(l["catatan"]))
        rows.append({
            "service_code": l["service_id"],  # bukan kolom DB; untuk pemetaan & seed idempoten
            "name": l["nama_layanan"],
            "description": (". ".join(parts) + ".") if parts else None,
            "category": l["kategori"],
            "price": l["harga_min"],  # aplikasi hanya punya satu harga; rentang ada di description
            "duration_minutes": l["durasi_menit"],
            "image_url": None,
            "is_active": l["aktif"],
        })
    return rows


def business_hours(jam):
    rows = []
    for j in sorted(jam, key=lambda x: DOW[x["hari"]]):
        rows.append({
            "day_of_week": DOW[j["hari"]],
            "day_name": j["hari"],  # bukan kolom DB; untuk dibaca manusia
            "is_open": j["buka"],
            "open_time": j["jam_buka"] if j["buka"] else None,
            "close_time": j["jam_tutup"] if j["buka"] else None,
            "break_start": j["istirahat_mulai"] if j["buka"] else None,
            "break_end": j["istirahat_selesai"] if j["buka"] else None,
        })
    return rows


def blocked_slots(libur):
    rows = []
    for l in sorted(libur, key=lambda x: x["tanggal"]):
        d = dt.date.fromisoformat(l["tanggal"])
        # Alasan pribadi owner tidak ditulis rinci (privasi); libur nasional pakai namanya.
        reason = l["alasan"] if l["jenis"] == "libur_nasional" else "Tutup (keperluan pribadi)"
        rows.append({
            "artist_id": None,  # null = seluruh studio
            "start_at": f"{d.isoformat()}T00:00:00+07:00",
            "end_at": f"{(d + dt.timedelta(days=1)).isoformat()}T00:00:00+07:00",
            "reason": reason,
            "jenis": l["jenis"],  # bukan kolom DB
            "status_tanggal": l["status_tanggal"],  # bukan kolom DB: pasti / perkiraan
        })
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    s = services(load("layanan"))
    b = business_hours(load("jam_operasional"))
    k = blocked_slots(load("hari_libur"))
    for name, rows in (("services", s), ("jam_operasional", b), ("blocked_slots", k)):
        write_csv(os.path.join(OUT, f"{name}.csv"), rows)
        with open(os.path.join(OUT, f"{name}.json"), "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    print(f"services.csv: {len(s)} baris | jam_operasional.csv: {len(b)} baris | blocked_slots.csv: {len(k)} baris")
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
