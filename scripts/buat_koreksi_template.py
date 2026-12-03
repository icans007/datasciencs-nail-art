"""Buat / perbarui `koreksi_owner.csv` berisi semua nilai yang perlu dikonfirmasi owner.

Jalankan SETELAH scripts/clean.py:  python3 scripts/buat_koreksi_template.py
Baris yang sudah ada (termasuk isian owner) TIDAK ditimpa; hanya baris baru yang ditambah.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from koreksi import KOLOM_BOOKING, KOLOM_PENGELUARAN  # noqa: E402,F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
PATH = os.path.join(ROOT, "koreksi_owner.csv")
FIELDS = ["prioritas", "tabel", "id", "kolom", "nilai_saat_ini", "alasan_dicek", "nilai_baru", "catatan_owner"]


def load_json(n):
    with open(os.path.join(OUT, "json", f"{n}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def rupiah(v):
    return "" if v is None else f"{v}"


def kandidat():
    booking = load_json("booking")
    peng = load_json("pengeluaran")
    layanan = {l["service_id"]: l for l in load_json("layanan")}
    rows = []

    def add(tabel, rid, kolom, nilai, alasan, prioritas="2_sedang"):
        rows.append({"prioritas": prioritas, "tabel": tabel, "id": rid, "kolom": kolom, "nilai_saat_ini": "" if nilai is None else str(nilai),
                     "alasan_dicek": alasan, "nilai_baru": "", "catatan_owner": ""})

    for b in booking:
        bid, f = b["booking_id"], set(b["flags"])
        st = b["status_tanggal"]
        if st == "perlu_dicek":
            add("booking", bid, "tanggal_layanan", b["tanggal_layanan"],
                f"tanggal tidak logis (catat {b['tanggal_catat']}, hari {b['hari']}); isi tanggal yang benar", "1_tinggi")
        elif st == "saran_otomatis":
            add("booking", bid, "tanggal_layanan", b["tanggal_layanan"],
                "hasil tukar hari-bulan otomatis; isi OK bila benar")
        elif st == "saran_v2":
            add("booking", bid, "tanggal_layanan", b["tanggal_layanan"], "tanggal saran dari v2; isi OK bila benar")
        if b["status_tanggal_catat"] in ("saran_otomatis", "saran_v2"):
            add("booking", bid, "tanggal_catat", b["tanggal_catat"],
                ("hasil tukar hari-bulan otomatis" if b["status_tanggal_catat"] == "saran_otomatis"
                 else "tanggal catat saran dari v2") + "; isi OK bila benar")

        lay = layanan.get(b["service_id"])
        rentang = (f"katalog {lay['harga_min']}" + (f"-{lay['harga_maks']}" if not lay["harga_tetap"] else "")) if lay else ""
        if b["status_harga"] == "estimasi_katalog_kosong":
            add("booking", bid, "harga", b["harga"], f"harga asli kosong, diisi harga katalog ({rentang}); isi harga sebenarnya")
        elif b["status_harga"] == "estimasi_katalog_anomali":
            add("booking", bid, "harga", b["harga"], f"harga asli anomali (salah skala), diganti katalog ({rentang})")
        elif b["harga"] == 0 and b["status"] == "selesai":
            add("booking", bid, "harga", 0, "booking selesai dengan harga Rp0; isi OK bila memang gratis", "1_tinggi")
        elif b["status_harga"] == "asli" and f & {"harga_di_atas_katalog", "harga_di_bawah_katalog"}:
            arah = "di atas" if "harga_di_atas_katalog" in f else "di bawah"
            add("booking", bid, "harga", b["harga"], f"harga {arah} {rentang} (diskon/tambahan?); isi OK bila benar", "3_rendah")

        if b["service_id"] is None:
            add("booking", bid, "service_id", None, "layanan tidak diketahui; isi S01-S15", "1_tinggi")
        if b["customer_id"] is None:
            add("booking", bid, "customer_id", None, "pelanggan tidak teridentifikasi; isi customer_id bila tahu", "3_rendah")
        elif "customer_id_dari_nama_perlu_cek" in f:
            add("booking", bid, "customer_id", b["customer_id"], "customer_id ditebak dari nama (tanpa no HP); isi OK bila benar", "3_rendah")
        if b["pembayaran"] == "belum_tercatat":
            add("booking", bid, "pembayaran", "belum_tercatat", "metode bayar tidak tercatat; isi transfer/qris/tunai", "3_rendah")

    dihapus_path = os.path.join(OUT, "log", "booking_dihapus.csv")
    if os.path.exists(dihapus_path):
        with open(dihapus_path, encoding="utf-8") as fh:
            for d in csv.DictReader(fh):
                if d["alasan"] == "duplikat":
                    add("booking", d["booking_id"], "_bukan_duplikat", "dihapus",
                        f"dianggap duplikat dari {d['duplikat_dari']} ({d['tanggal_layanan']} {d['jam_mulai']}); "
                        "isi ya bila ini booking terpisah", "1_tinggi")

    for p in peng:
        pid, f = p["pengeluaran_id"], set(p["flags"])
        if p["status_tanggal"] in ("saran_otomatis", "saran_v2"):
            add("pengeluaran", pid, "tanggal", p["tanggal"],
                ("hasil tukar hari-bulan otomatis" if p["status_tanggal"] == "saran_otomatis"
                 else "tanggal saran dari v2") + "; isi OK bila benar")
        if "jumlah_mencurigakan" in f:
            add("pengeluaran", pid, "jumlah", p["jumlah"], f"jumlah < Rp1.000 ({p['keterangan']}); lupa 'rb'?", "1_tinggi")
        if p["kategori"] == "belum_dikategorikan":
            add("pengeluaran", pid, "kategori", p["kategori"], f"kategori kosong ({p['keterangan']})")
        elif "kategori_diisi_dari_keterangan_cek" in f:
            add("pengeluaran", pid, "kategori", p["kategori"], f"kategori ditebak dari keterangan '{p['keterangan']}'; isi OK bila benar", "3_rendah")
    return rows


def main():
    existing = []
    if os.path.exists(PATH):
        with open(PATH, encoding="utf-8-sig", newline="") as fh:
            sample = fh.read(4096)
            fh.seek(0)
            delim = ";" if sample.count(";") > sample.count(",") else ","
            existing = [{k: (r.get(k) or "") for k in FIELDS} for r in csv.DictReader(fh, delimiter=delim)]
    keys = {(r["tabel"], r["id"], r["kolom"]) for r in existing}
    baru = [r for r in kandidat() if (r["tabel"], r["id"], r["kolom"]) not in keys]
    rows = sorted(existing + baru, key=lambda r: (r["prioritas"], r["tabel"], r["id"], r["kolom"]))
    with open(PATH, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    terisi = sum(bool(r["nilai_baru"].strip()) for r in rows)
    print(f"{PATH}: {len(rows)} baris ({len(baru)} baru, {terisi} sudah diisi owner)")


if __name__ == "__main__":
    main()
