# Masalah UMKM, Peran Data, dan Pertanyaan Bisnis: The Nail Palace

**Capstone Asah 2026 (Dicoding x GoTo) · Tim A26-CS032 · Data Science**
Disusun 21 Nov 2026. Sumber: interview pemilik (9 Okt 2026), dokumen use case, project plan, dan dataset v2.

> **Sumber data:** data reservasi disusun tim berdasarkan flow bisnis The Nail Palace dan **disetujui langsung oleh owner**. Studio dijalankan sendiri oleh owner, sehingga pencatatan data belum menjadi kebutuhan; data inilah yang dipakai sebagai acuan. Penjelasan cara pembuatan ada di [README › Sumber & keterbatasan data](../README.md#sumber--keterbatasan-data).

---

## 1. Ringkasan

Reservasi The Nail Palace masih berjalan manual lewat chat WhatsApp/Instagram dan dicatat di buku atau kalender ponsel. Owner menyebut tiga masalah utama: **jadwal bentrok**, **pesan terlewat**, dan **customer tidak datang tanpa kabar**. Masalah ini terjadi sekitar 1–4 kali per minggu, terutama menjelang event. Tim membangun **website reservasi mandiri**: katalog dan harga, pemilihan slot kosong, pencegahan slot ganda, dan jadwal terpusat untuk owner.

Peran Data Science:
1. Menyiapkan data yang benar untuk aplikasi.
2. Menunjukkan lewat data bagaimana masalah reservasi manual muncul.
3. Menerjemahkan pola reservasi menjadi **aturan slot dan skenario uji**.
4. Menyiapkan **data demo** yang realistis.
5. Menyediakan template analisis yang nanti bisa dijalankan ulang memakai data reservasi asli dari aplikasi.

---

## 2. Profil UMKM (fakta usaha)

| Item | Keterangan |
|---|---|
| Usaha | Studio nail art, Kota Jambi, dijalankan sendiri oleh pemilik (Hanifah Putri Fadillah) |
| Layanan | 15 layanan dalam 7 kategori (manicure, pedicure, paket, gel polish, nail art, extension, tambahan), Rp15.000–Rp550.000, durasi 15–180 menit |
| Jam buka | Senin–Sabtu 10.00–19.00, istirahat 12.00–13.00 (Jumat 11.30–13.00). Minggu tutup kecuali permintaan khusus |
| Target pelanggan | Perempuan 17–35 tahun: mahasiswi, pekerja, ibu muda. Ada kebutuhan event seperti wisuda, pernikahan, lebaran |
| Kanal | WhatsApp (reservasi), Instagram (portofolio), datang langsung |
| Pembayaran | Di tempat: tunai, transfer, QRIS |
| Tools saat ini | WhatsApp, Instagram, buku catatan/kalender ponsel, spreadsheet sederhana |

## 3. Proses bisnis saat ini (as-is)

```
Customer tahu studio (IG / teman / lokasi)
   → bertanya lewat WA/DM: harga, desain, jadwal kosong      ← pertanyaan berulang
   → owner kirim daftar harga & foto satu per satu (manual)
   → owner cek buku/kalender ponsel                           ← rawan terlewat / bentrok
   → reservasi dikonfirmasi lewat chat
   → customer datang (atau tidak datang tanpa kabar)          ← no-show, slot hilang
   → dikerjakan, bayar di tempat
   → dicatat manual di buku/spreadsheet                       ← data tidak rapi
```

## 4. Masalah dan representasinya dalam data

| Masalah (interview) | Contoh dari owner | Representasi di data dummy |
|---|---|---|
| **Jadwal bentrok** | Dua customer memesan jam yang sama karena pesanan pertama belum sempat dicatat | **15 booking** di v2 bertumpuk jamnya dengan booking lain di hari yang sama, dan **8 booking** ternyata input dobel |
| **Customer tidak datang / batal** | Slot sudah diberikan, customer tidak datang tanpa kabar, pendapatan hari itu hilang | **14 tidak hadir**, **16 batal**, **10 dijadwalkan ulang**: total 40 dari 292 booking (13,7%) tidak berjalan sesuai jadwal awal |
| **Pencatatan manual tidak rapi** | Jadwal dan transaksi dicatat di buku/spreadsheet | **54%** baris v2 punya minimal satu masalah kualitas: 23 tanggal tidak logis atau tertukar, 50 harga kosong atau salah skala, 20 metode bayar kosong, 8 pelanggan tanpa ID |
| **Pertanyaan berulang** | Harga, jam buka, lokasi, desain ditanyakan berulang di WA | Tidak tercakup di dataset booking. Ditangani **dataset pertanyaan berlabel** untuk asisten informasi (dikerjakan terpisah) |
| **Konfirmasi lambat** | Customer menunggu balasan, sebagian pindah ke studio lain | Tidak tercatat di data (tidak ada waktu chat). Menjadi indikator yang diukur setelah aplikasi berjalan |

**Prioritas owner:** pengelolaan reservasi, karena langsung memengaruhi pendapatan (slot kosong, bentrok), menyita waktu setiap hari, dan memengaruhi kesan customer sejak kontak pertama.

## 5. Solusi tim (to-be)

Aplikasi sudah dibangun:
- **Backend:** `backend-nail-art-app`. Bun + TypeScript, PostgreSQL + Prisma, REST API, kontrak di `documents/openapi.yaml`.
- **Frontend:** `frontend-nail-art-app`.

```
Customer buka website → lihat katalog & harga (→ tanya asisten bila perlu)
   → pilih layanan → GET /availability: slot kosong di grid 30 menit
   → isi nama, no HP, catatan/foto referensi → POST /bookings  (status: pending)
   → slot langsung tertutup; dua permintaan serentak → satu 201, satu 409
     (EXCLUDE constraint PostgreSQL + jeda 15 menit antar-reservasi)
   → customer bisa cek/batalkan lewat kode booking NP-YYYYMMDD-XXXX + no HP
Owner login admin → jadwal terpusat, notifikasi reservasi baru
   → pending → confirmed → completed / no_show   (atau → cancelled + alasan)
   → jadwal ulang, blokir waktu (libur/cuti), dashboard ringkasan
```

**Aturan yang sudah ditetapkan backend:**

| Parameter | Nilai | Keterangan |
|---|---|---|
| `SLOT_STEP_MINUTES` | 30 | Jam mulai berada di kelipatan 30 menit dari jam buka |
| `BOOKING_BUFFER_MINUTES` | 15 | Jeda antar-reservasi |
| `MAX_ADVANCE_DAYS` | 60 | Batas pemesanan ke depan |
| Durasi layanan | kelipatan 15 menit | |
| Harga | satu angka per layanan | Disalin ke `total_price` saat booking |
| Artist | 1 (pemilik) | Model data sudah mendukung lebih dari satu |
| Status | `pending`, `confirmed`, `completed`, `cancelled`, `no_show` | |
| Sumber | `online`, `admin` | |

Di luar scope MVP: DP/pembayaran online, pengingat otomatis ke customer lewat WA, integrasi WA/IG, multi-artist. Backend punya dashboard ringkasan admin (FR-10) dan notifikasi untuk admin (FR-17), tetapi bukan dasbor analitik penuh.

## 6. Peran data dalam solusi

| # | Peran | Data / hasil | Dipakai oleh |
|---|---|---|---|
| 1 | **Seed data usaha** yang ditunggu backend (`prisma/seed.ts` belum mengisi layanan dan jam karena menunggu `services.csv` dan `jam_operasional.csv`) | `services.csv`, `jam_operasional.csv`, `blocked_slots.csv` (hari libur) dengan format kolom model Prisma | Thoha/Arief (seed PostgreSQL), Bima/Naufal (fakta yang boleh disampaikan asisten) |
| 2 | **Bukti masalah** reservasi manual | Data historis dummy + log kualitas data (`output/log/`) | Laporan capstone, presentasi |
| 3 | **Validasi parameter slot** yang sudah ditetapkan backend (30 / 15 / 60) | Hasil P1, P2, P4 → `output/analisis/validasi_parameter_slot.json` | Thoha (backend), Arief (UI kalender) |
| 4 | **Skenario uji** slot ganda | Kasus bentrok/dobel dari data → `skenario_uji_bentrok.csv` | Bima, Ashyfa (pengujian integrasi dan konkurensi) |
| 5 | **Data demo realistis** (`SEED_DEMO_BOOKINGS=true`) | `output/seed_demo/`: riwayat + jadwal mendatang, format model `Booking` dan `BookingStatusHistory`, patuh aturan aplikasi | Seluruh tim, demo PIC 14–16 Des |
| 6 | **Baseline metrik dasbor** dengan definisi yang sama seperti FR-10 | `no_show_rate`, `online_booking_ratio`, `revenue_completed` dari data dummy | Owner/tim: pembanding saat aplikasi mulai dipakai |
| 7 | **Evaluasi setelah MVP** | Notebook yang bisa membaca langsung ekspor `GET /admin/export/bookings.csv` (FR-15) | Owner/tim |

## 7. Pertanyaan bisnis

Semua pertanyaan dijawab di notebook analisis dan diarahkan ke **keputusan desain aplikasi reservasi**. Kolom "Dugaan awal" berasal dari interview dan ringkasan data. Dugaan ini akan diuji, bukan dianggap sebagai jawaban.

### P1. Kapan permintaan slot paling tinggi?
- **Mengapa penting:** slot yang ditawarkan website harus sesuai kebiasaan customer. Hari ramai paling rawan bentrok.
- **Metrik:** jumlah booking per hari × jam mulai (heatmap); per bulan; pola sekitar event (wisuda, akhir tahun).
- **Dugaan awal:** Sabtu paling ramai (28% booking). Jam 13.00 adalah jam mulai terbanyak (72 booking), disusul 15.00 dan 10.00.
- **Keputusan:** apakah grid 30 menit dari jam buka (`SLOT_STEP_MINUTES = 30`) mencakup jam-jam favorit; penanda "hari ramai" dan anjuran booking H-3 untuk Sabtu di UI; jadwal demo.

### P2. Berapa kapasitas harian dengan 1 nail artist, dan apakah durasi katalog sesuai kenyataan?
- **Mengapa penting:** backend mengunci slot selama `duration_minutes` layanan + jeda 15 menit. Kalau durasi katalog lebih pendek dari kenyataan, bentrok tetap terjadi di studio. Kalau lebih panjang, slot terbuang.
- **Metrik:** menit terpakai (durasi + jeda 15) ÷ menit efektif per hari (480; Jumat 450); durasi riil vs `durasi_menit` katalog per layanan; jarak antar booking berurutan dalam sehari.
- **Keputusan:** nilai `duration_minutes` per layanan untuk `services.csv`; apakah jeda 15 menit cukup; perkiraan jumlah reservasi maksimal per hari.

### P3. Seberapa sering jadwal bentrok terjadi pada pencatatan manual, dan seperti apa polanya?
- **Mengapa penting:** ini masalah prioritas owner sekaligus fitur wajib "pencegahan slot ganda".
- **Metrik:** jumlah dan jenis overlap (jam tumpang tindih vs input dobel); hari/jam tempat bentrok terjadi; status booking yang bentrok.
- **Dugaan awal:** 15 booking bentrok di data v2, sebagian karena input dobel (8). Setelah dibersihkan tersisa 4.
- **Keputusan:** bukti kebutuhan EXCLUDE constraint dan kunci advisory yang sudah dipasang backend; kumpulan kasus nyata untuk tes konkurensi ("dua `POST /bookings` serentak → satu 201, satu 409") dan tes jeda 15 menit.

### P4. Berapa hari sebelumnya customer memesan?
- **Mengapa penting:** menentukan berapa jauh ke depan kalender reservasi dibuka.
- **Metrik:** distribusi `jeda_hari` (tanggal catat → tanggal layanan) per kategori layanan dan kanal.
- **Dugaan awal:** median 3 hari, 90% booking dibuat ≤13 hari sebelumnya, dan 68 booking pada hari yang sama (umumnya walk-in). Paket wisuda/bridal diduga dipesan lebih jauh hari.
- **Keputusan:** apakah `MAX_ADVANCE_DAYS = 60` mencakup hampir semua kebutuhan (termasuk bridal); apakah booking di hari yang sama lewat website masuk akal; nilai `CANCEL_MIN_HOURS_BEFORE`.

### P5. Seberapa besar batal, tidak hadir, dan jadwal ulang, dan apa polanya?
- **Mengapa penting:** no-show adalah masalah yang disebut owner, dan MVP berkomitmen **mencatat** status tidak hadir (bukan menjanjikan penurunannya).
- **Metrik:** % per status, per kanal, hari, lead time, dan layanan, **selalu dengan jumlah sampel**; menit slot yang hilang.
- **Dugaan awal:** 13,7% booking tidak berjalan sesuai jadwal awal. Dengan definisi dashboard aplikasi (`no_show_rate` = no_show ÷ (completed + no_show)), angkanya 14 ÷ 266 = **5,3%**.
- **Keputusan:** baseline `no_show_rate` dengan definisi yang sama seperti FR-10; pemetaan status lama ke status aplikasi: selesai → `completed`, batal → `cancelled` + alasan, tidak hadir → `no_show`, dijadwalkan ulang → fitur jadwal ulang (FR-07); usulan pengembangan lanjutan (pengingat ke customer, DP), yang tetap di luar scope.

### P6. Layanan apa yang paling diminati, dan apakah harga riil sesuai katalog?
- **Mengapa penting:** katalog adalah halaman pertama customer. Harga yang tampil harus sesuai yang dibayar supaya tidak menimbulkan pertanyaan ulang.
- **Metrik:** jumlah booking per layanan/kategori; sebaran harga riil vs rentang katalog (`harga_min`–`harga_maks`).
- **Dugaan awal:** gel polish (90) dan nail art (78) paling banyak. Ada ±40 harga di luar rentang katalog (diskon atau tambahan).
- **Keputusan:** aplikasi hanya menyimpan **satu `price`** per layanan, padahal 8 layanan katalog berupa rentang. Usulan: `price` = harga minimum, dan rentang serta faktor harga (charm, 3D, panjang kuku) ditulis di `description`. Ini perlu disetujui owner, karena `total_price` di reservasi akan memakai harga minimum. Analisis juga menentukan urutan tampilan katalog.

### P7. Dari kanal mana reservasi datang?
- **Mengapa penting:** indikator keberhasilan yang disepakati adalah "lebih banyak reservasi masuk lewat sistem". Perlu baseline dari kondisi sekarang.
- **Metrik:** proporsi WhatsApp / Instagram / walk-in; % selesai per kanal.
- **Dugaan awal:** WhatsApp 56%, Instagram 28%, walk-in 15%. Semuanya reservasi manual, jadi baseline `online_booking_ratio` = **0%**.
- **Keputusan:** dalam aplikasi, reservasi lewat WA/IG/walk-in dicatat owner sebagai `source = admin`, sedangkan reservasi dari website `source = online`. Naiknya `online_booking_ratio` dari 0% menjadi indikator adopsi. Saran non-teknis: tautan website di bio Instagram dan di balasan WA.

### Di luar cakupan analisis
- **Laba, pengeluaran, dan rekap keuangan:** di luar scope project plan. Data `pengeluaran` tetap tersedia, tetapi tidak dianalisis.
- **Pola pertanyaan customer:** dibahas di dataset pertanyaan berlabel (dikerjakan terpisah).
- **Kepuasan/rating:** data rating hanya terisi ±40%, dan fitur rating tidak termasuk MVP.

## 8. Indikator keberhasilan dan cara datanya diukur nanti

| Indikator (interview / use case) | Sumber di aplikasi (sudah tersedia) | Pembanding dari data dummy |
|---|---|---|
| Jadwal bentrok nol atau mendekati nol | EXCLUDE constraint + tes konkurensi; notifikasi `schedule_conflict` | 15 bentrok di pencatatan manual (P3) |
| No-show tercatat sebagai bahan evaluasi | Status `no_show`, `no_show_rate` di dashboard (FR-10) | 5,3% (14 ÷ 266) (P5) |
| Lebih banyak reservasi lewat sistem | `source`, `online_booking_ratio` (FR-10) | 0%, karena semua reservasi manual (P7) |
| Waktu konfirmasi lebih cepat | `confirmed_at`, `confirmation_minutes` di ekspor (FR-15) | Belum ada data (tidak ada waktu chat) |
| Chat tanya-jawab berulang berkurang | Log pertanyaan ke asisten | Di luar dataset booking |

> Sesuai project plan, indikator bisnis **tidak diklaim tercapai** selama aplikasi masih prototype. Pembanding dummy hanya dipakai untuk menguji bahwa pengukurannya bisa dilakukan.

## 9. Asumsi & keterbatasan

- Data booking dan pengeluaran adalah **dummy disetujui owner**. Pola yang ditemukan dipakai untuk desain dan demo, bukan untuk klaim bisnis.
- Mengikuti asumsi use case: satu nail artist, satu slot untuk satu customer, slot mengikuti jam operasional.
- Periode data Mar–Okt 2026 (8 bulan), sehingga musim Idulfitri belum terwakili penuh.
- Sebagian tanggal dan harga di data adalah hasil perbaikan atau estimasi saat pembersihan, dan diberi tanda (`status_tanggal`, `status_harga`). Analisis akan diuji ulang tanpa baris-baris tersebut (uji sensitivitas).
