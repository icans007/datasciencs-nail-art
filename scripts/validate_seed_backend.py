"""Validasi output/seed_backend/*.csv terhadap constraint backend.

Aturan diambil dari backend-nail-art-app:
- prisma/migrations/*_data_model/migration.sql (CHECK constraint)
- documents/openapi.yaml (ServiceInput, BlockedSlotInput)
Jalankan:  python3 scripts/validate_seed_backend.py
"""
import csv
import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "output", "seed_backend")
HHMM = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
SNAKE = re.compile(r"^[a-z][a-z0-9_]*$")
hasil = []


def cek(nama, ok, detail=""):
    hasil.append(ok)
    print(f"[{'OK ' if ok else 'GAGAL'}] {nama}" + (f" -> {detail}" if detail and not ok else ""))


def load(n):
    path = os.path.join(DIR, n)
    with open(path, "rb") as fh:
        bom = fh.read(3) == b"\xef\xbb\xbf"
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh)), bom


def is_int(v):
    return re.fullmatch(r"\d+", v or "") is not None


def main():
    # services.csv  (ServiceInput + CHECK services_price_check / services_duration_check)
    s, bom = load("services.csv")
    cek("services: UTF-8 tanpa BOM", not bom)
    cek("services: kolom wajib ada",
        {"name", "description", "category", "price", "duration_minutes", "image_url", "is_active"} <= set(s[0]))
    cek("services: name 1-120 karakter, unik", all(1 <= len(r["name"]) <= 120 for r in s)
        and len({r["name"] for r in s}) == len(s))
    cek("services: service_code unik", len({r["service_code"] for r in s}) == len(s))
    cek("services: description <= 1000", all(len(r["description"]) <= 1000 for r in s))
    bad = [r["service_code"] for r in s if re.search(r"(\w{3,})\1", r["description"])]
    cek("services: description tanpa kata berulang (mis. 'extensionension')", not bad, bad)
    bad = [r["category"] for r in s if not (SNAKE.match(r["category"]) and len(r["category"]) <= 50)]
    cek("services: category snake_case <= 50", not bad, bad)
    bad = [r["name"] for r in s if not (is_int(r["price"]) and 0 <= int(r["price"]) <= 100_000_000)]
    cek("services: price integer 0-100.000.000", not bad, bad)
    bad = [r["name"] for r in s if not (is_int(r["duration_minutes"]) and 15 <= int(r["duration_minutes"]) <= 480
                                       and int(r["duration_minutes"]) % 15 == 0)]
    cek("services: duration_minutes 15-480, kelipatan 15", not bad, bad)
    cek("services: is_active true/false", all(r["is_active"] in ("true", "false") for r in s))
    cek("services: image_url kosong atau http(s)", all(r["image_url"] == "" or r["image_url"].startswith(("http://", "https://")) for r in s))

    # jam_operasional.csv  (CHECK business_hours_*)
    b, bom = load("jam_operasional.csv")
    cek("jam_operasional: UTF-8 tanpa BOM", not bom)
    cek("jam_operasional: tepat 7 hari 0-6", sorted(int(r["day_of_week"]) for r in b) == list(range(7)))
    fmt = all(r[k] == "" or HHMM.match(r[k]) for r in b for k in ("open_time", "close_time", "break_start", "break_end"))
    cek("jam_operasional: format HH:mm", fmt)
    cek("jam_operasional: hari buka punya open < close",
        all(r["is_open"] == "false" or (r["open_time"] and r["close_time"] and r["open_time"] < r["close_time"]) for r in b))
    cek("jam_operasional: hari tutup tanpa jam",
        all(r["is_open"] == "true" or not any(r[k] for k in ("open_time", "close_time", "break_start", "break_end")) for r in b))

    def break_ok(r):
        if not r["break_start"] and not r["break_end"]:
            return True
        return (r["is_open"] == "true" and r["break_start"] and r["break_end"]
                and r["break_start"] < r["break_end"]
                and r["break_start"] >= r["open_time"] and r["break_end"] <= r["close_time"])
    cek("jam_operasional: istirahat berpasangan & di dalam jam buka", all(break_ok(r) for r in b))
    cek("jam_operasional: Minggu tutup (sesuai owner)", next(r for r in b if r["day_of_week"] == "0")["is_open"] == "false")

    # blocked_slots.csv  (BlockedSlotInput + CHECK blocked_slots_time_order_check)
    k, bom = load("blocked_slots.csv")
    cek("blocked_slots: UTF-8 tanpa BOM", not bom)
    try:
        spans = [(dt.datetime.fromisoformat(r["start_at"]), dt.datetime.fromisoformat(r["end_at"])) for r in k]
        iso_ok = all(a.utcoffset() == dt.timedelta(hours=7) and b_.utcoffset() == dt.timedelta(hours=7) for a, b_ in spans)
    except ValueError:
        spans, iso_ok = [], False
    cek("blocked_slots: ISO 8601 offset +07:00", iso_ok)
    cek("blocked_slots: end_at > start_at, rentang <= 366 hari",
        all(a < b_ and (b_ - a).days <= 366 for a, b_ in spans))
    cek("blocked_slots: reason <= 255", all(len(r["reason"]) <= 255 for r in k))
    cek("blocked_slots: artist_id kosong (seluruh studio)", all(r["artist_id"] == "" for r in k))
    cek("blocked_slots: tidak ada alasan pribadi yang rinci",
        all(r["jenis"] == "libur_nasional" or r["reason"] == "Tutup (keperluan pribadi)" for r in k))

    gagal = hasil.count(False)
    print(f"\n{len(hasil) - gagal}/{len(hasil)} cek lulus.")
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    main()
