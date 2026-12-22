# Sistem Event Kampus — Secure Containerized Application

Aplikasi web manajemen **Event Kampus** (`event`, `peserta`, `pendaftaran`) berbasis **Python + Flask + SQLite** yang dikemas menggunakan **Docker** dengan penerapan keamanan dasar (*Authentication, RBAC, Least Privilege, Secret Management, Container Security, dan Zero Trust Audit Logging*).

## Fitur Utama
- **Authentication:** Halaman `/login` dengan hashing password (`Werkzeug PBKDF2-SHA256`), proteksi sesi (`HttpOnly`, `SameSite=Lax`), dan proteksi CSRF pada seluruh form `POST`.
- **RBAC & Least Privilege:**
  - `ADMIN`: Akses penuh ke `/admin` untuk menambah, mengubah, dan menghapus daftar event kampus serta melihat `/admin/audit-logs`.
  - `USER`: Akses ke `/dashboard` dan `/events/<id>` (melihat daftar event serta mendaftar/membatalkan pendaftaran event milik sendiri). Akses langsung ke `/admin` ditolak dengan HTTP **403 ACCESS DENIED**.
- **Secret Management:** Tidak ada password atau `SECRET_KEY` yang di-*hardcode* di source code maupun `Dockerfile`. Seluruh kredensial disuntikkan melalui *environment variable* (`.env` / `--env-file`).
- **Container Security:** Base image minimal (`python:3.12-slim`), berjalan sebagai user **non-root** (`appuser`, UID `10001`), `.dockerignore` menyaring `.env` dan file lokal, serta `HEALTHCHECK` aktif.
- **Zero Trust Monitoring:** Seluruh aktivitas login, gagal login, akses ditolak (`DENIED`), dan perubahan data dicatat pada tabel `audit_logs`.

## Struktur Proyek
```text
.
├── app.py                  # Aplikasi Flask utama & routing
├── database.py             # Skema SQLite, seeding dari env, dan audit logging
├── security.py             # Decorator auth/RBAC, CSRF, dan security headers
├── requirements.txt        # Dependency produksi
├── requirements-dev.txt    # Dependency pengujian (pytest)
├── Dockerfile              # Konfigurasi container minimal & non-root
├── .dockerignore           # Filter file sensitif & artefak non-produksi
├── .env.example            # Template environment variable
├── templates/              # Template HTML Jinja2
├── static/                 # Stylesheet CSS
├── tests/                  # Automated security & functional tests
└── docs/                   # Referensi materi laporan tugas
```

## Cara Menjalankan dengan Docker

1. **Siapkan file environment (`.env`)**
   Salin `.env.example` menjadi `.env`, lalu ubah nilainya sesuai kebutuhan:
   ```powershell
   Copy-Item .env.example .env
   ```

2. **Build Docker Image**
   ```powershell
   docker build -t kampus-event-app .
   ```

3. **Jalankan Container (menggunakan `--env-file` dan volume data)**
   ```powershell
   docker run -d --name kampus-event -p 5000:5000 --env-file .env kampus-event-app
   ```

4. **Verifikasi Container Non-Root & Status**
   ```powershell
   docker ps
   docker exec kampus-event id
   ```
   Output `id` akan menampilkan `uid=10001(appuser) gid=10001(appgroup)` (bukan `root`).

5. **Akses Aplikasi**
   Buka browser ke `http://localhost:5000`.

## Menjalankan Pengujian Otomatis (Pytest)
```powershell
py -m pytest -v
```
