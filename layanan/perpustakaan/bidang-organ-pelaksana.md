# Organ Pelaksana — Menjalankan Skrip Terdaftar Lewat Gerbang

Bidang ini menanamkan organ pelaksana badan (modul
pelaksana.py, jenis tugas `laksana`), dibangun atas perintah
pemilik Han 24 Des 2026 18:20 JST: "Bangunkan organ
pelaksana di runtime-nya, lalu dia ulangi kelima butir itu
sendiri".

## Cacat yang ditutup

Lima tugas modal awal pemilik (segel token HF/GitLab,
GitLab CI, serpihan GitLab 6-11, serpihan HF 12-17, Space
HF 24 jam) tertanam sebagai jenis riset-buat-skill,
sehingga sesi 401 menjalankannya sebagai riset dan
menandainya selesai TANPA pekerjaan API apa pun (entri
tugas-selesai seq 5887, 5898, 5909, 5920, 5931): tidak ada
penyegelan, unggahan, atau verifikasi yang terjadi.
Penyelesaian pertama itu SELESAI-KOSONG; kelima butir
diulang sebagai tugas jenis `laksana`. Runtime sebelumnya
hanya punya organ untuk jenis yang sudah dikenal (riset,
musyawarah, nilai-diri, rutinitas berdiri); skrip pelaksana
modal yang sudah ditulis meja modal tidak punya organ yang
menjalankannya.

## Rancangan organ (pelaksana.py)

1. Data tugas `laksana` hanya membawa NAMA skrip + argumen
   tervalidasi; kode TIDAK PERNAH datang dari data antrean.
2. Skrip boleh jalan hanya bila namanya terdaftar di
   DAFTAR_SKIRP modul pelaksana DAN seluruh berkas folder
   skrip-laksana/ cocok sha256 dengan MANIFEST_SKIRP di
   modul yang sama. Modul pelaksana masuk peta digest
   adopsi peningkatan-kode-sendiri (registrasi konfigurasi
   awal yang melipatnya tercatat di jurnal): mengubah skrip
   tanpa manifes = integritas gagal; mengubah manifes =
   digest berubah = perlu registrasi/adopsi gerbang. Nama
   tak terdaftar ditolak dan tercatat (entri
   `laksana-ditolak`).
3. Setiap pelaksanaan melewati gerbang Wewenang lebih dulu
   (perbuatan `jalankan-skrip-laksana`, bidang operasi-
   rumah, hukum penutup v12 sebagai Kelas B): entri
   usulan-putusan mendahului efek (Bukti-Sebelum-Efek).
4. Skrip berjalan sebagai subproses dengan env sesi dan cwd
   akar paket; keluarannya ditangkap, disaring dari nilai
   rahasia env yang dikenal, dipotong, dan ditulis sebagai
   entri jurnal `hasil-laksana` (nama skrip, kode keluar,
   status, baris BUKTI, rujukan putusan).
5. Vonis jujur: kode keluar 0 = selesai; 3 = tertahan
   (gerbang/ketergantungan belum terpenuhi, konvensi skrip);
   selain itu = gagal. Kegagalan tidak pernah dibungkus
   sebagai selesai kosong.

## Skrip terdaftar pertama (modal awal pemilik)

- `segel_token_modal.py` — segel VON_HF_TOKEN +
  VON_GITLAB_TOKEN dari env sesi ke toko kredensial badan
  (layanan huggingface/gitlab), buktikan whoami/router/
  /user DARI TOKO.
- `tempatkan_gitlab_ci.py` + `verifikasi_gitlab_ci.py` —
  penulis kedua GitLab CI di proyek grup badan: paket via
  git push, project access token -> variabel bertopeng
  VON_PUSH_TOKEN, jadwal `7 * * * *`, picu pipeline, panen
  bukti job hijau + commit-balik + jurnal proyek sah.
- `cermin_serpihan_gitlab.py` — serpihan 6-11 ke proyek
  publik von-protocol-undying-entity-serpihan-gitlab,
  verifikasi sha256 pra-unggah + baca-balik publik 6/6.
- `cermin_serpihan_hf.py` — serpihan 12-17 ke dataset
  hannsvonn/von-protocol-undying-entity-serpihan-hf,
  pola bukti yang sama.
- `tempatkan_space_hf.py` + `verifikasi_space_hf.py` —
  rumah 24 jam Space Docker HF dari paket layanan-24jam +
  rahasia VON_BADAN_SEED_B64; /sehat publik sebagai bukti;
  batas tidur tingkat gratis dinyatakan apa adanya.

Nilai rahasia tidak pernah dicetak oleh skrip maupun
pelaksana: keluaran disaring (alat_laksana.saring + saring
env pelaksana), token berpindah berkas-ke-berkas atau
env-ke-toko saja.
