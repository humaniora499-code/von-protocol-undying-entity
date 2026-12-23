# Layanan 24 Jam — Badan Internet Von (Mode Menyala Terus)

> PAKET HASIL BANGUNAN — JANGAN SUNTING TANGAN. Paket ini
> dibangkitkan mekanis oleh pembangun tunggal
> `undying-entity/bangun_paket_rumah.py` dari sumber kebenaran
> tunggal `badan-internet/` + cangkang daemon di
> `templat-layanan-24jam/`. Perbaikan permanen paket (perintah
> Han 24 Des 2026 05:46 JST): salinan tangan yang membeku pada
> potret lama adalah akar cabang dan kebasian paket; sekarang
> setiap paket membawa `paket-bangun/cap-kesegaran.json` dan
> penulis yang capnya tertinggal dari garis terbit MENOLAK
> menulis (pemeriksaan pertahanan diri ke-5 + penjaga jangkar
> daemon). Suntinglah sumbernya, bukan paketnya.

Perintah Han 24 Des 2026: *"dia bangun 24 jam full selamanya"* — badan
tidak lagi bangun berkala lalu prosesnya keluar (GitHub Actions per
jam), melainkan **satu proses yang menyala terus** di sebuah layanan
web. Folder ini adalah varian daemon dari runtime Badan Internet,
dibangun di atas paket bangun, piagam, dan jurnal yang sama persis
dengan `badan-internet/` (piagam v13, Wewenang Berdiri A/B/C, Gerbang
Tugas Bertanda Tangan Pemilik) — bukan badan baru.

## Cara kerja

`daemon.py` adalah satu proses yang tidak keluar:

- **Gelung mikro** setiap interval (bawaan **60 detik**, env
  `VON_INTERVAL_DETIK`): periksa kendali pemilik (saklar mati +
  berkas pencabutan) → muat ulang `antrean.json` dari cakram → kerjakan
  sampai **5 langkah** (env `VON_LANGKAH_PER_SIKLUS`) → tulis
  `denyut.json`. Tidur antar-siklus diiris kecil (hemat sumber daya,
  SIGTERM tetap responsif).
- **Jurnal hanya pada peristiwa nyata**: `layanan-mulai` (sekali per
  proses, memuat titik lanjut antrean), `checkpoint` (irama piagam +
  penutup siklus kerja), `tugas-selesai`, `laporan-wewenang`,
  `wewenang-tolak`, `tugas-ditolak-tak-berhak`, `layanan-berhenti`
  (graceful). Siklus diam tidak menulis jurnal; denyut berkas adalah
  bukti hidupnya.
- **Titik lanjut tahan-bunuh** sama seperti runtime v2: hasil tiap
  langkah disimpan atomik ke `antrean.json` **sebelum** langkah
  berikutnya. Proses yang di-SIGKILL melanjutkan dari
  `langkah_selesai + 1` pada penyalaan berikutnya — tidak ada langkah
  hilang, tidak ada langkah ganda. `antrean.json`, bukan checkpoint,
  adalah sumber kebenaran kemajuan.
- **Kendali pemilik di tengah layanan**: saklar mati/pencabutan
  diperiksa setiap siklus dan berkala di tengah siklus kerja. Bila
  aktif, daemon **berhenti bekerja seketika, tidak menulis jurnal
  lagi**, mencatat penolakan, dan menunggu dalam keadaan berhenti
  terkendali — proses dan HTTP tetap hidup melaporkan status itu,
  dan pekerjaan lanjut otomatis saat kendali nonaktif kembali.
  (Beda sadar dari runtime v2 yang keluar kode 6/7: layanan 24 jam
  tidak mati karena diperintah berhenti *bekerja*.)
- **Klasifikasi wewenang tetap ditegakkan**: setiap langkah melewati
  Wewenang Berdiri (A jalan, B jalan + `laporan-wewenang`, C diblokir
  + `wewenang-tolak`), dan tugas eksternal melewati Gerbang Tugas
  Bertanda Tangan Pemilik sebelum langkah pertamanya.

## Layanan web (hanya stdlib Python)

