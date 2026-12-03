# Plan: Main Quest Data Science (The Nail Palace)

> Revisi 21 Nov 2026. Konteksnya diambil dari `ringkasan_interview_dan_use_case_the_nail_palace.md` dan `rangkuman_project_plan_A26-CS032.md`.

## Context
- **Solusi tim:** MVP **website reservasi**. Isinya katalog layanan dan harga, pilihan slot kosong, pencegahan slot ganda, jadwal terpusat untuk pemilik dengan status dikonfirmasi/selesai/dibatalkan/tidak hadir, serta asisten informasi berbasis klasifikasi pertanyaan dan jawaban generatif.
- **Di luar scope aplikasi:** DP, pengingat otomatis, integrasi WA/IG, rekap keuangan, dasbor bisnis, banyak nail artist. Karena itu analisis **tidak** membahas laba atau pengeluaran.
- **Masalah prioritas** dari interview: reservasi manual lewat chat menyebabkan jadwal bentrok, pesan terlewat, no-show, dan pertanyaan berulang. Terjadi ±1–4 kali seminggu, terutama menjelang event.
- **Sifat & tujuan data:** `dataset baru.xlsx` adalah **data dummy yang disetujui owner**. Data asli tidak ada karena owner menjalankan studio sendiri dan belum mencatat data. **Tujuan tim:** data ini merepresentasikan flow bisnis nyata The Nail Palace supaya aplikasi bisa didemokan dengan benar sesuai tujuan Capstone Asah 2026.
- **Dua lapis data:**
  1. **Data historis** (Mar–Okt 2026, 292 booking). Meniru pencatatan manual apa adanya, termasuk bentrok, duplikat, tanggal tertukar, dan no-show. Dipakai untuk analisis P1–P7 dan sebagai bukti masalah.
  2. **Data seed demo** (baru). Bersih dan **100% patuh aturan aplikasi**, berisi riwayat dan jadwal mendatang di sekitar demo PIC (14–16 Des 2026). Dipakai untuk mengisi PostgreSQL (opsi `SEED_DEMO_BOOKINGS=true` di backend) supaya aplikasi terlihat dan berjalan seperti studio yang sedang beroperasi.
- **Konsekuensi:**
  - Semua dokumen tetap diberi label dummy, karena checklist mewajibkan label, cara pembuatan, dan keterbatasan.
  - Temuan disajikan sebagai **pola representatif yang disetujui owner** dan dipakai sebagai masukan desain aplikasi. Temuan tidak diklaim sebagai dampak bisnis.
  - Katalog layanan, harga, dan jam operasional adalah fakta usaha (dikonfirmasi PIC).
  - Notebook bisa dijalankan ulang memakai data reservasi aplikasi setelah MVP dipakai.
- Target dari project plan: analisis DS selesai di **Minggu 2 (27 Nov–3 Des 2026)**.
- Di luar plan ini: dataset pertanyaan berlabel untuk model klasifikasi akan dibuat di plan terpisah, setelah label disepakati dengan Naufal dan Bima.

## Deliverable
```
docs/
├── 01_masalah_dan_pertanyaan.md   # checklist #1, #2
└── 02_temuan_rekomendasi.md       # checklist #5
notebooks/
└── analisis_reservasi.ipynb       # checklist #3 (ringkasan), #4, #7
reports/figures/*.png
output/analisis/                   # checklist #6, untuk tim Full-stack, AI, dan testing
├── validasi_parameter_slot.json
├── durasi_layanan.csv
├── kepadatan_hari_jam.csv
└── skenario_uji_bentrok.csv
output/seed_backend/               # DITUNGGU backend: services.csv, jam_operasional.csv, blocked_slots.csv
output/seed_demo/                  # reservasi demo (model Booking + BookingStatusHistory)
├── reservasi.json / reservasi.csv
└── booking_status_history.json
scripts/buat_seed_demo.py, scripts/validate_seed.py
requirements.txt, .venv/
```

