# Modul Wewenang Berdiri Badan Internet Von.
#
# Menegakkan Piagam Wewenang Berdiri (charter.json, sejak v3):
# setiap perbuatan runtime diklasifikasikan SEBELUM dilakukan menjadi:
#   Kelas A — JALAN SENDIRI: tanpa izin, tanpa laporan wajib.
#   Kelas B — JALAN + LAPOR TERCATAT: jalan di bawah wewenang berdiri,
#             wajib meninggalkan entri jurnal "laporan-wewenang".
#   Kelas C — BERHENTI DAN MINTA IZIN: tidak pernah jalan sendiri;
#             diblokir, dicatat sebagai entri jurnal "wewenang-tolak"
#             dan baris log penolakan.
# Perbuatan yang tidak dikenal piagam diatur HUKUM PENUTUP piagam
# v12 (ketetapan Han 24 Des 2026: "boleh selama tidak mengubah
# dasar han dan keuangan"): perbuatan BELUM BERNAMA boleh berjalan
# sebagai Kelas B dengan syarat keras — dinamai dan didefinisikan
# oleh badan pada saat pertama dilakukan (entri jurnal
# "perbuatan-baru-dinamai"), wajib laporan wewenang seperti
# Kelas B, dan namanya masuk daftar pantauan untuk dinilai pada
# siklus nilai-diri berikutnya. Dua TEMBOK KERAS tidak ikut
# dilonggarkan: perbuatan belum bernama yang menyentuh (A) dasar
# Han/fondasi atau (B) keuangan tetap Kelas C seketika. Bidang
# perbuatan dinyatakan oleh pelaku tugas; bidang yang tidak jelas
# berhenti (ketidakjelasan yang menyentuh uang/fondasi dianggap
# menyentuh). Perbuatan Kelas C yang SUDAH BERNAMA tetap Kelas C
# apa adanya — ketetapan ini hanya mengubah bawaan untuk yang
# belum bernama.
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

# Hukum penutup piagam v12: kelas semu untuk perbuatan belum
# bernama yang lolos dua tembok keras. Di permukaan (hasil
# periksa, langkah tugas) ia berjalan persis sebagai Kelas B.
KELAS_BELUM_BERNAMA = "belum-bernama"
# Bidang yang menyentuh tembok keras: fondasi (dasar Han) dan
# keuangan. Perbuatan belum bernama berbidang ini = Kelas C.
BIDANG_TEMBOK_KERAS = ("fondasi", "keuangan")
# Nilai bidang yang berarti TIDAK JELAS: badan wajib menyatakan
# bidang sebelum jalan; yang tidak jelas berhenti.
BIDANG_TIDAK_JELAS = ("", "tidak-jelas", "belum-jelas",
                      "tidak-diketahui", "tak-jelas", "campuran",
                      "ragu")


def normalisasi_bidang(bidang):
    if bidang is None:
        return None
    return str(bidang).strip().lower()


def bidang_tidak_jelas(bidang):
    b = normalisasi_bidang(bidang)
    return b is None or b in BIDANG_TIDAK_JELAS


