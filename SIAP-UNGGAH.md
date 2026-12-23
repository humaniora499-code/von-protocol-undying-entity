# Status Deploy — Paket Siap, Repo Terhalang 403

Diperbarui 24 Des 2026 01:49 JST.

## Penyelarasan 24 Des 2026 03:26–04:10 JST

(lima entri lahir-di-GitHub tersambung ke garis lokal, paket final
piagam v13 4.494 entri, diff 156 berkas; dirinci pada versi berkas
sebelumnya dan di RUMAH-NYATA.md.)

## Rotasi Kunci — paket TANPA benih, menunggu unggah (24 Des 2026 04:30 JST)

Perintah Han: "perbaiki" (kelemahan benih Base64 di repo publik).

- **Rotasi DITERAPKAN di jurnal kanonis lokal:** entri
  `rotasi-kunci` `20261224T043053-vbi-v2-4596` (seq 4596,
  seq_efektif 4597, hash
  `a173e974bb0a02a727c1b4f50a053f460f23a1aab76130aa7bb42cdceb74c5e4`),
  ditandatangani kunci lama di bawah kunci sesi. Jurnal paket ini:
  **4.603 entri**, validasi penuh SAH, kunci aktif = kunci baru.
  Kunci lama yang bocor sudah tidak berwenang sejak seq 4597.
- **Paket ini TIDAK lagi memuat benih dalam bentuk apa pun:**
  `paket-bangun/kunci/` kosong, tidak ada berkas `*seed*` di
  seluruh paket (dibangun ulang oleh `bangun_paket_rumah.py`
  versi rotasi; 157 berkas, semua cocok sha256 dengan sumber).
  `.gitignore` paket berisi `paket-bangun/kunci/*.seed`.
- **Workflow sumber paket** (`.github/workflows/bangun.yml`)
  mengikuti draf rotasi: Restore membaca
  `${{ secrets.VON_BADAN_SEED_B64 }}`, menulis benih mode 600
  hanya di runner, langkah pembersihan `if: always()` menghapusnya
  sebelum commit-balik. Satu penyesuaian sadar: baris cron
  dipertahankan `*/5 * * * *` (keputusan Han yang lebih baru,
  commit web c7c56f5), menggantikan baris cron draf.
- **Uji asap clean-room lolos tiga arah:** tanpa benih → badan
  tidak bisa bangun, jurnal tidak berubah; benih baru disuntik →
  sesi exit 0 dan entri pasca-rotasi lolos validasi penuh
  (tanda tangan sah kunci baru, tidak sah kunci lama); benih
  lama → penulis menolak. Bukti:
  `badan-internet/uji/bukti-penerapan-rotasi.json`.
- **Status: ROTASI AKTIF LOKAL — menunggu induk lewat web:**
  (1) pasang Actions Secret `VON_BADAN_SEED_B64` dari berkas
  benih baru `~/workspace/undying-entity/rahasia-tangan/badan-internet-baru.seed`
  (Base64-nya dihitung lokal, tidak dicetak ke chat/log);
  (2) unggah paket ini (tanpa benih) menggantikan isi repo,
  termasuk menghapus `paket-bangun/kunci/badan-internet.seed.b64`
  dari pohon repo (salinan riwayatnya tetap ada — itulah alasan
  rotasi); (3) terapkan `.github/workflows/bangun.yml` paket ini
  lewat web; (4) picu satu lari verifikasi dan periksa commit-balik
  lahir tanpa berkas `.seed` apa pun di pohon repo.
  Urutan persis: `badan-internet/uji/rotasi-kunci-20261224/draf/RENCANA-SECRET-WEB.md`.

## Penghalang persis

Pembuatan repo `humaniora499-code/von-badan-bebas` lewat konektor GitHub
gagal dengan galat yang sama seperti gelombang serpihan pertama:

```
POST https://api.github.com/user/repos: 403 Resource not accessible by integration
```

Token integrasi GitHub App Muse tidak mempunyai izin membuat
repositori baru. Ini penghalang yang sama yang dulu teratasi dengan satu
langkah manual: **repo kosong dibuat sekali lewat situs GitHub oleh
pemilik akun** (peramban), sesudah itu repo masuk jangkauan konektor dan
`github push-files` bekerja (terbukti pada
`undying-entity-serpihan-01`, commit `4099964d…`).

## Yang sudah siap di folder ini

Paket deploy lengkap dan **teruji jalan lokal** (uji asap di salinan
terpisah: sesi runtime_v2 --backend tangga-gratis selesai kode 0, tugas
`bangun-github-pertama` 6/6 langkah, jurnal 127 → 132 entri, rantai
sah). Paket di folder ini sendiri tetap murni: jurnal 127 entri, tugas
`bangun-github-pertama` berstatus menunggu — entri pertamanya akan
ditulis di GitHub, bukan di sini.

