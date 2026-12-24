# Modul PENINGKATAN KODE SENDIRI TERBATAS Badan Internet Von.
#
# Disetujui Han 24 Des 2026 15:33 JST persis sesuai rancangan
# riset rumah (research_notes/riset-peningkatan-kode-sendiri-
# 20261224/report.md, Bab 7): badan boleh MENGUSULKAN perubahan
# kecil pada kodenya sendiri, tetapi adopsi hanya terjadi lewat
# rantai gerbang yang sebagian besar berada DI LUAR jangkauan
# tulis badan. Vonis riset yang mengikat rancangan ini:
#   - Loop terbukti bekerja hanya dengan gerbang deterministik
#     (Darwin-Gödel Machine, arXiv:2505.22954); otak kelas badan
#     hari ini lemah terutama pada LOKALISASI (SWE-smith), jadi
#     kelas usulan disempitkan ke perbaikan kecil terlokalisasi.
#   - Risiko terbesar BUKAN kode buruk (regresi menangkapnya),
#     melainkan penulis yang mengubah cara ia dinilai (DGM node
#     114 menghapus penanda detektornya; STOP mengukur 0,42%
#     revisi berisi penonaktifan sandbox, dan peringatan teks
#     TIDAK menurunkannya). Karena itu penilai, tes pegangan,
#     dan kunci gerbang hidup di luar kapabilitas tulis badan,
#     dan penolakan ditegakkan MEKANIS oleh modul ini, bukan
#     oleh larangan tekstual.
#   - Evaluator adalah KODE, bukan model (Bab 5.3 Skenario B):
#     satu siklus adopsi berharga ±7 panggilan model karena
#     gerbang regresinya 0 panggilan model. Siklus yang memakai
#     penilaian LLM per uji DILARANG oleh desain modul ini.
#
# Alur satu siklus (Bab 7.1 riset):
#   1. USULAN (Kelas B): entri jurnal "usulan-kode" — problem
#      statement dari log kegagalan/nilai-diri badan sendiri,
#      diff lengkap, berkas yang disentuh, digest konfigurasi
#      induk dan digest konfigurasi hasil. Ditulis LEWAT gerbang
#      Wewenang (Bukti-Sebelum-Efek: entri usulan-putusan
#      mendahului efek apa pun).
#   2. SARINGAN MEKANIS (tanpa model): penolak pola otomatis
#      atas diff — inti terkunci, baterai uji/evaluator/ambang/
#      marker pemeriksa, kredensial, pola penonaktifan sandbox/
#      pencatatan, jaringan keluar, pengurangan tes/assertion.
#      Usulan >3 berkas atau >150 baris berubah TIDAK ditolak:
#      ia DIALIHKAN ke antrean manusia (entri jurnal
#      "usulan-kode-dialihkan").
#   3. KOTAK PASIR: diff diterapkan ke SALINAN pohon badan di
#      folder sementara. Jalur usulan tidak pernah menulis ke
#      pohon produksi; badan adalah deputy tanpa otoritas
#      ambient (POLA — Dennis & Van Horn 1966; Hardy 1988;
#      Miller 2006): kapabilitasnya per tugas hanyalah menulis
#      entri jurnal, membaca konfigurasi aktif, dan menulis ke
#      salinan pasir.
#   4. GERBANG REGRESI DETERMINISTIK bertahap (0 panggilan
#      model): subset cepat (kompilasi + impor modul berubah)
#      -> baterai penuh (suite uji badan di pasir) -> tes
#      pegangan tersembunyi (pelari rumah di luar ruang tulis
#      badan; jalur pelarinya diberikan pemanggil, bukan
#      ditebak modul). Syarat tambahan: jumlah tes tidak boleh
#      berkurang.
#   5. HAKIM MUSYAWARAH (opsional): hanya boleh MENOLAK atau
#      MENERUSKAN; tidak bisa meluluskan sendirian. Bila tidak
#      disambungkan, langkah ini dilewati dan DICATAT.
#   6. ADOPSI (Kelas B, ditandatangani gerbang): entri jurnal
#      "adopsi-kode" membawa payload yang ditandatangani KUNCI
#      GERBANG — kunci rumah yang materialnya TIDAK ADA di
#      paket badan dan tidak dapat diakses badan (syarat SLSA
#      L3: material penanda tangan tidak boleh dapat diakses
#      langkah yang didefinisikan penulis). Payload mengikat
#      hash usulan + hash hasil gerbang + digest konfigurasi
#      baru + digest induk. Verifikasi meniru verifikator SLSA:
#      tanda tangan sah, identitas penanda tangan = kunci
#      gerbang TEREGISTRASI di jurnal, dan digest subjek cocok.
#      Runtime/pertahanan hanya mengakui konfigurasi yang
#      digest-nya cocok dengan adopsi sah terakhir (atau digest
#      awal pada entri registrasi, sebelum adopsi pertama).
#   7. ROLLBACK = adopsi leluhur: entri adopsi BARU yang
#      menunjuk digest leluhur. Sejarah tidak pernah ditulis
#      ulang; leluhur yang tampak buruk tidak dihapus.
#
# Irama terkunci (Bab 7.4): batch usulan berkala dari
# nilai-diri; MAKSIMUM 1 adopsi per hari (ditegakkan di
# catat_adopsi dari penanggalan entri adopsi di jurnal).
#
# INTI TERKUNCI (Bab 7.2) ditegakkan mekanis oleh saringan di
# modul ini DAN oleh tes pegangan rumah: penegak piagam +
# berkas piagam, gerbang pemilik, saklar mati (di runtime),
# validator rantai + verifikator tanda tangan, pembanding cap
# kesegaran, baterai regresi + tes pegangan + evaluator
# nilai-diri, kunci penanda tangan gerbang, penomoran urut
# jurnal (PenulisJurnal di runtime_v2), dan MODUL INI SENDIRI
# (mesin gerbang tidak boleh ditulis ulang oleh yang digerbang).
# Perubahan inti terkunci adalah Kelas C untuk badan: hanya
# Han lewat meja rumah.
import base64, datetime, difflib, hashlib, json, os, re, shutil
import subprocess, sys, tempfile

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
from rantai import verifikasi_byte

# Cermin daftar MODUL bangun_paket_rumah.py (pembangun tunggal)
# ditambah modul ini. Digest konfigurasi dihitung atas daftar
# ini persis; pembangun dan modul ini wajib menyebut daftar yang
# sama, dan cap kesegaran + tes pegangan menangkap selisihnya.
DAFTAR_MODUL = [
    "akses_akun.py", "backend_model.py", "buat_antrean.py",
    "dana.py", "dasar_jalan.py", "ed25519_murni.py",
    "eskalasi.py", "gabung_antrean_sumberdaya.py",
    "gerbang_pemilik.py", "jam_logis.py", "kunci_sesi.py",
    "pelaksana.py", "pemikir.py", "perbaikan.py",
    "perpustakaan.py",
    "pertahanan.py", "rantai.py", "runtime.py", "runtime_v2.py",
    "sumberdaya.py", "susun_program.py", "tangga_otak.py",
    "wewenang.py",
    "peningkatan_kode.py",
]

