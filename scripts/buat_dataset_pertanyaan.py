"""Bangun dataset pertanyaan customer berlabel (SINTETIS) untuk model klasifikasi asisten informasi.

Jalankan:  python3 scripts/buat_dataset_pertanyaan.py [--seed 2026] [--varian 8]
Output:    output/dataset_pertanyaan/
Label & kalimat dasar: scripts/label_pertanyaan.py (usulan DS, perlu disepakati tim AI).

Langkah: kalimat dasar → isi slot (layanan dari katalog + variasi penulisan di data dummy) → variasi gaya chat
→ normalisasi & dedup → buang teks identik lintas label → gabung near-duplicate (Jaccard 3-gram ≥ 0,9) ke satu
kelompok split → split 70/15/15 per kelompok, distratifikasi per label → checksum test set.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import random
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import label_pertanyaan as cfg  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "dataset_pertanyaan")
SEED_BACKEND = os.path.join(ROOT, "output", "seed_backend")
PROPORSI = {"train": 0.70, "val": 0.15, "test": 0.15}
AMBANG_NEAR_DUP = 0.9

PREFIX = ["kak ", "halo kak, ", "min ", "permisi kak, ", "kak mau tanya, ", "maaf kak, ", "hai kak ", "kak numpang tanya, "]
SUFFIX = [" kak", " ya", " ya kak", " min", " dong", " dong kak", " kak?", "??", " 🙏"]
# Label yang maknanya mudah berubah oleh sapaan/partikel tambahan: hanya variasi ringan.
LABEL_RINGAN = {"sapaan", "di_luar_konteks"}
SINGKATAN = {
    "berapa": ["brp", "brapa"], "bisa": ["bs", "bisa"], "gimana": ["gmn", "gimn"], "tidak": ["ga", "gak", "nggak"],
    "ga": ["gak", "nggak", "g"], "yang": ["yg"], "sudah": ["udah", "udh"], "saja": ["aja"], "untuk": ["utk", "buat"],
    "kalau": ["kalo", "klo"], "booking": ["boking", "book", "bokingan"], "sekarang": ["skrg"], "besok": ["bsk"],
    "terima kasih": ["makasih", "trims", "thx"], "makasih": ["mksh", "makasi"], "kak": ["ka", "kakak"],
    "harga": ["hrg"], "jadwal": ["jdwl"], "dong": ["donk"], "minggu": ["mgg"], "lama": ["lma"],
}
NAMA_HARI = {"senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu"}


def normal(teks):
    t = unicodedata.normalize("NFKC", teks).lower()
    t = re.sub(r"[^\w\s+]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def trigram(teks):
    t = f"  {normal(teks)}  "
    return {t[i:i + 3] for i in range(len(t) - 2)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def gaya(teks, rnd, label):
    """Variasi gaya chat: singkatan, sapaan/partikel, salah ketik ringan, huruf, tanda baca."""
    t = teks
    ringan = label in LABEL_RINGAN
    for kata, alt in SINGKATAN.items():
        if re.search(rf"\b{re.escape(kata)}\b", t) and rnd.random() < 0.35:
            t = re.sub(rf"\b{re.escape(kata)}\b", rnd.choice(alt), t, count=1)
    if rnd.random() < 0.4:
        t = t.rstrip("?") if rnd.random() < 0.6 else t
    if not ringan and rnd.random() < 0.45:
        t = rnd.choice(PREFIX) + t
    if rnd.random() < 0.35:
        t = t.rstrip("?") + rnd.choice(SUFFIX[:4] if ringan else SUFFIX)
    if rnd.random() < 0.12:
        kata = t.split()
        i = rnd.randrange(len(kata))
        w = kata[i]
        if len(w) > 4 and w.isalpha():
            j = rnd.randrange(1, len(w) - 2)
            kata[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
            t = " ".join(kata)
    r = rnd.random()
    if r < 0.2:
        t = t[:1].upper() + t[1:]
    elif r < 0.24:
        t = t.upper()
    return t.strip()


def isi_slot(dasar, rnd):
    """Isi placeholder. Kembalikan (teks, kode_layanan atau None)."""
    kode = None
    t = dasar
    if "{layanan}" in t:
        kode = rnd.choice(sorted(cfg.LAYANAN))
        t = t.replace("{layanan}", rnd.choice(cfg.LAYANAN[kode]))
    t = t.replace("{hari}", rnd.choice(cfg.HARI)).replace("{jam}", rnd.choice(cfg.JAM))
    t = t.replace("{bayar}", rnd.choice(cfg.BAYAR))
    return t, kode


class UnionFind:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def split_kelompok(rows, rnd):
    """Bagi kelompok (split_group) ke train/val/test per label, mendekati 70/15/15 jumlah baris."""
    hasil = {}
    for label in cfg.LABEL:
        ukuran = collections.Counter(r["split_group"] for r in rows if r["label"] == label)
        grup = list(ukuran)
        rnd.shuffle(grup)
        grup.sort(key=lambda g: -ukuran[g])               # besar dulu → pembagian lebih rata
        total = sum(ukuran.values())
        isi = {s: 0 for s in PROPORSI}
        for g in grup:
            # pilih split yang paling jauh di bawah targetnya
            s = min(PROPORSI, key=lambda k: (isi[k] + ukuran[g]) / (PROPORSI[k] * total))
            hasil[g] = s
            isi[s] += ukuran[g]
    return hasil


def fakta_usaha():
    svc = json.load(open(os.path.join(SEED_BACKEND, "services.json"), encoding="utf-8"))
    jam = json.load(open(os.path.join(SEED_BACKEND, "jam_operasional.json"), encoding="utf-8"))
    libur = json.load(open(os.path.join(SEED_BACKEND, "blocked_slots.json"), encoding="utf-8"))
    rp = lambda n: "Rp" + f"{n:,}".replace(",", ".")  # noqa: E731
    return {
        "_catatan": ("Fakta yang BOLEH disampaikan asisten (sumber: katalog & jam operasional yang dikonfirmasi owner, "
                     "interview 9 Okt 2026, aturan backend). Nilai PERLU_DIISI_OWNER belum diketahui; asisten harus "
                     "mengarahkan ke kontak studio. Ketersediaan slot TIDAK boleh dijawab model: selalu dari GET /availability."),
        "harga": [{"layanan": s["name"], "harga_mulai": rp(s["price"]), "keterangan": s["description"]} for s in svc],
        "layanan_desain": {"layanan": [s["name"] for s in svc],
                           "kategori": sorted({s["category"] for s in svc}),
                           "desain_custom": "Bisa membawa foto referensi desain (fitur unggah referensi saat reservasi).",
                           "layanan_tidak_tersedia": "Studio khusus kuku (manicure, pedicure, gel, nail art, extension)."},
        "durasi": [{"layanan": s["name"], "durasi_menit": s["duration_minutes"]} for s in svc],
        "jam_operasional": [{"hari": j["day_name"], "buka": j["is_open"], "jam": f"{j['open_time']}–{j['close_time']}" if j["is_open"] else None,
                             "istirahat": f"{j['break_start']}–{j['break_end']}" if j["break_start"] else None} for j in jam],
        "hari_libur_tercatat": [{"tanggal": b["start_at"][:10], "keterangan": b["reason"]} for b in libur],
        "lokasi": {"kota": "Kota Jambi", "alamat": "PERLU_DIISI_OWNER", "patokan_parkir": "PERLU_DIISI_OWNER",
                   "instagram": "https://www.instagram.com/thenailpalace____/"},
        "cara_reservasi": ["Pilih layanan di website", "Pilih tanggal & jam dari slot yang masih kosong",
                           "Isi nama, nomor HP, catatan/foto referensi", "Kirim; status awal 'menunggu konfirmasi' sampai dikonfirmasi pemilik",
                           "Pemesanan paling jauh 60 hari ke depan; Sabtu paling ramai, disarankan memesan H-3"],
        "cek_ubah_batal": ["Cek status & batalkan lewat halaman cek reservasi dengan kode booking (NP-YYYYMMDD-XXXX) + nomor HP",
                           "Pembatalan oleh customer hanya sebelum jadwal mulai", "Jadwal ulang dilakukan pemilik: hubungi studio"],
        "pembayaran": {"metode": ["tunai", "transfer", "QRIS"], "waktu": "Dibayar di studio setelah layanan",
                       "dp_atau_bayar_online": "Tidak ada DP / pembayaran online lewat website", "rekening": "PERLU_DIISI_OWNER"},
        "perawatan_keluhan": {"keluhan": "Hubungi studio lewat WhatsApp (nomor: PERLU_DIISI_OWNER)",
                              "garansi": "PERLU_DIISI_OWNER",
                              "catatan_katalog": [f"{s['name']}: {s['description']}" for s in svc
                                                  if s["description"] and ("Refill" in s["name"] or "Remove" in s["name"])]},
        "sapaan": "Balas sapaan lalu tawarkan bantuan (layanan, harga, jam buka, reservasi).",
        "di_luar_konteks": "Arahkan ke kontak studio (WhatsApp/Instagram); jangan mengarang jawaban.",
    }


def tulis_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--varian", type=int, default=8, help="target varian per kalimat dasar")
    a = ap.parse_args()
    rnd = random.Random(a.seed)

    # 1. bangkitkan
    rows = []
    for label, spec in cfg.LABEL.items():
        for i, dasar in enumerate(spec["dasar"]):
            gid = f"{label}-{i + 1:02d}"
            teks0, kode0 = isi_slot(dasar, rnd)
            calon = [(teks0, kode0, "dasar")]
            for _ in range(a.varian * 4):
                if len(calon) >= a.varian:
                    break
                t, k = isi_slot(dasar, rnd)
                calon.append((gaya(t, rnd, label), k, "variasi"))
            for teks, kode, jenis in calon:
                rows.append({"teks": teks, "label": label, "group_id": gid, "sumber": "manual" if jenis == "dasar" else "template_variasi",
                             "layanan_ref": kode or "", "norm": normal(teks)})
    dibuat = len(rows)

    # 2. dedup dalam label + buang teks identik lintas label (label konflik)
    label_per_norm = collections.defaultdict(set)
    for r in rows:
        label_per_norm[r["norm"]].add(r["label"])
    konflik = sorted(n for n, ls in label_per_norm.items() if len(ls) > 1 or not n)
    seen, bersih = set(), []
    for r in rows:
        if r["norm"] in konflik or (r["label"], r["norm"]) in seen:
            continue
        seen.add((r["label"], r["norm"]))
        bersih.append(r)
    rows = bersih

    # 3. near-duplicate: gabungkan kelompok dalam label; catat pasangan mirip lintas label (potensi ambigu)
    tri = [trigram(r["teks"]) for r in rows]
    uf = UnionFind()
    ambigu = []
    for i in range(len(rows)):
        uf.find(rows[i]["group_id"])
        for j in range(i + 1, len(rows)):
            if rows[i]["group_id"] == rows[j]["group_id"]:
                continue
            s = jaccard(tri[i], tri[j])
            if s >= AMBANG_NEAR_DUP and rows[i]["label"] == rows[j]["label"]:
                uf.union(rows[i]["group_id"], rows[j]["group_id"])
            elif s >= 0.75 and rows[i]["label"] != rows[j]["label"]:
                ambigu.append({"teks_a": rows[i]["teks"], "label_a": rows[i]["label"],
                               "teks_b": rows[j]["teks"], "label_b": rows[j]["label"], "kemiripan": round(s, 3)})
    for r in rows:
        r["split_group"] = uf.find(r["group_id"])

    # 4. split per kelompok
    peta = split_kelompok(rows, rnd)
    urut = {"train": 0, "val": 1, "test": 2}
    rows.sort(key=lambda r: (urut[peta[r["split_group"]]], r["label"], r["group_id"], r["norm"]))
    for i, r in enumerate(rows, 1):
        r["split"] = peta[r["split_group"]]
        r["id"] = f"Q{i:04d}"
        r["jenis_data"] = "sintetis"

    # 5. tulis
    os.makedirs(OUT, exist_ok=True)
    fields = ["id", "teks", "label", "split", "group_id", "split_group", "sumber", "layanan_ref", "jenis_data"]
    tulis_csv(os.path.join(OUT, "pertanyaan.csv"), rows, fields)
    for s in PROPORSI:
        tulis_csv(os.path.join(OUT, f"{s}.csv"), [r for r in rows if r["split"] == s], ["id", "teks", "label", "group_id"])
    tulis_csv(os.path.join(OUT, "potensi_ambigu.csv"), sorted(ambigu, key=lambda x: -x["kemiripan"]),
              ["teks_a", "label_a", "teks_b", "label_b", "kemiripan"])

    # sampel review label oleh anggota kedua: ±10% per label, dari semua split
    rv = random.Random(a.seed + 1)
    review = []
    for label in cfg.LABEL:
        bag = [r for r in rows if r["label"] == label]
        review += rv.sample(bag, max(5, round(len(bag) * 0.10)))
    review.sort(key=lambda r: r["id"])
    review_path = os.path.join(OUT, "review_sampel.csv")
    if os.path.exists(review_path):
        print("review_sampel.csv sudah ada → tidak ditimpa (bisa berisi hasil review).")
    else:
        tulis_csv(review_path, [{**r, "label_review": "", "catatan": ""} for r in review],
                  ["id", "teks", "label", "label_review", "catatan"])

    with open(os.path.join(OUT, "label.json"), "w", encoding="utf-8") as fh:
        json.dump({"versi": cfg.VERSI_LABEL, "status": cfg.STATUS_LABEL, "riwayat_versi": cfg.RIWAYAT_VERSI,
                   "aksi_asisten": cfg.AKSI,
                   "fallback": "Bila keyakinan model rendah atau input ambigu → perlakukan sebagai `di_luar_konteks`. Input kosong ditolak sebelum ke model.",
                   "label": {k: {"definisi": v["definisi"], "bukan": v["bukan"], "aksi_asisten": v["aksi"],
                                 "fakta": v["fakta"], "asal": v["asal"]} for k, v in cfg.LABEL.items()}},
                  fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    with open(os.path.join(OUT, "fakta_usaha.json"), "w", encoding="utf-8") as fh:
        json.dump(fakta_usaha(), fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    per_split = {s: collections.Counter(r["label"] for r in rows if r["split"] == s) for s in PROPORSI}
    meta = {
        "jenis_data": "sintetis",
        "catatan": ("Dataset demo (sintetis, sesuai project plan) buatan tim DS dari kalimat dasar + variasi gaya chat; "
                    "proporsi label adalah hasil desain."),
        "versi_label": cfg.VERSI_LABEL, "seed": a.seed, "varian_per_dasar": a.varian,
        "jumlah": {"dibangkitkan": dibuat, "akhir": len(rows), "kalimat_dasar": sum(len(v["dasar"]) for v in cfg.LABEL.values()),
                   "kelompok_split": len({r["split_group"] for r in rows}),
                   "dibuang_kosong_atau_konflik_label": len(konflik), "pasangan_potensi_ambigu": len(ambigu)},
        "teks_dibuang": {(n or "(kosong setelah normalisasi)"): sorted(label_per_norm[n]) for n in konflik},
        "per_label": dict(collections.Counter(r["label"] for r in rows)),
        "per_split": {s: {"total": sum(c.values()), **dict(sorted(c.items()))} for s, c in per_split.items()},
        "sha256": {f"{s}.csv": sha256(os.path.join(OUT, f"{s}.csv")) for s in PROPORSI},
        "test_dikunci": True,
    }
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(json.dumps(meta["jumlah"], ensure_ascii=False))
    print({s: v["total"] for s, v in meta["per_split"].items()})


if __name__ == "__main__":
    main()
