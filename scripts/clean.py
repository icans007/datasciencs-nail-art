"""Bersihkan `dataset baru.xlsx` (v2) menjadi CSV + JSON siap-pakai aplikasi.

Jalankan dari root proyek:  python3 scripts/clean.py
Output: output/csv, output/json, output/log  (lihat PLAN.md / README.md)
"""
import collections
import csv
import datetime as dt
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import koreksi as kor  # noqa: E402
from xlsx_reader import excel_date, excel_time, read_workbook  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "dataset baru.xlsx")
KOREKSI = os.path.join(ROOT, "koreksi_owner.csv")
OUT = os.path.join(ROOT, "output")

PERIODE_MULAI = dt.date(2026, 3, 1)
PERIODE_AKHIR = dt.date(2026, 10, 31)
CATAT_MULAI = dt.date(2026, 1, 1)  # tanggal catat boleh sebelum periode layanan
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
TIDAK_MENEMPATI_SLOT = {"batal", "dijadwalkan_ulang"}

# Flag v2 yang dihitung ulang dari data final (dibuang dulu, lalu dihitung lagi).
FLAG_DIHITUNG_ULANG = {
    "kemungkinan_duplikat",
    "jadwal_bentrok",
    "selesai_lewat_jam_tutup",
    "melewati_jam_istirahat",
    "booking_hari_minggu_tutup",
    "tanggal_di_luar_periode_mar_okt_2026",
    "tanggal_tidak_logis_tanpa_saran",
    "tanggal_catat_setelah_tanggal_layanan",
    "jeda_catat_ke_layanan_lebih_60_hari",
    "harga_nol",
    "tanggal_kemungkinan_salah_ada_saran",  # diganti tanggal_saran_v2
}

ENUM_STATUS = {"Selesai": "selesai", "Batal": "batal", "Tidak Hadir": "tidak_hadir",
               "Dijadwalkan Ulang": "dijadwalkan_ulang"}
ENUM_KANAL = {"WhatsApp": "whatsapp", "Instagram": "instagram", "Walk-in": "walk_in"}
ENUM_BAYAR = {"Transfer": "transfer", "QRIS": "qris", "Tunai": "tunai",
              "Belum tercatat": "belum_tercatat", "-": None, "": None}
ENUM_STATUS_HARGA = {
    "Asli": "asli",
    "Estimasi katalog (kosong)": "estimasi_katalog_kosong",
    "Estimasi katalog (anomali)": "estimasi_katalog_anomali",
    "Kosong (layanan tidak diketahui)": "kosong_layanan_tidak_diketahui",
}
ENUM_STATUS_TANGGAL = {"OK": "asli", "Saran dipakai (konfirmasi)": "saran_v2",
                       "Perlu dicek": "perlu_dicek"}

perubahan = []  # log before/after


def log(tabel, rid, kolom, lama, baru, alasan):
    perubahan.append({"tabel": tabel, "id": rid, "kolom": kolom,
                      "nilai_lama": "" if lama is None else str(lama),
                      "nilai_baru": "" if baru is None else str(baru), "alasan": alasan})


def to_int(v):
    if v in ("", None):
        return None
    return int(round(float(v)))


def to_min(hhmm):
    if not hhmm:
        return None
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def iso(d):
    return d.isoformat() if d else None


def tukar(d):
    """Tukar hari <-> bulan. None bila tidak mungkin / hasil sama."""
    if not d or d.day > 12 or d.day == d.month:
        return None
    try:
        return dt.date(d.year, d.day, d.month)
    except ValueError:
        return None


def snake(s):
    return s.strip().lower().replace(" ", "_").replace("-", "_") if s else s


# ---------------------------------------------------------------- referensi
def build_layanan(rows):
    out = []
    for r in rows:
        out.append({
            "service_id": r["service_id"],
            "nama_layanan": r["nama_layanan"],
            "kategori": r["kategori"],
            "harga_min": to_int(r["harga_standar"]),
            "harga_maks": to_int(r["harga_maks_final"]),
            "harga_tetap": r["harga_maks"] == "",
            "durasi_menit": to_int(r["durasi_menit"]),
            "aktif": r["aktif"] == "Ya",
            "catatan": r["catatan"] or None,
        })
    return out


