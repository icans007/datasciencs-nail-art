# Data Science

> **Progres per 21 Nov 2026** (setelah dasbor, dataset pertanyaan, dan label v1.0)
> - Main Quest: **7/7 selesai**. Masih perlu direview tim, ada keputusan owner yang tertunda (lihat #5), dan seed belum diuji impor ke PostgreSQL.
> - Side Quest: **12/14 selesai**. Dasbor 4/5, data untuk model AI 4/4, model prediksi 4/5 (integrasi menunggu tim Full-stack).
>
> - Terakhir diverifikasi 21 Nov 2026:
>   - semua file bukti ada;
>   - validator 36/36, 24/24, 27/27, 28/28, dan tes dasbor 12/12 lulus;
>   - notebook tanpa error;
>   - review label 0/121 (belum diisi).
>
> Legenda: `[x]` selesai · `[ ]` belum · ⚠️ sebagian. Rencana: [PLAN_MAIN_QUEST.md](PLAN_MAIN_QUEST.md), [PLAN_SIDE_QUEST.md](PLAN_SIDE_QUEST.md).

## Main Quest (Minimum Viable Product) / Checklist Wajib

-   [x] Mengidentifikasi dan menganalisis bersama tim masalah UMKM yang
    akan diselesaikan dan menjelaskan peran data dalam solusi tersebut.
    - **Selesai.** Lihat [docs/01_masalah_dan_pertanyaan.md](docs/01_masalah_dan_pertanyaan.md) bagian 1–6 dan 8.
    - Isinya: profil, proses as-is, masalah dari interview beserta representasinya di data dummy, solusi to-be berdasarkan aplikasi yang sudah dibangun, 7 peran data, dan indikator keberhasilan.
    - Masih perlu direview bersama tim.
-   [x] Merumuskan pertanyaan bisnis yang dapat dijawab melalui analisis
    data.
    - **Selesai.** P1–P7 di [docs/01_masalah_dan_pertanyaan.md](docs/01_masalah_dan_pertanyaan.md) bagian 7.
    - Setiap pertanyaan memuat metrik, dugaan awal, dan keputusan untuk aplikasi.
-   [x] Melakukan seluruh tahapan pengolahan data (*data wrangling*).
    - **Selesai.** Tahapannya:
      - Assessing: `flag_kualitas` per baris.
      - Cleaning: `scripts/clean.py`. Format diseragamkan, tanggal diperbaiki, 8 duplikat dihapus, semua enum memakai snake_case.
      - Koreksi owner: `koreksi_owner.csv`.
      - Log: `output/log/`.
    - Ringkasan tahapan ini (v2 vs bersih) juga ditampilkan di notebook analisis, bagian 2.
-   [x] Mengolah dan menganalisis data untuk menjawab pertanyaan bisnis,
    disertai penjelasan proses dan hasilnya.
    - **Selesai.** Lihat [notebooks/analisis_reservasi.ipynb](notebooks/analisis_reservasi.ipynb).
    - Isinya: EDA, P1–P7 masing-masing dengan tabel, grafik, dan jawaban, uji sensitivitas, serta kesimpulan validasi parameter slot backend.
    - Grafik tersimpan di `reports/figures/`. Notebook bisa dijalankan lokal maupun di **Google Colab**.
-   [x] Menyajikan temuan dan rekomendasi yang mudah dipahami serta
    relevan dengan solusi tim.
    - **Selesai.** Lihat [docs/02_temuan_rekomendasi.md](docs/02_temuan_rekomendasi.md).
    - Isinya:
      - ringkasan 5 poin dan 7 temuan, masing-masing dengan grafik: angka → artinya → rekomendasi → fitur/PJ;
      - urutan tindak lanjut dan pengembangan lanjutan di luar scope;
      - cara evaluasi setelah aplikasi dipakai.
    - Keputusan owner yang tertunda: harga "mulai dari", durasi S05 105 menit, jeda 15 menit, libur Des–Jan.
-   [x] Menyediakan data atau hasil analisis dalam bentuk yang dapat
    digunakan oleh anggota tim lain, disertai penjelasan cara
    penggunaannya.
    - **Selesai (data).** CSV dan JSON per tabel ada di `output/`. README berisi cara menjalankan, konvensi format, dan kamus data.
    - Seed untuk backend aplikasi (`output/seed_backend/`) sudah sesuai model Prisma, lengkap dengan panduan serah-terima.
    - Hasil analisis untuk tim ada di `output/analisis/`: validasi parameter slot, durasi layanan, kepadatan hari×jam, skenario uji bentrok, dan baseline metrik.
    - Seed reservasi demo (`output/seed_demo/`) sesuai model `Booking` dan `BookingStatusHistory`, untuk `SEED_DEMO_BOOKINGS=true`, lengkap dengan README serah-terima dan contoh `seed.ts`.
    - Paket Google Colab (`scripts/buat_paket_colab.py`) memungkinkan anggota tim menjalankan notebook tanpa instalasi.
-   [x] Memeriksa ketepatan data dan hasil analisis sebelum digunakan
    dalam solusi akhir.
    - **Selesai.**
      - Data: `scripts/validate.py` lulus 36/36 cek, `validate_seed_backend.py` lulus 24/24, `validate_seed_demo.py` lulus 27/27 (diuji juga dengan kesalahan yang disisipkan), dan setiap perubahan tercatat di `output/log/perubahan.csv`.
      - Analisis: notebook bagian 5 memuat assert (angka = `ringkasan.json`, seed = katalog), uji sensitivitas, CI 95% untuk setiap rasio, dan daftar keterbatasan.
    - Konfirmasi owner baris per baris di `koreksi_owner.csv` tidak diperlukan untuk data dummy.
    - Belum: uji impor `seed_backend` dan `seed_demo` ke PostgreSQL bersama tim backend.

## Side Quest / Checklist Opsional (Nilai Tambah)

### Dasbor untuk Memantau Bisnis

-   [x] Mengembangkan dasbor interaktif menggunakan Streamlit atau
    teknologi visualisasi lain yang sesuai.
    - **Selesai.** Lihat [dashboard/](dashboard/README.md) (`.venv/bin/streamlit run dashboard/app.py`). Grafik Vega-Lite dengan tooltip.
    - 12 tes (`pytest dashboard/tests`) lulus, termasuk menjalankan app tanpa browser untuk setiap sumber data.
-   [x] Menampilkan indikator bisnis dan menyediakan filter yang relevan
    untuk membantu pengguna memahami kondisi bisnis.
    - **Selesai.**
      - KPI: reservasi, selesai, no-show rate, tingkat batal, reservasi online, pendapatan; definisinya sama dengan FR-10.
      - Filter: tanggal, status, kanal, kategori.
      - Grafik: tren mingguan, heatmap hari×jam, layanan, status per kanal, lead time.
-   [x] Menyediakan pembaruan data melalui unggahan file atau koneksi ke
    sumber data.
    - **Selesai.** Unggah CSV dengan format yang dikenali otomatis: ekspor admin aplikasi (FR-15), data dummy, atau seed demo. Bisa juga lewat variabel `DASBOR_CSV` untuk deploy.
-   [x] Memprioritaskan penggunaan data primer yang diperoleh langsung
    dari UMKM. Jika data primer tidak tersedia atau belum mencukupi,
    boleh menggunakan data dummy atau data publik yang sesuai dengan
    karakteristik data asli.
    - **Selesai.** Data primer tidak tersedia, jadi dipakai **data dummy yang disetujui owner**. Dasbor menampilkan keterangan sumber data di bawah judul. Cara pembuatan dan keterbatasannya ada di README › Sumber & keterbatasan data.
    - Begitu ada data asli, ekspor aplikasi bisa langsung diunggah.
-   [ ] Mengintegrasikan dasbor ke aplikasi web bersama tim Full-stack.
    - **Belum**, karena perlu tim fullstack. Usulan: deploy dasbor (Streamlit Cloud/Render), lalu pasang tautannya dari halaman admin. Owner mengunggah ekspor CSV, tanpa akses database. Detail di `dashboard/README.md`.

### Penyediaan Data untuk Model AI

-   [x] Menyepakati kebutuhan dan format data bersama tim Gen AI. Jika
    data primer tidak mencukupi, boleh menggunakan data dummy atau data
    publik. Penggunaan data dummy atau data publik harus diberi label
    yang jelas, disertai penjelasan sumber atau cara pembuatannya serta
    keterbatasan penggunaannya.
    - **Selesai (baseline).** Label **v1.0** disusun **sesuai project plan** (dokumen tim). Setiap label memuat aksi asisten, fakta yang diizinkan, dan asalnya. Formatnya CSV per split + `label.json` + `fakta_usaha.json`. Lihat [output/dataset_pertanyaan/](output/dataset_pertanyaan/README.md).
    - Data **sintetis**, berlabel jelas, lengkap dengan cara pembuatan dan keterbatasannya.
    - Penyesuaian oleh tim AI (Naufal, Bima) tetap bisa dilakukan lewat `scripts/label_pertanyaan.py`, dengan versi naik dan perubahan tercatat di `RIWAYAT_VERSI`.
-   [x] Melakukan pelabelan, transformasi, atau *feature engineering*
    sesuai kebutuhan model.
    - **Selesai.** 1.211 pertanyaan berlabel. Variasi gaya chat (singkatan, partikel, salah ketik) dibuat untuk ketahanan TF-IDF, dan teks dinormalisasi serta di-dedup.
    - Tertunda: **review label oleh anggota kedua** di `review_sampel.csv` (121 baris). Validator menghitung Cohen's kappa, dengan target ≥ 0,8.
-   [x] Menyusun kamus data (*data dictionary*) atau penjelasan isi
    dataset agar mudah digunakan.
    - **Selesai.**
      - Data reservasi: "Kamus data" di `README.md`, plus pemetaan kolom di `output/seed_backend/README.md` dan `output/seed_demo/README.md`.
      - Dataset pertanyaan: `output/dataset_pertanyaan/README.md` dan `label.json`.
-   [x] Menyiapkan pembagian data yang sesuai untuk *training* dan
    *testing* model serta mencegah kebocoran data (*data leakage*).
    - **Selesai.**
      - Split 72/14/14 **per kelompok parafrasa** (`group_id`), dengan near-duplicate digabung.
      - Validator memastikan tidak ada kelompok, teks, atau near-duplicate lintas split.
      - Test dikunci SHA-256. Panduan "fit TF-IDF hanya di train" dan `GroupKFold` ada di README dataset.

### Model Prediksi untuk Fitur Aplikasi

Dikerjakan Des 2026 (sebelumnya ditunda 21 Nov). Tiga model berbasis data reservasi, masing-masing untuk satu fitur aplikasi. Lihat [notebooks/model_prediksi.ipynb](notebooks/model_prediksi.ipynb), [docs/03_model_prediksi.md](docs/03_model_prediksi.md), dan [output/model/](output/model/README.md). Model klasifikasi pertanyaan tetap dikerjakan tim AI.

-   [x] Mengembangkan model *classification*, *regression*,
    *forecasting*, dan model lain yang sesuai kebutuhan fitur.
    - **Selesai.** Klasifikasi risiko reservasi tidak berjalan (badge admin), regresi durasi riil (usulan durasi slot), forecast reservasi harian (penanda hari ramai). Kode: `scripts/model_prediksi.py`.
-   [x] Melakukan *feature engineering* dan mengevaluasi pengaruhnya
    terhadap kinerja model.
    - **Selesai.** Lead time (log, mendadak), Sabtu/sore, harga & durasi katalog, riwayat customer anti-leakage, kata kunci desain, tren/musim/awal bulan. Setiap model diuji dengan set fitur *dasar* vs *rekayasa*; hasilnya tidak ada perbaikan berarti, dan untuk forecast justru memburuk.
-   [x] Menguji model pada data yang tidak digunakan untuk *training*
    dengan pembagian data dan metrik evaluasi yang sesuai.
    - **Selesai.** Split waktu (latih ≤ 31 Agu, uji Sep–Okt), CV 5×5 di data latih, walk-forward 8 minggu untuk forecast. Metrik: PR-AUC/ROC-AUC/Brier, MAE/RMSE/±15 menit, MAE harian + recall hari ramai. Tes anti-leakage di `tests/test_model_prediksi.py` (5/5 lulus).
-   [x] Membandingkan hasil model dan menjelaskan keterbatasannya jika
    menguji lebih dari satu model.
    - **Selesai.** Setiap model dibandingkan dengan baseline dan 2–4 model lain. Hanya forecast Poisson yang mengalahkan baseline (tipis); klasifikasi dan regresi kalah dari baseline sehingga tidak diaktifkan/hanya jadi pendukung keputusan. Keterbatasan: data dummy, data uji kecil, kanal WA/IG dilebur ke `online`.
-   ⚠️ Mengintegrasikan hasil prediksi ke aplikasi web bersama tim
    Full-stack.
    - **Sebagian.** Semua model diekspor sebagai JSON + contoh TypeScript (`output/model/README.md`), termasuk gerbang `siap_produksi`. Pemasangan di backend/frontend belum dilakukan bersama tim Full-stack.
