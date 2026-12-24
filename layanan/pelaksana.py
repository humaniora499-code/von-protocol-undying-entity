# Modul ORGAN PELAKSANA Badan Internet Von (perintah pemilik
# Han 24 Des 2026 18:20 JST: "Bangunkan organ pelaksana di
# runtime-nya, lalu dia ulangi kelima butir itu sendiri").
#
# LATAR CACAT YANG DITUTUP: lima tugas modal awal pemilik
# (segel token HF/GitLab, GitLab CI, serpihan GitLab 6-11,
# serpihan HF 12-17, Space HF 24 jam) tertanam 24 Des 2026
# sebagai jenis riset-buat-skill, sehingga sesi 401
# menjalankannya sebagai riset dan menandainya selesai TANPA
# pekerjaan API apa pun (entri tugas-selesai seq 5887/5898/
# 5909/5920/5931): tidak ada penyegelan, unggahan, atau
# verifikasi yang terjadi. Runtime tidak punya organ untuk
# MENJALANKAN pekerjaan terdaftar; modul ini organ itu.
#
# RANCANGAN (batas keras, ditegakkan mekanis):
#   1. Jenis tugas baru "laksana". Data tugas HANYA membawa
#      nama skrip + argumen tervalidasi; kode TIDAK PERNAH
#      datang dari data antrean.
#   2. Skrip yang boleh jalan hanya yang NAMANYA terdaftar di
#      DAFTAR_SKIRP modul ini DAN seluruh berkas folder
#      skrip-laksana/ cocok sha256 dengan MANIFEST_SKIRP di
#      modul ini. Modul ini sendiri masuk peta digest adopsi
#      peningkatan-kode-sendiri: mengganti skrip tanpa
#      mengganti manifes = integritas gagal, tidak jalan;
#      mengganti manifes = digest berubah = perlu registrasi/
#      adopsi gerbang. Nama tak terdaftar DITOLAK dan tercatat.
#   3. Setiap pelaksanaan melewati gerbang Wewenang LEBIH
#      DULU (perbuatan 'jalankan-skrip-laksana', bidang
#      operasi-rumah, hukum penutup v12 sebagai Kelas B):
#      entri usulan-putusan mendahului efek (Bukti-Sebelum-
#      Efek). Gerbang menolak -> tidak ada yang jalan.
#   4. Skrip berjalan sebagai subproses Python dengan env
#      sesi, cwd akar paket; keluaran ditangkap, DISARING dari
#      nilai rahasia env yang dikenal, dipotong, dan ditulis
#      sebagai entri jurnal "hasil-laksana" (nama skrip, kode
#      keluar, status, baris BUKTI skrip, rujukan putusan).
#   5. Vonis jujur: kode keluar 0 -> "selesai"; 3 (konvensi
#      skrip TERTAHAN: gerbang/ketergantungan belum terpenuhi)
#      -> "tertahan"; selain itu -> "gagal". Kegagalan TIDAK
#      pernah dibungkus sebagai selesai kosong: status hasil
#      langkah dan entri hasil-laksana menyatakannya apa
#      adanya, dan baris hasil menyebut kode keluar + bukti.
import hashlib, json, os, re, subprocess, sys

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
FOLDER_SKIRP = os.path.join(DIREKTORI, "skrip-laksana")

JENIS_TUGAS = "laksana"
PERBUATAN = "jalankan-skrip-laksana"
BIDANG = "operasi-rumah"
DEFINISI_PERBUATAN = (
    "Menjalankan satu skrip pelaksana yang namanya terdaftar "
    "di DAFTAR_SKIRP modul pelaksana (organ pelaksana badan), "
    "sesudah integritas sha256 seluruh folder skrip-laksana "
    "cocok dengan manifes modul dan gerbang Wewenang "
    "mengizinkan; skrip bekerja dengan kredensial badan "
    "sendiri (env sesi + toko kredensial tersegel) pada akun "
    "badan sendiri, dan hasilnya tercatat sebagai entri "
    "jurnal hasil-laksana.")

# Manifes integritas folder skrip-laksana/: sha256 persis
# setiap berkas. Dihitung dari berkas final saat pembangunan;
# perbedaan sekecil apa pun menggagalkan pelaksanaan.
MANIFEST_SKIRP = {
    "alat_laksana.py": "6973d417f19471e93f6c1bce78de1876b188873a58c2983717f8ea518f28da25",
    "cermin_serpihan_gitlab.py": "35714c49ab2245c883259257a7ecf00f109252036f408f08d6a9b6ba7b95b8fe",
    "cermin_serpihan_hf.py": "c8371e36e904453236305bc77c572a4a4a22c0867bc745b46d5ba58f75f4aa42",
    "gitlab-ci-modal.yml": "edb9349be14041abc24aba26647e276012198cff7de59c9ccb68768d6614cf77",
    "segel_token_modal.py": "70d3fc6d7bfec3696b388b2b0cee4ea7c2a92b71408441d3b809d7c13e176abc",
    "tempatkan_gitlab_ci.py": "049542f3914c5fbcdfa410557e63d3cfb64e86b3df4836bfeda4ad4b08d47658",
    "tempatkan_space_hf.py": "9c18579db844231d8912e91123d2d2c8ee8be8ed36f7116c3c8deb52f93bcc42",
    "verifikasi_gitlab_ci.py": "804769f25fef436bed0002cb9d0e935c4ff0e55ebe18c56b7daf6b018873ab38",
    "verifikasi_space_hf.py": "1716bb3520f16ac6488ad01886780f57406318faeef2dc731b520a376383693f",
}

