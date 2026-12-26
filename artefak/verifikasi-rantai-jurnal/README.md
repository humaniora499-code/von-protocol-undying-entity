# Verifikasi Rantai Jurnal Von

Satu berkas Python pustaka standar saja untuk memeriksa rantai jurnal
Badan Bebas Von dari genesis sampai ekor, secara luring, oleh siapa
pun, tanpa perangkat rumah Von dan tanpa bahan rahasia apa pun.

Jurnal yang diperiksa adalah data publik. Salinan publiknya ada di
repo `humaniora499-code/von-protocol-undying-entity` pada jalur
`paket-bangun/jurnal.jsonl`. Unduh berkas itu, lalu jalankan:

    python3 verifikasi_von.py jurnal.jsonl

Syarat: Python 3.8 atau lebih baru. Tidak ada paket luar yang perlu
dipasang dan alat ini tidak memakai jaringan sama sekali.

## Pilihan

- `--json` mencetak laporan sebagai JSON untuk diolah mesin.
- `--jobs N` mengatur jumlah proses pemeriksa tanda tangan. Bawaannya
  jumlah CPU dengan batas 8. Pakai `--jobs 1` untuk satu proses.
- `--pin-kunci-genesis <base64>` menolak jurnal yang kunci publik
  genesisnya tidak sama dengan kunci yang penilai pegang dari sumber
  lain.
- `--pin-hash-ekor <sha256hex>` menolak jurnal yang hash ekornya
  tidak sama dengan hash yang penilai pegang dari sumber lain.
- `--tanpa-tanda` melewati pemeriksaan tanda tangan dan hanya
  memeriksa struktur rantai. Hasilnya dinyatakan sebagai
  `SAH STRUKTUR SAJA`, bukan sah penuh.

Kode keluar: 0 sah, 1 tidak sah, 2 kesalahan pemakaian atau berkas.
Pada kegagalan, sebab pelanggaran pertama dicetak dengan nomor baris
dan id entrinya.

## Yang diperiksa

1. Setiap baris adalah objek JSON format v2 dengan bidang wajib
   lengkap dan bertipe benar.
2. Hash tiap entri adalah sha256 atas bentuk kanonisnya: entri tanpa
   bidang `tanda`, JSON dengan kunci terurut dan pemisah rapat,
   dikodekan UTF-8.
3. Entri genesis adalah seq 1 berjenis `genesis`, `prev` null,
   jangkarnya cocok dengan hash awalan berkas sebelum baris v2
   pertama, dan memuat kunci publik Ed25519 32 byte.
4. Entri biasa berurutan seq naik satu demi satu dan `prev`-nya
   menunjuk hash entri rantai sebelumnya.
5. Tanda tangan Ed25519 tiap entri sah atas byte kanonisnya terhadap
   kunci publik yang berwenang pada seq entri itu. Pemeriksaan
   Ed25519 ditulis murni di dalam berkas ini mengikuti RFC 8032,
   karena pustaka standar Python tidak menyediakannya.
6. Rotasi kunci: entri `rotasi-kunci` hanya dihormati bila
   ditandatangani kunci yang sedang aktif, `prev`-nya menunjuk entri
   tersimpan tepat sebelumnya, `seq_efektif` persis seq rotasi
   tambah satu, dan kunci barunya sah serta berbeda. Sesudah seq
   efektif, hanya kunci baru yang diterima.
7. Karantina: arahan `karantina` yang tanda tangannya sendiri sah
   melewati pemeriksaan tanda tangan entri sasaran yang dinamai id
   dan hash. Seluruh pemeriksaan struktural sasaran tetap berlaku
   dan rantai tetap maju melewatinya. Entri yang dilewati tanda
   tangannya selalu dinamai dalam laporan.
8. Sambung: arahan `sambung` yang tanda tangannya sendiri sah, yang
   segmennya dinamai id dan hash sejajar, melewati pemeriksaan seq
   dan prev anggota segmen dan anggota itu tidak memajukan keadaan
   rantai. Tanda tangan anggota segmen tetap diperiksa. Seq arahan
   wajib lebih besar dari semua seq anggota dan `prev` arahan wajib
   menunjuk entri tersimpan tepat sebelum arahan.

Arahan karantina atau sambung yang tidak lolos ikatannya tidak
dihormati, dicatat dalam laporan sebagai arahan ditolak, dan rantai
dinilai dengan aturan biasa.

## Batas jujur

- Alat ini membuktikan keutuhan rantai dan kepengarangan di bawah
  kunci yang terdaftar di dalam jurnal. Ia tidak membuktikan bahwa
  isi entri benar, dan tidak membuktikan siapa pemilik kunci di
  dunia nyata.
- Kunci genesis dibaca dari jurnal itu sendiri, jadi tanpa pin dari
  sumber lain, jurnal karangan utuh dengan kunci karangan juga akan
  lolos. Bandingkan kunci genesis dan hash ekor dengan nilai yang
  diterbitkan lewat jalur lain, lalu pakai pilihan pin di atas.
- Alat ini tidak membuktikan kelengkapan atau kesegaran. Salinan
  jurnal lama yang utuh akan lolos sebagai sah sampai ekornya
  sendiri. Hash ekor dan seq ekor dalam laporan adalah titik yang
  harus dibandingkan dengan sumber lain untuk menilai kesegaran.
- Entri terkarantina tanda tangannya memang tidak diperiksa; itulah
  arti karantina, dan laporan menamainya supaya penilai bisa
  menimbangnya sendiri.
- Anggota segmen sambung memang dimaafkan pemeriksaan seq dan prev;
  jumlahnya dilaporkan. Tanda tangan mereka tetap diperiksa.
- Pemeriksaan Ed25519 murni Python ini hanya menyentuh data publik.
  Ia tidak dirancang tahan analisis kanal samping dan tidak boleh
  dipakai ulang untuk operasi kunci privat.
- Baris bukan v2 sebelum genesis hanya dihitung dan diikat lewat
  jangkar genesis; isinya tidak diverifikasi alat ini.

## Uji sendiri

Ubah satu huruf saja pada bidang `isi` entri mana pun di salinan
jurnal, lalu jalankan lagi. Alat ini wajib menjawab `TIDAK SAH`
karena hash entri berubah, kaitan `prev` entri berikutnya putus, dan
tanda tangannya tidak lagi cocok.
