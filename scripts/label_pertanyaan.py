"""Konfigurasi label dataset pertanyaan customer — BASELINE v1.0 sesuai project plan A26-CS032.

Label disusun tim DS dari project plan (alur: pertanyaan → label → fakta layanan yang diizinkan → jawaban
generatif; ambigu/di luar konteks → kontak; asisten tidak membuat reservasi, mengubah jadwal, menetapkan harga,
atau memastikan slot) dan dari pertanyaan berulang di interview. Tim AI dapat menyesuaikan: ubah di sini,
naikkan VERSI_LABEL, catat di RIWAYAT_VERSI, lalu jalankan ulang scripts/buat_dataset_pertanyaan.py.

Ubah label/definisi/kalimat dasar di sini, lalu jalankan ulang scripts/buat_dataset_pertanyaan.py.
Placeholder di kalimat dasar: {layanan} {hari} {jam} {bayar}
Setiap kalimat dasar = satu kelompok parafrasa (group_id) = satu unit split train/val/test.
"""

VERSI_LABEL = "v1.0"
STATUS_LABEL = "Baseline sesuai project plan (disusun DS); tim AI dapat menyesuaikan"
RIWAYAT_VERSI = [
    {"versi": "v1.0", "tanggal": "2026-11-21", "oleh": "Tim DS",
     "perubahan": "Baseline 11 label sesuai project plan; 'lainnya' diganti 'di_luar_konteks'; "
                  "ditambah aksi_asisten, fakta, dan asal per label."},
]
# Aksi asisten per label (project plan: asisten hanya menyampaikan fakta yang diizinkan, tidak membuat
# reservasi/mengubah jadwal/menetapkan harga/memastikan slot; ambigu & di luar konteks → kontak).
AKSI = {
    "jawab_dari_fakta": "Jawaban generatif HANYA dari fakta_usaha.json bagian `fakta`; tidak boleh mengarang.",
    "arahkan_ke_reservasi": "Arahkan ke halaman reservasi; ketersediaan slot selalu dari backend (GET /availability), bukan model.",
    "arahkan_ke_cek_reservasi": "Arahkan ke halaman cek reservasi (kode booking + no HP); jadwal ulang lewat kontak studio.",
    "balas_sapaan": "Balas sapaan singkat lalu tawarkan bantuan.",
    "arahkan_ke_kontak": "Tidak menjawab isi; arahkan ke kontak studio (WhatsApp/Instagram).",
}

# Sinonim layanan: nama katalog + variasi penulisan nyata dari kolom `layanan_asli` data dummy v2.
LAYANAN = {
    "S01": ["manicure basic", "manicure", "mani basic", "manicure biasa"],
    "S02": ["pedicure basic", "pedicure", "pedi", "pedicure biasa"],
    "S03": ["manicure pedicure", "mani pedi", "paket mani pedi", "manicure+pedicure"],
    "S04": ["gel polish", "gel polos", "gel polish polos", "gelpolish", "kutek gel"],
    "S05": ["nail art simple", "gel art simple", "gel + art simple", "gel art dikit"],
    "S06": ["nail art full", "art full set", "gel art full", "full art"],
    "S07": ["french tip", "french", "ombre", "ombre pink"],
    "S08": ["nail extension", "extension", "ext", "sambung kuku", "soft gel extension"],
    "S09": ["extension + art", "ext + art", "sambung kuku + art", "extension nail art"],
    "S10": ["refill extension", "refill", "isi ulang ext", "refill ext"],
    "S11": ["cat eye", "chrome", "cateye", "magnet"],
    "S12": ["remove gel", "lepas gel", "copot gel"],
    "S13": ["remove extension", "lepas ext", "copot extension"],
    "S14": ["nail repair", "perbaikan kuku", "repair kuku", "benerin kuku patah"],
    "S15": ["paket wisuda", "paket bridal", "paket pengantin", "kuku buat wisuda"],
}
HARI = ["senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu", "besok", "hari ini", "weekend"]
JAM = ["jam 10", "jam 1 siang", "jam 3 sore", "jam 4", "jam 5 sore", "jam 7 malam", "pagi", "sore"]
BAYAR = ["qris", "transfer", "tf", "cash", "tunai", "debit", "ovo", "gopay", "shopeepay"]

