"""Menjalankan dasbor tanpa browser (streamlit.testing) untuk setiap sumber data."""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_data import CONTOH_EKSPOR  # noqa: E402


def jalankan(pilihan=None):
    at = AppTest.from_file(APP, default_timeout=60).run()
    if pilihan:
        at.sidebar.radio[0].set_value(pilihan).run()
    return at


def nilai_metric(at):
    return {m.label: m.value for m in at.metric}


def test_data_dummy():
    at = jalankan()
    assert not at.exception
    assert not at.warning
    assert any("disetujui owner" in c.value for c in at.caption)
    v = nilai_metric(at)
    assert v["Reservasi"] == "292" and v["No-show rate"] == "5.3%" and v["Reservasi online"] == "0.0%"
    assert len(at.get("arrow_vega_lite_chart")) == 5


def test_seed_demo():
    at = jalankan("Seed reservasi demo")
    assert not at.exception
    assert not at.warning
    assert any("seed demo" in c.value for c in at.caption)


def test_filter_status_mengubah_kpi():
    at = jalankan()
    at.multiselect[0].set_value(["selesai"]).run()
    assert not at.exception
    v = nilai_metric(at)
    assert v["Reservasi"] == v["Selesai"] and v["No-show rate"] == "0.0%"


def test_filter_kosong():
    at = jalankan()
    at.multiselect[0].set_value([]).run()
    assert not at.exception
    assert any("Tidak ada reservasi" in i.value for i in at.info)


def test_unggah_belum_ada_file():
    at = jalankan("Unggah CSV")
    assert not at.exception
    assert any("Unggah file CSV" in i.value for i in at.info)


def test_ekspor_aplikasi_via_dasbor_csv(tmp_path, monkeypatch):
    # AppTest belum bisa mensimulasikan file_uploader; jalur muat yang sama diuji lewat DASBOR_CSV.
    f = tmp_path / "bookings_2027-01.csv"
    f.write_text(CONTOH_EKSPOR)
    monkeypatch.setenv("DASBOR_CSV", str(f))
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert at.sidebar.radio[0].value == "File bookings_2027-01.csv"
    assert any("ekspor aplikasi" in c.value for c in at.caption)
    v = nilai_metric(at)
    assert v["Reservasi"] == "3" and v["No-show rate"] == "50.0%" and v["Reservasi online"] == "66.7%"


def test_csv_tidak_dikenal(tmp_path, monkeypatch):
    f = tmp_path / "salah.csv"
    f.write_text("a,b\n1,2\n")
    monkeypatch.setenv("DASBOR_CSV", str(f))
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert any("tidak dikenali" in e.value for e in at.error)
