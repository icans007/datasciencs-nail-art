# Dataset Pertanyaan Customer Berlabel (SINTETIS)

Untuk model klasifikasi pertanyaan di **asisten informasi** website The Nail Palace: TF-IDF + Logistic Regression vs LinearSVC, dikerjakan tim AI (Naufal, Bima) sesuai project plan.

> **Dataset demo (sintetis)**, sesuai project plan. Semua pertanyaan ditulis tim Data Science, karena chat asli memuat data pribadi customer. Proporsi label adalah hasil desain. Topiknya mengikuti pertanyaan berulang yang disebut owner saat interview (9 Okt 2026): harga, jam buka, lokasi, desain, dan jadwal.

> 🏷️ **Label v1.0: baseline sesuai project plan A26-CS032**, disusun tim DS. **Tim AI dapat menyesuaikan**: edit `scripts/label_pertanyaan.py`, naikkan `VERSI_LABEL`, catat perubahannya di `RIWAYAT_VERSI`, lalu jalankan ulang generator.

## Ringkasan

| | |
|---|---|
| Jumlah | **1.211** pertanyaan, 11 label, dari 211 kalimat dasar (210 kelompok split) |
| Split | train **875** (72%) · val **172** (14%) · test **164** (14%). **Test dikunci** dengan SHA-256 di `meta.json` |
| Bahasa | Bahasa Indonesia gaya chat: singkatan (brp, gmn, bs), partikel (kak, min, ya, dong), salah ketik ringan, huruf besar/kecil |
| Data pribadi | Tidak ada (dicek otomatis: pola nomor HP dan email) |

## Membuat ulang & memvalidasi
```bash
python3 scripts/buat_dataset_pertanyaan.py          # --seed 2026 --varian 8 (deterministik)
python3 scripts/validate_dataset_pertanyaan.py      # 28 cek
```

## Label v1.0 (`label.json`)

Label diturunkan dari project plan. Alurnya: `pertanyaan → label → fakta layanan yang diizinkan → jawaban generatif`. Pertanyaan ambigu atau di luar konteks diarahkan ke kontak. Asisten **tidak** membuat reservasi, mengubah jadwal, menetapkan harga, atau memastikan slot. Topiknya diambil dari pertanyaan berulang di interview. Setiap label memuat **aksi asisten**, **bagian fakta** di `fakta_usaha.json` yang boleh dipakai, dan **asal label**.

| Label | Definisi | Aksi asisten | Bukan (batas) | Asal |
|---|---|---|---|---|
| `harga` | Harga, tarif, kisaran biaya | `jawab_dari_fakta` (harga katalog "mulai dari") | Metode bayar → `pembayaran` | Interview: ditanyakan berulang |
| `layanan_desain` | Jenis layanan/desain yang tersedia | `jawab_dari_fakta` | Harga → `harga`; lama → `durasi`; cara pesan → `cara_reservasi` | Interview: katalog & foto dikirim manual |
| `durasi` | Lama pengerjaan, estimasi selesai | `jawab_dari_fakta` | Jam buka → `jam_operasional`; slot → `cara_reservasi` | Katalog layanan |
| `jam_operasional` | Jam buka/tutup/istirahat, hari buka, libur | `jawab_dari_fakta` | Slot tanggal tertentu → `cara_reservasi` | Interview: ditanyakan berulang |
| `lokasi` | Alamat, arah, parkir, patokan | `jawab_dari_fakta` | | Interview: ditanyakan berulang |
| `cara_reservasi` | Cara memesan, ketersediaan slot, ingin reservasi | `arahkan_ke_reservasi` (slot dari `GET /availability`) | Reservasi yang sudah ada → `cek_ubah_batal` | Use case + project plan |
| `cek_ubah_batal` | Cek status, batal, jadwal ulang | `arahkan_ke_cek_reservasi` | Reservasi baru → `cara_reservasi` | Backend FR-05 + project plan |
| `pembayaran` | Metode bayar, DP, bukti transfer | `jawab_dari_fakta` | Besaran harga → `harga` | Interview: bayar di tempat |
| `perawatan_keluhan` | Keluhan hasil, garansi, perawatan | `jawab_dari_fakta` + kontak | | Interview: keluhan lewat WhatsApp |
| `sapaan` | Sapaan, terima kasih, salam penutup | `balas_sapaan` | Sapaan + pertanyaan → label pertanyaannya | Pola chat |
| `di_luar_konteks` | Di luar konteks atau ambigu (mis. "info", "bisa?") | `arahkan_ke_kontak` | Layanan yang tidak tersedia (eyelash) → `layanan_desain` | Project plan |

