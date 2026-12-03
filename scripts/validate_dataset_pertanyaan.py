"""Validasi output/dataset_pertanyaan: skema, label, keseimbangan, anti-leakage, checksum test, data pribadi,
serta kesepakatan label (Cohen's kappa) bila review_sampel.csv sudah diisi.

Jalankan:  python3 scripts/validate_dataset_pertanyaan.py
"""
import collections
import csv
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import label_pertanyaan as cfg  # noqa: E402
from buat_dataset_pertanyaan import AMBANG_NEAR_DUP, PROPORSI, jaccard, normal, trigram  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "output", "dataset_pertanyaan")
hasil = []


def cek(nama, ok, detail=""):
    hasil.append(ok)
    print(f"[{'OK ' if ok else 'GAGAL'}] {nama}" + (f" -> {str(detail)[:300]}" if detail and not ok else ""))


def baca(nama):
    with open(os.path.join(D, nama), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    rows = baca("pertanyaan.csv")
    meta = json.load(open(os.path.join(D, "meta.json"), encoding="utf-8"))
    fakta = json.load(open(os.path.join(D, "fakta_usaha.json"), encoding="utf-8"))
    label = set(cfg.LABEL)

    cek("kolom lengkap", {"id", "teks", "label", "split", "group_id", "split_group", "sumber", "jenis_data"} <= set(rows[0]))
    cek("id unik", len({r["id"] for r in rows}) == len(rows))
    cek("label valid", {r["label"] for r in rows} <= label, {r["label"] for r in rows} - label)
    cek("split valid", {r["split"] for r in rows} == set(PROPORSI))
    cek("semua baris berlabel jenis_data = sintetis", all(r["jenis_data"] == "sintetis" for r in rows))
    cek("teks tidak kosong", all(normal(r["teks"]) for r in rows))

    # keseimbangan & proporsi
    per_label = collections.Counter(r["label"] for r in rows)
    cek("semua label terwakili", set(per_label) == label)
    cek("rasio label terbanyak/tersedikit <= 2", max(per_label.values()) / min(per_label.values()) <= 2, per_label)
    for s, p in PROPORSI.items():
        n = sum(r["split"] == s for r in rows)
        cek(f"proporsi {s} {n / len(rows):.1%} dalam ±5 poin dari {p:.0%}", abs(n / len(rows) - p) <= 0.05)
    test = collections.Counter(r["label"] for r in rows if r["split"] == "test")
    cek("test: setiap label >= 8 baris", all(test[l] >= 8 for l in label), test)

    # anti-leakage
    grup_split = collections.defaultdict(set)
    for r in rows:
        grup_split[r["split_group"]].add(r["split"])
        grup_split["g:" + r["group_id"]].add(r["split"])
    cek("tidak ada group_id / split_group di lebih dari satu split", all(len(v) == 1 for v in grup_split.values()))
    norm_split = collections.defaultdict(set)
    norm_label = collections.defaultdict(set)
    for r in rows:
        norm_split[normal(r["teks"])].add(r["split"])
        norm_label[normal(r["teks"])].add(r["label"])
    cek("tidak ada teks (ternormalisasi) yang sama di dua split", all(len(v) == 1 for v in norm_split.values()))
    cek("tidak ada teks (ternormalisasi) yang sama dengan label berbeda", all(len(v) == 1 for v in norm_label.values()))
    tri = {r["id"]: trigram(r["teks"]) for r in rows}
    lintas = [(a["id"], b["id"]) for i, a in enumerate(rows) for b in rows[i + 1:]
              if a["split"] != b["split"] and jaccard(tri[a["id"]], tri[b["id"]]) >= AMBANG_NEAR_DUP]
    cek(f"tidak ada near-duplicate (Jaccard 3-gram >= {AMBANG_NEAR_DUP}) lintas split", not lintas, lintas[:5])

    # file split konsisten & checksum test terkunci
    for s in PROPORSI:
        f = baca(f"{s}.csv")
        cek(f"{s}.csv konsisten dengan pertanyaan.csv",
            [(x["id"], x["teks"], x["label"]) for x in f] == [(r["id"], r["teks"], r["label"]) for r in rows if r["split"] == s])
        with open(os.path.join(D, f"{s}.csv"), "rb") as fh:
            cek(f"checksum {s}.csv sama dengan meta.json", hashlib.sha256(fh.read()).hexdigest() == meta["sha256"][f"{s}.csv"])

    # data pribadi
    pola = re.compile(r"(\+?62|0)8\d{7,}|[\w.+-]+@[\w-]+\.\w+")
    cek("tidak ada nomor HP / email di teks", not [r["id"] for r in rows if pola.search(r["teks"])])

    cek("fakta_usaha.json mencakup semua label", label <= set(fakta))
    lj = json.load(open(os.path.join(D, "label.json"), encoding="utf-8"))
    cek("label.json: versi sama dengan konfigurasi", lj["versi"] == cfg.VERSI_LABEL == meta["versi_label"])
    cek("label.json: setiap label punya definisi, aksi_asisten valid, fakta, asal",
        set(lj["label"]) == label and all(v["definisi"] and v["aksi_asisten"] in cfg.AKSI and v["fakta"] in fakta and v["asal"]
                                          for v in lj["label"].values()))
    cek("ada label untuk pertanyaan ambigu/di luar konteks → kontak (project plan)",
        any(v["aksi_asisten"] == "arahkan_ke_kontak" for v in lj["label"].values()))

    # review label
    review = baca("review_sampel.csv")
    ids = {r["id"]: r for r in rows}
    cek("review_sampel: id ada di dataset & label sama", all(x["id"] in ids and ids[x["id"]]["label"] == x["label"] for x in review))
    terisi = [x for x in review if x["label_review"].strip()]
    if not terisi:
        print(f"[INFO] review_sampel.csv: {len(review)} baris, belum direview (isi kolom label_review oleh anggota kedua).")
    else:
        cek("label_review valid", all(x["label_review"].strip() in label for x in terisi))
        n = len(terisi)
        setuju = sum(x["label"] == x["label_review"].strip() for x in terisi) / n
        pa = collections.Counter(x["label"] for x in terisi)
        pb = collections.Counter(x["label_review"].strip() for x in terisi)
        pe = sum(pa[k] * pb[k] for k in label) / (n * n)
        kappa = (setuju - pe) / (1 - pe) if pe < 1 else 1.0
        print(f"[INFO] review: {n}/{len(review)} terisi | kesepakatan {setuju:.1%} | Cohen's kappa {kappa:.2f}")
        cek("Cohen's kappa >= 0.8 (kesepakatan sangat baik)", kappa >= 0.8, f"kappa={kappa:.2f}")

    gagal = hasil.count(False)
    print(f"\n{len(hasil) - gagal}/{len(hasil)} cek lulus.")
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    main()
