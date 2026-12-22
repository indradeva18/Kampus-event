# Base image minimal untuk mengurangi attack surface dan ukuran image
FROM python:3.12-slim

# Konfigurasi non-secret agar Python berjalan bersih di container
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/app/data/event_kampus.db \
    PORT=5000

WORKDIR /app

# Buat user dan group non-root (prinsip least privilege pada level OS container)
RUN groupadd --gid 10001 appgroup && \
    useradd --uid 10001 --gid appgroup --shell /usr/sbin/nologin --create-home appuser

# Instal dependency terlebih dahulu agar layer caching optimal
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Salin source code aplikasi (file sensitif sudah disaring oleh .dockerignore)
COPY app.py database.py security.py ./
COPY templates/ ./templates/
COPY static/ ./static/

# Siapkan direktori data SQLite dan atur kepemilikan ke non-root user
RUN mkdir -p /app/data && \
    chown -R appuser:appgroup /app

USER appuser

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health')"

CMD ["python", "app.py"]
