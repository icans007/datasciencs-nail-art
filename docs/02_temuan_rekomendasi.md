# Temuan & Rekomendasi: Reservasi The Nail Palace

**Capstone Asah 2026 (Dicoding x GoTo) · Tim A26-CS032 · Data Science**
Disusun 21 Nov 2026 untuk tim dan pemilik studio. Detail perhitungan ada di [notebooks/analisis_reservasi.ipynb](../notebooks/analisis_reservasi.ipynb), dan pertanyaannya di [01_masalah_dan_pertanyaan.md](01_masalah_dan_pertanyaan.md).

> **Sumber data:** data reservasi disusun tim berdasarkan flow bisnis The Nail Palace dan **disetujui langsung oleh owner**. Studio dijalankan sendiri oleh owner, sehingga pencatatan data belum menjadi kebutuhan; data inilah yang dipakai sebagai acuan. Angka di dokumen ini (292 reservasi, Mar–Okt 2026) menggambarkan pola kerja studio dan dipakai untuk merancang serta menguji aplikasi reservasi.

---

## Ringkasan

1. **Aturan slot di aplikasi sudah cocok dengan kebiasaan studio.** Jam mulai per 30 menit, jeda 15 menit antar-reservasi, dan batas pemesanan 60 hari ke depan sesuai dengan pola reservasi. Hanya satu layanan yang durasinya perlu ditambah: Gel Polish + Nail Art Simple, dari 90 menjadi 105 menit.
2. **Jadwal bentrok memang terjadi saat reservasi dicatat manual:** ada 15 kasus, separuhnya karena reservasi yang sama tercatat dua kali. Aplikasi dirancang menolak semua kasus ini, dan ke-15 kasus tersebut sudah dijadikan skenario uji.
3. **Sabtu siang adalah waktu tersibuk.** Sabtu menampung 28% reservasi, dan jam 13:00 adalah jam mulai favorit. Pada hari biasa studio rata-rata baru terisi sekitar sepertiga kapasitasnya.
4. **Sekitar 1 dari 7 reservasi tidak berjalan sesuai jadwal awal** (batal, tidak datang, atau dijadwalkan ulang). Tingkat tidak datang (*no-show*) 5,3%. Aplikasi akan mencatat semuanya supaya bisa dievaluasi.
5. **Harga di aplikasi perlu diputuskan owner.** Aplikasi hanya menyimpan satu harga per layanan. Kalau yang dipakai harga terendah ("mulai dari"), pendapatan yang tercatat sekitar 9% di bawah harga yang benar-benar dibayar customer.

---

## Temuan dan rekomendasi

Diurutkan dari dampak terbesar terhadap tujuan MVP: reservasi tanpa bentrok dan jadwal yang terpusat.

### 1. Jadwal bentrok: kasusnya nyata, dan aplikasi harus menolaknya

![Jarak antar reservasi](../reports/figures/p2_kapasitas_jarak.png)

| | |
|---|---|
| **Angka** | 15 kasus bentrok di pencatatan manual: **8 reservasi tercatat dua kali**, 2 jamnya saling menimpa, dan 5 reservasi berikutnya dimulai tepat saat reservasi sebelumnya selesai, tanpa jeda. **6 dari 15** kasus terjadi di hari Sabtu |
| **Artinya** | Masalah yang diceritakan owner saat interview ("dua customer memesan jam yang sama karena belum sempat dicatat") muncul jelas di data, terutama di hari paling ramai |
| **Rekomendasi** | Pertahankan penolakan slot ganda di database. Uji ke-15 kasus ini, termasuk dua permintaan yang dikirim bersamaan. Cegah juga klik "Kirim" dua kali di form reservasi |
| **Fitur / PJ** | Pencegahan slot ganda (Thoha). Tombol kirim anti-dobel (Arief). Uji konkurensi dengan [`skenario_uji_bentrok.csv`](../output/analisis/skenario_uji_bentrok.csv) (Bima, Ashyfa) |

> **Perlu disampaikan ke owner:** aplikasi mewajibkan jeda 15 menit antar-reservasi. Lima pola "langsung lanjut tanpa jeda" yang dulu dilakukan owner tidak akan bisa dipesan lagi. Kalau owner memang terbiasa langsung lanjut, jeda ini bisa diturunkan lewat pengaturan backend (`BOOKING_BUFFER_MINUTES`).

### 2. Aturan slot sudah tepat; satu durasi layanan perlu ditambah

![Selisih durasi riil vs katalog](../reports/figures/p2_selisih_durasi.png)

