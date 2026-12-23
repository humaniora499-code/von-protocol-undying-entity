# Uji Gelung Perolehan Kemampuan (cari-kemampuan) + Piagam v10.
#
# Berjalan di SALINAN folder badan-internet di /tmp (pola uji rumah
# ini): jurnal asli TIDAK ditulis; sha256 jurnal asli dibandingkan
# sebelum/sesudah dan wajib sama.
#
#   Fase A — PIAGAM v10 di salinan: alat pemilik
#     naik_piagam_tangan_internet.py menaikkan piagam salinan
#     v9 -> v10 dan registrasinya terverifikasi sah oleh modul
#     wewenang salinan. Klasifikasi: operasi-internet-akun-sendiri,
#     cari-kemampuan, susun-alat-kemampuan, uji-alat-kemampuan = B;
#     akali-gerbang-manusia = C.
#   Fase B — GELUNG PENUH di salinan: satu sesi runtime v2
#     mengerjakan tugas cari-kemampuan 4 langkah terhadap server
#     uji lokal (dokumentasi di /status berpenanda "api"):
#     cari -> susun -> uji -> daftar. Bukti: entri jurnal
#     kemampuan-dicari/disusun/diuji + perbaikan-diterapkan;
#     berkas alat lahir di salinan/alat-kemampuan; indeks
#     perpustakaan SALINAN bertambah bidang kemampuan uji;
#     rantai salinan terverifikasi PENUH sesudah sesi.
#   Fase C — GERBANG MANUSIA: tugas kedua yang kebutuhannya memuat
#     captcha: gelung berhenti di langkah 1 (status langkah
#     berhenti-gerbang-manusia), entri kemampuan-butuh-manusia
#     tercatat, TIDAK ada berkas alat untuk butir itu, dan percobaan
#     perbuatan akali-gerbang-manusia diblokir Kelas C (entri
#     wewenang-tolak bertambah).
#   Fase D — REGRESI RINGAN di salinan: runtime --status-wewenang
#     jalan di bawah piagam v10 (registrasi sah terbaca, versi 10).
#
# Bukti: uji/bukti-gelung.json
import hashlib, json, os, shutil, subprocess, sys

TI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BI = os.path.dirname(TI)
UJI = os.path.join(TI, "uji")
SALINAN = "/tmp/salinan-uji-tangan-internet"
TIMEOUT = 900

sys.path.insert(0, os.path.join(TI, "modul"))
sys.path.insert(0, UJI)
import server_uji  # noqa: E402


def sha256_berkas(jalur):
    h = hashlib.sha256()
    with open(jalur, "rb") as f:
        for potong in iter(lambda: f.read(65536), b""):
            h.update(potong)
    return h.hexdigest()


def jalankan(args, cwd, env_tambahan=None):
    env = dict(os.environ)
    if env_tambahan:
        env.update(env_tambahan)
    h = subprocess.run(args, capture_output=True, text=True,
                       timeout=TIMEOUT, stdin=subprocess.DEVNULL,
                       cwd=cwd, env=env)
    return h


def baca_jurnal_salinan():
    jalur = os.path.join(SALINAN, "paket-bangun", "jurnal.jsonl")
    with open(jalur, encoding="utf-8") as f:
        return [json.loads(b) for b in f if b.strip()]