LABEL = {
    "harga": {
        "aksi": "jawab_dari_fakta", "fakta": "harga",
        "asal": "Interview: harga ditanyakan berulang di WhatsApp; project plan: asisten tidak menetapkan harga, hanya menyampaikan harga katalog.",
        "definisi": "Menanyakan harga, tarif, kisaran biaya, atau total biaya layanan.",
        "bukan": "Cara membayar/metode bayar → `pembayaran`. Promo kerja sama/endorse → `lainnya`.",
        "dasar": [
            "berapa harga {layanan}?", "harga {layanan} berapa ya?", "{layanan} berapaan kak?",
            "kisaran harga {layanan} berapa?", "pricelist dong kak", "boleh minta daftar harga?",
            "{layanan} mulai dari berapa?", "kalau {layanan} plus remove gel jadi berapa?",
            "ada harga promo buat {layanan}?", "harga paling murah layanan apa ya?",
            "biaya {layanan} untuk kuku panjang beda ga?", "nail art per jari berapa?",
            "tarif {layanan} sekarang berapa kak", "minta list harga semua layanan",
            "{layanan} di sini mahal ga kak?", "total {layanan} sama nail art full berapa",
            "berapa ongkos {layanan}", "harga charm 3D tambah berapa?", "harga nya berapa kak buat {layanan}",
            "budget 150 ribu dapet apa aja?",
        ],
    },
    "layanan_desain": {
        "aksi": "jawab_dari_fakta", "fakta": "layanan_desain",
        "asal": "Interview: layanan & foto desain dikirim satu per satu; katalog adalah fitur wajib.",
        "definisi": "Menanyakan jenis layanan atau desain yang tersedia, termasuk apakah layanan tertentu ada atau bisa dibuat.",
        "bukan": "Harga layanan → `harga`. Lama pengerjaan → `durasi`. Cara memesan → `cara_reservasi`.",
        "dasar": [
            "layanan nya apa aja kak?", "bisa {layanan} ga?", "ada {layanan}?", "bisa bikin desain karakter?",
            "bisa request desain sesuai foto pinterest?", "ada katalog desain nail art?",
            "bisa nail art 3D pake charm?", "terima {layanan} untuk kuku pendek?", "bisa extension kotak atau almond?",
            "ada warna nude atau maroon?", "bisa custom desain buat wisuda?", "bisa sekalian pedicure juga?",
            "bisa bawa referensi desain sendiri?", "ada glitter atau cat eye?", "boleh liat contoh hasil {layanan}?",
            "bedanya {layanan} sama gel polish biasa apa?", "bisa lukis inisial nama di kuku?",
            "ada layanan eyelash juga ga?", "bisa potong rambut juga?", "kuku saya rusak bisa tetap {layanan}?",
        ],
    },
    "durasi": {
        "aksi": "jawab_dari_fakta", "fakta": "durasi",
        "asal": "Katalog layanan (durasi per layanan); dipakai customer memilih slot.",
        "definisi": "Menanyakan lama pengerjaan layanan atau estimasi waktu selesai.",
        "bukan": "Jam buka/tutup studio → `jam_operasional`. Ketersediaan slot → `cara_reservasi`.",
        "dasar": [
            "berapa lama {layanan}?", "{layanan} lama ga kak?", "{layanan} kira2 berapa jam?",
            "pengerjaan {layanan} makan waktu berapa lama?", "kalau {layanan} selesai jam berapa kalau mulai {jam}?",
            "{layanan} sama nail art full berapa lama totalnya?", "1 jam cukup ga buat {layanan}?",
            "estimasi waktu {layanan} berapa menit?", "saya cuma punya waktu 1 jam, keburu {layanan}?",
            "{layanan} bisa cepet ga soalnya ada acara", "lama pengerjaan remove gel berapa menit",
            "kalau desain rumit jadi lebih lama ga?", "{layanan} sejam selesai?", "berapa menit sih {layanan}",
            "durasi {layanan} berapa lama ya",
        ],
    },
    "jam_operasional": {
        "aksi": "jawab_dari_fakta", "fakta": "jam_operasional",
        "asal": "Interview: jam buka ditanyakan berulang.",
        "definisi": "Menanyakan jam buka, jam tutup, jam istirahat, hari buka, atau hari libur studio.",
        "bukan": "Slot kosong untuk tanggal tertentu → `cara_reservasi`. Lama layanan → `durasi`.",
        "dasar": [
            "buka jam berapa kak?", "tutup jam berapa?", "{hari} buka ga?", "hari minggu buka?",
            "jam operasional nya kapan aja?", "buka setiap hari?", "jumat buka jam berapa?",
            "istirahat jam berapa kak?", "pas tanggal merah buka ga?", "natal sama tahun baru buka?",
            "malam masih buka ga?", "{hari} buka sampai jam berapa?", "sekarang lagi buka?",
            "lebaran tutup berapa hari?", "jam 7 malam masih buka?", "sabtu tutup jam berapa",
            "studio libur hari apa?",
        ],
    },
    "lokasi": {
        "aksi": "jawab_dari_fakta", "fakta": "lokasi",
        "asal": "Interview: lokasi ditanyakan berulang.",
        "definisi": "Menanyakan alamat, lokasi, petunjuk arah, parkir, atau patokan studio.",
        "bukan": "Layanan panggilan ke rumah ditanyakan sebagai layanan → `layanan_desain`.",
        "dasar": [
            "alamat nya dimana kak?", "lokasi studio di mana?", "share loc dong", "minta link google maps",
            "deket kampus mana?", "ada tempat parkir mobil?", "dari simpang kawat jauh ga?",
            "patokannya apa kak?", "studio nya di jambi sebelah mana?", "bisa datang langsung ke tempat?",
            "rumah nya di lantai berapa?", "masuk gang ga kak?", "naik gojek turun di mana?",
            "studio nya di ruko atau rumah?", "jauh ga dari pusat kota?",
        ],
    },
    "cara_reservasi": {
        "aksi": "arahkan_ke_reservasi", "fakta": "cara_reservasi",
        "asal": "Use case: alur reservasi mandiri; project plan: asisten tidak membuat reservasi/memastikan slot.",
        "definisi": "Menanyakan cara memesan, ketersediaan slot/jadwal, atau ingin membuat reservasi.",
        "bukan": "Membatalkan/mengubah/mengecek reservasi yang sudah ada → `cek_ubah_batal`. Jam buka umum → `jam_operasional`.",
        "dasar": [
            "gimana cara booking?", "mau booking {layanan} {hari} bisa?", "{hari} {jam} masih ada slot?",
            "bisa reservasi online?", "harus booking dulu atau bisa langsung datang?", "mau pesan jadwal buat {hari}",
            "slot kosong kapan aja minggu ini?", "booking nya lewat mana kak?", "bisa booking buat 2 orang sekaligus?",
            "mau daftar {layanan} {hari} {jam}", "masih bisa booking buat hari ini?", "booking h-berapa sebaiknya?",
            "kak mau book {layanan}", "boleh walk in?", "cara pesan jadwal lewat website gimana",
            "bisa booking jauh hari buat wisuda bulan depan?", "{hari} penuh ga kak?", "pesan slot {jam} bisa?",
        ],
    },
    "cek_ubah_batal": {
        "aksi": "arahkan_ke_cek_reservasi", "fakta": "cek_ubah_batal",
        "asal": "Backend FR-05 (cek/batal dengan kode booking + no HP); project plan: asisten tidak mengubah jadwal.",
        "definisi": "Mengecek status, membatalkan, menjadwal ulang, atau mengubah reservasi yang sudah dibuat.",
        "bukan": "Membuat reservasi baru → `cara_reservasi`.",
        "dasar": [
            "mau batalin booking", "bisa reschedule ga kak?", "mau ganti jadwal ke {hari}", "cek status booking saya",
            "booking saya sudah dikonfirmasi belum?", "kode booking saya hilang gimana?", "mau ganti layanan jadi {layanan}",
            "saya telat 15 menit masih bisa?", "maaf kak hari ini ga jadi datang", "bisa majuin jadwal saya?",
            "booking atas nama saya ada ga?", "cancel h-1 kena biaya ga?", "mau undur jam booking",
            "kenapa booking saya belum dikonfirmasi", "batal booking caranya gimana", "mau pindah jadwal {jam}",
        ],
    },
    "pembayaran": {
        "aksi": "jawab_dari_fakta", "fakta": "pembayaran",
        "asal": "Interview: pembayaran di tempat (tunai/transfer/QRIS); DP di luar scope.",
        "definisi": "Menanyakan metode pembayaran, DP/uang muka, bukti transfer, atau waktu pembayaran.",
        "bukan": "Besaran harga → `harga`.",
        "dasar": [
            "bisa bayar pake {bayar}?", "pembayaran nya gimana kak?", "perlu dp dulu ga?", "bayar nya di tempat atau transfer?",
            "terima {bayar}?", "nomor rekening nya berapa?", "bisa bayar setelah selesai?", "dp berapa persen?",
            "bisa split bill?", "bayar online lewat website bisa?", "ada biaya admin kalau {bayar}?",
            "bukti transfer dikirim ke mana?", "boleh bayar besok kak?", "bisa cicil ga?",
        ],
    },
    "perawatan_keluhan": {
        "aksi": "jawab_dari_fakta", "fakta": "perawatan_keluhan",
        "asal": "Interview: keluhan setelah layanan (mis. kuku lepas) ditangani lewat WhatsApp.",
        "definisi": "Keluhan hasil layanan, perbaikan/garansi, atau cara merawat kuku setelah layanan.",
        "bukan": "Memesan layanan repair/remove sebagai layanan baru → `cara_reservasi` atau `harga`.",
        "dasar": [
            "kuku saya lepas padahal baru kemarin", "gel nya ngelupas kak gimana?", "ada garansi ga kalau lepas?",
            "extension saya patah bisa dibenerin gratis?", "cara rawat nail art biar awet?", "warnanya beda sama yang saya minta",
            "kuku jadi tipis abis remove gel normal ga?", "berapa lama nail art bisa tahan?", "jari saya iritasi setelah gel",
            "hasil nya kurang rapi kak", "boleh cuci piring abis extension?", "charm nya copot satu",
            "kapan harus refill extension?", "kutek gel nya kusam setelah seminggu", "mau komplain soal hasil kemarin",
        ],
    },
    "sapaan": {
        "aksi": "balas_sapaan", "fakta": "sapaan",
        "asal": "Pola chat customer: sapaan/terima kasih tanpa pertanyaan.",
        "definisi": "Sapaan, ucapan terima kasih, salam penutup, atau basa-basi tanpa pertanyaan.",
        "bukan": "Sapaan yang disertai pertanyaan dilabeli sesuai pertanyaannya.",
        "dasar": [
            "halo kak", "permisi", "selamat pagi", "assalamualaikum", "makasih kak", "terima kasih banyak ya",
            "oke kak siap", "sip makasih infonya", "halo admin", "pagi kak", "siang min", "wah makasih kak hasilnya bagus",
            "oke ditunggu ya", "baik kak", "selamat sore kak",
            "selamat malam kak", "hai", "halo selamat siang", "waalaikumsalam kak", "makasih banyak min",
            "thank you kak", "oke noted kak", "siap kak terima kasih", "sampai jumpa sabtu ya kak",
            "makasih ya udah dibantu", "hehe iya kak", "mantap kak", "wah lucu banget kukunya makasih",
            "ok kak", "terimakasih infonya min",
        ],
    },
    "di_luar_konteks": {
        "aksi": "arahkan_ke_kontak", "fakta": "di_luar_konteks",
        "asal": "Project plan: pertanyaan ambigu atau di luar konteks diarahkan ke informasi kontak.",
        "definisi": "Di luar konteks studio atau terlalu ambigu untuk dijawab; diarahkan ke kontak studio.",
        "bukan": "Pertanyaan tentang layanan yang tidak tersedia (mis. eyelash) → `layanan_desain`.",
        "dasar": [
            "ada lowongan kerja?", "bisa kerja sama endorse?", "kak", "??", "info", "mau tanya", "bisa?",
            "jual kutek buat dipake sendiri?", "cuaca jambi hari ini gimana", "kak ownernya siapa namanya?",
            "bisa pinjam uang?", "ada kelas belajar nail art?", "nomor wa pribadi admin berapa",
            "kamu robot ya?", "rekomendasi salon rambut dong", "tes", "p", "mau tanya dong kak penting",
            "kak follow back ig aku dong", "bisa jadi reseller produk kutek?", "ini nomor siapa ya?",
            "kak tau tempat makan enak deket situ?", "admin cewek atau cowok?", "ada giveaway ga kak?",
            "bisa titip paket di studio?", "kak aku mau curhat", "harga bensin naik ya", "kakak orang mana?",
            "boleh minta foto studio buat tugas kuliah?", "ada yang jual kuku palsu tempel?", "halo?? ada orang?",
        ],
    },
}