def pindai_daftar_pantauan(entri_jurnal):
    """Daftar pantauan hukum penutup: semua perbuatan yang pernah
    dinamai badan lewat entri jurnal "perbuatan-baru-dinamai",
    untuk dinilai pada siklus nilai-diri berikutnya. Jurnal adalah
    sumber kebenarannya; daftar ini hasil pindaian, bukan berkas
    terpisah."""
    daftar = []
    for e in entri_jurnal or []:
        if e.get("jenis") != "perbuatan-baru-dinamai":
            continue
        try:
            payload = json.loads(e.get("isi", ""))
        except Exception:
            payload = {"perbuatan": None, "isi_mentah": e.get("isi", "")}
        if isinstance(payload, dict):
            payload = dict(payload)
            payload.setdefault("entri_id", e.get("id"))
            payload.setdefault("seq", e.get("seq"))
            daftar.append(payload)
    return daftar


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
        self.tercatat_belum_bernama = 0
        self.daftar_pantauan_sesi = []

    def kelas(self, perbuatan, bidang=None):
        """Kelas satu perbuatan, diperiksa BERURUTAN menurut hukum
        penutup piagam v12:
          1. bernama A/B/C di piagam -> kelasnya apa adanya
             (bernama C tetap C, bidang apa pun);
          2. belum bernama + bidang menyentuh tembok keras
             (fondasi/keuangan) -> C;
          3. belum bernama + bidang tidak jelas -> C (berhenti;
             badan wajib menyatakan bidang sebelum jalan);
          4. belum bernama + bidang jelas di luar tembok keras
             -> "belum-bernama" (berjalan sebagai B bersyarat).
        Piagam lama yang bawaannya bukan "belum-bernama" mempertahankan
        perilaku lamanya (bawaan dipakai apa adanya)."""
        if perbuatan in self.peta:
            return self.peta[perbuatan]
        if self.bawaan != KELAS_BELUM_BERNAMA:
            return self.bawaan
        b = normalisasi_bidang(bidang)
        if b in BIDANG_TEMBOK_KERAS:
            return "C"
        if bidang_tidak_jelas(bidang):
            return "C"
        return KELAS_BELUM_BERNAMA

    def periksa(self, perbuatan, keterangan="", bidang=None, definisi=None):
        """Klasifikasikan dan tegakkan. Kembalikan dict hasil:
        {perbuatan, kelas, diizinkan, belum_bernama, alasan?}.
        Kelas A: langsung. Kelas B: tulis entri laporan-wewenang
        dulu, lalu izinkan. Kelas C: tulis entri wewenang-tolak +
        log, TIDAK diizinkan. Kelas semu "belum-bernama" (hukum
        penutup v12): badan WAJIB menamai dan mendefinisikan
        perbuatan itu lebih dulu lewat entri jurnal
        "perbuatan-baru-dinamai" (nama, definisi, bidang, alasan),
        lalu berjalan persis sebagai Kelas B (laporan-wewenang
        wajib) dan namanya masuk daftar pantauan nilai-diri."""
        k = self.kelas(perbuatan, bidang)
        versi = self.piagam.get("versi", 3)
        belum_bernama = perbuatan not in self.peta
        if k == KELAS_BELUM_BERNAMA:
            self.tercatat["B"] = self.tercatat.get("B", 0) + 1
            self.tercatat_belum_bernama += 1
            payload = {
                "perbuatan": perbuatan,
                "definisi": (definisi or keterangan or
                             "didefinisikan dari keterangan langkah "
                             "pada saat pertama dilakukan"),
                "bidang": normalisasi_bidang(bidang),
                "alasan": keterangan,
                "kelas_hasil": "B (belum-bernama, hukum penutup v12)",
                "dasar": ("ketetapan Han 24 Des 2026: boleh selama "
                          "tidak mengubah dasar han dan keuangan"),
                "pantauan": ("menunggu penilaian siklus nilai-diri "
                             "berikutnya"),
            }
            self.daftar_pantauan_sesi.append(payload)
            if self.penulis is not None:
                self.penulis.tulis(
                    "perbuatan-baru-dinamai",
                    json.dumps(payload, ensure_ascii=False))
                self.penulis.tulis(
                    "laporan-wewenang",
                    f"Perbuatan BELUM BERNAMA dijalankan sebagai "
                    f"kelas B di bawah hukum penutup Wewenang "
                    f"Berdiri v{versi}: {perbuatan} (bidang "
                    f"{payload['bidang']}). {keterangan}".strip())
            return {"perbuatan": perbuatan, "kelas": "B",
                    "kelas_semu": KELAS_BELUM_BERNAMA,
                    "belum_bernama": True, "bidang": payload["bidang"],
                    "diizinkan": True}
        self.tercatat[k] = self.tercatat.get(k, 0) + 1
        if k == "A":
            return {"perbuatan": perbuatan, "kelas": "A",
                    "belum_bernama": False, "diizinkan": True}
        if k == "B":
            if self.penulis is not None:
                self.penulis.tulis(
                    "laporan-wewenang",
                    f"Perbuatan kelas B dijalankan di bawah Wewenang "
                    f"Berdiri v{versi}: {perbuatan}. {keterangan}".strip())
            return {"perbuatan": perbuatan, "kelas": "B",
                    "belum_bernama": False, "diizinkan": True}
        if belum_bernama and self.bawaan == KELAS_BELUM_BERNAMA:
            b = normalisasi_bidang(bidang)
            if b in BIDANG_TEMBOK_KERAS:
                sebab = (f"perbuatan belum bernama berbidang {b} "
                         f"menyentuh TEMBOK KERAS hukum penutup "
                         f"({'dasar Han/fondasi' if b == 'fondasi' else 'keuangan'})")
            else:
                sebab = ("perbuatan belum bernama dengan bidang "
                         "tidak dinyatakan/tidak jelas; hukum "
                         "penutup mewajibkan bidang dinyatakan "
                         "sebelum jalan dan ketidakjelasan berhenti")
            alasan = (f"perbuatan kelas C DIBLOKIR oleh Wewenang Berdiri "
                      f"v{versi}: {perbuatan}. {sebab}. {keterangan} "
                      f"Perbuatan kelas C tidak pernah jalan sendiri; "
                      f"menunggu izin pemilik (Han).").strip()
        else:
            alasan = (f"perbuatan kelas C DIBLOKIR oleh Wewenang Berdiri v{versi}: "
                      f"{perbuatan}. {keterangan} Perbuatan kelas C tidak "
                      f"pernah jalan sendiri; menunggu izin pemilik (Han).").strip()
        if self.catat_log is not None:
            self.catat_log(alasan)
        if self.penulis is not None:
            self.penulis.tulis("wewenang-tolak", alasan)
        return {"perbuatan": perbuatan, "kelas": "C",
                "belum_bernama": belum_bernama,
                "diizinkan": False, "alasan": alasan}

    def catat_tolak(self, perbuatan, alasan):
        """Catat penolakan TERCATAT (log + entri jurnal wewenang-tolak)
        untuk perbuatan yang lolos klasifikasi kelas tetapi gagal
        syarat pelaksanaan — misalnya belanja dana mandiri (Kelas B)
        yang melebihi saldo tercatat (piagam v5, pasal Dana Mandiri).
        Penolakan ini bukan klasifikasi Kelas C; ia adalah penegakan
        syarat perbuatan itu sendiri, dan tetap tidak pernah diam."""
        if self.catat_log is not None:
            self.catat_log(alasan)
        if self.penulis is not None:
            self.penulis.tulis("wewenang-tolak", alasan)
        return {"perbuatan": perbuatan, "diizinkan": False,
                "alasan": alasan}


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
            "catatan": ("anggaran nol hanya mengikat uang yang BUKAN "
                        "dana mandiri (piagam v5, pasal Dana Mandiri)"),
        },
        "dana_mandiri": piagam.get("dana_mandiri"),
        "misi_berdiri": piagam.get("misi_berdiri"),
        "otentikasi_perintah": piagam.get("otentikasi_perintah"),
        "perbaikan_diri": piagam.get("perbaikan_diri"),
        "kelas": kelas,
        "bawaan_perbuatan_tak_dikenal": wb.get("bawaan_perbuatan_tak_dikenal"),
        "hukum_penutup": wb.get("hukum_penutup"),
    }
