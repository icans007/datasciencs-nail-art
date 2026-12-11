# Model Prediksi: Serah-Terima ke Tim Full-stack

> **DATA DUMMY** (292 reservasi disetujui owner, Mar–Okt 2026). Dibuat oleh `scripts/model_prediksi.py`; proses dan evaluasi ada di [`notebooks/model_prediksi.ipynb`](../../notebooks/model_prediksi.ipynb), ringkasan di [`docs/03_model_prediksi.md`](../../docs/03_model_prediksi.md).

Semua model diekspor sebagai **JSON**, jadi backend Node/TypeScript tidak butuh runtime Python.

| File | Fitur aplikasi | PJ (usulan) | Status |
|---|---|---|---|
| `risiko_reservasi_model.json` | Badge "perlu konfirmasi ulang" di daftar reservasi admin | Backend + frontend admin | Integrasi siap; **jangan dinyalakan** selama `siap_produksi = false` |
| `durasi_rekomendasi.json` / `.csv` | Usulan `services.duration_minutes` | Backend (seed) + owner | Hanya S05 90 → 105 menit (perlu persetujuan owner) |
| `prakiraan_kepadatan.json` | Penanda hari ramai/normal/sepi di kalender reservasi | Frontend | Siap dipakai sebagai data demo |
| `metrik_model.json` | Bukti evaluasi semua model | Seluruh tim | — |
| `forecast_evaluasi.csv` | Prediksi vs aktual walk-forward (8 minggu) | DS | — |

## 1. Skor risiko reservasi (`risiko_reservasi_model.json`)

Logistic Regression. Fitur dihitung dari data yang sudah ada di tabel `Booking`, `Service`, dan riwayat customer:

```ts
// backend: src/lib/riskScore.ts
import spec from "./risiko_reservasi_model.json";

type Fitur = {
  log_jeda: number; pesan_mendadak: number; is_sabtu: number; sore: number;
  harga_katalog_rb: number; kunjungan_sebelumnya: number; pelanggan_baru: number;
  pernah_gagal: number; kategori: string; sumber: "online" | "admin";
};

export function fiturDariBooking(b: { createdAt: Date; startAt: Date; source: string },
                                 s: { category: string; price: number },
                                 riwayat: { selesaiAtauGagal: number; gagal: number }): Fitur {
  const jedaHari = Math.max(0, Math.floor((+b.startAt - +b.createdAt) / 86_400_000));
  const jamWIB = (b.startAt.getUTCHours() + 7) % 24;            // Asia/Jakarta
  const hariWIB = new Date(+b.startAt + 7 * 3_600_000).getUTCDay();
  return {
    log_jeda: Math.log1p(jedaHari), pesan_mendadak: jedaHari <= 1 ? 1 : 0,
    is_sabtu: hariWIB === 6 ? 1 : 0, sore: jamWIB >= 15 ? 1 : 0,
    harga_katalog_rb: s.price / 1000,
    kunjungan_sebelumnya: riwayat.selesaiAtauGagal,          // booking customer yang startAt < createdAt booking ini
    pelanggan_baru: riwayat.selesaiAtauGagal === 0 ? 1 : 0,
    pernah_gagal: riwayat.gagal > 0 ? 1 : 0,                  // cancelled / no_show sebelumnya
    kategori: s.category, sumber: b.source === "admin" ? "admin" : "online",
  };
}

export function skorRisiko(x: Fitur): number {
  let z = spec.intercept;
  for (const [k, v] of Object.entries(spec.numerik)) z += v.coef * ((x as any)[k] - v.mean) / v.std;
  for (const [k, peta] of Object.entries(spec.kategori)) z += (peta as Record<string, number>)[(x as any)[k]] ?? 0;
  return 1 / (1 + Math.exp(-z));
}

export const perluKonfirmasi = (x: Fitur) =>
  spec.siap_produksi && skorRisiko(x) >= spec.ambang_badge;
```

- Usulan API: tambahkan `riskScore` dan `needsReconfirm` pada respons `GET /admin/bookings` (hanya admin; jangan tampilkan ke customer).
- Skor adalah **peringkat**, bukan peluang (model dilatih dengan `class_weight=balanced`).
- Implementasi referensi Python: `skor_dari_json()` di `scripts/model_prediksi.py`. Tes `tests/test_model_prediksi.py` memastikan hasilnya sama dengan scikit-learn (selisih < 1e-4).
- Pada data dummy model **tidak** mengalahkan baseline di data uji, sehingga `siap_produksi = false` dan `perluKonfirmasi()` selalu `false`. Flag ini berubah otomatis bila model dilatih ulang dengan data aplikasi dan lolos gerbang.

## 2. Durasi layanan (`durasi_rekomendasi.json`)

| Kolom | Isi |
|---|---|
| `durasi_katalog` | durasi saat ini |
| `n_data_riil` | jumlah reservasi dengan durasi asli |
| `rata_selisih_riil` | rata-rata (riil − katalog), menit |
| `prediksi_model` | prediksi Ridge (menit) |
| `usulan_menit` | durasi yang diusulkan, kelipatan 15 dan tidak pernah di bawah katalog |
| `status` | `usul_naik` / `tetap` / `pantau (n<10)` |

Backend cukup memakai `usulan_menit` saat membuat seed `services` **setelah owner setuju**.

## 3. Prakiraan kepadatan (`prakiraan_kepadatan.json`)

```json
{ "tanggal": "2026-11-07", "hari": "Sabtu", "prakiraan_reservasi": 2.55, "tingkat": "ramai" }
```

Frontend dapat mewarnai tanggal di kalender berdasarkan `tingkat`. Horizon: dari hari setelah `dibuat_dari_data_sampai` sampai `berlaku_sampai` (akhir bulan ke-3 dari tanggal script dijalankan). Tanggal yang tidak ada di file = hari tutup (Minggu/libur) atau di luar horizon, jadi tampilkan tanpa penanda. Di produksi dijalankan ulang tiap minggu (cron/GitHub Actions) dari ekspor FR-15 supaya horizon ikut maju.

## Memperbarui
```bash
.venv/bin/python scripts/model_prediksi.py   # tulis ulang semua file di folder ini
.venv/bin/pytest tests                       # cek anti-leakage & konsistensi ekspor
```
