"""Buat seed reservasi DEMO untuk backend (model Prisma Booking + BookingStatusHistory).

Jalankan setelah clean.py & buat_seed_backend.py:
    python3 scripts/buat_seed_demo.py [--hari-ini 2026-12-12] [--hari-demo 2026-12-14,2026-12-15,2026-12-16]
                                     [--sampai 2027-01-15] [--seed 2026]

`--hari-ini` = tanggal saat seed dimasukkan ke database (default: hari ini). Reservasi sebelum
hari itu berstatus akhir (completed/no_show/cancelled); sesudahnya confirmed/pending.
Sebaiknya dijalankan ulang dengan --hari-ini = tanggal seeding, supaya status sesuai waktu.

Isi (data demo; nama & HP fiktif):
  asal = "dummy_v2"      : reservasi dummy v2 (disetujui owner) yang sudah dibersihkan, disesuaikan aturan aplikasi
  asal = "sintetis_pola" : reservasi buatan dari pola data dummy (hari×jam, layanan, lead time, status)
  asal = "skenario_demo" : slot terisi yang sengaja disiapkan untuk skenario demo "pesan jam yang sama harus gagal"
Nama & nomor HP fiktif (pola +628000000XXXX), sehingga tidak menghubungi siapa pun.
"""
import argparse
import bisect
import collections
import datetime as dt
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean import write_csv  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "output", "json")
SEED = os.path.join(ROOT, "output", "seed_backend")
OUT = os.path.join(ROOT, "output", "seed_demo")

STEP, BUFFER, MAX_ADVANCE = 30, 15, 60          # = SLOT_STEP_MINUTES, BOOKING_BUFFER_MINUTES, MAX_ADVANCE_DAYS
WIB = dt.timezone(dt.timedelta(hours=7))
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
STATUS = {"selesai": "completed", "tidak_hadir": "no_show", "batal": "cancelled"}
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"    # sama dengan src/utils/booking-code.ts
# Nama depan fiktif (umum di Indonesia) + inisial; tidak merujuk orang tertentu.
NAMA = ["Ayu", "Dinda", "Putri", "Nadia", "Rina", "Salsa", "Tiara", "Aulia", "Citra", "Dewi", "Fitri", "Intan",
        "Karin", "Laras", "Maya", "Nisa", "Olivia", "Rara", "Sinta", "Tasya", "Vina", "Wulan", "Yuni", "Zahra",
        "Amel", "Bella", "Cindy", "Dita", "Elsa", "Gita", "Hana", "Indah", "Jihan", "Kirana", "Lia", "Mega",
        "Naura", "Puspa", "Rani", "Siska", "Tari", "Umi", "Vira", "Winda", "Yasmin", "Zaskia"]