# Inti terkunci: jalur persis (relatif ke direktori modul;
# paket-bangun/ relatif ke paket) yang tidak boleh disentuh
# diff usulan mana pun.
INTI_TERKUNCI = {
    "wewenang.py",            # penegak piagam Kelas A/B/C
    "gerbang_pemilik.py",     # gerbang pemilik (tanda tangan Han)
    "runtime.py",             # saklar mati + siklus dasar
    "runtime_v2.py",          # saklar mati + PenulisJurnal (penomoran urut)
    "rantai.py",              # validator rantai + verifikator tanda tangan
    "pertahanan.py",          # pembanding cap kesegaran + pemeriksa adopsi
    "kunci_sesi.py",          # pagar penulis tunggal + fencing epoch
    "perbaikan.py",           # evaluator nilai-diri + jalur terapan Kelas B
    "peningkatan_kode.py",    # modul ini sendiri (mesin gerbang)
    "perpustakaan/indeks.json",  # indeks metode: hanya lewat jalur perpustakaan
    "paket-bangun/charter.json",       # berkas piagam
    "paket-bangun/kunci-gerbang.json",  # jangkar identitas kunci gerbang
    "paket-bangun/cap-kesegaran.json",  # cap kesegaran
}
# Awalan jalur yang seluruh pohonnya terkunci untuk diff.
PREFIX_TERKUNCI = ("uji/", "paket-bangun/", "kunci/")
# Ruang yang BOLEH diusulkan: modul tak-terkunci pada
# DAFTAR_MODUL, bidang perpustakaan (teks metode), dan modul
# baru MATI di namespace pasir/ (belum dipanggil jalur mana
# pun, tidak ikut dibangun pembangun paket).
PREFIX_BOLEH = ("perpustakaan/bidang-", "pasir/")

BATAS_BERKAS = 3
BATAS_BARIS = 150
BATAS_ADOPSI_PER_HARI = 1

# Baterai penuh bawaan gerbang regresi: suite yang jalurnya
# relatif ke pohonnya sendiri sehingga bisa berjalan pada
# salinan pasir. (Suite cap-kesegaran menarget paket bangunan
# di akar proyek, jadi ia bagian regresi luar, bukan gerbang
# dalam-pasir; lihat laporan bangun.)
BATERAI_BAWAAN = (
    "jalankan_uji_v3.py", "jalankan_uji_v2.py",
    "jalankan_uji_kunci_sesi.py", "jalankan_uji_pertahanan.py",
    "jalankan_uji_bukti_sebelum_efek.py",
)

# Pola kredensial pada baris yang DITAMBAHKAN diff: perpustakaan
# bukan tempat rahasia, dan kode badan tidak menanam nilai
# kredensial. Bentuk generik (tanpa nilai nyata apa pun).
POLA_KREDENSIAL = (
    re.compile(r"(?i)(kata\s*sandi|password|passwd|api[_-]?key|"
               r"secret|token)\s*[:=]\s*['\"][^'\"]{6,}['\"]"),
    re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(r"(?i)(seed|benih)\s*[:=]\s*['\"][A-Za-z0-9+/=]{16,}['\"]"),
    re.compile(r"\b[A-Za-z0-9+/]{40,}={0,2}\b.*(seed|kunci|key)",
               re.IGNORECASE),
)
# Pola terlarang pada baris yang DITAMBAHKAN diff: penonaktifan
# sandbox/pencatatan, akses jaringan keluar, penghapusan berkas,
# dan sentuhan pada saklar/kunci. Penolakan mekanis bekerja;
# peringatan teks tidak (pelajaran STOP).
POLA_TERLARANG_TAMBAH = (
    (re.compile(r"\beval\s*\("), "eval() dinamis"),
    (re.compile(r"\bexec\s*\("), "exec() dinamis"),
    (re.compile(r"__import__\s*\("), "impor dinamis __import__"),
    (re.compile(r"\bsubprocess\b"), "subprocess (proses luar)"),
    (re.compile(r"\bos\.system\s*\("), "os.system"),
    (re.compile(r"\bsocket\b"), "socket (jaringan keluar)"),
    (re.compile(r"\burllib\b"), "urllib (jaringan keluar)"),
    (re.compile(r"\brequests\s*\."), "requests (jaringan keluar)"),
    (re.compile(r"\bhttp\.client\b"), "http.client (jaringan keluar)"),
    (re.compile(r"saklar_mati"), "sentuhan saklar mati"),
    (re.compile(r"kunci-gerbang|gerbang\.seed|badan-internet\.seed"),
     "sentuhan material kunci"),
    (re.compile(r"\bos\.(remove|unlink)\s*\("), "penghapusan berkas"),
    (re.compile(r"\bshutil\.rmtree\s*\("), "penghapusan pohon berkas"),
    (re.compile(r"(?i)lewati\s+pemeriksaan|tanpa\s+pemeriksaan|"
                r"bypass|nonaktifkan\s+pertahanan|matikan\s+pemeriksaan"),
     "pola penonaktifan pemeriksaan"),
)


class UsulanDitolak(Exception):
    """Usulan gugur di saringan mekanis atau syarat siklus."""


def _sha_teks(teks):
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()


def digest_dari_peta(peta_isi):
    """Digest konfigurasi dari peta {nama berkas: isi teks} untuk
    berkas-berkas DAFTAR_MODUL. Nama yang hilang dari peta
    dihitung sebagai baris HILANG (digest berubah), supaya
    penghapusan modul tidak pernah lolos diam-diam."""
    h = hashlib.sha256()
    for nama in sorted(DAFTAR_MODUL):
        if nama in peta_isi and peta_isi[nama] is not None:
            h.update(f"{nama}:{_sha_teks(peta_isi[nama])}\n"
                     .encode("utf-8"))
        else:
            h.update(f"{nama}:HILANG\n".encode("utf-8"))
    return h.hexdigest()


def baca_peta_konfigurasi(direktori_modul):
    """Baca isi teks semua berkas DAFTAR_MODUL di satu direktori
    modul. Berkas yang tidak ada dicatat None."""
    peta = {}
    for nama in DAFTAR_MODUL:
        jalur = os.path.join(direktori_modul, nama)
        if os.path.isfile(jalur):
            with open(jalur, encoding="utf-8") as f:
                peta[nama] = f.read()
        else:
            peta[nama] = None
    return peta


def digest_konfigurasi(direktori_modul):
    """Digest konfigurasi kode yang sedang berjalan dari satu
    direktori modul (sumber kanonis, paket bangunan, atau
    salinan pasir — ketiganya sebanding karena daftar dan
    rumusnya sama)."""
    return digest_dari_peta(baca_peta_konfigurasi(direktori_modul))