**Fallback:** kalau keyakinan model rendah, perlakukan sebagai `di_luar_konteks`. Input kosong ditolak sebelum masuk ke model. Ini sesuai skenario uji di project plan ("ambigu, di luar konteks, input kosong").

**Aturan penting untuk asisten** (dari project plan):
- **Ketersediaan slot dan tanggal selalu diambil dari backend** (`GET /availability`), bukan dari model. Label `cara_reservasi` hanya memicu jawaban "cek dan pesan lewat halaman reservasi".
- Pertanyaan yang ambigu atau di luar konteks diarahkan ke kontak studio.

## File

| File | Isi |
|---|---|
| `pertanyaan.csv` | Seluruh data + kolom `split` |
| `train.csv`, `val.csv`, `test.csv` | `id, teks, label, group_id` per split |
| `label.json` | Versi, status, riwayat versi, aksi asisten, fallback, serta definisi, batas, fakta, dan asal setiap label |
| `fakta_usaha.json` | **Fakta yang boleh disampaikan asisten** per label (katalog, harga mulai, durasi, jam, libur, cara reservasi, cek/batal, pembayaran). Nilai `PERLU_DIISI_OWNER` (alamat, rekening, nomor WA, garansi) harus diisi owner; sebelum itu asisten mengarahkan ke kontak |
| `review_sampel.csv` | 121 baris (±10% per label) untuk **review label oleh anggota kedua** |
| `potensi_ambigu.csv` | Pasangan teks mirip (Jaccard ≥ 0,75) berlabel berbeda, untuk ditinjau. Saat ini kosong |
| `meta.json` | Jumlah, per label/split, checksum, teks yang dibuang, seed |

### Kamus data `pertanyaan.csv`
| Kolom | Tipe | Arti |
|---|---|---|
| `id` | string | `Q0001`… (urut split → label) |
| `teks` | string | Pertanyaan customer (sintetis) |
| `label` | enum | Salah satu dari 11 label |
| `split` | enum | `train` / `val` / `test` |
| `group_id` | string | Kalimat dasar asal (`harga-03`). Semua parafrasanya memiliki `group_id` yang sama |
| `split_group` | string | Unit split: `group_id` yang digabung bila ada near-duplicate (Jaccard 3-gram ≥ 0,9) |
| `sumber` | enum | `manual` (kalimat dasar tulisan tim) / `template_variasi` (slot terisi + variasi gaya) |
| `layanan_ref` | string | Kode layanan (`S01`–`S15`) bila kalimat menyebut layanan; kosong bila tidak |
| `jenis_data` | string | Selalu `sintetis` |

## Cara pembuatan
1. **Kalimat dasar.** 14–20 per label, dan 30–31 untuk `sapaan`/`di_luar_konteks` yang variasinya ringan. Semuanya ditulis tim DS, ada di `scripts/label_pertanyaan.py`.
2. **Isi slot:**
   - `{layanan}` diisi dari katalog **dan variasi penulisan nyata dari data dummy** (mis. "gel polos", "art full set", "catEye", "sambung kuku");
   - `{hari}`, `{jam}`, `{bayar}` diisi dari daftar tetap.
3. **Variasi gaya chat** (8 varian per kalimat dasar): singkatan, sapaan/partikel, salah ketik ringan, huruf besar, tanda baca. Label `sapaan` dan `di_luar_konteks` hanya diberi variasi ringan, supaya maknanya tidak berubah (mis. "tes" + "makasih" malah menjadi sapaan).
4. **Normalisasi & dedup.** Duplikat persis dibuang. Teks yang sama dengan label berbeda, atau kosong setelah normalisasi, juga dibuang (tercatat di `meta.json`).
5. **Anti-leakage:**
   - near-duplicate dalam label digabung ke satu `split_group`;
   - split 70/15/15 **per `split_group`**, distratifikasi per label.

   Hasilnya, **test hanya berisi kalimat dasar yang tidak pernah dilihat saat latih**.

