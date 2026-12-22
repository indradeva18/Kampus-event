# Panduan Lengkap Mengambil 14 Screenshot Wajib (Waska Event Apps)

Dokumen ini adalah panduan langkah demi langkah untuk mengambil seluruh **14 screenshot wajib** sesuai **Bagian L** pada file `Instruksi Tugas_Secure_Containerized_Application.pdf`, disesuaikan dengan proyek **Waska Event Apps** Anda.

> **Persiapan Sebelum Mulai:**
> - Buka folder proyek di **VS Code**: `c:\Users\tegar syaqiyin\OneDrive\Documents\projekcloudindra`
> - Siapkan folder penyimpanan gambar, misalnya `docs/screenshots/`, lalu beri nama file berurutan (`01_...png` sampai `14_...png`) agar mudah dimasukkan ke laporan PDF dan repository GitHub.
> - Gunakan **`Win + Shift + S`** (Snipping Tool di Windows) untuk mengambil area jendela yang fokus dan jelas terbaca.
> - Cek akun login Anda di file `.env` (`ADMIN_USERNAME` / `ADMIN_PASSWORD` dan `USER_USERNAME` / `USER_PASSWORD`).

---

## Ringkasan Daftar 14 Screenshot

| No. | Item di PDF | Nama File Disarankan | Sumber Tangkapan Layar |
| :-: | --- | --- | --- |
| 1 | Source code aplikasi | `01_source_code.png` | VS Code |
| 2 | Dockerfile | `02_dockerfile.png` | VS Code |
| 3 | Proses `docker build` | `03_docker_build.png` | Terminal PowerShell |
| 4 | Hasil `docker images` | `04_docker_images.png` | Terminal PowerShell |
| 5 | Hasil `docker ps` | `05_docker_ps.png` | Terminal PowerShell |
| 6 | Aplikasi berjalan melalui browser | `06_aplikasi_browser.png` | Browser (`Dashboard`) |
| 7 | Halaman login | `07_halaman_login.png` | Browser (`/login`) |
| 8 | Login berhasil | `08_login_berhasil.png` | Browser (`/dashboard` + notifikasi sukses) |
| 9 | Login gagal | `09_login_gagal.png` | Browser (`/login` + pesan error) |
| 10 | Authorization / RBAC | `10_authorization_rbac.png` | Browser (`/admin` saat login `ADMIN`) |
| 11 | Akses yang ditolak | `11_akses_ditolak_403.png` | Browser (`403 ACCESS DENIED` saat `USER` buka `/admin`) |
| 12 | Konfigurasi security container | `12_security_container.png` | Terminal (`docker exec` non-root + cek `.env`) |
| 13 | Security assessment matrix | `13_security_matrix.png` | Tabel Audit Matrix (Word/PDF/Preview) |
| 14 | Hasil security testing | `14_security_testing.png` | Terminal (`pytest -v`) & Browser (`/admin/audit-logs`) |

---

## Langkah Detail per Screenshot

### 1. Source Code Aplikasi (`01_source_code.png`)
- **Tujuan:** Menunjukkan struktur aplikasi Flask + SQLite dan penerapan kontrol keamanan di kode (tanpa hard-code password).
- **Cara mengambil:**
  1. Buka **VS Code**, tampilkan **Explorer** di sebelah kiri agar struktur folder (`app.py`, `database.py`, `security.py`, `templates/`, `static/`, `Dockerfile`, `.dockerignore`) terlihat.
  2. Buka `app.py` (misalnya bagian route `/login` atau `create_app`) atau tampilkan split editor `app.py` dan `security.py`.
  3. Screenshot jendela VS Code.
- **Yang wajib terlihat:** Struktur file proyek di sidebar dan potongan kode Python yang rapi tanpa ada password tertulis langsung.

---

