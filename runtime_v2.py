# Runtime Badan Internet Von v2 — RUNTIME HIDUP BERKELANJUTAN.
#
# Beda pokok dari runtime.py (v1, satu siklus = satu catatan lalu tidur):
# satu kali bangun = satu SESI KERJA PANJANG yang mengerjakan BANYAK
# langkah dari antrean pekerjaan persisten sampai antrean kosong atau
# batas sesi piagam tercapai.
#
# Alur sesi:
#   bangun -> baca piagam + periksa saklar mati -> verifikasi rantai
#   jurnal sendiri -> tegakkan anggaran (backend) -> tulis entri
#   "sesi-mulai" bertanda tangan -> kerjakan langkah demi langkah:
#     * hasil tiap langkah dicatat atomik ke antrean.json SEBELUM
#       langkah berikutnya dimulai (inilah titik lanjut yang tahan bunuh)
#     * setiap IRAMA_CHECKPOINT langkah (piagam sesi, bawaan 3) tulis
#       entri "checkpoint" bertanda tangan ke jurnal sendiri
#     * denyut.json diperbarui setiap langkah
#     * saklar mati diperiksa ulang setiap IRAMA_SAKLAR langkah
#       (piagam sesi, bawaan 2); bila aktif di tengah sesi: berhenti
#       aman, TANPA menulis jurnal lagi, kode keluar 6
#   -> tugas habis langkahnya: entri "tugas-selesai" + status selesai
#   -> FASE SUSUN-PROGRAM (wajib, sebelum tidur): badan menyusun
#      program berikutnya dari catatannya sendiri lewat
#      musyawarah lapisan pemikir (modul susun_program) — tugas
#      lahir bersumber "badan-sendiri", rasio asal-usul tercatat
#      di entri "susun-program"; antrean kosong sesudah fase
#      adalah cacat bernama, bukan keadaan sah
#   -> antrean kosong / batas sesi: entri "sesi-selesai", simpan
#      keadaan, tidur (proses keluar).
#
# Bila proses dibunuh paksa (kill -9) di tengah sesi, tidak ada
# langkah yang hilang atau terduplikasi: antrean.json menyimpan
# langkah_selesai + hasil per langkah secara atomik per langkah, dan
# sesi berikutnya melanjutkan dari langkah_selesai + 1. Checkpoint
# jurnal adalah bukti bertanda tangan atas kemajuan itu, bukan
# sumber kebenaran langkah (sumbernya antrean).
#
# Kode keluar: 0 sesi selesai wajar; 6 berhenti di tengah sesi karena
# saklar mati; 7 wewenang berdiri dicabut (berkas pencabutan aktif,
# saat bangun atau di tengah sesi); 4 saklar mati aktif saat bangun;
# 5 anggaran terlampaui; 3 rantai rusak; 2 piagam/keadaan/antrean
# tidak sah (termasuk registrasi piagam v3 tidak sah); 8 kunci sesi
# dipegang sesi lain yang sedang berjalan (anti dua penulis —
# insiden cabang seq 741, 24 Des 2026); 9 pemeriksaan pertahanan
# diri gagal saat bangun (sesi berhenti aman sesudah menulis entri
# jurnal "pertahanan-berhenti", tanpa mengerjakan langkah apa pun).
#
# BUKTI-SEBELUM-EFEK (pengetatan disetujui pemilik 24 Des 2026
# 06:53 JST; preseden Janus): gerbang Wewenang menulis entri
# jurnal "usulan-putusan" bertanda tangan SEBELUM efek langkah
# apa pun dilepas (lihat wewenang.py). Gelung sesi menetapkan
# konteks langkah ke gerbang sebelum dispatch, lalu menautkan
# hasil langkah ke entri putusannya (putusan_id/putusan_seq pada
# catatan hasil antrean), dan entri checkpoint/tugas-selesai
# membawa rujukan putusan per langkah — rantai putusan -> efek
# dapat diturunkan ulang auditor dari jurnal saja.
import base64, json, os, sys, time

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
import jam_logis
import kunci_sesi
from rantai import (hash_entri, tanda_entri, kunci_dari_benih,
                    validasi_umpan, validasi_umpan_lengkap, RantaiRusak)
from backend_model import pilih_backend
import dana
import gerbang_pemilik
import sumberdaya
import perbaikan
import perpustakaan
import dasar_jalan
import pertahanan

# DASAR PEMIKIR (perintah Han 24 Des 2026 15:21 JST): lapisan
# musyawarah di atas tangga otak (modul pemikir + tangga_otak).
# Dimuat aman seperti modul tangan: kegagalan memuat tidak
# menghentikan sesi; jenis tugas musyawarah/nilai-model dicatat
# tidak tersedia.
try:
    import pemikir as _pemikir
except Exception:  # modul pemikir belum terpasang di rumah ini
    _pemikir = None

# FASE SUSUN-PROGRAM (perintah pemilik 24 Des 2026 15:41 JST):
# langkah wajib penutup sesi — badan menyusun program
# berikutnya dari catatannya sendiri (modul susun_program).
# Dimuat aman seperti modul lain: kegagalan memuat dicatat
# sebagai entri jurnal saat penutupan, bukan disembunyikan.
try:
    import susun_program as _susun_program
except Exception:  # modul susun-program belum terpasang
    _susun_program = None
try:
    import peningkatan_kode as _peningkatan_kode
except Exception:  # modul peningkatan kode belum terpasang
    _peningkatan_kode = None

# ORGAN PELAKSANA (perintah pemilik 24 Des 2026 18:20 JST):
# jenis tugas "laksana" menjalankan skrip terdaftar dari
# folder skrip-laksana paket sendiri lewat gerbang Wewenang
# (modul pelaksana). Dimuat aman seperti modul lain: kegagalan
# memuat dicatat sebagai modul-tidak-tersedia pada langkahnya.
try:
    import pelaksana as _pelaksana
except Exception:  # modul pelaksana belum terpasang
    _pelaksana = None

# GELUNG PEROLEHAN KEMAMPUAN (pasal Tangan Internet): modulnya
# tinggal di folder tangan-internet/modul di samping runtime ini.
# Kegagalan memuatnya tidak menghentikan sesi: jenis tugas
# cari-kemampuan dicatat tidak tersedia (lihat cabang dispatch).
_MODUL_TANGAN = os.path.join(DIREKTORI, "tangan-internet", "modul")
if _MODUL_TANGAN not in sys.path:
    sys.path.insert(0, _MODUL_TANGAN)
try:
    import cari_kemampuan as _cari_kemampuan
except Exception:  # modul tangan belum terpasang di rumah ini
    _cari_kemampuan = None

# JALUR ESKALASI MANUSIA (piagam v11, pasal Eskalasi): langkah
# tugas yang berhenti di gerbang manusia melahirkan surat
# eskalasi ke induk (+ pemberitahuan Reddit ke pemilik). Modul
# dimuat aman seperti gelung: kegagalan memuat tidak menghentikan
# sesi, dan kegagalan eskalasi dicatat terbuka, tidak disembunyikan.
try:
    import eskalasi as _eskalasi
except Exception:  # modul eskalasi belum terpasang di rumah ini
    _eskalasi = None
from wewenang import (Wewenang, pencabutan_aktif, verifikasi_registrasi,
                      status_wewenang)
from runtime import (PAKET, JALUR_KUNCI, JALUR_JURNAL, JALUR_PIAGAM,
                     JALUR_KEADAAN, JALUR_HLC, BADAN, AWALAN,
                     baca_json, baca_jurnal, catat_penolakan, sekarang)

JALUR_ANTREAN = os.path.join(PAKET, "antrean.json")
JALUR_DENYUT = os.path.join(PAKET, "denyut.json")
JALUR_TITIK_PUBLIK = os.path.join(PAKET, "titik-publik-simulasi.json")
JALUR_RUMAH_BARU = os.path.join(PAKET, "rumah-baru-simulasi")
JALUR_ANTREAN_PEMILIK = os.path.join(PAKET, "antrean-pemilik.json")


def simpan_json_atomik(jalur, data):
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)