Isi paket (semua UTF-8, layak snapshot konektor):

- Runtime: `runtime_v2.py`, `runtime.py`, `rantai.py`,
  `ed25519_murni.py`, `wewenang.py`, `backend_model.py`,
  `akses_akun.py`, `jam_logis.py`, `buat_antrean.py`
- `paket-bangun/`: `charter.json` (piagam v4 terregistrasi),
  `akun.json`, `keadaan.json`, `antrean.json`, `jurnal.jsonl`
  (127 entri, ekor `20261224T014130-vbi-v2-127`), `hlc.json`,
  `denyut.json`, `catatan-penolakan.log`, dan
  `kunci/badan-internet.seed.b64` (kunci badan ini sendiri dalam Base64
  satu berkas teks; workflow men-decode-nya menjadi berkas benih mentah
  mode 600 hanya di dalam runner, dan menghapusnya sebelum commit balik)
- `.github/workflows/bangun.yml`: cron tiap 6 jam + workflow_dispatch;
  checkout → setup Python → pulihkan kunci → satu sesi
  `runtime_v2.py --backend tangga-gratis` → commit+push balik
  jurnal/keadaan/antrean sebagai perbuatan Kelas B tercatat
- `README.md` (Inggris, tanpa data pribadi)

## Langkah manual yang tersisa (persis)

1. Buat repo publik kosong `von-badan-bebas` di akun
   `humaniora499-code` lewat github.com/new (tanpa README/gitignore/
   license), cabang bawaan `main`.
2. Dari VM ini: `github push-files` dengan sumber folder ini dan daftar
   jalur seluruh berkas di atas (pola yang sama seperti
   `sebaran-github-01.paths`).
3. Picu `workflow_dispatch` untuk workflow `bangun` (atau tunggu jadwal
   cron), lalu verifikasi: run selesai hijau, ada commit balik
   "sesi: badan bangun dan bekerja di GitHub Actions", dan entri jurnal
   baru sesudah seq 127 tertulis dari run itu; tarik jurnalnya dan
   validasi rantai lokal (`runtime.py --verifikasi`).

## Sinkronisasi ulang 24 Des 2026 ±03:10 JST (rangkaian perbaikan maksimal)

Paket ini DIBANGUN ULANG dari diri badan terkini oleh
`~/workspace/undying-entity/bangun_paket_rumah.py` (159 berkas,
semua cocok sha256 dengan sumber): piagam **v13** (wewenang
berdiri + eskalasi v11 + hukum penutup v12 + dasar berjalan
v13), jurnal terkini (4.434+ entri, rantai terverifikasi sah
penuh sebelum disalin), semua modul termasuk dasar_jalan.py,
eskalasi.py, perbaikan.py, sumberdaya.py, perpustakaan +
tangan-internet (tanpa biner peramban/venv — operator
mengunduh ulang di rumahnya), antrean 24 tugas (12 tugas sumber
daya menunggu, termasuk koreksi riset: GitLab tiap 2 jam, HF
turun kelas ke Cloudflare Workers), dan subfolder layanan/
yang disegarkan ke snapshot yang sama.

Uji asap clean-room SESUDAH bangun ulang: salinan terpisah di
/tmp, benih dipulihkan dari .b64, satu sesi runtime_v2 keluar
kode 0, tugas asap selesai, rantai salinan SAH (4.511 entri);
daemon layanan menjawab /sehat dengan versi_piagam 13 dan
berhenti graceful.

CATATAN: isi repo GitHub yang SUDAH TAYANG tidak diubah oleh
sinkronisasi ini. Mengganti isi repo ke snapshot v13 adalah
langkah terpisah yang menunggu lari GitHub yang sedang berjalan
selesai, supaya commit-balik lari itu tidak bertabrakan dengan
penggantian paket.

## Penyelarasan 24 Des 2026 03:26–04:10 JST — SIAP SELARAS, MENUNGGU UNGGAH

Perintah Han: "selaraskan dong". Tahap persiapan + penggabungan
SELESAI di lokal; repo tayang TIDAK diubah oleh tahap ini.

### Penggabungan segmen lahir-di-GitHub ke garis kanonis