### Yang dijamin validator (28 cek)
- **Kebocoran:** tidak ada `group_id`/`split_group` yang muncul di dua split, tidak ada teks sama di dua split, dan tidak ada near-duplicate lintas split.
- **Keseimbangan:** rasio label terbanyak/tersedikit ≤ 2 (sekarang 146 vs 82), dan setiap label punya ≥ 8 baris di test.
- **Integritas:** checksum `train`/`val`/`test` cocok dengan `meta.json`, dan tidak ada nomor HP atau email.

**Cek kewajaran.** Pengklasifikasi sederhana 1-tetangga-terdekat (kemiripan huruf, tanpa model) mendapat akurasi test **38%**. Angka rendah ini menunjukkan test tidak bisa ditebak dari kemiripan permukaan, artinya tidak bocor. Model TF-IDF berbasis kata diharapkan jauh lebih tinggi. Kebingungan terbanyak ada di `durasi` ↔ `harga` ↔ `layanan_desain`, karena kalimatnya sama-sama menyebut nama layanan.

## Review label (wajib sebelum dipakai final)
1. Anggota kedua (mis. Ashyfa) mengisi kolom `label_review` di `review_sampel.csv` **tanpa melihat kolom `label`**, kalau perlu dengan menyembunyikan kolom itu. Kolom `catatan` diisi bila ragu.
2. Jalankan `python3 scripts/validate_dataset_pertanyaan.py`. Validator menghitung **kesepakatan dan Cohen's kappa**, dengan target ≥ 0,8.
3. Kalau ada ketidaksepakatan, perbaiki definisi atau kalimat dasar di `scripts/label_pertanyaan.py`, lalu bangun ulang dataset dan naikkan `VERSI_LABEL`.

`review_sampel.csv` tidak ditimpa saat generator dijalankan ulang. Kalau dataset berubah, hapus file itu supaya sampel baru dibuat. Validator akan memberi tahu bila ID atau labelnya sudah tidak cocok.

## Cara pakai untuk tim AI
```python
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score

D = "output/dataset_pertanyaan"
train, val = pd.read_csv(f"{D}/train.csv"), pd.read_csv(f"{D}/val.csv")
vec = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True)
X_train = vec.fit_transform(train.teks)          # fit HANYA pada train (cegah leakage)
X_val = vec.transform(val.teks)
clf = LogisticRegression(max_iter=2000, class_weight="balanced").fit(X_train, train.label)
print(f1_score(val.label, clf.predict(X_val), average="macro"))
# Pilih model/parameter dengan val. test.csv hanya dipakai SEKALI di akhir (checksum di meta.json).
```
- Pertimbangkan TF-IDF karakter (`analyzer="char_wb", ngram_range=(3, 5)`) karena data memuat singkatan dan salah ketik.
- Kalau mau cross-validation di train, pakai **`GroupKFold` dengan `group_id`**, supaya parafrasa dari kalimat dasar yang sama tidak terpisah ke fold berbeda.
- Gunakan threshold keyakinan: kalau probabilitas tertinggi rendah, perlakukan sebagai `di_luar_konteks` dan arahkan ke kontak.

## Keterbatasan
- **Sintetis.** Gaya bahasanya ditulis tim, sehingga bisa berbeda dari cara customer sungguhan bertanya. Kinerja di test **tidak sama** dengan kinerja di dunia nyata.
- **Satu label per pertanyaan.** Pertanyaan ganda ("harga gel berapa dan buka jam berapa?") belum dicakup.
- **Variasi terbatas.** Hanya 14–31 kalimat dasar per label, sehingga keragaman maknanya terbatas. Tambahkan kalimat dasar bila model kesulitan di label tertentu.
- **Fakta belum lengkap.** Sebagian fakta (alamat, rekening, kontak, garansi) masih `PERLU_DIISI_OWNER`.
