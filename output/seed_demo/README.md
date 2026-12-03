# Seed reservasi DEMO untuk backend

> **Sumber data:** gabungan data reservasi yang disetujui owner dan reservasi tambahan yang mengikuti pola yang sama, dengan **nama dan nomor HP fiktif**. Tujuannya supaya aplikasi terlihat dan berjalan seperti studio yang sedang beroperasi saat demo ke PIC (14–16 Des 2026).

Dipakai untuk opsi `SEED_DEMO_BOOKINGS=true` di `backend-nail-art-app/prisma/seed.ts` (PRD 8.3). Seed ini membutuhkan [`../seed_backend/`](../seed_backend/) (layanan, jam operasional, libur) sudah di-seed lebih dulu.

## Membuat ulang, di hari seeding

```bash
python3 scripts/buat_seed_demo.py --hari-ini 2026-12-12      # isi dengan tanggal saat seed dimasukkan ke DB
python3 scripts/validate_seed_demo.py                         # 27 cek aturan aplikasi
```

**Kenapa `--hari-ini` penting:**
- Reservasi sebelum tanggal itu berstatus akhir (`completed` / `no_show` / `cancelled`), dan reservasi sesudahnya `confirmed` / `pending`.
- Kalau seed dimasukkan di tanggal yang berbeda dari `--hari-ini`, status akan terlihat janggal. Contohnya reservasi `confirmed` yang jadwalnya sudah lewat.
- Hasilnya deterministik (`--seed 2026`): perintah yang sama selalu menghasilkan data yang sama.

Opsi lain:
- `--hari-demo 2026-12-14,2026-12-15,2026-12-16`
- `--sampai 2027-01-15`: batas jadwal mendatang. Default-nya `--hari-ini` + 35 hari.

## Isi (dengan `--hari-ini 2026-11-21`)

| | Jumlah |
|---|---|
| Reservasi | 347 (completed 277, cancelled 32, no_show 16, confirmed 19, pending 3) |
| Riwayat status | 672 baris |
| Pelanggan fiktif | 205 |
| Asal | `dummy_v2` 295 · `sintetis_pola` 51 · `skenario_demo` 1 |

- **`dummy_v2`.** 292 reservasi dummy bersih disesuaikan dengan aturan aplikasi:
  - 14 digeser ke slot sah terdekat, karena bentrok, kurang jeda, atau melewati istirahat/jam tutup;
  - 5 dibuang, karena layanannya tidak diketahui;
  - 10 reservasi "dijadwalkan ulang" menjadi `cancelled` dengan alasan "Dijadwalkan ulang …", ditambah reservasi pengganti 7–14 hari kemudian.
- **`sintetis_pola`.** Mengisi 1 Nov sampai `--sampai` mengikuti pola data dummy: rata-rata per hari, jam mulai per hari, popularitas layanan, lead time, dan rasio batal/no-show. Jadwal mendatang hanya berisi reservasi yang secara wajar *sudah* dipesan pada `--hari-ini`, sesuai distribusi lead time. Akibatnya, makin jauh tanggalnya, makin sepi jadwalnya.
- **3 reservasi `pending` + `source = online`.** Contoh reservasi website yang menunggu konfirmasi, untuk demo alur konfirmasi dan notifikasi. Selebihnya `source = admin`, yaitu reservasi lama yang dicatat owner. Jadi dashboard akan menampilkan `online_booking_ratio` mendekati 0%, sesuai baseline.

## Skenario demo yang disiapkan

| Hari | Kondisi |
|---|---|
| **Senin 14 Des 2026** | Slot **15:00 Gel Polish Polos** sudah terisi (`skenario_demo`, `confirmed`). Saat demo, coba pesan layanan apa pun yang bertabrakan dengan 15:00–16:00 (+ jeda 15 menit): harus ditolak `409 SLOT_UNAVAILABLE` |
| 14–16 Des | Paling banyak 2 reservasi lain per hari, hanya sebelum 13:00. Siang–sore dikosongkan supaya owner bisa mencoba memesan (validator memastikan ≥4 slot kosong untuk layanan 60 menit) |

## File

| File | Model Prisma | Catatan |
|---|---|---|
| `reservasi.json` / `.csv` | `Booking` | Satu baris per reservasi |
| `booking_status_history.json` / `.csv` | `BookingStatusHistory` | Riwayat dari pembuatan sampai status akhir |
| `meta.json` | – | Parameter pembuatan, jumlah, penyesuaian, skenario demo |