## Temuan dari aplikasi yang sudah jadi (21 Nov 2026)
Dicek di `../backend-nail-art-app` dan `../frontend-nail-art-app`. Bagian ini menggantikan asumsi dari project plan.
- **Stack:** PostgreSQL + Prisma, **bukan MySQL**. Anti-bentrok memakai EXCLUDE constraint + kunci advisory.
- **Parameter sudah ditetapkan:** `SLOT_STEP_MINUTES` 30, `BOOKING_BUFFER_MINUTES` 15, `MAX_ADVANCE_DAYS` 60, durasi kelipatan 15. Tugas DS adalah **memvalidasi** parameter ini dengan data, bukan menentukan dari nol.
- **Status:** `pending → confirmed → completed | no_show`, plus `cancelled` (wajib alasan); jadwal ulang adalah fitur tersendiri. **Sumber:** `online` / `admin`.
- **Harga** satu `price` per layanan, sedangkan katalog kita punya 8 layanan dengan rentang harga. Perlu keputusan owner (usulan: harga minimum, rentang ditulis di `description`).
- **Backend menunggu `services.csv` dan `jam_operasional.csv` dari DS** (`prisma/seed.ts`, CLAUDE.md backend). Ini deliverable paling mendesak. Hari libur masuk sebagai `blocked_slots` (artist null).
- **Dashboard admin (FR-10)** sudah menghitung `no_show_rate` = no_show ÷ (completed + no_show) dan `online_booking_ratio`. Baseline DS memakai definisi yang sama.
- **Ekspor CSV (FR-15)** sudah ada, dengan kolom analitik (`lead_time_hours`, `confirmation_minutes`, `customer_ref`). Notebook disiapkan untuk membaca format ini.

## Langkah 2b (BARU, prioritas): Seed data usaha untuk backend → `output/seed_backend/`
- `services.csv`: `name, description, category, price, duration_minutes, is_active` (+ `image_url` kosong), dari `layanan`.
- `jam_operasional.csv`: `day_of_week` (0 = Minggu), `is_open`, `open_time`, `close_time`, `break_start`, `break_end`.
- `blocked_slots.csv`: hari libur → `start_at`/`end_at` ISO +07:00, `reason`, `artist_id` kosong (seluruh studio).
- Dibuat oleh `scripts/buat_seed_backend.py` (stdlib) dan divalidasi terhadap aturan CHECK migrasi: durasi kelipatan 15, `open < close`, istirahat berada di dalam jam buka.
- Format kolom dikonfirmasi ke tim backend sebelum diserahkan.
- **Status (21 Nov 2026): selesai.** CSV + JSON + README serah-terima sudah ada di `output/seed_backend/`, dan `validate_seed_backend.py` lulus 24/24. Masih menunggu: konfirmasi format ke backend, keputusan harga oleh owner, dan libur Des–Jan.

## Langkah 0: Environment & label dummy
1. **Environment.** User menjalankan sekali `sudo apt install python3-venv python3-pip` (Python 3.14.4 di WSL belum punya ensurepip). Lalu buat `.venv`; `requirements.txt` berisi pandas, matplotlib, seaborn, jupyter, nbconvert dengan versi dikunci. Pipeline stdlib (`clean.py`, `validate.py`) tidak berubah.
2. **Label dummy di semua tempat:**
   - Banner di README, docs, dan header notebook: "DATA DUMMY, disetujui owner, bukan transaksi nyata".
   - `ringkasan.json` diberi field `jenis_data: "dummy_disetujui_owner"`.
   - README mendapat bagian **"Sumber & keterbatasan data"**: cara data dibuat (disimulasikan tim, lalu ditinjau owner) dan apa yang asli (katalog, harga, jam).
   - Sesuai interview, data tidak berisi data pribadi.
3. **Posisi `koreksi_owner.csv`.** Untuk data dummy, konfirmasi baris per baris tidak diperlukan. File ini tetap disimpan sebagai mekanisme koreksi untuk data asli nanti, dan dicatat begitu di README.

## Langkah 1: Masalah UMKM & peran data (#1) → `docs/01_masalah_dan_pertanyaan.md`
- **Profil (fakta):**
  - studio nail art di Kota Jambi, dijalankan sendiri oleh owner;
  - 15 layanan, Rp15 rb–550 rb;
  - buka Senin–Sabtu 10.00–19.00, istirahat 12.00–13.00;
  - kanal: WhatsApp, Instagram, walk-in.
