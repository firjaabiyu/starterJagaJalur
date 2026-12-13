# Tentang JagaJalur

Alat bantu keputusan untuk pengelola gerbang pendakian gunung.

Rekomendasi resmi PVMBG yang berbunyi "radius 5 km" tidak bisa langsung dipakai
menjawab pertanyaan di gerbang: *jalur kami yang mana yang kena?* JagaJalur
menutup jarak itu.

```
rekomendasi resmi  ->  potongan jalur (km 8.03-13.01)  ->  keputusan pengelola  ->  Kartu Rombongan
```

Yang dihasilkan bukan vonis, melainkan bahan keputusan yang bisa dipertanggungjawabkan:
sampai kilometer berapa jalur masih terbuka, siapa yang memutuskan, kapan, dan
berdasarkan nomor laporan yang mana.

---

## Tiga hal yang membuatnya berbeda

**Rekomendasi ditampilkan utuh.** Teks asli PVMBG tidak diringkas dan tidak
diparafrase. Pengelola membaca kalimat resminya sendiri, bukan ringkasan buatan
sistem.

**Keputusan menempel pada rekomendasi yang berlaku.** Kalau rekomendasi berubah,
keputusan lama otomatis gugur dan papan meminta pemeriksaan ulang. Tidak ada
keputusan "buka" yang diam-diam masih berlaku di atas rekomendasi baru.

**Data tua ditandai, bukan disembunyikan.** Kalau pengambilan data terakhir sudah
lama, papan menampilkan tanggal aslinya dan menandai statusnya basi. Ini disengaja:
menyembunyikan hal itu justru berbahaya di gunung.

---

## Kartu Rombongan

Kartu berisi kontak darurat gerbang, kode booking, jumlah anggota, jalur yang
dibuka, dan nomor laporan PVMBG yang menjadi dasarnya. Kartu disimpan di perangkat
sehingga tetap terbaca tanpa sinyal, dan isinya dibekukan saat diterbitkan: kartu
yang sudah dicetak tidak berubah surut.

---

## Dari mana datanya

| Data | Sumber |
|---|---|
| Status level, rekomendasi, nomor laporan | MAGMA Indonesia (PVMBG) |
| Garis jalur dan titik | GPX pengelola, OpenStreetMap |
| Peta, satelit, terrain | OpenFreeMap, Sentinel-2 EOX, AWS Terrain Tiles |
| Nomor rombongan dan keputusan | input pengelola gerbang |

Arsip MAGMA yang dipakai untuk demo diambil pada **10 Desember 2026**. Karena itu
semua status tampil bertanda basi beserta tanggal aslinya.

---

## Susunan sistem

| Bagian | Teknologi | Tugas |
|---|---|---|
| API | Node 24, Fastify, TypeScript | melayani aplikasi, satu-satunya pintu ke database |
| Worker | Python 3.12 | mengambil data MAGMA, mengurai rekomendasi, membuat peringatan |
| Database | PostgreSQL 18 + PostGIS | menyimpan gunung, zona, jalur, keputusan, rombongan |
| Aplikasi | Next.js 16 | papan keputusan, kartu rombongan, halaman dampak |

Worker adalah satu-satunya proses yang berbicara ke MAGMA. Aplikasi tidak pernah
memanggil MAGMA langsung, dan kredensial tidak pernah sampai ke browser.

---

## Batasan yang dipegang

- **Bukan kanal peringatan resmi.** Semua teks keputusan menghindari kata "aman",
  "diprediksi", dan "akan terjadi". Yang ditulis adalah keadaan saat ini beserta
  dasar dan waktunya.
- **Kredensial hanya di server.** `app_id` dan `secret_key` MAGMA hidup di `.env`
  worker, tidak di kode, tidak di commit, tidak di log.
- **Login MAGMA hemat.** Maksimal satu login per 61 menit, dengan penjaga kuota
  50 panggilan/menit dan 4 500/hari.
- **Satu organisasi tidak melihat gerbang organisasi lain.**

---

## Atribusi

Sumber data: **MAGMA Indonesia, PVMBG**.

JagaJalur bukan kanal peringatan resmi PVMBG.