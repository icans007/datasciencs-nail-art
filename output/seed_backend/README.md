# Seed data usaha untuk backend

Untuk `backend-nail-art-app/prisma/seed.ts`, yang saat ini masih menunggu `services.csv` dan `jam_operasional.csv`. Isi folder ini dibuat ulang otomatis dengan:

```bash
python3 scripts/clean.py && python3 scripts/buat_seed_backend.py && python3 scripts/validate_seed_backend.py
```

**Sifat data:** layanan, harga, dan jam operasional adalah **fakta usaha** dari owner. Hari libur nasional sebagian masih berstatus `perkiraan`. Folder ini tidak memuat data pelanggan.

## File

Setiap file tersedia dalam dua format. CSV dibuat UTF-8 tanpa BOM, pemisah koma, kosong = null, boolean `true`/`false`. JSON berisi isi yang sama, dengan `null` dan boolean asli, sehingga bisa langsung di-`import` di TypeScript.

### `services.csv` / `.json` → model `Service` (15 baris)
| Kolom | Ke kolom DB | Catatan |
|---|---|---|
| `service_code` | – | `S01`–`S15`. **Bukan kolom DB.** Dipakai untuk pemetaan ke data DS dan seed demo, serta sebagai kunci seed idempoten (atau cocokkan lewat `name`, yang dijamin unik di file ini) |
| `name` | `name` | ≤120 karakter |
| `description` | `description` | Kisaran harga dan catatan katalog; null bila tidak ada |
| `category` | `category` | snake_case: `manicure`, `pedicure`, `paket`, `gel_polish`, `nail_art`, `extension`, `tambahan` |
| `price` | `price` | Rupiah, integer. **Harga minimum** untuk layanan berkisaran (lihat keputusan di bawah) |
| `duration_minutes` | `duration_minutes` | Kelipatan 15 (lolos CHECK `services_duration_check`) |
| `image_url` | `image_url` | Kosong (foto portofolio belum ada) |
| `is_active` | `is_active` | Semua `true` |

### `jam_operasional.csv` / `.json` → model `BusinessHour` (7 baris)
| Kolom | Ke kolom DB | Catatan |
|---|---|---|
| `day_of_week` | `day_of_week` | 0 = Minggu … 6 = Sabtu |
| `day_name` | – | Bukan kolom DB, hanya untuk dibaca |
| `is_open` | `is_open` | Minggu `false` |
| `open_time`, `close_time` | sama | `HH:mm` WIB: 10:00–19:00 |
| `break_start`, `break_end` | sama | 12:00–13:00; **Jumat 11:30–13:00** (ibadah) |

Isinya menggantikan baris "closed" yang dibuat seed saat ini (`createMany … isOpen: false`). Perlu `upsert` per `day_of_week` karena kolom itu unik.

### `blocked_slots.csv` / `.json` → model `BlockedSlot` (10 baris)
| Kolom | Ke kolom DB | Catatan |
|---|---|---|
| `artist_id` | `artist_id` | Kosong = seluruh studio |
| `start_at`, `end_at` | sama | Satu hari penuh, `00:00+07:00` sampai `00:00+07:00` hari berikutnya |
| `reason` | `reason` | Nama libur nasional, atau "Tutup (keperluan pribadi)". Alasan pribadi owner sengaja tidak dirinci |
| `jenis`, `status_tanggal` | – | Bukan kolom DB: `libur_nasional`/`pribadi`, `pasti`/`perkiraan` |

Semua tanggal ada di masa lalu (Apr–Sep 2026), jadi hanya berguna sebagai riwayat untuk data demo. **Libur Des 2026–Jan 2027 belum ada.** Owner perlu menentukan hari tutup di sekitar demo, mis. 25 Des dan 1 Jan, lalu mengisinya lewat admin atau menambahkannya ke data.

## Keputusan yang perlu dikonfirmasi owner/tim
1. **Harga berkisaran.** Model hanya punya satu `price`. Usulan DS: `price` = harga minimum, dan kisaran ditulis di `description`. Akibatnya, `total_price` reservasi memakai harga minimum, sehingga harga akhir di studio bisa lebih tinggi. Alternatifnya, pakai harga maksimum atau harga tengah.
2. **Teks `description`.** Catatan katalog dirapikan seperlunya agar layak tampil (mis. "ext" → "extension", "kalau" → "jika"), tanpa mengubah maknanya.
3. **Durasi** mengikuti katalog owner. Validasi terhadap durasi riil (pertanyaan P2) menyusul di notebook analisis. Bila ada usulan perubahan, file ini diperbarui.

## Contoh pemakaian di `seed.ts` (saran, sesuaikan dengan konvensi repo backend)
```ts
import services from "../../datasciencs-nail-art/output/seed_backend/services.json" with { type: "json" };
import hours from "../../datasciencs-nail-art/output/seed_backend/jam_operasional.json" with { type: "json" };

for (const h of hours) {
  const { day_of_week, is_open, open_time, close_time, break_start, break_end } = h;
  const data = { isOpen: is_open, openTime: open_time, closeTime: close_time, breakStart: break_start, breakEnd: break_end };
  await prisma.businessHour.upsert({ where: { dayOfWeek: day_of_week }, update: data, create: { dayOfWeek: day_of_week, ...data } });
}
for (const s of services) {
  if (await prisma.service.findFirst({ where: { name: s.name } })) continue; // jangan timpa edit admin
  await prisma.service.create({ data: { name: s.name, description: s.description, category: s.category,
    price: s.price, durationMinutes: s.duration_minutes, imageUrl: s.image_url, isActive: s.is_active } });
}
```
Sebaiknya file disalin ke repo backend (mis. `prisma/data/`), bukan dibaca lewat path relatif lintas repo.

> Catatan: snippet di atas meng-`upsert` jam operasional, sehingga jam yang sudah diubah admin akan tertimpa setiap kali seed dijalankan. Bila itu tidak diinginkan, ganti dengan pola "buat bila belum ada" seperti pada layanan.
