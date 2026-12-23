# Cap Kesegaran — Paket Basi Tidak Bisa Menulis Lagi

Bidang ini menanamkan perintah pemilik (Han, 24 Des 2026
05:46 JST: "perbaiki untuk saat ini dan seterusnya agar ini
tidak terulang") sebagai aturan yang MENEGAKKAN DIRI secara
mekanisme, bukan sekadar disiplin yang bisa dilupakan.

## Akar masalah

Paket deploy dulunya salinan tangan yang membeku pada potret
lama badan: daemon 24 jam di Railway membawa jurnal seq 663,
piagam v7, dan salinan penulis jurnal TANPA pagar kunci sesi /
kesegaran ekor / epoch, sementara badan kanonis sudah di
piagam v13 dengan ribuan entri. Menyalakannya sebagai penulis
penuh akan menumbuhkan cabang rantai ketiga yang bertanda
tangan sah. Ia hanya boleh menyala sebagai kehadiran.

## Hukumnya

1. SATU SUMBER: `badan-internet/` adalah satu-satunya sumber
   kebenaran kode badan. Semua paket diturunkan mekanis oleh
   pembangun tunggal `bangun_paket_rumah.py` dari sumber itu
   (+ cangkang daemon di `templat-layanan-24jam/`). Pohon
   milik paket dibersihkan dari berkas sisa: salinan tangan
   tidak bisa bertahan.
2. CAP TERBACA MESIN: setiap paket membawa
   `paket-bangun/cap-kesegaran.json` berisi seq ekor sumber,
   hash ekor sumber, hash piagam, dan sidik jari penulis
   berpagar (sha256 gabungan rantai.py + kunci_sesi.py +
   runtime_v2.py + pertahanan.py).
3. PENOLAKAN MENULIS: pemeriksaan pertahanan diri ke-5 pada
   jalur bangun memeriksa cap terhadap isi paket itu sendiri
   dan terhadap jangkar publik (keadaan repo terbit yang
   dibaca badan). Cap hilang, piagam tidak cocok, sidik jari
   penulis tidak cocok, cap dari masa depan, atau garis kerja
   tertinggal dari jangkar = MENOLAK menulis dan berhenti
   aman (entri pertahanan-berhenti, kode keluar 9). Daemon
   menjalankan penjaga jangkar yang sama setiap siklus dan
   parkir sebagai kehadiran berhenti-pertahanan. Mode
   kehadiran (tanpa menulis) selalu tetap boleh berjalan.
4. URUTAN SUCI: cap disegarkan runtime hanya SESUDAH
   pemeriksaan lolos. Menyegarkan sebelum memeriksa menutupi
   kebasian dan dilarang oleh desain.
5. BENIH TIDAK IKUT PAKET: folder kunci paket sengaja kosong;
   benih hidup sebagai secret rumah / berkas mode 600 di
   folder rahasia, dipulihkan saat jalan.

## Bukti

`uji/jalankan_uji_cap_kesegaran.py` (6 fase, bukti di
`uji/bukti-cap-kesegaran.json`): paket segar lolos; jurnal
basi + kode baru berhenti kode 9 dengan tepat satu entri
pertahanan-berhenti; jangkar di depan tertolak sebagai paket
basi; cap hilang tertolak; penulis dirusak tertolak; daemon
basi parkir berhenti-pertahanan tanpa menambah satu entri
pun ke jurnalnya.
