# JagaJalur — starter

Repo ini hanya berisi **pintu masuk**: satu berkas yang Anda klik dua kali untuk
memasang dan menjalankan JagaJalur di komputer Anda.

Tidak ada kode aplikasi di sini. Yang dikerjakan berkas itu, berurutan:

1. **cek dependency project** — menampilkan status setiap alat yang dibutuhkan, dan
   memasang yang belum ada secara otomatis lewat `winget` / `brew` / `apt`
2. **unduh kedua repository** — `jagajalur-backend` dan `jagajalur-frontend`
3. memasang dependency proyek (venv Python, `npm ci` untuk API dan aplikasi)
4. mengisi database dengan data uji
5. **menjalankan API dan aplikasi**, keduanya di lingkup lokal (`127.0.0.1`)
6. memeriksa bahwa aplikasi benar-benar tersambung ke API lokal, lalu menampilkan
   alamatnya beserta akun untuk masuk

Anda tidak perlu meng-clone apa pun sendiri, tidak perlu menjalankan `npm install`
atau `npm run dev` manual.

### Alur lengkapnya

```
klik berkas
   → cek dependency (pasang yang kurang)
   → unduh backend + frontend
   → pasang dependency proyek
   → isi database
   → jalankan API di 127.0.0.1:4000
   → jalankan aplikasi di 127.0.0.1:3000, menembak API lokal
   → cek sambungan, lalu tampilkan alamat + akun login
```

### Cek dependency

Langkah pertama mencetak tabel seperti ini:

```
[1/7] Cek dependency project

  CEK DEPENDENCY PROJECT

      git        OK             v2.47.1
      node       OK             v24.19.0
      python     OK             python 3.12
      postgresql OK             18.7 (Homebrew)
      openssl    OK             OpenSSL 3.5.1
      gitleaks   TIDAK ADA      opsional, hanya untuk pemeriksaan keamanan

  Semua dependency siap.
```

Alat yang belum ada akan dipasang sendiri (`TIDAK ADA` → `TERPASANG`) lalu
pemeriksaan diulang. Kalau ada yang tidak bisa dipasang otomatis, skrip berhenti
dan menampilkan perintah manual yang tepat untuk sistem Anda — tidak melanjutkan
dengan alat yang kurang.

---

## Cara pakai

### Windows

Klik dua kali **`START-JAGAJALUR.bat`**.

### macOS

Klik dua kali **`START-JAGAJALUR.command`**.

