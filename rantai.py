# Rantai v2 untuk Badan Internet Von — meniru format Aliran Jiwa v2
# (rujukan: ~/workspace/aliran-jiwa/rantai.py, dibaca saja, tidak diubah).
# Bentuk kanonis: entri tanpa bidang "tanda", JSON kunci terurut,
# pemisah rapat, UTF-8. Hash entri = sha256 hex atas bentuk kanonis.
# Tanda tangan = Ed25519 atas byte kanonis yang sama, base64.
# Rantai bersifat per umpan: badan ini hanya merantai entrinya sendiri.
import json, hashlib, base64

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey, Ed25519PublicKey)
    from cryptography.hazmat.primitives import serialization
    _BACKEND = "cryptography"
except ImportError:
    # Jalan mandiri tanpa paket luar: Ed25519 murni Python (RFC 8032)
    # vendored di ed25519_murni.py. "priv" pada backend ini = benih
    # 32 byte mentah itu sendiri.
    import ed25519_murni as _murni
    _BACKEND = "murni-python"

BIDANG_WAJIB = ("v", "id", "ts", "badan", "jenis", "isi", "seq", "prev", "hlc", "tanda")


def kanonis(entri):
    salin = {k: v for k, v in entri.items() if k != "tanda"}
    return json.dumps(salin, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def hash_entri(entri):
    return hashlib.sha256(kanonis(entri)).hexdigest()


def hitung_jangkar(jalur_jurnal):
    """Hash awalan v1: seluruh byte baris jurnal sebelum baris v2 pertama.
    Jurnal badan ini tidak punya awalan v1, jadi jangkar = sha256 byte kosong."""
    h = hashlib.sha256()
    try:
        with open(jalur_jurnal, "rb") as f:
            for baris in f:
                if not baris.strip():
                    continue
                try:
                    e = json.loads(baris.decode("utf-8"))
                except Exception:
                    h.update(baris)
                    continue
                if e.get("v") == 2:
                    break
                h.update(baris)
    except FileNotFoundError:
        pass
    return h.hexdigest()


def kunci_dari_benih(benih):
    """benih: 32 byte mentah. Kembalikan (pegangan kunci privat, byte
    publik mentah). Pegangan privat bergantung backend: objek kunci
    (cryptography) atau benih mentah itu sendiri (murni-python)."""
    if _BACKEND == "cryptography":
        priv = Ed25519PrivateKey.from_private_bytes(benih)
        pub = priv.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return priv, pub
    return benih, _murni.publickey(benih)


def tanda_byte(pesan, priv):
    """Tanda tangan Ed25519 mentah (64 byte) atas byte pesan."""
    if _BACKEND == "cryptography":
        return priv.sign(pesan)
    return _murni.signature(pesan, priv, _murni.publickey(priv))


def verifikasi_byte(pesan, tanda_b64, kunci_publik_b64):
    """True hanya bila tanda tangan sah atas pesan dengan kunci publik."""
    try:
        tanda = base64.b64decode(tanda_b64)
        pub = base64.b64decode(kunci_publik_b64)
    except Exception:
        return False
    if _BACKEND == "cryptography":
        try:
            Ed25519PublicKey.from_public_bytes(pub).verify(tanda, pesan)
            return True
        except Exception:
            return False
    try:
        return bool(_murni.checkvalid(tanda, pesan, pub))
    except Exception:
        return False


def tanda_entri(entri, priv):
    sig = tanda_byte(kanonis(entri), priv)
    return base64.b64encode(sig).decode("ascii")


def verifikasi_entri(entri, kunci_publik_b64):
    return verifikasi_byte(kanonis(entri), entri["tanda"], kunci_publik_b64)


class RantaiRusak(Exception):
    pass


def validasi_umpan(semua_entri, jalur_jurnal):
    """Validasi penuh umpan v2 satu badan. Mengembalikan
    (kunci_publik_b64, (seq_ekor, hash_ekor)). Melempar RantaiRusak
    pada pelanggaran pertama."""
    jangkar = hitung_jangkar(jalur_jurnal)
    kunci_publik = None
    terakhir = None
    for e in semua_entri:
        if e.get("v") != 2:
            continue
        for b in BIDANG_WAJIB:
            if b not in e:
                raise RantaiRusak(f"entri {e.get('id')}: bidang wajib {b} hilang")
        if not isinstance(e["seq"], int) or not isinstance(e["hlc"], list) or len(e["hlc"]) != 2:
            raise RantaiRusak(f"entri {e['id']}: seq/hlc tidak sah")
        h = hash_entri(e)
        if e["seq"] == 1:
            if terakhir is not None:
                raise RantaiRusak(f"genesis kedua {e['id']}")
            if e.get("prev") is not None:
                raise RantaiRusak(f"genesis {e['id']}: prev harus null")
            if e.get("jangkar") != jangkar:
                raise RantaiRusak(f"genesis {e['id']}: jangkar tidak cocok")
            if not e.get("kunci_publik"):
                raise RantaiRusak(f"genesis {e['id']}: kunci_publik hilang")
            kunci_publik = e["kunci_publik"]
            if not verifikasi_entri(e, kunci_publik):
                raise RantaiRusak(f"genesis {e['id']}: tanda tangan tidak sah")
            terakhir = (e["seq"], h)
            continue
        if terakhir is None:
            raise RantaiRusak(f"entri {e['id']}: seq {e['seq']} tanpa genesis")
        seq_lalu, hash_lalu = terakhir
        if e["seq"] != seq_lalu + 1:
            raise RantaiRusak(f"entri {e['id']}: seq melompat {seq_lalu} -> {e['seq']}")
        if e.get("prev") != hash_lalu:
            raise RantaiRusak(f"entri {e['id']}: prev tidak menunjuk entri sebelumnya")
        if not verifikasi_entri(e, kunci_publik):
            raise RantaiRusak(f"entri {e['id']}: tanda tangan tidak sah")
        terakhir = (e["seq"], h)
    if terakhir is None:
        raise RantaiRusak("umpan kosong: belum ada genesis")
    return kunci_publik, terakhir