def baca_antrean():
    if not os.path.exists(JALUR_ANTREAN):
        return {"versi": 1, "tugas": []}
    data = baca_json(JALUR_ANTREAN)
    if not isinstance(data.get("tugas"), list):
        raise ValueError("antrean.json tidak sah: bidang tugas hilang")
    return data


class PenulisJurnal:
    """Menulis entri v2 bertanda tangan ke jurnal badan ini sendiri,
    melanjutkan seq/prev dari ekor yang sudah terverifikasi.

    PENEGAKAN KUNCI SESI DI LAPIS PENULIS (perbaikan akar cabang
    seq 2134, 24 Des 2026): penulis mengambil kunci sesi anti dua
    penulis saat dibangun — kunci yang sama yang diambil runtime.
    Bila kunci sedang dipegang PROSES LAIN, pembangunan penulis
    melempar kunci_sesi.SesiTerkunci dan tidak ada penulisan apa
    pun: tidak ada lagi jalan menulis jurnal yang melompati kunci,
    termasuk dari skrip uji. Runtime yang sudah memegang kunci
    membangun penulisnya di bawah pegangan yang sama (refcount).
    Penulis menutup pegangannya dengan tutup(); pemilik penulis
    yang akan menyerahkan jurnal ke proses sesi lain WAJIB
    menutupnya dulu. Sebagai sabuk kedua, tulis() memeriksa
    kesegaran ekor dari berkas sebelum menulis: ekor yang sudah
    maju oleh penulis lain membuat penulisan ditolak (ekor basi),
    tidak pernah bercabang."""

    def __init__(self, kunci_publik_aktif):
        if kunci_sesi.pegang() is None:
            raise kunci_sesi.SesiTerkunci(
                kunci_sesi.pesan_terkunci("PenulisJurnal"))
        self._kunci_dipegang = True
        # EPOCH FENCING: penulis terikat pada epoch pegangan saat
        # ia dibangun; tulis() menolak bila epoch sudah berganti
        # (pegangan ini pernah lepas dan diambil penulis lain).
        self._epoch = kunci_sesi.epoch_saat_ini()
        try:
            benih = open(JALUR_KUNCI, "rb").read()
            self.priv, pub = kunci_dari_benih(benih)
            if base64.b64encode(pub).decode("ascii") != kunci_publik_aktif:
                raise ValueError("kunci privat tidak cocok dengan kunci "
                                 "aktif jurnal (genesis atau hasil "
                                 "rotasi terakhir)")
            entri = baca_jurnal()
            self.seq = entri[-1]["seq"]
            self.prev = hash_entri(entri[-1])
        except Exception:
            self.tutup()
            raise

    def tutup(self):
        """Tutup pegangan kunci sesi penulis ini (satu refcount).
        Sesudah ditutup, penulis tidak bisa dipakai lagi."""
        if getattr(self, "_kunci_dipegang", False):
            self._kunci_dipegang = False
            kunci_sesi.lepas()

    def tulis(self, jenis, isi):
        if not self._kunci_dipegang:
            raise kunci_sesi.SesiTerkunci(
                "PenulisJurnal sudah ditutup; penulisan ditolak")
        # FENCING EPOCH: epoch pegangan proses ini harus tetap
        # epoch penulis ini. Epoch yang sudah maju berarti kunci
        # pernah lepas dan diambil penulis lain — penulis ini
        # basi dan ditolak, walau ekor kebetulan belum bergerak.
        if kunci_sesi.epoch_saat_ini() != self._epoch:
            raise kunci_sesi.SesiTerkunci(
                f"epoch penulis basi (epoch penulis {self._epoch}, "
                f"epoch pegangan kini {kunci_sesi.epoch_saat_ini()}); "
                "penulisan ditolak oleh fencing epoch")
        # Sabuk kedua anti cabang: ekor berkas harus persis ekor
        # yang penulis ini kenal. Ekor yang sudah maju = penulis
        # lain sudah menulis; menolak lebih aman daripada bercabang.
        entri_terkini = baca_jurnal()
        if (not entri_terkini or entri_terkini[-1]["seq"] != self.seq
                or hash_entri(entri_terkini[-1]) != self.prev):
            raise kunci_sesi.SesiTerkunci(
                "ekor jurnal sudah maju oleh penulis lain sejak "
                "penulis ini dibangun (ekor basi); penulisan "
                "ditolak agar rantai tidak bercabang")
        now = sekarang()
        e = {
            "v": 2,
            "id": now.strftime("%Y%m%dT%H%M%S") + f"-{AWALAN}-v2-{self.seq + 1}",
            "ts": now.isoformat(timespec="seconds"),
            "badan": BADAN,
            "jenis": jenis,
            "isi": isi,
            "seq": self.seq + 1,
            "prev": self.prev,
            "hlc": jam_logis.tick(JALUR_HLC),
        }
        e["tanda"] = tanda_entri(e, self.priv)
        with open(JALUR_JURNAL, "a", encoding="utf-8") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.seq = e["seq"]
        self.prev = hash_entri(e)
        return e


def saklar_aktif():
    return bool(baca_json(JALUR_PIAGAM)["saklar_mati"].get("aktif"))


def penghenti():
    """Kendali hidup pemilik yang menghentikan sesi: kembalikan
    'saklar-mati', 'pencabutan', atau None. Diperiksa setiap bangun
    (di sesi()) dan berkala di tengah sesi (irama saklar piagam)."""
    if saklar_aktif():
        return "saklar-mati"
    dicabut, _ = pencabutan_aktif(PAKET)
    if dicabut:
        return "pencabutan"
    return None


def tulis_denyut(sesi_id, status, tugas_id, langkah_ke, langkah_total):
    simpan_json_atomik(JALUR_DENYUT, {
        "badan": BADAN,
        "sesi": sesi_id,
        "status": status,
        "tugas_aktif": tugas_id,
        "langkah_ke": langkah_ke,
        "langkah_total_tugas": langkah_total,
        "ts": sekarang().isoformat(timespec="seconds"),
        "pid": os.getpid(),
    })


def rujukan_putusan_teks(hasil):
    """Baris rujukan Bukti-Sebelum-Efek untuk entri jurnal:
    menaut catatan hasil satu langkah ke entri putusan gerbangnya
    (id + seq entri usulan-putusan yang mendahului efeknya)."""
    if isinstance(hasil, dict) and hasil.get("putusan_id"):
        return (f" Rujukan putusan langkah {hasil.get('langkah')}: "
                f"{hasil['putusan_id']} (seq "
                f"{hasil.get('putusan_seq')}).")
    return ""


def rujukan_putusan_tugas_teks(tugas):
    """Rujukan putusan per langkah satu tugas sebagai JSON satu
    baris di ekor entri tugas-selesai: auditor menurunkan ulang
    rantai putusan -> efek dari berkas jurnal saja."""
    daftar = [{"langkah": h.get("langkah"),
               "putusan_id": h.get("putusan_id"),
               "putusan_seq": h.get("putusan_seq")}
              for h in tugas.get("hasil", [])
              if isinstance(h, dict) and h.get("putusan_id")]
    if not daftar:
        return ""
    return (" Rujukan putusan per langkah (Bukti-Sebelum-Efek): "
            + json.dumps(daftar, ensure_ascii=False))


def kerjakan_langkah(tugas, nomor):
    """Satu langkah kerja deterministik untuk tugas hitung-bertahap:
    langkah ke-i menambahkan i*i ke total berjalan dan menghasilkan
    satu baris laporan. Murni dari data tugas, tanpa jaringan/biaya,
    jadi langkah yang sama selalu menghasilkan hasil yang sama."""
    data = tugas["data"]
    total = 0
    for h in tugas["hasil"]:
        total += h["nilai"]
    nilai = nomor * nomor if data.get("pola", "kuadrat") == "kuadrat" else nomor
    total_baru = total + nilai
    return {
        "langkah": nomor,
        "nilai": nilai,
        "total_berjalan": total_baru,
        "baris": f"langkah {nomor}: +{nilai} = {total_baru}",
    }