| | |
|---|---|
| **Angka** | 100% jam mulai jatuh di :00 atau :30. 96,6% reservasi sudah sesuai jam buka dan istirahat. **84%** pengerjaan selesai dalam waktu katalog + 15 menit, dan **100%** dalam katalog + 30 menit. Gel Polish + Nail Art Simple rata-rata dikerjakan 97,5 menit, dan seperempatnya 120 menit, padahal katalog 90 menit |
| **Artinya** | Slot per 30 menit dan jeda 15 menit sudah sesuai cara kerja studio. Hanya satu layanan populer yang durasi katalognya terlalu singkat, sehingga berisiko menabrak reservasi berikutnya |
| **Rekomendasi** | Ubah durasi **Gel Polish + Nail Art Simple menjadi 105 menit** (perlu konfirmasi owner). Layanan lain tetap, lalu dipantau lagi setelah aplikasi berjalan. Remove Extension (rata-rata 60 vs katalog 45 menit) perlu diperhatikan, tapi datanya baru 5 |
| **Fitur / PJ** | Data layanan di [`output/seed_backend/services.csv`](../output/seed_backend/services.csv) dan [`durasi_layanan.csv`](../output/analisis/durasi_layanan.csv) (Ichsan, Ashyfa → Thoha) |

### 3. Sabtu siang paling ramai, jadi tampilkan sebagai "hari ramai"

![Kepadatan hari × jam](../reports/figures/p1_heatmap_hari_jam.png)

| | |
|---|---|
| **Angka** | Sabtu **28%** reservasi, hampir dua kali hari biasa. Jam mulai favorit 13:00 (25%), lalu 15:00 dan 10:00. Slot terpadat: **Sabtu 13:00**. Reservasi Sabtu dipesan rata-rata 3 hari sebelumnya, hari lain 2 hari. Puncak bulanan di Juni, bertepatan dengan musim wisuda |
| **Artinya** | Slot Sabtu cepat habis, dan customer yang memesan mendadak paling sering kecewa di hari itu |
| **Rekomendasi** | Beri penanda "hari ramai" untuk Sabtu dan anjuran memesan H-3 di kalender. Data demo dibuat dengan pola yang sama (Sabtu ±2× hari biasa) supaya demo terasa nyata |
| **Fitur / PJ** | Kalender pemilihan tanggal (Arief), memakai [`kepadatan_hari_jam.csv`](../output/analisis/kepadatan_hari_jam.csv). Seed demo (Ichsan, Ashyfa) |

### 4. Satu dari tujuh reservasi berubah atau gagal, dan semuanya perlu tercatat

![No-show per kanal dan lead time](../reports/figures/p5_no_show.png)

| | |
|---|---|
| **Angka** | No-show **5,3%** (dihitung dengan rumus yang sama seperti dashboard aplikasi), batal 5,5%, dijadwalkan ulang 3,4%. Total **13,7%** reservasi tidak berjalan sesuai jadwal awal. No-show membuang ±**23,5 jam kerja** selama 8 bulan. Ada *indikasi* no-show lebih tinggi untuk reservasi dari Instagram (12%) dibanding WhatsApp (3%), dan untuk reservasi yang dipesan ≥1 hari sebelumnya (6–7%) dibanding di hari H (1,5%) |
| **Artinya** | Kerugian slot kosong yang dikeluhkan owner terlihat di data. Polanya belum pasti karena jumlah data per kelompok masih kecil |
| **Rekomendasi** | Pastikan owner selalu mengubah status setelah jadwal lewat (selesai / tidak hadir) dan mengisi alasan pembatalan, supaya dashboard bisa dibandingkan dengan baseline 5,3%. Gunakan fitur jadwal ulang, bukan batal lalu buat baru, supaya riwayatnya tidak hilang |
| **Fitur / PJ** | Status reservasi dan dashboard admin (Thoha, Arief). Baseline di [`baseline_metrik.json`](../output/analisis/baseline_metrik.json) |

### 5. Harga: tampilkan "mulai dari", dan owner perlu tahu konsekuensinya

![Reservasi per layanan](../reports/figures/p6_layanan.png)

| | |
|---|---|
| **Angka** | Tiga layanan teratas: Gel Polish + Nail Art Simple (49), Gel Polish + Nail Art Full (47), Gel Polish Polos (41). Gel polish + nail art menyumbang **58%** reservasi. **83%** harga yang dibayar masih dalam kisaran katalog. Untuk layanan berkisaran, customer umumnya membayar **di atas harga terendah**, sehingga pendapatan tercatat **±9% lebih rendah** bila aplikasi memakai harga terendah |
| **Artinya** | Harga terendah aman untuk customer, karena tidak ada kejutan harga lebih murah. Tetapi angka pendapatan di dashboard menjadi perkiraan bawah |
| **Rekomendasi** | Owner memilih antara: **(a)** harga terendah + label "mulai dari" + kisaran harga di deskripsi (usulan DS), atau **(b)** harga lain. Kalau owner ingin mencatat harga akhir per reservasi, tim backend perlu menambah kemampuan mengubah harga reservasi. Tampilkan gel polish dan nail art di urutan teratas katalog |
| **Fitur / PJ** | Katalog (Arief), data layanan (Ichsan, Ashyfa), keputusan harga (owner) |

### 6. Reservasi masih 100% manual, dan ini titik awal untuk mengukur adopsi

![Porsi kanal](../reports/figures/p7_kanal.png)