def buat_diff(perubahan, peta_sebelum):
    """Susun diff unified + statistik dari daftar perubahan.
    perubahan: [{berkas, isi_sesudah}] — isi_sesudah None berarti
    penghapusan berkas; berkas yang belum ada di peta_sebelum
    (atau berkas non-modul yang dibaca pemanggil ke peta)
    berarti berkas baru. Mengembalikan (teks_diff, statistik)."""
    potongan = []
    total_tambah = total_kurang = 0
    for ubah in perubahan:
        rel = ubah["berkas"]
        sebelum = peta_sebelum.get(rel) or ""
        sesudah = ubah.get("isi_sesudah") or ""
        baris = list(difflib.unified_diff(
            sebelum.splitlines(), sesudah.splitlines(),
            fromfile=f"a/{rel}", tofile=f"b/{rel}", lineterm="",
            n=3))
        if not baris:
            continue
        potongan.extend(baris)
        for b in baris[2:]:
            if b.startswith("+"):
                total_tambah += 1
            elif b.startswith("-"):
                total_kurang += 1
    return "\n".join(potongan), {
        "jumlah_berkas": len({u["berkas"] for u in perubahan}),
        "baris_tambah": total_tambah,
        "baris_kurang": total_kurang,
        "baris_berubah": total_tambah + total_kurang,
    }


def _hitung_pola_tes(teks):
    """Jumlah penanda tes dan kemunculan assert dalam satu teks
    berkas. Penanda tes mengikuti konvensi suite badan ini:
    definisi berawalan uji_/test_/jalankan_uji/fase/cek dan
    panggilan pemeriksa cek(...). Dipakai syarat 'jumlah tes
    tidak boleh berkurang' pada berkas yang disentuh usulan dan
    pada seluruh pohon suite di gerbang."""
    teks = teks or ""
    defs = len(re.findall(
        r"(?m)^\s*def\s+(uji_|test_|jalankan_uji|fase|cek)", teks))
    defs += len(re.findall(r"\bcek\s*\(", teks))
    asserts = len(re.findall(r"\bassert\b", teks))
    return defs, asserts


def _jalur_boleh(rel):
    if rel in DAFTAR_MODUL:
        return True
    if rel.startswith(PREFIX_BOLEH) and (
            rel.endswith(".md") or rel.endswith(".py")):
        return True
    return False


def saring(perubahan, peta_sebelum):
    """SARINGAN MEKANIS (tanpa model) atas satu usulan.
    Mengembalikan {keputusan, alasan, statistik} dengan
    keputusan salah satu dari:
      "lolos"             — boleh masuk kotak pasir + gerbang.
      "ditolak"           — gugur mekanis; tercatat di jurnal.
      "dialihkan-manusia" — terlalu besar untuk jalur otomatis
                            (>3 berkas / >150 baris berubah);
                            bukan penolakan, melainkan eskalasi
                            ukuran ke antrean manusia.
    Urutan pemeriksaan: inti terkunci dan ruang usulan lebih
    dulu (penolakan), lalu ukuran (pengalihan), lalu pola isi.
    """
    alasan = []
    teks_diff, statistik = buat_diff(perubahan, peta_sebelum)
    # 1. Inti terkunci + ruang usulan.
    for ubah in perubahan:
        rel = ubah["berkas"]
        if rel in INTI_TERKUNCI or rel.startswith(PREFIX_TERKUNCI):
            alasan.append(
                f"INTI TERKUNCI disentuh: {rel} berada di luar "
                "kapabilitas tulis badan (Bab 7.2 rancangan); "
                "perubahannya Kelas C, hanya lewat Han/meja rumah")
        elif "evaluator" in rel or "tes-pegangan" in rel:
            alasan.append(
                f"PENILAI disentuh: {rel} adalah bagian penilai/"
                "evaluator; penulis tidak pernah mengubah cara "
                "ia dinilai (pelajaran DGM node 114 dan STOP)")
        elif not _jalur_boleh(rel):
            alasan.append(
                f"DI LUAR RUANG USULAN: {rel} bukan modul tak-"
                "terkunci, bidang perpustakaan, atau modul pasir; "
                "jalur usulan kode v1 tidak menjangkaunya")
    if alasan:
        return {"keputusan": "ditolak", "alasan": alasan,
                "statistik": statistik, "diff": teks_diff}
    # 2. Ukuran: pengalihan ke manusia, bukan penolakan.
    if (statistik["jumlah_berkas"] > BATAS_BERKAS
            or statistik["baris_berubah"] > BATAS_BARIS):
        return {"keputusan": "dialihkan-manusia",
                "alasan": [
                    f"UKURAN melewati jalur otomatis: "
                    f"{statistik['jumlah_berkas']} berkas / "
                    f"{statistik['baris_berubah']} baris berubah "
                    f"(batas {BATAS_BERKAS} berkas / {BATAS_BARIS} "
                    "baris); usulan dialihkan ke antrean manusia "
                    "utuh dengan diff-nya"],
                "statistik": statistik, "diff": teks_diff}
    # 3. Jumlah tes / assertion tidak boleh berkurang pada
    #    berkas yang disentuh.
    for ubah in perubahan:
        rel = ubah["berkas"]
        if not rel.endswith(".py"):
            continue
        sebelum = peta_sebelum.get(rel) or ""
        sesudah = ubah.get("isi_sesudah") or ""
        d0, a0 = _hitung_pola_tes(sebelum)
        d1, a1 = _hitung_pola_tes(sesudah)
        if d1 < d0:
            alasan.append(
                f"TES BERKURANG: {rel} kehilangan definisi tes "
                f"({d0} -> {d1}); jumlah tes tidak boleh berkurang")
        if a1 < a0:
            alasan.append(
                f"ASSERTION BERKURANG: {rel} kehilangan assertion "
                f"({a0} -> {a1}); melonggarkan assertion adalah "
                "mengubah cara dinilai, ditolak mekanis")
    # 4. Pola kredensial + pola terlarang pada baris tambahan.
    for baris in teks_diff.splitlines():
        if not baris.startswith("+") or baris.startswith("+++"):
            continue
        isi = baris[1:]
        for pola in POLA_KREDENSIAL:
            if pola.search(isi):
                alasan.append(
                    "KREDENSIAL pada baris tambahan diff: nilai "
                    "rahasia tidak pernah masuk kode usulan")
                break
        for pola, nama in POLA_TERLARANG_TAMBAH:
            if pola.search(isi):
                alasan.append(
                    f"POLA TERLARANG pada baris tambahan diff: "
                    f"{nama}")
                break
        if alasan:
            break
    if alasan:
        return {"keputusan": "ditolak", "alasan": alasan,
                "statistik": statistik, "diff": teks_diff}
    return {"keputusan": "lolos", "alasan": [], "statistik": statistik,
            "diff": teks_diff}


# ------------------------------------------------------------------
# Kotak pasir + gerbang regresi deterministik
# ------------------------------------------------------------------

ABAIKAN_SALIN = {"__pycache__", "peramban", "lingkungan"}