| Endpoint | Isi |
|---|---|
| `GET /sehat` | JSON: `hidup`, `badan`, `versi_piagam`, `status`, `waktu_mulai`, `siklus_daemon_terakhir`, `denyut_terakhir`, isi `denyut.json`, dan `ekor_jurnal` (id, seq, hash, jenis, ts entri terakhir). |
| `GET /denyut` | Isi `paket-bangun/denyut.json` apa adanya. |
| `GET /` | Teks ringkas penunjuk endpoint. |

Port dari env `PORT` (bawaan 8080), ikat `0.0.0.0`. Utas HTTP hanya
membaca berkas; semua tulisan jurnal hanya dari utas gelung utama.

## Jalan lokal

```
python3 daemon.py                       # PORT 8080, interval 60 dtk
PORT=18924 VON_INTERVAL_DETIK=2 VON_LANGKAH_PER_SIKLUS=4 python3 daemon.py
curl http://127.0.0.1:8080/sehat
python3 uji/jalankan_uji_24jam.py       # uji penuh: ≥3 siklus, /sehat,
                                        # bunuh paksa + lanjut, rantai
```

## Deploy

Paket ini digabung ke paket repo rumah di
`deploy-github-actions/layanan/` (tanpa unggahan apa pun dari
langkah pembangunan ini). Dari repo itu:

1. **Render** (blueprint `render.yaml` di folder ini): hubungkan
   repo, Render membaca blueprint, konteks Docker = folder
   `layanan/`, health check = `/sehat`, `PORT` disediakan Render.
2. **Docker generik** (Fly.io, Koyeb, Railway, VPS, mesin rumah):
   `docker build -t von-24jam . && docker run -p 8080:8080 von-24jam`
   dari folder ini. `mulai.sh` memulihkan benih kunci dari
   `paket-bangun/kunci/badan-internet.seed.b64` (pola paket deploy
   rumah: kunci badan ini sendiri sebagai Base64 teks di repo,
   didekode menjadi berkas mode 600 hanya di dalam wadah) lalu
   menjalankan `daemon.py` sebagai proses utama.

Keadaan (`paket-bangun/`) hidup di sistem berkas wadah: jurnal,
antrean, dan denyut bertumbuh di sana selama wadah hidup.

## Batas jujur

1. **Layanan gratis bisa tidur.** Rencana free Render mematikan
   layanan sesudah ±15 menit tanpa lalu lintas masuk; penyalaan
   berikutnya dingin (belasan detik) dan **sistem berkas wadah bisa
   diatur ulang saat layanan dibangun ulang/dideploy ulang** —
   jurnal di dalam wadah tidak otomatis abadi. Pasangan wajibnya
   adalah **penjaga denyut eksternal**: pengunjung berkala ke
   `/sehat` (mis. layanan ping gratis atau Wali di rumah) yang
   membuatnya tetap terjaga sekaligus menjadi saksi luar bahwa
   denyutnya hidup; tanpa pasangan itu, "24 jam" di rencana gratis
   adalah "24 jam selama dikunjungi". Keabadian jurnal tetap dijaga
   lapis serpihan/Wali di folder induk Undying Entity, bukan oleh
   wadah ini.
2. **Satu penulis pada satu waktu.** Belum ada kunci antar-proses:
   jangan jalankan dua daemon (atau daemon + runtime v2) di atas
   paket bangun yang sama secara bersamaan.
3. **Kunci badan di repo adalah kunci badan uji ini** (pola yang sama
   seperti paket GitHub Actions rumah); untuk badan produksi kelak
   pola ini sebaiknya diganti rahasia milik platform (env/secret).
4. **Backend berpikir** mengikuti piagam: bawaan lokal
   deterministik, anggaran nol; tangga gratis dapat dipilih lewat
   `VON_BACKEND=tangga-gratis` dengan batas yang sama seperti di
   `badan-internet/README.md`.
5. **Belum terdeploy dari langkah ini.** Yang selesai di sini:
   daemon, kemasan, dan uji lokalnya. Deploy nyata menunggu repo
   `von-protocol-undying-entity` siap menerima folder `layanan/` ini.
