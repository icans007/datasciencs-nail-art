# Dasbor Reservasi The Nail Palace (Streamlit)

Dasbor interaktif untuk memantau reservasi: KPI, tren mingguan, kepadatan hari × jam, layanan terbanyak, status per kanal, dan lead time. Ada filter, tabel, unduhan CSV, dan **unggah file** untuk memperbarui data.

> Data bawaan: data reservasi yang disetujui owner dan seed demo (nama dan HP fiktif). Sumber data yang dipakai ditampilkan di bawah judul dasbor. Ekspor CSV dari admin aplikasi juga bisa diunggah.

## Menjalankan
```bash
# dari root proyek, setelah .venv dibuat (lihat README utama)
.venv/bin/pip install -r requirements.txt
python3 scripts/clean.py                      # data dummy  → output/csv/booking.csv
python3 scripts/buat_seed_demo.py             # (opsional) seed demo → output/seed_demo/reservasi.csv
.venv/bin/streamlit run dashboard/app.py      # buka http://localhost:8501
```
Untuk memakai file lain sebagai sumber bawaan, misalnya ekspor aplikasi terbaru di server: `DASBOR_CSV=/path/bookings.csv .venv/bin/streamlit run dashboard/app.py`.

## Sumber data (dikenali otomatis dari kolomnya)

| Pilihan | File | Jenis |
|---|---|---|
| Data dummy (hasil analisis) | `output/csv/booking.csv` | Dummy disetujui owner, Mar–Okt 2026 |
| Seed reservasi demo | `output/seed_demo/reservasi.csv` | Demo (dummy + sintetis) |
| Unggah CSV | Ekspor **Admin › Ekspor CSV** (`GET /admin/export/bookings.csv`, FR-15), atau salah satu file di atas | Sesuai isi |

## Isi

| Bagian | Keterangan |
|---|---|
| Filter (satu baris) | Rentang tanggal, status, kanal/sumber, kategori layanan |
| KPI | Reservasi (+ per minggu), selesai, **no-show rate**, tingkat batal, **reservasi online**, pendapatan selesai |
| Grafik | Tren mingguan (garis + tooltip), heatmap hari × jam, 10 layanan teratas, status per kanal (proporsi), lead time |
| Tabel | Data hasil filter + tombol **Unduh CSV** |

**Definisi metrik sama dengan dashboard admin aplikasi (FR-10):**
- `no_show_rate` = tidak hadir ÷ (selesai + tidak hadir);
- reservasi online = `source = online` ÷ semua reservasi.

Pada data dummy, semua reservasi tercatat manual, jadi reservasi online = 0%. Angka ini adalah baseline untuk mengukur adopsi website.

Grafik memakai Vega-Lite langsung (`st.vega_lite_chart`), bukan Altair, karena Altair 5.5 belum kompatibel dengan Python 3.14 di environment ini. Warna mengikuti palet yang sama dengan grafik notebook.

## Uji
```bash
.venv/bin/pytest -q dashboard/tests       # 12 tes
```
- **`test_data.py`.** Metrik dari data dummy harus sama dengan `output/json/ringkasan.json`. Tes ini juga mencakup pemetaan ekspor aplikasi (contoh sintetis 3 baris), seed demo, format yang tidak dikenal, dan skema kolom.
- **`test_app.py`.** Menjalankan app tanpa browser (`streamlit.testing`) untuk data dummy, seed demo, ekspor aplikasi (lewat `DASBOR_CSV`), filter yang mengubah KPI, filter kosong, unggahan yang belum dipilih, dan CSV yang salah.

## Integrasi ke aplikasi web (belum, perlu tim fullstack)
Dasbor ini berdiri sendiri, karena project plan menempatkan "dashboard bisnis interaktif" di luar scope aplikasi, dan admin sudah punya ringkasan FR-10. Ada dua opsi integrasi:
1. **Tautan dari halaman admin** ke dasbor yang di-deploy, misalnya di Streamlit Community Cloud atau container di Render. Owner mengunggah ekspor CSV dari admin, sehingga **tidak perlu akses database**.
2. **Container yang membaca ekspor otomatis:** job berkala memanggil `GET /admin/export/bookings.csv` (role owner) lalu menjalankan dasbor dengan `DASBOR_CSV`. Opsi ini butuh token admin dan penyimpanan rahasia yang aman.

Opsi 1 lebih sederhana dan aman untuk capstone.
