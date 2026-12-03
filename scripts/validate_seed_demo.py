"""Validasi output/seed_demo terhadap aturan backend (Prisma schema, migrasi, PRD FR-03/FR-04/FR-07).

Jalankan:  python3 scripts/validate_seed_demo.py
"""
import collections
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(ROOT, "output", "seed_demo")
SEED = os.path.join(ROOT, "output", "seed_backend")
STATUS = {"pending", "confirmed", "completed", "cancelled", "no_show"}
MENEMPATI = {"pending", "confirmed", "completed", "no_show"}
TRANSISI = {None: {"pending", "confirmed"}, "pending": {"confirmed", "cancelled"},
            "confirmed": {"completed", "cancelled", "no_show"}}
hasil = []


def cek(nama, ok, detail=""):
    hasil.append(ok)
    print(f"[{'OK ' if ok else 'GAGAL'}] {nama}" + (f" -> {str(detail)[:300]}" if detail and not ok else ""))


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def t(s):
    return dt.datetime.fromisoformat(s) if s else None


def menit(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def main():
    r = load(os.path.join(DEMO, "reservasi.json"))
    h = load(os.path.join(DEMO, "booking_status_history.json"))
    meta = load(os.path.join(DEMO, "meta.json"))
    svc = {s["service_code"]: s for s in load(os.path.join(SEED, "services.json"))}
    jam = {j["day_of_week"]: j for j in load(os.path.join(SEED, "jam_operasional.json"))}
    libur = {b["start_at"][:10] for b in load(os.path.join(SEED, "blocked_slots.json"))}
    now = t(meta["waktu_patokan"])
    buf, step, maxadv = (meta["aturan"][k] for k in ("BOOKING_BUFFER_MINUTES", "SLOT_STEP_MINUTES", "MAX_ADVANCE_DAYS"))

    codes = [x["booking_code"] for x in r]
    cek("booking_code unik", len(codes) == len(set(codes)))
    pola = re.compile(r"^NP-(\d{8})-[ABCDEFGHJKMNPQRSTUVWXYZ23456789]{4}$")
    cek("booking_code format NP-YYYYMMDD-XXXX & tanggal = hari layanan",
        all(pola.match(x["booking_code"]) and pola.match(x["booking_code"]).group(1) == x["start_at"][:10].replace("-", "")
            for x in r))
    cek("status & source sesuai enum", all(x["status"] in STATUS and x["source"] in ("online", "admin") for x in r))
    cek("service_code ada di services seed", all(x["service_code"] in svc for x in r))
    cek("total_price = price layanan (snapshot)", all(x["total_price"] == svc[x["service_code"]]["price"] for x in r))
    cek("end_at - start_at = durasi layanan",
        all((t(x["end_at"]) - t(x["start_at"])).total_seconds() / 60 == svc[x["service_code"]]["duration_minutes"] for x in r))
    cek("semua waktu ISO 8601 +07:00",
        all(t(x[k]).utcoffset() == dt.timedelta(hours=7) for x in r for k in ("start_at", "end_at", "created_at", "confirmed_at") if x[k]))

    def aturan_slot(x):
        s, e = t(x["start_at"]), t(x["end_at"])
        j = jam[(s.weekday() + 1) % 7]
        if not j["is_open"] or s.date().isoformat() in libur or s.date() != e.date():
            return False
        a, b = s.hour * 60 + s.minute, e.hour * 60 + e.minute
        o, c = menit(j["open_time"]), menit(j["close_time"])
        if a < o or b > c or (a - o) % step:
            return False
        return not (j["break_start"] and a < menit(j["break_end"]) and b > menit(j["break_start"]))
    bad = [x["booking_code"] for x in r if not aturan_slot(x)]
    cek("slot di jam buka, grid 30 menit, tidak melewati istirahat/tutup, bukan hari tutup/libur", not bad, bad)

    per_hari = collections.defaultdict(list)
    for x in r:
        if x["status"] in MENEMPATI:
            per_hari[x["start_at"][:10]].append((t(x["start_at"]), t(x["end_at"]), x["booking_code"]))
    bentrok = []
    for v in per_hari.values():
        v.sort()
        for (s1, e1, c1), (s2, e2, c2) in zip(v, v[1:]):
            if s2 < e1 + dt.timedelta(minutes=buf):
                bentrok.append((c1, c2))
    cek(f"tidak ada tumpang tindih / jeda < {buf} menit antar reservasi yang menempati slot", not bentrok, bentrok)

    cek("created_at < start_at dan <= waktu patokan",
        all(t(x["created_at"]) < t(x["start_at"]) and t(x["created_at"]) <= now for x in r))
    cek(f"lead time <= MAX_ADVANCE_DAYS ({maxadv})",
        all((t(x["start_at"]).date() - t(x["created_at"]).date()).days <= maxadv for x in r))
    cek("status akhir (completed/no_show) hanya untuk jadwal yang sudah lewat",
        all(t(x["start_at"]) < now for x in r if x["status"] in ("completed", "no_show")))
    cek("status aktif (pending/confirmed) hanya untuk jadwal mendatang",
        all(t(x["start_at"]) >= now for x in r if x["status"] in ("pending", "confirmed")))
    cek("pending hanya dari source online (admin langsung confirmed)",
        all(x["source"] == "online" for x in r if x["status"] == "pending"))
    cek("cancelled wajib punya cancel_reason (<=255)",
        all(x["cancel_reason"] and len(x["cancel_reason"]) <= 255 for x in r if x["status"] == "cancelled"))
    cek("confirmed_at ada untuk confirmed/completed/no_show & >= created_at",
        all(x["confirmed_at"] and t(x["confirmed_at"]) >= t(x["created_at"]) for x in r
            if x["status"] in ("confirmed", "completed", "no_show")))
    cek("pending tanpa confirmed_at", all(x["confirmed_at"] is None for x in r if x["status"] == "pending"))
    cek("nomor HP E.164 fiktif (+628000000XXXX)", all(re.fullmatch(r"\+628000000\d{4}", x["customer_phone"]) for x in r))
    cek("nomor HP lolos aturan normalizePhone backend (^8\\d{8,12}$)",
        all(re.fullmatch(r"8\d{8,12}", x["customer_phone"][3:]) for x in r))
    cek("customer_name 1-100, customer_note <= 500",
        all(1 <= len(x["customer_name"]) <= 100 and (x["customer_note"] is None or len(x["customer_note"]) <= 500) for x in r))
    satu_hp = collections.defaultdict(set)
    for x in r:
        satu_hp[x["customer_phone"]].add(x["customer_name"])
    cek("satu nomor HP = satu nama pelanggan", all(len(v) == 1 for v in satu_hp.values()))

    # Riwayat status (FR-07 / FR-11)
    per_kode = collections.defaultdict(list)
    for x in h:
        per_kode[x["booking_code"]].append(x)
    cek("setiap reservasi punya riwayat", set(per_kode) == set(codes))
    salah = []
    for x in r:
        hs = sorted(per_kode[x["booking_code"]], key=lambda y: y["changed_at"])
        ok = hs[0]["from_status"] is None and hs[-1]["to_status"] == x["status"]
        ok &= all(a["to_status"] == b["from_status"] for a, b in zip(hs, hs[1:]))
        ok &= all(y["to_status"] in TRANSISI.get(y["from_status"], set()) for y in hs)
        ok &= all(t(a["changed_at"]) <= t(b["changed_at"]) for a, b in zip(hs, hs[1:]))
        ok &= t(hs[0]["changed_at"]) == t(x["created_at"])
        ok &= all(t(y["changed_at"]) >= t(x["start_at"]) for y in hs if y["to_status"] in ("completed", "no_show"))
        if not ok:
            salah.append(x["booking_code"])
    cek("riwayat: mulai dari null = created_at, transisi valid (FR-07), urut waktu, completed/no_show setelah "
        "jadwal mulai, berakhir di status reservasi", not salah, salah[:10])

    # Kesiapan demo
    for d in meta["hari_demo"]:
        dd = dt.date.fromisoformat(d)
        j = jam[(dd.weekday() + 1) % 7]
        if not j["is_open"]:
            continue
        isi = sorted(per_hari.get(d, []))
        kosong = 0
        for m in range(menit(j["open_time"]), menit(j["close_time"]), step):
            s = dt.datetime.combine(dd, dt.time(m // 60, m % 60), tzinfo=dt.timezone(dt.timedelta(hours=7)))
            e = s + dt.timedelta(minutes=60)
            if e.hour * 60 + e.minute > menit(j["close_time"]):
                continue
            if j["break_start"] and m < menit(j["break_end"]) and m + 60 > menit(j["break_start"]):
                continue
            if all(not (s < e2 + dt.timedelta(minutes=buf) and s2 < e + dt.timedelta(minutes=buf)) for s2, e2, _ in isi):
                kosong += 1
        cek(f"hari demo {d}: tersedia >= 4 slot kosong untuk layanan 60 menit", kosong >= 4, kosong)
    for s in meta["skenario_demo"]:
        x = next((y for y in r if y["booking_code"] == s["booking_code"]), None)
        cek(f"skenario demo {s['tanggal']} {s['jam']} terisi & confirmed",
            x is not None and x["status"] == "confirmed" and x["start_at"][11:16] == s["jam"])

    gagal = hasil.count(False)
    print(f"\n{len(hasil) - gagal}/{len(hasil)} cek lulus.")
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    main()
