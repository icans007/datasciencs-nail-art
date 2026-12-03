# Plan: Side Quest Data Science (The Nail Palace)

> Dibuat 21 Nov 2026. Main Quest sudah 7/7 (lihat `PLAN_MAIN_QUEST.md`).
> Cakupan yang dipilih user: **A. Dataset pertanyaan untuk model AI** dan **B. Dasbor Streamlit**. Model baseline tidak dikerjakan, karena itu ranah tim AI (Naufal, Bima).

## Context
- Project plan menempatkan "Dataset pertanyaan dan analisis data" (dataset berversi, kamus data, label review) sebagai tanggung jawab DS (Ichsan, Ashyfa). Datanya untuk model klasifikasi asisten: **TF-IDF + Logistic Regression vs LinearSVC**, metrik utama Macro F1, TF-IDF di-*fit* hanya pada data latih, dan test set dikunci.
- **Belum ada kontrak asisten** di repo backend maupun frontend, dan label belum disepakati. DS **mengusulkan** label dari hasil interview (pertanyaan berulang soal harga, jam, lokasi, desain). Label disimpan di satu file konfigurasi supaya mudah diubah setelah disepakati.
- **Dataset pertanyaan wajib sintetis.** Data chat asli tidak boleh dipakai karena privasi. Sesuai project plan, data ini harus disebut **dataset demo, bukan frekuensi pertanyaan nyata**.
- Dasbor adalah side quest yang berdiri sendiri. Project plan menyebut "dashboard bisnis interaktif" di luar scope *aplikasi*, sedangkan backend sudah punya ringkasan admin (FR-10). Dasbor DS dipakai untuk analisis tim dan owner, dan bisa membaca ekspor aplikasi (FR-15).

## A. Dataset pertanyaan berlabel → `output/dataset_pertanyaan/`

**A1. Label usulan** (`scripts/label_pertanyaan.py`). Setiap label punya definisi, batas dengan label lain, dan contoh positif/negatif.

| Label | Contoh |
|---|---|
| `harga` | "berapa harga gel polish?" |
| `layanan_desain` | "ada nail art karakter?", "bisa extension?" |
| `durasi` | "berapa lama ngerjain extension?" |
| `jam_operasional` | "minggu buka?", "jam berapa tutup?" |
| `lokasi` | "alamatnya di mana?" |
| `cara_reservasi` | "gimana cara booking?", "sabtu masih ada slot?" (asisten **tidak** memastikan slot, tapi mengarahkan ke halaman reservasi) |
| `cek_ubah_batal` | "mau batalin booking", "cek status pesanan" |
| `pembayaran` | "bisa QRIS?", "perlu DP?" |
| `perawatan_keluhan` | "kuku saya lepas", "garansi?" |
| `sapaan` | "halo kak", "makasih" |
| `di_luar_konteks` (dulu `lainnya`) | di luar konteks / ambigu → diarahkan ke kontak (sesuai project plan) |

**A2. Generator** (`scripts/buat_dataset_pertanyaan.py`, stdlib, seed tetap):
- **Kalimat dasar:** ±15–25 per label, ditulis tim DS (`sumber = manual`).
- **Template berslot:** nama layanan diambil dari katalog **dan dari variasi penulisan nyata di data dummy** (`layanan_asli`: "gel polos", "art full set", "catEye", …), plus hari, jam, dan metode bayar.
- **Variasi gaya chat:** sapaan dan partikel (kak/min/ya/dong), singkatan (brp, gmn, bs, ga), salah ketik ringan, huruf besar/kecil, tanda baca.
- **Kelompok parafrasa:** setiap varian dari kalimat dasar yang sama memakai `group_id` yang sama, dan menjadi unit split.
- Target ±1.100–1.400 baris, seimbang antar label.

**A3. Split anti-leakage:**
- 70/15/15 (`train`/`val`/`test`) **per `group_id`**, distratifikasi per label.
- Duplikat persis setelah normalisasi dibuang.
- Pengecekan:
  - tidak ada `group_id` maupun teks ternormalisasi yang muncul di dua split;
  - near-duplicate antar split (Jaccard 3-gram karakter ≥ 0,9) dilaporkan dan dipindahkan ke split yang sama.
- Test set **dikunci** dengan checksum SHA-256 di `meta.json`.