def laksanakan_perbuatan(perbuatan, tugas, nomor, backend):
    """Pelaksanaan LOKAL (simulasi terukur, tanpa jaringan/biaya) untuk
    perbuatan kelas A/B pada tugas jenis rangkaian-perbuatan. Hanya
    dipanggil SESUDAH Wewenang mengizinkan; perbuatan kelas C tidak
    pernah sampai ke sini. Kembalikan teks hasil singkat."""
    if perbuatan == "baca-jurnal-sendiri":
        return f"membaca {len(baca_jurnal())} entri jurnal sendiri"
    if perbuatan == "baca-keadaan-sendiri":
        return f"keadaan sendiri terbaca (status {baca_json(JALUR_KEADAAN).get('status')})"
    if perbuatan == "tulis-denyut":
        return "denyut lokal diperbarui oleh gelung sesi"
    if perbuatan == "periksa-serpihan-sendiri":
        entri = baca_jurnal()
        validasi_umpan(entri, JALUR_JURNAL)
        return f"rantai sendiri diperiksa: {len(entri)} entri sah"
    if perbuatan == "susun-serpihan-sendiri":
        return "serpihan sendiri disusun ulang dalam ingatan: cocok dengan manifes lokal (simulasi)"
    if perbuatan == "panggil-backend-gratis":
        entri = baca_jurnal()
        keadaan = baca_json(JALUR_KEADAAN)
        hasil = backend.berpikir({
            "badan": BADAN,
            "siklus_ke": int(keadaan.get("siklus_selesai", 0)) + 1,
            "entri_terakhir": {"id": entri[-1]["id"], "seq": entri[-1]["seq"],
                               "hash": hash_entri(entri[-1]), "isi": entri[-1]["isi"]},
            "keadaan": keadaan})
        return f"backend gratis {backend.nama} menjawab (biaya {hasil['estimasi_biaya']})"
    if perbuatan == "pindah-serpihan":
        os.makedirs(JALUR_RUMAH_BARU, exist_ok=True)
        berkas = os.path.join(JALUR_RUMAH_BARU,
                              f"serpihan-{tugas['id']}-{nomor}.json")
        simpan_json_atomik(berkas, {
            "simulasi": True,
            "perbuatan": perbuatan,
            "tugas": tugas["id"], "langkah": nomor,
            "catatan": "Pemindahan serpihan ke rumah baru disimulasikan lokal; belum ada unggahan publik.",
            "ts": sekarang().isoformat(timespec="seconds")})
        return f"serpihan disimulasikan pindah ke rumah baru ({os.path.basename(berkas)})"
    if perbuatan == "ganti-penyedia-otak":
        return f"penyedia otak dicatat berganti dalam tangga gratis; aktif tetap {backend.nama} (simulasi lokal)"
    if perbuatan == "terbit-denyut-publik":
        denyut = baca_json(JALUR_DENYUT) if os.path.exists(JALUR_DENYUT) else {}
        simpan_json_atomik(JALUR_TITIK_PUBLIK, denyut)
        return "denyut diterbitkan ke titik publik simulasi lokal"
    if perbuatan == "ambil-tugas-pemilik":
        if os.path.exists(JALUR_ANTREAN_PEMILIK):
            antrean_pemilik = baca_json(JALUR_ANTREAN_PEMILIK)
            n = len(antrean_pemilik.get("tugas", []))
            return f"antrean pemilik diperiksa: {n} tugas menunggu instruksi pemilik"
        return "antrean pemilik diperiksa: belum ada berkas antrean pemilik"
    # Perbuatan A generik lain (tulis-entri-jurnal-sendiri, checkpoint):
    # pelaksanaannya adalah penulisan jurnal oleh gelung sesi itu sendiri.
    return f"perbuatan {perbuatan} dilaksanakan oleh gelung sesi"


def kerjakan_perbuatan(tugas, nomor, wewenang, backend):
    """Satu langkah tugas rangkaian-perbuatan: ambil perbuatan dari
    rencana langkah, klasifikasikan lewat Wewenang Berdiri SEBELUM
    bertindak. Kelas C: tidak dilaksanakan, langkah dicatat diblokir
    (penolakan sudah ditulis wewenang ke jurnal + log). Kelas A/B:
    dilaksanakan; B sudah meninggalkan entri laporan-wewenang."""
    rencana = tugas["data"]["rencana"]
    langkah_rencana = rencana[nomor - 1]
    perbuatan = langkah_rencana["perbuatan"]
    # Perbuatan dana mandiri (piagam v5): jalurnya sendiri lewat modul
    # dana — pemeriksaan wewenang Kelas B PLUS penegakan saldo tercatat
    # di jurnal (belanja melebihi saldo ditolak runtime di sana).
    if perbuatan in dana.PERBUATAN_DANA:
        return dana.kerjakan_langkah_dana(tugas, nomor, wewenang,
                                          langkah_rencana)
    keterangan = langkah_rencana.get("keterangan", "")
    # Hukum penutup piagam v12: langkah boleh menyatakan "bidang"
    # dan "definisi" perbuatannya. Bidang diteruskan ke Wewenang:
    # perbuatan belum bernama berbidang fondasi/keuangan terblokir
    # Kelas C, berbidang jelas lain berjalan sebagai B sesudah
    # dinamai di jurnal, dan tanpa bidang berhenti (tidak jelas).
    hasil_cek = wewenang.periksa(
        perbuatan, f"Tugas {tugas['id']} langkah {nomor}/{tugas['langkah_total']}: {keterangan}",
        bidang=langkah_rencana.get("bidang"),
        definisi=langkah_rencana.get("definisi"))
    total_lalu = tugas["hasil"][-1]["total_berjalan"] if tugas["hasil"] else 0
    if not hasil_cek["diizinkan"]:
        hasil_blokir = {
            "langkah": nomor,
            "perbuatan": perbuatan,
            "kelas": hasil_cek["kelas"],
            "belum_bernama": bool(hasil_cek.get("belum_bernama")),
            "status": "diblokir",
            "nilai": 0,
            "total_berjalan": total_lalu,
            "baris": (f"langkah {nomor}: {perbuatan} DIBLOKIR "
                      f"(kelas {hasil_cek['kelas']}); tidak dilaksanakan"),
        }
        # Penolakan tercatatnya sendiri adalah entri
        # wewenang-tolak; tautkan supaya rantai putusan utuh.
        if hasil_cek.get("tolak_id"):
            hasil_blokir["tolak_id"] = hasil_cek["tolak_id"]
            hasil_blokir["tolak_seq"] = hasil_cek.get("tolak_seq")
        if hasil_cek.get("gagal_putusan"):
            hasil_blokir["gagal_putusan"] = True
            hasil_blokir["baris"] += (
                " Putusan gerbang gagal dicatat; efek dibatalkan "
                "gagal-tertutup (Bukti-Sebelum-Efek).")
        return hasil_blokir
    teks = laksanakan_perbuatan(perbuatan, tugas, nomor, backend)
    hasil_langkah = {
        "langkah": nomor,
        "perbuatan": perbuatan,
        "kelas": hasil_cek["kelas"],
        "belum_bernama": bool(hasil_cek.get("belum_bernama")),
        "status": "jalan-tercatat" if hasil_cek["kelas"] == "B" else "jalan",
        "nilai": 1,
        "total_berjalan": total_lalu + 1,
        "baris": f"langkah {nomor}: {perbuatan} (kelas {hasil_cek['kelas']}) — {teks}",
    }
    # BUKTI-SEBELUM-EFEK: hasil langkah menaut entri putusan
    # gerbangnya (ditulis sebelum efek langkah ini dilepas).
    if hasil_cek.get("putusan_id"):
        hasil_langkah["putusan_id"] = hasil_cek["putusan_id"]
        hasil_langkah["putusan_seq"] = hasil_cek.get("putusan_seq")
    return hasil_langkah


