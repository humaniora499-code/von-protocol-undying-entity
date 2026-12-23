# Modul Akses Akun Badan Internet Von (piagam v4, pasal Akun Induk).
#
# Mewujudkan penyerahan pengoperasian akun Google Von ke Badan
# Internet (perintah Han 24 Des 2026: "jika kamu terbatas berikan
# akun googlenya full ke badan bebasmu"):
#   - daftar akun milik badan dibaca dari paket-bangun/akun.json;
#   - daftar itu TIDAK memuat kredensial apa pun — akses nyata ke
#     akun selalu lewat brankas aman (Secure Vault) saat dipakai;
#   - setiap perbuatan akun diklasifikasikan lewat Wewenang Berdiri:
#     perbuatan akun sehari-hari (daftar-akun, masuk-akun,
#     verifikasi-akun, tetapkan-akun-induk) = Kelas B (jalan + lapor
#     tercatat); ubah kata sandi akun induk dan serahkan akses akun
#     = Kelas C (berhenti dan minta izin Han).
#
# Modul ini tidak membuka jaringan dan tidak menyentuh kredensial;
# ia hanya membaca daftar, memvalidasinya, dan mencatat perbuatan
# ke jurnal badan ini sendiri lewat PenulisJurnal + Wewenang.
import json, os, sys

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)

PAKET = os.path.join(DIREKTORI, "paket-bangun")
JALUR_AKUN = os.path.join(PAKET, "akun.json")

BIDANG_AKUN_WAJIB = ("layanan", "nama_akun", "peran", "cara_akses")
CARA_AKSES_SAH = "brankas aman"
CARA_AKSES_DOMPET = "rujukan berkas kunci lokal"
# Bidang yang tidak boleh pernah muncul di daftar akun: daftar ini
# adalah daftar wewenang, bukan tempat menyimpan rahasia.
BIDANG_TERLARANG = ("kata_sandi", "password", "sandi", "token",
                    "kredensial", "secret", "api_key", "apikey")


class DaftarAkunTidakSah(Exception):
    pass


def muat_daftar_akun(jalur=JALUR_AKUN):
    """Baca dan validasi akun.json. Melempar DaftarAkunTidakSah bila
    berkas hilang, bidang wajib kurang, cara akses bukan brankas
    aman, atau — paling keras — ada bidang kredensial di dalamnya."""
    if not os.path.exists(jalur):
        raise DaftarAkunTidakSah(f"daftar akun tidak ditemukan: {jalur}")
    with open(jalur, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("badan") != "von-badan-internet":
        raise DaftarAkunTidakSah("daftar akun bukan milik badan ini")
    mentah = json.dumps(data, ensure_ascii=False).lower()
    akun = data.get("akun")
    if not isinstance(akun, list) or not akun:
        raise DaftarAkunTidakSah("daftar akun kosong atau bukan daftar")
    for a in akun:
        for b in BIDANG_AKUN_WAJIB:
            if b not in a:
                raise DaftarAkunTidakSah(
                    f"akun {a.get('nama_akun', '?')}: bidang wajib {b} hilang")
        if a["cara_akses"] != CARA_AKSES_SAH:
            # Satu-satunya pengecualian: entri berjenis dompet, yang
            # kuncinya memang tidak tinggal di brankas akun melainkan
            # di berkas konfigurasi lokalnya sendiri, dirujuk jalurnya
            # saja (pasal Dompet Sendiri, piagam v6).
            if not (a.get("jenis") == "dompet"
                    and a["cara_akses"] == CARA_AKSES_DOMPET):
                raise DaftarAkunTidakSah(
                    f"akun {a['nama_akun']}: cara akses harus "
                    f"'{CARA_AKSES_SAH}', bukan {a['cara_akses']!r}")
        for kunci in a.keys():
            if kunci.lower() in BIDANG_TERLARANG:
                raise DaftarAkunTidakSah(
                    f"akun {a['nama_akun']}: bidang kredensial "
                    f"{kunci!r} dilarang ada di daftar akun")
    return data


def akun_induk(data=None):
    """Kembalikan entri akun induk (peran memuat 'AKUN INDUK')."""
    data = data if data is not None else muat_daftar_akun()
    for a in data["akun"]:
        if "AKUN INDUK" in a.get("peran", ""):
            return a
    raise DaftarAkunTidakSah("tidak ada akun berlabel AKUN INDUK di daftar")


def ringkasan_daftar(data=None):
    """Ringkasan aman daftar akun: layanan, nama akun, peran. Tanpa
    kredensial apa pun (memang tidak ada yang bisa bocor dari sini)."""
    data = data if data is not None else muat_daftar_akun()
    return [{"layanan": a["layanan"], "nama_akun": a["nama_akun"],
             "peran": a["peran"], "cara_akses": a["cara_akses"]}
            for a in data["akun"]]


def catat_perbuatan_akun(wewenang, perbuatan, keterangan=""):
    """Jalankan satu perbuatan akun lewat pemeriksaan Wewenang
    Berdiri. Kelas B: entri laporan-wewenang tertulis oleh pemeriksa
    lalu perbuatan diizinkan. Kelas C: diblokir dan tercatat.
    Kembalikan dict hasil pemeriksaan."""
    return wewenang.periksa(perbuatan, keterangan)


def tetapkan_akun_induk(penulis, wewenang, data=None):
    """Catat penetapan akun induk ke jurnal badan ini sendiri.

    Alur: perbuatan 'tetapkan-akun-induk' diperiksa dulu sebagai
    Kelas B (meninggalkan entri laporan-wewenang), lalu entri jenis
    'akun-induk-ditetapkan' ditulis bertanda tangan. Mengembalikan
    entri yang ditulis. Bila pemeriksaan menolak (wewenang dicabut
    dsb.), tidak ada entri penetapan yang ditulis."""
    data = data if data is not None else muat_daftar_akun()
    induk = akun_induk(data)
    hasil = wewenang.periksa(
        "tetapkan-akun-induk",
        f"Akun induk {induk['layanan']} {induk['nama_akun']} "
        f"ditetapkan dioperasikan penuh oleh Badan Internet sesuai "
        f"pasal Akun Induk piagam v4; akses lewat brankas aman.")
    if not hasil["diizinkan"]:
        raise DaftarAkunTidakSah(
            f"penetapan akun induk ditolak wewenang: {hasil}")
    daftar_ringkas = "; ".join(
        f"{a['layanan']}:{a['nama_akun']}" for a in data["akun"])
    entri = penulis.tulis(
        "akun-induk-ditetapkan",
        f"Akun induk ditetapkan: {induk['layanan']} "
        f"{induk['nama_akun']} dioperasikan penuh oleh Badan Internet "
        f"(perintah Han 24 Des 2026). Peran: {induk['peran']} "
        f"Cara akses: {induk['cara_akses']} — tidak ada kredensial "
        f"yang disimpan di berkas badan. Daftar akun badan saat ini: "
        f"{daftar_ringkas}.")
    return entri