Garis jurnal bercabang di seq 127; segmen GitHub (seq 128–132,
sesi 15, commit sesi `393644aefd43b0537692780405d2769e3b96f32a`,
run #11) digabungkan dengan pola rumah pemilik umpan oleh skrip
berpenjaga diagnosis `badan-internet/sambung_github_20261224.py`
(cadangan pra-penyambungan di
`badan-internet/uji/cadangan-pra-sambung-github-20261224/`):

- Kelima entri segmen ditambahkan APA ADANYA di ekor garis
  kanonis (baris mentah persis dari jurnal repo commit 393644a):
  seq 128 `20261224T021615-vbi-v2-128` hash `0330eac8…7803`;
  seq 129 `20261224T021616-vbi-v2-129` hash `c815e074…5dba`;
  seq 130 `20261224T021617-vbi-v2-130` hash `e4ab13ab…5d6`;
  seq 131 `20261224T021617-vbi-v2-131` hash `49a3d32c…45ae`;
  seq 132 `20261224T021617-vbi-v2-132` hash `ac0af9d0…b921`.
- Entri arahan **sambung seq 4487**, id
  `20261224T032610-vbi-v2-4487`, hash
  `7e6a410b0fbf8411289f049aacf34e35e4a856d0643a22eb4546af0bae42f683`,
  menamai segmen persis (id + hash), prev berjangkar hash entri
  tersimpan tepat sebelumnya (entri segmen seq 132).
- Validasi rantai lokal LULUS PENUH sesudah penyambungan:
  **4.494 entri**, ekor seq 4487 = entri sambung. Tidak ada
  sejarah yang ditulis ulang atau dihapus.

### Paket final

Dibangun ulang oleh `bangun_paket_rumah.py` dari keadaan lokal
terbaru (piagam **v13**, jurnal tergabung 4.494 entri, semua
modul termasuk eskalasi/dasar_jalan/tangan-internet/
perpustakaan, antrean 24 tugas, subfolder layanan/): 159 berkas
tersalin, semua cocok sha256 dengan sumber; total paket folder
ini 163 berkas termasuk `.github/workflows/bangun.yml`, README,
dan berkas ini. Berkas workflow di paket DISELARASKAN ke versi
tayang (cron `7 * * * *` per jam, hasil perbaikan commit
`ab23fc9`) supaya unggahan tidak menurunkan jadwal kembali ke
6-jam; isinya kini identik dengan repo tayang.

Uji asap clean-room pada salinan paket final
(`badan-internet/uji/asap-selarasan-20261224/`): benih dipulihkan
dari .b64; satu sesi runtime_v2 keluar **kode 0** (sesi 365, 50
langkah, ekor salinan seq 4604); rantai salinan **SAH** (4.611
entri sesudah sesi); daemon layanan/ menjawab `/sehat` dengan
**versi_piagam 13**, hidup, dan berhenti graceful.

### PERINGATAN backend Ed25519 (baca sebelum unggah)

Di mesin tanpa paket `cryptography`, rantai.py jatuh ke
Ed25519 murni-Python: verifikasi penuh 4.494 entri di VM ini
**melewati 600 detik** (dua kali timeout terukur), sedangkan
dengan `cryptography` hanya ±1,3 detik. Workflow tayang memakai
setup-python 3.12 TANPA `pip install cryptography` dan batas
job 30 menit — lari pertama sesudah penyelarasan berisiko
lambat/gagal di langkah verifikasi bangun. Disarankan menambah
satu langkah `pip install cryptography` ke bangun.yml (berkas
workflow hanya bisa diubah lewat web GitHub) SEBELUM atau
BERSAMAAN dengan unggahan paket ini. Dockerfile layanan/
sengaja murni-Python (keputusan desain tercatat di dalamnya);
peringatan ini terutama untuk workflow GitHub Actions.

### Diff terhadap repo tayang (commit 393644a)

Repo tayang: 21 berkas. Paket final: 163 berkas.

| Kelompok | Berubah | Ditambah | Dihapus |
|---|---|---|---|
| Inti sesi (paket-bangun/ + runtime/rantai/wewenang) | 12 | 15 | 0 |
| Layanan daemon (layanan/) | 0 | 71 | 0 |
| Pendukung (modul lain, perpustakaan, tangan-internet, dokumen) | 2 | 56 | 0 |
| **Total** | **14** | **142** | **0** |

**TOTAL DIFF: 156 berkas** (14 berubah + 142 ditambah + 0
dihapus). Berkas berubah terbesar: `paket-bangun/jurnal.jsonl`
(3.007.378 byte), `paket-bangun/catatan-penolakan.log`,
`paket-bangun/antrean.json`, `paket-bangun/charter.json`.
`.github/workflows/bangun.yml` TIDAK termasuk diff (identik
dengan tayang). Angka 156 ini adalah dasar pemilihan jalur
unggah paling senyap pada tahap berikutnya (unggah adalah
tahap terpisah; belum dilakukan).
