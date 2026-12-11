"""Dasbor Reservasi The Nail Palace (Streamlit).

Jalankan dari root proyek:  .venv/bin/streamlit run dashboard/app.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as D  # noqa: E402

# ------------------------------------------------------------------ palet
INK, MUTED, GARIS, KARTU, LATAR = "#2b2623", "#80776f", "#e8e1da", "#ffffff", "#faf7f4"
AKSEN = "#a8475f"          # rose berry, warna utama
AKSEN_TUA = "#6e2a3d"
# urutan mengikuti D.STATUS_URUT (6 status)
WARNA_STATUS = dict(zip(D.STATUS_URUT, ["#2f5d62", "#c98b3b", "#8fb0a6", "#a8475f", "#8d8399", "#5e7b4a"]))

SUMBER_BAWAAN = {
    "Data dummy (hasil analisis)": D.ROOT / "output" / "csv" / "booking.csv",
    "Seed reservasi demo": D.ROOT / "output" / "seed_demo" / "reservasi.csv",
}
if os.environ.get("DASBOR_CSV"):                       # mis. ekspor aplikasi terbaru saat deploy
    SUMBER_BAWAAN = {f"File {Path(os.environ['DASBOR_CSV']).name}": Path(os.environ["DASBOR_CSV"]), **SUMBER_BAWAAN}
SUMBER_INFO = {
    "dummy": "Data reservasi yang disetujui owner (Mar–Okt 2026).",
    "demo": "Seed demo: data yang disetujui owner + reservasi tambahan berpola; nama/HP fiktif.",
    "aplikasi": "Ekspor aplikasi (Admin › Ekspor CSV). Data pribadi tidak ikut diekspor.",
}

# sidebar ditutup: semua kontrol ada di halaman utama supaya muat di iframe sempit
st.set_page_config(page_title="Dasbor Reservasi · The Nail Palace", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500&family=Public+Sans:wght@400;500;600&display=swap');

html, body, [class*="css"], .stApp { font-family: 'Public Sans', sans-serif; color: #2b2623; }
.stApp { background: #faf7f4; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.4rem; padding-bottom: 2rem; padding-left: 1.2rem; padding-right: 1.2rem; max-width: 1280px; }

/* kepala halaman */
.kepala { margin-bottom: 1rem; }
.kepala .atas { font-size: .72rem; letter-spacing: .14em; text-transform: uppercase; color: #a8475f; font-weight: 600; }
.kepala h1 { font-family: 'Newsreader', serif; font-weight: 500; font-size: clamp(1.7rem, 4vw, 2.4rem); line-height: 1.15;
             margin: .25rem 0 .35rem; padding: 0; color: #2b2623; }
.kepala .ket { color: #80776f; font-size: .9rem; }

/* kartu KPI */
div[data-testid="stMetric"] { background: #fff; border: 1px solid #e8e1da; border-radius: 10px; padding: .95rem 1.05rem; }
div[data-testid="stMetricLabel"] p { font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; color: #80776f; font-weight: 500; }
div[data-testid="stMetricValue"] { font-family: 'Newsreader', serif; font-size: clamp(1.3rem, 2.2vw, 1.9rem); font-weight: 500; color: #2b2623; }
/* jangan potong teks dengan "..." */
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] > div,
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p, div[data-testid="stMetricLabel"] > div {
    overflow: visible !important; text-overflow: clip !important; white-space: normal !important; word-break: keep-all; }

/* kontainer grafik */
div[data-testid="stVerticalBlockBorderWrapper"] { background: #fff; border-color: #e8e1da !important; border-radius: 10px; }
.judul { font-family: 'Newsreader', serif; font-size: 1.15rem; font-weight: 500; margin: 0 0 .1rem; color: #2b2623; }
.sub { font-size: .8rem; color: #80776f; margin: 0 0 .6rem; }

/* input */
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div { border-radius: 8px; border-color: #e8e1da; background: #fff; }
span[data-baseweb="tag"] { background: #f3e3e7 !important; color: #6e2a3d !important; border-radius: 6px;
                           max-width: 100% !important; }
span[data-baseweb="tag"] span { max-width: none !important; }   /* teks tag tidak dipotong "..." */
label p { font-size: .78rem !important; color: #80776f !important; font-weight: 500; }

/* tabel & expander */
div[data-testid="stExpander"] { background: #fff; border: 1px solid #e8e1da; border-radius: 10px; }
div[data-testid="stExpander"] summary p { font-weight: 500; }
.stDownloadButton button { border-radius: 8px; border: 1px solid #a8475f; color: #a8475f; background: transparent; }
.stDownloadButton button:hover { background: #a8475f; color: #fff; border-color: #a8475f; }
</style>
""",
    unsafe_allow_html=True,
)


