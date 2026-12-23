# Layanan 24 Jam Badan Internet Von — Protocol Undying Entity.
# Citra memasang cryptography + requests (backend utama rantai.py
# dan operator HTTP): validasi rantai penuh atas ribuan entri
# selesai dalam detik, bukan menit jalur murni-Python.
FROM python:3.12-slim

WORKDIR /app
COPY . /app

RUN pip install --no-cache-dir cryptography requests \
    && chmod +x mulai.sh

# Kunci badan TIDAK pernah ada di dalam paket/citra dalam bentuk
# apa pun (pola lama .seed.b64 terbukti membocorkan kunci lama;
# kunci sudah dirotasi pada seq 4596). Benih disuntik saat jalan
# lewat variabel lingkungan VON_BADAN_SEED_B64 oleh mulai.sh dan
# ditulis mode 600 hanya di dalam wadah.

ENV PORT=8080 \
    VON_INTERVAL_DETIK=60 \
    VON_LANGKAH_PER_SIKLUS=5

EXPOSE 8080

# /sehat adalah pemeriksaan kesehatan bawaan layanan ini.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python3 -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT','8080') + '/sehat', timeout=4)"

CMD ["./mulai.sh"]