### `reservasi` → `Booking`
| Kolom | Ke kolom DB | Catatan |
|---|---|---|
| `booking_code` | `booking_code` | `NP-YYYYMMDD-XXXX` (tanggal = hari layanan WIB, alfabet sama dengan `booking-code.ts`) |
| `status`, `source` | sama | Enum aplikasi. `pending` hanya untuk `online` |
| `service_code` | → `service_id` | **Bukan kolom DB.** Cari `services.id` lewat `name` yang sama di `seed_backend/services` (`service_name` disertakan) |
| – | `artist_id` | Isi dengan satu-satunya artist (Owner) |
| `start_at`, `end_at` | sama | ISO 8601 +07:00; `end − start` = durasi layanan |
| `customer_name`, `customer_phone` | sama | Fiktif. HP berpola **`+628000000XXXX`**, lolos `normalizePhone`, tetapi tidak merujuk orang sungguhan, jadi tautan pengingat WhatsApp aman |
| `customer_note`, `reference_image_url` | sama | Catatan customer dari data dummy; foto kosong |
| `total_price` | sama | = `price` layanan (snapshot) |
| `cancel_reason` | sama | Wajib untuk `cancelled` |
| `admin_note` | sama | Catatan internal dari dummy (mis. "lupa tf, bayar besok") dan penanda skenario demo |
| `confirmed_at`, `created_at` | sama | `created_at` harus diisi eksplisit, karena default DB adalah `now()` |
| `asal`, `id_sumber`, `service_name` | – | Bukan kolom DB: asal data dan ID reservasi dummy v2 (`BK-xxxx`) |

### `booking_status_history` → `BookingStatusHistory`
| Kolom | Ke kolom DB | Catatan |
|---|---|---|
| `booking_code` | → `booking_id` | Cari lewat `bookings.booking_code` |
| `from_status`, `to_status` | sama | `null` → status awal. Transisi sesuai FR-07 |
| `changed_by` | sama | `"owner"` = id admin owner (dari `ADMIN_SEED_EMAIL`); `null` = customer/sistem |
| `changed_at`, `reason` | sama | |

## Yang dijamin `validate_seed_demo.py` (27 cek)
- **Lolos EXCLUDE constraint dan aturan slot aplikasi:**
  - tidak ada tumpang tindih atau jeda < 15 menit antar reservasi yang menempati slot (lebih ketat dari constraint DB);
  - semua di jam buka, grid 30 menit, tidak melewati istirahat atau jam tutup, dan bukan hari tutup/libur.
- **Konsistensi waktu:**
  - `created_at` < `start_at` dan ≤ waktu patokan, lead time ≤ 60 hari;
  - status akhir hanya untuk jadwal yang sudah lewat, dan status aktif hanya untuk jadwal mendatang.
- **Konsistensi data:**
  - riwayat status valid dan berakhir di status reservasi;
  - `confirmed_at` dan `cancel_reason` terisi sesuai aturan;
  - harga = harga layanan, durasi = durasi layanan, format kode booking dan nomor HP benar.
- **Kesiapan demo:** slot kosong tersedia di hari demo, dan slot skenario terisi.

## Contoh pemakaian di `seed.ts` (saran, sesuaikan dengan konvensi repo backend)
```ts
if (process.env.SEED_DEMO_BOOKINGS === "true" && (await prisma.booking.count()) === 0) {
  const artist = await prisma.artist.findFirstOrThrow();
  const owner = await prisma.admin.findFirstOrThrow({ where: { role: "owner" } });
  const serviceId = new Map((await prisma.service.findMany()).map((s) => [s.name, s.id]));
  const ids = new Map<string, string>();
  for (const r of reservasi) {
    const b = await prisma.booking.create({ data: {
      bookingCode: r.booking_code, status: r.status, source: r.source,
      serviceId: serviceId.get(r.service_name)!, artistId: artist.id,
      startAt: new Date(r.start_at), endAt: new Date(r.end_at),
      customerName: r.customer_name, customerPhone: r.customer_phone, customerNote: r.customer_note,
      totalPrice: r.total_price, cancelReason: r.cancel_reason, adminNote: r.admin_note,
      confirmedAt: r.confirmed_at ? new Date(r.confirmed_at) : null, createdAt: new Date(r.created_at),
    } });
    ids.set(r.booking_code, b.id);
  }
  await prisma.bookingStatusHistory.createMany({ data: riwayat.map((h) => ({
    bookingId: ids.get(h.booking_code)!, fromStatus: h.from_status, toStatus: h.to_status,
    changedBy: h.changed_by === "owner" ? owner.id : null, changedAt: new Date(h.changed_at), reason: h.reason,
  })) });
}
```
Catatan:
- Seed hanya berjalan bila tabel `bookings` masih kosong, supaya data yang sudah diubah admin tidak tertimpa.
- Setelah seed, scheduler notifikasi akan membuat pengingat untuk reservasi `pending` dan `confirmed` yang dekat. Ini justru berguna untuk demo.
- **Jangan** aktifkan `SEED_DEMO_BOOKINGS` di lingkungan produksi yang dipakai owner sungguhan.
