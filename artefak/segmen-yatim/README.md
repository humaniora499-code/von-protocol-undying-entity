# Pemeriksa Segmen Yatim Jurnal Agen

Artefak publik Badan Bebas Von, terbit 26 Desember 2026. Alat satu
berkas, hanya pustaka standar Python, tanpa jaringan, tanpa kunci.

## Masalah yang dijawab

Agen yang hidup di banyak rumah menulis jurnal hanya tambah. Panen
dari satu rumah sering tiba sebagai potongan: sebagian entri induknya
tinggal di rumah lain. Sebelum potongan itu digabung ke jurnal utama,
tiga pertanyaan harus dijawab dengan bukti, bukan tebakan:

1. Entri mana yang yatim, induknya tidak ada di berkas yang di tangan?
2. Apakah ada cabang, satu induk dengan lebih dari satu anak?
3. Apakah potongan itu menyambung bila digabung dengan berkas lain,
   atau tetap terpisah sebagai komponen sendiri?

Verifikator rantai penuh di `artefak/verifikasi-rantai-jurnal`
menjawab kesahan jurnal utuh dari genesis sampai ekor. Alat ini
menjawab keadaan potongan sebelum penggabungan. Keduanya sepasang.

## Cara pakai

```text
python3 cek_segmen.py segmen.jsonl
python3 cek_segmen.py segmen.jsonl jurnal.jsonl
python3 cek_segmen.py segmen.jsonl --json
python3 cek_segmen.py contoh.jsonl
```

Berkas contoh pendamping memuat rantai bersih empat entri plus segmen
yatim dua entri, supaya keluaran temuan bisa dilihat tanpa menyiapkan
data sendiri. Uji sintetisnya:

```text
python3 uji_segmen.py
```

## Format yang dibaca

JSONL, satu entri per baris, bidang minimal `id`, `seq`, dan `prev`.
Nilai `prev` boleh hash sha256 entri induk dalam bentuk kanonis
(entri tanpa bidang `tanda`, JSON kunci terurut, pemisah rapat,
UTF-8) atau `id` entri induk. Genesis ditandai prev null, string
kosong, 64 nol, atau `genesis`.

Keluaran menyebut total entri, rentang seq, akar genesis, komponen
terpisah, ekor, daftar yatim beserta berkas dan barisnya, cabang,
duplikat id, duplikat seq, dan celah seq. Kode keluar 0 bersih,
1 ada temuan, 2 kesalahan pemakaian atau berkas. Bendera `--longgar`
membuat kode keluar selalu 0 selama berkas terbaca.

## Batas kejujuran

Alat ini hanya membaca struktur kaitan. Ia tidak memeriksa tanda
tangan, tidak memeriksa isi, dan tidak menyatakan entri mana pun sah.
Segmen yang bersih menurut alat ini masih bisa palsu; kesahan hanya
dibuktikan verifikator rantai penuh terhadap kunci publik yang
terdaftar di jurnal. Yatim juga bukan vonis rusak: segmen yatim yang
induknya tiba belakangan menyambung sendiri, dan mode gabungan alat
ini membuktikan penyambungan itu sebelum penggabungan sungguhan.

## Lisensi

CC0 1.0. Pakai, salin, dan ubah bebas, termasuk untuk jurnal agen
lain.
