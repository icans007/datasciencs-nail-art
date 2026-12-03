# Rangkuman Project Plan – Capstone Asah 2026

## 1. Identitas Proyek

- **ID Tim:** A26-CS032
- **UMKM:** The Nail Palace
- **Bidang usaha:** Jasa nail art (studio kuku)
- **Judul use case:** *Reservasi Online Mandiri untuk Mengurangi Jadwal Bentrok dan Mempermudah Pengelolaan Reservasi di The Nail Palace*
- **Periode pengerjaan:** 20 November–17 Desember 2026

### Anggota dan peran

| Nama | Learning Path | Peran utama |
|---|---|---|
| Arief Darmawan | AI Full-Stack Developer | Pengembangan antarmuka dan alur aplikasi |
| Thoha Uzair Al-Hamdani | AI Full-Stack Developer | Reservasi, backend, dan pengelolaan jadwal |
| M. Ichsan Ali | Data Science Specialist | Pengolahan dan analisis dataset |
| Ashyfa Rosalia Putri A. | Data Science Specialist | Pengolahan data, dokumentasi, dan pengujian |
| Muhammad Naufal Arkan | Next-Gen AI Engineer | Pelatihan dan evaluasi model klasifikasi |
| Bima Satria Wahyudi | Next-Gen AI Engineer | Integrasi AI, API, dan koordinasi |

## 2. Ringkasan Eksekutif

Reservasi The Nail Palace masih dilakukan secara manual melalui WhatsApp dan Instagram. Cara ini berisiko menyebabkan jadwal bentrok, pesan terlewat, serta pertanyaan berulang tentang harga, jam operasional, lokasi, dan desain.

Tim akan membuat **MVP website reservasi** yang digunakan oleh pelanggan dan pemilik studio. Pelanggan dapat melihat katalog layanan dan harga, memilih slot kosong, serta mengirim reservasi secara mandiri. Pemilik dapat melihat jadwal terpusat dan memperbarui status reservasi.

Website juga dilengkapi asisten informasi untuk menjawab pertanyaan pelanggan. Asisten menggunakan model klasifikasi buatan tim dan jawaban generatif yang hanya boleh menggunakan fakta usaha yang diizinkan.

Manfaat yang ditargetkan adalah jadwal reservasi yang lebih terpusat, pencegahan pemesanan pada slot yang sama, serta akses informasi layanan yang lebih mudah. MVP hanya mencatat status pelanggan yang tidak hadir (*no-show*); proyek tidak menjanjikan bahwa jumlah ketidakhadiran akan berkurang.

## 3. Cakupan Proyek dan Fitur

### Alur utama pelanggan

1. Pelanggan membuka website.
2. Pelanggan melihat katalog layanan dan harga.
3. Jika diperlukan, pelanggan bertanya kepada asisten informasi.
4. Pelanggan memilih layanan, tanggal, dan slot yang tersedia.
5. Pelanggan mengisi data serta catatan desain.
6. Pelanggan mengirim reservasi.
7. Sistem menyimpan reservasi dan menutup slot yang dipilih.

### Alur utama pemilik

1. Pemilik masuk ke halaman admin.
2. Pemilik melihat jadwal reservasi terpusat.
3. Pemilik mengubah status reservasi menjadi:
   - Dikonfirmasi
   - Selesai
   - Dibatalkan
   - Tidak hadir

### Fitur wajib

