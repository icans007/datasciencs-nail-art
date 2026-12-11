"""Tes model prediksi: anti-leakage, konsistensi ekspor JSON, dan format file untuk aplikasi.

Jalankan: .venv/bin/pytest tests
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import model_prediksi as mp  # noqa: E402

OUT = ROOT / "output" / "model"
DILARANG = {"harga", "pembayaran", "rating", "pendapatan", "status", "catatan", "flags"}


@pytest.fixture(scope="module")
def data():
    b = mp.load_booking()
    return b, mp.fitur_reservasi(b)


def test_fitur_tanpa_kolom_hasil(data):
    # Kolom yang baru diketahui setelah hari-H tidak boleh jadi fitur.
    for cfg in (mp.FITUR_KLAS, mp.FITUR_REG):
        for cols in cfg.values():
            assert DILARANG.isdisjoint(cols["num"] + cols["cat"])


def test_riwayat_hanya_masa_lalu(data):
    b, f = data
    for i in b.index[:120]:
        r = b.loc[i]
        lalu = b[(b.customer_id == r.customer_id) & (b.tanggal_layanan < r.tanggal_catat)
                 & (b.booking_id != r.booking_id)]
        assert f.loc[i, "kunjungan_sebelumnya"] == len(lalu)


def test_split_waktu_tidak_tumpang_tindih(data):
    b, _ = data
    latih = b.tanggal_layanan <= mp.TGL_POTONG
    assert b[latih].tanggal_layanan.max() < b[~latih].tanggal_layanan.min()


def test_skor_json_sama_dengan_sklearn(data):
    b, f = data
    y = b.status.isin(mp.GAGAL).astype(int)
    m, spec = mp.ekspor_logreg(b, f, y, None)
    cols = mp.FITUR_KLAS["rekayasa"]
    X = f[cols["num"] + cols["cat"]]
    p_sk = m.predict_proba(X)[:, 1]
    p_js = np.array([mp.skor_dari_json(spec, r) for r in X.to_dict(orient="records")])
    assert np.abs(p_sk - p_js).max() < 1e-4  # pembulatan 6 desimal


def test_file_ekspor_lengkap():
    spec = json.loads((OUT / "risiko_reservasi_model.json").read_text())
    assert {"intercept", "numerik", "kategori", "ambang_badge", "siap_produksi"} <= spec.keys()
    dur = json.loads((OUT / "durasi_rekomendasi.json").read_text())["layanan"]
    assert len(dur) == 15 and all(d["usulan_menit"] % 15 == 0 for d in dur)
    assert all(d["usulan_menit"] >= d["durasi_katalog"] for d in dur)
    fc = json.loads((OUT / "prakiraan_kepadatan.json").read_text())["hari"]
    assert fc and all(h["hari"] != "Minggu" and h["tingkat"] in {"ramai", "normal", "sepi"} for h in fc)


def test_prakiraan_mencakup_bulan_berjalan():
    b = mp.load_booking()
    d = mp.deret_harian(b, mp.load_libur())
    fc = mp.prakiraan_ke_depan(d, mp.load_libur(), sampai=mp.batas_prakiraan("2026-12-11"))
    assert fc.tanggal.iloc[-1] == "2027-03-31"
    assert fc.tanggal.str.startswith("2026-12").sum() > 20  # Desember penuh (tanpa Minggu)