def build_jam(rows):
    out = []
    for r in rows:
        buka = r["status_buka"] == "Buka"
        out.append({
            "hari": r["hari"],
            "buka": buka,
            "jam_buka": excel_time(r["buka"]),
            "jam_tutup": excel_time(r["tutup"]),
            "istirahat_mulai": excel_time(r["istirahat_mulai"]),
            "istirahat_selesai": excel_time(r["istirahat_selesai"]),
            "menit_efektif": to_int(r["menit_efektif"]) or 0,
            "keterangan": r["keterangan"] or None,
        })
    return out


def build_libur(rows):
    return [{
        "tanggal": iso(excel_date(r["tanggal"])),
        "hari": r["hari"],
        "alasan": r["alasan"],
        "jenis": r["jenis"],
        "status_tanggal": r["status_tanggal"],
    } for r in rows]


# ---------------------------------------------------------------- booking
def hari_valid(d, jam_map, libur):
    return (d is not None and PERIODE_MULAI <= d <= PERIODE_AKHIR
            and jam_map[HARI[d.weekday()]]["buka"] and d.isoformat() not in libur)


def tentukan_tanggal(rows, jam_map, libur):
    """Tetapkan tanggal_catat & tanggal_layanan final + statusnya untuk setiap baris."""
    # Pass 1: nilai dasar dari v2.
    for r in rows:
        r["_tc_asli"] = excel_date(r["tanggal_catat"])
        r["_tc_saran"] = excel_date(r["tanggal_catat_saran"])
        r["_tl_v2"] = excel_date(r["tanggal_layanan_final"])
        r["_st_tl"] = ENUM_STATUS_TANGGAL[r["status_tanggal"]]
        if r["_tc_saran"]:
            r["_tc"], r["_st_tc"] = r["_tc_saran"], "saran_v2"
        else:
            r["_tc"], r["_st_tc"] = r["_tc_asli"], "asli"
        r["_tl"] = r["_tl_v2"]

    def bermasalah(r):
        return (r["_st_tl"] == "perlu_dicek" or r["_tc"] is None
                or (r["_tl"] and r["_tc"] > r["_tl"]))

    # Booking_id kurang lebih urut tanggal catat -> tetangga dipakai sebagai acuan.
    for i, r in enumerate(rows):
        if not bermasalah(r):
            continue
        tetangga = [x["_tc"] for x in rows[max(0, i - 6): i + 7]
                    if x is not r and not bermasalah(x)]
        acuan = statistics.median_low(tetangga) if tetangga else None

        tl_opsi = [(r["_tl"], 0)]
        if r["_st_tl"] == "perlu_dicek":
            tl_opsi = [(r["_tl"], 0), (tukar(r["_tl"]), 1)]
        tc_opsi = [(r["_tc"], 0)]
        if r["_st_tc"] == "asli":
            tc_opsi.append((tukar(r["_tc"]), 1))

        kandidat = []
        for tl, s1 in tl_opsi:
            for tc, s2 in tc_opsi:
                if not tl or not tc or not hari_valid(tl, jam_map, libur):
                    continue
                if not (CATAT_MULAI <= tc <= tl) or (tl - tc).days > 120:
                    continue
                jarak = abs((tc - acuan).days) if acuan else 0
                kandidat.append((jarak + 3 * (s1 + s2), tl, tc, s1, s2))
        if not kandidat:
            continue
        _, tl, tc, s1, s2 = min(kandidat)
        if s1:
            log("booking", r["booking_id"], "tanggal_layanan", iso(r["_tl"]), iso(tl),
                "tukar hari-bulan (saran otomatis)")
            r["_tl"], r["_st_tl"] = tl, "saran_otomatis"
        elif r["_st_tl"] == "perlu_dicek":
            # Tanggal layanan asli ternyata logis setelah tanggal catat diperbaiki.
            r["_st_tl"] = "asli"
        if s2:
            log("booking", r["booking_id"], "tanggal_catat", iso(r["_tc"]), iso(tc),
                "tukar hari-bulan (saran otomatis)")
            r["_tc"], r["_st_tc"] = tc, "saran_otomatis"

    # Pass 3: jeda catat->layanan > 60 hari padahal tanggal catat hasil tukar
    # jauh lebih dekat ke tanggal catat booking tetangga (indikasi kuat tertukar).
    for i, r in enumerate(rows):
        if r["_st_tc"] != "asli" or not r["_tl"] or not r["_tc"] or (r["_tl"] - r["_tc"]).days <= 60:
            continue
        alt = tukar(r["_tc"])
        tetangga = [x["_tc"] for x in rows[max(0, i - 6): i + 7] if x is not r and not bermasalah(x)]
        if not alt or not tetangga or not (CATAT_MULAI <= alt <= r["_tl"]):
            continue
        acuan = statistics.median_low(tetangga)
        if abs((alt - acuan).days) <= 14 and abs((r["_tc"] - acuan).days) > 30:
            log("booking", r["booking_id"], "tanggal_catat", iso(r["_tc"]), iso(alt),
                "tukar hari-bulan (jeda >60 hari, tidak cocok dengan tetangga)")
            r["_tc"], r["_st_tc"] = alt, "saran_otomatis"