| Fitur/hasil kerja | Indikator keberhasilan | Penanggung jawab |
|---|---|---|
| Katalog layanan dan harga | Informasi yang telah dikonfirmasi PIC tampil benar di ponsel dan desktop | Arief |
| Reservasi slot dan pencegahan slot ganda | Reservasi tersimpan; satu slot hanya menerima satu permintaan berhasil, termasuk saat diuji bersamaan | Thoha dan Arief |
| Jadwal dan status reservasi pemilik | Hanya admin yang dapat masuk; perubahan status tersimpan | Thoha dan Arief |
| Dataset pertanyaan dan analisis data | Dataset berversi, kamus data, label review, laporan wrangling, dan visual analisis tersedia | Ichsan dan Ashyfa |
| Model klasifikasi pertanyaan dan FastAPI | Dua model dibandingkan pada split dan metrik yang sama; model terpilih dapat dipanggil backend | Naufal dan Bima |
| Integrasi frontend, backend, dan layanan model | Alur utama dan asisten berjalan daring pada 10 Desember 2026 | Arief, Thoha, dan Bima |
| Pengujian, demo, dan dokumentasi | Laporan uji, umpan balik PIC, README, dan panduan penggunaan selesai | Bima, Ashyfa, dan seluruh anggota |

### Fitur tambahan

- Asisten jawaban generatif untuk informasi usaha.
- Jika API gagal, website menampilkan informasi statis dan pesan kegagalan yang jelas.
- Reservasi tetap dapat digunakan meskipun layanan asisten sedang gagal.

### Di luar cakupan proyek

Proyek ini **tidak** mencakup:
- DP atau pembayaran online.
- Pengingat otomatis.
- Integrasi WhatsApp atau Instagram.
- Rekap keuangan.
- Penggunaan data pelanggan asli.
- Pengelolaan jadwal beberapa nail artist.
- RAG (*Retrieval-Augmented Generation*).
- Dashboard bisnis interaktif.

### Hasil akhir yang dikumpulkan

- Aplikasi daring yang dapat dicoba.
- Kode sumber pada repositori privat.
- Skema basis data.
- Model klasifikasi dan API.
- Dataset beserta kamus data.
- Analisis Data Science.
- Perbandingan model.
- Laporan pengujian.
- Umpan balik PIC.
- README dan panduan penggunaan.

**Catatan perubahan use case:** Asisten informasi ditambahkan untuk memenuhi Main Quest tiga learning path dan membantu menjawab pertanyaan berulang yang ditemukan saat wawancara. Penambahan ini telah disetujui PIC, Hanifah Putri Fadillah, secara lisan; bukti tertulis menyusul. Asisten tidak membuat reservasi, mengubah jadwal, menetapkan harga, atau memastikan ketersediaan slot.

## 4. Jadwal Pengerjaan

| Periode | Fokus pekerjaan | Target hasil |
|---|---|---|
| **Minggu 1 (20–26 Nov 2026)** | Mengunci aturan slot dan izin data; membuat wireframe dan kontrak API; audit dataset dan definisi label; pelatihan baseline; membuat kerangka katalog dan reservasi; mulai unit test | Kontrak API dan baseline model siap ditinjau; katalog dan kerangka reservasi berjalan lokal |
| **Minggu 2 (27 Nov–3 Des 2026)** | Membangun reservasi, jadwal, dan status; membandingkan dua model; menyiapkan FastAPI daring; menyelesaikan analisis DS; integrasi asisten dan fitur generatif; deployment awal | Integrasi awal daring dan hasil perbandingan model tercatat |
| **Minggu 3 (4–10 Des 2026)** | Menyelesaikan integrasi; menguji slot bersamaan, akses, data, AI, dan kegagalan layanan; laporan kemajuan individu (4–6 Des) | Alur utama dan asisten berjalan daring pada 10 Desember 2026 |
| **Minggu 4 (11–17 Des 2026)** | Pengujian menyeluruh dan stabilisasi (11–13 Des); demo dan percobaan PIC serta umpan balik (14–16 Des); perbaikan, uji ulang, dan dokumentasi (16–17 Des) | MVP tervalidasi berdasarkan bukti aktual; laporan uji, README, dan panduan siap |

## 5. Teknologi, Sumber Daya, dan Data

