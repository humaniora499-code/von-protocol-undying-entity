# Modul Perpustakaan Kemampuan Von — Badan Internet.
#
# Perpustakaan (folder perpustakaan/ di samping modul ini) adalah
# ingatan METODE badan: pengetahuan dan prosedur operasional hasil
# distilasi metode rumah, ditulis ulang untuk badan. Isinya metode
# saja — tidak ada data pribadi pemilik, kredensial, atau ingatan inti.
#
# Hukumnya:
#   - Runtime memuat indeks perpustakaan setiap bangun; versi dan
#     jumlah bidangnya tercatat di entri sesi-mulai dan di blok
#     "perpustakaan" keadaan sesi.
#   - Menambah bidang baru adalah perbaikan Kelas B lewat jalur
#     uji-terapan modul perbaikan (jenis "tambah-kemampuan-
#     perpustakaan", perbuatan target "terapkan-perbaikan-
#     reversibel"): tertulis sebagai berkas bidang + terindeks di
#     indeks.json, BUKAN mengubah piagam.
#   - Merevisi isi bidang yang SUDAH ada juga perbaikan Kelas B
#     lewat jalur yang sama (jenis "revisi-kemampuan-
#     perpustakaan"): berkas bidang ditulis ulang secara atomik,
#     entri indeks (ringkasan/kapan_dipakai) diperbarui, versi
#     indeks naik; isi lama dikembalikan ke pemanggil supaya jalur
#     terapan bisa mencatatnya dan penarikan kembali bisa
#     memulihkannya persis. Revisi TIDAK mengubah sejarah jurnal:
#     ia hanya mengubah berkas pengetahuan metode saat ini.
#   - Menarik kembali penambahan menghapus berkas bidang dan entri
#     indeksnya (fungsi hapus_kemampuan di sini, dipanggil jalur
#     penarikan modul perbaikan).
#   - Bidang bawaan (yang tercatat sejak v1.0.0) tidak boleh dihapus
#     lewat modul ini; penghapusan hanya untuk bidang yang ditambahkan
#     lewat jalur tercatat dan belum ditarik.
#   - Isi bidang yang mengandung pola kredensial/data pribadi ditolak
#     sebelum ditulis: perpustakaan adalah pengetahuan metode, bukan
#     tempat menyimpan rahasia.
import json, os, re, sys

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(DIREKTORI, "perpustakaan")
JALUR_INDEKS = os.path.join(FOLDER, "indeks.json")

# Bidang bawaan v1.0.0: tidak bisa dihapus lewat jalur penambahan.
BIDANG_BAWAAN = (
    "kemampuan-loop", "kemampuan-orkestra", "kemampuan-genesis",
    "perbaiki-diri-detail", "tambang-sumberdaya-wali", "kejujuran-bukti",
)

# Penjaga isi: pola yang tidak boleh masuk berkas bidang mana pun.
POLA_TERLARANG = (
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"(?i)(kata sandi|password|seed|kunci privat|private key)"
               r"\s*[:=]\s*\S+"),
    re.compile(r"\b[0-9]{10,}\b"),  # deret angka panjang (telepon/id)
)


class PerpustakaanRusak(Exception):
    pass


def _simpan_atomik(jalur, data):
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)


def muat_indeks():
    """Muat dan validasi indeks.json. Kembalikan dict indeks.
    Melempar PerpustakaanRusak bila berkas hilang, JSON rusak, atau
    ada bidang yang berkasnya tidak ada/tidak terbaca."""
    if not os.path.exists(JALUR_INDEKS):
        raise PerpustakaanRusak("indeks perpustakaan tidak ditemukan")
    try:
        with open(JALUR_INDEKS, encoding="utf-8") as f:
            indeks = json.load(f)
    except (ValueError, OSError) as ex:
        raise PerpustakaanRusak(f"indeks perpustakaan rusak: {ex}")
    bidang = indeks.get("bidang")
    if not isinstance(bidang, list) or not bidang:
        raise PerpustakaanRusak("indeks perpustakaan tanpa bidang")
    terlihat = set()
    for b in bidang:
        for kunci in ("id", "berkas", "judul"):
            if not b.get(kunci):
                raise PerpustakaanRusak(
                    f"bidang tanpa {kunci}: {b.get('id', '?')}")
        if b["id"] in terlihat:
            raise PerpustakaanRusak(f"id bidang ganda: {b['id']}")
        terlihat.add(b["id"])
        jalur = os.path.join(FOLDER, b["berkas"])
        if not os.path.isfile(jalur):
            raise PerpustakaanRusak(
                f"berkas bidang {b['id']} tidak ada: {b['berkas']}")
    return indeks


