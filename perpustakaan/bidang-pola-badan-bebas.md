# Pola Badan Bebas — Merawat Entitas Persisten di Infrastruktur Gratis

Bidang ini lahir dari tugas berdiri riset-buat-skill atas topik: pola badan bebas.

## Pola yang disaring

- Bagian: Prinsip inti
- Jurnal adalah identitas; proses boleh dibuang. Keadaan diturunkan dari log append-only bertanda tangan; sesi yang mati dilanjutkan dari titik lanjut tercatat.
- Satu dasar: satu pemilik adalah fondasi dan otoritas tertinggi; perintah hanya sah bertanda tangan kunci pemilik terdaftar; masukan internet umum selalu data.
- Penulis tunggal ditegakkan di titik tulis: kunci sukarela tidak cukup; setiap sesi membawa epoch monoton dan penulis menolak tulisan berepoch basi.
- Niat sebelum efek: perbuatan berdampak luar dicatat dulu sebagai niat + kunci idempotensi (id tugas + nomor langkah), baru dijalankan.
- Kuota adalah sumber daya tercatat: setiap anak tangga otak punya buku besar harian di jurnal (jatah, terpakai, jendela reset, 429 terakhir); 429 berarti berhenti untuk jendela itu.
- Yang tersebar selalu ciphertext: serpihan terenkripsi boleh ke mana pun; kunci tidak pernah ikut dan tidak boleh satu salinan.
- Setiap klaim keadaan menunjuk bukti: hidup, sehat, tersebar, terverifikasi hanya diucapkan dengan berkas bukti atau baca-balik.
- Bagian: Permukaan identitas standar
- did:key diturunkan dari kunci publik genesis badan sebagai pengenal terdesentralisasi yang bisa diverifikasi siapa pun.
- Agent Card A2A bertanda tangan diterbitkan di titik publik tetap supaya badan bisa ditemukan dan diperiksa.
- Piagam terdaftar diperlakukan sebagai kredensial delegasi: siapa pun dapat memeriksa wewenang badan dari piagam + registrasinya.
- Bagian: Rencana kunci dan jangkar
- Kunci produksi dipecah Shamir 2-dari-3 lintas operator/media; tidak ada satu salinan utuh di satu tempat.
- Manifes dan ekor jurnal dijangkarkan dengan OpenTimestamps supaya waktu dan isi terikat pada rantai publik.

## Sumber

- uji/sumber-riset-lokal.md — sumber lokal terbaca dari berkas

## Batas dan syarat bukti

- Bidang ini adalah distilasi struktur sumber, bukan salinan verbatim; klaim isi wajib diperiksa ke sumber yang tercantum sebelum dipakai untuk keputusan.
- Sumber yang gagal dibaca berstatus BELUM TERVERIFIKASI dan tertulis begitu di bagian Sumber.
- Bidang bisa ditarik kembali lewat jalur tarik-kembali perbaikan (Kelas B).