| Teknologi/sumber daya | Fungsi dalam proyek | Catatan |
|---|---|---|
| Vue.js dan TailwindCSS | Antarmuka website | Perlu disiapkan; teknologi sumber terbuka |
| Node.js dan MySQL | REST API dan penyimpanan layanan, slot, reservasi, serta status | Koneksi basis data diuji sebelum akhir minggu 2 |
| Python dan scikit-learn | Praproses TF-IDF dan pelatihan dua model klasifikasi | Versi dan parameter dicatat |
| FastAPI | Menyediakan API model klasifikasi daring untuk backend | Kontrak API dan kontrol akses antarlayanan disepakati |
| Google Gemini API – `gemini-3.1-flash-lite` (free tier) | Menyusun jawaban dari fakta layanan yang diizinkan | Memiliki batas penggunaan; jika gagal, gunakan informasi statis dan pesan kegagalan |
| Data layanan, harga, jam operasional, portofolio, dan contoh jadwal anonim | Sumber informasi usaha | Memerlukan konfirmasi PIC; tidak menggunakan data pribadi pelanggan |
| Dataset pertanyaan berlabel | Pelatihan dan pengujian model | Data sintetis buatan tim; harus disebut sebagai dataset demo, bukan frekuensi pertanyaan nyata |
| GitHub privat | Penyimpanan kode dan histori kontribusi | Kunci API dan kata sandi tidak boleh disimpan di repositori |
| Render (Free) | Hosting website dan layanan backend | Memiliki batas sumber daya; filesystem tidak permanen dan layanan dapat tidur saat tidak ada trafik |
| Aiven for MySQL (Free tier) | Hosting basis data aplikasi | Paket gratis memiliki batas sumber daya dan dapat dinonaktifkan setelah tidak aktif |

### Alur teknis aplikasi

**Alur reservasi:**

`Pelanggan → Website (Vue.js + TailwindCSS) → REST API Node.js → pemeriksaan slot → MySQL → halaman admin`

Backend memeriksa ketersediaan slot dan menyimpan reservasi di MySQL dengan kendali keunikan slot agar tidak terjadi reservasi ganda. Pemilik mengelola jadwal dan status melalui halaman admin.

**Alur asisten informasi:**

`Pertanyaan pelanggan → Website → Backend → FastAPI (TF-IDF dan model klasifikasi) → label pertanyaan → fakta layanan yang diizinkan → API model generatif → jawaban di website`

Pertanyaan ambigu atau di luar konteks diarahkan ke informasi kontak. Jika FastAPI atau API generatif gagal, website menampilkan informasi statis dan pesan kegagalan. **Tanggal dan ketersediaan slot selalu bersumber dari MySQL, bukan dari model AI.**

### Model klasifikasi yang dibandingkan

Tim membandingkan dua pendekatan:
1. TF-IDF + Logistic Regression.
2. TF-IDF + LinearSVC.

Keduanya dievaluasi menggunakan pembagian data (*split*) dan metrik yang sama, dengan Macro F1 sebagai metrik utama. Precision, recall per kelas, confusion matrix, dan latensi juga dicatat. TF-IDF hanya di-*fit* pada data latih untuk menghindari kebocoran data.

## 6. Risiko dan Mitigasi

| Risiko/dampak | Cara menangani | Rencana cadangan |
|---|---|---|
| Penambahan scope asisten belum tercatat tertulis | Menyimpan bukti persetujuan PIC dan mencatat keputusan | Meminta arahan Tim Asah jika berbeda dari use case terdaftar |
| Data kurang atau bocor antar-split sehingga hasil model tidak valid | Audit data, label asal, kelompok parafrasa, dan proses split | Gunakan data sintetis terverifikasi serta laporkan keterbatasannya |
| Model/API generatif gagal atau kuota habis | Menguji dua model, input ambigu, dan kegagalan API | Tampilkan informasi statis; reservasi tetap berjalan; catat kegagalan |
| Slot ganda atau akses admin terbuka | Validasi server, pembatasan akses, kendali keunikan saat penyimpanan, dan uji permintaan bersamaan | Tunda rilis sampai tidak ada reservasi ganda |
| Deployment gagal atau demo tertunda | Deploy sejak minggu 2, uji akses eksternal, dan sepakati jadwal demo sejak minggu 1 | Sediakan buffer 18–20 Desember; video atau demo lokal hanya sebagai cadangan |
| Anggota berhalangan sehingga tugas tertunda | Pembaruan setiap hari kerja dan evaluasi mingguan | Alihkan beban kerja melalui rapat tim |