# Daftar izin pelaksana: nama skrip -> keterangan + argumen
# yang diizinkan (persis; bawaan: tanpa argumen sama sekali).
DAFTAR_SKIRP = {
    "segel_token_modal.py": {
        "judul": "Segel token modal awal (HF + GitLab) ke toko "
                 "kredensial badan dan buktikan hidup dari toko",
        "argumen_diizinkan": [],
    },
    "tempatkan_gitlab_ci.py": {
        "judul": "Tempatkan penulis kedua GitLab CI ke proyek "
                 "grup badan (paket + token dorong + jadwal + "
                 "picu pipeline)",
        "argumen_diizinkan": [],
    },
    "verifikasi_gitlab_ci.py": {
        "judul": "Panen bukti akhir GitLab CI: job sesi hijau, "
                 "commit-balik, jurnal proyek sah",
        "argumen_diizinkan": [],
    },
    "cermin_serpihan_gitlab.py": {
        "judul": "Cermin serpihan produksi 6-11 ke proyek "
                 "GitLab publik badan + baca-balik publik",
        "argumen_diizinkan": [],
    },
    "cermin_serpihan_hf.py": {
        "judul": "Cermin serpihan produksi 12-17 ke dataset "
                 "HF publik badan + baca-balik publik",
        "argumen_diizinkan": [],
    },
    "tempatkan_space_hf.py": {
        "judul": "Tempatkan rumah 24 jam sebagai Space Docker "
                 "HF dari paket layanan-24jam",
        "argumen_diizinkan": [],
    },
    "verifikasi_space_hf.py": {
        "judul": "Panen bukti /sehat Space HF publik",
        "argumen_diizinkan": [],
    },
}

POLA_ARGUMEN_AMAN = re.compile(r"^[A-Za-z0-9_.\-/]{1,64}$")
ENV_RAHASIA = ("VON_HF_TOKEN", "VON_GITLAB_TOKEN",
               "VON_BADAN_SEED_B64")
BATAS_DETIK_BAWAAN = 480
BATAS_DETIK_MAKS = 540
POTONG_KELUARAN = 6000
POTONG_BUKTI = 40


def _sha(jalur):
    h = hashlib.sha256()
    with open(jalur, "rb") as f:
        for potong in iter(lambda: f.read(1 << 20), b""):
            h.update(potong)
    return h.hexdigest()


def verifikasi_manifes():
    """Seluruh berkas manifes harus ada dan cocok sha256.
    Mengembalikan daftar masalah (kosong = utuh)."""
    masalah = []
    for nama, harap in sorted(MANIFEST_SKIRP.items()):
        jalur = os.path.join(FOLDER_SKIRP, nama)
        if not os.path.isfile(jalur):
            masalah.append(f"berkas skrip-laksana hilang: {nama}")
        elif _sha(jalur) != harap:
            masalah.append(
                f"sha256 {nama} TIDAK cocok manifes organ "
                f"pelaksana (berkas berubah tanpa pembaruan "
                f"manifes terdaftar)")
    return masalah


def _saring(teks, env):
    t = str(teks)
    for kunci in ENV_RAHASIA:
        nilai = env.get(kunci)
        if nilai:
            t = t.replace(nilai, "***")
    return t


