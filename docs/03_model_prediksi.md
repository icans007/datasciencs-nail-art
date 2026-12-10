# Model Prediksi untuk Fitur Aplikasi: The Nail Palace

**Capstone Asah 2026 · Tim A26-CS032 · Data Science (Side Quest)**

> **DATA DUMMY** (292 reservasi Mar–Okt 2026, disetujui owner). Dokumen ini membuktikan metode dan menyiapkan integrasi. Angka metrik bukan performa produksi. Detail: [`notebooks/model_prediksi.ipynb`](../notebooks/model_prediksi.ipynb); serah-terima: [`output/model/README.md`](../output/model/README.md).

## Ringkasan

| # | Model | Fitur aplikasi | Baseline | Model terbaik (uji Sep–Okt) | Keputusan |
|---|---|---|---|---|---|
| 1 | Klasifikasi risiko reservasi tidak berjalan | Badge "perlu konfirmasi ulang" (admin) | Rasio kelas: PR-AUC 0,18 | LogReg/RF: PR-AUC 0,15–0,17, ROC-AUC < 0,5 | Ekspor siap, **tidak diaktifkan** (`siap_produksi=false`) |
| 2 | Regresi durasi riil | Usulan durasi slot layanan | Durasi katalog: MAE 9,3 mnt, 85% dalam ±15 | RF/Ridge: MAE 10,8–11,8 | Katalog dipertahankan; hanya **S05 90 → 105 menit** |
| 3 | Forecast reservasi harian | Penanda hari ramai di kalender | Rata-rata naif: MAE 0,99 | **Poisson (hari): MAE 0,90**, recall hari ramai 4/6 | **Dipakai** |

## Metode
- **Fitur hanya yang tersedia saat reservasi dibuat.** Harga dibayar, metode bayar, rating, status, dan catatan kejadian tidak dipakai. Riwayat customer hanya menghitung reservasi yang hari layanannya sudah lewat.
- **Split waktu:** latih ≤ 31 Agu, uji Sep–Okt. Pemilihan model memakai repeated K-fold (5×5) di data latih saja. Forecast dievaluasi walk-forward 8 minggu.
- **Metrik:** klasifikasi PR-AUC, ROC-AUC, Brier, recall/precision top-20%; regresi MAE, RMSE, % dalam ±15 menit; forecast MAE/RMSE harian dan recall/precision hari ramai.
- **Feature engineering diuji** dengan set fitur *dasar* vs *rekayasa* untuk setiap model. Hasilnya: tidak ada perbaikan yang berarti di ketiga model; tren + musim bahkan memperburuk forecast.

## Kenapa model 1 dan 2 kalah dari baseline
Pada data dummy, status gagal dan selisih durasi disisipkan dengan pola lemah terhadap fitur yang tersedia saat reservasi, dan data ujinya kecil (14 kasus gagal, 34 durasi). Melaporkan bahwa baseline lebih baik adalah hasil yang sah: aplikasi tidak menampilkan prediksi yang tidak bisa dipertanggungjawabkan.

## Integrasi (perlu tim Full-stack)
1. Backend: salin `risiko_reservasi_model.json`, pakai `skorRisiko()` (contoh TypeScript di README model), tambahkan `riskScore`/`needsReconfirm` di `GET /admin/bookings`. Badge mengikuti `siap_produksi`.
2. Seed `services`: pakai `usulan_menit` dari `durasi_rekomendasi.json` setelah owner menyetujui.
3. Frontend: warnai kalender dengan `prakiraan_kepadatan.json` (`ramai`/`normal`/`sepi`).
4. Setelah ±3 bulan data aplikasi: jalankan ulang `scripts/model_prediksi.py` dengan ekspor FR-15 dan cek gerbang aktivasi.