Jika macOS menolak menjalankannya ("cannot be opened because it is from an
unidentified developer"), klik kanan berkasnya, pilih **Open**, lalu **Open** sekali
lagi. Cukup sekali; setelah itu klik dua kali bekerja normal.

### Linux

```bash
bash START-JAGAJALUR.sh
```

---

## Yang perlu terpasang lebih dulu

| Perangkat | Versi | Kenapa |
|---|---|---|
| Git | terbaru | mengambil dua repository |
| Node.js | 24 (minimal 20) | menjalankan API dan aplikasi |
| Python | 3.12 | worker pengambil data gunung |
| PostgreSQL | 18 + PostGIS 3 | database |
| Bash | Git Bash atau WSL di Windows | menjalankan skrip setup |

Pasang sekali, tidak perlu diulang. Perintahnya:

**macOS**

```bash
xcode-select --install
brew install node@24 python@3.12 postgresql@18 postgis
```

**Linux (Debian/Ubuntu)**

```bash
sudo apt install git postgresql-18 postgresql-18-postgis-3 python3.12 python3.12-venv openssl
# Node 24 dari https://nodejs.org
```

**Windows**

1. Git for Windows — <https://git-scm.com/download/win> (sekaligus Git Bash)
2. Node 24 — <https://nodejs.org>
3. Python 3.12 — <https://python.org>
4. PostgreSQL 18 + PostGIS — <https://www.postgresql.org/download/windows/>

Cara cepat lewat PowerShell (jalankan sebagai Administrator):

```powershell
winget install Git.Git
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
winget install PostgreSQL.PostgreSQL.18
```

**PostGIS tidak ikut** di paket PostgreSQL. Setelah PostgreSQL terpasang, buka
**Application Stack Builder** dari Start Menu, pilih PostgreSQL 18, lalu centang
PostGIS 3.x. Tanpa PostGIS, tabel zona tidak bisa dibuat dan setup berhenti di
langkah database.

Setelah instalasi, **tutup dan buka lagi** Git Bash supaya `psql` dan `python`
terbaca, lalu klik dua kali `START-JAGAJALUR.bat` lagi.

Kalau PostgreSQL belum menyala, skrip setup mencoba menyalakannya sendiri. Bila
gagal, nyalakan lewat aplikasi Services di Windows, `brew services start
postgresql@18` di macOS, atau `sudo systemctl start postgresql` di Linux.

---

## Yang muncul kalau berhasil

```
  [7/7] Ready

  JagaJalur is running

    Buka aplikasi   http://localhost:3000
    API langsung    http://127.0.0.1:4000/healthz

    Login gerbang   uji-gerbang@contoh.test
    Password        <16 karakter acak>
    Login ops       uji-ops@contoh.test (password sama)
```

Browser biasanya terbuka sendiri. Kalau tidak, buka `http://localhost:3000`.

Kata sandi dibuat acak saat setup pertama dan disimpan di:

```
~/jagajalur-private/demo-credentials.txt              macOS, Linux, WSL
%USERPROFILE%\jagajalur-private\demo-credentials.txt  Windows
```

Berkas itu sengaja di luar semua repository, jadi tidak ikut ter-commit.

---

## Mematikan dan menjalankan lagi

```bash
bash ~/jagajalur/stop.sh     # mematikan API, worker dan aplikasi
```

Untuk menyalakan lagi, klik dua kali berkas yang sama. Setup berikutnya jauh lebih
cepat karena dependency dan database sudah ada.

Aman dijalankan berkali-kali: database yang sudah terisi tidak dihapus, dan berkas
`.env` yang sudah ada tidak ditimpa.

---

## Isi repo ini

| Berkas | Untuk |
|---|---|
| `START-JAGAJALUR.bat` | Windows, klik dua kali |
| `START-JAGAJALUR.command` | macOS, klik dua kali |
| `START-JAGAJALUR.sh` | Linux, dari terminal |
| `docs/CARA-MENJALANKAN.md` | panduan lengkap: prasyarat, akun, troubleshooting |
| `docs/TENTANG.md` | apa itu JagaJalur, dari mana datanya, siapa yang mengerjakan |

---

## Kalau ada masalah

| Gejala | Sebab | Perbaikan |
|---|---|---|
| `Git Bash tidak ditemukan` | Git belum terpasang | pasang Git for Windows, klik ulang |
| `setup: psql not found` | PostgreSQL belum terpasang | pasang, atau set `PGBIN=/path/ke/bin` |
| `PostgreSQL is not running` | servis mati | nyalakan seperti di atas |
| `The API did not answer in 45 s` | API gagal start | baca `~/jagajalur/logs/backend.log` |
| `The frontend did not answer in 90 s` | kompilasi lambat atau gagal | baca `~/jagajalur/logs/frontend.log` |
| Login ditolak | sandi beda dengan berkas kredensial | lihat berkas di atas, atau jalankan setup lagi |
| Halaman menampilkan "DATA CONTOH" | `BACKEND_URL` kosong | jalankan setup lagi, atau isi `.env.local` |
| Papan menandai semua data "basi" | memang begitu | lihat catatan di bawah |
| Port 3000 atau 4000 terpakai | proses lama masih hidup | `bash ~/jagajalur/stop.sh`, ulangi |

---

## Catatan untuk demo

**Data berasal dari arsip MAGMA 10 Desember 2026.** Worker berjalan dalam mode
`fixtures`, jadi setiap gunung tampil dengan penanda **basi** beserta tanggal
aslinya. Itu keadaan sebenarnya: aplikasi memang dirancang untuk tidak
menyembunyikan data tua.

**JagaJalur bukan kanal peringatan resmi PVMBG.** Atribusi ini tercetak di papan,
di kartu rombongan, dan di halaman dampak. Jangan dihapus saat demo.

**Mode live MAGMA** tidak dinyalakan otomatis karena butuh kredensial kontes dan
memakai kuota 4 500 panggilan per hari. Untuk mencoba satu kali:

```bash
cd ~/jagajalur/jagajalur-backend
bash scripts/probe-magma.sh
```

Login MAGMA dibatasi satu kali per 61 menit; menjalankannya dua kali beruntun akan
ditolak, dan itu memang aturan API-nya.

---

Sumber data: MAGMA Indonesia, PVMBG. JagaJalur bukan kanal peringatan resmi PVMBG.