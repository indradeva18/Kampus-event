# Referensi Penyusunan Laporan Tugas: Sistem Event Kampus

Dokumen ini merangkum bahan untuk **BAB 4–6**, **Security Audit Matrix**, **Zero Trust Mini Analysis**, **10 Pertanyaan Analisis**, dan **Checklist 14 Screenshot Wajib** sesuai instruksi tugas.

---

## 1. Security Assessment Awal (Bagian F — 5+ Temuan Risiko)

| No. | Temuan | Risiko |
| --- | --- | --- |
| 1 | Belum ada autentikasi pengguna | User tidak teridentifikasi (*unauthenticated access*) |
| 2 | Semua pengguna memiliki hak akses setara | *Excessive privilege* (peserta dapat mengubah/menghapus event) |
| 3 | Kredensial/secret ditulis langsung di source code | *Credential leakage* bila source code dibagikan ke GitHub |
| 4 | Container berjalan sebagai `root` | *Privilege escalation* jika terjadi kompromi aplikasi |
| 5 | Tidak ada CSRF token & HTTP security headers | Rentan *Cross-Site Request Forgery* dan *clickjacking* |
| 6 | Tidak ada pencatatan aktivitas sensitif | Sulit mendeteksi percobaan brute-force atau akses ilegal |

---

## 2. Security Audit Matrix (Bagian H)

| No. | Asset | Threat | Vulnerability | Risk | Security Control | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | User Account | Credential theft / brute force | Password plain-text tanpa kebijakan login | High | Password hashing PBKDF2-SHA256 & login form | Fixed |
| 2 | Database & Admin Data | Unauthorized access / tampering | Tidak ada pembatasan role | High | RBAC (`ADMIN` vs `USER`) & decorator `@role_required` | Fixed |
| 3 | Source Code & Image | Secret leakage | Credential di-hardcode / terbawa saat `COPY .` | High | Environment variable (`--env-file`) & `.dockerignore` | Fixed |
| 4 | Docker Container | Privilege escalation | Proses container berjalan sebagai `root` | Medium | Non-root `appuser` (UID 10001) & `python:3.12-slim` | Fixed |
| 5 | Web Endpoint & Form | CSRF / Unauthorized operation | Tidak ada validasi asal form & audit log | High | CSRF token + Security Headers + Audit Logging | Fixed |

---

## 3. Zero Trust Mini Analysis (Bagian J)

Prinsip *Never Trust, Always Verify* diterapkan pada **Sistem Event Kampus** melalui alur:

`User → Authentication → Authorization (RBAC) → Least Privilege → Application → Database`

1. **Authentication:** Setiap permintaan ke `/dashboard`, `/events/<id>`, maupun `/admin` wajib melewati pemeriksaan sesi login (`@login_required`) dengan verifikasi hash password.
2. **Authorization:** Sesi yang terautentikasi tetap diperiksa perannya melalui `@role_required("ADMIN")` sebelum mengakses fitur manajemen.
3. **Least Privilege:** Role `USER` hanya diberi hak lihat daftar event dan mengelola pendaftarannya sendiri (tidak dapat melihat daftar PII peserta lain maupun halaman `/admin`).
4. **Verification:** Setiap request `POST` diverifikasi dengan token CSRF (`hmac.compare_digest`), query SQL diparameterisasi, dan tipe/rentang input divalidasi ulang di server.
5. **Monitoring / Logging:** Setiap event login sukses, login gagal (`FAILED`), akses ditolak (`DENIED`), dan aksi admin dicatat di tabel `audit_logs` beserta timestamp, username, role, target, dan IP.

---

## 4. Jawaban Ringkas 10 Pertanyaan Analisis (Bagian O)

1. **Perbedaan Authentication vs Authorization:** *Authentication* memverifikasi identitas pengguna saat login di `/login`, sedangkan *Authorization* menentukan hak akses pengguna setelah teridentifikasi (mis. `ADMIN` boleh masuk `/admin`, `USER` ditolak `403`).
2. **Mengapa butuh RBAC:** Untuk memisahkan kewenangan antara panitia/pengelola (`ADMIN`) dan mahasiswa (`USER`) agar data acara dan daftar peserta tidak diubah sembarangan.
3. **Risiko semua user jadi administrator:** Terjadi *excessive privilege*—siapa pun bisa menghapus event, memanipulasi kuota, atau menghapus data peserta.
4. **Risiko password database/akun di source code:** Jika kode diunggah ke GitHub atau image dibagikan, siapa pun yang membaca kode langsung mengetahui kredensial (*credential leakage*).
5. **Risiko container berjalan sebagai root:** Jika penyerang mengeksploitasi celah di aplikasi, mereka memiliki hak `root` di dalam container sehingga memperbesar risiko *container breakout* atau modifikasi sistem container.
6. **Asset paling penting:** Database SQLite (`event_kampus.db` berisi data akun, peserta, pendaftaran), kredensial/secret (`FLASK_SECRET_KEY`, password admin), serta layanan web/API Flask.
7. **Minimal 3 Threat:** *Credential theft*, *Unauthorized access / privilege escalation*, dan *Secret leakage* (atau *CSRF / SQL Injection*).
8. **Minimal 3 Vulnerability:** Tidak adanya autentikasi awal, tidak adanya kontrol akses berbasis role, dan container default `root` / hard-coded secret.
9. **Bagaimana Security Control mengurangi risiko:** Hashing password & login mencegah akses anonim; RBAC memblokir akses ilegal (`403`); `.env` + `.dockerignore` menjaga secret di luar kode/image; `USER appuser` membatasi dampak kompromi container.
10. **Penerapan Zero Trust:** Setiap request diverifikasi ulang sesi, role, dan CSRF-nya tanpa mengasumsikan pengguna lokal aman, serta seluruh aktivitas dan penolakan akses dicatat dalam `audit_logs`.

---

## 5. Checklist 14 Screenshot Wajib (Bagian L)

1. Source code aplikasi (`app.py`, `security.py`, `database.py`).
2. `Dockerfile` dan `.dockerignore`.
3. Proses `docker build -t kampus-event-app .`.
4. Hasil `docker images`.
5. Hasil `docker ps`.
6. Aplikasi berjalan melalui browser (`http://localhost:5000`).
7. Halaman login (`/login`).
8. Login berhasil (redirect ke `/dashboard` dengan badge role).
9. Login gagal (pesan error *"Username atau password salah"*).
10. Authorization / RBAC (`Admin Console` saat login sebagai `ADMIN`).
11. Akses yang ditolak (`403 ACCESS DENIED` saat `USER` membuka `/admin`).
12. Konfigurasi security container (`docker exec kampus-event id` menunjukkan `appuser`, serta isi `.dockerignore`/env check).
13. Security assessment matrix (tabel di laporan).
14. Hasil security testing (output `pytest -v` dan halaman `/admin/audit-logs` menunjukkan status `SUCCESS`, `FAILED`, dan `DENIED`).
