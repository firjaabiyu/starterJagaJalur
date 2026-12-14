# JagaJalur — starter satu klik

Klik satu berkas. Starter mengunduh repo backend dan frontend dari GitHub (branch `master`), memasang alat yang dibutuhkan ke dalam folder ini, menyalakan database, worker, API, dan aplikasi (`npm run dev`), memeriksa semuanya tersambung, lalu menampilkan alamat aplikasi beserta akun login.

| Sistem | Jalankan | Hentikan |
|---|---|---|
| macOS | klik dua kali `START-JAGAJALUR.command` | `STOP-JAGAJALUR.command` |
| Windows 10/11 | klik dua kali `START-JAGAJALUR.bat` | `STOP-JAGAJALUR.bat` |
| Linux | `sh START-JAGAJALUR.sh` | `sh STOP-JAGAJALUR.sh` |

Butuh internet dan ruang disk sekitar 2 GB. Percobaan pertama memakan waktu beberapa menit; percobaan berikutnya selesai dalam hitungan detik.

## Yang terjadi saat diklik

1. Menghentikan JagaJalur yang masih berjalan dari folder ini.
2. Mengunduh atau memperbarui `jagajalur-backend` dan `jagajalur-frontend` (pakai git bila ada, kalau tidak lewat zip GitHub).
3. Memilih port yang kosong: database mulai dari 5432, API dari 4000, aplikasi dari 3000. Port yang sudah dipakai program lain dilewati otomatis.
4. Menyalakan PostgreSQL + PostGIS milik starter sendiri (folder `.jagajalur/pgdata`). Layanan PostgreSQL lain di komputer tidak disentuh.
5. Backend: venv Python untuk worker, `npm ci` dan build API, `.env` dibuat sekali dengan kunci acak.
6. Memuat data demo (arsip MAGMA 10 Des 2026 + gerbang uji). Klik berikutnya mempertahankan data; pakai `--reset` untuk memuat ulang.
7. Frontend: `npm ci`, `.env.local` diarahkan ke API lokal, lalu `npm run dev`.
8. Cek end to end: login lewat aplikasi, jumlah gerbang di layar sama dengan isi database, halaman papan dan CSS-nya termuat.

Alamat, port, dan password tercetak di akhir, lalu browser terbuka. Password juga disimpan di `~/jagajalur-private/demo-credentials.txt`.

## Catatan per sistem

**macOS.** Kalau muncul pesan bahwa berkas tidak bisa dibuka karena berasal dari internet: buka System Settings > Privacy & Security, klik "Open Anyway" di bagian bawah, lalu klik lagi. Cara lain: buka Terminal di folder ini dan ketik `sh START-JAGAJALUR.command`.

**Windows.** Python dan Node dipasang ke folder ini. PostgreSQL dengan PostGIS dipakai dari instalasi Windows biasa karena paket PostGIS conda-forge tidak tersedia untuk Windows. Bila belum ada, starter memasang PostgreSQL 17 lewat `winget` (Windows meminta izin admin), lalu membuka installer PostGIS resmi: klik Next sampai selesai. Starter tetap menjalankan cluster database sendiri di port kosong, jadi password layanan PostgreSQL Windows tidak diperlukan.

**Safari.** Frontend `master` saat ini mengirim CSP `upgrade-insecure-requests`. Safari menerapkannya juga ke `127.0.0.1`, sehingga CSS dan JS gagal dimuat dan halaman tampil polos. Starter mengubah baris itu di salinan lokal (hanya berlaku bila halaman dibuka lewat http) dan mengembalikannya sebelum setiap pembaruan dari GitHub. Perbaikan permanennya ada di repo frontend: kirim direktif itu hanya bila request lewat https.

## Bila berhenti dengan STOP

Pesan STOP menyebut langkah yang gagal dan menampilkan 20 baris terakhir log terkait. Semua log ada di `.jagajalur/logs` (`setup.log`, `postgres.log`, `worker.log`, `api.log`, `frontend.log`). Log tidak memuat password atau kunci.

Untuk mulai dari nol: hentikan dulu, lalu hapus folder `.jagajalur` (alat dan database) dan, bila perlu, folder kedua repo.

Data bersumber dari MAGMA Indonesia, PVMBG. JagaJalur bukan kanal peringatan resmi PVMBG.
