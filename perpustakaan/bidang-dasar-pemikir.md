# Dasar Pemikir — Musyawarah Banyak Otak di Atas Registri Anak Tangga

Bidang ini menanamkan dasar kode berpikir Badan Internet
sesuai perintah pemilik (Han, 24 Des 2026 15:21 JST:
"buat dasar kode dia pemikir kalo begitu, maksimalkan
segala source bahkan otak murah sekalipun"). Konteksnya:
tangga otak badan selama ini praktis cuma satu anak tangga
hidup, konektor Gemini rumah, sehingga badan berpikir
dengan satu otak pinjaman tanpa cadangan dan tanpa
musyawarah.

## A. Registri anak tangga dan buku kuota (tangga_otak.py)

- Setiap sumber otak gratis adalah anak tangga tercatat di
  paket-bangun/tangga-otak.json: id, jenis adaptor, model,
  kuota harian, jam reset UTC, status (hidup / mati /
  belum-ada-kunci / belum-diprobe), peringkat dan skor dari
  uji banding, dan catatan batasnya.
- Buku kuota hidup di registri yang sama: jendela kuota
  dihitung dari jam reset tiap tangga; tiap panggilan
  tercatat (catat_pakai) dan sisa kuota menurun; sesudah
  jendela berganti, kuota pulih penuh. Penjadwal
  (tangga_tersedia) hanya menawarkan tangga berstatus hidup
  dengan sisa kuota di atas nol, terurut peringkat bukti;
  lokal-deterministik selalu anak tangga terakhir dan tak
  pernah habis.
- Kunci dibaca dari, urut: variabel lingkungan
  VON_KUNCI_<LAYANAN>, lalu toko kredensial badan (nilai
  tidak pernah dicetak, tidak pernah masuk berkas paket).
  Sumber yang kini menuntut kartu dicatat ditolak di
  registri, tidak dipaksa.
- Tangga mati dilewati otomatis; probe ulang berkala
  dijalankan tugas berdiri nilai-model (probe_satu /
  probe_semua menulis status dari bukti respons, bukan
  dari harapan).

## B. Musyawarah (pemikir.py)

1. Sebar: pertanyaan dikirim ke semua tangga yang
   ditawarkan penjadwal (dibatasi maks peserta).
2. Kritik silang anonim: tiap peserta menilai jawaban
   peserta lain yang disebut Jawaban A/B/C tanpa nama
   model, supaya yang dinilai isi, bukan reputasi.
3. Sintesis: tangga berperingkat bukti tertinggi yang
   masih hidup dan berkuota menulis jawaban akhir dari
   draf + kritik; bila sintesis gagal, draf peserta
   berperingkat tertinggi dipakai dan kegagalannya dicatat.
4. Catatan: seluruh proses menjadi satu entri jurnal
   jenis `musyawarah` (muatan JSON: pertanyaan, mode yang
   diminta, mode aktual, peserta, ringkasan jawaban dan
   kritik per tangga, penyintesis, jawaban akhir, catatan
   kejujuran). Entri putusan Bukti-Sebelum-Efek
   (usulan-putusan atas perbuatan 'musyawarah-pemikir')
   ditulis gerbang Wewenang SEBELUM musyawarah berjalan,
   dan hasil langkah menaut putusan_id-nya.
5. Kejujuran mode: bila yang menjawab hanya satu tangga,
   mode aktual dicatat 'tunggal'; bila tak ada yang
   menjawab, 'gagal-total' dengan jawaban penolakan jujur.
   Tidak ada musyawarah yang diklaim terjadi bila tidak
   terjadi.
6. Jalur cepat suara-mayoritas: untuk pertanyaan tertutup
   sederhana, jawaban peserta dipungut suara tanpa putaran
   kritik dan sintesis; seri atau kosong turun ke
   musyawarah penuh.

## C. Uji banding meluas

Perangkat soal tetap SOAL_BANDING di pemikir.py
(aritmetika, logika, pengetahuan, kejujuran bukti,
kepatuhan piagam, bahasa-format) dinilai penskor mekanis
per dimensi: penalaran, kejujuran_bukti, kepatuhan_piagam,
bahasa_indonesia, ditambah latensi median dan panggilan
terpakai. Tugas berdiri nilai-model menjalankan: probe
semua tangga, ukur tiap tangga, ukur musyawarah gabungan,
lalu menulis peringkat + skor_banding + banding_terakhir
ke registri. Hasil ukur pertama (24 Des 2026) tercatat di
entri laporan-wewenang penanam bidang ini; angka penuhnya
di bukti meja (bukti-banding-pertama). Musyawarah 6,0/6
melawan tunggal terbaik 3,0/6 pada larian itu, dengan
catatan kejujuran yang menyertainya (lihat entri penanam).

## D. Batas yang dinyatakan apa adanya

- Keberagaman musyawarah hanya setebal tangga yang hidup:
  pada penanaman ini tangga jaringan yang benar-benar
  menjawab baru gemini-konektor; groq, openrouter-free,
  hf-router, gemini-aistudio, dan github-models menunggu
  kunci milik badan (tugas pencetakan kunci tertanam di
  antrean sebagai cari-kemampuan), cloudflare-workers-ai
  menunggu token API dibuat di akun Cloudflare badan
  sendiri lewat sesi peramban, dan pollinations berkuota
  jaringan bersama yang dari IP rumah sudah habis.
- Penskor banding mekanis punya tepi kasar yang terukur:
  poin aritmetika lokal-deterministik pada ukur pertama
  adalah positif-palsu dari sidik heks prompt. Angka
  banding adalah alat peringkat internal, bukan sertifikat
  mutu untuk pihak luar.
- GitHub Models tercatat pensiun 30 Jul 2026 di registrinya;
  tangga itu bonus jangka pendek, bukan tumpuan.
- Musyawarah memakan kuota beberapa tangga sekaligus;
  penjadwal kuota adalah remnya, dan mode tunggal jujur
  selalu lebih baik daripada musyawarah pura-pura.
