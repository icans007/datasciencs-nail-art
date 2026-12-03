"""Penerapan koreksi dari owner (`koreksi_owner.csv`) ke data bersih.

Format file (header wajib):
    tabel, id, kolom, nilai_saat_ini, alasan_dicek, nilai_baru, catatan_owner

Aturan `nilai_baru`:
    (kosong)  -> belum dikonfirmasi, baris diabaikan
    OK        -> nilai saat ini sudah benar (status jadi `dikonfirmasi_owner`)
    <nilai>   -> ganti dengan nilai ini
Kolom khusus:
    _hapus           nilai_baru = ya  -> baris dihapus dari data
    _bukan_duplikat  nilai_baru = ya  -> booking yang tadinya dihapus sebagai duplikat dipulihkan
"""
import csv
import datetime as dt
import os
import re

KONFIRMASI = "dikonfirmasi_owner"
YA = {"ya", "y", "yes", "true", "1"}

KOLOM_BOOKING = {"tanggal_layanan", "tanggal_catat", "jam_mulai", "service_id", "customer_id",
                 "harga", "durasi_menit", "status", "pembayaran", "kanal", "rating", "catatan",
                 "_hapus", "_bukan_duplikat"}
KOLOM_PENGELUARAN = {"tanggal", "jumlah", "kategori", "metode_bayar", "keterangan", "_hapus"}

ENUM = {
    "status": {"selesai", "batal", "tidak_hadir", "dijadwalkan_ulang"},
    "kanal": {"whatsapp", "instagram", "walk_in"},
    "pembayaran": {"transfer", "qris", "tunai", "belum_tercatat"},
    "metode_bayar": {"transfer", "qris", "tunai"},
    "kategori": {"bahan", "sewa", "utilitas", "iklan", "alat", "transport", "pelatihan",
                 "belum_dikategorikan"},
}
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

# Flag yang hilang bila kolom terkait dikoreksi/dikonfirmasi owner.
FLAG_TERKAIT = {
    "tanggal_layanan": ("tanggal_",),
    "tanggal_catat": ("tanggal_", "jeda_"),
    "tanggal": ("tanggal_",),
    "harga": ("harga_",),
    "jumlah": ("jumlah_",),
    "kategori": ("kategori_",),
    "service_id": ("layanan_", "durasi_"),
    "customer_id": ("customer_id_", "no_hp_kosong", "nama_"),
    "pembayaran": ("pembayaran_",),
    "rating": ("rating_",),
    "durasi_menit": ("durasi_",),
}


class KoreksiError(ValueError):
    pass


# ------------------------------------------------------------------ parsing nilai
def parse_tanggal(s):
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise KoreksiError(f"tanggal '{s}' tidak dikenali (pakai YYYY-MM-DD atau DD/MM/YYYY)")


def parse_int(s):
    t = s.strip().lower().replace("rp", "").replace(" ", "")
    kali = 1
    if t.endswith(("rb", "k")):
        kali, t = 1000, t.rstrip("rbk")
    elif t.endswith("jt"):
        kali, t = 1_000_000, t[:-2]
    if kali > 1 and re.fullmatch(r"\d+([.,]\d+)?", t):
        return int(round(float(t.replace(",", ".")) * kali))
    digits = re.sub(r"[.,]", "", t)
    if not digits.isdigit():
        raise KoreksiError(f"angka '{s}' tidak valid")
    return int(digits) * kali


def parse_jam(s):
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})(?::\d{2})?", s.strip())
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise KoreksiError(f"jam '{s}' tidak valid (pakai HH:MM)")
    return f"{int(m.group(1)):02d}:{m.group(2)}"


def parse_enum(kolom, s):
    v = s.strip().lower().replace(" ", "_").replace("-", "_")
    if v not in ENUM[kolom]:
        raise KoreksiError(f"nilai '{s}' tidak valid untuk {kolom}; pilihan: {sorted(ENUM[kolom])}")
    return v