- **Masalah** (sumber: interview):
  - reservasi manual menyebabkan bentrok, pesan terlewat, dan no-show;
  - pertanyaan berulang soal harga, jam, lokasi, dan desain;
  - jadwal dan transaksi dicatat manual sehingga tidak ada data.
- **Peran data dalam solusi:**
  1. Data katalog, jam operasional, dan hari libur yang bersih menjadi seed PostgreSQL dan sumber fakta untuk asisten.
  2. Analisis data dummy menjadi dasar aturan slot dan skenario uji bentrok.
  3. Skema status reservasi disiapkan supaya no-show tercatat. Ini indikator keberhasilan dari interview.
  4. Notebook bisa dijalankan ulang memakai data aplikasi untuk evaluasi setelah MVP.
- **Keterbatasan:** data dummy, satu nail artist, 8 bulan.

## Langkah 2: Pertanyaan bisnis (#2), di dokumen yang sama
Semua pertanyaan diarahkan ke keputusan desain reservasi.

| # | Pertanyaan | Metrik / data | Keputusan untuk aplikasi |
|---|---|---|---|
| P1 | Kapan permintaan slot paling tinggi (hari, jam mulai, bulan/event)? | booking per hari×jam (heatmap), per bulan; catatan Sabtu "booking H-3" | jam mulai yang ditawarkan, penanda hari ramai |
| P2 | Dengan 1 nail artist, berapa kapasitas harian, seberapa penuh terpakai, dan apakah durasi katalog sesuai durasi riil? | menit terpakai ÷ `menit_efektif`; durasi riil vs `layanan.durasi_menit` (`durasi_sumber = asli`) | granularitas slot, durasi per layanan + buffer, slot maksimal per hari |
| P3 | Seberapa sering terjadi jadwal bentrok pada pencatatan manual, dan seperti apa polanya? | jumlah dan pola overlap (v2: 15 baris, setelah dedup: 4), duplikat input (8) | bukti kebutuhan kendala unik slot; `skenario_uji_bentrok.csv` |
| P4 | Berapa hari sebelumnya pelanggan memesan (lead time), dan apakah berbeda per layanan? | distribusi `jeda_hari` per kategori (bridal vs reguler) | batas minimal dan maksimal hari pemesanan di kalender |
| P5 | Seberapa besar batal, tidak hadir, dan jadwal ulang, dan apa polanya? | % per kanal, hari, lead time, layanan, dengan jumlah sampel; menit slot yang hilang | status wajib di admin; pemetaan `dijadwalkan_ulang` ke status aplikasi; baseline evaluasi |
| P6 | Layanan apa yang paling diminati, dan apakah harga riil sesuai katalog? | jumlah per layanan/kategori; sebaran harga vs `harga_min/maks` | urutan katalog, tampilan "mulai dari"/rentang harga |
| P7 | Dari kanal mana reservasi datang? | proporsi WhatsApp/IG/walk-in, % selesai per kanal | baseline indikator "lebih banyak reservasi lewat sistem"; field kanal di form/admin |

