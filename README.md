# Dataset The Nail Palace: Data Siap-Pakai Aplikasi

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://datasciencs-nail-art.streamlit.app/)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/1LBMyXE6k9P2EoofLWoeHNRuKzu78CZEr)

🔗 **Demo dasbor (live):** https://datasciencs-nail-art.streamlit.app/

📓 **Notebook analisis (Google Colab):** https://colab.research.google.com/drive/1LBMyXE6k9P2EoofLWoeHNRuKzu78CZEr

> **Sumber data:** data reservasi disusun tim berdasarkan flow bisnis The Nail Palace dan **disetujui langsung oleh owner**. Studio dijalankan sendiri oleh owner, sehingga pencatatan data belum menjadi kebutuhan; data inilah yang dipakai sebagai acuan. Katalog layanan, harga, dan jam operasional adalah fakta usaha. Detail ada di [Sumber & keterbatasan data](#sumber--keterbatasan-data).

Pipeline untuk mengubah `dataset baru.xlsx` (versi rapi v2, Capstone Asah 2026 tim A26-CS032) menjadi **CSV + JSON** yang bersih dan konsisten. Hasilnya siap diimpor ke aplikasi web reservasi (katalog layanan, slot, jadwal, status reservasi) dan dipakai untuk analisis Data Science.

File sumber **tidak diubah**. Semua hasil ada di folder `output/` dan bisa dibuat ulang kapan saja.

Dokumen terkait:
- [docs/01_masalah_dan_pertanyaan.md](docs/01_masalah_dan_pertanyaan.md): masalah UMKM, peran data, dan pertanyaan bisnis.
- [docs/02_temuan_rekomendasi.md](docs/02_temuan_rekomendasi.md): temuan dan rekomendasi untuk tim dan owner.
- [notebooks/analisis_reservasi.ipynb](notebooks/analisis_reservasi.ipynb): analisis P1–P7 (lokal & Google Colab). **[Buka di Colab](https://colab.research.google.com/drive/1LBMyXE6k9P2EoofLWoeHNRuKzu78CZEr)**.
- [dashboard/](dashboard/README.md): dasbor Streamlit (KPI, filter, unggah CSV ekspor aplikasi). **[Buka demo live](https://datasciencs-nail-art.streamlit.app/)**.
- [output/dataset_pertanyaan/](output/dataset_pertanyaan/README.md): dataset pertanyaan berlabel (sintetis) untuk model klasifikasi asisten.
- [docs/03_model_prediksi.md](docs/03_model_prediksi.md) dan [notebooks/model_prediksi.ipynb](notebooks/model_prediksi.ipynb): model prediksi untuk fitur aplikasi (klasifikasi risiko, regresi durasi, forecast kepadatan). Serah-terima: [output/model/](output/model/README.md).
- [PLAN_SIDE_QUEST.md](PLAN_SIDE_QUEST.md): rencana side quest.
- [PLAN_MAIN_QUEST.md](PLAN_MAIN_QUEST.md): rencana Main Quest Data Science.
- [checklist_data_science.md](checklist_data_science.md): progres checklist.

## Kolaborator

- [@icans007](https://github.com/icans007)
- [@syfworkspace-lgtm](https://github.com/syfworkspace-lgtm)

## Sumber & keterbatasan data

| Bagian | Jenis | Sumber |
|---|---|---|
| `layanan`, `jam_operasional`, `hari_libur` | **Fakta usaha** | Dikonfirmasi pemilik (PIC); hari libur nasional sebagian masih berstatus `perkiraan` |
| `booking`, `pengeluaran` | **Dummy** | Disusun tim, lalu ditinjau dan disetujui owner |

- **Kenapa dummy:** studio dijalankan sendiri oleh owner, sehingga pencatatan reservasi dan transaksi belum pernah dilakukan secara rapi. Data asli tidak tersedia.
- **Cara pembuatan:**
  - Pola dibuat mengikuti karakteristik studio dari hasil interview (9 Okt 2026): kanal WhatsApp/Instagram/walk-in, Sabtu paling ramai, layanan, harga, jam buka, dan istirahat Jumat.
  - Masalah pencatatan manual yang disebut owner sengaja dimasukkan: jadwal bentrok, input dobel, tanggal tertukar, harga dan metode bayar kosong, serta no-show.
  - Hasilnya ditinjau dan disetujui owner.
- **Privasi:** tidak ada nama, nomor HP, atau isi chat. `customer_id` berupa pseudonim.
- **Keterbatasan:**
  - Angka hasil analisis menggambarkan pola reservasi studio yang disetujui owner. Dampak aplikasi diukur nanti dari data reservasi aplikasi (ekspor FR-15).
  - Data hanya mencakup satu nail artist, periode Mar–Okt 2026, dan belum memuat satu musim Idulfitri penuh.
- **Pemakaian yang tepat:** masukan desain aplikasi (aturan slot, durasi, status, skenario uji), data demo, dan template analisis yang nanti bisa dijalankan ulang dengan data reservasi asli dari aplikasi.
- **`koreksi_owner.csv`:** untuk data dummy, konfirmasi baris per baris **tidak diperlukan**. File ini disiapkan sebagai mekanisme koreksi saat data asli dari aplikasi mulai masuk.

## Cara menjalankan

Pipeline data hanya butuh **Python 3.9+**, tanpa library tambahan (tidak perlu pandas atau openpyxl).

Notebook analisis butuh environment terpisah:
```bash
sudo apt install python3-venv python3-pip     # sekali saja, di WSL/Ubuntu
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

```bash
python3 scripts/clean.py                   # baca xlsx (+ koreksi_owner.csv) → tulis output/
python3 scripts/validate.py                # 35 cek kualitas; exit code 1 bila ada yang gagal
python3 scripts/buat_koreksi_template.py   # perbarui daftar isian owner (isian lama tidak ditimpa)
python3 scripts/buat_seed_backend.py       # seed layanan/jam/libur untuk backend → output/seed_backend/
python3 scripts/validate_seed_backend.py   # 24 cek terhadap constraint Prisma/OpenAPI backend
```

### Notebook analisis (P1–P7)
[`notebooks/analisis_reservasi.ipynb`](notebooks/analisis_reservasi.ipynb) menjawab pertanyaan bisnis di `docs/01_masalah_dan_pertanyaan.md`. Notebook juga bisa dibuka langsung di Google Colab:

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/1LBMyXE6k9P2EoofLWoeHNRuKzu78CZEr)

Hasilnya:
- grafik di `reports/figures/`;
- file untuk tim di `output/analisis/`:

| File | Untuk | Isi |
|---|---|---|
| `validasi_parameter_slot.json` | Backend | Bukti data untuk `SLOT_STEP_MINUTES`, `BOOKING_BUFFER_MINUTES`, `MAX_ADVANCE_DAYS`, jam operasional + kesimpulan |
| `durasi_layanan.csv` | Backend / owner | Durasi katalog vs riil per layanan + usulan (S05 90 → 105 menit) |
| `kepadatan_hari_jam.csv` | Frontend / demo | Jumlah booking per hari × jam mulai |
| `skenario_uji_bentrok.csv` | Pengujian | 15 kasus bentrok nyata (dobel, tumpang tindih, jeda < 15) → harus `409` |
| `baseline_metrik.json` | Seluruh tim | `no_show_rate`, `online_booking_ratio`, dan lainnya, dengan definisi dashboard FR-10 |

**Menjalankan notebook di lokal:**
```bash
.venv/bin/jupyter lab notebooks/analisis_reservasi.ipynb
# atau eksekusi tanpa UI:
cd notebooks && ../.venv/bin/jupyter nbconvert --to notebook --execute --inplace analisis_reservasi.ipynb
```

**Menjalankan notebook di Google Colab:**

Notebook yang sudah diunggah dan siap dibuka: **[analisis_reservasi di Colab](https://colab.research.google.com/drive/1LBMyXE6k9P2EoofLWoeHNRuKzu78CZEr)**

Langkah:
1. Buat paketnya dengan `python3 scripts/buat_paket_colab.py`. Hasilnya `colab_bundle.zip` (±0,5 MB), berisi data, notebook, dan `xlsx_reader.py`.
2. Buka notebook lewat link di atas. Atau, kalau ingin versi dari repo: Colab → *File › Upload notebook* → pilih `notebooks/analisis_reservasi.ipynb`.
3. Jalankan sel persiapan lalu unggah `colab_bundle.zip`. Atau simpan zip di Google Drive (`MyDrive/nail-art/`) dan set `PAKAI_DRIVE = True`.
4. *Runtime › Run all*. Sel terakhir mengunduh hasil analisis sebagai zip.

Colab sudah menyediakan pandas, numpy, matplotlib, dan seaborn, jadi tidak perlu instalasi tambahan.

**Mengubah notebook:** sumbernya `notebooks/_build_notebook.py`. Edit file itu, lalu jalankan `.venv/bin/python notebooks/_build_notebook.py` dan eksekusi ulang notebook. Teks jawaban (`ANS`) perlu diperbarui manual bila datanya berubah. Setelah itu, unggah ulang notebook ke Colab agar versi di Colab sama dengan versi di repo.

### Model prediksi (data reservasi)
```bash
.venv/bin/python scripts/model_prediksi.py     # latih + evaluasi 3 model → output/model/
.venv/bin/pytest tests                         # anti-leakage & konsistensi ekspor JSON
.venv/bin/python notebooks/_build_notebook_model.py   # bangun ulang notebook model
```
| File | Untuk | Isi |
|---|---|---|
| `risiko_reservasi_model.json` | Backend admin | Koefisien LogReg + ambang badge + `siap_produksi` |
| `durasi_rekomendasi.json` | Backend / owner | Usulan durasi per layanan (S05 → 105 menit) |
| `prakiraan_kepadatan.json` | Frontend kalender | Prakiraan reservasi harian s.d. akhir bulan ke-3 dari hari ini + tingkat ramai/normal/sepi |
| `metrik_model.json` | Seluruh tim | Hasil evaluasi semua model vs baseline |

### Seed untuk backend aplikasi
`output/seed_backend/` berisi `services`, `jam_operasional`, dan `blocked_slots` (CSV + JSON) dengan format model Prisma `Service`, `BusinessHour`, dan `BlockedSlot` di `backend-nail-art-app`. Pemetaan kolom, keputusan harga, dan contoh `seed.ts` ada di [output/seed_backend/README.md](output/seed_backend/README.md).

### Dataset pertanyaan untuk model AI (sintetis)
`output/dataset_pertanyaan/` berisi 1.211 pertanyaan customer **sintetis** dengan 11 label v1.0 (baseline sesuai project plan; tim AI dapat menyesuaikan), dibagi train/val/test **per kelompok parafrasa** (anti-leakage), dengan test dikunci checksum. Folder ini juga memuat kamus data, `fakta_usaha.json` (fakta yang boleh disampaikan asisten), dan sampel review label (Cohen's kappa).
```bash
python3 scripts/buat_dataset_pertanyaan.py && python3 scripts/validate_dataset_pertanyaan.py
```
Detail: [output/dataset_pertanyaan/README.md](output/dataset_pertanyaan/README.md).

### Dasbor Streamlit
Demo online: https://datasciencs-nail-art.streamlit.app/

```bash
.venv/bin/streamlit run dashboard/app.py      # data dummy / seed demo / unggah ekspor aplikasi
.venv/bin/pytest -q dashboard/tests
```
Detail: [dashboard/README.md](dashboard/README.md).

### Seed reservasi demo
`output/seed_demo/` berisi reservasi dan riwayat status (model `Booking` dan `BookingStatusHistory`) untuk `SEED_DEMO_BOOKINGS=true`. Isinya **data demo** dengan nama dan nomor HP fiktif, mencakup riwayat Mar 2026 sampai jadwal beberapa minggu ke depan. Slot kosong dan satu slot skenario sudah disiapkan untuk demo 14–16 Des. Jalankan ulang di hari seeding:
```bash
python3 scripts/buat_seed_demo.py --hari-ini YYYY-MM-DD && python3 scripts/validate_seed_demo.py
```
Detail lengkap: [output/seed_demo/README.md](output/seed_demo/README.md).

## Koreksi dari owner (`koreksi_owner.csv`)

File ini berisi semua nilai yang belum pasti (saat ini 190 baris). Owner cukup mengisi kolom **`nilai_baru`**, lalu jalankan ulang `clean.py`. File xlsx sumber tidak perlu disentuh.

| Kolom | Isi |
|---|---|
| `prioritas` | `1_tinggi` (19 baris: duplikat, harga Rp0, layanan kosong, tanggal tidak logis, P020), `2_sedang` (tanggal hasil saran, harga estimasi), `3_rendah` (harga di luar katalog, metode bayar, kategori tebakan) |
| `tabel`, `id`, `kolom` | data yang dimaksud, **jangan diubah** |
| `nilai_saat_ini`, `alasan_dicek` | informasi saja |
| `nilai_baru` | kosong = belum dicek (diabaikan) · `OK` = nilai saat ini sudah benar · nilai lain = ganti dengan nilai itu |
| `catatan_owner` | bebas; ikut tercatat di `log/perubahan.csv` |

Format `nilai_baru` yang diterima:
- **Tanggal**: `2026-07-06` atau `06/07/2026` (hari/bulan/tahun).
- **Angka**: `130000`, `130.000`, `130rb`, `1,5jt`.
- **Jam**: `14:30`.
- **service_id**: `S01`–`S15`.
- **Enum**: misalnya `qris`, `tunai`, `bahan`.

Ada dua kolom khusus. `_hapus` diisi `ya` untuk membuang baris (berlaku untuk booking maupun pengeluaran). `_bukan_duplikat` diisi `ya` untuk mengembalikan booking yang tadinya dihapus sebagai duplikat.

Baris yang dikoreksi akan mendapat status `dikonfirmasi_owner` pada `status_tanggal`, `status_tanggal_catat` atau `status_harga`, serta flag `dikoreksi_owner`. Turunan nilainya ikut dihitung ulang: hari, bulan, jeda, jam selesai, pendapatan dan nama layanan. Flag yang sudah tidak relevan dibuang.

Kalau ada isian yang salah (ID tidak ada, tanggal atau angka tidak valid), `clean.py` berhenti, menyebut nomor barisnya, dan **tidak menulis output apa pun**.

File boleh dibuka dan disimpan dari Excel, baik dengan pemisah `,` maupun `;`. Tutup file di Excel sebelum menjalankan skrip.

## Struktur folder

```
├── dataset baru.xlsx        # sumber (v2, dummy disetujui owner), tidak diubah
├── PLAN.md, PLAN_MAIN_QUEST.md   # rencana kerja + status pelaksanaan
├── checklist_data_science.md     # progres checklist capstone
├── koreksi_owner.csv        # isian koreksi (untuk data asli nanti)
├── requirements.txt         # environment notebook (.venv)
├── docs/
│   ├── 01_masalah_dan_pertanyaan.md   # masalah UMKM, peran data, P1–P7
│   └── 02_temuan_rekomendasi.md       # temuan & rekomendasi untuk tim dan owner
├── dashboard/                # dasbor Streamlit (app.py, data.py, tests/)
├── notebooks/
│   ├── analisis_reservasi.ipynb  # analisis P1–P7 (lokal & Google Colab)
│   └── _build_notebook.py        # sumber notebook
├── reports/figures/         # grafik hasil notebook (PNG)
├── scripts/
│   ├── xlsx_reader.py       # pembaca .xlsx berbasis stdlib
│   ├── clean.py             # transformasi + ekspor
│   ├── koreksi.py           # penerapan koreksi_owner.csv
│   ├── buat_koreksi_template.py  # buat/perbarui koreksi_owner.csv
│   ├── validate.py          # validasi output
│   ├── buat_seed_backend.py, validate_seed_backend.py  # seed untuk backend aplikasi
│   ├── buat_seed_demo.py, validate_seed_demo.py        # seed reservasi demo
│   ├── label_pertanyaan.py, buat_dataset_pertanyaan.py, validate_dataset_pertanyaan.py  # dataset AI
│   └── buat_paket_colab.py  # zip data + notebook untuk Google Colab
└── output/
    ├── csv/                 # 1 file per tabel (UTF-8, header snake_case)
    ├── json/                # tabel yang sama + ringkasan.json
    ├── seed_backend/        # services / jam_operasional / blocked_slots untuk Prisma seed
    ├── seed_demo/           # reservasi + riwayat status DEMO (nama/HP fiktif)
    ├── analisis/            # hasil notebook untuk tim
    ├── dataset_pertanyaan/  # pertanyaan berlabel SINTETIS untuk model klasifikasi asisten
    └── log/
        ├── booking_dihapus.csv    # booking yang dibuang (duplikat / koreksi owner)
        └── perubahan.csv          # setiap nilai yang diubah: lama → baru + alasan
```

## Konvensi format

| Hal | Format |
|---|---|
| Tanggal | ISO `YYYY-MM-DD` |
| Bulan | `YYYY-MM` |
| Jam | `HH:MM` (24 jam) |
| Uang | integer Rupiah, tanpa desimal |
| Kosong | `null` di JSON, sel kosong di CSV |
| Boolean | `true`/`false` |
| Enum | snake_case huruf kecil |
| Daftar flag | array di JSON, dipisah `;` di CSV, juga tersedia sebagai tabel `booking_flag` |

## Kamus data

### `layanan` (15 baris): katalog
| Kolom | Tipe | Keterangan |
|---|---|---|
| `service_id` | string, PK | `S01`–`S15` |
| `nama_layanan` | string | |
| `kategori` | enum | `manicure`, `pedicure`, `paket`, `gel_polish`, `nail_art`, `extension`, `tambahan` |
| `harga_min` | int | harga standar |
| `harga_maks` | int | sama dengan `harga_min` bila harga tetap |
| `harga_tetap` | bool | `true` bila tidak ada rentang harga |
| `durasi_menit` | int | |
| `aktif` | bool | |
| `catatan` | string/null | |

### `jam_operasional` (7 baris)
`hari` (Senin–Minggu), `buka` (bool), `jam_buka`, `jam_tutup`, `istirahat_mulai`, `istirahat_selesai` (HH:MM/null), `menit_efektif` (int, dasar kapasitas slot), `keterangan`.

### `hari_libur` (10 baris)
`tanggal`, `hari`, `alasan`, `jenis` (`libur_nasional` / `pribadi`), `status_tanggal` (`pasti` / `perkiraan`).

### `booking` (292 baris)
| Kolom | Tipe | Keterangan |
|---|---|---|
| `booking_id` | string, PK | `BK-xxxx` |
| `customer_id` | string/null | pseudonim; `null` = tidak teridentifikasi (8 baris) |
| `tanggal_catat` | date | kapan booking dibuat (final) |
| `tanggal_layanan` | date | kapan layanan dilakukan (final) |
| `hari`, `bulan` | string | dihitung dari `tanggal_layanan` |
| `jeda_hari` | int | `tanggal_layanan − tanggal_catat` |
| `jam_mulai`, `jam_selesai` | HH:MM | `jam_selesai` null bila durasi tidak diketahui |
| `service_id` | FK → layanan / null | null = layanan tidak diketahui (6 baris) |
| `nama_layanan`, `kategori_layanan` | string/null | dari katalog |
| `durasi_menit` | int/null | |
| `harga` | int/null | harga final (lihat `status_harga`) |
| `status_harga` | enum | `asli`, `estimasi_katalog_kosong`, `estimasi_katalog_anomali`, `kosong_layanan_tidak_diketahui`, `dikonfirmasi_owner` |
| `kanal` | enum | `whatsapp`, `instagram`, `walk_in` |
| `pembayaran` | enum/null | `transfer`, `qris`, `tunai`, `belum_tercatat`; null untuk status selain selesai |
| `status` | enum | `selesai`, `batal`, `tidak_hadir`, `dijadwalkan_ulang` |
| `rating` | int/null | 1–5, hanya untuk booking selesai |
| `catatan` | string/null | teks bebas pelanggan/admin |
| `pendapatan` | int | `harga` bila selesai, selain itu 0 |
| `status_tanggal` | enum | sumber `tanggal_layanan`: `asli`, `saran_v2`, `saran_otomatis`, `perlu_dicek`, `dikonfirmasi_owner` |
| `status_tanggal_catat` | enum | sumber `tanggal_catat`: `asli`, `saran_v2`, `saran_otomatis`, `dikonfirmasi_owner` |
| `flags` | list | flag kualitas data (lihat di bawah) |

### `booking_flag` (format panjang)
`booking_id`, `flag`: satu baris per flag, memudahkan filter atau join di database.

### `pengeluaran` (37 baris)
`pengeluaran_id`, `tanggal`, `bulan`, `keterangan`, `kategori` (`bahan`, `sewa`, `utilitas`, `iklan`, `alat`, `transport`, `pelatihan`, `belum_dikategorikan`), `jumlah`, `metode_bayar` (`transfer`/`qris`/`tunai`), `status_tanggal`, `flags`.

### `ringkasan.json`
Angka utama, perbandingan dengan v2, kualitas data, serta rekap per hari, jam mulai, kanal, layanan, bulan (pendapatan, pengeluaran, laba kotor) dan pengeluaran per kategori. Semuanya dihitung ulang dari data bersih.

### Flag penting
| Flag | Arti |
|---|---|
| `tanggal_saran_v2` | tanggal memakai kolom `*_saran` dari v2 |
| `tanggal_saran_otomatis` | tanggal diperbaiki skrip ini dengan menukar hari↔bulan |
| `tanggal_perlu_dicek` | tanggal tidak logis dan tidak bisa diperbaiki otomatis |
| `harga_kosong`, `harga_skala_mencurigakan_*` | harga asli kosong/anomali, diganti harga katalog |
| `harga_di_atas_katalog`, `harga_di_bawah_katalog` | harga asli di luar rentang katalog, **tidak** diubah |
| `harga_nol` | booking selesai dengan harga Rp0 |
| `jadwal_bentrok` | jam tumpang tindih dengan booking lain di hari yang sama |
| `selesai_lewat_jam_tutup`, `melewati_jam_istirahat`, `booking_hari_tutup` | di luar jam operasional |
| `pembayaran_kosong_status_selesai` | selesai tapi metode bayar tidak tercatat |
| `customer_id_kosong`, `customer_id_dari_nama_perlu_cek` | identitas pelanggan tidak pasti |

Flag lain berasal dari v2 dan menjelaskan kondisi data aslinya.

## Aturan pembersihan

1. **Format**: tanggal dan jam serial Excel diubah ke ISO; angka ke integer; enum ke snake_case; sheet `README` dan `ringkasan` tidak diekspor.
2. **Tanggal layanan**: baris v2 berstatus *Perlu dicek* dicoba dengan menukar hari↔bulan. Hasilnya diterima bila jatuh di Mar–Okt 2026, di hari buka, bukan hari libur, tidak sebelum tanggal catat, dan paling dekat dengan tanggal catat booking di sekitarnya (booking_id kurang lebih urut waktu).
3. **Tanggal catat**: memakai `tanggal_catat_saran` v2 bila ada. Bila tidak ada, tanggal ditukar hari↔bulan kalau (a) tanggal catat jatuh setelah tanggal layanan, atau (b) jeda lebih dari 60 hari padahal hasil tukarnya hanya berselisih ≤14 hari dari booking di sekitarnya.
4. **Duplikat**: baris dengan `customer_id`, tanggal layanan, jam mulai dan layanan yang sama dianggap duplikat. Yang disimpan hanya `booking_id` terkecil. Langkah ini dijalankan setelah tanggal diperbaiki.
5. **Harga**: `harga_final` v2 dipertahankan (estimasi katalog untuk yang kosong/anomali). Harga di luar katalog dan harga 0 hanya ditandai.
6. **Flag jadwal dan tanggal** dihitung ulang dari data final (bentrok, jam operasional, hari libur, periode).
7. **Pengeluaran**: tanggal yang tidak urut dengan ID tetangga ditukar hari↔bulan bila hasilnya urut (P018: 2026-09-07 → 2026-07-09).

Semua perubahan nilai tercatat di `output/log/perubahan.csv`.

## Sebelum vs sesudah

| Indikator | v2 (xlsx) | Bersih |
|---|---|---|
| Total booking | 300 | **292** (8 duplikat dihapus) |
| Booking selesai | 258 | 252 |
| Pendapatan booking selesai | Rp41.800.000 | **Rp40.905.000** |
| Rata-rata per booking selesai | Rp162.016 | Rp162.321 |
| Tanggal "perlu dicek" | 9 | **2** |
| Jadwal bentrok | 15 | 4 |
| Total pengeluaran | Rp19.000.130 | Rp19.000.130 |

Duplikat yang dihapus: BK-0016, BK-0064, BK-0097, BK-0153, BK-0180, BK-0185, BK-0256, BK-0269.

## Perlu dikonfirmasi ke owner

Semua poin di bawah sudah masuk ke `koreksi_owner.csv`, kecuali jadwal bentrok karena bergantung pada jumlah nail artist.

- **Tanggal hasil saran**: 13 tanggal layanan dari saran v2 dan 4 dari tukar otomatis, ditambah tanggal catat hasil saran (`status_tanggal*` ≠ `asli`).
- **BK-0141 dan BK-0279**: tanggalnya tetap tidak logis (BK-0141 jatuh di hari Minggu saat studio tutup).
- **Duplikat**: terutama BK-0063/0064 dan BK-0179/0180, yang baru menjadi kembar setelah tang