# ------------------------------------------------------------------ baca file
def load(path):
    """Kembalikan list koreksi yang sudah diisi (nilai_baru tidak kosong)."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        delim = ";" if sample.count(";") > sample.count(",") else ","
        rows = list(csv.DictReader(fh, delimiter=delim))
    wajib = {"tabel", "id", "kolom", "nilai_baru"}
    if rows and not wajib <= set(rows[0]):
        raise KoreksiError(f"{path}: header wajib {sorted(wajib)}")
    out = []
    for n, r in enumerate(rows, start=2):
        if not (r.get("nilai_baru") or "").strip():
            continue
        r = {k: (v or "").strip() for k, v in r.items() if k}
        r["_baris"] = n
        tabel, kolom = r["tabel"].lower(), r["kolom"]
        allowed = {"booking": KOLOM_BOOKING, "pengeluaran": KOLOM_PENGELUARAN}.get(tabel)
        if allowed is None:
            raise KoreksiError(f"baris {n}: tabel '{r['tabel']}' harus booking/pengeluaran")
        if kolom not in allowed:
            raise KoreksiError(f"baris {n}: kolom '{kolom}' tidak bisa dikoreksi; pilihan: {sorted(allowed)}")
        r["tabel"] = tabel
        out.append(r)
    return out


def ids_bukan_duplikat(koreksi):
    return {k["id"] for k in koreksi
            if k["tabel"] == "booking" and k["kolom"] == "_bukan_duplikat" and k["nilai_baru"].lower() in YA}


def _buang_flag(rec, kolom):
    pref = FLAG_TERKAIT.get(kolom, ())
    rec["_flags"] = [f for f in rec["_flags"] if not f.startswith(pref)]


def _jam_selesai(rec):
    if rec["jam_mulai"] and rec["durasi_menit"]:
        h, m = map(int, rec["jam_mulai"].split(":"))
        t = h * 60 + m + rec["durasi_menit"]
        rec["jam_selesai"] = f"{t // 60:02d}:{t % 60:02d}"


# ------------------------------------------------------------------ terapkan
def apply_booking(data, koreksi, layanan_map, log):
    """Ubah `data` (list booking dengan key `_flags`) in-place. Kembalikan set id yang dihapus owner."""
    idx = {b["booking_id"]: b for b in data}
    hapus = set()
    for k in (k for k in koreksi if k["tabel"] == "booking"):
        kolom, nilai, bid, n = k["kolom"], k["nilai_baru"], k["id"], k["_baris"]
        if kolom == "_bukan_duplikat":
            continue  # ditangani saat deduplikasi
        b = idx.get(bid)
        if b is None:
            raise KoreksiError(f"baris {n}: booking_id '{bid}' tidak ditemukan")
        try:
            if kolom == "_hapus":
                if nilai.lower() in YA:
                    hapus.add(bid)
                    log("booking", bid, "*", "", "", "dihapus: koreksi owner")
                continue
            ok = nilai.upper() == "OK"
            lama = b.get(kolom)
            if not ok:
                if kolom in ("tanggal_layanan", "tanggal_catat"):
                    b[kolom] = parse_tanggal(nilai).isoformat()
                elif kolom in ("harga", "durasi_menit", "rating"):
                    b[kolom] = parse_int(nilai)
                    if kolom == "rating" and not 1 <= b[kolom] <= 5:
                        raise KoreksiError("rating harus 1-5")
                elif kolom == "jam_mulai":
                    b[kolom] = parse_jam(nilai)
                elif kolom in ENUM:
                    b[kolom] = parse_enum(kolom, nilai)
                elif kolom == "service_id":
                    sid = nilai.upper()
                    if sid not in layanan_map:
                        raise KoreksiError(f"service_id '{nilai}' tidak ada di katalog")
                    lay = layanan_map[sid]
                    b.update(service_id=sid, nama_layanan=lay["nama_layanan"],
                             kategori_layanan=lay["kategori"])
                    if b["durasi_menit"] is None:
                        b["durasi_menit"] = lay["durasi_menit"]
                else:  # customer_id, catatan
                    b[kolom] = nilai
        except KoreksiError as e:
            raise KoreksiError(f"baris {n} ({bid}.{kolom}): {e}") from None

        # Turunan & status.
        if kolom == "tanggal_layanan":
            b["status_tanggal"] = KONFIRMASI
        elif kolom == "tanggal_catat":
            b["status_tanggal_catat"] = KONFIRMASI
        elif kolom == "harga":
            b["status_harga"] = KONFIRMASI
        elif kolom == "durasi_menit":
            b["status_durasi"] = KONFIRMASI
        if kolom in ("tanggal_layanan", "tanggal_catat"):
            tl = dt.date.fromisoformat(b["tanggal_layanan"])
            b["hari"], b["bulan"] = HARI[tl.weekday()], tl.strftime("%Y-%m")
            b["jeda_hari"] = (tl - dt.date.fromisoformat(b["tanggal_catat"])).days
        if kolom in ("jam_mulai", "durasi_menit", "service_id"):
            _jam_selesai(b)
        if kolom in ("status", "harga"):
            if b["status"] != "selesai":
                b["pembayaran"], b["rating"] = None, None
            elif b["pembayaran"] is None:
                b["pembayaran"] = "belum_tercatat"
            b["pendapatan"] = (b["harga"] or 0) if b["status"] == "selesai" else 0
        _buang_flag(b, kolom)
        if "dikoreksi_owner" not in b["_flags"]:
            b["_flags"].append("dikoreksi_owner")
        log("booking", bid, kolom, lama, b.get(kolom),
            "dikonfirmasi owner" if ok else "koreksi owner" + (f" ({k['catatan_owner']})" if k.get("catatan_owner") else ""))
    return hapus


def apply_pengeluaran(data, koreksi, log):
    idx = {p["pengeluaran_id"]: p for p in data}
    hapus = set()
    for k in (k for k in koreksi if k["tabel"] == "pengeluaran"):
        kolom, nilai, pid, n = k["kolom"], k["nilai_baru"], k["id"], k["_baris"]
        p = idx.get(pid)
        if p is None:
            raise KoreksiError(f"baris {n}: pengeluaran_id '{pid}' tidak ditemukan")
        try:
            if kolom == "_hapus":
                if nilai.lower() in YA:
                    hapus.add(pid)
                    log("pengeluaran", pid, "*", "", "", "dihapus: koreksi owner")
                continue
            ok = nilai.upper() == "OK"
            lama = p.get(kolom)
            if not ok:
                if kolom == "tanggal":
                    d = parse_tanggal(nilai)
                    p["tanggal"], p["bulan"] = d.isoformat(), d.strftime("%Y-%m")
                elif kolom == "jumlah":
                    p["jumlah"] = parse_int(nilai)
                elif kolom in ENUM:
                    p[kolom] = parse_enum(kolom, nilai)
                else:
                    p[kolom] = nilai
        except KoreksiError as e:
            raise KoreksiError(f"baris {n} ({pid}.{kolom}): {e}") from None
        if kolom == "tanggal":
            p["status_tanggal"] = KONFIRMASI
        pref = FLAG_TERKAIT.get(kolom, ())
        p["flags"] = sorted(set([f for f in p["flags"] if not f.startswith(pref)] + ["dikoreksi_owner"]))
        log("pengeluaran", pid, kolom, lama, p.get(kolom),
            "dikonfirmasi owner" if ok else "koreksi owner" + (f" ({k['catatan_owner']})" if k.get("catatan_owner") else ""))
    return [p for p in data if p["pengeluaran_id"] not in hapus]
