# Plan: Membersihkan `dataset baru.xlsx` jadi data siap-pakai aplikasi Nail Art

## Context
`dataset baru.xlsx` (The Nail Palace, v2) sudah rapi untuk analisis, tetapi belum siap diimpor aplikasi:
- 7 pasangan booking duplikat (5 sudah ditandai, 2 baru: BK-0063/64, BK-0179/80) masih ikut dihitung → pendapatan kelebihan ±Rp670 rb.
- 9 booking `Perlu dicek` tanpa tanggal final; tidak ada `tanggal_catat_final` padahal `tanggal_catat_saran` ada; P018 kemungkinan tanggal tertukar (09-07 ↔ 07-09).
- Tanggal/jam masih serial Excel, `flag_kualitas` berupa teks koma, enum tidak konsisten, sheet non-data (README, ringkasan) tercampur.

Keputusan user:
- Output: **CSV + JSON** per tabel.
- Duplikat: **hapus baris kedua** (simpan booking_id terkecil), catat yang dihapus.
- Tanggal tidak logis: **isi dengan hasil tukar hari↔bulan bila logis**, ditandai sebagai saran otomatis.

Lingkungan: Python 3 tanpa pandas/openpyxl/pip → semua skrip **pakai stdlib saja** (zipfile + xml.etree, csv, json, datetime). Pembaca xlsx stdlib sudah terbukti jalan di sesi ini.

## Struktur proyek yang akan dibuat
```
datasciencs-nail-art/
├── dataset baru.xlsx          # sumber, TIDAK diubah
├── PLAN.md                    # salinan plan ini (langkah 0)
├── scripts/
│   ├── xlsx_reader.py         # baca .xlsx → list[dict] per sheet (stdlib)
│   ├── clean.py               # transformasi + ekspor
│   └── validate.py            # cek kualitas output (assert)
├── output/
│   ├── csv/   layanan.csv, jam_operasional.csv, hari_libur.csv,
│   │          booking.csv, booking_flag.csv, pengeluaran.csv
│   ├── json/  file yang sama dalam .json + ringkasan.json
│   └── log/   duplikat_dihapus.csv, perubahan.csv (before/after per sel)
└── README.md                  # ditulis TERAKHIR
```

## Langkah kerja

### 0. Salin plan
Salin isi plan ini ke `PLAN.md` di root proyek.

### 1. `scripts/xlsx_reader.py`
- `read_workbook(path) -> dict[sheet_name, list[dict]]`: shared strings, inlineStr, nilai cache rumus, header baris 1.
- Helper `excel_date(serial) -> date` (epoch 1899-12-30) dan `excel_time(frac) -> "HH:MM"`.

### 2. `scripts/clean.py` — urutan transformasi
1. **Baca** sheet `layanan`, `jam_operasional`, `hari_libur`, `booking`, `pengeluaran` (lewati README & ringkasan).
2. **Konversi format**: tanggal → ISO `YYYY-MM-DD`, jam → `HH:MM`, bulan → `YYYY-MM`, angka → int (harga, durasi), rating → int/null, string kosong → null.
3. **Tanggal booking**
   - `tanggal_layanan_final`: jika `status_tanggal = Perlu dicek`, coba tukar hari↔bulan dari `tanggal_layanan`; terima jika hasil ada di Mar–Okt 2026, bukan Minggu, bukan hari libur, dan ≥ tanggal catat (final). Status → `saran_otomatis`. Jika tidak ada kandidat logis → tetap `perlu_dicek`.
   - Tambah `tanggal_catat_final`: pakai `tanggal_catat_saran` bila ada; jika tidak dan catat > layanan, coba tukar hari↔bulan dengan aturan yang sama; sisanya asli. Tambah `status_tanggal_catat`.
   - Hitung ulang `hari_final`, `bulan`, `jeda_hari` (catat → layanan).
