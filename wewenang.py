# Modul Wewenang Berdiri Badan Internet Von.
#
# Menegakkan Piagam Wewenang Berdiri (charter.json versi 3): setiap
# perbuatan runtime diklasifikasikan SEBELUM dilakukan menjadi:
#   Kelas A — JALAN SENDIRI: tanpa izin, tanpa laporan wajib.
#   Kelas B — JALAN + LAPOR TERCATAT: jalan di bawah wewenang berdiri,
#             wajib meninggalkan entri jurnal "laporan-wewenang".
#   Kelas C — BERHENTI DAN MINTA IZIN: tidak pernah jalan sendiri;
#             diblokir, dicatat sebagai entri jurnal "wewenang-tolak"
#             dan baris log penolakan.
# Perbuatan yang tidak dikenal piagam diperlakukan sebagai Kelas C
# (gagal-tertutup / fail-closed).
#
# Registrasi piagam: piagam v3 membawa bidang "registrasi" berisi
# hash + tanda tangan Ed25519 atas bentuk kanonis piagam. Bentuk
# kanonis mengecualikan bidang "registrasi" itu sendiri dan keadaan
# dinamis "saklar_mati.aktif" (saklar adalah kendali hidup pemilik,
# bukan teks berdiri). Runtime hanya MEMVERIFIKASI registrasi; yang
# meregistrasi ulang adalah alat pemilik (naik_piagam_v3.py /
# buat_paket.py), tidak pernah runtime.
import copy, hashlib, json, os

from rantai import verifikasi_byte

BERKAS_PENCABUTAN = "pencabutan.json"