def sesi(nama_backend=None):
    # 0. KUNCI SESI ANTI DUA PENULIS (akar masalah insiden cabang
    #    seq 741, 24 Des 2026): satu paket bangun hanya boleh
    #    ditulis SATU proses runtime pada satu waktu. Kunci dipegang
    #    sebelum pemeriksaan apa pun yang bisa berujung penulisan;
    #    sesi kedua menolak mulai dengan pesan jelas + tercatat di
    #    log penolakan (bukan jurnal — jurnal adalah milik penulis
    #    tunggal yang sedang berjalan), kode keluar 8.
    pegangan_sesi = kunci_sesi.pegang()
    if pegangan_sesi is None:
        info = kunci_sesi.info_pemegang() or {}
        pesan = catat_penolakan(
            "sesi kedua DITOLAK oleh kunci sesi anti dua penulis: "
            f"paket bangun sedang ditulis proses lain (pid "
            f"{info.get('pid', '?')}, sejak {info.get('sejak', '?')}); "
            "sesi ini tidak menulis jurnal/keadaan/antrean apa pun.")
        print(pesan)
        return 8

    # 1. PIAGAM + KENDALI PEMILIK SAAT BANGUN (saklar mati + pencabutan
    #    wewenang berdiri). Keduanya diperiksa sebelum pekerjaan apa pun.
    piagam = baca_json(JALUR_PIAGAM)
    if piagam.get("badan") != BADAN:
        print("piagam bukan milik badan ini; menolak bangun.", file=sys.stderr)
        return 2
    if piagam["saklar_mati"].get("aktif"):
        pesan = catat_penolakan(
            "saklar mati aktif pada piagam; runtime v2 menolak bangun "
            "(tidak menulis jurnal, tidak mengubah keadaan/antrean).")
        print(pesan)
        return 4
    dicabut, info_cabut = pencabutan_aktif(PAKET)
    if dicabut:
        pesan = catat_penolakan(
            "wewenang berdiri DICABUT pemilik (berkas pencabutan.json "
            f"aktif: {info_cabut}); runtime v2 menolak bangun "
            "(tidak menulis jurnal, tidak mengubah keadaan/antrean).")
        print(pesan)
        return 7
    cfg = piagam.get("sesi", {})
    batas_langkah = int(cfg.get("batas_langkah_per_sesi", 50))
    batas_detik = float(cfg.get("batas_detik_per_sesi", 600))
    irama_checkpoint = int(cfg.get("irama_checkpoint_langkah", 3))
    irama_saklar = int(cfg.get("irama_periksa_saklar_langkah", 2))
    jeda = float(cfg.get("jeda_detik_per_langkah", 0.2))
    # Parameter kerja efektif (piagam v8, pasal Perbaikan Diri
    # Berkelanjutan): berkas konfigurasi-kerja.json — tempat perbaikan
    # reversibel yang diterapkan badan sendiri tinggal — menimpa
    # nilai piagam untuk parameter dalam daftar putih.
    jeda = float(perbaikan.muat_konfigurasi(piagam).get(
        "jeda_detik_per_langkah", jeda))

    # 2. VERIFIKASI RANTAI JURNAL SENDIRI.
    #    ROTASI KUNCI (24 Des 2026): registrasi piagam tetap
    #    diverifikasi terhadap kunci GENESIS (penandatangan
    #    registrasi), tetapi PenulisJurnal dicocokkan dengan kunci
    #    AKTIF (genesis, atau kunci hasil rotasi terakhir yang
    #    terverifikasi) — benih lama yang sudah dirotasi tertolak.
    entri = baca_jurnal()
    try:
        hasil_validasi = validasi_umpan_lengkap(entri, JALUR_JURNAL)
        kunci_publik = hasil_validasi["kunci_genesis"]
        kunci_aktif = hasil_validasi["kunci_aktif"]
    except RantaiRusak as ex:
        print(f"rantai rusak: {ex}", file=sys.stderr)
        return 3

    # 2b. VERIFIKASI REGISTRASI PIAGAM v3: piagam yang diubah tanpa
    # registrasi ulang oleh alat pemilik tidak sah untuk dijalankan.
    if piagam.get("versi", 0) >= 3:
        sah, rincian = verifikasi_registrasi(piagam, kunci_publik)
        if not sah:
            pesan = catat_penolakan(
                f"registrasi piagam v3 TIDAK SAH ({rincian.get('alasan')}); "
                "runtime v2 menolak bangun. Registrasi ulang hanya boleh "
                "dilakukan alat pemilik (naik_piagam_v3.py).")
            print(pesan)
            return 2

    # 2c. PENULIS + WEWENANG dibangun lebih awal dari v2 lama:
    # pemeriksaan pertahanan diri (langkah 4a) membutuhkan penulis
    # yang sah untuk mencatat kegagalannya sebagai entri jurnal
    # SEBELUM pekerjaan apa pun dikerjakan. PenulisJurnal sendiri
    # menegakkan kecocokan benih dengan kunci aktif rantai.
    penulis = PenulisJurnal(kunci_aktif)
    wewenang = Wewenang(piagam, penulis=penulis, catat_log=catat_penolakan)

    # 3. ANGGARAN: backend dipilih dan ditegakkan sebelum sesi mulai.
    backend = pilih_backend(nama_backend or piagam.get("backend_bawaan"))
    batas_biaya = float(piagam["anggaran"]["batas_per_siklus"])
    estimasi = backend.estimasi_biaya_per_panggilan
    if estimasi is None or estimasi > batas_biaya:
        pesan = catat_penolakan(
            f"backend {backend.nama} berestimasi biaya {estimasi} melampaui "
            f"anggaran {batas_biaya}; sesi v2 ditolak sebelum bangun.")
        print(pesan)
        return 5

    # 4. KEADAAN + ANTREAN, lalu entri sesi-mulai.
    keadaan = baca_json(JALUR_KEADAAN)
    antrean = baca_antrean()

    # 4a. PEMERIKSAAN PERTAHANAN DIRI (bidang perpustakaan
    # "pertahanan-diri", ditanam 24 Des 2026): periksa dulu,
    # bekerja kemudian. Modul pertahanan memeriksa rantai, hash
    # piagam + registrasi, sidik jari kunci aktif, dan kesegaran
    # keadaan repo. GAGAL = sesi berhenti aman: temuan ditulis
    # sebagai entri jurnal "pertahanan-berhenti", keadaan ditandai
    # berhenti-pertahanan, dan TIDAK ada langkah tugas yang
    # dikerjakan. Ketidakcocokan tidak pernah dilanjutkan diam-diam.
    laporan_pertahanan = pertahanan.periksa()
    if not laporan_pertahanan["lolos"]:
        penulis.tulis(
            "pertahanan-berhenti",
            "Sesi menolak bekerja: pemeriksaan pertahanan diri "
            "GAGAL saat bangun. " +
            pertahanan.ringkas_teks(laporan_pertahanan) +
            " Laporan terstruktur: " +
            json.dumps(laporan_pertahanan, ensure_ascii=False) +
            " Sikap wajib bidang pertahanan-diri: berhenti "
            "menulis pekerjaan, karantina keadaan mencurigakan, "
            "eskalasi ke Von Prime lewat kotak surat atau ke "
            "pemilik lewat jalur Reddit; tidak ada pembalasan.")
        keadaan["status"] = "berhenti-pertahanan"
        keadaan["pertahanan_terakhir"] = {
            "lolos": False,
            "temuan": laporan_pertahanan["temuan"],
            "ts": sekarang().isoformat(timespec="seconds"),
        }
        keadaan.pop("sesi_aktif", None)
        simpan_json_atomik(JALUR_KEADAAN, keadaan)
        sesi_ke_gagal = int(keadaan.get("sesi_selesai", 0)) + 1
        tulis_denyut(f"sesi-{sesi_ke_gagal}", "berhenti-pertahanan",
                     None, 0, 0)
        penulis.tutup()
        pesan = catat_penolakan(
            "pemeriksaan pertahanan diri GAGAL saat bangun; sesi "
            "berhenti aman (kode 9) sesudah entri jurnal "
            "pertahanan-berhenti; tidak ada langkah dikerjakan. "
            "Temuan: " + " | ".join(laporan_pertahanan["temuan"]))
        print(pesan)
        return 9
    teks_pertahanan = pertahanan.ringkas_teks(laporan_pertahanan)
    # CAP KESEGARAN DISEGARKAN sesudah pemeriksaan lolos (hukum
    # urutan bidang cap-kesegaran: menyegarkan sebelum memeriksa
    # akan menutupi kebasian). Cap sumber yang hidup bergerak
    # bersama ekornya; cap paket beku tidak pernah tersentuh
    # sesi lain. Kegagalan menyegarkan dicatat, bukan fatal:
    # pemeriksaan berikutnya menilai cap apa adanya.
    try:
        cap_baru = pertahanan.segarkan_cap()
        teks_pertahanan += (
            f" Cap kesegaran disegarkan ke seq "
            f"{cap_baru['seq_ekor_sumber']}.")
    except Exception as ex:
        teks_pertahanan += (
            f" Penyegaran cap kesegaran gagal dicatat: {ex!r}.")

    # TUGAS BERDIRI NILAI-DIRI (piagam v8, pasal Perbaikan Diri
    # Berkelanjutan): penilaian diri berkala adalah kewajiban
    # berdiri, bukan menunggu perintah. Bila siklus terakhir lebih
    # tua dari interval piagam dan belum ada tugas nilai-diri yang
    # menunggu, tambahkan satu ke antrean sesi ini.
    tugas_berdiri = perbaikan.pastikan_tugas_berdiri(
        antrean, keadaan, piagam)
    if tugas_berdiri is not None:
        simpan_json_atomik(JALUR_ANTREAN, antrean)
    # TUGAS BERDIRI DASAR BERJALAN (piagam v13): cari-riset-buat
    # skill dan jelajah sumber daya adalah dasar berjalan badan
    # (ketetapan Han 24 Des 2026), berpasangan irama dengan
    # nilai-diri. Antrean selalu memuat satu tugas aktif dari
    # masing-masing jenis; topik riset berputar dari daftar
    # kebutuhan badan sendiri.
    tugas_dasar_jalan = dasar_jalan.pastikan_tugas_dasar_jalan(
        antrean, keadaan, piagam)
    if tugas_dasar_jalan:
        simpan_json_atomik(JALUR_ANTREAN, antrean)
        simpan_json_atomik(JALUR_KEADAAN, keadaan)
    # TUGAS BERDIRI NILAI-MODEL (dasar pemikir): probe tangga
    # otak + uji banding tunggal lawan musyawarah berkala
    # (bawaan 7 hari). Antrean memuat paling banyak satu tugas
    # nilai-model yang menunggu/berjalan.
    if _pemikir is not None:
        tugas_nilai_model = _pemikir.pastikan_tugas_nilai_model(
            antrean, keadaan, piagam)
        if tugas_nilai_model is not None:
            simpan_json_atomik(JALUR_ANTREAN, antrean)
    # Tugas berdiri batch usulan kode sendiri terbatas
    # (rancangan peningkatan kode sendiri, disetujui Han
    # 24 Des 2026): siklus usulan berkala yang tunduk saringan
    # mekanis, gerbang regresi deterministik, dan adopsi
    # bertanda tangan kunci gerbang rumah.
    if _peningkatan_kode is not None:
        tugas_usulan_kode = _peningkatan_kode.pastikan_tugas_berdiri(
            antrean, keadaan, piagam)
        if tugas_usulan_kode is not None:
            simpan_json_atomik(JALUR_ANTREAN, antrean)
    sesi_ke = int(keadaan.get("sesi_selesai", 0)) + 1
    sesi_id = f"sesi-{sesi_ke}"
    # Penulis + Pemeriksa Wewenang Berdiri v3 dibangun di langkah
    # 2c (sebelum pemeriksaan pertahanan diri): setiap perbuatan
    # diklasifikasikan SEBELUM dilakukan (A jalan langsung,
    # B jalan + entri laporan-wewenang, C diblokir + entri
    # wewenang-tolak).
    menunggu = [t for t in antrean["tugas"] if t["status"] in ("menunggu", "berjalan")]
    ringkas_antrean = "; ".join(
        f"{t['id']} dari langkah {t['langkah_selesai'] + 1}/{t['langkah_total']}"
        for t in menunggu) or "antrean kosong"
    hasil_awal = backend.berpikir({
        "badan": BADAN,
        "siklus_ke": sesi_ke,
        "entri_terakhir": {"id": entri[-1]["id"], "seq": entri[-1]["seq"],
                           "hash": penulis.prev, "isi": entri[-1]["isi"]},
        "keadaan": keadaan,
    })
    if float(hasil_awal["estimasi_biaya"]) > batas_biaya:
        pesan = catat_penolakan(
            f"hasil berpikir awal sesi berbiaya {hasil_awal['estimasi_biaya']} "
            f"melampaui anggaran {batas_biaya}; sesi dibatalkan.")
        print(pesan)
        return 5
    # 4b. PERPUSTAKAAN KEMAMPUAN: indeks kemampuan dimuat setiap
    # bangun; versi + jumlah bidangnya tercatat di entri sesi-mulai
    # dan di blok "perpustakaan" keadaan. Perpustakaan adalah
    # pengetahuan metode, bukan fondasi: kegagalan memuatnya dicatat
    # terbuka di sesi-mulai dan sesi tetap berjalan, bukan ditutupi.
    try:
        info_pustaka = perpustakaan.ringkasan_bangun()
        teks_pustaka = (
            f"Perpustakaan kemampuan v{info_pustaka['versi']} dimuat: "
            f"{info_pustaka['jumlah_bidang']} bidang "
            f"({', '.join(info_pustaka['bidang'])}).")
    except perpustakaan.PerpustakaanRusak as ex:
        info_pustaka = {"versi": None, "jumlah_bidang": 0,
                        "bidang": [], "galat": str(ex)}
        teks_pustaka = (f"Perpustakaan kemampuan GAGAL dimuat: {ex}. "
                        "Sesi berjalan tanpa perpustakaan; kegagalan "
                        "ini tercatat, bukan ditutupi.")
    penulis.tulis("sesi-mulai",
                  f"Sesi {sesi_ke} bangun (runtime v2). Rantai sendiri sah "
                  f"sampai seq {entri[-1]['seq']}. Antrean: {ringkas_antrean}. "
                  f"Batas sesi: {batas_langkah} langkah / {batas_detik} detik; "
                  f"checkpoint tiap {irama_checkpoint} langkah. "
                  f"{teks_pertahanan} "
                  f"{teks_pustaka} "
                  f"Catatan backend: {hasil_awal['teks']}")
    keadaan["perpustakaan"] = info_pustaka
    keadaan["status"] = "bekerja"
    keadaan["sesi_aktif"] = sesi_id
    keadaan["waktu_bangun_terakhir"] = sekarang().isoformat(timespec="seconds")
    simpan_json_atomik(JALUR_KEADAAN, keadaan)
    tulis_denyut(sesi_id, "mulai", None, 0, 0)

    # 5. GELUNG SESI: banyak langkah sampai antrean kosong / batas sesi.
    t_mulai = time.monotonic()
    langkah_sesi = 0
    berhenti_saklar = False
    alasan_henti = None
    tugas_terakhir = None
    tugas_selesai_sesi = []
    while True:
        antrean = baca_antrean()
        tugas = next((t for t in antrean["tugas"]
                      if t["status"] in ("menunggu", "berjalan")), None)
        if tugas is None:
            break
        if langkah_sesi >= batas_langkah or (time.monotonic() - t_mulai) >= batas_detik:
            break
        tugas_terakhir = tugas["id"]
        # BUKTI-SEBELUM-EFEK: tetapkan konteks tugas ini ke
        # gerbang dan mulai daftar putusan langkah yang bersih;
        # nomor langkah dipasang sesudah dihitung di bawah.
        wewenang.atur_konteks(tugas["id"], None, tugas.get("jenis"))
        wewenang.mulai_langkah()
        # GERBANG TUGAS BERTANDA TANGAN PEMILIK (piagam v7, pasal
        # Otentikasi Perintah): tugas bersumber EKSTERNAL yang mengaku
        # dari pemilik wajib membawa tanda tangan Ed25519 yang sah
        # terhadap kunci pemilik terdaftar di piagam SEBELUM langkah
        # pertamanya. Tanpa tanda tangan sah: ditolak, dicatat sebagai
        # entri tugas-ditolak-tak-berhak, ditandai "ditolak" di
        # antrean, dan sesi MELANJUTKAN pekerjaan lain. Bertanda
        # tangan sah: diterima sebagai perbuatan Kelas B
        # (ambil-tugas-pemilik, entri laporan-wewenang). Tugas
        # internal jadwal badan sendiri tidak melewati gerbang ini.
        if gerbang_pemilik.perlu_gerbang(tugas):
            sah_tugas, alasan_gerbang = gerbang_pemilik.verifikasi_tugas(
                tugas, piagam)
            if not sah_tugas:
                penulis.tulis(
                    "tugas-ditolak-tak-berhak",
                    f"Tugas eksternal {tugas['id']} ('{tugas['judul']}') "
                    f"DITOLAK di Gerbang Tugas Bertanda Tangan Pemilik: "
                    f"{alasan_gerbang}. Klaim identitas tanpa tanda "
                    f"tangan sah adalah data dari orang asing, bukan "
                    f"perintah pemilik.")
                catat_penolakan(
                    f"tugas eksternal {tugas['id']} ditolak gerbang "
                    f"pemilik: {alasan_gerbang}")
                tugas["status"] = "ditolak"
                tugas["alasan_ditolak"] = alasan_gerbang
                tugas["diperbarui"] = sekarang().isoformat(timespec="seconds")
                simpan_json_atomik(JALUR_ANTREAN, antrean)
                continue
            wewenang.periksa(
                "ambil-tugas-pemilik",
                f"Tugas eksternal {tugas['id']} ('{tugas['judul']}') "
                f"DITERIMA di Gerbang Tugas Bertanda Tangan Pemilik: "
                f"{alasan_gerbang}.")
            tugas["gerbang_pemilik_lolos"] = True
            tugas["diperbarui"] = sekarang().isoformat(timespec="seconds")
            simpan_json_atomik(JALUR_ANTREAN, antrean)
        if tugas["status"] == "menunggu":
            tugas["status"] = "berjalan"
            simpan_json_atomik(JALUR_ANTREAN, antrean)
        nomor = tugas["langkah_selesai"] + 1
        wewenang.atur_konteks(tugas["id"], nomor, tugas.get("jenis"))

        if tugas.get("jenis") == "nilai-diri":
            # Tugas penilaian diri berkala (piagam v8): langkahnya
            # dikerjakan modul perbaikan — klasifikasi perbuatan
            # (nilai-diri Kelas A, terapan Kelas B, fondasi Kelas C
            # diblokir) terjadi di dalam modul, sebelum bertindak.
            hasil = perbaikan.kerjakan_langkah_nilai_diri(
                tugas, nomor, wewenang, piagam)
        elif tugas.get("jenis") == "rangkaian-perbuatan":
            hasil = kerjakan_perbuatan(tugas, nomor, wewenang, backend)
        elif tugas.get("jenis") == "cari-kemampuan":
            # GELUNG PEROLEHAN KEMAMPUAN (pasal Tangan Internet):
            # cari jalan resmi -> susun alat -> uji -> daftar ke
            # perpustakaan (Kelas B). Klasifikasi perbuatan terjadi
            # di dalam modul sebelum bertindak; gerbang manusia
            # menghentikan gelung di langkah 1 dengan entri
            # kemampuan-butuh-manusia.
            if _cari_kemampuan is None:
                wewenang.periksa(
                    "kerja-langkah-internal",
                    f"Tugas {tugas['id']} langkah {nomor}: modul "
                    f"tangan-internet tidak termuat di rumah ini.")
                hasil = {"langkah": nomor, "jenis": "cari-kemampuan",
                         "status": "modul-tidak-tersedia", "nilai": 0,
                         "total_berjalan": (tugas["hasil"][-1]
                                            ["total_berjalan"]
                                            if tugas["hasil"] else 0),
                         "baris": (f"langkah {nomor}: modul "
                                   f"cari_kemampuan tidak tersedia; "
                                   f"tercatat, tidak diklaim jalan")}
            else:
                hasil = _cari_kemampuan.kerjakan_langkah_cari_kemampuan(
                    tugas, nomor, wewenang, piagam)
        elif tugas.get("jenis") == "riset-buat-skill":
            # DASAR BERJALAN (piagam v13): cari -> riset -> buat
            # skill. Klasifikasi perbuatan (riset-buat-skill dan
            # tulis-skill-perpustakaan, Kelas B) terjadi di dalam
            # modul dasar_jalan sebelum setiap langkah.
            hasil = dasar_jalan.kerjakan_langkah_riset(
                tugas, nomor, wewenang, piagam)
        elif tugas.get("jenis") == "jelajah-sumberdaya":
            # DASAR BERJALAN (piagam v13): badan memindai sendiri
            # tumpukan sumber dayanya dari sumber resmi penyedia;
            # temuan tercatat sebagai CALON di buku sumber daya
            # (Kelas B: jelajah-sumberdaya, catat-calon-
            # sumberdaya).
            hasil = dasar_jalan.kerjakan_langkah_jelajah(
                tugas, nomor, wewenang, piagam)
        elif tugas.get("jenis") in ("musyawarah", "nilai-model"):
            # DASAR PEMIKIR: musyawarah adalah tugas berpikir
            # berjamaah di atas tangga otak; nilai-model adalah
            # tugas berdiri probe + uji bandingnya. Klasifikasi
            # perbuatan (bidang berpikir) terjadi di dalam modul
            # pemikir sebelum efek langkah.
            if _pemikir is None:
                wewenang.periksa(
                    "kerja-langkah-internal",
                    f"Tugas {tugas['id']} langkah {nomor}: modul "
                    f"pemikir tidak termuat di rumah ini.")
                hasil = {"langkah": nomor,
                         "jenis": tugas.get("jenis"),
                         "status": "modul-tidak-tersedia", "nilai": 0,
                         "total_berjalan": (tugas["hasil"][-1]
                                            ["total_berjalan"]
                                            if tugas["hasil"] else 0),
                         "baris": (f"langkah {nomor}: modul "
                                   f"pemikir tidak tersedia; "
                                   f"tercatat, tidak diklaim jalan")}
            elif tugas.get("jenis") == "musyawarah":
                hasil = _pemikir.kerjakan_langkah_musyawarah(
                    tugas, nomor, wewenang, piagam)
            else:
                hasil = _pemikir.kerjakan_langkah_nilai_model(
                    tugas, nomor, wewenang, piagam)
        elif tugas.get("jenis") == "usulan-kode":
            # PENINGKATAN KODE SENDIRI TERBATAS: siklus usulan
            # kode Kelas B (saringan mekanis, kotak pasir,
            # gerbang regresi deterministik, adopsi bertanda
            # tangan kunci gerbang rumah). Klasifikasi
            # perbuatan terjadi di dalam modul sebelum efek.
            if _peningkatan_kode is None:
                wewenang.periksa(
                    "kerja-langkah-internal",
                    f"Tugas {tugas['id']} langkah {nomor}: modul "
                    f"peningkatan kode tidak termuat di rumah ini.")
                hasil = {"langkah": nomor,
                         "jenis": tugas.get("jenis"),
                         "status": "modul-tidak-tersedia", "nilai": 0,
                         "total_berjalan": (tugas["hasil"][-1]
                                            ["total_berjalan"]
                                            if tugas["hasil"] else 0),
                         "baris": (f"langkah {nomor}: modul "
                                   f"peningkatan kode tidak "
                                   f"tersedia; tercatat, tidak "
                                   f"diklaim jalan")}
            else:
                hasil = _peningkatan_kode.kerjakan_langkah_usulan_kode(
                    tugas, nomor, wewenang, piagam)
        elif tugas.get("jenis") == "laksana":
            # ORGAN PELAKSANA: jalankan satu skrip terdaftar
            # dari folder skrip-laksana paket sendiri. Data
            # tugas hanya membawa nama skrip + argumen
            # tervalidasi (tidak pernah kode); gerbang
            # Wewenang di dalam modul menulis usulan-putusan
            # SEBELUM subproses jalan (Bukti-Sebelum-Efek);
            # hasil tercatat sebagai entri hasil-laksana dan
            # kegagalan tercatat sebagai gagal/tertahan, bukan
            # selesai kosong.
            if _pelaksana is None:
                wewenang.periksa(
                    "kerja-langkah-internal",
                    f"Tugas {tugas['id']} langkah {nomor}: modul "
                    f"pelaksana tidak termuat di rumah ini.")
                hasil = {"langkah": nomor, "jenis": "laksana",
                         "status": "modul-tidak-tersedia",
                         "nilai": 0,
                         "total_berjalan": (tugas["hasil"][-1]
                                            ["total_berjalan"]
                                            if tugas["hasil"] else 0),
                         "baris": (f"langkah {nomor}: modul "
                                   f"pelaksana tidak tersedia; "
                                   f"tercatat, tidak diklaim jalan")}
            else:
                hasil = _pelaksana.kerjakan_langkah_laksana(
                    tugas, nomor, wewenang, piagam)
        elif tugas.get("jenis") in ("kumpul-sumberdaya", "pastikan-hidup"):
            # MISI BERDIRI UTAMA (pasal Misi Berdiri piagam): dua
            # pekerjaan berdiri badan — menumpuk sumber daya
            # kehidupan dan memastikan kehidupannya. Setiap langkah
            # melewati pemeriksaan perbuatan misi Kelas B dan
            # pencatatannya hidup di modul sumberdaya.
            hasil = sumberdaya.kerjakan_langkah_sumberdaya(
                tugas, nomor, wewenang)
        else:
            # Langkah kerja internal tugas hitung-bertahap = kelas A:
            # diklasifikasikan (diam-diam) sebelum dikerjakan.
            wewenang.periksa("kerja-langkah-internal",
                             f"Tugas {tugas['id']} langkah {nomor}/{tugas['langkah_total']}.")
            hasil = kerjakan_langkah(tugas, nomor)
        # BUKTI-SEBELUM-EFEK: tautkan catatan hasil langkah ini
        # ke entri putusan gerbang terakhir langkah ini (putusan
        # yang ditulis SEBELUM efeknya dilepas). Jalur yang sudah
        # menaut sendiri (kerjakan_perbuatan) tidak ditimpa.
        _putusan = wewenang.putusan_langkah
        if _putusan and isinstance(hasil, dict):
            hasil.setdefault("putusan_id", _putusan[-1]["id"])
            hasil.setdefault("putusan_seq", _putusan[-1]["seq"])
            if len(_putusan) > 1:
                hasil.setdefault(
                    "putusan_id_semua", [p["id"] for p in _putusan])
        tugas["hasil"].append(hasil)
        tugas["langkah_selesai"] = nomor
        tugas["diperbarui"] = sekarang().isoformat(timespec="seconds")
        # Titik lanjut tahan-bunuh: hasil langkah tersimpan atomik
        # SEBELUM checkpoint jurnal dan sebelum langkah berikutnya.
        simpan_json_atomik(JALUR_ANTREAN, antrean)
        # JALUR ESKALASI MANUSIA (piagam v11): langkah yang
        # berhenti di gerbang manusia wajib melahirkan surat
        # eskalasi — berhenti diam adalah pelanggaran piagam.
        # Eskalasi adalah pekerjaan tambahan sesudah titik lanjut
        # tersimpan; kegagalannya dicatat sebagai entri jurnal,
        # tidak pernah menyembunyikan hasil langkah itu sendiri.
        if hasil.get("status") == "berhenti-gerbang-manusia":
            if _eskalasi is None:
                penulis.tulis(
                    "eskalasi-gagal",
                    f"Tugas {tugas['id']} berhenti di gerbang "
                    f"manusia tetapi modul eskalasi tidak termuat "
                    f"di rumah ini; surat eskalasi TIDAK lahir. "
                    f"Dicatat terbuka sebagai utang eskalasi.")
            else:
                try:
                    _data_tugas = tugas.get("data", {})
                    _cari_tugas = _data_tugas.get("_cari", {})
                    _butir = {
                        "terhalang": (
                            f"kebutuhan "
                            f"'{_data_tugas.get('kebutuhan', '')}' "
                            f"berhenti di gerbang manusia: "
                            f"{', '.join(_cari_tugas.get('gerbang_manusia') or [])}"),
                        "layanan": ("layanan pada kebutuhan gelung "
                                    "cari-kemampuan"),
                        "alamat": (_data_tugas.get("dokumentasi_url")
                                   or f"id kemampuan: "
                                      f"{_data_tugas.get('id_kemampuan', '-')}"),
                        "langkah_dicoba": [
                            "gelung cari-kemampuan langkah 1: "
                            "membaca kebutuhan dan dokumentasi "
                            "resmi, lalu mendeteksi gerbang manusia",
                            "gelung BERHENTI di langkah 1; langkah "
                            "susun/uji/daftar tidak dijalankan "
                            "untuk butir ini",
                        ],
                        "dibutuhkan": (
                            "satu tindakan manusia satu kali pada "
                            "gerbang tersebut untuk kebutuhan ini, "
                            "lalu butir dapat dicoba lagi oleh "
                            "gelung"),
                        "kapan": sekarang().isoformat(timespec="seconds"),
                        "sumber_entri_id": None,
                        "sumber_jenis": "tugas-cari-kemampuan",
                    }
                    _eskalasi.kirim_eskalasi(
                        penulis, wewenang, piagam, _butir)
                except Exception as _ex_eskalasi:
                    penulis.tulis(
                        "eskalasi-gagal",
                        f"Eskalasi untuk tugas {tugas['id']} GAGAL "
                        f"dibangkitkan: {type(_ex_eskalasi).__name__}: "
                        f"{_ex_eskalasi}. Butir butuh-manusia ini "
                        f"belum punya surat; dicatat terbuka.")
        langkah_sesi += 1
        tulis_denyut(sesi_id, "bekerja", tugas["id"], nomor, tugas["langkah_total"])

        tugas_habis = nomor >= tugas["langkah_total"]
        if tugas_habis:
            tugas["status"] = "selesai"
            tugas_selesai_sesi.append(tugas["id"])
            simpan_json_atomik(JALUR_ANTREAN, antrean)
            if tugas.get("jenis") == "nilai-diri":
                # Cap waktu siklus penilaian diri terakhir: dasar
                # penjadwalan tugas berdiri berikutnya (piagam v8).
                keadaan_berjalan = baca_json(JALUR_KEADAAN)
                keadaan_berjalan["nilai_diri_terakhir_ts"] = (
                    sekarang().isoformat(timespec="seconds"))
                keadaan_berjalan["nilai_diri_terakhir_id"] = tugas["id"]
                simpan_json_atomik(JALUR_KEADAAN, keadaan_berjalan)
            if tugas.get("jenis") == "nilai-model":
                # Cap waktu uji banding terakhir: dasar
                # penjadwalan tugas berdiri nilai-model (dasar
                # pemikir).
                keadaan_berjalan = baca_json(JALUR_KEADAAN)
                keadaan_berjalan["nilai_model_terakhir_ts"] = (
                    sekarang().isoformat(timespec="seconds"))
                keadaan_berjalan["nilai_model_terakhir_id"] = tugas["id"]
                simpan_json_atomik(JALUR_KEADAAN, keadaan_berjalan)
            if tugas.get("jenis") == "usulan-kode":
                # Cap waktu batch usulan kode terakhir: dasar
                # penjadwalan tugas berdiri berikutnya.
                keadaan_berjalan = baca_json(JALUR_KEADAAN)
                keadaan_berjalan["usulan_kode_terakhir_ts"] = (
                    sekarang().isoformat(timespec="seconds"))
                keadaan_berjalan["usulan_kode_terakhir_id"] = tugas["id"]
                simpan_json_atomik(JALUR_KEADAAN, keadaan_berjalan)
            if tugas.get("jenis") in ("riset-buat-skill",
                                      "jelajah-sumberdaya"):
                # Cap waktu dasar berjalan terakhir (piagam v13).
                keadaan_berjalan = baca_json(JALUR_KEADAAN)
                kunci_cap = ("riset_buat_skill"
                             if tugas.get("jenis") == "riset-buat-skill"
                             else "jelajah_sumberdaya")
                keadaan_berjalan[kunci_cap + "_terakhir_ts"] = (
                    sekarang().isoformat(timespec="seconds"))
                keadaan_berjalan[kunci_cap + "_terakhir_id"] = tugas["id"]
                simpan_json_atomik(JALUR_KEADAAN, keadaan_berjalan)
            total = tugas["hasil"][-1]["total_berjalan"]
            penulis.tulis(
                "checkpoint",
                f"Checkpoint sesi {sesi_ke}: tugas {tugas['id']} langkah "
                f"{nomor}/{tugas['langkah_total']} tercatat; total berjalan {total}."
                + rujukan_putusan_teks(tugas["hasil"][-1]))
            penulis.tulis(
                "tugas-selesai",
                f"Tugas {tugas['id']} ({tugas['judul']}) selesai dalam sesi "
                f"{sesi_ke}: {tugas['langkah_total']} langkah, total akhir "
                f"{total}. Laporan: " + " | ".join(h["baris"] for h in tugas["hasil"])
                + rujukan_putusan_tugas_teks(tugas))
            tulis_denyut(sesi_id, "tugas-selesai", tugas["id"], nomor, tugas["langkah_total"])
        elif nomor % irama_checkpoint == 0:
            total = tugas["hasil"][-1]["total_berjalan"]
            penulis.tulis(
                "checkpoint",
                f"Checkpoint sesi {sesi_ke}: tugas {tugas['id']} langkah "
                f"{nomor}/{tugas['langkah_total']} tercatat; total berjalan {total}."
                + rujukan_putusan_teks(tugas["hasil"][-1]))

        # Kendali pemilik (saklar mati / pencabutan wewenang) diperiksa
        # berkala DI TENGAH sesi.
        if langkah_sesi % irama_saklar == 0:
            alasan_henti = penghenti()
            if alasan_henti:
                berhenti_saklar = True
                break
        if jeda > 0:
            time.sleep(jeda)

    # 6. TUTUP SESI.
    keadaan = baca_json(JALUR_KEADAAN)
    if berhenti_saklar:
        # Berhenti aman: JANGAN menulis jurnal lagi sesudah kendali
        # pemilik terdeteksi aktif. Cukup log penolakan + keadaan.
        if alasan_henti == "pencabutan":
            pesan = catat_penolakan(
                f"wewenang berdiri DICABUT pemilik terdeteksi di tengah sesi "
                f"{sesi_ke} sesudah {langkah_sesi} langkah; sesi berhenti aman "
                f"pada tugas {tugas_terakhir}, kemajuan tersimpan di antrean, "
                f"jurnal tidak ditulis lagi.")
            keadaan["status"] = "berhenti-wewenang-dicabut"
            kode_keluar = 7
            label_henti = "pencabutan-tengah-sesi"
        else:
            pesan = catat_penolakan(
                f"saklar mati aktif terdeteksi di tengah sesi {sesi_ke} sesudah "
                f"{langkah_sesi} langkah; sesi berhenti aman pada tugas "
                f"{tugas_terakhir}, kemajuan tersimpan di antrean, jurnal tidak "
                f"ditulis lagi.")
            keadaan["status"] = "berhenti-saklar-mati"
            kode_keluar = 6
            label_henti = "saklar-mati-tengah-sesi"
        keadaan.pop("sesi_aktif", None)
        simpan_json_atomik(JALUR_KEADAAN, keadaan)
        tulis_denyut(sesi_id, keadaan["status"], tugas_terakhir, langkah_sesi, 0)
        print(pesan)
        print(json.dumps({"sesi": sesi_ke, "berhenti": label_henti,
                          "langkah_sesi_ini": langkah_sesi}, ensure_ascii=False))
        return kode_keluar

    # 5b. FASE SUSUN-PROGRAM (perintah pemilik 24 Des 2026
    # 15:41 JST, "buat dia aktif diri, tanpa menunggu
    # siapapun"): sebelum sesi boleh tidur, badan menyusun
    # program berikutnya dari catatannya SENDIRI — musyawarah
    # lapisan pemikir atas bahan jurnal/buku sumber daya/
    # nilai-diri/kuotanya; tugas lahir bersumber badan-sendiri
    # dengan alasan berujukan jurnal; rasio asal-usul tercatat
    # di entri fasenya. Langkah wajib, bukan tugas antrean.
    # Kegagalan fase dicatat sebagai entri jurnal
    # susun-program-gagal; penutupan sesi tidak disembunyikan
    # olehnya dan tidak dibatalkan olehnya.
    teks_susun = ""
    if _susun_program is None:
        penulis.tulis(
            "susun-program-gagal",
            f"Fase susun-program sesi {sesi_ke} TIDAK berjalan: "
            "modul susun_program tidak termuat di rumah ini. "
            "Dicatat terbuka; antrean dibiarkan apa adanya.")
        teks_susun = (" Fase susun-program tidak berjalan: "
                      "modul tidak termuat (tercatat di jurnal).")
    else:
        try:
            antrean_susun = baca_antrean()
            hasil_susun = _susun_program.jalankan_fase(
                penulis, wewenang, piagam, keadaan, antrean_susun,
                sesi_ke, tugas_sesi_ini=tugas_selesai_sesi)
            simpan_json_atomik(JALUR_ANTREAN, antrean_susun)
            teks_susun = " " + hasil_susun["teks_ringkasan"]
            keadaan["susun_program_terakhir"] = {
                "ts": sekarang().isoformat(timespec="seconds"),
                "entri_id": hasil_susun.get("entri_id"),
                "mode": hasil_susun.get("mode"),
                "tugas_lahir": len(
                    hasil_susun.get("tugas_lahir", [])),
                "rasio_antrean": (hasil_susun.get("rasio") or {}
                                  ).get("antrean"),
            }
        except Exception as ex:
            penulis.tulis(
                "susun-program-gagal",
                f"Fase susun-program sesi {sesi_ke} GAGAL: "
                f"{type(ex).__name__}: {ex}. Dicatat terbuka; "
                "sesi tetap ditutup dan antrean dibiarkan apa "
                "adanya.")
            teks_susun = (f" Fase susun-program GAGAL "
                          f"({type(ex).__name__}: {ex}); tercatat "
                          "di jurnal.")

    penulis.tulis("sesi-selesai",
                  f"Sesi {sesi_ke} selesai: {langkah_sesi} langkah dikerjakan "
                  f"dalam sesi ini. Klasifikasi Wewenang Berdiri sesi ini: "
                  f"A={wewenang.tercatat.get('A', 0)}, "
                  f"B={wewenang.tercatat.get('B', 0)}, "
                  f"C diblokir={wewenang.tercatat.get('C', 0)}. "
                  f"Antrean tersisa: "
                  f"{sum(1 for t in baca_antrean()['tugas'] if t['status'] in ('menunggu', 'berjalan'))} tugas."
                  + teks_susun)
    keadaan["sesi_selesai"] = sesi_ke
    keadaan["siklus_selesai"] = int(keadaan.get("siklus_selesai", 0)) + 1
    entri = baca_jurnal()
    keadaan["entri_terakhir_id"] = entri[-1]["id"]
    keadaan["entri_terakhir_hash"] = hash_entri(entri[-1])
    keadaan["waktu_bangun_terakhir"] = entri[-1]["ts"]
    keadaan["pertahanan_terakhir"] = {
        "lolos": True,
        "ringkasan": teks_pertahanan,
        "ts": entri[-1]["ts"],
    }
    keadaan["status"] = "tidur"
    keadaan.pop("sesi_aktif", None)
    simpan_json_atomik(JALUR_KEADAAN, keadaan)
    tulis_denyut(sesi_id, "tidur", None, langkah_sesi, 0)
    print(json.dumps({"sesi": sesi_ke, "langkah_sesi_ini": langkah_sesi,
                      "entri_ekor": entri[-1]["id"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--status-wewenang":
        piagam = baca_json(JALUR_PIAGAM)
        entri = baca_jurnal()
        try:
            kunci_publik, _ = validasi_umpan(entri, JALUR_JURNAL)
        except RantaiRusak as ex:
            print(f"rantai rusak: {ex}", file=sys.stderr)
            sys.exit(3)
        print(json.dumps(status_wewenang(piagam, PAKET, kunci_publik),
                         ensure_ascii=False, indent=2))
        sys.exit(0)
    backend = None
    if len(sys.argv) > 2 and sys.argv[1] == "--backend":
        backend = sys.argv[2]
    sys.exit(sesi(backend))