### 2. Dockerfile (`02_dockerfile.png`)
- **Tujuan:** Membuktikan pembuatan `Dockerfile` sendiri beserta pemahaman instruksi `FROM`, `WORKDIR`, `COPY`, `RUN`, `EXPOSE`, `CMD`, dan konfigurasi non-root.
- **Cara mengambil:**
  1. Buka file `Dockerfile` di VS Code (opsional: buka `.dockerignore` di tab sebelahnya).
  2. Pastikan seluruh isi `Dockerfile` (baris 1 sampai akhir) tampak penuh di layar.
  3. Screenshot area editor `Dockerfile`.
- **Yang wajib terlihat:** `FROM python:3.12-slim`, `WORKDIR /app`, pembuatan `appuser`, `COPY`, `RUN`, `USER appuser`, `EXPOSE 5000`, `HEALTHCHECK`, dan `CMD ["python", "app.py"]`.

---

### 3. Proses `docker build` (`03_docker_build.png`)
- **Tujuan:** Menunjukkan proses membangun Docker Image dari `Dockerfile`.
- **Cara mengambil:**
  1. Buka Terminal PowerShell di folder proyek.
  2. Agar seluruh tahap build tampil lengkap (bukan `CACHED`), jalankan:
     ```powershell
     docker build --no-cache -t kampus-event-app .
     ```
  3. Tunggu hingga selesai dan muncul `naming to docker.io/library/kampus-event-app:latest done`.
  4. Screenshot output terminal bagian proses build hingga selesai.
- **Yang wajib terlihat:** Perintah `docker build`, step `[1/9]`–`[9/9]`, dan status selesai tanpa error.

---

### 4. Hasil `docker images` (`04_docker_images.png`)
- **Tujuan:** Membuktikan Docker Image berhasil terbentuk dan ukurannya relatif minimal berkat `python:3.12-slim`.
- **Cara mengambil:**
  1. Jalankan di PowerShell:
     ```powershell
     docker images kampus-event-app
     ```
     *(Bisa juga `docker images` saja jika ingin menampilkan daftar image yang ada).*
  2. Screenshot output terminal.
- **Yang wajib terlihat:** Kolom `IMAGE` (`kampus-event-app:latest`), `ID`, dan `DISK USAGE` / `SIZE`.

---

### 5. Hasil `docker ps` (`05_docker_ps.png`)
- **Tujuan:** Membuktikan Docker Container sedang berjalan (*running*) dan port-nya ter-mapping dengan benar.
- **Cara mengambil:**
  1. Pastikan container berjalan (jika port `5000` sedang dipakai container lain, gunakan `5001:5000`, atau hentikan container lain terlebih dahulu jika ingin persis `5000:5000`):
     ```powershell
     docker rm -f kampus-event
     docker run -d --name kampus-event -p 5001:5000 --env-file .env kampus-event-app
     docker ps --filter "name=kampus-event"
     ```
     *(Jika port `5000` kosong, ganti `-p 5001:5000` menjadi `-p 5000:5000` agar sesuai persis contoh `-p 5000:5000` di panduan).*
  2. Tunggu sekitar 5–10 detik lalu jalankan `docker ps` agar status `Up ... (healthy)` terlihat.
  3. Screenshot output terminal.
- **Yang wajib terlihat:** `CONTAINER ID`, `IMAGE` (`kampus-event-app`), `STATUS` (`Up ...`), `PORTS` (`0.0.0.0:5001->5000/tcp` atau `5000->5000/tcp`), dan `NAMES` (`kampus-event`).

---

