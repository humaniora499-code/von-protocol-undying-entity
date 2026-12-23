# Runtime Badan Internet Von — satu siklus bangun per larian proses:
#   bangun -> periksa saklar mati (piagam) -> verifikasi rantai jurnal
#   sendiri -> baca keadaan -> berpikir lewat backend yang bisa ditukar
#   (anggaran piagam ditegakkan) -> tulis entri jurnal bertanda tangan
#   sendiri (format v2) -> simpan keadaan -> tidur (proses keluar).
#
# Kode keluar: 0 sukses; 4 saklar mati aktif (penolakan tercatat);
# 5 anggaran terlampaui; 3 rantai rusak; 2 piagam/keadaan tidak sah;
# 8 kunci sesi dipegang proses runtime lain (anti dua penulis —
# insiden cabang seq 741, 24 Des 2026).
import json, os, sys, datetime

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
import jam_logis
import kunci_sesi
from rantai import (hash_entri, tanda_entri, kunci_dari_benih,
                    validasi_umpan, validasi_umpan_lengkap, RantaiRusak)
from backend_model import pilih_backend

PAKET = os.path.join(DIREKTORI, "paket-bangun")
JALUR_KUNCI = os.path.join(PAKET, "kunci", "badan-internet.seed")
JALUR_JURNAL = os.path.join(PAKET, "jurnal.jsonl")
JALUR_PIAGAM = os.path.join(PAKET, "charter.json")
JALUR_KEADAAN = os.path.join(PAKET, "keadaan.json")
JALUR_HLC = os.path.join(PAKET, "hlc.json")
JALUR_DENYUT = os.path.join(PAKET, "denyut.json")
JALUR_LOG_TOLAK = os.path.join(PAKET, "catatan-penolakan.log")
BADAN = "von-badan-internet"
AWALAN = "vbi"


def tz_jst():
    return datetime.timezone(datetime.timedelta(hours=9))


def sekarang():
    return datetime.datetime.now(tz_jst())


def baca_json(jalur):
    with open(jalur, encoding="utf-8") as f:
        return json.load(f)


def baca_jurnal():
    entri = []
    with open(JALUR_JURNAL, encoding="utf-8") as f:
        for baris in f:
            if baris.strip():
                entri.append(json.loads(baris))
    return entri


def catat_penolakan(alasan):
    baris = (f"{sekarang().isoformat(timespec='seconds')} PENOLAKAN: {alasan}\n")
    with open(JALUR_LOG_TOLAK, "a", encoding="utf-8") as f:
        f.write(baris)
    return baris.strip()


