"""Model prediksi untuk fitur aplikasi The Nail Palace (Side Quest DS).

Tiga model, masing-masing untuk satu fitur aplikasi:
  1. Klasifikasi  - risiko reservasi tidak berjalan (batal / tidak hadir / dijadwalkan ulang)
                    -> badge "perlu konfirmasi ulang" di daftar reservasi admin.
  2. Regresi      - durasi riil pengerjaan per reservasi
                    -> usulan durasi layanan (slot) di katalog.
  3. Forecasting  - jumlah reservasi per hari buka, sampai akhir bulan ke-3 dari hari ini
                    -> penanda "hari ramai" di kalender reservasi.

Semua fitur hanya memakai informasi yang SUDAH ADA saat reservasi dibuat (tanpa harga
yang dibayar, metode bayar, rating, atau catatan setelah kejadian) supaya tidak bocor.

Jalankan:  .venv/bin/python scripts/model_prediksi.py
Hasil:     output/model/*.json|csv  (dipakai backend/frontend dan notebook model_prediksi.ipynb)

DATA DUMMY: 292 reservasi disetujui owner. Angka metrik adalah bukti metode, bukan
performa produksi. Jalankan ulang dengan ekspor aplikasi (FR-15) setelah data asli terkumpul.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, PoissonRegressor, Ridge
from sklearn.metrics import (average_precision_score, brier_score_loss, mean_absolute_error,
                             roc_auc_score)
from sklearn.model_selection import RepeatedKFold, RepeatedStratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "output" / "csv"
OUT = ROOT / "output" / "model"
SEED = 42
VERSI = "1.0"
TGL_POTONG = pd.Timestamp("2026-08-31")  # train <= tanggal ini, test sesudahnya (split waktu)
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
GAGAL = {"batal", "tidak_hadir", "dijadwalkan_ulang"}

# Kata kunci desain di catatan customer yang ditulis SAAT reservasi (bukan catatan kejadian).
POLA_DESAIN_RUMIT = r"3d|charm|karakter|glitter|ref|pinterest|tiktok"


# --------------------------------------------------------------------------- data
def load_booking() -> pd.DataFrame:
    b = pd.read_csv(DATA / "booking.csv")
    lay = pd.read_csv(DATA / "layanan.csv")
    b["tanggal_catat"] = pd.to_datetime(b["tanggal_catat"])
    b["tanggal_layanan"] = pd.to_datetime(b["tanggal_layanan"])
    b = b.merge(
        lay[["service_id", "durasi_menit", "harga_min", "harga_maks", "harga_tetap"]].rename(
            columns={"durasi_menit": "durasi_katalog", "harga_min": "harga_katalog"}),
        on="service_id", how="left")
    b["catatan"] = b["catatan"].fillna("").astype(str).str.lower()
    return b.sort_values(["tanggal_layanan", "jam_mulai", "booking_id"]).reset_index(drop=True)


def load_libur() -> set:
    return set(pd.to_datetime(pd.read_csv(DATA / "hari_libur.csv")["tanggal"]))


def _ke_menit(s) -> float:
    if pd.isna(s):
        return np.nan
    h, m = str(s).split(":")
    return int(h) * 60 + int(m)


def riwayat_pelanggan(b: pd.DataFrame) -> pd.DataFrame:
    """Kunjungan & kegagalan SEBELUMNYA per customer.

    Hanya reservasi yang tanggal layanannya sudah lewat saat reservasi ini dicatat yang
    dihitung, karena hasilnya (selesai/gagal) baru diketahui setelah hari-H. Anti-leakage.
    """
    kunjungan, gagal = [], []
    grup = {k: g for k, g in b.groupby("customer_id")}
    for _, r in b.iterrows():
        g = grup.get(r["customer_id"])
        if g is None:  # customer_id kosong: anggap pelanggan baru
            kunjungan.append(0)
            gagal.append(0)
            continue
        lalu = g[(g["tanggal_layanan"] < r["tanggal_catat"]) & (g["booking_id"] != r["booking_id"])]
        kunjungan.append(len(lalu))
        gagal.append(int(lalu["status"].isin(GAGAL).sum()))
    return pd.DataFrame({"kunjungan_sebelumnya": kunjungan, "gagal_sebelumnya": gagal}, index=b.index)


def fitur_reservasi(b: pd.DataFrame) -> pd.DataFrame:
    """Feature engineering bersama untuk model 1 & 2."""
    f = pd.DataFrame(index=b.index)
    f["jeda_hari"] = b["jeda_hari"].clip(lower=0)
    f["kategori"] = b["kategori_layanan"].fillna("tidak_diketahui")
    f["hari"] = b["tanggal_layanan"].dt.dayofweek.map(dict(enumerate(HARI)))
    # Aplikasi hanya punya source online/admin; walk-in dicatat admin.
    f["sumber"] = np.where(b["kanal"].eq("walk_in"), "admin", "online")
    # --- fitur rekayasa
    f["log_jeda"] = np.log1p(f["jeda_hari"])
    f["pesan_mendadak"] = (f["jeda_hari"] <= 1).astype(int)
    f["is_sabtu"] = (f["hari"] == "Sabtu").astype(int)
    f["jam_mulai"] = b["jam_mulai"].map(_ke_menit) / 60
    f["sore"] = (f["jam_mulai"] >= 15).astype(int)
    f["durasi_katalog"] = b["durasi_katalog"].fillna(b["durasi_katalog"].median())
    f["harga_katalog_rb"] = b["harga_katalog"].fillna(b["harga_katalog"].median()) / 1000
    f["harga_variabel"] = (b["harga_tetap"] == False).astype(int)  # noqa: E712  (kosong -> 0)
    rw = riwayat_pelanggan(b)
    f["kunjungan_sebelumnya"] = rw["kunjungan_sebelumnya"]
    f["pelanggan_baru"] = (rw["kunjungan_sebelumnya"] == 0).astype(int)
    f["pernah_gagal"] = (rw["gagal_sebelumnya"] > 0).astype(int)
    f["desain_rumit"] = b["catatan"].str.contains(POLA_DESAIN_RUMIT, regex=True).astype(int)
    f["kuku_pendek"] = b["catatan"].str.contains("pendek|jgn terlalu panjang", regex=True).astype(int)
    return f


def _pipe(model, num, cat, skala=True):
    pre = ColumnTransformer([
        ("num", StandardScaler() if skala else "passthrough", num),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat),
    ])
    return Pipeline([("pre", pre), ("model", model)])


# ------------------------------------------------------------ 1. klasifikasi risiko
FITUR_KLAS = {
    "dasar": {"num": ["jeda_hari"], "cat": ["kategori", "hari", "sumber"]},
    "rekayasa": {"num": ["log_jeda", "pesan_mendadak", "is_sabtu", "sore", "harga_katalog_rb",
                         "kunjungan_sebelumnya", "pelanggan_baru", "pernah_gagal"],
                 "cat": ["kategori", "sumber"]},
}


def model_klasifikasi(num, cat):
    return {
        "Baseline (rasio kelas)": _pipe(DummyClassifier(strategy="prior"), num, cat),
        "Logistic Regression": _pipe(LogisticRegression(C=0.3, class_weight="balanced", max_iter=2000),
                                     num, cat),
        "Random Forest": _pipe(RandomForestClassifier(n_estimators=300, min_samples_leaf=5,
                                                      class_weight="balanced_subsample",
                                                      random_state=SEED), num, cat, skala=False),
    }


def _metrik_klas(y, p, top=0.2):
    k = max(1, int(round(len(p) * top)))
    idx = np.argsort(-p)[:k]
    tp = int(y.iloc[idx].sum()) if hasattr(y, "iloc") else int(np.asarray(y)[idx].sum())
    return {
        "roc_auc": round(float(roc_auc_score(y, p)), 3),
        "pr_auc": round(float(average_precision_score(y, p)), 3),
        "brier": round(float(brier_score_loss(y, np.clip(p, 0, 1))), 3),
        f"recall_top{int(top*100)}": round(tp / max(1, int(np.sum(y))), 3),
        f"precision_top{int(top*100)}": round(tp / k, 3),
    }


def jalankan_klasifikasi(b, f):
    y = b["status"].isin(GAGAL).astype(int)
    latih = b["tanggal_layanan"] <= TGL_POTONG
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=SEED)
    hasil = []
    for nama_set, cols in FITUR_KLAS.items():
        X = f[cols["num"] + cols["cat"]]
        for nama, m in model_klasifikasi(cols["num"], cols["cat"]).items():
            # CV pada data latih (pilih model) ...
            skor = []
            for tr, va in cv.split(X[latih], y[latih]):
                Xtr, Xva = X[latih].iloc[tr], X[latih].iloc[va]
                ytr, yva = y[latih].iloc[tr], y[latih].iloc[va]
                if yva.sum() == 0:
                    continue
                p = m.fit(Xtr, ytr).predict_proba(Xva)[:, 1]
                skor.append(average_precision_score(yva, p))
            # ... lalu uji sekali di data waktu berikutnya (tidak dipakai training).
            p_uji = m.fit(X[latih], y[latih]).predict_proba(X[~latih])[:, 1]
            hasil.append({"fitur": nama_set, "model": nama,
                          "cv_pr_auc_mean": round(float(np.mean(skor)), 3),
                          "cv_pr_auc_std": round(float(np.std(skor)), 3),
                          **{f"uji_{k}": v for k, v in _metrik_klas(y[~latih], p_uji).items()}})
    tabel = pd.DataFrame(hasil)
    info = {"n_latih": int(latih.sum()), "n_uji": int((~latih).sum()),
            "positif_latih": int(y[latih].sum()), "positif_uji": int(y[~latih].sum()),
            "rasio_positif": round(float(y.mean()), 3)}
    return tabel, info, y, latih


def ekspor_logreg(b, f, y, latih):
    """Latih ulang LogReg (fitur rekayasa) di SEMUA data, ekspor sebagai koefisien JSON.

    Dipilih karena bisa dihitung langsung di backend Node/TypeScript tanpa runtime Python.
    """
    cols = FITUR_KLAS["rekayasa"]
    X = f[cols["num"] + cols["cat"]]
    m = model_klasifikasi(cols["num"], cols["cat"])["Logistic Regression"].fit(X, y)
    pre, lr = m.named_steps["pre"], m.named_steps["model"]
    sc = pre.named_transformers_["num"]
    oh = pre.named_transformers_["cat"]
    coef = lr.coef_[0]
    n_num = len(cols["num"])
    numerik = {c: {"mean": round(float(mu), 6), "std": round(float(sd), 6), "coef": round(float(w), 6)}
               for c, mu, sd, w in zip(cols["num"], sc.mean_, sc.scale_, coef[:n_num])}
    kategori, i = {}, n_num
    for c, levels in zip(cols["cat"], oh.categories_):
        kategori[c] = {str(lv): round(float(coef[i + j]), 6) for j, lv in enumerate(levels)}
        i += len(levels)
    p_all = m.predict_proba(X)[:, 1]
    # Ambang: 20% reservasi dengan skor tertinggi diberi badge (kapasitas follow-up owner).
    ambang = float(np.quantile(p_all, 0.8))
    return m, {
        "versi": VERSI, "jenis_data": "dummy_disetujui_owner",
        "model": "logistic_regression", "target": "reservasi tidak berjalan (batal/tidak_hadir/dijadwalkan_ulang)",
        "intercept": round(float(lr.intercept_[0]), 6),
        "numerik": numerik, "kategori": kategori,
        "ambang_badge": round(ambang, 4),
        "catatan_skor": "skor = sigmoid(intercept + sum(coef*(x-mean)/std) + coef_kategori). "
                        "Model memakai class_weight=balanced, jadi skor adalah PERINGKAT risiko, "
                        "bukan peluang terkalibrasi. Kategori yang tidak dikenal = 0.",
        "definisi_fitur": {
            "log_jeda": "ln(1 + hari antara reservasi dibuat dan hari layanan)",
            "pesan_mendadak": "1 bila jeda <= 1 hari",
            "is_sabtu": "1 bila hari layanan Sabtu", "sore": "1 bila jam mulai >= 15:00",
            "harga_katalog_rb": "harga katalog layanan (ribu rupiah)",
            "kunjungan_sebelumnya": "jumlah reservasi customer yang hari layanannya sudah lewat",
            "pelanggan_baru": "1 bila kunjungan_sebelumnya = 0",
            "pernah_gagal": "1 bila customer pernah batal/tidak hadir/dijadwalkan ulang",
            "kategori": "kategori layanan", "sumber": "online | admin",
        },
    }


def skor_dari_json(spec: dict, baris: dict) -> float:
    """Implementasi referensi skor dari JSON (dipakai tes & sebagai acuan TypeScript)."""
    z = spec["intercept"]
    for c, s in spec["numerik"].items():
        z += s["coef"] * (float(baris[c]) - s["mean"]) / s["std"]
    for c, peta in spec["kategori"].items():
        z += peta.get(str(baris[c]), 0.0)
    return 1 / (1 + math.exp(-z))


# --------------------------------------------------------------- 2. regresi durasi
FITUR_REG = {
    "dasar": {"num": ["durasi_katalog"], "cat": ["kategori"]},
    "rekayasa": {"num": ["durasi_katalog", "harga_variabel", "desain_rumit", "kuku_pendek",
                         "pelanggan_baru", "is_sabtu", "sore"], "cat": ["kategori"]},
}


class _SelisihKatalog:
    """Bungkus regressor: memprediksi selisih (riil - katalog), lalu ditambah katalog lagi."""

    def __init__(self, pipe):
        self.pipe = pipe

    def fit(self, X, y):
        self.pipe.fit(X, y - X["durasi_katalog"].to_numpy())
        return self

    def predict(self, X):
        return self.pipe.predict(X) + X["durasi_katalog"].to_numpy()


def _metrik_reg(y, p):
    e = np.abs(np.asarray(y) - np.asarray(p))
    return {"mae": round(float(e.mean()), 2), "dalam_15_menit": round(float((e <= 15).mean()), 3),
            "rmse": round(float(np.sqrt((e ** 2).mean())), 2)}


def jalankan_regresi(b, f):
    m = b["status_durasi"].eq("asli") & b["durasi_menit"].notna() & b["service_id"].notna()
    bb, ff = b[m], f[m]
    y = bb["durasi_menit"].astype(float)
    latih = bb["tanggal_layanan"] <= TGL_POTONG
    cv = RepeatedKFold(n_splits=5, n_repeats=5, random_state=SEED)
    hasil = []

    def evaluasi(nama, nama_set, buat, X):
        cv_mae = []
        for tr, va in cv.split(X[latih]):
            est = buat().fit(X[latih].iloc[tr], y[latih].iloc[tr])
            cv_mae.append(mean_absolute_error(y[latih].iloc[va], est.predict(X[latih].iloc[va])))
        p = buat().fit(X[latih], y[latih]).predict(X[~latih])
        hasil.append({"fitur": nama_set, "model": nama, "cv_mae_mean": round(float(np.mean(cv_mae)), 2),
                      "cv_mae_std": round(float(np.std(cv_mae)), 2),
                      **{f"uji_{k}": v for k, v in _metrik_reg(y[~latih], p).items()}})

    class _Katalog:
        def fit(self, X, y): return self
        def predict(self, X): return X["durasi_katalog"].to_numpy()

    Xk = ff[["durasi_katalog"]].assign(service_id=bb["service_id"])
    evaluasi("Baseline (durasi katalog)", "-", _Katalog, Xk)

    class _MedianLayanan:
        def fit(self, X, y):
            self.med = pd.Series(np.asarray(y), index=X.index).groupby(X["service_id"]).median()
            return self
        def predict(self, X):
            return X["service_id"].map(self.med).fillna(X["durasi_katalog"]).to_numpy()

    evaluasi("Baseline (median per layanan)", "-", _MedianLayanan, Xk)
    for nama_set, cols in FITUR_REG.items():
        X = ff[cols["num"] + cols["cat"]]
        evaluasi("Ridge (selisih katalog)", nama_set,
                 lambda: _SelisihKatalog(_pipe(Ridge(alpha=3.0), cols["num"], cols["cat"])), X)
        evaluasi("Random Forest (selisih katalog)", nama_set,
                 lambda: _SelisihKatalog(_pipe(RandomForestRegressor(
                     n_estimators=300, min_samples_leaf=5, random_state=SEED),
                     cols["num"], cols["cat"], skala=False)), X)
    info = {"n": int(m.sum()), "n_latih": int(latih.sum()), "n_uji": int((~latih).sum())}
    return pd.DataFrame(hasil), info, bb, ff


def usulan_durasi(bb, ff):
    """Usulan durasi slot per layanan untuk katalog aplikasi.

    Prediksi model (Ridge, fitur dasar, dilatih di semua data) dibandingkan dengan rata-rata
    selisih riil. Durasi baru diusulkan (+15 menit) HANYA bila prediksi >= +5 menit, rata-rata riil >= +7,5 menit, dan
    datanya >= 10. Selain itu durasi katalog dipertahankan, karena pada evaluasi tidak ada
    model yang mengalahkan baseline durasi katalog.
    """
    cols = FITUR_REG["dasar"]
    X = ff[cols["num"] + cols["cat"]]
    y = bb["durasi_menit"].astype(float)
    est = _SelisihKatalog(_pipe(Ridge(alpha=3.0), cols["num"], cols["cat"])).fit(X, y)
    selisih = (y - ff["durasi_katalog"]).groupby(bb["service_id"]).mean()
    lay = pd.read_csv(DATA / "layanan.csv")
    baris = []
    for _, s in lay.iterrows():
        kat = int(s["durasi_menit"])
        p = float(est.predict(pd.DataFrame([{"durasi_katalog": kat, "kategori": s["kategori"]}]))[0])
        n = int((bb["service_id"] == s["service_id"]).sum())
        sel = float(selisih.get(s["service_id"], np.nan))
        naik = n >= 10 and p - kat >= 5 and sel >= 7.5
        baris.append({"service_id": s["service_id"], "nama_layanan": s["nama_layanan"],
                      "durasi_katalog": kat, "n_data_riil": n,
                      "rata_selisih_riil": None if math.isnan(sel) else round(sel, 1),
                      "prediksi_model": round(p, 1), "usulan_menit": kat + 15 if naik else kat,
                      "status": "usul_naik" if naik else ("pantau (n<10)" if n < 10 else "tetap")})
    return pd.DataFrame(baris)


# ---------------------------------------------------------- 3. forecasting harian
def deret_harian(b, libur):
    # Deret dimulai dari bulan pertama yang tercatat rutin (>= 5 reservasi). Di data dummy, Maret
    # hanya berisi 1 reservasi (4 Mar), jadi 4 minggu kosong sesudahnya bukan "hari sepi".
    per_bulan = b["tanggal_layanan"].dt.to_period("M").value_counts().sort_index()
    awal = per_bulan[per_bulan >= 5].index.min().to_timestamp()
    hari = pd.date_range(max(awal, b["tanggal_layanan"].min()), b["tanggal_layanan"].max(), freq="D")
    n = b.groupby("tanggal_layanan").size().reindex(hari, fill_value=0)
    d = pd.DataFrame({"tanggal": hari, "jumlah": n.to_numpy()})
    d["buka"] = (d["tanggal"].dt.dayofweek != 6) & ~d["tanggal"].isin(libur)
    return d[d["buka"]].reset_index(drop=True)


def fitur_harian(d, t0):
    X = pd.DataFrame(index=d.index)
    X["hari"] = d["tanggal"].dt.dayofweek.map(dict(enumerate(HARI)))
    X["minggu_ke"] = (d["tanggal"] - t0).dt.days / 7
    X["musim_wisuda"] = d["tanggal"].dt.month.isin([6, 10]).astype(int)  # temuan P1
    X["awal_bulan"] = (d["tanggal"].dt.day <= 7).astype(int)  # gajian
    return X


FITUR_FC = {
    "dasar": {"num": [], "cat": ["hari"]},
    "rekayasa": {"num": ["minggu_ke", "musim_wisuda", "awal_bulan"], "cat": ["hari"]},
}


def _poisson(cols):
    tr = [("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cols["cat"])]
    if cols["num"]:
        tr.insert(0, ("num", StandardScaler(), cols["num"]))
    return Pipeline([("pre", ColumnTransformer(tr)), ("model", PoissonRegressor(alpha=0.05, max_iter=1000))])


def jalankan_forecast(d, minggu_uji=8):
    """Evaluasi walk-forward: tiap minggu, latih dengan data sebelumnya lalu prakirakan minggu itu."""
    t0 = d["tanggal"].min()
    X = fitur_harian(d, t0)
    akhir = d["tanggal"].max()
    awal_uji = akhir - pd.Timedelta(weeks=minggu_uji) + pd.Timedelta(days=1)
    pred = {k: [] for k in ["Naif (rata-rata keseluruhan)", "Seasonal naive (minggu lalu)",
                            "Rata-rata per hari, 8 minggu terakhir", "Poisson (dasar)", "Poisson (rekayasa)"]}
    aktual, tgl = [], []
    mulai = awal_uji
    while mulai <= akhir:
        sel = (d["tanggal"] >= mulai) & (d["tanggal"] < mulai + pd.Timedelta(days=7))
        lalu = d["tanggal"] < mulai
        if sel.sum() == 0:
            mulai += pd.Timedelta(days=7)
            continue
        dl, ds = d[lalu], d[sel]
        hari_l = X.loc[lalu, "hari"]
        pred["Naif (rata-rata keseluruhan)"] += [dl["jumlah"].mean()] * int(sel.sum())
        seb = d.set_index("tanggal")["jumlah"]
        pred["Seasonal naive (minggu lalu)"] += [
            float(seb.get(t - pd.Timedelta(days=7), dl.loc[hari_l == h, "jumlah"].mean()))
            for t, h in zip(ds["tanggal"], X.loc[sel, "hari"])]
        baru = dl["tanggal"] >= mulai - pd.Timedelta(weeks=8)
        rata8 = dl[baru].groupby(hari_l[baru])["jumlah"].mean()
        pred["Rata-rata per hari, 8 minggu terakhir"] += list(
            X.loc[sel, "hari"].map(rata8).fillna(dl["jumlah"].mean()))
        for nama, key in [("Poisson (dasar)", "dasar"), ("Poisson (rekayasa)", "rekayasa")]:
            cols = FITUR_FC[key]
            m = _poisson(cols).fit(X.loc[lalu, cols["num"] + cols["cat"]], dl["jumlah"])
            pred[nama] += list(m.predict(X.loc[sel, cols["num"] + cols["cat"]]))
        aktual += list(ds["jumlah"])
        tgl += list(ds["tanggal"])
        mulai += pd.Timedelta(days=7)
    aktual = np.array(aktual)
    ambang = float(np.quantile(d["jumlah"], 0.75))
    hasil = []
    for nama, p in pred.items():
        p = np.array(p)
        ramai_a, ramai_p = aktual > ambang, p > ambang
        tp = int((ramai_a & ramai_p).sum())
        hasil.append({"model": nama, "mae_harian": round(float(np.abs(p - aktual).mean()), 3),
                      "rmse_harian": round(float(np.sqrt(((p - aktual) ** 2).mean())), 3),
                      "recall_hari_ramai": round(tp / max(1, int(ramai_a.sum())), 3),
                      "precision_hari_ramai": round(tp / max(1, int(ramai_p.sum())), 3)})
    detail = pd.DataFrame({"tanggal": tgl, "aktual": aktual, **{k: np.round(v, 2) for k, v in pred.items()}})
    info = {"n_hari_buka": len(d), "minggu_uji": minggu_uji, "awal_uji": str(awal_uji.date()),
            "ambang_hari_ramai": ambang}
    return pd.DataFrame(hasil), detail, info


BULAN_KE_DEPAN = 3  # prakiraan mencakup sampai akhir bulan ke-3 setelah hari ini


def batas_prakiraan(hari_ini=None, bulan=BULAN_KE_DEPAN):
    """Akhir bulan ke-`bulan` setelah hari ini (mis. 11 Des 2026 -> 31 Mar 2027)."""
    hari_ini = pd.Timestamp.today().normalize() if hari_ini is None else pd.Timestamp(hari_ini)
    return (hari_ini + pd.DateOffset(months=bulan)) + pd.offsets.MonthEnd(0)


def prakiraan_ke_depan(d, libur, model_key="dasar", sampai=None):
    """Prakiraan per hari buka, dari hari setelah data terakhir sampai `sampai`.

    Default `sampai` = batas_prakiraan(), supaya kalender bulan berjalan dan beberapa bulan
    berikutnya selalu punya penanda walaupun data terakhir sudah lewat beberapa minggu.
    Model "dasar" hanya memakai hari dalam seminggu, jadi horizon panjang tidak mengekstrapolasi tren.
    Hari tutup diambil dari hari Minggu + hari_libur.csv; libur yang belum tercatat perlu ditambahkan di sana.
    """
    t0 = d["tanggal"].min()
    cols = FITUR_FC[model_key]
    m = _poisson(cols).fit(fitur_harian(d, t0)[cols["num"] + cols["cat"]], d["jumlah"])
    sampai = batas_prakiraan() if sampai is None else pd.Timestamp(sampai)
    hari = pd.date_range(d["tanggal"].max() + pd.Timedelta(days=1), sampai, freq="D")
    dd = pd.DataFrame({"tanggal": hari})
    dd = dd[(dd["tanggal"].dt.dayofweek != 6) & ~dd["tanggal"].isin(libur)].reset_index(drop=True)
    p = m.predict(fitur_harian(dd, t0)[cols["num"] + cols["cat"]])
    q25, q75 = np.quantile(d["jumlah"], [0.25, 0.75])
    label = np.where(p > q75, "ramai", np.where(p >= q25, "normal", "sepi"))
    return pd.DataFrame({"tanggal": dd["tanggal"].dt.strftime("%Y-%m-%d"),
                         "hari": dd["tanggal"].dt.dayofweek.map(dict(enumerate(HARI))),
                         "prakiraan_reservasi": np.round(p, 2), "tingkat": label})


# --------------------------------------------------------------------------- main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    b = load_booking()
    f = fitur_reservasi(b)
    libur = load_libur()

    t1, i1, y, latih = jalankan_klasifikasi(b, f)
    _, spec = ekspor_logreg(b, f, y, latih)
    spec["metrik_uji_waktu"] = t1[(t1.fitur == "rekayasa") & (t1.model == "Logistic Regression")].iloc[0].to_dict()
    base = t1[t1.model.str.startswith("Baseline")].iloc[0]
    # Gerbang aktivasi: badge hanya boleh dinyalakan bila model jelas lebih baik dari baseline di data uji.
    spec["siap_produksi"] = bool(spec["metrik_uji_waktu"]["uji_roc_auc"] >= 0.65
                                 and spec["metrik_uji_waktu"]["uji_pr_auc"] > base["uji_pr_auc"])
    spec["gerbang_aktivasi"] = "uji_roc_auc >= 0.65 dan uji_pr_auc > baseline; latih ulang dengan ekspor FR-15"
    (OUT / "risiko_reservasi_model.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False))

    t2, i2, bb, ff = jalankan_regresi(b, f)
    usul = usulan_durasi(bb, ff)
    usul.to_csv(OUT / "durasi_rekomendasi.csv", index=False)
    (OUT / "durasi_rekomendasi.json").write_text(json.dumps(
        {"versi": VERSI, "jenis_data": "dummy_disetujui_owner", "model": "ridge_selisih_katalog",
         "catatan": "usulan = prediksi dibulatkan ke atas per 15 menit, minimal durasi katalog; "
                    "perlu konfirmasi owner sebelum mengubah services.duration_minutes",
         "layanan": usul.to_dict(orient="records")}, indent=2, ensure_ascii=False))

    d = deret_harian(b, libur)
    t3, det3, i3 = jalankan_forecast(d)
    det3.assign(tanggal=det3["tanggal"].dt.strftime("%Y-%m-%d")).to_csv(OUT / "forecast_evaluasi.csv", index=False)
    terbaik = t3.sort_values("mae_harian").iloc[0]["model"]
    key = "rekayasa" if terbaik == "Poisson (rekayasa)" else "dasar"
    fc = prakiraan_ke_depan(d, libur, key)
    (OUT / "prakiraan_kepadatan.json").write_text(json.dumps(
        {"versi": VERSI, "jenis_data": "dummy_disetujui_owner", "model": f"poisson_{key}",
         "dibuat_dari_data_sampai": str(d["tanggal"].max().date()),
         "berlaku_sampai": fc["tanggal"].iloc[-1],
         "catatan": "hari tutup = Minggu + hari_libur.csv; jalankan ulang tiap minggu/bulan agar horizon ikut maju",
         "aturan_tingkat": "ramai > p75 harian historis; normal >= p25; sisanya sepi",
         "hari": fc.to_dict(orient="records")}, indent=2, ensure_ascii=False))

    metrik = {"versi": VERSI, "jenis_data": "dummy_disetujui_owner", "split_waktu_latih_sampai": str(TGL_POTONG.date()),
              "klasifikasi_risiko": {"info": i1, "hasil": t1.to_dict(orient="records")},
              "regresi_durasi": {"info": i2, "hasil": t2.to_dict(orient="records")},
              "forecast_harian": {"info": i3, "hasil": t3.to_dict(orient="records")}}
    (OUT / "metrik_model.json").write_text(json.dumps(metrik, indent=2, ensure_ascii=False, default=float))

    pd.set_option("display.width", 200)
    print("== 1. Klasifikasi risiko ==", i1, t1.to_string(index=False), sep="\n")
    print("\n== 2. Regresi durasi ==", i2, t2.to_string(index=False), sep="\n")
    print(usul.to_string(index=False))
    print("\n== 3. Forecast harian ==", i3, t3.to_string(index=False), sep="\n")
    print(fc.head(10).to_string(index=False))
    print(f"\nTersimpan di {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
