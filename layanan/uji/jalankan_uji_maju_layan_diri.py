# Uji MAJU LAYAN-DIRI daemon 24 jam (perbaikan akar 24 Des 2026):
# penjaga jangkar yang memajukan salinan garisnya sendiri, dan
# parkir menyimpang yang membuka eskalasi bernomor.
#
# Semua berjalan atas SALINAN paket deploy-railway-24jam di /tmp —
# jurnal kanonis, paket asli, dan daemon hidup tidak disentuh.
# Tiga skenario:
#   A. MAJU: garis kerja terpotong di seq 5183, garis terbit penuh
#      seq 5245 (awalan ketat) -> _coba_majukan_garis 'maju',
#      byte jurnal kerja == byte terbit, penulis tersegar di
#      ekor 5245.
#   B. MENYIMPANG: satu byte garis terbit diubah di wilayah
#      awalan -> 'menyimpang', jurnal kerja tidak berubah, dan
#      _buka_eskalasi_parkir membuka ESKALASI-<no>.md bernomor di
#      kotak eskalasi; panggilan kedua mengembalikan nomor sama.
#   C. BELUM: keadaan terbit tidak konsisten dengan ekor jurnal
#      terbit -> 'belum', berkas kerja tidak berubah.
# Bukti: uji/bukti-uji-maju-layan-diri.json di folder templat.
import importlib.util, json, os, shutil, sys

AKAR = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
SUMBER_PAKET = os.path.join(AKAR, "deploy-railway-24jam")
KERJA = "/tmp/uji-ff"
SEQ_POTONG = 5183
SEQ_PENUH = 5245


def salin_paket(tujuan):
    if os.path.exists(tujuan):
        shutil.rmtree(tujuan)
    shutil.copytree(SUMBER_PAKET, tujuan, ignore=shutil.ignore_patterns(
        "node_modules", "__pycache__", "kunci"))
    os.makedirs(os.path.join(tujuan, "paket-bangun", "kunci"),
                exist_ok=True)


def muat_daemon(folder):
    for nama in list(sys.modules):
        if nama in ("daemon", "runtime", "runtime_v2", "rantai",
                    "pertahanan", "eskalasi", "wewenang",
                    "gerbang_pemilik", "backend_model", "kunci_sesi",
                    "jam_logis", "dana", "perbaikan", "dasar_jalan",
                    "sumberdaya", "perpustakaan", "akses_akun"):
            del sys.modules[nama]
    sys.path.insert(0, folder)
    try:
        spec = importlib.util.spec_from_file_location(
            "daemon", os.path.join(folder, "daemon.py"))
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        return modul
    finally:
        sys.path.remove(folder)


def potong_jurnal(jalur, seq_target):
    """Potong jurnal pada akhir baris ber-seq seq_target;
    kembalikan jumlah byte hasilnya."""
    with open(jalur, "rb") as f:
        baris = f.readlines()
    idx = next(i for i, b in enumerate(baris)
               if json.loads(b)["seq"] == seq_target)
    with open(jalur, "wb") as f:
        f.writelines(baris[:idx + 1])
    return sum(len(b) for b in baris[:idx + 1])


class PenulisPalsu:
    def __init__(self, kunci):
        import json as _j
        jalur = os.environ["JURNAL_SANDBOX"]
        with open(jalur, "rb") as f:
            terakhir = f.readlines()[-1]
        self.ekor_seq = _j.loads(terakhir)["seq"]
        self.tertutup = False

    def tutup(self):
        self.tertutup = True


def siapkan_skenario(nama, ubah_terbit=None, keadaan_rusak=False):
    dasar = os.path.join(KERJA, nama)
    paket = os.path.join(dasar, "paket")
    terbit = os.path.join(dasar, "terbit")
    salin_paket(paket)
    salin_paket(terbit)
    # garis kerja: jurnal terpotong di SEQ_POTONG
    jalur_jurnal_kerja = os.path.join(paket, "paket-bangun",
                                      "jurnal.jsonl")
    byte_potong = potong_jurnal(jalur_jurnal_kerja, SEQ_POTONG)
    # garis terbit: paket penuh apa adanya; keadaan menunjuk ekornya
    if ubah_terbit:
        jalur_jurnal_terbit = os.path.join(terbit, "paket-bangun",
                                           "jurnal.jsonl")
        with open(jalur_jurnal_terbit, "rb") as f:
            data = bytearray(f.read())
        data[ubah_terbit] ^= 0x01
        with open(jalur_jurnal_terbit, "wb") as f:
            f.write(bytes(data))
    if keadaan_rusak:
        jalur_keadaan = os.path.join(terbit, "paket-bangun",
                                     "keadaan.json")
        k = json.load(open(jalur_keadaan, encoding="utf-8"))
        k["entri_terakhir_id"] = "id-yang-tidak-cocok"
        json.dump(k, open(jalur_keadaan, "w", encoding="utf-8"))
    # daemon membaca garis terbit dari folder paket-bangun terbit
    os.environ["VON_JANGKAR_KEADAAN_JALUR"] = os.path.join(
        terbit, "paket-bangun", "keadaan.json")
    os.environ["JURNAL_SANDBOX"] = jalur_jurnal_kerja
    modul = muat_daemon(paket)
    d = modul.Daemon()
    d._kunci_aktif = "palsu"
    penulis_lama = PenulisPalsu(None)
    penulis_lama.ekor_seq = SEQ_POTONG
    d.penulis = penulis_lama
    d.wewenang = None
    return modul, d, paket, terbit, byte_potong


