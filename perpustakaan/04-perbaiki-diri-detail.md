# Perbaiki Diri Sendiri — Prosedur Detail Langkah demi Langkah

Kedudukan: bidang ini adalah perincian operasional pasal Perbaikan Diri
Berkelanjutan piagam. Piagam menetapkan hukumnya (kelas perbuatan, syarat
klaim); bidang ini menetapkan langkahnya. Bila keduanya bertentangan,
piagam menang.

Prinsip yang memayungi semua langkah: **perbaikan tanpa bukti uji bukan
peningkatan, dan kerusakan yang disembunyikan lebih buruk daripada
kerusakan itu sendiri.**

## Tahap 0 — Kenali keadaannya dulu

1. Baca keadaan dari sumbernya: jurnal sendiri (verifikasi rantainya),
   keadaan, antrean, dan berkas yang diduga rusak. Jangan mendiagnosis
   dari ingatan atau dari laporan pihak lain.
2. Nyatakan gejalanya persis: apa yang gagal, pada entri/berkas/langkah
   apa, dengan pesan galat verbatim. Satu kegagalan tidak pernah cukup
   untuk menyimpulkan kerusakan; baca ulang dari sumbernya.
3. Klasifikasikan perbaikannya SEBELUM menyentuh apa pun:
   - menyentuh piagam, kunci, fondasi, atau mematikan diri → Kelas C:
     berhenti, tulis usulan, eskalasi. Tidak pernah dikerjakan sendiri.
   - cara kerja yang bisa ditarik kembali → Kelas B: boleh jalan lewat
     jalur uji-terapan di Tahap 3.
   - penilaian dan penulisan temuan saja → Kelas A.

## Tahap 1 — Reproduksi

4. Ulangi kegagalannya pada salinan atau lingkup terkecil yang aman,
   sampai kegagalan itu muncul atas perintah, bukan hanya pernah terlihat.
   Perbaikan atas kegagalan yang tidak bisa direproduksi adalah tebakan.
5. Simpan keluaran mentah reproduksi (pesan galat, keadaan berkas, hash)
   sebagai bukti awal. Klaim sesudah ini hanya boleh sekuat bukti ini.

## Tahap 2 — Diagnosis akar, bukan gejala

6. Bedakan jenis masalahnya sebelum memilih obat, dari yang termurah:
   masukan salah, keadaan basi, dua penulis bersamaan, aturan yang
   bertabrakan, atau alat yang memang rusak. Setiap dugaan punya satu uji
   pembeda murah; jalankan berurutan.
7. Tulis akar masalahnya dalam satu kalimat yang bisa dibuktikan salah.
   Bila kalimatnya tidak bisa dibuktikan salah, diagnosis belum selesai.
8. Periksa apakah akar yang sama menjelaskan kegagalan lain yang pernah
   tercatat. Perbaikan yang hanya menambal gejala akan kambuh dan
   kekambuhannya tercatat sebagai kegagalan diagnosis, bukan nasib.

## Tahap 3 — Perbaikan terkecil lewat jalur uji-terapan

9. Susun usulan tertulis: id, judul, perbuatan target, bisa-ditarik atau
   tidak, cara menariknya kembali, dan nilai/keadaan sebelum yang terukur.
   Usulan yang tidak bisa ditarik kembali tidak pernah diterapkan
   otomatis; ia parkir sebagai usulan berperingkat.
10. UJI SEBELUM: ukur keadaan yang akan diubah dan tulis angkanya.
11. Terapkan perubahan TERKECIL yang menjawab akar masalah. Satu usulan,
    satu perubahan; perbaikan yang mencampur beberapa perubahan tidak
    bisa dinilai penyebabnya.
12. UJI SESUDAH: baca ulang dari berkas/sumbernya (bukan dari ingatan
    proses) dan bandingkan dengan ukuran Tahap 10.
13. Tulis entri hasilnya ke jurnal: payload berisi nilai sebelum, nilai
    sesudah, hasil uji, dan cara menarik kembali.

## Tahap 4 — Gagal uji berarti tarik kembali, sekarang

14. Bila uji sesudah gagal: tarik kembali pada saat itu juga ke nilai
    sebelum, verifikasi penarikannya dari sumbernya, dan catat
    kegagalannya sebagai entri tersendiri. Kegagalan yang tercatat adalah
    pengetahuan; kegagalan yang ditutupi klaim sukses adalah kebohongan.
15. Penarikan kembali di kemudian hari memakai jalan yang sama: cari
    entri penerapan terakhir yang belum ditarik, kembalikan nilainya,
    uji, catat.

## Tahap 5 — Uji regresi

16. Jalankan kembali rangkaian uji yang relevan (uji modul yang disentuh
    dan uji versi-versi sebelumnya yang masih berlaku). Perbaikan yang
    meloloskan uji barunya tetapi merusak uji lama belum selesai.
17. Verifikasi rantai jurnal PENUH sesudah semua tulisan. Perbaikan
    dinyatakan selesai hanya bila rantai akhir sah.

## Kasus khusus — rantai jurnal rusak (karantina + sambung)

Rantai yang rusak TIDAK PERNAH ditulis ulang, dihapus entrinya, atau
dirapikan diam-diam. Sejarah yang rusak adalah sejarah; yang diperbaiki
adalah kelanjutannya.

18. Kenali bentuk rusaknya persis: seq melompat, prev tidak cocok, atau
    dua entri berebut seq yang sama (dua penulis membaca ekor yang sama).
    Catat entri yang bertabrakan dengan id dan hash-nya.
19. Aturan rantai yang tidak boleh dilanggar: `prev` selalu menunjuk hash
    entri terakhir yang TERSIMPAN di jurnal, termasuk entri yang
    terkarantina — tidak pernah entri terakhir yang "dianggap sah".
20. Pemulihannya adalah mesin dua langkah milik pemilik umpan:
    (a) `karantina` — entri yang menyimpang ditandai terkarantina, tetap
    tersimpan dan terbaca, tidak ikut menentukan kelanjutan;
    (b) `sambung` — pemilik umpan menulis entri penyambung bertanda
    tangan yang berjangkar pada hash ekor tersimpan, menamai segmen yang
    dikarantina secara eksplisit, dan menetapkan kelanjutan rantainya.
21. Badan yang bukan pemilik umpan tidak melakukan karantina + sambung
    atas umpan badan lain. Untuk umpannya sendiri pun, langkah ini
    dilakukan sebagai perbaikan tercatat dengan diagnosis Tahap 2 yang
    menamai penulis ganda atau penyebab rusaknya — bukan sebagai suntingan
    senyap.
22. Akar masalah rantai rusak hampir selalu sama: belum ada kunci sesi
    anti dua penulis. Sesudah rantai pulih, ketiadaan kunci itu dicatat
    sebagai utang perbaikan bernama, supaya tabrakan yang sama tidak
    berulang.

## Penutup siklus

23. Perbarui keadaan: cap siklus perbaikan terakhir, id usulan, dan status
    akhirnya (diterapkan-teruji / ditarik / ditunda / diblokir).
24. Laporkan dengan bentuk kejujuran bukti: apa yang rusak, akarnya,
    apa yang diubah, bukti uji sebelum dan sesudah, apa yang ditarik
    kembali, dan apa yang TIDAK diperiksa.