### 6. Aplikasi Berjalan Melalui Browser (`06_aplikasi_browser.png`)
- **Tujuan:** Menunjukkan alur akhir `Docker Container → Web Application` berhasil diakses di browser.
- **Cara mengambil:**
  1. Buka browser (Chrome/Edge), akses `http://localhost:5001` (atau `5000` sesuai langkah #5), lalu login agar tampil halaman utama **Dashboard Event Kampus**.
  2. Screenshot satu jendela browser termasuk **address bar** (`localhost:5001/dashboard`).
- **Yang wajib terlihat:** URL di address bar, navbar **Waska Event Apps**, statistik dashboard, dan daftar kartu event kampus.

---

### 7. Halaman Login (`07_halaman_login.png`)
- **Tujuan:** Membuktikan aplikasi sudah menerapkan mekanisme autentikasi (bukan akses terbuka tanpa login).
- **Cara mengambil:**
  1. Jika masih login, klik **Logout**, atau buka tab Incognito ke `http://localhost:5001/login`.
  2. Screenshot halaman login.
- **Yang wajib terlihat:** URL `/login`, judul **Waska Event Apps**, input `Username` dan `Password`, serta tombol **Masuk**.

---

### 8. Login Berhasil (`08_login_berhasil.png`)
- **Tujuan:** Menguji **Test 1 — Login valid** (`username` benar + `password` benar → login berhasil).
- **Cara mengambil:**
  1. Di halaman `/login`, masukkan akun dari `.env` (misalnya `ADMIN_USERNAME` dan `ADMIN_PASSWORD`).
  2. Klik **Masuk**.
  3. Segera screenshot halaman `/dashboard` saat banner hijau **"Selamat datang, Administrator Event Kampus (ADMIN)."** dan badge role di pojok kanan atas masih muncul.
- **Yang wajib terlihat:** Banner notifikasi sukses hijau, nama user + badge role (`ADMIN` atau `USER`) di navbar, dan konten dashboard.

---

### 9. Login Gagal (`09_login_gagal.png`)
- **Tujuan:** Menguji **Test 2 — Password salah** (`username` benar + `password` salah → login ditolak).
- **Cara mengambil:**
  1. Buka `/login` (atau logout dulu).
  2. Masukkan username yang benar (`admin` atau `mahasiswa`), lalu isi password yang **salah** (mis. `salah123`).
  3. Klik **Masuk**.
  4. Screenshot saat muncul kotak peringatan merah **"Username atau password salah."**.
- **Yang wajib terlihat:** Halaman tetap tertahan di `/login` dan pesan error merah tampil jelas.

---

### 10. Authorization / RBAC (`10_authorization_rbac.png`)
- **Tujuan:** Membuktikan pemisahan hak akses (*Role-Based Access Control*), di mana `ADMIN` dapat mengakses menu manajemen event yang tidak dimiliki `USER`.
- **Cara mengambil:**
  1. Login menggunakan akun **`ADMIN`**.
  2. Klik menu **Admin Console** di navbar (`/admin`).
  3. Screenshot halaman **Admin Console**.
  *(Tips nilai tambah: Anda juga bisa menampilkan perbandingan dengan saat login sebagai `USER` yang tidak memiliki menu `Admin Console` di navbar dan memiliki form pendaftaran biodata di detail event).*
- **Yang wajib terlihat:** URL `/admin`, badge `ADMIN` di navbar, tombol **+ Tambah Event**, **Lihat Semua Audit Log**, dan tabel **Manajemen Daftar Event** (Edit & Hapus).

---

### 11. Akses yang Ditolak (`11_akses_ditolak_403.png`)
- **Tujuan:** Menguji **Test 3 — User mengakses halaman Admin** (`USER → /admin → ACCESS DENIED`).
- **Cara mengambil:**
  1. Logout dari akun `ADMIN`, lalu login menggunakan akun **`USER`** (`USER_USERNAME` / `USER_PASSWORD` di `.env`).
  2. Di address bar browser, ketik manual URL **`http://localhost:5001/admin`** lalu tekan Enter.
  3. Screenshot halaman error **403 ACCESS DENIED**.
- **Yang wajib terlihat:** URL `/admin`, badge `USER` di navbar, tulisan besar **403 ACCESS DENIED**, keterangan *"Role saat ini: USER"* vs *"Role yang dibutuhkan: ADMIN"*.

---

### 12. Konfigurasi Security Container (`12_security_container.png`)
- **Tujuan:** Menguji **Test 4 (Secret)** & **Test 5 (Container)** serta membuktikan container berjalan sebagai **non-root** dan `.env` tidak bocor ke dalam image.
- **Cara mengambil:**
  1. Jalankan perintah berikut sekaligus di PowerShell:
     ```powershell
     docker exec kampus-event id
     docker exec kampus-event ls -la /app
     Select-String -Path "app.py","database.py","security.py","Dockerfile" -Pattern "admin123|PASSWORD\s*="
     ```
  2. Screenshot output terminal tersebut.
- **Yang wajib terlihat:**
  - `docker exec kampus-event id` menampilkan **`uid=10001(appuser) gid=10001(appgroup)`** (bukan `uid=0(root)`).
  - `ls -la /app` menunjukkan **tidak ada file `.env`**, `tests/`, atau `*.pdf` di dalam container.
  - Pencarian `Select-String` tidak menemukan password *hard-coded* di kode sumber.

---

### 13. Security Assessment Matrix (`13_security_matrix.png`)
- **Tujuan:** Menunjukkan hasil identifikasi risiko dan kontrol keamanan dalam bentuk matriks audit minimal 5 baris (**Bagian H**).
- **Cara mengambil:**
  1. Buka file [PANDUAN_LAPORAN.md](PANDUAN_LAPORAN.md) bagian **2. Security Audit Matrix** (atau tabel yang sudah Anda rapikan di dokumen Word/Google Docs laporan Anda).
  2. Tampilkan tabel matriks secara utuh (kolom: `No.`, `Asset`, `Threat`, `Vulnerability`, `Risk`, `Security Control`, `Status`).
  3. Screenshot tabel tersebut.
- **Yang wajib terlihat:** Minimal 5 baris lengkap beserta status `Fixed`.

---

### 14. Hasil Security Testing (`14_security_testing.png`)
- **Tujuan:** Membuktikan seluruh skenario pengujian keamanan berhasil dijalankan dan tercatat.
- **Cara mengambil (disarankan 2 tangkapan atau digabung 1 layar):**
  1. **Terminal (Automated Security Test):** Jalankan di PowerShell:
     ```powershell
     .\.venv\Scripts\python.exe -m pytest -v
     ```
     Pastikan ke-7 test (`test_1_valid_login...`, `test_2_invalid_login...`, `test_3_rbac_user_denied...`, `test_4_no_hardcoded_secrets...`, `test_csrf_protection...`, dll.) berstatus **`PASSED`**.
  2. **Browser (Audit Log Zero Trust):** Login sebagai `ADMIN`, buka **`http://localhost:5001/admin/audit-logs`** setelah melakukan langkah #8 (login sukses), #9 (login gagal), dan #11 (akses ditolak). Screenshot tabel Audit Log yang menampilkan badge **`SUCCESS`**, **`FAILED`**, dan **`DENIED`**.
- **Yang wajib terlihat:** Output `7 passed` dari `pytest -v` dan bukti pencatatan aktivitas keamanan (`SUCCESS`, `FAILED`, `DENIED`) pada halaman Audit Logs.

---

## Tips Tambahan Sebelum Mengumpulkan
1. Pastikan seluruh screenshot **tidak buram** dan teks di terminal/browser mudah dibaca.
2. Pada **Test 4 (Secret)**, jangan menampilkan isi nilai rahasia di file `.env` asli pada laporan/GitHub; cukup tampilkan `.env.example` dan hasil `docker exec kampus-event ls -la /app` yang membuktikan `.env` tidak ikut terbawa ke image.
3. Simpan semua screenshot yang rapi ke folder `docs/screenshots/` atau lampirkan langsung di **BAB 3**, **BAB 4**, **BAB 5**, dan **BAB 6** laporan PDF (maksimal 10–15 halaman).