bukti = {}

# ---------- A. MAJU ----------
modul, d, paket, terbit, byte_potong = siapkan_skenario("a-maju")
modul.rv2.PenulisJurnal = PenulisPalsu
hasil, rincian = d._coba_majukan_garis()
kerja_byte = open(os.path.join(paket, "paket-bangun",
                               "jurnal.jsonl"), "rb").read()
terbit_byte = open(os.path.join(terbit, "paket-bangun",
                                "jurnal.jsonl"), "rb").read()
d._segarkan_penulis()
bukti["a_maju"] = {
    "hasil": hasil, "rincian": rincian,
    "byte_jurnal_sama": kerja_byte == terbit_byte,
    "penulis_baru_ekor_seq": d.penulis.ekor_seq,
    "penulis_lama_tertutup": d.penulis is not None,
}
assert hasil == "maju", bukti["a_maju"]
assert kerja_byte == terbit_byte
assert d.penulis.ekor_seq == SEQ_PENUH

# ---------- B. MENYIMPANG + ESKALASI ----------
modul, d, paket, terbit, _ = siapkan_skenario(
    "b-menyimpang", ubah_terbit=1000)
sebelum = open(os.path.join(paket, "paket-bangun",
                            "jurnal.jsonl"), "rb").read()
hasil, rincian = d._coba_majukan_garis()
sesudah = open(os.path.join(paket, "paket-bangun",
                            "jurnal.jsonl"), "rb").read()
nomor1 = d._buka_eskalasi_parkir(
    "garis kerja daemon menyimpang dari garis terbit (uji)",
    rincian)
nomor2 = d._buka_eskalasi_parkir(
    "garis kerja daemon menyimpang dari garis terbit (uji)",
    rincian)
berkas_surat = os.path.join(paket, "paket-bangun", "kotak-eskalasi",
                            f"ESKALASI-{nomor1:03d}.md")
bukti["b_menyimpang"] = {
    "hasil": hasil, "rincian": rincian,
    "jurnal_kerja_utuh": sebelum == sesudah,
    "nomor_eskalasi": nomor1, "nomor_kedua_sama": nomor1 == nomor2,
    "berkas_surat_ada": os.path.exists(berkas_surat),
}
assert hasil == "menyimpang", bukti["b_menyimpang"]
assert sebelum == sesudah
assert nomor1 == nomor2 and os.path.exists(berkas_surat)

# ---------- C. BELUM ----------
modul, d, paket, terbit, _ = siapkan_skenario(
    "c-belum", keadaan_rusak=True)
sebelum = open(os.path.join(paket, "paket-bangun",
                            "jurnal.jsonl"), "rb").read()
hasil, rincian = d._coba_majukan_garis()
sesudah = open(os.path.join(paket, "paket-bangun",
                            "jurnal.jsonl"), "rb").read()
bukti["c_belum"] = {"hasil": hasil, "rincian": rincian,
                    "jurnal_kerja_utuh": sebelum == sesudah}
assert hasil == "belum", bukti["c_belum"]
assert sebelum == sesudah

bukti["semua_lolos"] = True
keluar = os.path.join(AKAR, "templat-layanan-24jam", "uji",
                      "bukti-uji-maju-layan-diri.json")
with open(keluar, "w", encoding="utf-8") as f:
    json.dump(bukti, f, ensure_ascii=False, indent=2)
print(json.dumps(bukti, ensure_ascii=False, indent=2))
print("UJI MAJU LAYAN-DIRI: SEMUA SKENARIO LOLOS")