def build_booking(rows, layanan_map, jam_map, libur, koreksi):
    rows = sorted(rows, key=lambda r: r["booking_id"])
    tentukan_tanggal(rows, jam_map, libur)

    data = []
    for r in rows:
        flags = [f.strip() for f in r["flag_kualitas"].split(",") if f.strip()]
        flags = [f for f in flags if f not in FLAG_DIHITUNG_ULANG]
        tl, tc = r["_tl"], r["_tc"]
        status = ENUM_STATUS[r["status"]]
        harga = to_int(r["harga_final"])
        cust = r["customer_id_final"]
        b = {
            "booking_id": r["booking_id"],
            "customer_id": None if cust == "TANPA-ID" else cust,
            "tanggal_catat": iso(tc),
            "tanggal_layanan": iso(tl),
            "hari": HARI[tl.weekday()] if tl else None,
            "bulan": tl.strftime("%Y-%m") if tl else None,
            "jeda_hari": (tl - tc).days if tl and tc else None,
            "jam_mulai": excel_time(r["jam_mulai"]),
            "jam_selesai": excel_time(r["jam_selesai_final"]),
            "service_id": r["service_id"] or None,
            "nama_layanan": r["nama_layanan"] or None,
            "kategori_layanan": r["kategori_layanan"] or None,
            "durasi_menit": to_int(r["durasi_final"]),
            "status_durasi": {"asli": "asli", "teks_dikonversi": "asli",
                              "katalog": "estimasi_katalog"}.get(r["durasi_sumber"]),
            "harga": harga,
            "status_harga": ENUM_STATUS_HARGA[r["status_harga"]],
            "kanal": ENUM_KANAL[r["kanal"]],
            "pembayaran": ENUM_BAYAR[r["pembayaran_final"]],
            "status": status,
            "rating": to_int(r["rating"]),
            "catatan": r["catatan"] or None,
            "pendapatan": (harga or 0) if status == "selesai" else 0,
            "status_tanggal": r["_st_tl"],
            "status_tanggal_catat": r["_st_tc"],
            "_flags": flags,
        }
        data.append(b)

    # Koreksi owner (sebelum deduplikasi, karena tanggal bisa berubah).
    hapus_owner = kor.apply_booking(data, koreksi, layanan_map, log)
    bukan_dup = kor.ids_bukan_duplikat(koreksi)
    tidak_dikenal = bukan_dup - {b["booking_id"] for b in data}
    if tidak_dikenal:
        raise kor.KoreksiError(f"_bukan_duplikat: booking_id tidak ditemukan {sorted(tidak_dikenal)}")

    def catat_hapus(b, alasan, dari=""):
        dihapus.append({"booking_id": b["booking_id"], "alasan": alasan, "duplikat_dari": dari,
                        "customer_id": b["customer_id"], "tanggal_layanan": b["tanggal_layanan"],
                        "jam_mulai": b["jam_mulai"], "service_id": b["service_id"],
                        "status": b["status"], "pendapatan": b["pendapatan"]})

    dihapus = []
    for b in data:
        if b["booking_id"] in hapus_owner:
            catat_hapus(b, "koreksi_owner")
    data = [b for b in data if b["booking_id"] not in hapus_owner]

    # Duplikat (setelah tanggal final) -> simpan booking_id terkecil.
    grup = collections.defaultdict(list)
    for b in data:
        if b["booking_id"] in bukan_dup:
            b["_flags"].append("bukan_duplikat_dikonfirmasi_owner")
            continue
        grup[(b["customer_id"], b["tanggal_layanan"], b["jam_mulai"], b["service_id"])].append(b)
    for key, items in grup.items():
        if len(items) > 1 and key[0] is not None:
            for dup in items[1:]:
                catat_hapus(dup, "duplikat", items[0]["booking_id"])
                log("booking", dup["booking_id"], "*", "", "", f"dihapus: duplikat dari {items[0]['booking_id']}")
    hapus_id = {d["booking_id"] for d in dihapus}
    data = [b for b in data if b["booking_id"] not in hapus_id]

    # Flag yang dihitung ulang dari data final.
    per_tanggal = collections.defaultdict(list)
    for b in data:
        f = b["_flags"]
        tl = dt.date.fromisoformat(b["tanggal_layanan"]) if b["tanggal_layanan"] else None
        tc = dt.date.fromisoformat(b["tanggal_catat"]) if b["tanggal_catat"] else None
        if b["status_tanggal"] == "perlu_dicek":
            f.append("tanggal_perlu_dicek")
        if b["status_tanggal"] == "saran_otomatis" or b["status_tanggal_catat"] == "saran_otomatis":
            f.append("tanggal_saran_otomatis")
        if b["status_tanggal"] == "saran_v2" or b["status_tanggal_catat"] == "saran_v2":
            f.append("tanggal_saran_v2")
        if tl and not (PERIODE_MULAI <= tl <= PERIODE_AKHIR):
            f.append("tanggal_di_luar_periode")
        if tl and tc and tc > tl:
            f.append("tanggal_catat_setelah_tanggal_layanan")
        if b["jeda_hari"] is not None and b["jeda_hari"] > 60:
            f.append("jeda_catat_ke_layanan_lebih_60_hari")
        if b["harga"] == 0 and b["status_harga"] != kor.KONFIRMASI:
            f.append("harga_nol")
        if tl:
            jam = jam_map[b["hari"]]
            if not jam["buka"]:
                f.append("booking_hari_tutup")
            if tl.isoformat() in libur:
                f.append("booking_hari_libur")
            mulai, selesai = to_min(b["jam_mulai"]), to_min(b["jam_selesai"])
            if jam["buka"] and mulai is not None:
                if mulai < to_min(jam["jam_buka"]):
                    f.append("mulai_sebelum_jam_buka")
                if selesai and selesai > to_min(jam["jam_tutup"]):
                    f.append("selesai_lewat_jam_tutup")
                ist_a, ist_b = to_min(jam["istirahat_mulai"]), to_min(jam["istirahat_selesai"])
                if selesai and mulai < ist_b and selesai > ist_a:
                    f.append("melewati_jam_istirahat")
            if b["status"] not in TIDAK_MENEMPATI_SLOT and mulai is not None and b["jam_selesai"]:
                per_tanggal[b["tanggal_layanan"]].append(b)
    for items in per_tanggal.values():
        for i, a in enumerate(items):
            for c in items[i + 1:]:
                if to_min(a["jam_mulai"]) < to_min(c["jam_selesai"]) and to_min(c["jam_mulai"]) < to_min(a["jam_selesai"]):
                    for x in (a, c):
                        if "jadwal_bentrok" not in x["_flags"]:
                            x["_flags"].append("jadwal_bentrok")
    for b in data:
        b["flags"] = sorted(set(b.pop("_flags")))
    return data, dihapus


