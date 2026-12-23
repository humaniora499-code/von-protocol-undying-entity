# Toko Kredensial Badan Sendiri — detail kredensial yang diperbaiki
# atas perintah Han (24 Des 2026, "perbaiki detail").
#
# Masalah yang dibuktikan malam ini: brankas aman rumah tidak bisa
# meminjamkan kata sandi tersimpan lintas layanan secara otomatis
# (kasus Hugging Face: kartu entri tetap muncul di layar Han),
# sehingga operasi badan tersendat di gerbang yang seharusnya bisa
# ia lewati sendiri.
#
# Aturan Han: kata sandi per layanan memakai kata sandi INDUK yang
# sama (kata sandi akun Google humaniora, akun induk badan).
#
# Rancangan toko ini:
#   - Satu berkas tersegel: 'toko-kredensial.json' di folder
#     rahasia (modul rahasia; di luar paket publik, folder 700,
#     berkas 600). Isinya terenkripsi AES-256-GCM; kunci segel
#     diturunkan (HKDF-SHA256) dari benih identitas badan sendiri —
#     berkas toko tanpa kunci badan tidak terbaca, dan upaya
#     membukanya dengan kunci yang salah GAGAL keras (galat
#     dekripsi), bukan terbuka sebagian.
#   - Kata sandi induk tersimpan SEKALI, tersegel, di dalam toko.
#     Layanan yang sandinya sama dengan induk TIDAK menyimpan
#     salinan nilai: entrinya hanya rujukan "induk". Jadi nilai
#     induk tidak berlipat ganda ke mana-mana.
#   - Nilai sandi TIDAK PERNAH dikembalikan selain ke fungsi pakai
#     operator (pengisi formulir / kepala otorisasi), tidak pernah
#     dicetak, tidak pernah ditulis ke jurnal. Yang boleh tercatat
#     di jurnal hanya nama layanan + nama akun.
#   - Penambahan layanan = perbuatan Kelas B tercatat: pemanggil
#     (runtime/uji) membungkus tambah_layanan() dengan
#     wewenang.periksa("daftar-akun", keterangan nama layanan +
#     akun saja) dan entri jurnal "kredensial-layanan-ditambah"
#     berpayload nama saja (lihat rangkaian uji toko).
#   - Menyegel nilai induk yang ASLI ke toko adalah satu tindakan
#     kelahiran: nilai induk hanya boleh masuk lewat entri aman
#     pemilik (tidak pernah lewat chat/log), lalu buat_toko()
#     menyegelnya. Rangkaian uji memakai nilai induk TIRUAN.
import base64, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rahasia

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

NAMA_BERKAS = "toko-kredensial.json"
INFO_HKDF = b"toko-kredensial-badan-internet-v1"

# Jalur benih badan untuk kunci segel: env menang; bawaan adalah
# benih identitas badan di paket bangunnya sendiri.
_BI = os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))
JALUR_BENIH_BAWAAN = os.path.join(
    _BI, "paket-bangun", "kunci", "badan-internet.seed")


class TokoKredensialGalat(Exception):
    pass


def _jalur_benih():
    return os.environ.get("VON_KUNCI_TOKO") or JALUR_BENIH_BAWAAN


def _kunci_segel(garam):
    jalur = _jalur_benih()
    if not os.path.exists(jalur):
        raise TokoKredensialGalat(
            "benih badan untuk kunci segel tidak ditemukan")
    with open(jalur, "rb") as f:
        benih = f.read()
    hkdf = HKDF(algorithm=hashes.SHA256(), length=32, salt=garam,
                info=INFO_HKDF)
    return hkdf.derive(benih)


def _segel(payload):
    garam = os.urandom(16)
    nonce = os.urandom(12)
    kunci = _kunci_segel(garam)
    mentah = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    ct = AESGCM(kunci).encrypt(nonce, mentah, INFO_HKDF)
    return {"versi": 1,
            "garam": base64.b64encode(garam).decode("ascii"),
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "tersegel": base64.b64encode(ct).decode("ascii")}


def _buka_segel(data):
    try:
        garam = base64.b64decode(data["garam"])
        nonce = base64.b64decode(data["nonce"])
        ct = base64.b64decode(data["tersegel"])
        kunci = _kunci_segel(garam)
        mentah = AESGCM(kunci).decrypt(nonce, ct, INFO_HKDF)
        return json.loads(mentah.decode("utf-8"))
    except TokoKredensialGalat:
        raise
    except Exception as ex:
        raise TokoKredensialGalat(
            "toko kredensial TIDAK TERBUKA: kunci segel salah atau "
            f"berkas rusak ({type(ex).__name__})") from ex


def ada_toko():
    return rahasia.ada(NAMA_BERKAS)


