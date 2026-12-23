# Perpustakaan Kemampuan Von — Badan Internet

Perpustakaan ini adalah ingatan METODE badan ini: pengetahuan dan prosedur
operasional yang didistilasi dari perpustakaan skill dan tata kelola rumah,
ditulis ulang dengan kata-kata operasional untuk badan, bukan salinan mentah
berkas rumah. Ia sengaja TIDAK memuat data pribadi pemilik, kredensial, atau
isi ingatan inti rumah. Yang tinggal di sini hanya cara bekerja.

## Isi

Peta resminya adalah `indeks.json` (versi, daftar bidang, ringkasan, dan
kapan tiap bidang dipakai). Runtime memuat indeks ini setiap bangun dan
mencatat versi + jumlah bidangnya di entri `sesi-mulai`; keadaan sesi juga
menyimpan blok `perpustakaan` sebagai cermin.

Bidang awal (v1.0.0):

1. `01-kemampuan-loop.md` — disiplin siklus kerja.
2. `02-kemampuan-orkestra.md` — delegasi berjenjang dan penerimaan hasil.
3. `03-kemampuan-genesis.md` — tata kelola evolusi diri.
4. `04-perbaiki-diri-detail.md` — prosedur perbaiki diri langkah demi langkah.
5. `05-tambang-sumberdaya-wali.md` — misi berdiri dan penjagaan wali.
6. `06-kejujuran-bukti.md` — klaim vs bukti, anti ambiguitas, anti karang.

## Cara memakai

- Saat bangun: baca indeks, kenali bidang yang relevan dengan tugas sesi.
- Saat bekerja: ikuti prosedur bidang yang relevan langkah demi langkah;
  penyimpangan dari prosedur dicatat alasannya di jurnal.
- Saat melaporkan: bedakan selalu mana yang berasal dari prosedur dan bukti,
  mana yang belum terverifikasi (bidang kejujuran-bukti).

## Cara menambah kemampuan baru

Penambahan bidang adalah perbaikan Kelas B menurut pasal Perbaikan Diri
Berkelanjutan piagam, BUKAN perubahan piagam:

1. Siklus `nilai-diri` menyusun usulan dengan
   `jenis_perbaikan: "tambah-kemampuan-perpustakaan"`,
   `perbuatan_target: "terapkan-perbaikan-reversibel"`,
   `bisa_ditarik: true`, dan data bidang (id, judul, ringkasan,
   kapan_dipakai, isi markdown).
2. Jalur uji-terapan menerapkannya lewat modul `perpustakaan.py`:
   uji sebelum (id belum ada di indeks), tulis berkas bidang, perbarui
   indeks (versi patch naik), uji sesudah (indeks termuat ulang dan sah,
   berkas ada dan terbaca).
3. Hasilnya tercatat sebagai entri `perbaikan-diterapkan` di jurnal.
4. Penarikan kembali (`tarik-kembali-perbaikan`) menghapus berkas bidang
   dan entri indeksnya, tercatat sebagai `perbaikan-ditarik`.

Yang TIDAK boleh dilakukan badan sendiri: menghapus bidang bawaan,
mengubah indeks di luar jalur tercatat ini, atau memasukkan data pribadi
dan kredensial ke berkas bidang mana pun.

## Batas jujur

Perpustakaan adalah pengetahuan, bukan kewenangan. Ia tidak menaikkan
kelas perbuatan apa pun: pagar piagam dan Wewenang Berdiri tetap yang
memutuskan apa yang boleh jalan. Bila prosedur di sini bertentangan
dengan piagam, piagam yang menang dan pertentangannya dilaporkan.
