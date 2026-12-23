# Status Deploy — Paket Siap, Repo Terhalang 403

Diperbarui 24 Des 2026 01:49 JST.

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
