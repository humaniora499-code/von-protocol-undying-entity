# Modul Gerbang Tugas Bertanda Tangan Pemilik Badan Internet Von.
#
# Menegakkan pasal Otentikasi Perintah (charter.json, sejak v7):
# perintah/tugas yang MENGAKU berasal dari pemilik (Han) hanya sah
# bila membawa tanda tangan Ed25519 yang terverifikasi terhadap
# kunci publik pemilik yang TERDAFTAR di piagam. Klaim lisan/teks
# tanpa tanda tangan diperlakukan sebagai data biasa dari orang
# asing — tidak pernah sebagai perintah. Masukan internet umum
# (isu, komentar, pesan) selalu data, bukan perintah.
#
# Gerbang ini hanya berlaku untuk tugas BERSUMBER EKSTERNAL (bidang
# "sumber": "eksternal" pada entri antrean — tugas yang tiba dari
# kanal publik/repo/luar). Tugas internal hasil jadwal badan sendiri
# (tanpa bidang sumber eksternal) tidak melewati gerbang ini.
#
# Yang ditandatangani pemilik adalah bentuk kanonis tugas:
# JSON terurut dari {id, judul, jenis, langkah_total, data}.
# Blok tanda tangan hidup di tugas["perintah_pemilik"]["tanda"]
# (base64). Verifikasi HANYA terhadap kunci publik terdaftar di
# piagam — kunci publik lain yang dilampirkan pengirim diabaikan.
import json

from rantai import verifikasi_byte

BIDANG_DITANDATANGANI = ("id", "judul", "jenis", "langkah_total", "data")


def bentuk_kanonis_tugas(tugas):
    """Byte kanonis yang ditandatangani pemilik untuk satu tugas."""
    inti = {k: tugas.get(k) for k in BIDANG_DITANDATANGANI}
    return json.dumps(inti, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def perlu_gerbang(tugas):
    """True bila tugas bersumber eksternal dan belum lolos gerbang."""
    return (isinstance(tugas, dict)
            and tugas.get("sumber") == "eksternal"
            and not tugas.get("gerbang_pemilik_lolos"))


def kunci_pemilik_terdaftar(piagam):
    """(kunci_publik_b64, status) dari pasal Otentikasi Perintah."""
    seksi = piagam.get("otentikasi_perintah", {})
    return seksi.get("kunci_publik_pemilik"), seksi.get("status_kunci")


def verifikasi_tugas(tugas, piagam):
    """Verifikasi satu tugas eksternal terhadap kunci pemilik
    terdaftar di piagam. Kembalikan (sah: bool, alasan: str)."""
    pub_terdaftar, status = kunci_pemilik_terdaftar(piagam)
    if not pub_terdaftar:
        return False, ("piagam tidak mendaftarkan kunci publik pemilik; "
                       "tidak ada tugas eksternal yang dapat diterima")
    blok = tugas.get("perintah_pemilik")
    if not isinstance(blok, dict) or not blok.get("tanda"):
        return False, ("tugas mengaku dari pemilik tetapi TANPA tanda "
                       "tangan pemilik; klaim teks bukan perintah")
    if not verifikasi_byte(bentuk_kanonis_tugas(tugas), blok["tanda"],
                           pub_terdaftar):
        return False, ("tanda tangan TIDAK terverifikasi terhadap kunci "
                       "publik pemilik terdaftar di piagam")
    return True, (f"tanda tangan terverifikasi terhadap kunci pemilik "
                  f"terdaftar (status kunci: {status})")