4. **Duplikat**: kunci = (customer_id_final, tanggal_layanan_final, jam_mulai, service_id). Dalam tiap grup simpan booking_id terkecil, hapus sisanya → tulis ke `log/duplikat_dihapus.csv`. Diharapkan 7 baris terhapus (300 → 293). Jalankan **setelah** langkah 3 karena tanggal saran bisa memunculkan duplikat baru.
5. **Harga**: pertahankan `harga_final`/`status_harga` v2. Tambah flag `harga_nol` (BK-0040, BK-0174, BK-0257) dan `harga_luar_katalog` (di atas maks / di bawah min) sebagai info, tidak diubah.
6. **Jadwal**: hitung ulang `selesai_lewat_jam_tutup` & `booking_hari_minggu`/libur berdasarkan tanggal final + `jam_operasional` + `hari_libur`; `jadwal_bentrok` dihitung ulang setelah duplikat dihapus.
7. **Normalisasi enum** (snake_case): status (`selesai`, `batal`, `tidak_hadir`, `dijadwalkan_ulang`), kanal (`whatsapp`, `instagram`, `walk_in`), pembayaran (`transfer`, `qris`, `tunai`, `belum_tercatat`, null), status_harga, status_tanggal, hari tetap Bahasa Indonesia.
8. **Flag**: pecah `flag_kualitas` → tabel panjang `booking_flag(booking_id, flag)` + kolom JSON array `flags` di booking.json; hapus flag yang sudah tidak relevan (mis. `kemungkinan_duplikat` setelah dedup, tanggal yang sudah diperbaiki → diganti `tanggal_saran_otomatis`).
9. **Pengeluaran**: `tanggal_final` P018 → tukar hari↔bulan bila logis (urutan ID) → `saran_otomatis`; P020 (Rp130) tidak diubah, diberi flag `jumlah_mencurigakan`; enum metode_bayar & kategori snake_case.
10. **Kolom booking untuk aplikasi** (urutan final): `booking_id, customer_id, tanggal_catat, tanggal_layanan, hari, bulan, jam_mulai, jam_selesai, service_id, nama_layanan, kategori_layanan, durasi_menit, harga, status_harga, kanal, pembayaran, status, rating, catatan, pendapatan, status_tanggal, status_tanggal_catat, flags`. Kolom asli/sumber v2 (`layanan_asli`, `harga` asli, `*_saran`, dll.) tidak dibawa; nilai asli yang diubah tercatat di `log/perubahan.csv`.
11. **Ringkasan** (`json/ringkasan.json`): total booking, per status, pendapatan selesai, rata-rata, rating rata-rata, pelanggan unik, per bulan/hari/jam/kanal/layanan, pengeluaran per kategori, laba kotor per bulan — dihitung ulang dari data bersih.
12. **Ekspor** CSV (UTF-8, header snake_case) + JSON (array of objects, `ensure_ascii=False`, indent 2).

### 3. `scripts/validate.py`
Assert dan cetak laporan:
- `booking_id` unik, tidak ada grup duplikat tersisa, jumlah baris = 300 − baris dihapus.
- Semua tanggal ISO valid; tanggal final dalam Mar–Okt 2026 kecuali yang `perlu_dicek`; tanggal_catat_final ≤ tanggal_layanan_final (kecuali tercatat flag).
- Semua `service_id` di booking ada di layanan (atau null); enum hanya nilai yang diizinkan; rating 1–5/null.
- `pendapatan` hanya untuk status `selesai`; total pendapatan = ringkasan.
- CSV dan JSON per tabel punya jumlah baris dan nilai yang sama.

### 4. README.md (terakhir)
Isi: tujuan & sumber data, cara menjalankan (`python3 scripts/clean.py`, `python3 scripts/validate.py`), struktur folder, kamus data tiap tabel (kolom, tipe, contoh, arti enum), aturan pembersihan (ringkas dari langkah 2), daftar asumsi yang perlu dikonfirmasi owner (tanggal saran, harga estimasi/nol, P020, jadwal bentrok vs jumlah artist), dan angka ringkasan sebelum vs sesudah.

## Verifikasi
1. `python3 scripts/clean.py` → cetak ringkasan perubahan (baris dihapus, tanggal diperbaiki, dll.).
2. `python3 scripts/validate.py` → semua cek lulus.
3. Cek manual: BK-0016/0064/0097/0153/0180/0185/0256 hilang; BK-0040 punya tanggal saran (mis. 2026-05-12); P018 → 2026-07-09; pendapatan turun ±Rp670 rb dari 41,8 jt.
4. `python3 -c "import json;json.load(open('output/json/booking.json'))"` untuk memastikan JSON valid.

---

## Status pelaksanaan (2026-11-21)
- [x] Langkah 0–4 selesai; `validate.py` 35/35 cek lulus.
- Penyesuaian dari rencana:
  - Duplikat yang dihapus **8**, bukan 7. Setelah tanggalnya diperbaiki, BK-0269 ternyata salinan BK-0268 (tanggal catat dan layanannya sama-sama tertukar).
  - Ditambah aturan tanggal catat: jika jeda >60 hari dan hasil tukar hari↔bulan cocok dengan tetangga (±14 hari), tanggal hasil tukar yang dipakai. Berlaku untuk 4 baris: BK-0182, BK-0186, BK-0187, BK-0268.
  - BK-0040 tidak jadi berubah ke 05-12 lewat "saran" v2, tetapi lewat tukar otomatis 2026-12-05 → 2026-05-12 (hasilnya sama dengan perkiraan).
  - 2 booking tetap `perlu_dicek` (BK-0141, BK-0279) karena tidak ada kombinasi tanggal yang logis.
  - Pendapatan turun Rp895 rb (bukan ±Rp670 rb) karena duplikat BK-0269 (Rp225 rb) ikut terhapus.

## Tambahan: koreksi owner (2026-11-21)
- `koreksi_owner.csv` (190 baris, berprioritas) dibuat oleh `scripts/buat_koreksi_template.py`. Isian owner yang sudah ada tidak ditimpa.
- `scripts/koreksi.py` diterapkan oleh `clean.py` sebelum deduplikasi. Mendukung `OK`, nilai baru, `_hapus`, `_bukan_duplikat`; isian yang tidak valid menghentikan proses tanpa menulis output.
- Log `duplikat_dihapus.csv` diganti `booking_dihapus.csv` (ada kolom `alasan`).
- Diuji di salinan proyek: 7 jenis koreksi plus 1 hapus, validate 35/35 lulus, dan isian salah ditolak.
