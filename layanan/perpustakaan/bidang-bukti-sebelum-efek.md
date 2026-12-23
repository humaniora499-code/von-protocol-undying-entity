# Bukti-Sebelum-Efek — Putusan Gerbang Tercatat Sebelum Efek

Bidang ini menanamkan pengetatan yang disetujui pemilik
(Han, 24 Des 2026 06:53 JST) atas temuan verifikasi preseden
Janus (Mustafa Arslan, arXiv:2609.38266): pada Janus, usulan
sebuah langkah, putusan atasnya, dan jawaban validator harus
tahan lama dalam log yang ditandatangani dan di-hash-chain
SEBELUM langkah itu boleh berjalan. Verifikasi rumah atas
lima protokol (laporan verifikasi-lima-protokol-deepseek)
menemukan satu celah nyata dan sempit pada jurnal badan ini:
gerbang piagam memutuskan di dalam proses yang sama dengan
eksekusi, dan putusan DIIZINKAN belum selalu menjadi entri
jurnal bertanda tangan yang tahan lama sebelum efek dilepas.
Bidang ini adalah hukum operasional penutup celah itu.

## A. Aturannya

- Setiap perbuatan yang melewati gerbang Wewenang Berdiri
  (Kelas A, Kelas B, dan perbuatan belum bernama di bawah
  hukum penutup) wajib lebih dulu melahirkan entri jurnal
  bertanda tangan jenis `usulan-putusan`, berisi: usulan
  langkah (id tugas, nomor langkah, jenis tugas, perbuatan,
  ringkasan), kelas wewenang yang dipakai, dasar piagamnya,
  dan putusan (diizinkan + alasan).
- Efek perbuatan hanya boleh dilepas SESUDAH entri putusan
  itu tersimpan. Untuk Kelas B, entri laporan-wewenang
  datang sesudah entri putusannya, bukan sebelumnya.
- Penolakan Kelas C tetap tercatat sebagai entri
  `wewenang-tolak`, dan hasil langkah yang diblokir menaut
  id entri penolakannya (tolak_id).
- Catatan hasil langkah menaut putusannya (putusan_id dan
  putusan_seq pada hasil di antrean), dan entri checkpoint
  serta tugas-selesai membawa rujukan putusan per langkah.
  Auditor menurunkan ulang rantai putusan -> efek dari
  berkas jurnal saja, tanpa antrean dan tanpa keadaan.

## B. Gagal tertutup

Bila entri putusan gagal ditulis (jurnal tidak dapat
ditulis, penulis ditolak pagar epoch, sebab apa pun),
putusan berubah menjadi TIDAK diizinkan dan efek tidak
jalan. Bukti mendahului perbuatan, selalu; perbuatan yang
tidak bisa dibuktikan lebih dulu tidak dilakukan. Hasil
periksa menandai keadaan ini sebagai gagal_putusan supaya
pemanggil membedakannya dari penolakan kelas.

## C. Cara memverifikasi (untuk penilai mana pun)

1. Validasi rantai jurnal penuh: setiap entri usulan-putusan
   adalah entri bertanda tangan biasa di dalam rantai.
2. Untuk satu tugas, baca entri tugas-selesai-nya: ekornya
   membawa rujukan putusan per langkah sebagai JSON.
3. Setiap putusan_id yang dirujuk harus ada di jurnal,
   payloadnya menamai tugas dan nomor langkah yang sama,
   dan seq putusan < seq entri hasil yang mencatat efeknya.
4. Menghapus atau mengubah satu entri putusan merusak
   rantai dan tertangkap validasi penuh serta pemeriksaan
   pertahanan diri (sub-pemeriksaan rantai tidak sah).
Suite pembuktinya: uji/jalankan_uji_bukti_sebelum_efek.py,
bukti berangkanya di uji/bukti-bukti-sebelum-efek.json.

## D. Batas yang dinyatakan apa adanya

- Yang diambil dari Janus hanyalah prinsip urutannya.
  Mesin saga dan arsitektur satu-node-tanpa-jangkarnya
  TIDAK diambil: badan ini justru lebih kuat di titik yang
  Janus akui lemah, karena jurnal badan berjangkar publik,
  tersalin di banyak operator, dan dijaga beacon.
- Entri putusan membuktikan putusan gerbang mendahului
  CATATAN hasil langkah di jurnal; ia bukan bukti waktu
  mutlak terhadap pihak ketiga (cap waktu tetap dari jam
  badan dan rantai hash-nya, diperkuat jangkar publik).
- Tanpa penulis terpasang, periksa() adalah pengklasifikasi
  murni dan hasilnya tidak membawa putusan tercatat;
  runtime produksi selalu memasang penulis, jadi jalur
  tanpa putusan tercatat tidak pernah menggerakkan efek.