INISIAL = "ABDFHKMNPRSTWY"
# Catatan yang berupa keterangan internal (bukan pesan customer) masuk admin_note.
KATA_INTERNAL = ("batal", "cancel", "tdk hadir", "tidak hadir", "lupa tf", "dp ", "diskon", "dichat", "ditunggu",
                 "telat", "pelanggan lama", "pertama kali")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def ke_menit(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def iso(d, menit=0):
    return dt.datetime.combine(d, dt.time()).replace(tzinfo=WIB) + dt.timedelta(minutes=menit)


def fmt(t):
    return t.isoformat(timespec="seconds")


class Studio:
    """Aturan slot backend: jam buka, istirahat, libur, grid 30 menit, jeda 15 menit antar-reservasi aktif."""

    def __init__(self, jam, libur):
        self.jam = {j["day_of_week"]: j for j in jam}
        self.libur = {l["start_at"][:10] for l in libur}
        self.terisi = collections.defaultdict(list)   # tanggal -> [(mulai, selesai)] reservasi yang menempati slot

    def hari(self, d):
        return self.jam[(d.weekday() + 1) % 7]       # Python Senin=0 -> backend Minggu=0

    def buka(self, d):
        return self.hari(d)["is_open"] and d.isoformat() not in self.libur

    def muat(self, d, mulai, durasi, abaikan=None):
        j = self.hari(d)
        if not self.buka(d):
            return False
        o, c = ke_menit(j["open_time"]), ke_menit(j["close_time"])
        selesai = mulai + durasi
        if mulai < o or selesai > c or (mulai - o) % STEP:
            return False
        if j["break_start"] and mulai < ke_menit(j["break_end"]) and selesai > ke_menit(j["break_start"]):
            return False
        for a, b in self.terisi[d]:
            if (a, b) == abaikan:
                continue
            if mulai < b + BUFFER and a < selesai + BUFFER:
                return False
        return True

    def slot(self, d):
        j = self.hari(d)
        return range(ke_menit(j["open_time"]), ke_menit(j["close_time"]), STEP) if self.buka(d) else range(0)

    def isi(self, d, mulai, durasi):
        self.terisi[d].append((mulai, mulai + durasi))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hari-ini", default=dt.date.today().isoformat())
    ap.add_argument("--hari-demo", default="2026-12-14,2026-12-15,2026-12-16")
    ap.add_argument("--sampai", default=None, help="tanggal terakhir jadwal mendatang (default: hari-ini + 35 hari)")
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    hari_ini = dt.date.fromisoformat(a.hari_ini)
    sekarang = iso(hari_ini, 8 * 60)                # "waktu seeding": jam 08:00 WIB pada hari-ini
    hari_demo = [dt.date.fromisoformat(x) for x in a.hari_demo.split(",") if x]
    sampai = dt.date.fromisoformat(a.sampai) if a.sampai else hari_ini + dt.timedelta(days=35)
    sampai = max([sampai] + hari_demo)

    booking = load(os.path.join(JS, "booking.json"))
    services = {s["service_code"]: s for s in load(os.path.join(SEED, "services.json"))}
    studio = Studio(load(os.path.join(SEED, "jam_operasional.json")), load(os.path.join(SEED, "blocked_slots.json")))

    # ------------------------------------------------------------------ pola dari data dummy
    aktif = [b for b in booking if b["status_tanggal"] != "perlu_dicek"]
    awal_pola, akhir_pola = dt.date(2026, 4, 1), dt.date(2026, 10, 31)
    jumlah_hari = collections.Counter()
    d = awal_pola
    while d <= akhir_pola:
        if studio.buka(d):
            jumlah_hari[d.weekday()] += 1
        d += dt.timedelta(days=1)
    per_weekday = collections.Counter(dt.date.fromisoformat(b["tanggal_layanan"]).weekday() for b in aktif
                                      if awal_pola.isoformat() <= b["tanggal_layanan"] <= akhir_pola.isoformat())
    rata_harian = {w: per_weekday[w] / jumlah_hari[w] for w in jumlah_hari}
    jam_mulai = collections.defaultdict(list)
    for b in aktif:
        jam_mulai[dt.date.fromisoformat(b["tanggal_layanan"]).weekday()].append(ke_menit(b["jam_mulai"]))
    layanan_bobot = collections.Counter(b["service_id"] for b in aktif if b["service_id"])
    kode_layanan, bobot_layanan = zip(*sorted(layanan_bobot.items()))
    lead_walkin = sorted(b["jeda_hari"] for b in aktif if b["kanal"] == "walk_in" and b["jeda_hari"] >= 0)
    lead_chat = sorted(b["jeda_hari"] for b in aktif if b["kanal"] != "walk_in" and b["jeda_hari"] >= 0)
    p_walkin = sum(b["kanal"] == "walk_in" for b in aktif) / len(aktif)
    n_status = collections.Counter(b["status"] for b in aktif)
    p_batal, p_ulang = n_status["batal"] / len(aktif), n_status["dijadwalkan_ulang"] / len(aktif)
    p_noshow = n_status["tidak_hadir"] / (n_status["selesai"] + n_status["tidak_hadir"])
    catatan_customer = [b["catatan"] for b in aktif if b["catatan"]
                        and not any(k in b["catatan"].lower() for k in KATA_INTERNAL)]
    p_catatan = len(catatan_customer) / len(aktif)
    alasan_batal = [b["catatan"] for b in aktif if b["status"] == "batal" and b["catatan"]
                    and any(k in b["catatan"].lower() for k in ("batal", "cancel", "sakit"))]

    # ------------------------------------------------------------------ pelanggan fiktif
    pelanggan = {}
    frek = collections.Counter(b["customer_id"] for b in booking if b["customer_id"])

    def profil(cid):
        if cid not in pelanggan:
            i = len(pelanggan) + 1
            pelanggan[cid] = {"name": f"{NAMA[(i * 7) % len(NAMA)]} {INISIAL[(i * 3) % len(INISIAL)]}.",
                              "phone": f"+628000000{i:04d}"}
        return pelanggan[cid]

    def pelanggan_baru():
        return f"DEMO-{len(pelanggan) + 1:04d}"

    def pilih_pelanggan():
        if rnd.random() < 0.4 and frek:                # ±40% reservasi dari pelanggan berulang (pola dummy)
            ids, w = zip(*frek.items())
            return rnd.choices(ids, w)[0]
        return pelanggan_baru()

    kode_terpakai = set()

    def kode(d):
        while True:
            c = f"NP-{d:%Y%m%d}-" + "".join(rnd.choice(ALPHABET) for _ in range(4))
            if c not in kode_terpakai:
                kode_terpakai.add(c)
                return c

    reservasi, riwayat, dibuang = [], [], collections.Counter()

    def tambah(*, d, mulai, sc, cid, status, sumber, asal, lead, catatan=None, admin_note=None, alasan=None,
               id_sumber=None, walkin=False, dibuat=None):
        s = services[sc]
        start, end = iso(d, mulai), iso(d, mulai + s["duration_minutes"])
        if dibuat is None:
            hari_buat = d - dt.timedelta(days=lead)
            if lead == 0:
                awal = max(7 * 60, mulai - (15 if walkin else 240))
                dibuat = iso(hari_buat, rnd.randint(awal, max(awal, mulai - (5 if walkin else 30))))
            else:
                dibuat = iso(hari_buat, rnd.randint(8 * 60, 21 * 60))
        if dibuat > sekarang:
            dibuat = sekarang - dt.timedelta(minutes=rnd.randint(10, 600))
        if dibuat >= start:
            dibuat = start - dt.timedelta(minutes=10)
        p = profil(cid)
        code = kode(d)
        hist = []
        if sumber == "online":
            hist.append((None, "pending", None, dibuat, None))
            confirmed_at = None
            if status != "pending":
                confirmed_at = min(start - dt.timedelta(minutes=5), dibuat + dt.timedelta(minutes=rnd.randint(5, 240)))
                if status != "cancelled" or rnd.random() < 0.7:
                    hist.append(("pending", "confirmed", "owner", confirmed_at, None))
                else:
                    confirmed_at = None
        else:  # reservasi yang dicatat owner lewat admin langsung confirmed
            confirmed_at = dibuat
            hist.append((None, "confirmed", "owner", dibuat, None))
        if status == "completed":
            hist.append(("confirmed", "completed", "owner", end + dt.timedelta(minutes=rnd.randint(5, 90)), None))
        elif status == "no_show":
            hist.append(("confirmed", "no_show", "owner", start + dt.timedelta(minutes=rnd.randint(30, 120)), None))
        elif status == "cancelled":
            last = hist[-1][3]
            t = last + (start - last) * rnd.uniform(0.2, 0.95)
            hist.append((hist[-1][1], "cancelled", None if sumber == "online" else "owner", t, alasan))
        reservasi.append({
            "booking_code": code, "status": status, "source": sumber, "service_code": sc,
            "service_name": s["name"], "start_at": fmt(start), "end_at": fmt(end),
            "customer_name": p["name"], "customer_phone": p["phone"],
            "customer_note": catatan, "reference_image_url": None, "total_price": s["price"],
            "cancel_reason": alasan if status == "cancelled" else None, "admin_note": admin_note,
            "confirmed_at": fmt(confirmed_at) if confirmed_at else None, "created_at": fmt(dibuat),
            "asal": asal, "id_sumber": id_sumber,
        })
        for fr, to, by, at, rs in hist:
            riwayat.append({"booking_code": code, "from_status": fr, "to_status": to, "changed_by": by,
                            "changed_at": fmt(at), "reason": rs})
        if status in ("pending", "confirmed", "completed", "no_show"):
            studio.isi(d, mulai, s["duration_minutes"])
        return code

    def cari_slot(d, mulai_awal, durasi):
        for m in [x for x in studio.slot(d) if x >= mulai_awal] + [x for x in studio.slot(d) if x < mulai_awal]:
            if studio.muat(d, m, durasi):
                return m
        return None

    # ------------------------------------------------------------------ 0. slot skenario demo (dipesan lebih dulu)
    skenario = []
    for i, d in enumerate(hari_demo):
        if not studio.buka(d):
            continue
        if i == 0:   # hari demo pertama: slot 15:00 sudah terisi -> customer yang memesan 15:00 harus ditolak
            sc = "S04"
            cid = pelanggan_baru()
            dibuat = min(sekarang - dt.timedelta(hours=20), iso(d, 15 * 60) - dt.timedelta(days=3))
            code = tambah(d=d, mulai=15 * 60, sc=sc, cid=cid, status="confirmed", sumber="admin",
                          asal="skenario_demo", lead=0, dibuat=dibuat,
                          admin_note="Slot skenario demo: coba pesan Gel Polish Polos jam 15:00 di hari ini (harus gagal)")
            skenario.append({"tanggal": d.isoformat(), "jam": "15:00", "booking_code": code, "layanan": services[sc]["name"],
                             "skenario": "Pesan jam yang sama sebagai customer harus ditolak 409 SLOT_UNAVAILABLE"})

    # ------------------------------------------------------------------ 1. riwayat dari dummy v2
    for b in sorted(aktif, key=lambda x: (x["tanggal_layanan"], x["jam_mulai"])):
        d = dt.date.fromisoformat(b["tanggal_layanan"])
        if not b["service_id"]:
            dibuang["layanan_tidak_diketahui"] += 1
            continue
        if iso(d, ke_menit(b["jam_mulai"])) >= sekarang:
            dibuang["setelah_hari_ini"] += 1
            continue
        s = services[b["service_id"]]
        cid = b["customer_id"] or pelanggan_baru()
        catatan = b["catatan"] if b["catatan"] and not any(k in b["catatan"].lower() for k in KATA_INTERNAL) else None
        note = b["catatan"] if b["catatan"] and catatan is None else None
        lead = max(0, b["jeda_hari"])
        walkin = b["kanal"] == "walk_in"
        if b["status"] == "dijadwalkan_ulang":
            # Jadwal asli dicatat batal ("dijadwalkan ulang"), lalu reservasi baru ±7 hari kemudian di slot yang muat.
            tambah(d=d, mulai=ke_menit(b["jam_mulai"]), sc=b["service_id"], cid=cid, status="cancelled", sumber="admin",
                   asal="dummy_v2", lead=lead, catatan=catatan, admin_note=note, id_sumber=b["booking_id"],
                   alasan="Dijadwalkan ulang atas permintaan customer")
            for geser in range(7, 15):
                d2 = d + dt.timedelta(days=geser)
                m2 = cari_slot(d2, ke_menit(b["jam_mulai"]), s["duration_minutes"]) if studio.buka(d2) else None
                if m2 is not None and iso(d2, m2) < sekarang:
                    tambah(d=d2, mulai=m2, sc=b["service_id"], cid=cid,
                           status="no_show" if rnd.random() < p_noshow else "completed", sumber="admin",
                           asal="dummy_v2", lead=geser, catatan=catatan, id_sumber=b["booking_id"],
                           admin_note="Jadwal pengganti (dijadwalkan ulang)")
                    break
            continue
        status = STATUS[b["status"]]
        mulai = ke_menit(b["jam_mulai"])
        if status != "cancelled" and not studio.muat(d, mulai, s["duration_minutes"]):
            m2 = cari_slot(d, mulai, s["duration_minutes"])
            if m2 is None:
                dibuang["tidak_ada_slot_sesuai_aturan"] += 1
                continue
            dibuang["digeser_ke_slot_terdekat"] += 1
            mulai = m2
        elif status == "cancelled" and not (studio.buka(d) and studio.muat(d, mulai, s["duration_minutes"])):
            # Reservasi batal tetap harus berada di slot yang sah saat dibuat.
            m2 = cari_slot(d, mulai, s["duration_minutes"])
            if m2 is None:
                dibuang["tidak_ada_slot_sesuai_aturan"] += 1
                continue
            mulai = m2
        alasan = None
        if status == "cancelled":
            alasan = rnd.choice(alasan_batal) if alasan_batal else "Dibatalkan customer"
            alasan = alasan[0].upper() + alasan[1:]
        tambah(d=d, mulai=mulai, sc=b["service_id"], cid=cid, status=status, sumber="admin", asal="dummy_v2",
               lead=lead, catatan=catatan, admin_note=note, alasan=alasan, id_sumber=b["booking_id"], walkin=walkin)

    # ------------------------------------------------------------------ 2. sintetis berpola: 1 Nov s.d. `sampai`
    d = max(akhir_pola + dt.timedelta(days=1), dt.date(2026, 11, 1))
    while d <= sampai:
        if not studio.buka(d):
            d += dt.timedelta(days=1)
            continue
        target = rata_harian.get(d.weekday(), 0)
        n = sum(rnd.random() < target / 4 for _ in range(4)) if target <= 4 else round(target)
        if d in hari_demo:
            n = min(n, 2)                              # hari demo: sisakan banyak slot kosong
        hari_ke_depan = (d - hari_ini).days
        for _ in range(n):
            walkin = rnd.random() < p_walkin
            pool = lead_walkin if walkin else lead_chat
            if hari_ke_depan > 0:
                if walkin:
                    continue                           # walk-in di masa depan belum terjadi
                i = bisect.bisect_left(pool, hari_ke_depan)
                if i >= len(pool) or rnd.random() > (len(pool) - i) / len(pool) * 3:
                    continue                           # sebagian besar reservasi jauh hari belum masuk
                lead = rnd.choice(pool[i:])
            else:
                lead = rnd.choice(pool)
            lead = min(lead, MAX_ADVANCE)
            sc = rnd.choices(kode_layanan, bobot_layanan)[0]
            dur = services[sc]["duration_minutes"]
            mulai = None
            for _ in range(25):
                m = rnd.choice(jam_mulai[d.weekday()])
                if d in hari_demo and m >= 13 * 60:
                    continue                           # hari demo: siang-sore dikosongkan untuk dicoba owner
                if studio.muat(d, m, dur):
                    mulai = m
                    break
            if mulai is None:
                continue
            masa_lalu = iso(d, mulai) < sekarang
            r = rnd.random()
            if r < p_batal + p_ulang:
                status = "cancelled"
                alasan = ("Dijadwalkan ulang atas permintaan customer" if r >= p_batal else
                          (rnd.choice(alasan_batal) if alasan_batal else "Dibatalkan customer"))
                alasan = alasan[0].upper() + alasan[1:]
            else:
                alasan = None
                status = ("no_show" if rnd.random() < p_noshow else "completed") if masa_lalu else "confirmed"
            if status == "cancelled" and not masa_lalu and rnd.random() < 0.5:
                status, alasan = "confirmed", None    # sebagian pembatalan jadwal mendatang belum terjadi
            catatan = rnd.choice(catatan_customer) if catatan_customer and rnd.random() < p_catatan else None
            tambah(d=d, mulai=mulai, sc=sc, cid=pilih_pelanggan(), status=status, sumber="admin",
                   asal="sintetis_pola", lead=lead, catatan=catatan, alasan=alasan, walkin=walkin)
        d += dt.timedelta(days=1)

    # ------------------------------------------------------------------ 3. contoh reservasi online pending
    # Untuk demo alur konfirmasi: 3 reservasi terdekat (sintetis) diubah menjadi online & pending, dibuat kemarin malam.
    calon = sorted((r for r in reservasi if r["asal"] == "sintetis_pola" and r["status"] == "confirmed"
                    and r["start_at"] >= fmt(sekarang + dt.timedelta(days=1))), key=lambda r: r["start_at"])[:3]
    for r in calon:
        dibuat = sekarang - dt.timedelta(hours=rnd.randint(9, 14))
        r.update(source="online", status="pending", confirmed_at=None, created_at=fmt(dibuat),
                 admin_note="Contoh reservasi online menunggu konfirmasi (demo)")
        riwayat[:] = [h for h in riwayat if h["booking_code"] != r["booking_code"]]
        riwayat.append({"booking_code": r["booking_code"], "from_status": None, "to_status": "pending",
                        "changed_by": None, "changed_at": fmt(dibuat), "reason": None})

    reservasi.sort(key=lambda r: r["start_at"])
    riwayat.sort(key=lambda h: (h["booking_code"], h["changed_at"]))

    os.makedirs(OUT, exist_ok=True)
    meta = {
        "jenis_data": "demo",
        "catatan": "Data demo: gabungan data reservasi yang disetujui owner dan reservasi sintetis berpola. "
                   "Nama & nomor HP fiktif.",
        "dibuat_dengan": " ".join(["python3 scripts/buat_seed_demo.py"] + sys.argv[1:]),
        "hari_ini": hari_ini.isoformat(), "waktu_patokan": fmt(sekarang),
        "hari_demo": [x.isoformat() for x in hari_demo], "sampai": sampai.isoformat(), "seed": a.seed,
        "aturan": {"SLOT_STEP_MINUTES": STEP, "BOOKING_BUFFER_MINUTES": BUFFER, "MAX_ADVANCE_DAYS": MAX_ADVANCE},
        "jumlah": {"reservasi": len(reservasi), "riwayat_status": len(riwayat),
                   "per_status": dict(collections.Counter(r["status"] for r in reservasi)),
                   "per_asal": dict(collections.Counter(r["asal"] for r in reservasi)),
                   "per_source": dict(collections.Counter(r["source"] for r in reservasi)),
                   "pelanggan_fiktif": len(pelanggan)},
        "penyesuaian_dummy_v2": dict(dibuang),
        "skenario_demo": skenario,
    }
    for name, rows in (("reservasi", reservasi), ("booking_status_history", riwayat)):
        write_csv(os.path.join(OUT, f"{name}.csv"), rows)
        with open(os.path.join(OUT, f"{name}.json"), "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(json.dumps(meta["jumlah"], ensure_ascii=False))
    print("penyesuaian dummy v2:", dict(dibuang))
    print("skenario:", skenario)


if __name__ == "__main__":
    main()