def siklus(nama_backend=None):
    # 0. KUNCI SESI ANTI DUA PENULIS — sama seperti runtime v2:
    #    satu paket bangun, satu proses penulis pada satu waktu.
    pegangan_sesi = kunci_sesi.pegang()
    if pegangan_sesi is None:
        info = kunci_sesi.info_pemegang() or {}
        pesan = catat_penolakan(
            "siklus kedua DITOLAK oleh kunci sesi anti dua penulis: "
            f"paket bangun sedang ditulis proses lain (pid "
            f"{info.get('pid', '?')}, sejak {info.get('sejak', '?')}); "
            "siklus ini tidak menulis jurnal/keadaan apa pun.")
        print(pesan)
        return 8

    # 1. BACA PIAGAM + PERIKSA SAKLAR MATI — sebelum pekerjaan apa pun.
    piagam = baca_json(JALUR_PIAGAM)
    if piagam.get("badan") != BADAN:
        print("piagam bukan milik badan ini; menolak bangun.", file=sys.stderr)
        return 2
    if piagam["saklar_mati"].get("aktif"):
        pesan = catat_penolakan(
            "saklar mati aktif pada piagam; runtime menolak bekerja "
            "(tidak menulis jurnal, tidak mengubah keadaan).")
        print(pesan)
        return 4

    # 2. VERIFIKASI RANTAI JURNAL SENDIRI — sebelum berpikir.
    #    ROTASI KUNCI: yang dicocokkan dengan benih privat adalah
    #    kunci AKTIF (genesis, atau kunci hasil rotasi terakhir yang
    #    terverifikasi), bukan lagi selalu kunci genesis.
    entri = baca_jurnal()
    try:
        hasil = validasi_umpan_lengkap(entri, JALUR_JURNAL)
        kunci_publik = hasil["kunci_aktif"]
        seq_ekor, hash_ekor = hasil["seq_ekor"], hasil["hash_ekor"]
    except RantaiRusak as ex:
        print(f"rantai rusak: {ex}", file=sys.stderr)
        return 3
    terakhir = entri[-1]
    assert terakhir["seq"] == seq_ekor and hash_entri(terakhir) == hash_ekor

    # 3. BACA KEADAAN.
    keadaan = baca_json(JALUR_KEADAAN)
    siklus_ke = keadaan["siklus_selesai"] + 1

    # 4. BERPIKIR lewat backend yang bisa ditukar + tegakkan anggaran nol.
    backend = pilih_backend(nama_backend or piagam.get("backend_bawaan"))
    batas = float(piagam["anggaran"]["batas_per_siklus"])
    estimasi = backend.estimasi_biaya_per_panggilan
    if estimasi is None or estimasi > batas:
        pesan = catat_penolakan(
            f"backend {backend.nama} berestimasi biaya {estimasi} melampaui "
            f"anggaran per siklus {batas}; siklus ditolak sebelum berpikir.")
        print(pesan)
        return 5
    konteks = {
        "badan": BADAN,
        "siklus_ke": siklus_ke,
        "entri_terakhir": {
            "id": terakhir["id"], "seq": terakhir["seq"],
            "hash": hash_ekor, "isi": terakhir["isi"],
        },
        "keadaan": keadaan,
    }
    hasil = backend.berpikir(konteks)
    if float(hasil["estimasi_biaya"]) > batas:
        pesan = catat_penolakan(
            f"hasil berpikir backend {backend.nama} berbiaya "
            f"{hasil['estimasi_biaya']} melampaui anggaran {batas}; entri tidak ditulis.")
        print(pesan)
        return 5

    # 5. TULIS ENTRI JURNAL BERTANDA TANGAN SENDIRI (format v2).
    benih = open(JALUR_KUNCI, "rb").read()
    priv, pub = kunci_dari_benih(benih)
    import base64
    if base64.b64encode(pub).decode("ascii") != kunci_publik:
        print("kunci privat tidak cocok dengan kunci aktif jurnal "
              "(genesis atau hasil rotasi terakhir); menolak menulis.",
              file=sys.stderr)
        return 2
    now = sekarang()
    e = {
        "v": 2,
        "id": now.strftime("%Y%m%dT%H%M%S") + f"-{AWALAN}-v2-{seq_ekor + 1}",
        "ts": now.isoformat(timespec="seconds"),
        "badan": BADAN,
        "jenis": "catatan-kerja",
        "isi": hasil["teks"],
        "seq": seq_ekor + 1,
        "prev": hash_ekor,
        "hlc": jam_logis.tick(JALUR_HLC),
    }
    e["tanda"] = tanda_entri(e, priv)
    with open(JALUR_JURNAL, "a", encoding="utf-8") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")

    # 6. SIMPAN KEADAAN, lalu tidur (proses keluar).
    keadaan["siklus_selesai"] = siklus_ke
    keadaan["entri_terakhir_id"] = e["id"]
    keadaan["entri_terakhir_hash"] = hash_entri(e)
    keadaan["waktu_bangun_terakhir"] = e["ts"]
    keadaan["status"] = "tidur"
    tmp = JALUR_KEADAAN + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(keadaan, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, JALUR_KEADAAN)

    print(json.dumps({
        "siklus": siklus_ke,
        "backend": backend.nama,
        "entri_baru": e["id"],
        "hash_entri_baru": hash_entri(e),
        "prev": e["prev"],
        "biaya": hasil["estimasi_biaya"],
    }, ensure_ascii=False, indent=2))
    return 0


def verifikasi():
    entri = baca_jurnal()
    hasil = validasi_umpan_lengkap(entri, JALUR_JURNAL)
    print(json.dumps({
        "rantai_sah": True,
        "jumlah_entri": len(entri),
        "seq_ekor": hasil["seq_ekor"],
        "hash_ekor": hasil["hash_ekor"],
        "kunci_publik": hasil["kunci_genesis"],
        "kunci_aktif": hasil["kunci_aktif"],
        "jumlah_rotasi": hasil["jumlah_rotasi"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--verifikasi":
        try:
            sys.exit(verifikasi())
        except RantaiRusak as ex:
            print(f"rantai rusak: {ex}", file=sys.stderr)
            sys.exit(3)
    backend = None
    if len(sys.argv) > 2 and sys.argv[1] == "--backend":
        backend = sys.argv[2]
    sys.exit(siklus(backend))