# ---------------------------------------------------------------- pengeluaran
def build_pengeluaran(rows):
    rows = sorted(rows, key=lambda r: r["pengeluaran_id"])
    tgl = [excel_date(r["tanggal_final"]) for r in rows]
    data = []
    for i, r in enumerate(rows):
        flags = [f.strip() for f in r["flag_kualitas"].split(",") if f.strip()]
        flags = [f for f in flags if f != "tanggal_tidak_urut_cek"]
        status = ENUM_STATUS_TANGGAL[r["status_tanggal"]]
        d = tgl[i]
        prev_d = tgl[i - 1] if i > 0 else None
        next_d = tgl[i + 1] if i + 1 < len(tgl) else None
        urut = lambda x: (prev_d is None or prev_d <= x) and (next_d is None or x <= next_d)  # noqa: E731
        if d and not urut(d):
            alt = tukar(d)
            if alt and urut(alt):
                log("pengeluaran", r["pengeluaran_id"], "tanggal", iso(d), iso(alt),
                    "tukar hari-bulan (tidak urut dengan ID tetangga)")
                d, status = alt, "saran_otomatis"
                tgl[i] = alt
            else:
                flags.append("tanggal_tidak_urut")
        if status == "saran_otomatis":
            flags.append("tanggal_saran_otomatis")
        elif status == "saran_v2":
            flags = [f for f in flags if f != "tanggal_kemungkinan_tertukar_ada_saran"]
            flags.append("tanggal_saran_v2")
        jumlah = to_int(r["jumlah"])
        if jumlah is not None and jumlah < 1000:
            flags = [f for f in flags if f != "jumlah_skala_mencurigakan_kurang_1000"]
            flags.append("jumlah_mencurigakan")
        data.append({
            "pengeluaran_id": r["pengeluaran_id"],
            "tanggal": iso(d),
            "bulan": d.strftime("%Y-%m") if d else None,
            "keterangan": r["keterangan"],
            "kategori": snake(r["kategori_final"]),
            "jumlah": jumlah,
            "metode_bayar": ENUM_BAYAR[r["metode_bayar"]],
            "status_tanggal": status,
            "flags": sorted(set(flags)),
        })
    return data


