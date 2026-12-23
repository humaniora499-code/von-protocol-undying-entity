# Berkas rahasia Tangan Internet — satu-satunya pintu modul-modul
# tangan-internet menyentuh kredensial dan sesi.
#
# Hukumnya (piagam: larangan menyimpan kredensial sebagai teks biasa
# di berkas badan):
#   - Semua berkas rahasia tinggal di SATU folder di LUAR paket
#     publik/paket-bangun: bawaan
#     ~/workspace/undying-entity/rahasia-tangan/ (boleh ditimpa env
#     VON_RAHASIA_TANGAN), izin folder 700, berkas 600.
#   - Modul ini tidak pernah mengembalikan NILAI rahasia ke
#     pemanggil selain lewat fungsi pakai yang memang membutuhkannya
#     (mis. token untuk kepala Authorization); nilai tidak pernah
#     dicetak, tidak pernah ditulis ke jurnal, tidak pernah masuk
#     bukti uji. Fungsi ringkasan hanya menyebut ADA/TIDAK.
#   - Menulis rahasia hanya lewat simpan_rahasia() yang menegakkan
#     izin 600 dan penulisan atomik.
import json, os, stat

FOLDER_BAWAAN = os.path.expanduser(
    "~/workspace/undying-entity/rahasia-tangan")


def folder_rahasia():
    """Folder rahasia efektif (env menang atas bawaan)."""
    return os.environ.get("VON_RAHASIA_TANGAN") or FOLDER_BAWAAN


def pastikan_folder():
    """Buat folder rahasia bila belum ada dan tegakkan izin 700."""
    folder = folder_rahasia()
    os.makedirs(folder, mode=0o700, exist_ok=True)
    try:
        os.chmod(folder, 0o700)
    except OSError:
        pass
    return folder


def _jalur(nama):
    # Nama berkas rahasia tidak boleh mengandung pemisah jalur.
    if "/" in nama or "\\" in nama or nama.startswith("."):
        raise ValueError(f"nama berkas rahasia tidak sah: {nama!r}")
    return os.path.join(pastikan_folder(), nama)


def simpan_rahasia(nama, data_bytes):
    """Tulis berkas rahasia secara atomik dengan izin 600."""
    jalur = _jalur(nama)
    tmp = jalur + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, data_bytes)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(tmp, 0o600)
    os.replace(tmp, jalur)
    return jalur


def simpan_json_rahasia(nama, data):
    return simpan_rahasia(
        nama, (json.dumps(data, ensure_ascii=False, indent=2) + "\n"
               ).encode("utf-8"))


def baca_rahasia(nama):
    """Byte berkas rahasia, atau None bila tidak ada."""
    jalur = _jalur(nama)
    if not os.path.exists(jalur):
        return None
    with open(jalur, "rb") as f:
        return f.read()


def baca_json_rahasia(nama):
    mentah = baca_rahasia(nama)
    if mentah is None:
        return None
    return json.loads(mentah.decode("utf-8"))


def ada(nama):
    return os.path.exists(_jalur(nama))


def izin_berkas(nama):
    """Mode izin berkas rahasia (untuk bukti uji), atau None."""
    jalur = _jalur(nama)
    if not os.path.exists(jalur):
        return None
    return stat.S_IMODE(os.stat(jalur).st_mode)


def token_google():
    """Token akses Google akun induk dari berkas rahasia
    'google-token.json' (bentuk: {access_token, diperoleh,
    kedaluwarsa}). Kembalikan dict atau None. Nilai token TIDAK
    pernah dicetak oleh modul ini."""
    data = baca_json_rahasia("google-token.json")
    if not data or not data.get("access_token"):
        return None
    return data


def ringkasan():
    """Ringkasan aman untuk jurnal/laporan: hanya ADA/TIDAK per
    berkas rahasia yang dikenal, tanpa nilai apa pun."""
    dikenal = ("google-token.json", "toko-kredensial.json",
               "oauth-menunggu.json")
    berkas = {n: ada(n) for n in dikenal}
    try:
        berkas["sesi-cookie-*"] = any(
            n.startswith("sesi-cookie-")
            for n in os.listdir(folder_rahasia()))
        berkas["keadaan-peramban-*"] = any(
            n.startswith("keadaan-peramban-")
            for n in os.listdir(folder_rahasia()))
        berkas["profil-peramban-*"] = any(
            n.startswith("profil-peramban-")
            for n in os.listdir(folder_rahasia()))
    except OSError:
        pass
    return {"folder": folder_rahasia(), "berkas": berkas}
