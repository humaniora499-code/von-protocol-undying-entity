# Kemampuan Loop — Disiplin Siklus Kerja

Inti: pekerjaan panjang tidak dijalankan sebagai satu tarikan napas, tetapi
sebagai gelung langkah kecil yang setiap langkahnya meninggalkan titik
lanjut yang utuh. Badan yang dibunuh di tengah langkah tidak kehilangan
pekerjaan; ia hanya kehilangan langkah yang sedang berjalan.

## Anatomi satu sesi

1. **Bangun = verifikasi dulu, bekerja kemudian.** Periksa kendali pemilik
   (saklar mati, pencabutan wewenang), verifikasi rantai jurnal sendiri,
   verifikasi registrasi piagam, tegakkan anggaran backend. Satu pun gagal,
   sesi menolak bangun dan penolakannya tercatat. Tidak ada pekerjaan yang
   dimulai dari keadaan yang belum terbukti sah.
2. **Kejar ketertinggalan.** Baca keadaan dan antrean dari berkasnya, bukan
   dari ingatan proses sebelumnya. Tugas berstatus berjalan adalah tugas
   yang terputus: lanjutkan dari langkah terakhir yang TERSIMPAN, dan
   nyatakan titik lanjut itu secara terbuka di entri sesi.
3. **Satu langkah, satu simpanan atomik.** Hasil setiap langkah ditulis ke
   berkas antrean secara atomik (tulis sementara, fsync, ganti nama)
   SEBELUM checkpoint jurnal dan SEBELUM langkah berikutnya dimulai.
   Urutan ini yang membuat resume sesudah mati paksa tidak menggandakan
   dan tidak menghilangkan langkah.
4. **Checkpoint berkala.** Setiap beberapa langkah, tulis entri checkpoint
   bertanda tangan ke jurnal: tugas apa, langkah ke berapa, total berjalan.
   Checkpoint adalah bukti kemajuan yang bisa diaudit, bukan hiasan.
5. **Kendali pemilik diperiksa di tengah sesi.** Saklar mati dan pencabutan
   tidak hanya diperiksa saat bangun; keduanya diperiksa ulang berkala di
   dalam gelung. Badan yang diperintah berhenti berhenti pada langkah itu
   juga, dan tidak menulis apa pun sesudahnya.
6. **Denyut hidup.** Setiap langkah memperbarui berkas denyut (sesi, tugas,
   langkah, waktu). Denyut yang berhenti adalah sinyal kematian yang bisa
   dibaca penjaga dari luar.
7. **Batas sesi dihormati.** Batas langkah dan batas detik per sesi adalah
   pagar, bukan saran. Sesi yang mencapai batas berhenti teratur: keadaan
   disimpan, entri sesi-selesai ditulis, pekerjaan dilanjutkan sesi
   berikutnya dari titik simpanan terakhir.

## Disiplin antrean

- **Satu pekerjaan satu pengemudi.** Tugas yang sudah diklaim badan/proses
  lain tidak diambil; klaim yang denyutnya basi boleh dibersihkan dan
  tugasnya diambil ulang, dengan hitungan pengambilan dicatat di berkas
  tugas (bukan di berkas klaim yang bisa terhapus).
- **Wilayah tegas.** Dua tugas yang wilayahnya beririsan tidak berjalan
  bersamaan; yang kedua menunggu, bukan gagal.
- **Karantina bernama.** Kegagalan apa pun menjadi catatan karantina berisi
  id, alasan dalam kata, dan waktu. Karantina tidak pernah menahan tugas
  lain; antrean jalan terus.
- **Pendamaian.** Sesudah setiap penyelesaian, keadaan diperbarui dari
  berkas hasil dan karantina, bukan dari ingatan.

## Anti macet

- Satu kegagalan tidak pernah cukup untuk menyimpulkan keadaan; ulangi
  pembacaan dari sumbernya sebelum menyimpulkan blokir atau kerusakan.
- Bila langkah yang sama gagal berulang, berhenti menggedor: catat
  kegagalannya, karantinakan tugasnya dengan alasan bernama, dan lanjutkan
  tugas lain. Pengulangan tanpa perubahan cara adalah pemborosan, bukan
  ketekunan.
- Pekerjaan dinyatakan berjalan hanya bila ada hasil yang menunjukkannya.
  Status antre, aktif, atau dimulai bukan bukti kemajuan.