## Langkah 3: Notebook analisis (#3, #4, #7) → `notebooks/analisis_reservasi.ipynb`
Setiap bagian diberi penjelasan dalam Bahasa Indonesia.
1. **Pendahuluan:** banner dummy, masalah, P1–P7.
2. **Data wrangling (ringkasan #3):**
   - Gathering: dummy v2 disetujui owner.
   - Assessing: masalah kualitas dan jumlahnya dari `ringkasan.json` dan `output/log`.
   - Cleaning: merujuk README dan `clean.py`.
   - Bagian ini menunjukkan bahwa data dummy sengaja meniru masalah pencatatan manual (duplikat, tanggal tertukar, harga kosong), yang sekaligus menjadi bukti masalah #1.
3. **Load:** `output/csv` lewat satu fungsi `load_data(sumber)`. Skemanya sama dengan data aplikasi, jadi nanti cukup mengganti sumber (CSV ini atau ekspor `GET /admin/export/bookings.csv`).
4. **EDA:** distribusi status, layanan, durasi, `jeda_hari`, booking per minggu.
5. **P1–P7:** masing-masing berisi tabel, 1–2 grafik (disimpan ke `reports/figures/`), dan jawaban singkat yang **diberi label "berdasarkan data dummy"**.
6. **Uji ketepatan (#7):**
   - Total harus sama dengan `ringkasan.json` (assert).
   - Sensitivitas: P2, P5 dan P6 dihitung ulang tanpa harga estimasi dan tanpa tanggal hasil saran.
   - Jumlah sampel dicantumkan untuk setiap rasio; n < 20 ditandai lemah.
   - Fakta katalog dicocokkan dengan sumber yang dikonfirmasi PIC.
   - Keterbatasan: dummy, satu artist, tanpa musim Idulfitri penuh.
7. **Kesimpulan:** jawaban P1–P7 dan rekomendasi aturan slot.
8. **Ekspor (#6)** ke `output/analisis/`:
   - `validasi_parameter_slot.json`: cek data terhadap parameter backend (`SLOT_STEP_MINUTES` 30, `BOOKING_BUFFER_MINUTES` 15, `MAX_ADVANCE_DAYS` 60, durasi per layanan) dan usulan perubahan bila ada. Untuk tim backend.
   - `durasi_layanan.csv`: durasi katalog vs riil + rekomendasi.
   - `kepadatan_hari_jam.csv`.
   - `skenario_uji_bentrok.csv`: kasus overlap/duplikat nyata dari data dummy sebagai input uji. Untuk Bima/Ashyfa (testing).
   - Parameter pola (distribusi hari×jam, layanan, lead time, rasio status) disimpan juga untuk dipakai Langkah 3b.

## Langkah 3b: Dataset seed demo → `scripts/buat_seed_demo.py` (stdlib, seed acak tetap)
Tujuannya: alur demo (customer memesan → slot tertutup → pemilik mengubah status) berjalan di atas data yang terlihat seperti studio sungguhan.
1. **Riwayat.** Diambil dari data historis bersih, lalu disesuaikan dengan aturan aplikasi:
   - satu slot hanya untuk satu reservasi, jadi booking yang bentrok dipindah ke slot kosong terdekat atau dibuang;
   - hanya di dalam jam buka, tidak di jam istirahat, hari Minggu, atau hari libur;
   - durasi mengikuti aturan slot dari P2;
   - harga mengikuti katalog.
2. **Jadwal mendatang** (±21 Nov 2026–31 Jan 2027). Dibangkitkan dari pola P1, P4, P5 dan P6 sehingga kepadatannya realistis (Sabtu lebih ramai, ada lonjakan musim wisuda/akhir tahun).
   - Sengaja disisakan **slot kosong pada tanggal demo** supaya owner bisa mencoba memesan.
   - Disiapkan juga **satu slot terisi** untuk skenario "pesan jam yang sama harus gagal".
3. **Status sesuai aplikasi:**
   - Lampau: `selesai`, `dibatalkan`, `tidak_hadir`.
   - Mendatang: `dikonfirmasi` (atau `menunggu`, bila backend memakainya).
   - `dijadwalkan_ulang` dari data historis dipetakan menjadi `dibatalkan` dengan catatan "dijadwalkan ulang", ditambah reservasi baru di tanggal pengganti.
4. **Data pelanggan.** Nama dan kontak berupa dummy yang jelas fiktif (mis. "Pelanggan C014", `08xx-DEMO-014`). Tidak ada data pribadi asli.
5. **Format.** Kolom disesuaikan dengan model Prisma `Booking` dan `BookingStatusHistory` (`backend-nail-art-app/prisma/schema.prisma`), dan transisi status mengikuti FR-07.
6. **`scripts/validate_seed.py`** memastikan:
   - tidak ada overlap;
   - semua slot di jam operasional;
   - semua status termasuk enum aplikasi;
   - semua `service_id` ada di katalog;
   - slot kosong tersedia di tanggal demo;
   - semua harga sesuai katalog.

> **Status Langkah 3 (21 Nov 2026): selesai.** `notebooks/analisis_reservasi.ipynb` (dibangun dari `notebooks/_build_notebook.py`) berjalan tanpa error, mendukung Google Colab (`scripts/buat_paket_colab.py` → `colab_bundle.zip`), dan menghasilkan 9 grafik serta 5 file `output/analisis/`.
> - Penyimpangan dari plan: `rekomendasi_aturan_slot.json` diganti `validasi_parameter_slot.json`, karena parameternya sudah ditetapkan backend; ditambah `baseline_metrik.json`.
> - Kolom baru `status_durasi` ditambahkan di pipeline, untuk P2.

> **Status Langkah 3b (21 Nov 2026): selesai.** `scripts/buat_seed_demo.py` dan `validate_seed_demo.py` (27/27, sudah diuji dengan kesalahan yang disisipkan) menghasilkan `output/seed_demo/`: reservasi, riwayat status, meta, dan README serah-terima.
> - Penyimpangan dari plan: ditambah reservasi sintetis berpola untuk Nov–Jan dan 3 contoh online `pending`; `--hari-ini` menentukan status; nomor HP fiktif `+628000000XXXX`.
> - Belum diuji impor ke PostgreSQL bersama tim backend.

## Langkah 4: Temuan & rekomendasi (#5) → `docs/02_temuan_rekomendasi.md`
- Untuk tim dan owner, bahasa non-teknis, dengan banner dummy.
- Tiap temuan memuat: **angka (dummy) → artinya → rekomendasi desain → fitur/penanggung jawab**.
  - Contoh: overlap 15 kasus → kendala unik slot di DB + uji permintaan bersamaan (Thoha, Bima).
  - Contoh: Sabtu terpadat → tandai hari ramai / anjuran H-3 di kalender (Arief).
- Rekomendasi di luar scope MVP (DP, pengingat H-1) dipisah sebagai **"pengembangan lanjutan"**, sesuai project plan.
- Ditutup dengan cara mengevaluasi MVP: jalankan ulang notebook dengan data aplikasi, lalu bandingkan dengan baseline dummy.

> **Status Langkah 4 (21 Nov 2026): selesai.** `docs/02_temuan_rekomendasi.md` ditulis dengan 7 temuan bergrafik, urutan tindak lanjut, pengembangan lanjutan, dan rencana evaluasi. Semua tautan sudah dicek.

## Langkah 5: README & checklist (terakhir)
- README:
  - bagian "Sumber & keterbatasan data" (dummy);
  - cara menyiapkan `.venv` dan menjalankan notebook;
  - isi dan kamus kolom `output/analisis/`;
  - siapa memakai file apa (Full-stack, AI, testing).
- `checklist_data_science.md`: centang #1, #2, #4, #5 dengan link bukti; perbarui catatan #6 dan #7.

## Verifikasi
1. `python3 scripts/clean.py && python3 scripts/validate.py` → 35/35.
2. `.venv/bin/jupyter nbconvert --to notebook --execute notebooks/analisis_reservasi.ipynb` tanpa error, semua assert lulus.
3. Angka di `docs/02_temuan_rekomendasi.md` cocok dengan output notebook.
4. `validasi_parameter_slot.json` konsisten dengan `jam_operasional` dan `hari_libur`: tidak ada slot di jam istirahat atau hari Minggu.
5. Kata "dummy" muncul di README, kedua docs, dan header notebook.
6. `python3 scripts/validate_seed.py` lulus semua cek. Gladi demo: seed diimpor ke PostgreSQL dev (`compose.dev.yaml`) bersama tim backend, lalu skenario demo dari use case dijalankan:
   - pesan sebagai customer;
   - coba pesan jam yang sama, harus gagal;
   - ubah status di admin.

## Urutan & jadwal
| Kapan | Langkah |
|---|---|
| s/d 26 Nov (Minggu 1) | 0 (label dummy + env), 1–2 (dokumen) |
| 27 Nov–1 Des | 3 (notebook), 3b (seed demo, versi JSON dulu) |
| 2–3 Des | 4–5 (temuan, README, checklist); serahkan `output/analisis/` dan `output/seed_demo/` ke tim |
| 4–10 Des | Sesuaikan seed dengan skema final, impor ke PostgreSQL, gladi demo (integrasi tim) |