# ---------------------------------------------------------------- ringkasan
def build_ringkasan(booking, pengeluaran, layanan, v2_total, v2_pendapatan):
    selesai = [b for b in booking if b["status"] == "selesai"]
    pendapatan = sum(b["pendapatan"] for b in selesai)
    rating = [b["rating"] for b in booking if b["rating"] is not None]
    C = collections.Counter

    def rekap(key, keys=None):
        out = {}
        for b in booking:
            k = b[key]
            if k is None:
                continue
            o = out.setdefault(k, {"total": 0, "selesai": 0, "batal_tidak_hadir": 0, "pendapatan": 0})
            o["total"] += 1
            o["selesai"] += b["status"] == "selesai"
            o["batal_tidak_hadir"] += b["status"] in ("batal", "tidak_hadir")
            o["pendapatan"] += b["pendapatan"]
        if keys:
            out = {k: out.get(k, {"total": 0, "selesai": 0, "batal_tidak_hadir": 0, "pendapatan": 0}) for k in keys}
        return dict(sorted(out.items())) if not keys else out

    per_jam = collections.defaultdict(lambda: {"total": 0, "selesai": 0})
    for b in booking:
        if b["jam_mulai"]:
            j = b["jam_mulai"][:2]
            per_jam[j]["total"] += 1
            per_jam[j]["selesai"] += b["status"] == "selesai"

    keluar_bulan = collections.Counter()
    for p in pengeluaran:
        keluar_bulan[p["bulan"]] += p["jumlah"] or 0
    masuk_bulan = collections.Counter()
    for b in selesai:
        masuk_bulan[b["bulan"]] += b["pendapatan"]
    bulan_all = sorted(set(keluar_bulan) | set(masuk_bulan))

    nama = {l["service_id"]: l["nama_layanan"] for l in layanan}
    per_layanan = rekap("service_id", [l["service_id"] for l in layanan])
    for k, v in per_layanan.items():
        v["nama_layanan"] = nama[k]

    kat = collections.defaultdict(lambda: {"transaksi": 0, "total": 0})
    for p in pengeluaran:
        kat[p["kategori"]]["transaksi"] += 1
        kat[p["kategori"]]["total"] += p["jumlah"] or 0

    flag_count = C(f for b in booking for f in b["flags"])
    return {
        "dibuat": dt.date.today().isoformat(),
        "jenis_data": "dummy_disetujui_owner",
        "catatan_data": ("Data booking & pengeluaran disusun tim dan disetujui langsung oleh owner "
                         "untuk merepresentasikan flow bisnis The Nail Palace (data asli tidak tersedia). "
                         "Katalog layanan, harga, dan jam operasional adalah fakta usaha."),
        "angka_utama": {
            "total_booking": len(booking),
            "per_status": dict(C(b["status"] for b in booking)),
            "pendapatan_selesai": pendapatan,
            "rata_rata_per_booking_selesai": round(pendapatan / len(selesai)) if selesai else 0,
            "pelanggan_unik": len({b["customer_id"] for b in booking if b["customer_id"]}),
            "booking_tanpa_customer_id": sum(b["customer_id"] is None for b in booking),
            "rating_rata_rata": round(sum(rating) / len(rating), 2) if rating else None,
            "jumlah_rating": len(rating),
            "total_pengeluaran": sum(p["jumlah"] or 0 for p in pengeluaran),
        },
        "dibanding_v2": {
            "total_booking_v2": v2_total,
            "pendapatan_v2": v2_pendapatan,
            "selisih_booking": len(booking) - v2_total,
            "selisih_pendapatan": pendapatan - v2_pendapatan,
        },
        "kualitas_data": {
            "booking_tanpa_flag": sum(not b["flags"] for b in booking),
            "per_status_tanggal": dict(C(b["status_tanggal"] for b in booking)),
            "per_status_harga": dict(C(b["status_harga"] for b in booking)),
            "per_flag": dict(sorted(flag_count.items(), key=lambda x: -x[1])),
        },
        "per_hari": rekap("hari", HARI),
        "per_jam_mulai": dict(sorted(per_jam.items())),
        "per_kanal": rekap("kanal"),
        "per_layanan": per_layanan,
        "per_bulan": {m: {"pendapatan": masuk_bulan[m], "pengeluaran": keluar_bulan[m],
                          "laba_kotor": masuk_bulan[m] - keluar_bulan[m],
                          "booking": sum(b["bulan"] == m for b in booking)} for m in bulan_all},
        "pengeluaran_per_kategori": dict(sorted(kat.items())),
    }