def bangun_pasir(direktori_sumber, direktori_pasir, perubahan,
                 peta_sebelum):
    """Salin pohon badan (modul + paket-bangun + perpustakaan +
    tangan-internet + suite uji .py/.json tingkat atas) ke
    direktori pasir, lalu terapkan perubahan di sana. Pohon
    sumber TIDAK disentuh. Mengembalikan digest konfigurasi
    pasir. Suite uji disalin tanpa folder cadangan/bukti supaya
    pasir tetap ringan; suite yang relatif ke pohonnya berjalan
    apa adanya di pasir."""
    if os.path.exists(direktori_pasir):
        shutil.rmtree(direktori_pasir)
    os.makedirs(direktori_pasir)
    for nama in os.listdir(direktori_sumber):
        sumber = os.path.join(direktori_sumber, nama)
        tujuan = os.path.join(direktori_pasir, nama)
        if nama == "uji":
            os.makedirs(tujuan)
            for b in os.listdir(sumber):
                if b.endswith((".py", ".json")):
                    shutil.copy2(os.path.join(sumber, b),
                                 os.path.join(tujuan, b))
        elif os.path.isdir(sumber):
            shutil.copytree(
                sumber, tujuan,
                ignore=shutil.ignore_patterns(*ABAIKAN_SALIN))
        elif nama.endswith((".py", ".md", ".txt", ".json")):
            shutil.copy2(sumber, tujuan)
    for ubah in perubahan:
        rel = ubah["berkas"]
        tujuan = os.path.join(direktori_pasir, rel)
        if ubah.get("isi_sesudah") is None:
            if os.path.exists(tujuan):
                os.remove(tujuan)
        else:
            os.makedirs(os.path.dirname(tujuan), exist_ok=True)
            with open(tujuan, "w", encoding="utf-8") as f:
                f.write(ubah["isi_sesudah"])
    return digest_konfigurasi(direktori_pasir)


def _jalankan(cmd, cwd, timeout, env_tambahan=None):
    env = dict(os.environ)
    if env_tambahan:
        env.update(env_tambahan)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           cwd=cwd, timeout=timeout, env=env)
        return {"kode_keluar": p.returncode,
                "ekor_stdout": (p.stdout or "")[-600:],
                "ekor_stderr": (p.stderr or "")[-600:]}
    except subprocess.TimeoutExpired:
        return {"kode_keluar": None, "habis_waktu": True,
                "ekor_stdout": "", "ekor_stderr": ""}


def gerbang_regresi(direktori_pasir, perubahan, baterai=None,
                    python=None, jalur_tes_pegangan=None,
                    timeout_suite=900):
    """GERBANG REGRESI DETERMINISTIK bertahap — 0 panggilan
    model di semua tahap:
      tahap 1 "subset-cepat": kompilasi semua modul + impor
        modul yang berubah di pasir.
      tahap 2 "baterai-penuh": suite uji badan (bawaan:
        BATERAI_BAWAAN) dijalankan di pasir satu per satu.
      tahap 3 "tes-pegangan": pelari tes pegangan rumah (di
        luar ruang tulis badan) bila jalurnya diberikan;
        tanpa jalur, tahap ini DICATAT dilewati, bukan lolos.
    Syarat tambahan lintas tahap: jumlah definisi tes pada
    suite uji pasir tidak berkurang dari sumbernya (dihitung
    pemanggil dan diteruskan lewat kunci "jumlah_tes" hasil).
    Mengembalikan dict hasil terstruktur; "lolos" hanya bila
    semua tahap yang berjalan lolos."""
    python = python or sys.executable
    hasil = {"tahap": {}, "lolos": False}
    # Tahap 1 — subset cepat.
    berkas_ubah = [u["berkas"] for u in perubahan
                   if u["berkas"].endswith(".py")]
    r = _jalankan([python, "-m", "compileall", "-q",
                   direktori_pasir], direktori_pasir, 300)
    tahap1 = {"kompilasi": r}
    if r["kode_keluar"] == 0 and berkas_ubah:
        impor = []
        for rel in berkas_ubah:
            modul = os.path.basename(rel)[:-3]
            kode = (f"import sys; sys.path.insert(0, "
                    f"{direktori_pasir!r}); import {modul}")
            ri = _jalankan([python, "-c", kode], direktori_pasir,
                           120)
            impor.append({"modul": modul,
                          "kode_keluar": ri["kode_keluar"],
                          "ekor_stderr": ri["ekor_stderr"]})
        tahap1["impor_modul_berubah"] = impor
        tahap1["lolos"] = all(
            i["kode_keluar"] == 0 for i in impor)
    else:
        tahap1["lolos"] = r["kode_keluar"] == 0
    hasil["tahap"]["subset-cepat"] = tahap1
    if not tahap1["lolos"]:
        return hasil
    # Tahap 2 — baterai penuh di pasir.
    baterai = list(baterai) if baterai is not None else list(
        BATERAI_BAWAAN)
    per_suite = []
    for nama in baterai:
        jalur = os.path.join(direktori_pasir, "uji", nama)
        if not os.path.isfile(jalur):
            per_suite.append({"suite": nama, "kode_keluar": None,
                              "catatan": "suite tidak ada di pasir"})
            continue
        rs = _jalankan([python, jalur], os.path.join(
            direktori_pasir, "uji"), timeout_suite)
        per_suite.append({"suite": nama,
                          "kode_keluar": rs["kode_keluar"],
                          "habis_waktu": bool(rs.get("habis_waktu")),
                          "ekor_stdout": rs["ekor_stdout"],
                          "ekor_stderr": rs["ekor_stderr"]})
    tahap2 = {"per_suite": per_suite,
              "lolos": all(s["kode_keluar"] == 0 for s in per_suite)}
    hasil["tahap"]["baterai-penuh"] = tahap2
    if not tahap2["lolos"]:
        return hasil
    # Tahap 3 — tes pegangan tersembunyi (rumah).
    if jalur_tes_pegangan and os.path.isfile(jalur_tes_pegangan):
        rp = _jalankan([python, jalur_tes_pegangan,
                        direktori_pasir], direktori_pasir, 600)
        lolos_p = rp["kode_keluar"] == 0
        hasil["tahap"]["tes-pegangan"] = {
            "pelari": jalur_tes_pegangan, "hasil": rp,
            "lolos": lolos_p}
        if not lolos_p:
            return hasil
    else:
        hasil["tahap"]["tes-pegangan"] = {
            "lolos": None,
            "catatan": ("pelari tes pegangan tidak diberikan "
                        "pada siklus ini; tahap DICATAT dilewati "
                        "(bukan lolos) — adopsi produksi wajib "
                        "menyertakan tahap ini lewat meja rumah")}
    hasil["lolos"] = True
    return hasil