| | |
|---|---|
| **Angka** | WhatsApp 56%, Instagram 28%, datang langsung 15%. Semuanya manual, sehingga porsi reservasi online saat ini **0%** |
| **Artinya** | 85% customer sudah menghubungi studio lewat kanal digital, jadi peluang mereka pindah ke website cukup besar |
| **Rekomendasi** | Reservasi yang masih masuk lewat WhatsApp, Instagram, atau datang langsung diinput owner lewat admin, supaya semua jadwal tetap terpusat. Pasang tautan website di bio Instagram dan di template balasan WhatsApp. Pantau naiknya porsi reservasi online di dashboard |
| **Fitur / PJ** | Reservasi manual oleh admin dan dashboard (Thoha, Arief). Tautan di IG dan WhatsApp (owner) |

### 7. Batas pemesanan 60 hari sudah cukup

![Lead time](../reports/figures/p4_lead_time.png)

| | |
|---|---|
| **Angka** | Customer memesan rata-rata **3 hari** sebelumnya, 90% dalam 13 hari, dan paling lama 60 hari. 23% memesan di hari yang sama, hampir semuanya customer yang datang langsung |
| **Artinya** | Batas 60 hari tidak membatasi siapa pun. Pemesanan di hari yang sama tetap dibutuhkan |
| **Rekomendasi** | Pertahankan 60 hari, dan izinkan pemesanan di hari yang sama selama slot masih ada. Paket wisuda/bridal di data dummy tidak dipesan jauh hari, jadi perlu dicek ke owner apakah memang begitu |
| **Fitur / PJ** | Pengaturan backend (Thoha). Konfirmasi owner |

---

## Urutan tindak lanjut

| # | Tindakan | Dampak | Kemudahan | PJ | Kapan |
|---|---|---|---|---|---|
| 1 | Uji 15 skenario bentrok + uji konkurensi | Tinggi: inti MVP | Mudah, data sudah siap | Bima, Ashyfa | Minggu 3 (4–10 Des) |
| 2 | Isi data layanan dan jam operasional ke backend | Tinggi: aplikasi belum punya data layanan | Mudah, file sudah siap | Thoha + Ichsan/Ashyfa | Secepatnya |
| 3 | Keputusan owner: harga, durasi S05, jeda 15 menit, libur Des–Jan | Tinggi: memengaruhi katalog dan slot | Sedang, perlu sesi dengan owner | Ichsan/Ashyfa → owner | Sebelum gladi demo |
| 4 | Penanda Sabtu ramai + anjuran H-3 di kalender | Sedang | Mudah | Arief | Minggu 2–3 |
| 5 | Tautan website di bio IG dan balasan WhatsApp | Sedang | Mudah | Owner | Setelah aplikasi daring |
| 6 | Kebiasaan mengubah status + alasan batal | Sedang: dasar evaluasi | Mudah, perlu edukasi | Owner (panduan dari tim) | Saat demo 14–16 Des |

## Pengembangan lanjutan (di luar scope MVP)

Rekomendasi berikut didukung data, tetapi sengaja **tidak** dikerjakan di MVP sesuai project plan:
- **Pengingat H-1** lewat WhatsApp untuk reservasi yang dipesan ≥1 hari sebelumnya, terutama dari Instagram. Ini menyasar pola no-show di temuan 4.
- **DP atau uang muka** untuk Sabtu dan layanan panjang (extension, bridal), sebagai cara mengurangi slot kosong di hari tersibuk.
- **Jadwal beberapa nail artist**, bila studio menambah artist. Kapasitas saat ini rata-rata baru terpakai 36%, jadi belum mendesak.

## Cara mengevaluasi setelah aplikasi dipakai

1. Setelah beberapa minggu dipakai, owner mengekspor data reservasi dari admin (`Ekspor CSV`).
2. Notebook analisis dijalankan ulang dengan data itu (`SUMBER = "aplikasi"`). Bisa di laptop atau Google Colab.
3. Hasilnya dibandingkan dengan baseline dummy di bawah. Selama masih prototype, hasil ini **tidak diklaim** sebagai dampak bisnis.

| Indikator | Baseline (dummy) | Yang diharapkan terlihat |
|---|---|---|
| Jadwal bentrok | 15 kasus / 8 bulan | 0 (ditolak sistem) |
| No-show tercatat | 5,3% | Tercatat rapi, sehingga bisa dievaluasi |
| Porsi reservasi online | 0% | Naik |
| Waktu konfirmasi | belum ada data | Terukur dari aplikasi |

## Keterbatasan

- **Data dummy** yang disetujui owner: polanya representatif, tetapi tidak bisa dipakai sebagai klaim kinerja.
- **Cakupan:** satu nail artist, 8 bulan, dan belum memuat satu musim Idulfitri penuh.
- **Kelompok kecil:** perbandingan per kelompok (misalnya per kanal) masih berupa indikasi, karena rentang ketidakpastiannya lebar.
- **Durasi riil** hanya tercatat di 128 reservasi, sehingga usulan durasi masih perlu dikonfirmasi owner.