# ---------------------------------------------------------------- ekspor
def write_csv(path, rows, fields=None):
    fields = fields or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            out = {}
            for k in fields:
                v = r.get(k)
                if isinstance(v, list):
                    v = ";".join(v)
                elif isinstance(v, bool):
                    v = "true" if v else "false"
                elif v is None:
                    v = ""
                out[k] = v
            w.writerow(out)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def main():
    wb = read_workbook(SRC)
    layanan = build_layanan(wb["layanan"])
    jam = build_jam(wb["jam_operasional"])
    libur = build_libur(wb["hari_libur"])
    jam_map = {j["hari"]: j for j in jam}
    libur_set = {l["tanggal"] for l in libur}
    layanan_map = {l["service_id"]: l for l in layanan}

    v2_total = len(wb["booking"])
    v2_pendapatan = sum(to_int(r["pendapatan_selesai"]) or 0 for r in wb["booking"])

    try:
        koreksi = kor.load(KOREKSI)
        booking, dihapus = build_booking(wb["booking"], layanan_map, jam_map, libur_set, koreksi)
        pengeluaran = kor.apply_pengeluaran(build_pengeluaran(wb["pengeluaran"]), koreksi, log)
    except kor.KoreksiError as e:
        sys.exit(f"ERROR koreksi_owner.csv: {e}\nTidak ada output yang ditulis.")
    print(f"Koreksi owner diterapkan: {len(koreksi)} baris")
    booking_flag = [{"booking_id": b["booking_id"], "flag": f} for b in booking for f in b["flags"]]
    ringkasan = build_ringkasan(booking, pengeluaran, layanan, v2_total, v2_pendapatan)

    for sub in ("csv", "json", "log"):
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    tables = {"layanan": layanan, "jam_operasional": jam, "hari_libur": libur,
              "booking": booking, "booking_flag": booking_flag, "pengeluaran": pengeluaran}
    for name, rows in tables.items():
        write_csv(os.path.join(OUT, "csv", f"{name}.csv"), rows)
        write_json(os.path.join(OUT, "json", f"{name}.json"), rows)
    write_json(os.path.join(OUT, "json", "ringkasan.json"), ringkasan)
    lama = os.path.join(OUT, "log", "duplikat_dihapus.csv")
    if os.path.exists(lama):
        os.remove(lama)  # diganti booking_dihapus.csv
    write_csv(os.path.join(OUT, "log", "booking_dihapus.csv"), dihapus,
              ["booking_id", "alasan", "duplikat_dari", "customer_id", "tanggal_layanan", "jam_mulai",
               "service_id", "status", "pendapatan"])
    write_csv(os.path.join(OUT, "log", "perubahan.csv"), perubahan,
              ["tabel", "id", "kolom", "nilai_lama", "nilai_baru", "alasan"])

    a = ringkasan["angka_utama"]
    print(f"Booking: {v2_total} -> {len(booking)} (dihapus: {len(dihapus)})")
    print(f"Pendapatan selesai: Rp{v2_pendapatan:,} -> Rp{a['pendapatan_selesai']:,}")
    print(f"Status tanggal: {ringkasan['kualitas_data']['per_status_tanggal']}")
    print(f"Perubahan tercatat: {len(perubahan)} (lihat output/log/perubahan.csv)")
    print(f"Pengeluaran: {len(pengeluaran)} baris, total Rp{a['total_pengeluaran']:,}")


if __name__ == "__main__":
    main()