**A4. Kelengkapan:**
- `README.md`: kamus data, cara membuat, label sintetis, keterbatasan, dan cara pakai untuk tim AI, termasuk "fit TF-IDF di train saja".
- `label.json`: definisi label.
- `fakta_usaha.json`: fakta per label yang **boleh** disampaikan asisten (dari `seed_backend` dan interview). Bagian yang belum diketahui, mis. alamat lengkap, ditandai `PERLU_DIISI_OWNER`.
- `review_sampel.csv`: sampel stratifikasi ±10% untuk **review label oleh anggota kedua** (kolom `label_review`, `catatan`). Script menghitung tingkat kesepakatan setelah diisi.
- `scripts/validate_dataset_pertanyaan.py`: skema, label valid, keseimbangan, leakage, checksum test, dan tidak ada data pribadi (pola no HP, email).

## B. Dasbor Streamlit → `dashboard/`
- **Struktur:**
  - `dashboard/app.py`: halaman utama;
  - `dashboard/data.py`: memuat data (CSV dummy hasil pipeline **atau** ekspor aplikasi FR-15, dikenali dari nama kolom) dan menghitung metrik dengan definisi FR-10.
- **Fitur:**
  - Banner **DATA DUMMY** saat memakai data dummy.
  - Unggah CSV untuk memperbarui data (*side quest: pembaruan data lewat unggahan file*).
  - Filter dalam satu baris: rentang tanggal, status, kanal/sumber, kategori layanan.
  - KPI: total reservasi, selesai, `no_show_rate`, tingkat batal, rasio online, pendapatan selesai, rata-rata per minggu.
  - Grafik Altair dengan tooltip: tren mingguan, heatmap hari×jam, layanan teratas, status per kanal, lead time.
  - Tabel data dan unduh CSV hasil filter.
- **Integrasi ke aplikasi web:** belum (perlu tim fullstack). Disiapkan cara menjalankan dan deploy (Streamlit Community Cloud / container), plus usulan tautan dari halaman admin.
- **Uji:**
  - `streamlit.testing.v1.AppTest` menjalankan app tanpa browser, untuk sumber dummy dan sumber ekspor aplikasi (contoh sintetis);
  - unit test loader dan metrik (pytest), memastikan angkanya sama dengan `ringkasan.json`.

## Verifikasi
1. `python3 scripts/buat_dataset_pertanyaan.py && python3 scripts/validate_dataset_pertanyaan.py` → semua cek lulus.
2. `.venv/bin/pytest dashboard/tests` → lulus. Lalu `.venv/bin/streamlit run dashboard/app.py`, buka di browser, dan ambil screenshot.
3. Validator lama tetap lulus (36/36, 24/24, 27/27).
4. README, checklist, dan memori diperbarui.

## Urutan
A1 → A2 → A3 → A4 → B → dokumentasi + checklist.

---

## Status pelaksanaan (21 Nov 2026)
- **A selesai.** 1.211 pertanyaan, 11 label, split 875/172/164; `validate_dataset_pertanyaan.py` lulus 25/25.
  - Penyesuaian: kalimat dasar `sapaan`/`lainnya` ditambah karena variasi ringan menghasilkan baris unik yang lebih sedikit (validator keseimbangan sempat gagal).
  - Cek kewajaran 1-NN trigram: akurasi 38%, artinya tidak ada kebocoran permukaan.
  - Tertunda: kesepakatan label dengan tim AI, dan review label oleh anggota kedua.
- **B selesai.** `dashboard/` dengan 12 tes lulus, dan server Streamlit dicek jalan (health `ok`).
  - Penyesuaian: grafik memakai `st.vega_lite_chart` (spec langsung), karena Altair 5.5 gagal di Python 3.14.
  - Ditambah `DASBOR_CSV` untuk deploy dan tes ekspor aplikasi.
  - **Screenshot browser belum bisa diambil**, karena Chromium headless butuh library sistem (`libnspr4`, perlu sudo). Tampilan perlu dicek manual.
  - Integrasi ke aplikasi web belum dilakukan (perlu tim fullstack).

- **Update 21 Nov 2026:** label dikunci sebagai **v1.0 baseline sesuai project plan**, atas permintaan user. `lainnya` diganti `di_luar_konteks`; ditambah `aksi_asisten`, `fakta`, `asal`, dan `RIWAYAT_VERSI`. Validator lulus 28/28. `review_sampel.csv` dibuat ulang. Tim AI dapat menyesuaikan.