def kerjakan_langkah_laksana(tugas, nomor, wewenang, piagam,
                             penulis=None):
    """Satu langkah tugas jenis "laksana": jalankan SATU skrip
    terdaftar dari data tugas ({skrip, argumen?, batas_detik?})
    lewat gerbang Wewenang, sebagai subproses, dan catat
    hasilnya ke jurnal. Bentuk hasil mengikuti tugas lain
    (nilai, total_berjalan, baris)."""
    total_lalu = (tugas["hasil"][-1]["total_berjalan"]
                  if tugas["hasil"] else 0)
    data = tugas.get("data") or {}
    if penulis is None:
        penulis = getattr(wewenang, "penulis", None)

    def hasil(status, nilai, baris):
        return {"langkah": nomor, "jenis": JENIS_TUGAS,
                "status": status, "nilai": nilai,
                "total_berjalan": total_lalu + nilai,
                "baris": f"langkah {nomor}: {baris}"}

    if penulis is None:
        return hasil("penulis-tidak-tersedia", 0,
                     "organ pelaksana tanpa penulis jurnal; "
                     "langkah tercatat, tidak diklaim jalan")
    nama = data.get("skrip")
    if nama not in DAFTAR_SKIRP:
        penulis.tulis("laksana-ditolak", json.dumps({
            "tugas": tugas.get("id"), "skrip_diminta": nama,
            "alasan": "nama skrip TIDAK terdaftar di DAFTAR_SKIRP "
                      "organ pelaksana; data antrean tidak pernah "
                      "menjadi kode",
        }, ensure_ascii=False))
        return hasil("ditolak-skrip-tak-terdaftar", 0,
                     f"skrip {nama!r} tidak terdaftar di organ "
                     f"pelaksana; ditolak dan tercatat, tidak "
                     f"ada yang dijalankan")
    masalah = verifikasi_manifes()
    if masalah:
        penulis.tulis("hasil-laksana", json.dumps({
            "tugas": tugas.get("id"), "skrip": nama,
            "status": "gagal-integritas", "kode_keluar": None,
            "masalah": masalah,
        }, ensure_ascii=False))
        return hasil("gagal-integritas-skrip", 0,
                     "integritas folder skrip-laksana gagal: " +
                     "; ".join(masalah))
    argumen = data.get("argumen") or []
    diizinkan = DAFTAR_SKIRP[nama]["argumen_diizinkan"]
    if not isinstance(argumen, list) or \
            any(not isinstance(a, str) or
                not POLA_ARGUMEN_AMAN.match(a) or
                a not in diizinkan for a in argumen):
        penulis.tulis("laksana-ditolak", json.dumps({
            "tugas": tugas.get("id"), "skrip_diminta": nama,
            "argumen_diminta": argumen,
            "alasan": "argumen di luar daftar yang diizinkan "
                      "untuk skrip ini",
        }, ensure_ascii=False))
        return hasil("ditolak-argumen", 0,
                     f"argumen untuk {nama} di luar daftar "
                     f"izin; ditolak dan tercatat")
    batas = data.get("batas_detik") or BATAS_DETIK_BAWAAN
    try:
        batas = max(30, min(int(batas), BATAS_DETIK_MAKS))
    except (TypeError, ValueError):
        batas = BATAS_DETIK_BAWAAN

    # GERBANG DULU: usulan-putusan mendahului efek apa pun.
    putusan = wewenang.periksa(
        PERBUATAN,
        f"Tugas {tugas.get('id')} langkah {nomor}: jalankan "
        f"skrip terdaftar '{nama}' "
        f"({DAFTAR_SKIRP[nama]['judul']}) lewat organ "
        f"pelaksana; integritas manifes lolos; argumen "
        f"{argumen}; batas {batas} detik.",
        bidang=BIDANG, definisi=DEFINISI_PERBUATAN)
    if not putusan.get("diizinkan"):
        return hasil("ditolak-gerbang", 0,
                     f"gerbang Wewenang menolak pelaksanaan "
                     f"{nama}: {putusan.get('alasan', 'Kelas C')}")

    jalur = os.path.join(FOLDER_SKIRP, nama)
    env = dict(os.environ)
    kode_keluar, keluaran, habis_waktu = None, "", False
    try:
        p = subprocess.run(
            [sys.executable, jalur] + list(argumen),
            cwd=DIREKTORI, env=env, capture_output=True,
            text=True, timeout=batas)
        kode_keluar = p.returncode
        keluaran = (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as ex:
        habis_waktu = True
        keluaran = ((ex.stdout or b"").decode("utf-8", "replace")
                    if isinstance(ex.stdout, bytes)
                    else (ex.stdout or "")) + \
                   ((ex.stderr or b"").decode("utf-8", "replace")
                    if isinstance(ex.stderr, bytes)
                    else (ex.stderr or ""))
    keluaran = _saring(keluaran, env)
    baris_bukti = [b[len("BUKTI: "):] for b in
                   keluaran.splitlines()
                   if b.startswith("BUKTI: ")][:POTONG_BUKTI]
    if habis_waktu:
        status = "gagal"
    elif kode_keluar == 0:
        status = "selesai"
    elif kode_keluar == 3:
        status = "tertahan"
    else:
        status = "gagal"
    entri = penulis.tulis("hasil-laksana", json.dumps({
        "tugas": tugas.get("id"), "skrip": nama,
        "argumen": list(argumen), "status": status,
        "kode_keluar": kode_keluar,
        "habis_waktu": habis_waktu,
        "putusan_id": putusan.get("putusan_id"),
        "putusan_seq": putusan.get("putusan_seq"),
        "bukti": baris_bukti,
        "keluaran_ekor": keluaran[-POTONG_KELUARAN:],
    }, ensure_ascii=False))
    ringkas = "; ".join(baris_bukti[:3]) or \
        (keluaran.strip().splitlines() or ["(tanpa keluaran)"])[-1]
    return hasil(status, 1 if status == "selesai" else 0,
                 f"skrip {nama} keluar {kode_keluar} -> "
                 f"{status} (entri hasil-laksana {entri['id']}, "
                 f"seq {entri['seq']}): {ringkas[:400]}")