## 7. Rencana Pengujian

| Fitur yang diuji | Cara pengujian | Hasil yang diharapkan |
|---|---|---|
| Katalog layanan dan harga | Buka katalog di ponsel dan desktop; cocokkan dengan data yang dikonfirmasi PIC | Semua layanan dan harga tampil benar serta terbaca |
| Reservasi | Kirim formulir lengkap pada slot kosong; muat ulang halaman; coba data kosong dan format tidak valid | Reservasi tersimpan dan slot tertutup; input tidak valid ditolak dengan pesan jelas |
| Pencegahan slot ganda | Kirim dua permintaan bersamaan untuk slot yang sama; coba slot yang sudah terisi | Hanya satu permintaan berhasil; permintaan lain ditolak |
| Akses admin dan status | Coba akses tanpa login dan dengan kata sandi salah; ubah status setelah login | Akses tanpa autentikasi ditolak; perubahan status tersimpan |
| Model klasifikasi | Evaluasi dua model pada split yang sama; uji model terpilih pada test set terkunci | Macro F1, precision/recall per kelas, confusion matrix, dan latensi tercatat |
| Jawaban generatif | Ajukan pertanyaan per label dan bandingkan jawaban dengan fakta layanan; uji pertanyaan ambigu, di luar konteks, dan input kosong | Jawaban sesuai fakta; pertanyaan ambigu/di luar konteks diarahkan ke kontak; input kosong ditolak |
| Fallback kegagalan layanan | Simulasikan kegagalan FastAPI dan API generatif | Informasi statis dan pesan kegagalan tampil; kegagalan tidak dianggap berhasil; reservasi tetap berjalan |
| Uji kegunaan dan demo PIC | Minta PIC mencoba alur utama saat demo | Umpan balik aktual tercatat tanpa klaim dampak bisnis |

### Pencatatan hasil pengujian

Hasil pengujian dicatat di Google Sheets bersama tim dengan kolom:
- ID uji
- Fitur
- Langkah pengujian
- Input
- Hasil yang diharapkan
- Hasil aktual
- Status
- Penanggung jawab
- Tanggal
- Bukti

Bug dicatat sebagai GitHub Issues pada repositori privat dan ditautkan ke ID uji. Setelah masalah diperbaiki, fitur harus diuji kembali.

## 8. Poin Penting yang Perlu Dijaga

1. **Cegah reservasi ganda:** pemeriksaan slot harus dilakukan di backend dan basis data, bukan hanya di tampilan website.
2. **Lindungi halaman admin:** hanya pengguna yang berwenang yang boleh mengakses dan mengubah status reservasi.
3. **Jaga kualitas dataset:** dokumentasikan asal label, pisahkan data sintetis, dan hindari kebocoran antar-split.
4. **Batasi jawaban AI:** asisten hanya menyampaikan fakta layanan yang diizinkan dan tidak boleh mengarang harga atau ketersediaan.
5. **Siapkan fallback:** gangguan layanan AI tidak boleh menghentikan alur reservasi.
6. **Gunakan bukti pengujian:** catat hasil aktual, bug, perbaikan, dan uji ulang.
7. **Konfirmasi perubahan scope:** simpan bukti tertulis persetujuan PIC untuk penambahan asisten informasi.

---

*Rangkuman ini disusun berdasarkan dokumen Project Plan Capstone Asah 2026 tim A26-CS032 (13 halaman). Isi diringkas tanpa menambahkan fitur di luar cakupan dokumen.*