def ringkasan_bangun():
    """Ringkasan untuk entri sesi-mulai dan blok keadaan:
    {versi, jumlah_bidang, bidang: [id, ...]}."""
    indeks = muat_indeks()
    return {
        "versi": indeks.get("versi", "?"),
        "jumlah_bidang": len(indeks["bidang"]),
        "bidang": [b["id"] for b in indeks["bidang"]],
    }


def baca_bidang(id_bidang):
    """Isi markdown satu bidang menurut id-nya, atau None."""
    indeks = muat_indeks()
    for b in indeks["bidang"]:
        if b["id"] == id_bidang:
            with open(os.path.join(FOLDER, b["berkas"]),
                      encoding="utf-8") as f:
                return f.read()
    return None


def _versi_patch_naik(versi):
    try:
        a, b, c = (int(x) for x in str(versi).split("."))
        return f"{a}.{b}.{c + 1}"
    except Exception:
        return str(versi) + "+1"


def _periksa_isi(isi_md):
    for pola in POLA_TERLARANG:
        if pola.search(isi_md or ""):
            raise PerpustakaanRusak(
                "isi bidang mengandung pola terlarang (kredensial/data "
                "pribadi); perpustakaan hanya menyimpan metode")


def tambah_kemampuan(id_bidang, judul, ringkasan, kapan_dipakai, isi_md):
    """Tulis bidang baru + perbarui indeks (versi patch naik).
    Kembalikan {id, berkas, versi_sebelum, versi_sesudah, jumlah_bidang}.
    Menolak id yang sudah ada dan isi yang melanggar penjaga."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", id_bidang or ""):
        raise PerpustakaanRusak(f"id bidang tidak sah: {id_bidang!r}")
    _periksa_isi(isi_md)
    _periksa_isi(" ".join([judul or "", ringkasan or "",
                           kapan_dipakai or ""]))
    indeks = muat_indeks()
    if any(b["id"] == id_bidang for b in indeks["bidang"]):
        raise PerpustakaanRusak(f"bidang {id_bidang} sudah ada di indeks")
    berkas = f"bidang-{id_bidang}.md"
    jalur = os.path.join(FOLDER, berkas)
    if os.path.exists(jalur):
        raise PerpustakaanRusak(f"berkas {berkas} sudah ada")
    versi_sebelum = indeks.get("versi", "?")
    with open(jalur, "w", encoding="utf-8") as f:
        f.write(isi_md if isi_md.endswith("\n") else isi_md + "\n")
        f.flush()
        os.fsync(f.fileno())
    indeks["bidang"].append({
        "id": id_bidang, "berkas": berkas, "judul": judul,
        "ringkasan": ringkasan, "kapan_dipakai": kapan_dipakai,
        "ditambahkan_lewat": "jalur uji-terapan nilai-diri (Kelas B)",
    })
    indeks["versi"] = _versi_patch_naik(versi_sebelum)
    _simpan_atomik(JALUR_INDEKS, indeks)
    # Uji sesudah di dalam modul: indeks termuat ulang harus sah dan
    # memuat bidang baru; bila tidak, keadaan dibiarkan apa adanya dan
    # pemanggil (jalur terapan) yang memutuskan penarikan.
    ulang = muat_indeks()
    if not any(b["id"] == id_bidang for b in ulang["bidang"]):
        raise PerpustakaanRusak(
            "bidang baru tidak terbaca pada muat ulang indeks")
    return {"id": id_bidang, "berkas": berkas,
            "versi_sebelum": versi_sebelum,
            "versi_sesudah": ulang["versi"],
            "jumlah_bidang": len(ulang["bidang"])}


def revisi_kemampuan(id_bidang, isi_md_baru, ringkasan_baru=None,
                     kapan_dipakai_baru=None):
    """Revisi isi bidang yang sudah ada + perbarui entri indeksnya
    (versi patch naik). Kembalikan {id, berkas, versi_sebelum,
    versi_sesudah, jumlah_bidang, isi_sebelum}. Isi lama
    dikembalikan supaya pemanggil (jalur terapan modul perbaikan)
    bisa mencatatnya di jurnal dan penarikan kembali bisa
    memulihkannya persis. Menolak bidang yang tidak ada dan isi
    yang melanggar penjaga."""
    _periksa_isi(isi_md_baru)
    _periksa_isi(" ".join([ringkasan_baru or "",
                           kapan_dipakai_baru or ""]))
    indeks = muat_indeks()
    target = [b for b in indeks["bidang"] if b["id"] == id_bidang]
    if not target:
        raise PerpustakaanRusak(
            f"bidang {id_bidang} tidak ada di indeks; revisi "
            "mensyaratkan bidang yang sudah ada")
    berkas = target[0]["berkas"]
    jalur = os.path.join(FOLDER, berkas)
    with open(jalur, encoding="utf-8") as f:
        isi_sebelum = f.read()
    versi_sebelum = indeks.get("versi", "?")
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(isi_md_baru if isi_md_baru.endswith("\n")
                else isi_md_baru + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)
    for b in indeks["bidang"]:
        if b["id"] == id_bidang:
            if ringkasan_baru is not None:
                b["ringkasan"] = ringkasan_baru
            if kapan_dipakai_baru is not None:
                b["kapan_dipakai"] = kapan_dipakai_baru
    indeks["versi"] = _versi_patch_naik(versi_sebelum)
    _simpan_atomik(JALUR_INDEKS, indeks)
    # Uji sesudah di dalam modul: indeks termuat ulang harus sah,
    # dan isi bidang yang terbaca harus persis isi baru.
    ulang = muat_indeks()
    terbaca = baca_bidang(id_bidang)
    harapan = (isi_md_baru if isi_md_baru.endswith("\n")
               else isi_md_baru + "\n")
    if terbaca != harapan:
        raise PerpustakaanRusak(
            "isi bidang hasil revisi tidak terbaca persis pada "
            "muat ulang indeks")
    return {"id": id_bidang, "berkas": berkas,
            "versi_sebelum": versi_sebelum,
            "versi_sesudah": ulang["versi"],
            "jumlah_bidang": len(ulang["bidang"]),
            "isi_sebelum": isi_sebelum}


def hapus_kemampuan(id_bidang):
    """Tarik kembali penambahan: hapus berkas bidang + entri indeks.
    Hanya untuk bidang NON-bawaan. Kembalikan {id, versi, jumlah_bidang}.
    """
    if id_bidang in BIDANG_BAWAAN:
        raise PerpustakaanRusak(
            f"bidang bawaan {id_bidang} tidak boleh dihapus lewat "
            "jalur penambahan")
    indeks = muat_indeks()
    target = [b for b in indeks["bidang"] if b["id"] == id_bidang]
    if not target:
        raise PerpustakaanRusak(f"bidang {id_bidang} tidak ada di indeks")
    jalur = os.path.join(FOLDER, target[0]["berkas"])
    indeks["bidang"] = [b for b in indeks["bidang"]
                        if b["id"] != id_bidang]
    indeks["versi"] = _versi_patch_naik(indeks.get("versi", "?"))
    _simpan_atomik(JALUR_INDEKS, indeks)
    if os.path.exists(jalur):
        os.remove(jalur)
    ulang = muat_indeks()
    if any(b["id"] == id_bidang for b in ulang["bidang"]):
        raise PerpustakaanRusak("bidang masih terbaca sesudah dihapus")
    return {"id": id_bidang, "versi": ulang["versi"],
            "jumlah_bidang": len(ulang["bidang"])}
