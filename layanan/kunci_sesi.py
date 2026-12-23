# Kunci sesi anti dua penulis untuk Badan Internet Von.
#
# Akar masalah insiden cabang ganda 24 Des 2026:
# - Cabang seq 741 (02:12:05): dua PROSES runtime berjalan serentak
#   atas paket bangun yang sama, sama-sama membaca ekor yang sama
#   dan sama-sama menulis seq berikutnya.
# - Cabang seq 2134 (02:28:47): satu penulis berjalan DI BAWAH
#   kunci sesi (lewat runtime), tetapi penulis lain menulis
#   langsung lewat PenulisJurnal TANPA kunci — kunci yang hanya
#   ditegakkan runtime bersifat sukarela dan bisa dilompati
#   pemanggil mana pun.
#
# Obatnya ditegakkan di DUA lapis:
# 1. Runtime (runtime.py siklus / runtime_v2.py sesi) mengambil
#    kunci sebelum bekerja; sesi kedua menolak mulai dengan pesan
#    jelas + tercatat di catatan-penolakan.log, kode keluar 8.
# 2. PenulisJurnal sendiri mengambil kunci yang sama saat
#    dibangun (runtime_v2.PenulisJurnal): penulis yang tidak bisa
#    mengambil kunci MENOLAK menulis (pengecualian SesiTerkunci),
#    jadi skrip uji / modul mana pun tidak bisa lagi menulis
#    tanpa kunci. Penulis juga memeriksa kesegaran ekor sebelum
#    setiap penulisan: ekor yang sudah maju oleh penulis lain
#    membuat penulisan ditolak, bukan bercabang.
#
# Kunci adalah flock eksklusif atas paket-bangun/kunci-sesi.lock.
# flock dilepas sistem operasi otomatis bila proses mati dengan
# cara apa pun (termasuk SIGKILL), jadi tidak ada kunci basi yang
# mengunci badan selamanya sesudah proses dibunuh paksa.
#
# EPOCH FENCING (ditambahkan rangkaian perbaikan maksimal
# 24 Des 2026, pola riset rumah A3 / skill pola_badan_bebas):
# setiap pengambilan kunci BARU menaikkan penghitung epoch
# monoton yang tersimpan di berkas kunci. PenulisJurnal mencatat
# epoch saat dibangun dan menolak menulis bila epoch berkas
# sudah bukan epochnya — penulis basi dari pegangan lama
# tertolak secara eksplisit (fencing), bukan hanya tersirat
# lewat kesegaran ekor. Epoch tidak pernah turun dan tidak
# direset oleh pelepasan kunci.
#
# Kepemilikan di dalam satu proses dihitung dengan refcount:
# runtime yang sudah memegang kunci boleh membangun PenulisJurnal
# (pegangan yang sama, hitungan naik), dan beberapa penulis dalam
# satu proses berbagi satu pegangan. Penulis menutup pegangannya
# lewat tutup(); proses yang akan menyerahkan jurnal ke PROSES
# sesi lain (mis. skrip uji yang meluncurkan runtime_v2 sebagai
# subproses) wajib menutup penulisnya dulu — penyerahan itu
# eksplisit, bukan diam-diam.
import fcntl, json, os, datetime

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
JALUR_KUNCI_SESI = os.path.join(DIREKTORI, "paket-bangun", "kunci-sesi.lock")

_pegangan = None  # handle berkas yang flock-nya dipegang proses ini
_tahan = 0        # refcount pegangan proses ini


class SesiTerkunci(Exception):
    """Kunci sesi sedang dipegang penulis lain; penulisan ditolak."""


def _epoch_dari_berkas():
    """Epoch terakhir yang tercatat di berkas kunci (0 bila belum
    ada / tidak terbaca). Berkas kunci tidak dihapus saat kunci
    dilepas, jadi penghitung ini monoton lintas proses."""
    try:
        with open(JALUR_KUNCI_SESI, encoding="utf-8") as f:
            return int(json.load(f).get("epoch", 0))
    except Exception:
        return 0


def epoch_saat_ini():
    """Epoch pegangan proses ini; None bila proses ini tidak
    sedang memegang kunci."""
    if _pegangan is None:
        return None
    return _epoch_pegangan


_epoch_pegangan = None


def pegang():
    """Ambil kunci sesi eksklusif tanpa menunggu (refcount +1 untuk
    proses ini). Kembalikan handle, atau None bila proses LAIN
    sedang memegangnya. Pengambilan baru menaikkan epoch monoton
    (fencing): penulis dari epoch lama tertolak menulis."""
    global _pegangan, _tahan, _epoch_pegangan
    if _pegangan is not None:
        _tahan += 1
        return _pegangan
    f = open(JALUR_KUNCI_SESI, "a+", encoding="utf-8")
    try:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    epoch_baru = _epoch_dari_berkas() + 1
    f.seek(0)
    f.truncate()
    f.write(json.dumps({
        "pid": os.getpid(),
        "epoch": epoch_baru,
        "sejak": datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).isoformat(timespec="seconds"),
    }) + "\n")
    f.flush()
    os.fsync(f.fileno())
    _pegangan = f
    _tahan = 1
    _epoch_pegangan = epoch_baru
    return f


def lepas():
    """Lepaskan satu pegangan proses ini; flock sungguh dilepas
    saat refcount mencapai nol. Epoch TIDAK direset: berkas kunci
    tetap memuat epoch terakhir supaya pengambilan berikutnya
    menaikkannya (monoton)."""
    global _pegangan, _tahan, _epoch_pegangan
    if _pegangan is None:
        return
    _tahan -= 1
    if _tahan <= 0:
        _pegangan.close()
        _pegangan = None
        _tahan = 0
        _epoch_pegangan = None


def info_pemegang():
    """Isi berkas kunci (pid + sejak) untuk pesan penolakan yang
    jelas; None bila tidak terbaca."""
    try:
        with open(JALUR_KUNCI_SESI, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def pesan_terkunci(untuk="penulis"):
    info = info_pemegang() or {}
    return (f"{untuk} DITOLAK oleh kunci sesi anti dua penulis: "
            f"paket bangun sedang ditulis proses lain (pid "
            f"{info.get('pid', '?')}, sejak {info.get('sejak', '?')})")
