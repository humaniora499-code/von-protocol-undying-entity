#!/bin/sh
# Titik masuk layanan 24 jam: pulihkan kunci badan dari rahasia
# lingkungan, lalu jalankan daemon sebagai proses utama wadah.
#
# ROTASI KUNCI (24 Des 2026): paket TIDAK lagi memuat benih dalam
# bentuk apa pun (pola lama .seed.b64 di repo terbukti membocorkan
# kunci lama; kunci sudah dirotasi). Benih baru disuntik saat jalan
# lewat variabel lingkungan VON_BADAN_SEED_B64 (Base64 benih),
# ditulis ke berkas mode 600 hanya di dalam wadah. Tanpa suntikan
# itu daemon menolak bekerja (gagal-tertutup), memang disengaja.
set -e
cd "$(dirname "$0")"
if [ ! -f paket-bangun/kunci/badan-internet.seed ] \
   && [ -n "$VON_BADAN_SEED_B64" ]; then
  mkdir -p paket-bangun/kunci
  printf '%s' "$VON_BADAN_SEED_B64" | base64 -d \
    > paket-bangun/kunci/badan-internet.seed
  chmod 600 paket-bangun/kunci/badan-internet.seed
fi
exec python3 daemon.py