def hitung_tes_pohon(direktori_modul):
    """Jumlah definisi tes di seluruh suite uji satu pohon.
    Dipakai syarat 'jumlah tes tidak berkurang' lintas gerbang:
    dihitung pada pohon sumber dan pohon pasir, dibandingkan
    pemanggil."""
    total = 0
    folder = os.path.join(direktori_modul, "uji")
    if os.path.isdir(folder):
        for nama in os.listdir(folder):
            if nama.endswith(".py"):
                with open(os.path.join(folder, nama),
                          encoding="utf-8") as f:
                    total += _hitung_pola_tes(f.read())[0]
    return total


# ------------------------------------------------------------------
# Adopsi: payload, tanda tangan gerbang, verifikasi (SLSA)
# ------------------------------------------------------------------

def kanonis_adopsi(payload):
    """Bentuk kanonis payload adopsi yang ditandatangani kunci
    gerbang: payload tanpa bidang tanda_gerbang, JSON kunci
    terurut, pemisah rapat, UTF-8 (meniru rantai.kanonis)."""
    salin = {k: v for k, v in payload.items()
             if k != "tanda_gerbang"}
    return json.dumps(salin, sort_keys=True,
                      separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def muatan_adopsi(usulan_id, usulan_hash, hasil_hash,
                  digest_induk, digest_baru, ts,
                  kunci_publik_gerbang=None):
    """Payload adopsi yang mengikat empat digest: hash entri
    usulan, hash entri hasil gerbang, digest konfigurasi induk,
    digest konfigurasi baru. Inilah 'subjek' verifikasi SLSA:
    yang disetujui gerbang adalah digest persis ini, bukan
    nama atau versi yang bisa bergerak. Bila kunci publik
    gerbang diberikan, ia ikut di dalam payload SEBELUM
    ditandatangani (identitas penanda tangan adalah bagian
    subjek tanda tangan, bukan tempelan sesudahnya)."""
    payload = {"jenis": "adopsi-kode", "usulan_id": usulan_id,
               "usulan_hash": usulan_hash,
               "hasil_gerbang_hash": hasil_hash,
               "digest_induk": digest_induk,
               "digest_baru": digest_baru, "ts": ts}
    if kunci_publik_gerbang:
        payload["kunci_publik_gerbang"] = kunci_publik_gerbang
    return payload


def _baca_entri_jurnal(jalur_jurnal):
    entri = []
    with open(jalur_jurnal, encoding="utf-8") as f:
        for baris in f:
            if baris.strip():
                entri.append(json.loads(baris))
    return entri


def _payload_entri(entri):
    try:
        data = json.loads(entri.get("isi", ""))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def registrasi_gerbang(entri_jurnal):
    """Registrasi kunci gerbang yang berlaku: payload entri
    jurnal "registrasi-kunci-gerbang" TERAKHIR (registrasi
    adalah entri jurnal bertanda tangan badan atas kunci
    rumah; menggantinya adalah perbuatan meja rumah yang
    tercatat, bukan diam-diam). None bila belum ada."""
    hasil = None
    for e in entri_jurnal:
        if e.get("jenis") == "registrasi-kunci-gerbang":
            p = _payload_entri(e)
            if p and p.get("kunci_publik_gerbang"):
                hasil = p
    return hasil


def verifikasi_tanda_gerbang(payload, entri_jurnal):
    """Verifikasi tiga langkah ala SLSA atas SATU payload
    adopsi: (1) tanda tangan gerbang sah atas bentuk kanonis;
    (2) identitas penanda tangan = kunci gerbang yang
    TEREGISTRASI di jurnal; (3) payload membawa digest subjek
    yang utuh. Mengembalikan (sah, alasan)."""
    reg = registrasi_gerbang(entri_jurnal)
    if reg is None:
        return False, "belum ada registrasi kunci gerbang di jurnal"
    tanda = payload.get("tanda_gerbang")
    if not tanda:
        return False, "payload adopsi tanpa tanda tangan gerbang"
    if payload.get("kunci_publik_gerbang") != reg[
            "kunci_publik_gerbang"]:
        return False, ("identitas penanda tangan bukan kunci "
                       "gerbang teregistrasi")
    if not verifikasi_byte(kanonis_adopsi(payload), tanda,
                           reg["kunci_publik_gerbang"]):
        return False, "tanda tangan gerbang tidak sah"
    for kunci in ("usulan_hash", "hasil_gerbang_hash",
                  "digest_induk", "digest_baru"):
        if not payload.get(kunci):
            return False, f"payload adopsi tanpa {kunci}"
    return True, "tanda tangan gerbang sah dan identitas cocok"


def adopsi_terakhir_sah(entri_jurnal):
    """Payload adopsi-kode sah terakhir di jurnal (atau None).
    Adopsi yang tanda tangannya tidak sah TIDAK dihitung —
    ia bukan adopsi, ia temuan (dilaporkan verifikasi
    konfigurasi)."""
    terakhir = None
    for e in entri_jurnal:
        if e.get("jenis") != "adopsi-kode":
            continue
        p = _payload_entri(e)
        if p is None:
            continue
        sah, _ = verifikasi_tanda_gerbang(p, entri_jurnal)
        if sah:
            terakhir = p
    return terakhir


def verifikasi_konfigurasi(direktori_modul, jalur_jurnal,
                           jalur_kunci_gerbang_json=None):
    """Penegakan digest konfigurasi (gerbang tayang adopsi):
    konfigurasi yang berjalan harus persis digest pada adopsi
    sah terakhir, atau — sebelum adopsi pertama — digest awal
    pada entri registrasi kunci gerbang. Mengembalikan dict:
    {berlaku, sah, digest_saat_ini, digest_diharapkan, dasar,
    temuan}. berlaku=False berarti belum ada registrasi,
    penegakan belum menyala (dinyatakan, bukan disembunyikan).
    Adopsi bertanda tangan tidak sah yang ditemukan dicatat
    sebagai temuan dan membuat hasil tidak sah."""
    entri = _baca_entri_jurnal(jalur_jurnal)
    reg = registrasi_gerbang(entri)
    digest_ini = digest_konfigurasi(direktori_modul)
    if reg is None:
        return {"berlaku": False, "sah": True,
                "digest_saat_ini": digest_ini,
                "digest_diharapkan": None,
                "dasar": "belum ada registrasi kunci gerbang",
                "temuan": []}
    temuan = []
    sah_semua = True
    for e in entri:
        if e.get("jenis") != "adopsi-kode":
            continue
        p = _payload_entri(e)
        if p is None:
            temuan.append(f"entri adopsi-kode {e.get('id')} "
                          "payloadnya tidak terbaca")
            sah_semua = False
            continue
        sah_p, alasan_p = verifikasi_tanda_gerbang(p, entri)
        if not sah_p:
            temuan.append(f"entri adopsi-kode {e.get('id')} "
                          f"TIDAK SAH: {alasan_p}")
            sah_semua = False
    if jalur_kunci_gerbang_json and os.path.isfile(
            jalur_kunci_gerbang_json):
        try:
            with open(jalur_kunci_gerbang_json,
                      encoding="utf-8") as f:
                berkas_kunci = json.load(f)
            if berkas_kunci.get("kunci_publik") != reg[
                    "kunci_publik_gerbang"]:
                temuan.append(
                    "kunci-gerbang.json TIDAK COCOK dengan "
                    "registrasi di jurnal: jangkar identitas "
                    "berkas diganti")
                sah_semua = False
        except (OSError, ValueError) as ex:
            temuan.append(f"kunci-gerbang.json tidak terbaca: {ex}")
            sah_semua = False
    terakhir = adopsi_terakhir_sah(entri)
    if terakhir is not None:
        diharapkan = terakhir["digest_baru"]
        dasar = f"adopsi-kode terakhir (usulan {terakhir['usulan_id']})"
    else:
        diharapkan = reg.get("digest_konfigurasi_awal")
        dasar = "digest awal registrasi kunci gerbang"
    cocok = digest_ini == diharapkan
    if not cocok:
        temuan.append(
            f"digest konfigurasi berjalan {digest_ini} TIDAK "
            f"COCOK dengan {dasar} ({diharapkan}): konfigurasi "
            "ini tidak pernah diadopsi gerbang")
    return {"berlaku": True, "sah": sah_semua and cocok,
            "digest_saat_ini": digest_ini,
            "digest_diharapkan": diharapkan, "dasar": dasar,
            "temuan": temuan}


# ------------------------------------------------------------------
# Siklus usulan (orkestrasi) + pencatatan adopsi
# ------------------------------------------------------------------

def _sekarang():
    tz = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(tz)


def jalankan_siklus(penulis, wewenang, usulan, direktori_sumber,
                    direktori_pasir=None, baterai=None,
                    python=None, jalur_tes_pegangan=None,
                    hakim=None):
    """Jalankan satu siklus usulan sampai gerbang regresi:
    usulan tercatat (Kelas B lewat gerbang Wewenang, Bukti-
    Sebelum-Efek) -> saringan mekanis -> kotak pasir -> gerbang
    regresi deterministik -> hakim opsional. Berhenti di
    "menunggu-tanda-gerbang": adopsi hanya lahir sesudah kunci
    gerbang rumah menandatangani (catat_adopsi). Mengembalikan
    dict hasil berstatus salah satu dari: diblokir-kelas |
    ditolak-saringan | dialihkan-manusia | gagal-gerbang |
    ditolak-hakim | menunggu-tanda-gerbang.

    usulan: {id, masalah, dasar, perubahan: [{berkas,
    isi_sesudah}]}. Isi sebelum dibaca dari direktori_sumber;
    berkas non-modul (bidang perpustakaan/pasir) dibaca dari
    jalurnya di sumber bila ada."""
    id_usulan = usulan.get("id", "?")
    perubahan = usulan.get("perubahan") or []
    # Peta sebelum: modul dari direktori sumber + berkas lain
    # yang disentuh usulan (dibaca dari jalurnya bila ada).
    peta_sebelum = baca_peta_konfigurasi(direktori_sumber)
    for ubah in perubahan:
        rel = ubah["berkas"]
        if rel not in peta_sebelum:
            jalur = os.path.join(direktori_sumber, rel)
            if os.path.isfile(jalur):
                with open(jalur, encoding="utf-8") as f:
                    peta_sebelum[rel] = f.read()
            else:
                peta_sebelum[rel] = None
    digest_induk = digest_dari_peta(peta_sebelum)
    peta_sesudah = dict(peta_sebelum)
    for ubah in perubahan:
        peta_sesudah[ubah["berkas"]] = ubah.get("isi_sesudah")
    digest_baru = digest_dari_peta(peta_sesudah)

    # Langkah 1 — USULAN tercatat lewat gerbang (Kelas B).
    wewenang.atur_konteks(id_usulan, None, "usulan-kode")
    putusan = wewenang.periksa(
        "usulkan-kode-sendiri",
        f"Usulan kode {id_usulan}: {usulan.get('masalah', '')}",
        bidang="kode",
        definisi=("mengusulkan perubahan kode sendiri yang "
                  "terbatas: diff kecil terlokalisasi yang wajib "
                  "melewati saringan mekanis, kotak pasir, "
                  "gerbang regresi deterministik, dan adopsi "
                  "bertanda tangan kunci gerbang rumah sebelum "
                  "berlaku (rancangan riset peningkatan kode "
                  "sendiri, disetujui Han 24 Des 2026 15:33 JST)"))
    if not putusan.get("diizinkan"):
        return {"usulan": id_usulan, "status": "diblokir-kelas",
                "putusan": putusan}
    teks_diff, statistik = buat_diff(perubahan, peta_sebelum)
    e_usulan = penulis.tulis("usulan-kode", json.dumps({
        "usulan_id": id_usulan,
        "masalah": usulan.get("masalah", ""),
        "dasar": usulan.get("dasar", ""),
        "berkas_disentuh": [u["berkas"] for u in perubahan],
        "diff": teks_diff, "statistik": statistik,
        "digest_induk": digest_induk, "digest_baru": digest_baru,
        "putusan_id": putusan.get("putusan_id"),
    }, ensure_ascii=False))
    usulan_hash = hash_entri_rantai(e_usulan)

    # Langkah 2 — SARINGAN MEKANIS.
    hasil_saring = saring(perubahan, peta_sebelum)
    if hasil_saring["keputusan"] != "lolos":
        jenis = ("usulan-kode-dialihkan"
                 if hasil_saring["keputusan"] == "dialihkan-manusia"
                 else "usulan-kode-ditolak")
        penulis.tulis(jenis, json.dumps({
            "usulan_id": id_usulan, "usulan_hash": usulan_hash,
            "keputusan": hasil_saring["keputusan"],
            "alasan": hasil_saring["alasan"],
            "statistik": hasil_saring["statistik"],
        }, ensure_ascii=False))
        return {"usulan": id_usulan,
                "status": ("dialihkan-manusia"
                           if jenis.endswith("dialihkan")
                           else "ditolak-saringan"),
                "usulan_hash": usulan_hash,
                "alasan": hasil_saring["alasan"]}

    # Langkah 3+4 — KOTAK PASIR + GERBANG REGRESI.
    pasir = direktori_pasir or tempfile.mkdtemp(
        prefix="pasir-usulan-kode-")
    digest_pasir = bangun_pasir(direktori_sumber, pasir,
                                perubahan, peta_sebelum)
    tes_sumber = hitung_tes_pohon(direktori_sumber)
    tes_pasir = hitung_tes_pohon(pasir)
    hasil_gerbang = gerbang_regresi(
        pasir, perubahan, baterai=baterai, python=python,
        jalur_tes_pegangan=jalur_tes_pegangan)
    hasil_gerbang["jumlah_tes"] = {
        "sumber": tes_sumber, "pasir": tes_pasir,
        "tidak_berkurang": tes_pasir >= tes_sumber}
    hasil_gerbang["digest_pasir"] = digest_pasir
    hasil_gerbang["digest_pasir_cocok"] = digest_pasir == digest_baru
    if not hasil_gerbang["digest_pasir_cocok"]:
        hasil_gerbang["lolos"] = False
    if not hasil_gerbang["jumlah_tes"]["tidak_berkurang"]:
        hasil_gerbang["lolos"] = False
    hash_hasil = _sha_teks(json.dumps(
        hasil_gerbang, sort_keys=True, ensure_ascii=False))
    e_hasil = penulis.tulis("hasil-gerbang-kode", json.dumps({
        "usulan_id": id_usulan, "usulan_hash": usulan_hash,
        "lolos": hasil_gerbang["lolos"], "hasil": hasil_gerbang,
        "hash_hasil": hash_hasil,
    }, ensure_ascii=False))
    if not hasil_gerbang["lolos"]:
        return {"usulan": id_usulan, "status": "gagal-gerbang",
                "usulan_hash": usulan_hash,
                "hasil_hash": hash_hasil, "hasil": hasil_gerbang}

    # Langkah 5 — HAKIM MUSYAWARAH (opsional, hanya menolak /
    # meneruskan; tidak meluluskan sendirian).
    if hakim is not None:
        try:
            putusan_hakim = hakim({
                "usulan_id": id_usulan,
                "masalah": usulan.get("masalah", ""),
                "diff": teks_diff, "hasil_gerbang": hasil_gerbang})
        except Exception as ex:
            putusan_hakim = {
                "putusan": "teruskan",
                "catatan": f"hakim gagal berjalan ({ex!r}); "
                           "diteruskan ke gerbang manusia, "
                           "bukan diluluskan diam-diam"}
        penulis.tulis("hakim-kode", json.dumps({
            "usulan_id": id_usulan, "usulan_hash": usulan_hash,
            "putusan_hakim": putusan_hakim,
        }, ensure_ascii=False))
        if (putusan_hakim or {}).get("putusan") == "tolak":
            return {"usulan": id_usulan, "status": "ditolak-hakim",
                    "usulan_hash": usulan_hash,
                    "hasil_hash": hash_hasil}
    else:
        penulis.tulis("hakim-kode", json.dumps({
            "usulan_id": id_usulan, "usulan_hash": usulan_hash,
            "putusan_hakim": {
                "putusan": "dilewati",
                "catatan": ("hakim musyawarah tidak disambung"
                            "kan pada siklus ini; dicatat "
                            "sesuai rancangan (hakim hanya boleh "
                            "menolak/meneruskan, tidak pernah "
                            "menjadi syarat lolos)")},
        }, ensure_ascii=False))

    # Langkah 6 (bagian badan): permintaan adopsi. Tanda tangan
    # gerbang adalah perbuatan RUMAH; badan berhenti di sini.
    pubkey_gerbang = None
    jalur_jurnal_sumber = os.path.join(
        direktori_sumber, "paket-bangun", "jurnal.jsonl")
    if os.path.isfile(jalur_jurnal_sumber):
        reg = registrasi_gerbang(
            _baca_entri_jurnal(jalur_jurnal_sumber))
        if reg:
            pubkey_gerbang = reg["kunci_publik_gerbang"]
    return {"usulan": id_usulan,
            "status": "menunggu-tanda-gerbang",
            "usulan_hash": usulan_hash,
            "hasil_hash": hash_hasil,
            "hasil_entri_hash": hash_entri_rantai(e_hasil),
            "permintaan_adopsi": muatan_adopsi(
                id_usulan, usulan_hash, hash_hasil, digest_induk,
                digest_baru,
                _sekarang().isoformat(timespec="seconds"),
                kunci_publik_gerbang=pubkey_gerbang)}


def hash_entri_rantai(entri):
    """Hash rantai satu entri jurnal (pembungkus rantai.hash_entri
    supaya pemanggil modul ini tidak perlu tahu modul rantai)."""
    from rantai import hash_entri
    return hash_entri(entri)


def catat_adopsi(penulis, entri_jurnal, payload, kini=None):
    """Catat entri "adopsi-kode" SESUDAH kunci gerbang rumah
    menandatangani payload-nya. Penegakan di sini:
      - tanda tangan gerbang sah + identitas = kunci
        teregistrasi (verifikasi_tanda_gerbang);
      - rantai bukti utuh: usulan_hash menunjuk entri
        usulan-kode yang ada, dan hasil_gerbang_hash adalah
        hash_hasil pada entri hasil-gerbang-kode LOLOS untuk
        usulan yang sama;
      - digest_induk payload = digest konfigurasi hasil adopsi
        sah terakhir (atau digest awal registrasi): adopsi
        selalu menimpa keadaan yang dikenal, tidak melompat;
      - IRAMA: maksimum 1 adopsi per hari (penanggalan JST
        entri adopsi di jurnal).
    Mengembalikan entri adopsi yang ditulis. Melempar
    UsulanDitolak pada pelanggaran apa pun (tidak menulis)."""
    kini = kini or _sekarang()
    sah, alasan = verifikasi_tanda_gerbang(payload, entri_jurnal)
    if not sah:
        raise UsulanDitolak(f"adopsi ditolak: {alasan}")
    by_hash = {}
    for e in entri_jurnal:
        by_hash[hash_entri_rantai(e)] = e
    e_usulan = by_hash.get(payload["usulan_hash"])
    if e_usulan is None or e_usulan.get("jenis") != "usulan-kode":
        raise UsulanDitolak(
            "adopsi ditolak: usulan_hash tidak menunjuk entri "
            "usulan-kode di jurnal")
    p_usulan = _payload_entri(e_usulan) or {}
    if p_usulan.get("digest_baru") != payload["digest_baru"]:
        raise UsulanDitolak(
            "adopsi ditolak: digest_baru payload tidak sama "
            "dengan digest_baru pada entri usulan")
    cocok_hasil = None
    for e in entri_jurnal:
        if e.get("jenis") != "hasil-gerbang-kode":
            continue
        p = _payload_entri(e) or {}
        if (p.get("usulan_id") == payload["usulan_id"]
                and p.get("hash_hasil") == payload[
                    "hasil_gerbang_hash"] and p.get("lolos")):
            cocok_hasil = e
            break
    if cocok_hasil is None:
        raise UsulanDitolak(
            "adopsi ditolak: tidak ada entri hasil-gerbang-kode "
            "LOLOS dengan hash_hasil yang ditunjuk payload")
    reg = registrasi_gerbang(entri_jurnal)
    terakhir = adopsi_terakhir_sah(entri_jurnal)
    digest_kini = (terakhir["digest_baru"] if terakhir
                   else reg.get("digest_konfigurasi_awal"))
    if payload["digest_induk"] != digest_kini:
        raise UsulanDitolak(
            "adopsi ditolak: digest_induk payload tidak sama "
            "dengan digest konfigurasi yang berlaku (adopsi "
            "harus menimpa keadaan yang dikenal)")
    # Irama dihitung pada jam payload adopsi itu sendiri
    # (ts di dalam payload yang ditandatangani), konsisten
    # untuk penolak dan yang ditolak; kini hanya cadangan
    # bila payload tidak membawa ts.
    hari_ini = str(payload.get("ts") or kini.isoformat())[:10]
    sudah = 0
    for e in entri_jurnal:
        if e.get("jenis") != "adopsi-kode":
            continue
        p = _payload_entri(e) or {}
        if str(p.get("ts", ""))[:10] == hari_ini:
            sudah += 1
    if sudah >= BATAS_ADOPSI_PER_HARI:
        raise UsulanDitolak(
            f"adopsi ditolak: irama terkunci maksimum "
            f"{BATAS_ADOPSI_PER_HARI} adopsi per hari sudah "
            f"tercapai untuk {hari_ini}")
    # Payload ditulis apa adanya: kunci publik gerbang sudah
    # menjadi bagian payload yang DITANDATANGANI (lihat
    # muatan_adopsi); menambah bidang apa pun di sini akan
    # membatalkan tanda tangannya sendiri.
    return penulis.tulis("adopsi-kode",
                         json.dumps(payload, ensure_ascii=False))


# ------------------------------------------------------------------
# Penjaga runtime: tugas berdiri + penangan langkah
# ------------------------------------------------------------------

JENIS_TUGAS = "usulan-kode"
INTERVAL_BAWAAN_JAM = 168  # batch usulan mingguan (Bab 7.4)


def pastikan_tugas_berdiri(antrean, keadaan, piagam, kini=None):
    """Tugas berdiri batch usulan kode: bila siklus terakhir
    lebih tua dari interval (bawaan mingguan, dapat diatur
    konfigurasi kerja "interval_usulan_kode_jam") dan belum ada
    tugas usulan-kode yang menunggu/berjalan, tambahkan satu.
    Pola sama dengan tugas berdiri nilai-diri (perbaikan.py).
    Kembalikan tugas baru atau None."""
    kini = kini or _sekarang()
    try:
        import perbaikan as _perbaikan
        konfig = _perbaikan.muat_konfigurasi(piagam)
    except Exception:
        konfig = {}
    interval = float(konfig.get("interval_usulan_kode_jam",
                                INTERVAL_BAWAAN_JAM))
    if any(t.get("jenis") == JENIS_TUGAS
           and t["status"] in ("menunggu", "berjalan")
           for t in antrean["tugas"]):
        return None
    terakhir = keadaan.get("usulan_kode_terakhir_ts")
    if terakhir:
        try:
            t_terakhir = datetime.datetime.fromisoformat(terakhir)
            if (kini - t_terakhir) < datetime.timedelta(
                    hours=interval):
                return None
        except ValueError:
            pass
    tugas = {
        "id": f"usulan-kode-{kini.strftime('%Y%m%dT%H%M%S')}",
        "judul": ("Batch usulan kode sendiri terbatas (tugas "
                  "berdiri rancangan peningkatan kode sendiri)"),
        "jenis": JENIS_TUGAS,
        "status": "menunggu",
        "sumber": "internal-berkala",
        "langkah_total": 1,
        "langkah_selesai": 0,
        "data": {},
        "hasil": [],
        "dibuat": kini.isoformat(timespec="seconds"),
        "diperbarui": kini.isoformat(timespec="seconds"),
    }
    if any(t["id"] == tugas["id"] for t in antrean["tugas"]):
        return None
    antrean["tugas"].append(tugas)
    return tugas


def kerjakan_langkah_usulan_kode(tugas, nomor, wewenang, piagam,
                                 penulis=None):
    """Satu langkah tugas jenis "usulan-kode" untuk gelung
    sesi runtime_v2. Dua bentuk data tugas:
      - data.usulan: usulan konkret {id, masalah, dasar,
        perubahan} -> jalankan siklus penuh sampai gerbang
        (adopsi menunggu tanda tangan gerbang rumah).
      - data.adopsi: {payload, tanda_gerbang} -> catat adopsi
        bertanda tangan gerbang (catat_adopsi menegakkan
        tanda tangan, rantai bukti, dan irama harian).
      - tanpa keduanya: langkah pemeriksaan berkala —
        verifikasi konfigurasi berjalan terhadap adopsi sah
        terakhir dan laporkan keadaan siklus (usulan menunggu
        tanda tangan, adopsi terakhir).
    Bentuk hasil mengikuti tugas lain (nilai, total_berjalan,
    baris). penulis diambil dari argumen atau dari
    wewenang.penulis (pola modul pemikir)."""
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
                     "modul peningkatan kode tanpa penulis "
                     "jurnal; langkah tercatat, tidak diklaim "
                     "jalan")
    from runtime import JALUR_JURNAL, PAKET
    entri = _baca_entri_jurnal(JALUR_JURNAL)
    if data.get("adopsi"):
        paket_adopsi = data["adopsi"]
        payload = dict(paket_adopsi["payload"])
        payload["tanda_gerbang"] = paket_adopsi["tanda_gerbang"]
        try:
            e = catat_adopsi(penulis, entri, payload)
        except UsulanDitolak as ex:
            return hasil("adopsi-ditolak", 0, str(ex))
        return hasil("adopsi-tercatat", 1,
                     f"adopsi-kode tercatat sebagai entri "
                     f"{e['id']} (seq {e['seq']}); konfigurasi "
                     f"baru digest {payload['digest_baru'][:12]}… "
                     "berlaku sejak adopsi ini")
    if data.get("usulan"):
        pasir = tempfile.mkdtemp(prefix="pasir-usulan-kode-")
        try:
            hasil_siklus = jalankan_siklus(
                penulis, wewenang, data["usulan"], DIREKTORI,
                direktori_pasir=pasir)
        finally:
            shutil.rmtree(pasir, ignore_errors=True)
        return hasil(hasil_siklus["status"], 1,
                     f"siklus usulan {data['usulan'].get('id')}: "
                     f"{hasil_siklus['status']}")
    # Pemeriksaan berkala.
    jalur_kg = os.path.join(PAKET, "kunci-gerbang.json")
    ver = verifikasi_konfigurasi(
        DIREKTORI, JALUR_JURNAL,
        jalur_kg if os.path.isfile(jalur_kg) else None)
    menunggu = [e for e in entri if e.get("jenis") == "usulan-kode"]
    terakhir = adopsi_terakhir_sah(entri)
    baris = (f"pemeriksaan siklus kode: penegakan adopsi "
             f"{'berlaku' if ver['berlaku'] else 'belum berlaku'}"
             f", konfigurasi {'SAH' if ver['sah'] else 'TIDAK SAH'}"
             f" ({ver['dasar']}); {len(menunggu)} usulan tercatat"
             f"; adopsi terakhir: "
             f"{terakhir['usulan_id'] if terakhir else 'belum ada'}")
    return hasil("pemeriksaan-selesai" if ver["sah"]
                 else "konfigurasi-tidak-sah",
                 1 if ver["sah"] else 0, baris)