def vl(spec: dict, df: pd.DataFrame, tinggi: int = 280):
    sumbu = {"gridColor": "#f0ebe5", "domain": False, "ticks": False, "labelColor": MUTED, "titleColor": MUTED,
             "labelFont": "Public Sans", "titleFont": "Public Sans", "labelFontSize": 11, "titleFontSize": 11,
             "titleFontWeight": 500, "labelPadding": 6}
    base = {"height": tinggi, "background": "transparent",
            "config": {"view": {"stroke": None}, "axis": sumbu,
                       "legend": {"labelColor": INK, "titleColor": MUTED, "labelFont": "Public Sans", "labelFontSize": 11,
                                  "orient": "top", "symbolType": "square", "padding": 0}}}
    st.vega_lite_chart(df, {**base, **spec}, width="stretch")


def kartu(judul: str, sub: str | None = None):
    """Kontainer bergaris + judul. Pakai: with kartu('...'): ..."""
    c = st.container(border=True)
    c.markdown(f"<div class='judul'>{judul}</div>" + (f"<div class='sub'>{sub}</div>" if sub else ""),
               unsafe_allow_html=True)
    return c


# ------------------------------------------------------------------ kepala (diisi setelah data dimuat)
slot_kepala = st.empty()


def kepala(ket: str):
    slot_kepala.markdown(f"<div class='kepala'><div class='atas'>The Nail Palace</div><h1>Dasbor Reservasi</h1>"
                         f"<div class='ket'>{ket}</div></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ sumber data (halaman utama, bukan sidebar)
with st.container(border=True):
    pilihan = st.radio("Sumber data", [*SUMBER_BAWAAN, "Unggah CSV"], index=0, horizontal=True)
    unggahan = None
    if pilihan == "Unggah CSV":
        # Tanpa type=["csv"]: pesan bawaan Streamlit berbahasa Inggris, jadi ekstensi dicek sendiri di bawah.
        unggahan = st.file_uploader("File CSV (.csv)",
                                    help="Ekspor reservasi dari admin aplikasi (Ekspor CSV), output/csv/booking.csv, "
                                         "atau output/seed_demo/reservasi.csv. Format dikenali otomatis.")
    st.caption("Metrik memakai definisi yang sama dengan dashboard admin aplikasi (FR-10).")


@st.cache_data(show_spinner=False)
def muat_path(path: str) -> pd.DataFrame:
    return D.muat(path)


try:
    if pilihan == "Unggah CSV":
        if unggahan is None:
            kepala("Unggah file CSV di atas untuk mulai.")
            st.stop()
        if not unggahan.name.lower().endswith(".csv"):
            kepala("File tidak bisa dimuat.")
            st.error(f"File {unggahan.name} bukan CSV. Unggah file berekstensi .csv.")
            st.stop()
        df_all = D.muat(unggahan)
    else:
        path = SUMBER_BAWAAN[pilihan]
        if not path.exists():
            st.error(f"File {path} belum ada. Jalankan pipeline dulu (lihat README).")
            st.stop()
        df_all = muat_path(str(path))
except (D.FormatTidakDikenal, D.CsvKosong) as e:
    kepala("File tidak bisa dimuat.")
    st.error(str(e))
    st.stop()

jenis = df_all["jenis_data"].iloc[0] if len(df_all) else "aplikasi"
kepala(SUMBER_INFO[jenis])

# ------------------------------------------------------------------ filter (2 × 2 agar muat di layar sempit)
with st.container(border=True):
    tmin, tmax = df_all["tanggal"].min().date(), df_all["tanggal"].max().date()
    f1, f2 = st.columns(2)
    rentang = f1.date_input("Rentang tanggal layanan", (tmin, tmax), min_value=tmin, max_value=tmax, format="DD/MM/YYYY")
    status_ada = [s for s in D.STATUS_URUT if s in set(df_all["status"])]
    f_status = f2.multiselect("Status", status_ada, default=status_ada, format_func=D.LABEL_STATUS.get)
    f3, f4 = st.columns(2)
    kanal_ada = sorted(df_all["kanal"].dropna().unique())
    f_kanal = f3.multiselect("Kanal / sumber", kanal_ada, default=kanal_ada, format_func=lambda k: D.LABEL_KANAL.get(k, k))
    kat_ada = sorted(df_all["kategori"].dropna().unique())
    f_kat = f4.multiselect("Kategori layanan", kat_ada, default=kat_ada)

awal, akhir = (rentang if isinstance(rentang, tuple) and len(rentang) == 2 else (tmin, tmax))
df = df_all[(df_all["tanggal"].dt.date >= awal) & (df_all["tanggal"].dt.date <= akhir)
            & df_all["status"].isin(f_status) & df_all["kanal"].isin(f_kanal) & df_all["kategori"].isin(f_kat)]
if df.empty:
    st.info("Tidak ada reservasi untuk filter ini. Longgarkan filter di atas.")
    st.stop()

# ------------------------------------------------------------------ KPI (2 baris × 3 kartu)
m = D.metrik(df)
pct = lambda x: "–" if x is None else f"{x:.1%}"  # noqa: E731
st.write("")
k = st.columns(3) + st.columns(3)
k[0].metric("Reservasi", f"{m['total']:,}".replace(",", "."), help=f"{m['per_minggu']:.1f} per minggu" if m["per_minggu"] else None)
k[1].metric("Selesai", f"{m['selesai']:,}".replace(",", "."))
k[2].metric("No-show rate", pct(m["no_show_rate"]), help="tidak hadir ÷ (selesai + tidak hadir), sama dengan FR-10")
k[3].metric("Tingkat batal", pct(m["cancel_rate"]), help="batal ÷ seluruh reservasi")
k[4].metric("Reservasi online", pct(m["online_ratio"]), help="reservasi dari website ÷ seluruh reservasi (FR-10)")
k[5].metric("Pendapatan selesai", D.rupiah(m["pendapatan"]),
            help="Jumlah harga reservasi selesai. Di aplikasi memakai harga 'mulai dari', jadi ini perkiraan bawah.")
st.write("")

# ------------------------------------------------------------------ grafik
c1, c2 = st.columns(2)
with c1:
    with kartu("Reservasi per minggu", "Jumlah reservasi menurut minggu layanan"):
        mg = df.groupby("minggu").size().rename("reservasi").reset_index()
        mg["minggu_mulai"] = mg["minggu"].dt.strftime("%Y-%m-%d")
        vl({"layer": [
            {"mark": {"type": "area", "color": AKSEN, "opacity": 0.08, "line": False}},
            {"mark": {"type": "line", "color": AKSEN, "strokeWidth": 2}},
            {"mark": {"type": "point", "color": AKSEN, "filled": True, "size": 36}},
            {"mark": {"type": "rule", "color": "#c9bfb5"},
             "params": [{"name": "hover", "select": {"type": "point", "fields": ["minggu_mulai"], "on": "pointerover",
                                                     "nearest": True, "clear": "pointerout"}}],
             "encoding": {"opacity": {"condition": {"param": "hover", "empty": False, "value": 1}, "value": 0}}},
        ], "encoding": {"x": {"field": "minggu_mulai", "type": "temporal", "title": None, "axis": {"grid": False, "format": "%b"}},
                        "y": {"field": "reservasi", "type": "quantitative", "title": None},
                        "tooltip": [{"field": "minggu_mulai", "type": "temporal", "title": "Minggu mulai", "format": "%d %b %Y"},
                                    {"field": "reservasi", "type": "quantitative", "title": "Reservasi"}]}}, mg, tinggi=270)
with c2:
    with kartu("Kepadatan hari × jam", "Semakin pekat, semakin banyak reservasi dimulai di jam itu"):
        hj = (df.dropna(subset=["jam"]).groupby(["hari", "jam"], observed=True).size().rename("reservasi").reset_index())
        hj["hari"] = hj["hari"].astype(str)
        hj["jam_label"] = hj["jam"].map(lambda j: f"{int(j):02d}:00")
        vl({"mark": {"type": "rect", "cornerRadius": 2, "stroke": KARTU, "strokeWidth": 2},
            "encoding": {"x": {"field": "jam_label", "type": "ordinal", "title": None, "axis": {"grid": False, "labelAngle": 0}},
                         "y": {"field": "hari", "type": "ordinal", "sort": D.HARI, "title": None, "axis": {"grid": False}},
                         "color": {"field": "reservasi", "type": "quantitative", "title": "reservasi",
                                   "scale": {"range": ["#f6e9e6", "#d98fa0", AKSEN_TUA]},
                                   "legend": {"orient": "bottom", "gradientLength": 120}},
                         "tooltip": [{"field": "hari", "title": "Hari"}, {"field": "jam_label", "title": "Jam"},
                                     {"field": "reservasi", "type": "quantitative", "title": "Reservasi"}]}}, hj, tinggi=270)

c3, c4 = st.columns(2)
with c3:
    with kartu("Layanan terbanyak", "10 layanan dengan reservasi terbanyak"):
        ly = df.groupby("layanan").agg(reservasi=("id", "size"), pendapatan=("pendapatan", "sum")).reset_index()
        ly = ly.sort_values("reservasi", ascending=False).head(10)
        ly["pendapatan_rp"] = ly["pendapatan"].map(D.rupiah)
        vl({"mark": {"type": "bar", "color": AKSEN, "cornerRadiusEnd": 3, "height": {"band": 0.62}},
            "encoding": {"y": {"field": "layanan", "type": "nominal", "sort": "-x", "title": None, "axis": {"grid": False, "labelLimit": 220}},
                         "x": {"field": "reservasi", "type": "quantitative", "title": None},
                         "tooltip": [{"field": "layanan", "title": "Layanan"}, {"field": "reservasi", "type": "quantitative", "title": "Reservasi"},
                                     {"field": "pendapatan_rp", "title": "Pendapatan selesai"}]}}, ly, tinggi=320)
with c4:
    with kartu("Status per kanal", "Komposisi status reservasi di tiap kanal"):
        sk = df.groupby(["kanal", "status"]).size().rename("reservasi").reset_index()
        sk["kanal_label"] = sk["kanal"].map(lambda x: D.LABEL_KANAL.get(x, x))
        sk["status_label"] = sk["status"].map(D.LABEL_STATUS)
        urut = [s for s in D.STATUS_URUT if s in set(sk["status"])]
        vl({"mark": {"type": "bar", "stroke": KARTU, "strokeWidth": 2, "height": {"band": 0.62}},
            "transform": [{"joinaggregate": [{"op": "sum", "field": "reservasi", "as": "total"}], "groupby": ["kanal_label"]},
                          {"calculate": "datum.reservasi / datum.total", "as": "porsi"}],
            "encoding": {"y": {"field": "kanal_label", "type": "nominal", "title": None, "axis": {"grid": False}},
                         "x": {"field": "reservasi", "type": "quantitative", "stack": "normalize", "title": None,
                               "axis": {"format": "%"}},
                         "color": {"field": "status_label", "type": "nominal", "title": None,
                                   "scale": {"domain": [D.LABEL_STATUS[s] for s in urut], "range": [WARNA_STATUS[s] for s in urut]},
                                   "sort": [D.LABEL_STATUS[s] for s in urut]},
                         "order": {"field": "status_label", "sort": "ascending"},
                         "tooltip": [{"field": "kanal_label", "title": "Kanal"}, {"field": "status_label", "title": "Status"},
                                     {"field": "reservasi", "type": "quantitative", "title": "Reservasi"},
                                     {"field": "porsi", "type": "quantitative", "title": "Porsi", "format": ".1%"}]}}, sk, tinggi=320)

with kartu("Seberapa jauh hari customer memesan", "Selisih antara tanggal reservasi dibuat dan tanggal layanan"):
    lt = df[df["lead_hari"].notna() & (df["lead_hari"] >= 0)].copy()
    urut_lt = ["hari H", "1–3", "4–7", "8–14", "15–30", "31–60", ">60"]
    lt["kelompok"] = pd.cut(lt["lead_hari"], [-1, 0, 3, 7, 14, 30, 60, 10_000], labels=urut_lt).astype(str)
    lk = lt["kelompok"].value_counts().reindex(urut_lt, fill_value=0).rename_axis("kelompok").rename("reservasi").reset_index()
    lk["porsi"] = lk["reservasi"] / max(1, lk["reservasi"].sum())
    vl({"mark": {"type": "bar", "color": AKSEN, "cornerRadiusEnd": 3, "width": {"band": 0.55}},
        "encoding": {"x": {"field": "kelompok", "type": "ordinal", "sort": urut_lt, "title": "hari sebelum layanan",
                           "axis": {"labelAngle": 0, "grid": False}},
                     "y": {"field": "reservasi", "type": "quantitative", "title": None},
                     "tooltip": [{"field": "kelompok", "title": "Lead time"}, {"field": "reservasi", "type": "quantitative", "title": "Reservasi"},
                                 {"field": "porsi", "type": "quantitative", "title": "Porsi", "format": ".0%"}]}}, lk, tinggi=220)

st.write("")

# ------------------------------------------------------------------ tabel
with st.expander(f"Tabel data ({len(df)} reservasi)"):
    tampil = df.assign(tanggal=df["tanggal"].dt.date, status=df["status"].map(D.LABEL_STATUS),
                       kanal=df["kanal"].map(lambda x: D.LABEL_KANAL.get(x, x)))
    st.dataframe(tampil.drop(columns=["minggu", "jenis_data"]), width="stretch", hide_index=True)
    st.download_button("Unduh CSV hasil filter", tampil.to_csv(index=False).encode("utf-8"),
                       file_name=f"reservasi_{awal:%Y%m%d}_{akhir:%Y%m%d}.csv", mime="text/csv")

with st.expander("Definisi metrik"):
    st.markdown(
        "- **No-show rate** = tidak hadir ÷ (selesai + tidak hadir). Definisi sama dengan dashboard admin (FR-10).\n"
        "- **Tingkat batal** = batal ÷ seluruh reservasi pada filter.\n"
        "- **Reservasi online** = reservasi dari website (`source = online`) ÷ seluruh reservasi. "
        "Pada data dummy semuanya manual, jadi baseline 0%.\n"
        "- **Pendapatan selesai** = jumlah harga reservasi berstatus selesai.\n"
        "- **Lead time** = selisih hari antara reservasi dibuat dan tanggal layanan.")