def bentuk_kanonis_piagam(piagam):
    salin = copy.deepcopy(piagam)
    salin.pop("registrasi", None)
    saklar = salin.get("saklar_mati")
    if isinstance(saklar, dict):
        saklar.pop("aktif", None)
    return json.dumps(salin, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def hash_piagam(piagam):
    return hashlib.sha256(bentuk_kanonis_piagam(piagam)).hexdigest()


def verifikasi_registrasi(piagam, kunci_publik_genesis_b64):
    """Kembalikan (sah: bool, rincian: dict). Sah hanya bila hash cocok,
    kunci registrasi sama dengan kunci publik genesis umpan sendiri,
    dan tanda tangan Ed25519 atas bentuk kanonis terverifikasi."""
    reg = piagam.get("registrasi")
    if not isinstance(reg, dict):
        return False, {"alasan": "piagam tidak membawa registrasi"}
    h = hash_piagam(piagam)
    if reg.get("hash_piagam") != h:
        return False, {"alasan": "hash piagam tidak cocok dengan registrasi",
                       "hash_hitung": h, "hash_registrasi": reg.get("hash_piagam")}
    if reg.get("kunci_publik") != kunci_publik_genesis_b64:
        return False, {"alasan": "kunci registrasi bukan kunci genesis badan ini"}
    if not verifikasi_byte(bentuk_kanonis_piagam(piagam), reg.get("tanda", ""),
                           kunci_publik_genesis_b64):
        return False, {"alasan": "tanda tangan registrasi tidak sah"}
    return True, {"hash_piagam": h, "waktu_registrasi": reg.get("waktu_registrasi")}


def pencabutan_aktif(direktori_paket):
    """Wewenang berdiri dicabut bila berkas pencabutan ada di paket
    bangun dan menyatakan dicabut=true. Hanya pemilik yang membuat
    atau menghapus berkas ini."""
    jalur = os.path.join(direktori_paket, BERKAS_PENCABUTAN)
    if not os.path.exists(jalur):
        return False, None
    try:
        with open(jalur, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as ex:
        # Berkas pencabutan rusak diperlakukan sebagai pencabutan
        # (gagal-tertutup): lebih aman berhenti daripada jalan.
        return True, {"alasan": f"berkas pencabutan tidak terbaca: {ex}"}
    if data.get("dicabut"):
        return True, data
    return False, data


def peta_kelas(piagam):
    """Bangun peta perbuatan -> kelas dari piagam v3."""
    peta = {}
    wb = piagam.get("wewenang_berdiri", {})
    for kelas, isi in wb.get("kelas", {}).items():
        for perbuatan in isi.get("perbuatan", []):
            peta[perbuatan] = kelas
    return peta


class Wewenang:
    """Pemeriksa wewenang satu sesi. penulis: objek PenulisJurnal
    runtime (boleh None bila jurnal belum boleh ditulis, misalnya
    sebelum rantai terverifikasi — dalam keadaan itu kelas B/C tidak
    boleh terjadi). catat_log: fungsi pencatat penolakan ke log."""

    def __init__(self, piagam, penulis=None, catat_log=None):
        self.piagam = piagam
        self.peta = peta_kelas(piagam)
        self.bawaan = piagam.get("wewenang_berdiri", {}).get(
            "bawaan_perbuatan_tak_dikenal", "C")
        self.penulis = penulis
        self.catat_log = catat_log
        self.tercatat = {"A": 0, "B": 0, "C": 0}

    def kelas(self, perbuatan):
        return self.peta.get(perbuatan, self.bawaan)

    def periksa(self, perbuatan, keterangan=""):
        """Klasifikasikan dan tegakkan. Kembalikan dict hasil:
        {perbuatan, kelas, diizinkan, alasan?}. Kelas A: langsung.
        Kelas B: tulis entri laporan-wewenang dulu, lalu izinkan.
        Kelas C: tulis entri wewenang-tolak + log, TIDAK diizinkan."""
        k = self.kelas(perbuatan)
        self.tercatat[k] = self.tercatat.get(k, 0) + 1
        versi = self.piagam.get("versi", 3)
        if k == "A":
            return {"perbuatan": perbuatan, "kelas": "A", "diizinkan": True}
        if k == "B":
            if self.penulis is not None:
                self.penulis.tulis(
                    "laporan-wewenang",
                    f"Perbuatan kelas B dijalankan di bawah Wewenang "
                    f"Berdiri v{versi}: {perbuatan}. {keterangan}".strip())
            return {"perbuatan": perbuatan, "kelas": "B", "diizinkan": True}
        alasan = (f"perbuatan kelas C DIBLOKIR oleh Wewenang Berdiri v{versi}: "
                  f"{perbuatan}. {keterangan} Perbuatan kelas C tidak "
                  f"pernah jalan sendiri; menunggu izin pemilik (Han).").strip()
        if self.catat_log is not None:
            self.catat_log(alasan)
        if self.penulis is not None:
            self.penulis.tulis("wewenang-tolak", alasan)
        return {"perbuatan": perbuatan, "kelas": "C",
                "diizinkan": False, "alasan": alasan}


def status_wewenang(piagam, direktori_paket, kunci_publik_genesis_b64=None):
    """Ringkasan sisa wewenang berdiri untuk perintah --status-wewenang.
    Murni membaca; tidak menulis apa pun."""
    wb = piagam.get("wewenang_berdiri", {})
    dicabut, info_cabut = pencabutan_aktif(direktori_paket)
    registrasi = {"teregistrasi": isinstance(piagam.get("registrasi"), dict)}
    if kunci_publik_genesis_b64:
        sah, rincian = verifikasi_registrasi(piagam, kunci_publik_genesis_b64)
        registrasi["sah"] = sah
        registrasi.update(rincian)
    anggaran = piagam.get("anggaran", {})
    kelas = {}
    for k, isi in wb.get("kelas", {}).items():
        kelas[k] = {"nama": isi.get("nama"),
                    "jumlah_perbuatan": len(isi.get("perbuatan", [])),
                    "perbuatan": isi.get("perbuatan", [])}
    return {
        "badan": piagam.get("badan"),
        "versi_piagam": piagam.get("versi"),
        "satu_dasar": piagam.get("satu_dasar"),
        "wewenang_berlaku": (not dicabut) and not piagam.get("saklar_mati", {}).get("aktif"),
        "saklar_mati_aktif": bool(piagam.get("saklar_mati", {}).get("aktif")),
        "pencabutan_aktif": dicabut,
        "pencabutan_info": info_cabut,
        "registrasi": registrasi,
        "anggaran": {
            "mata_uang": anggaran.get("mata_uang"),
            "batas_total": anggaran.get("batas_total"),
            "batas_per_siklus": anggaran.get("batas_per_siklus"),
            "sisa_wewenang_belanja": anggaran.get("batas_total", 0),
        },
        "kelas": kelas,
        "bawaan_perbuatan_tak_dikenal": wb.get("bawaan_perbuatan_tak_dikenal"),
    }
