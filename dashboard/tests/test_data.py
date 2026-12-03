import io
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import data as D  # noqa: E402

ROOT = D.ROOT
CONTOH_EKSPOR = """booking_id,status,source,service_id,service_name,service_category,artist_id,start_at,end_at,duration_minutes,total_price,created_at,confirmed_at,lead_time_hours,confirmation_minutes,has_reference_image,has_customer_note,customer_ref,status_changes,last_status_change_at,cancelled_by
u1,completed,online,s1,Gel Polish Polos,gel_polish,a1,2027-01-09T13:00:00+07:00,2027-01-09T14:00:00+07:00,60,100000,2027-01-06T09:00:00+07:00,2027-01-06T09:20:00+07:00,76,20,false,false,ab12,3,2027-01-09T14:30:00+07:00,
u2,no_show,admin,s2,Cat Eye / Chrome,nail_art,a1,2027-01-09T15:00:00+07:00,2027-01-09T16:30:00+07:00,90,170000,2027-01-08T20:00:00+07:00,2027-01-08T20:00:00+07:00,19,0,false,true,cd34,2,2027-01-09T16:00:00+07:00,
u3,cancelled,online,s1,Gel Polish Polos,gel_polish,a1,2027-01-10T10:00:00+07:00,2027-01-10T11:00:00+07:00,60,100000,2027-01-09T08:00:00+07:00,,26,,false,false,ef56,2,2027-01-09T12:00:00+07:00,customer
"""


def test_dummy_sama_dengan_ringkasan():
    df = D.muat(ROOT / "output" / "csv" / "booking.csv")
    r = json.loads((ROOT / "output" / "json" / "ringkasan.json").read_text())["angka_utama"]
    m = D.metrik(df)
    assert df["jenis_data"].iloc[0] == "dummy"
    assert m["total"] == r["total_booking"]
    assert m["selesai"] == r["per_status"]["selesai"]
    assert m["pendapatan"] == r["pendapatan_selesai"]
    assert m["no_show_rate"] == pytest.approx(r["per_status"]["tidak_hadir"] / (r["per_status"]["selesai"] + r["per_status"]["tidak_hadir"]))
    assert m["online_ratio"] == 0.0                       # semua reservasi dummy manual


def test_ekspor_aplikasi_dipetakan():
    df = D.muat(io.StringIO(CONTOH_EKSPOR))
    assert df["jenis_data"].iloc[0] == "aplikasi"
    assert list(df["status"]) == ["selesai", "tidak_hadir", "batal"]
    assert list(df["jam_mulai"]) == ["13:00", "15:00", "10:00"]
    assert list(df["lead_hari"]) == [3, 0, 1]
    m = D.metrik(df)
    assert m["no_show_rate"] == pytest.approx(0.5) and m["cancel_rate"] == pytest.approx(1 / 3)
    assert m["online_ratio"] == pytest.approx(2 / 3) and m["pendapatan"] == 100000


@pytest.mark.skipif(not (ROOT / "output" / "seed_demo" / "reservasi.csv").exists(), reason="seed demo belum dibuat")
def test_seed_demo_dimuat():
    df = D.muat(ROOT / "output" / "seed_demo" / "reservasi.csv")
    assert df["jenis_data"].iloc[0] == "demo"
    assert df["status"].isin(D.STATUS_URUT).all()
    assert (df["kategori"] != "(tidak diketahui)").all()


def test_format_tidak_dikenal():
    with pytest.raises(D.FormatTidakDikenal):
        D.muat(io.StringIO("a,b\n1,2\n"))


def test_kolom_seragam():
    df = D.muat(io.StringIO(CONTOH_EKSPOR))
    assert list(df.columns) == D.KOLOM
    assert isinstance(df["hari"].dtype, pd.CategoricalDtype)