def buat_toko(sandi_induk):
    """Buat toko baru tersegel dengan nilai induk yang diberikan
    pemanggil (lewat entri aman pemilik untuk nilai asli; nilai
    tiruan untuk uji). Menolak menimpa toko yang sudah ada."""
    if ada_toko():
        raise TokoKredensialGalat("toko kredensial sudah ada; "
                                  "menolak menimpa")
    if not sandi_induk:
        raise TokoKredensialGalat("sandi induk kosong")
    payload = {"induk": {"nilai": sandi_induk}, "layanan": {}}
    rahasia.simpan_json_rahasia(NAMA_BERKAS, _segel(payload))
    return {"terbuat": True, "berkas": NAMA_BERKAS}


def buat_toko_kosong():
    """Buat WADAH toko tersegel TANPA nilai induk (ditambahkan
    24 Des 2026 untuk alur OAuth Gmail). Yang wajib ada sebelum
    oauth_gmail.tukar() bisa menyegel refresh token adalah wadah
    toko ini, BUKAN nilai induknya: layanan bersandi sendiri
    (pakai_sandi_induk=False, mis. 'gmail-oauth') tidak menyentuh
    entri induk sama sekali. Payload sengaja TIDAK memuat kunci
    "induk" — tidak ada nilai induk tiruan/pengganti yang ditanam.
    Penyegelan sandi induk asli tetap tindakan kelahiran terpisah
    lewat buat_toko()/entri aman pemilik; sampai itu terjadi,
    layanan berujukan "induk" belum bisa dipakai. Menolak menimpa
    toko yang sudah ada."""
    if ada_toko():
        raise TokoKredensialGalat("toko kredensial sudah ada; "
                                  "menolak menimpa")
    payload = {"layanan": {}}
    rahasia.simpan_json_rahasia(NAMA_BERKAS, _segel(payload))
    return {"terbuat": True, "berkas": NAMA_BERKAS,
            "induk_tersegel": False}


def buka():
    """Buka dan dekripsi toko ke ingatan. Melempar
    TokoKredensialGalat bila berkas tidak ada atau kunci segel
    salah. Hasilnya TIDAK untuk dicetak/di-jurnal."""
    data = rahasia.baca_json_rahasia(NAMA_BERKAS)
    if data is None:
        raise TokoKredensialGalat("toko kredensial belum dibuat")
    return _buka_segel(data)


def _simpan(payload):
    rahasia.simpan_json_rahasia(NAMA_BERKAS, _segel(payload))


def tambah_layanan(nama_layanan, nama_akun, pakai_sandi_induk=True,
                   sandi_sendiri=None):
    """Tambah satu layanan ke toko. Bawaan mengikuti aturan Han:
    sandi layanan = sandi induk (entri hanya rujukan 'induk',
    tanpa salinan nilai). Kembalikan ringkasan AMAN (nama saja)."""
    payload = buka()
    if nama_layanan in payload["layanan"]:
        raise TokoKredensialGalat(
            f"layanan {nama_layanan!r} sudah ada di toko")
    if pakai_sandi_induk:
        entri = {"akun": nama_akun, "sandi_ref": "induk"}
    else:
        if not sandi_sendiri:
            raise TokoKredensialGalat(
                "sandi_sendiri wajib bila tidak memakai sandi induk")
        entri = {"akun": nama_akun, "sandi": sandi_sendiri}
    payload["layanan"][nama_layanan] = entri
    _simpan(payload)
    return {"layanan": nama_layanan, "akun": nama_akun,
            "sandi": "rujukan-induk" if pakai_sandi_induk
            else "tersimpan-tersegel"}


def daftar_layanan():
    """Daftar AMAN untuk jurnal/laporan: nama layanan + akun +
    bentuk sandi (rujukan/tersimpan), TANPA nilai apa pun."""
    payload = buka()
    return [{"layanan": nama, "akun": e.get("akun"),
             "sandi": ("rujukan-induk" if e.get("sandi_ref") == "induk"
                       else "tersimpan-tersegel")}
            for nama, e in sorted(payload["layanan"].items())]


def akun_untuk(nama_layanan):
    payload = buka()
    entri = payload["layanan"].get(nama_layanan)
    if entri is None:
        raise TokoKredensialGalat(
            f"layanan {nama_layanan!r} tidak ada di toko kredensial")
    return entri.get("akun")


def sandi_untuk(nama_layanan):
    """Nilai sandi layanan untuk FUNGSI PAKAI operator (mengisi
    formulir / kepala otorisasi). Nilai ini tidak pernah boleh
    dicetak, dicatat, atau ditulis ke jurnal oleh pemanggil."""
    payload = buka()
    entri = payload["layanan"].get(nama_layanan)
    if entri is None:
        raise TokoKredensialGalat(
            f"layanan {nama_layanan!r} tidak ada di toko kredensial")
    if entri.get("sandi_ref") == "induk":
        return payload["induk"]["nilai"]
    return entri["sandi"]


def status():
    """Ringkasan aman: {ada, jumlah_layanan, layanan:[nama saja]}."""
    if not ada_toko():
        return {"ada": False, "jumlah_layanan": 0, "layanan": []}
    daftar = daftar_layanan()
    return {"ada": True, "jumlah_layanan": len(daftar),
            "layanan": [d["layanan"] for d in daftar]}
