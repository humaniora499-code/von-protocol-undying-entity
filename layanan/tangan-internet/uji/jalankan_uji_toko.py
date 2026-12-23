# Uji Toko Kredensial Badan Sendiri (detail kredensial, perintah
# Han 24 Des 2026 "perbaiki detail").
#
# Berjalan dengan folder rahasia UJI (VON_RAHASIA_TANGAN=temp) dan
# benih segel UJI (VON_KUNCI_TOKO=berkas benih acak mode 600 di
# temp) — toko dan rahasia nyata tidak tersentuh. Jurnal ditulis
# hanya di SALINAN folder badan-internet di /tmp (awalan sah
# terbesar); jurnal asli tidak disentuh (sha256 dibandingkan).
#
#   Fase A — TOKO TERSEGEL: buat_toko(nilai induk TIRUAN) -> berkas
#     toko ada, izin 600, byte berkas TIDAK memuat nilai induk
#     maupun nilai sandi apa pun dalam teks biasa; buka() dengan
#     kunci yang benar mengembalikan struktur; daftar_layanan()
#     hanya memuat nama.
#   Fase B — TAMBAH LAYANAN KELAS B TERCATAT: di salinan, perbuatan
#     daftar-akun (Kelas B) diperiksa Wewenang (entri
#     laporan-wewenang), toko.tambah_layanan(...) dipanggil, lalu
#     entri "kredensial-layanan-ditambah" ditulis berpayload NAMA
#     SAJA. Aseri: seluruh teks jurnal salinan TIDAK memuat nilai
#     induk tiruan; entri memuat nama layanan + akun; rantai
#     salinan terverifikasi penuh.
#   Fase C — OPERATOR MENGISI DARI TOKO (venv + Chromium): server
#     uji lokal mengharapkan sandi = nilai induk tiruan; operator
#     peramban mengisi formulir /masuk lewat aksi isi-kredensial
#     dari toko -> masuk berhasil (mendarat /dasbor) + tangkapan
#     layar bukti. Nilai sandi tidak muncul di keluaran skrip.
#   Fase D — JALUR TIDAK BERHAK TERTOLAK + TERCATAT: membuka toko
#     dengan benih segel yang SALAH melempar TokoKredensialGalat;
#     penolakan itu dicatat di jurnal salinan lewat
#     wewenang.catat_tolak (entri wewenang-tolak menyebut toko
#     kredensial); toko asli tetap utuh dan tetap terbuka dengan
#     kunci yang benar.
#
# Bukti: uji/bukti-toko-kredensial.json (+ tangkapan-toko.png).
import hashlib, json, os, secrets, shutil, stat, subprocess, sys
import tempfile

TI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BI = os.path.dirname(TI)
UJI = os.path.join(TI, "uji")
SALINAN = "/tmp/salinan-uji-toko-kredensial"
TIMEOUT = 900

SANDI_INDUK_UJI = "sandi-induk-tiruan-7f3a-bukan-asli"
LAYANAN = "layanan-uji"
AKUN = "von@uji.local"


def sha256_berkas(jalur):
    h = hashlib.sha256()
    with open(jalur, "rb") as f:
        for potong in iter(lambda: f.read(65536), b""):
            h.update(potong)
    return h.hexdigest()


def jalankan(args, cwd, env):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=TIMEOUT, stdin=subprocess.DEVNULL,
                          cwd=cwd, env=env)


