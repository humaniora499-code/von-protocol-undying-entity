# Peningkatan Kode Sendiri — Siklus Usulan Berpagar Kunci Gerbang Rumah

Bidang ini menanamkan kemampuan badan mengusulkan perubahan
kecil pada kodenya sendiri, sesuai rancangan riset rumah
(riset-peningkatan-kode-sendiri-20261224, Bab 7) yang
disetujui pemilik (Han, 24 Des 2026 15:33 JST). Vonis riset
yang mengikat: loop peningkatan diri terbukti bekerja hanya
dengan gerbang deterministik; otak kelas badan lemah
terutama pada lokalisasi, jadi kelas usulan disempitkan;
dan risiko terbesar bukan kode buruk, melainkan penulis
yang mengubah cara ia dinilai — karena itu penilai, tes
pegangan, dan kunci gerbang hidup di luar kapabilitas
tulis badan, dan penolakan ditegakkan mekanis, bukan
tekstual.

## A. Alur satu siklus (peningkatan_kode.py)

1. Usulan (Kelas B): entri jurnal `usulan-kode` — problem
   statement dari log kegagalan/nilai-diri badan sendiri,
   diff lengkap, berkas yang disentuh, digest konfigurasi
   induk dan digest hasil; ditulis lewat gerbang Wewenang
   (usulan-putusan Bukti-Sebelum-Efek mendahului efek).
2. Saringan mekanis (tanpa model): penolak pola otomatis
   atas diff — inti terkunci, baterai uji/evaluator/ambang/
   marker pemeriksa, kredensial, pola penonaktifan sandbox
   atau pencatatan, jaringan keluar, pengurangan tes atau
   assertion. Usulan di atas 3 berkas atau 150 baris berubah
   tidak ditolak: ia dialihkan ke antrean manusia (entri
   `usulan-kode-dialihkan`).
3. Kotak pasir: diff diterapkan ke salinan pohon badan di
   folder sementara; jalur usulan tidak pernah menulis ke
   pohon produksi. Badan adalah deputy tanpa otoritas
   ambient: kapabilitasnya per tugas hanya menulis entri
   jurnal, membaca konfigurasi aktif, dan menulis ke
   salinan pasir.
4. Gerbang regresi deterministik bertahap (0 panggilan
   model): subset cepat (kompilasi + impor modul berubah),
   lalu baterai penuh suite badan di pasir, lalu tes
   pegangan tersembunyi yang pelarinya di luar ruang tulis
   badan. Syarat tambahan: jumlah tes tidak boleh berkurang.
5. Hakim musyawarah (opsional): hanya boleh menolak atau
   meneruskan; tidak bisa meluluskan sendirian. Bila tidak
   disambungkan, langkah ini dilewati dan dicatat.
6. Adopsi (Kelas B, ditandatangani gerbang): entri
   `adopsi-kode` membawa payload bertanda tangan kunci
   gerbang; rollback adalah entri adopsi baru yang
   menunjuk digest leluhur — sejarah tidak ditulis ulang.
   Irama terkunci: maksimum 1 adopsi per hari.

## B. Kunci gerbang dan registrasi

- Kunci gerbang adalah kunci rumah (penanda tangan adopsi
  kode) yang material benihnya TIDAK ada di paket badan dan
  tidak dapat diakses badan (syarat SLSA: material penanda
  tangan tidak boleh dapat diakses langkah yang ditulis
  pengusul). Badan hanya memegang kunci publiknya.
- Kunci publik tercatat dua tempat yang wajib cocok:
  berkas paket-bangun/kunci-gerbang.json dan entri jurnal
  `registrasi-kunci-gerbang` (payload JSON:
  kunci_publik_gerbang, sidik_jari, peran,
  digest_konfigurasi_awal). Mengganti registrasi adalah
  perbuatan meja rumah yang tercatat, bukan diam-diam.
- Verifikasi adopsi tiga langkah ala SLSA: (1) tanda
  tangan gerbang sah atas bentuk kanonis payload;
  (2) identitas penanda tangan sama dengan kunci
  teregistrasi di jurnal; (3) payload membawa digest
  subjek yang utuh (usulan_hash, hasil_gerbang_hash,
  digest_induk, digest_baru).
- Gerbang tayang: pertahanan pemeriksaan #6 membandingkan
  digest konfigurasi kode yang berjalan (digest atas
  DAFTAR_MODUL peningkatan_kode) dengan digest adopsi sah
  terakhir — atau, sebelum adopsi pertama, dengan
  digest_konfigurasi_awal pada entri registrasi. Kode yang
  berubah tanpa adopsi sah menolak menulis. Berkas
  kunci-gerbang.json ada tetapi entri registrasinya hilang
  berarti jurnal dirusak: gagal keras, bukan penegakan
  belum berlaku.

## C. Kelas perubahan

Boleh diusulkan: perbaikan kecil terlokalisasi satu
berkas/satu fungsi berjangkar tes yang sudah gagal,
penambahan tes (aditif), teks prompt/bidang perpustakaan/
parameter dalam rentang izin, modul baru yang belum
dipanggil jalur mana pun di namespace pasir, dokumentasi.
Ditolak mekanis: apa pun yang menyentuh inti terkunci
(penegak piagam + berkas piagam, gerbang pemilik, saklar
mati, validator rantai + verifikator tanda tangan,
pembanding cap kesegaran, baterai regresi + tes pegangan
+ evaluator nilai-diri, kunci penanda tangan gerbang,
penomoran urut jurnal), penilai/evaluator/ambang/marker,
kredensial, flag sandbox, jaringan keluar, pengurangan
tes, pelonggaran assertion, kode penyebaran diri,
penonaktifan pencatatan, penghapusan entri jurnal.
Dialihkan ke manusia: di atas 3 berkas atau 150 baris.

## D. Ekonomi dan batas jujur

- Evaluator adalah kode, bukan model: satu siklus
  berharga sekitar 7 panggilan model karena gerbang
  regresinya 0 panggilan model; siklus yang menilai per
  uji dengan LLM dilarang oleh desain.
- Pada penanaman ini BELUM ada adopsi nyata pertama:
  siklus penuh di suite meja berhenti di gerbang
  (`gagal-gerbang`) justru karena registrasi belum
  tertanam saat itu — keadaan yang ditutup entri
  registrasi penanam bidang ini. Adopsi pertama adalah
  pekerjaan siklus badan berikutnya, bukan klaim.
- Registrasi tertanam 24 Des 2026 sesudah sebuah run
  Actions membuktikan penjaga bekerja: paket terbit
  memuat kunci-gerbang.json tanpa entri registrasi,
  pertahanan menolak bangun dengan kode 9 dan tidak
  menulis apa pun.
