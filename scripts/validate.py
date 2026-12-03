"""Validasi output hasil scripts/clean.py.  Jalankan: python3 scripts/validate.py"""
import collections
import csv
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
TABLES = ["layanan", "jam_operasional", "hari_libur", "booking", "booking_flag", "pengeluaran"]

ENUM = {
    "status": {"selesai", "batal", "tidak_hadir", "dijadwalkan_ulang"},
    "kanal": {"whatsapp", "instagram", "walk_in"},
    "pembayaran": {"transfer", "qris", "tunai", "belum_tercatat", None},
    "status_harga": {"asli", "estimasi_katalog_kosong", "estimasi_katalog_anomali",
                     "kosong_layanan_tidak_diketahui", "dikonfirmasi_owner"},
    "status_tanggal": {"asli", "saran_v2", "saran_otomatis", "perlu_dicek", "dikonfirmasi_owner"},
    "status_tanggal_catat": {"asli", "saran_v2", "saran_otomatis", "dikonfirmasi_owner"},
    "status_durasi": {"asli", "estimasi_katalog", "dikonfirmasi_owner", None},
    "hari": {"Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"},
}

hasil = []


def cek(nama, ok, detail=""):
    hasil.append(ok)
    print(f"[{'OK ' if ok else 'GAGAL'}] {nama}" + (f" -> {detail}" if detail and not ok else ""))


def load_json(n):
    with open(os.path.join(OUT, "json", f"{n}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def load_csv(n):
    with open(os.path.join(OUT, "csv", f"{n}.csv"), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def as_csv(v):
    if isinstance(v, list):
        return ";".join(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    return "" if v is None else str(v)


def is_date(s):
    try:
        dt.date.fromisoformat(s)
        return True
    except (TypeError, ValueError):
        return False


def main():
    data = {n: load_json(n) for n in TABLES}
    booking, layanan, peng = data["booking"], data["layanan"], data["pengeluaran"]
    ringkasan = load_json("ringkasan")
    with open(os.path.join(OUT, "log", "booking_dihapus.csv"), encoding="utf-8") as fh:
        dihapus = list(csv.DictReader(fh))

    # 1. CSV == JSON
    for n in TABLES:
        c = load_csv(n)
        j = data[n]
        same = len(c) == len(j) and all(
            {k: as_csv(v) for k, v in jr.items()} == cr for jr, cr in zip(j, c))
        cek(f"CSV dan JSON '{n}' identik ({len(j)} baris)", same)

    # 2. ID & duplikat
    ids = [b["booking_id"] for b in booking]
    cek("booking_id unik", len(ids) == len(set(ids)))
    cek("jumlah booking = 300 - dihapus", len(booking) == 300 - len(dihapus),
        f"{len(booking)} vs {300 - len(dihapus)}")
    cek("baris yang dihapus tidak ada lagi", not ({d["booking_id"] for d in dihapus} & set(ids)))
    key = collections.Counter((b["customer_id"], b["tanggal_layanan"], b["jam_mulai"], b["service_id"])
                              for b in booking if b["customer_id"]
                              and "bukan_duplikat_dikonfirmasi_owner" not in b["flags"])
    cek("tidak ada grup duplikat tersisa", all(v == 1 for v in key.values()))
    pid = [p["pengeluaran_id"] for p in peng]
    cek("pengeluaran_id unik", len(pid) == len(set(pid)))

    # 3. Tanggal & jam
    cek("semua tanggal booking ISO valid",
        all(is_date(b["tanggal_layanan"]) and is_date(b["tanggal_catat"]) for b in booking))
    luar = [b["booking_id"] for b in booking if b["status_tanggal"] not in ("perlu_dicek", "dikonfirmasi_owner")
            and not ("2026-03-01" <= b["tanggal_layanan"] <= "2026-10-31")]
    cek("tanggal layanan final dalam Mar-Okt 2026 (kecuali perlu_dicek/dikonfirmasi_owner)", not luar, luar)
    mundur = [b["booking_id"] for b in booking if b["tanggal_catat"] > b["tanggal_layanan"]
              and "tanggal_catat_setelah_tanggal_layanan" not in b["flags"]]
    cek("tanggal_catat <= tanggal_layanan (atau ditandai)", not mundur, mundur)
    hari_ok = all(b["hari"] == ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"][
        dt.date.fromisoformat(b["tanggal_layanan"]).weekday()] for b in booking)
    cek("kolom hari sesuai tanggal_layanan", hari_ok)
    cek("bulan sesuai tanggal_layanan", all(b["bulan"] == b["tanggal_layanan"][:7] for b in booking))
    jam_re = re.compile(r"^\d{2}:\d{2}$")
    cek("format jam HH:MM (jam_selesai boleh null bila durasi tidak diketahui)",
        all(jam_re.match(b["jam_mulai"] or "")
            and (jam_re.match(b["jam_selesai"] or "") or (b["jam_selesai"] is None and b["durasi_menit"] is None))
            for b in booking))
    cek("jam_selesai > jam_mulai", all(b["jam_selesai"] is None or b["jam_selesai"] > b["jam_mulai"]
                                       for b in booking))
    otomatis = [p for p in peng if p["status_tanggal"] != "dikonfirmasi_owner"]
    cek("tanggal pengeluaran valid & urut ID (kecuali dikonfirmasi_owner)",
        all(is_date(p["tanggal"]) for p in peng)
        and [p["tanggal"] for p in otomatis] == sorted(p["tanggal"] for p in otomatis))

    # 4. Enum & referensi
    for k, allowed in ENUM.items():
        bad = {b[k] for b in booking} - allowed
        cek(f"enum '{k}' valid", not bad, bad)
    sid = {l["service_id"] for l in layanan}
    cek("service_id booking ada di katalog (atau null)",
        all(b["service_id"] is None or b["service_id"] in sid for b in booking))
    cek("rating 1-5 atau null", all(b["rating"] is None or 1 <= b["rating"] <= 5 for b in booking))
    cek("rating hanya untuk booking selesai",
        all(b["rating"] is None or b["status"] == "selesai" for b in booking))
    cek("pembayaran null hanya untuk status non-selesai",
        all((b["pembayaran"] is None) == (b["status"] != "selesai") for b in booking))

    # 5. Pendapatan & ringkasan
    cek("pendapatan hanya dari booking selesai",
        all(b["pendapatan"] == 0 for b in booking if b["status"] != "selesai"))
    cek("pendapatan selesai = harga",
        all(b["pendapatan"] == (b["harga"] or 0) for b in booking if b["status"] == "selesai"))
    total = sum(b["pendapatan"] for b in booking)
    cek("total pendapatan = ringkasan", total == ringkasan["angka_utama"]["pendapatan_selesai"])
    cek("total pengeluaran = ringkasan",
        sum(p["jumlah"] for p in peng) == ringkasan["angka_utama"]["total_pengeluaran"])
    cek("booking_flag konsisten dengan booking.flags",
        sorted((f["booking_id"], f["flag"]) for f in data["booking_flag"])
        == sorted((b["booking_id"], f) for b in booking for f in b["flags"]))

    gagal = hasil.count(False)
    print(f"\n{len(hasil) - gagal}/{len(hasil)} cek lulus.")
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    main()