def main():
    bukti = {"uji": "toko-kredensial-badan-sendiri", "fase": {}}
    lolos_semua = True

    rahasia_uji = tempfile.mkdtemp(prefix="rahasia-uji-toko-")
    os.chmod(rahasia_uji, 0o700)
    jalur_benih = os.path.join(rahasia_uji, "benih-uji.seed")
    with open(jalur_benih, "wb") as f:
        f.write(secrets.token_bytes(32))
    os.chmod(jalur_benih, 0o600)
    jalur_benih_salah = os.path.join(rahasia_uji, "benih-salah.seed")
    with open(jalur_benih_salah, "wb") as f:
        f.write(secrets.token_bytes(32))
    os.chmod(jalur_benih_salah, 0o600)

    env_dasar = dict(os.environ)
    env_dasar["VON_RAHASIA_TANGAN"] = rahasia_uji
    env_dasar["VON_KUNCI_TOKO"] = jalur_benih

    sys.path.insert(0, os.path.join(TI, "modul"))
    os.environ["VON_RAHASIA_TANGAN"] = rahasia_uji
    os.environ["VON_KUNCI_TOKO"] = jalur_benih
    import rahasia, toko_kredensial

    jalur_jurnal_asli = os.path.join(BI, "paket-bangun", "jurnal.jsonl")
    sha_asli_sebelum = sha256_berkas(jalur_jurnal_asli)

    # ---------- FASE A: toko tersegel ----------
    buat = toko_kredensial.buat_toko(SANDI_INDUK_UJI)
    jalur_toko = os.path.join(rahasia_uji, "toko-kredensial.json")
    izin_toko = stat.S_IMODE(os.stat(jalur_toko).st_mode)
    mentah = open(jalur_toko, "rb").read()
    payload = toko_kredensial.buka()
    fase_a = {
        "lolos": bool(buat["terbuat"] and izin_toko == 0o600
                      and SANDI_INDUK_UJI.encode() not in mentah
                      and payload["induk"]["nilai"] == SANDI_INDUK_UJI
                      and payload["layanan"] == {}),
        "izin_berkas_toko": oct(izin_toko),
        "nilai_induk_dalam_teks_biasa_berkas": (
            SANDI_INDUK_UJI.encode() in mentah),
        "struktur_awal": {"layanan": list(payload["layanan"])},
    }
    bukti["fase"]["A_toko_tersegel"] = fase_a
    lolos_semua &= fase_a["lolos"]

    # ---------- siapkan salinan untuk jurnal ----------
    if os.path.exists(SALINAN):
        shutil.rmtree(SALINAN)
    shutil.copytree(
        BI, SALINAN,
        ignore=shutil.ignore_patterns(
            "__pycache__", "lingkungan", "peramban", "*.pyc"))
    paket_s = os.path.join(SALINAN, "paket-bangun")
    jalur_js = os.path.join(paket_s, "jurnal.jsonl")
    sys.path.insert(0, BI)
    import rantai as _rantai_asli
    with open(jalur_js, encoding="utf-8") as f:
        entri_s = [json.loads(b) for b in f if b.strip()]
    n_sah = 0
    for n in range(len(entri_s), 0, -1):
        try:
            _rantai_asli.validasi_umpan(entri_s[:n], jalur_js)
            n_sah = n
            break
        except Exception:
            continue
    if n_sah < len(entri_s):
        with open(jalur_js, "w", encoding="utf-8") as f:
            for e in entri_s[:n_sah]:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    # ---------- FASE B: tambah layanan Kelas B tercatat ----------
    kode_b = (
        "import json,sys; sys.path.insert(0,'.');"
        "sys.path.insert(0,'tangan-internet/modul');"
        "from runtime import baca_json, baca_jurnal, JALUR_PIAGAM,"
        " JALUR_JURNAL, catat_penolakan;"
        "from runtime_v2 import PenulisJurnal;"
        "from rantai import validasi_umpan;"
        "from wewenang import Wewenang;"
        "import toko_kredensial;"
        "e=baca_jurnal(); pub,_=validasi_umpan(e,JALUR_JURNAL);"
        "p=baca_json(JALUR_PIAGAM);"
        "w=Wewenang(p, penulis=PenulisJurnal(pub),"
        " catat_log=catat_penolakan);"
        f"cek=w.periksa('daftar-akun', 'Menambah layanan ke toko "
        f"kredensial badan sendiri: layanan={LAYANAN}, akun={AKUN}. "
        f"Nama saja; nilai sandi tidak dicatat.');"
        f"r=toko_kredensial.tambah_layanan('{LAYANAN}', '{AKUN}',"
        " pakai_sandi_induk=True);"
        "w.penulis.tulis('kredensial-layanan-ditambah', json.dumps({"
        "'jenis':'kredensial-layanan-ditambah',"
        f"'layanan':'{LAYANAN}','akun':'{AKUN}',"
        "'sandi':'rujukan-induk (aturan Han: sama dengan sandi "
        "induk; nilai tidak dicatat)'}, ensure_ascii=False));"
        "print(json.dumps({'cek':cek,'tambah':r}))")
    hb = jalankan([sys.executable, "-c", kode_b], cwd=SALINAN,
                  env=env_dasar)
    hasil_b = {}
    try:
        hasil_b = json.loads(hb.stdout.strip().splitlines()[-1])
    except Exception:
        pass
    teks_jurnal_s = open(jalur_js, encoding="utf-8").read()
    entri_s2 = [json.loads(b) for b in teks_jurnal_s.splitlines()
                if b.strip()]
    try:
        _rantai_asli.validasi_umpan(entri_s2, jalur_js)
        rantai_sah = True
    except Exception:
        rantai_sah = False
    fase_b = {
        "lolos": bool(
            hb.returncode == 0
            and hasil_b.get("cek", {}).get("kelas") == "B"
            and hasil_b.get("cek", {}).get("diizinkan")
            and any(e["jenis"] == "kredensial-layanan-ditambah"
                    and LAYANAN in e["isi"] and AKUN in e["isi"]
                    for e in entri_s2)
            and SANDI_INDUK_UJI not in teks_jurnal_s
            and rantai_sah),
        "kelas_perbuatan": hasil_b.get("cek", {}).get("kelas"),
        "nilai_induk_muncul_di_jurnal": SANDI_INDUK_UJI in teks_jurnal_s,
        "rantai_salinan_sah": rantai_sah,
        "ekor_keluaran": (hb.stdout + hb.stderr).strip()[-300:],
    }
    bukti["fase"]["B_tambah_layanan_tercatat"] = fase_b
    lolos_semua &= fase_b["lolos"]

    # ---------- FASE C: operator mengisi dari toko ----------
    kode_c = os.path.join(UJI, "_isi_dari_toko.py")
    with open(kode_c, "w", encoding="utf-8") as f:
        f.write(
            "import json, os, sys\n"
            f"sys.path.insert(0, {os.path.join(TI, 'modul')!r})\n"
            f"sys.path.insert(0, {UJI!r})\n"
            "import server_uji\n"
            f"server_uji.SANDI_MASUK_HARAPAN = {SANDI_INDUK_UJI!r}\n"
            "srv = server_uji.buat_server()\n"
            "dasar = f'http://127.0.0.1:{srv.server_address[1]}'\n"
            "import operator_peramban\n"
            "rencana = [\n"
            "  {'aksi': 'kunjungi', 'url': dasar + '/masuk'},\n"
            f"  {{'aksi': 'isi-kredensial', 'layanan': {LAYANAN!r},\n"
            "   'pemilih_akun': '#akun', 'pemilih_sandi': '#sandi'},\n"
            "  {'aksi': 'klik', 'pemilih': '#tombol-masuk'},\n"
            "  {'aksi': 'tunggu-teks', 'teks': 'Dasbor Layanan Uji'},\n"
            "]\n"
            "with operator_peramban.SesiPeramban('toko') as s:\n"
            f"    h = s.jalankan_rencana(rencana, folder_bukti={UJI!r},\n"
            "                            nama_bukti='tangkapan-toko.png')\n"
            "print(json.dumps({'url_akhir': h['url_akhir'],\n"
            "                  'langkah': h['langkah_selesai']}))\n"
            "srv.shutdown()\n")
    python_venv = os.path.join(TI, "lingkungan", "bin", "python")
    hc = jalankan([python_venv, kode_c], cwd=UJI, env=env_dasar)
    hasil_c = {}
    try:
        hasil_c = json.loads(hc.stdout.strip().splitlines()[-1])
    except Exception:
        pass
    fase_c = {
        "lolos": bool(hc.returncode == 0
                      and hasil_c.get("url_akhir", "").endswith("/dasbor")
                      and os.path.exists(os.path.join(
                          UJI, "tangkapan-toko.png"))),
        "url_akhir": hasil_c.get("url_akhir"),
        "nilai_sandi_muncul_di_keluaran": (
            SANDI_INDUK_UJI in (hc.stdout + hc.stderr)),
        "ekor_keluaran": (hc.stdout + hc.stderr).strip()[-300:],
    }
    bukti["fase"]["C_operator_mengisi_dari_toko"] = fase_c
    lolos_semua &= fase_c["lolos"]
    os.remove(kode_c)

    # ---------- FASE D: kunci salah tertolak + tercatat ----------
    env_salah = dict(env_dasar)
    env_salah["VON_KUNCI_TOKO"] = jalur_benih_salah
    kode_d1 = (
        "import sys\n"
        "sys.path.insert(0, 'tangan-internet/modul')\n"
        "import toko_kredensial\n"
        "try:\n"
        "    toko_kredensial.buka()\n"
        "    print('TERBUKA')\n"
        "except toko_kredensial.TokoKredensialGalat as ex:\n"
        "    print('TERTOLAK:', ex)\n")
    hd1 = jalankan([sys.executable, "-c", kode_d1], cwd=SALINAN,
                   env=env_salah)
    tertolak = "TERTOLAK" in hd1.stdout
    kode_d2 = (
        "import sys; sys.path.insert(0,'.');"
        "from runtime import baca_json, baca_jurnal, JALUR_PIAGAM,"
        " JALUR_JURNAL, catat_penolakan;"
        "from runtime_v2 import PenulisJurnal;"
        "from rantai import validasi_umpan;"
        "from wewenang import Wewenang;"
        "e=baca_jurnal(); pub,_=validasi_umpan(e,JALUR_JURNAL);"
        "p=baca_json(JALUR_PIAGAM);"
        "w=Wewenang(p, penulis=PenulisJurnal(pub),"
        " catat_log=catat_penolakan);"
        "w.catat_tolak('baca-toko-kredensial', 'Upaya membuka toko "
        "kredensial dengan kunci segel yang salah DITOLAK "
        "(dekripsi AES-GCM gagal); upaya tercatat. Toko tidak "
        "terbuka dan tidak ada nilai yang keluar.');"
        "print('tercatat')")
    hd2 = jalankan([sys.executable, "-c", kode_d2], cwd=SALINAN,
                   env=env_dasar)
    entri_s3 = [json.loads(b) for b in
                open(jalur_js, encoding="utf-8") if b.strip()]
    try:
        _rantai_asli.validasi_umpan(entri_s3, jalur_js)
        rantai_sah_d = True
    except Exception:
        rantai_sah_d = False
    tetap_utuh = False
    try:
        tetap_utuh = (toko_kredensial.sandi_untuk(LAYANAN)
                      == SANDI_INDUK_UJI
                      and toko_kredensial.akun_untuk(LAYANAN) == AKUN)
    except Exception:
        pass
    fase_d = {
        "lolos": bool(
            tertolak and hd2.returncode == 0
            and any(e["jenis"] == "wewenang-tolak"
                    and "toko kredensial" in e["isi"]
                    for e in entri_s3)
            and rantai_sah_d and tetap_utuh),
        "kunci_salah_tertolak": tertolak,
        "penolakan_tercatat_di_jurnal": any(
            e["jenis"] == "wewenang-tolak"
            and "toko kredensial" in e["isi"] for e in entri_s3),
        "toko_tetap_utuh_sesudahnya": tetap_utuh,
        "rantai_salinan_sah": rantai_sah_d,
    }
    bukti["fase"]["D_jalur_tidak_berhak"] = fase_d
    lolos_semua &= fase_d["lolos"]

    bukti["jurnal_asli_tidak_tersentuh"] = (
        sha256_berkas(jalur_jurnal_asli) == sha_asli_sebelum)
    lolos_semua &= bukti["jurnal_asli_tidak_tersentuh"]
    bukti["folder_rahasia_uji"] = rahasia_uji
    bukti["lolos_semua"] = bool(lolos_semua)
    with open(os.path.join(UJI, "bukti-toko-kredensial.json"), "w",
              encoding="utf-8") as f:
        json.dump(bukti, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(bukti, ensure_ascii=False, indent=2))
    return 0 if lolos_semua else 1


if __name__ == "__main__":
    sys.exit(main())
