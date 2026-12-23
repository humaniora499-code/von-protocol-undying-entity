# Layanan 24 Jam Badan Internet Von — Protocol Undying Entity.
# Hanya Python stdlib yang dipakai daemon + runtime (Ed25519 murni
# Python adalah backend cadangan rantai.py; pustaka cryptography
# TIDAK dipasang di sini supaya citra tetap kecil dan membuktikan
# jalur cadangannya bekerja — verifikasi rantai lebih lambat, itu
# harga yang dinyatakan terbuka di README).
FROM python:3.12-slim

WORKDIR /app
COPY . /app

# Kunci badan: paket deploy membawa benih sebagai Base64 teks
# (paket-bangun/kunci/badan-internet.seed.b64); pulihkan menjadi
# berkas benih mentah mode 600 hanya di dalam citra/wadah.
# Bila benih mentah sudah ada (jalan lokal), langkah ini dilewati.
RUN if [ ! -f paket-bangun/kunci/badan-internet.seed ] \
      && [ -f paket-bangun/kunci/badan-internet.seed.b64 ]; then \
      base64 -d paket-bangun/kunci/badan-internet.seed.b64 \
        > paket-bangun/kunci/badan-internet.seed \
      && chmod 600 paket-bangun/kunci/badan-internet.seed; \
    fi \
    && chmod +x mulai.sh

ENV PORT=8080 \
    VON_INTERVAL_DETIK=60 \
    VON_LANGKAH_PER_SIKLUS=5

EXPOSE 8080

# /sehat adalah pemeriksaan kesehatan bawaan layanan ini.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python3 -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT','8080') + '/sehat', timeout=4)"

CMD ["./mulai.sh"]