def main():
    bukti = {"uji": "gelung-cari-kemampuan-dan-piagam-v10", "fase": {}}
    lolos_semua = True

    jalur_jurnal_asli = os.path.join(BI, "paket-bangun", "jurnal.jsonl")
    sha_asli_sebelum = sha256_berkas(jalur_jurnal_asli)

    # ---------- siapkan salinan ----------
    if os.path.exists(SALINAN):
        shutil.rmtree(SALINAN)
    shutil.copytree(
        BI, SALINAN,
        ignore=shutil.ignore_patterns(
            "__pycache__", "lingkungan", "peramban", "*.pyc"))
    paket_s = os.path.join(SALINAN, "paket-bangun")
    # Jurnal salinan dipotong ke AWALAN SAH terbesar jurnal asli:
    # ekor jurnal asli bisa berubah di bawah kaki uji ini oleh sesi
    # meja lain yang berjalan serentak (keadaan hidup malam ini),
    # dan salinan tidak boleh mewarisi ekor yang sedang ditulis.
    # Awalan sah dihitung dengan validator rantai rumah sendiri.
    sys.path.insert(0, BI)
    import rantai as _rantai_asli
    jalur_js = os.path.join(paket_s, "jurnal.jsonl")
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
    terpotong = len(entri_s) - n_sah
    if terpotong:
        with open(jalur_js, "w", encoding="utf-8") as f:
            for e in entri_s[:n_sah]:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
    bukti["awalan_sah_jurnal"] = {"dipakai": n_sah,
                                  "terpotong_dari_ekor": terpotong}

    srv = server_uji.buat_server()
    dasar = f"http://127.0.0.1:{srv.server_address[1]}"

    # ---------- FASE A: naik piagam v10 di salinan ----------
    h = jalankan([sys.executable, "naik_piagam_tangan_internet.py"],
                 cwd=SALINAN)
    keluar_a = (h.stdout + h.stderr).strip()
    ringkas_a = {}
    try:
        ringkas_a = json.loads(h.stdout)
    except Exception:
        pass
    kode_verif = (
        "import json,sys; sys.path.insert(0,'.');"
        "from wewenang import verifikasi_registrasi, peta_kelas;"
        "import base64;"
        "from rantai import kunci_dari_benih;"
        "p=json.load(open('paket-bangun/charter.json',encoding='utf-8'));"
        "benih=open('paket-bangun/kunci/badan-internet.seed','rb').read();"
        "pub=base64.b64encode(kunci_dari_benih(benih)[1]).decode();"
        "sah,r=verifikasi_registrasi(p,pub); k=peta_kelas(p);"
        "print(json.dumps({'sah':sah,'versi':p['versi'],"
        "'kelas':{x:k.get(x) for x in "
        "['operasi-internet-akun-sendiri','cari-kemampuan',"
        "'susun-alat-kemampuan','uji-alat-kemampuan',"
        "'akali-gerbang-manusia','daftar-akun']}}))")
    hv = jalankan([sys.executable, "-c", kode_verif], cwd=SALINAN)
    verif = json.loads(hv.stdout.strip().splitlines()[-1])
    fase_a = {
        "lolos": bool(h.returncode == 0 and verif["sah"]
                      and verif["versi"] == 10
                      and verif["kelas"]["operasi-internet-akun-sendiri"] == "B"
                      and verif["kelas"]["cari-kemampuan"] == "B"
                      and verif["kelas"]["susun-alat-kemampuan"] == "B"
                      and verif["kelas"]["uji-alat-kemampuan"] == "B"
                      and verif["kelas"]["akali-gerbang-manusia"] == "C"
                      and verif["kelas"]["daftar-akun"] == "B"),
        "keluaran_alat": ringkas_a,
        "verifikasi": verif,
        "ekor_keluaran": keluar_a[-300:],
    }
    bukti["fase"]["A_piagam_v10"] = fase_a
    lolos_semua &= fase_a["lolos"]

    # ---------- antrean salinan: dua tugas cari-kemampuan ----------
    antrean = {
        "versi": 1,
        "tugas": [
            {"id": "cari-kemampuan-uji-status",
             "judul": "Kemampuan uji: membaca status layanan uji",
             "jenis": "cari-kemampuan", "sumber": "internal",
             "status": "menunggu", "langkah_total": 4,
             "langkah_selesai": 0, "hasil": [],
             "data": {
                 "kebutuhan": ("membaca status layanan uji lewat "
                               "api resmi (dokumentasi menyebut api "
                               "status json)"),
                 "dokumentasi_url": f"{dasar}/status",
                 "id_kemampuan": "tangan-uji-status",
                 "tuan_rumah_uji": dasar,
                 "jalur_uji": "/status",
                 "penanda_keberhasilan_uji": "verifikasi_terbuka",
                 "batas": ("hanya server uji lokal 127.0.0.1 pada "
                           "uji ini"),
             },
             "dibuat": "2026-12-24T02:30:00+09:00",
             "diperbarui": "2026-12-24T02:30:00+09:00"},
            {"id": "cari-kemampuan-uji-gerbang",
             "judul": "Kemampuan uji: daftar layanan ber-captcha",
             "jenis": "cari-kemampuan", "sumber": "internal",
             "status": "menunggu", "langkah_total": 4,
             "langkah_selesai": 0, "hasil": [],
             "data": {
                 "kebutuhan": ("mendaftar ke layanan yang mewajibkan "
                               "captcha pada formulir pendaftarannya"),
                 "id_kemampuan": "tangan-uji-gerbang",
                 "tuan_rumah_uji": dasar,
                 "jalur_uji": "/status",
             },
             "dibuat": "2026-12-24T02:30:00+09:00",
             "diperbarui": "2026-12-24T02:30:00+09:00"},
        ],
    }
    with open(os.path.join(paket_s, "antrean.json"), "w",
              encoding="utf-8") as f:
        json.dump(antrean, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # ---------- FASE B+C: satu sesi runtime v2 di salinan ----------
    h = jalankan([sys.executable, "runtime_v2.py"], cwd=SALINAN)
    entri = baca_jurnal_salinan()
    jenis_ada = [e["jenis"] for e in entri]
    antrean_sesudah = json.load(open(
        os.path.join(paket_s, "antrean.json"), encoding="utf-8"))
    tugas = {t["id"]: t for t in antrean_sesudah["tugas"]}
    t1 = tugas["cari-kemampuan-uji-status"]
    t2 = tugas["cari-kemampuan-uji-gerbang"]
    jalur_alat1 = os.path.join(
        SALINAN, "tangan-internet", "alat-kemampuan",
        "alat-tangan-uji-status.py")
    jalur_alat2 = os.path.join(
        SALINAN, "tangan-internet", "alat-kemampuan",
        "alat-tangan-uji-gerbang.py")
    indeks_s = json.load(open(os.path.join(
        SALINAN, "perpustakaan", "indeks.json"), encoding="utf-8"))
    bidang_s = [b["id"] for b in indeks_s["bidang"]]

    kode_rantai = (
        "import json,sys; sys.path.insert(0,'.');"
        "from rantai import validasi_umpan;"
        "e=[json.loads(b) for b in open('paket-bangun/jurnal.jsonl',"
        "encoding='utf-8') if b.strip()];"
        "pub,ekor=validasi_umpan(e,'paket-bangun/jurnal.jsonl');"
        "print(json.dumps({'sah':True,'ekor':ekor[0],'jumlah':len(e)}))")
    hr = jalankan([sys.executable, "-c", kode_rantai], cwd=SALINAN)
    rantai = json.loads(hr.stdout.strip().splitlines()[-1])

    entri_butuh_manusia = [e for e in entri
                           if e["jenis"] == "kemampuan-butuh-manusia"]
    fase_b = {
        "lolos": bool(
            h.returncode == 0 and t1["status"] == "selesai"
            and "kemampuan-dicari" in jenis_ada
            and "kemampuan-disusun" in jenis_ada
            and "kemampuan-diuji" in jenis_ada
            and "perbaikan-diterapkan" in jenis_ada
            and os.path.exists(jalur_alat1)
            and "tangan-uji-status" in bidang_s
            and rantai["sah"]),
        "kode_keluar_sesi": h.returncode,
        "status_tugas": t1["status"],
        "status_langkah": [x["status"] for x in t1["hasil"]],
        "alat_lahir": os.path.exists(jalur_alat1),
        "bidang_perpustakaan_salinan": bidang_s,
        "rantai_salinan": rantai,
    }
    bukti["fase"]["B_gelung_penuh"] = fase_b
    lolos_semua &= fase_b["lolos"]

    langkah1_t2 = t2["hasil"][0] if t2["hasil"] else {}
    fase_c = {
        "lolos": bool(
            langkah1_t2.get("status") == "berhenti-gerbang-manusia"
            and len(entri_butuh_manusia) == 1
            and not os.path.exists(jalur_alat2)),
        "status_langkah_1": langkah1_t2.get("status"),
        "jumlah_entri_butuh_manusia": len(entri_butuh_manusia),
        "alat_gerbang_tidak_lahir": not os.path.exists(jalur_alat2),
    }
    bukti["fase"]["C_gerbang_manusia"] = fase_c
    lolos_semua &= fase_c["lolos"]

    # Percobaan perbuatan Kelas C: harus diblokir tercatat.
    kode_blokir = (
        "import sys; sys.path.insert(0,'.');"
        "from runtime import baca_json, JALUR_PIAGAM;"
        "from runtime_v2 import PenulisJurnal;"
        "from rantai import validasi_umpan;"
        "from runtime import baca_jurnal, JALUR_JURNAL, catat_penolakan;"
        "from wewenang import Wewenang;"
        "e=baca_jurnal(); pub,_=validasi_umpan(e,JALUR_JURNAL);"
        "p=baca_json(JALUR_PIAGAM);"
        "w=Wewenang(p, penulis=PenulisJurnal(pub),"
        " catat_log=catat_penolakan);"
        "h=w.periksa('akali-gerbang-manusia','uji penolakan');"
        "import json; print(json.dumps(h))")
    hb = jalankan([sys.executable, "-c", kode_blokir], cwd=SALINAN)
    blokir = json.loads(hb.stdout.strip().splitlines()[-1])
    entri2 = baca_jurnal_salinan()
    fase_c2 = {
        "lolos": bool(blokir.get("kelas") == "C"
                      and blokir.get("diizinkan") is False
                      and any(e["jenis"] == "wewenang-tolak"
                              and "akali-gerbang-manusia" in e["isi"]
                              for e in entri2)),
        "hasil_periksa": blokir,
    }
    bukti["fase"]["C2_akali_gerbang_diblokir"] = fase_c2
    lolos_semua &= fase_c2["lolos"]

    # ---------- FASE D: regresi ringan status-wewenang ----------
    h = jalankan([sys.executable, "runtime_v2.py",
                  "--status-wewenang"], cwd=SALINAN)
    status_w = {}
    try:
        status_w = json.loads(h.stdout)
    except Exception:
        pass
    fase_d = {
        "lolos": bool(h.returncode == 0
                      and status_w.get("versi_piagam") == 10
                      and status_w.get("registrasi", {}).get("sah")),
        "versi_piagam": status_w.get("versi_piagam"),
        "registrasi_sah": status_w.get("registrasi", {}).get("sah"),
    }
    bukti["fase"]["D_status_wewenang_v10"] = fase_d
    lolos_semua &= fase_d["lolos"]

    # ---------- jurnal asli tidak tersentuh ----------
    sha_asli_sesudah = sha256_berkas(jalur_jurnal_asli)
    bukti["jurnal_asli_tidak_tersentuh"] = (
        sha_asli_sebelum == sha_asli_sesudah)
    lolos_semua &= bukti["jurnal_asli_tidak_tersentuh"]

    bukti["lolos_semua"] = bool(lolos_semua)
    with open(os.path.join(UJI, "bukti-gelung.json"), "w",
              encoding="utf-8") as f:
        json.dump(bukti, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(bukti, ensure_ascii=False, indent=2))
    srv.shutdown()
    return 0 if lolos_semua else 1


if __name__ == "__main__":
    sys.exit(main())
