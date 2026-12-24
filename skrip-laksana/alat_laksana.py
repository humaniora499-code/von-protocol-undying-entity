# Alat bersama skrip-laksana Badan Internet Von.
#
# Dipakai semua skrip di folder skrip-laksana/ (organ pelaksana,
# modul pelaksana.py). Prinsip yang tidak bisa ditawar:
#   - Nilai rahasia (token toko, token env, benih) TIDAK PERNAH
#     dicetak: semua keluaran skrip melewati saring() yang
#     mengganti nilai rahasia yang dikenal dengan '***'.
#   - Bukti dicetak sebagai baris "BUKTI: ..." dan vonis akhir
#     sebagai satu baris "HASIL: OK" / "HASIL: GAGAL <alasan>" /
#     "HASIL: TERTAHAN <gerbang>"; pelaksana membaca baris-baris
#     itu untuk entri jurnal hasil-laksana.
#   - Kode keluar: 0 = OK, 1 = GAGAL, 3 = TERTAHAN (gerbang atau
#     ketergantungan belum terpenuhi; bukan kegagalan pekerjaan).
import base64, hashlib, json, os, sys, urllib.error, urllib.request

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
AKAR_PAKET = os.path.dirname(DIREKTORI)
_MODUL_TANGAN = os.path.join(AKAR_PAKET, "tangan-internet", "modul")
if _MODUL_TANGAN not in sys.path:
    sys.path.insert(0, _MODUL_TANGAN)
if AKAR_PAKET not in sys.path:
    sys.path.insert(0, AKAR_PAKET)

_RAHASIA = set()


def daftar_rahasia(nilai):
    """Daftarkan satu nilai rahasia untuk disaring dari keluaran."""
    if nilai:
        _RAHASIA.add(nilai)


def saring(teks):
    """Ganti setiap nilai rahasia yang dikenal dengan ***."""
    t = str(teks)
    for r in sorted(_RAHASIA, key=len, reverse=True):
        if r:
            t = t.replace(r, "***")
    return t


def bukti(pesan):
    print("BUKTI: " + saring(pesan), flush=True)


def vonis(status, pesan=""):
    print(f"HASIL: {status}" + (f" {saring(pesan)}" if pesan else ""),
          flush=True)


def selesai_ok():
    vonis("OK")
    return 0


def selesai_gagal(alasan):
    vonis("GAGAL", alasan)
    return 1


def selesai_tertahan(gerbang):
    vonis("TERTAHAN", gerbang)
    return 3


def http(metode, url, token=None, kepala_token="PRIVATE-TOKEN",
         data=None, bentuk="form", mentah=False, timeout=60):
    """Panggilan HTTP stdlib. Mengembalikan (status, isi); isi
    bytes bila mentah=True, selain itu teks. Kegagalan jaringan
    melempar pengecualian ke pemanggil (tercatat apa adanya)."""
    req = urllib.request.Request(url, method=metode)
    if token:
        req.add_header(kepala_token, token)
    body = None
    if data is not None:
        if bentuk == "json":
            body = json.dumps(data).encode("utf-8")
            req.add_header("Content-Type", "application/json")
        elif bentuk == "ndjson":
            body = data if isinstance(data, bytes) \
                else data.encode("utf-8")
            req.add_header("Content-Type",
                           "application/x-ndjson")
        else:
            import urllib.parse
            body = urllib.parse.urlencode(data).encode("utf-8")
            req.add_header("Content-Type",
                           "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(req, body, timeout=timeout) as r:
            b = r.read()
            return r.status, (b if mentah else
                              b.decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        b = e.read()
        return e.code, (b if mentah else b.decode("utf-8", "replace"))


def http_json(metode, url, **kw):
    st, isi = http(metode, url, **kw)
    try:
        return st, json.loads(isi)
    except Exception:
        return st, {"_teks": isi[:400]}


def ambil_toko():
    """Modul toko kredensial badan (tangan-internet/modul)."""
    import toko_kredensial as tk
    return tk


def token_toko(layanan):
    """Nilai token satu layanan dari toko tersegel, terdaftar
    untuk penyaringan keluaran. None bila toko/layanan tidak ada
    (pemanggil mencatat TERTAHAN bergantung-segel)."""
    tk = ambil_toko()
    if not tk.ada_toko():
        return None
    try:
        nilai = tk.sandi_untuk(layanan)
    except Exception:
        return None
    daftar_rahasia(nilai)
    return nilai


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def b64(b):
    return base64.b64encode(b).decode("ascii")


def jalur_benih():
    return os.path.join(AKAR_PAKET, "paket-bangun", "kunci",
                        "badan-internet.seed")


def baca_benih_b64():
    """Base64 berkas benih sesi sendiri, berkas-ke-berkas; nilai
    tidak pernah dicetak (terdaftar untuk penyaringan)."""
    with open(jalur_benih(), "rb") as f:
        nilai = b64(f.read())
    daftar_rahasia(nilai)
    return nilai
