# Daemon 24 Jam Badan Internet Von — MODE MENYALA TERUS.
#
# Beda pokok dari runtime_v2.py (satu bangun = satu sesi lalu proses
# keluar): daemon ini adalah SATU PROSES YANG TIDAK KELUAR. Ia bekerja
# dalam GELUNG MIKRO: setiap interval (bawaan 60 detik, env
# VON_INTERVAL_DETIK) ia bangun-mikro:
#   1. periksa kendali pemilik (saklar mati + pencabutan wewenang),
#   2. periksa antrean tugas (dimuat ulang dari cakram tiap siklus,
#      jadi tugas yang ditambahkan saat daemon hidup tetap terbaca),
#   3. kerjakan sampai VON_LANGKAH_PER_SIKLUS langkah (bawaan 5),
#      tiap hasil langkah disimpan atomik ke antrean SEBELUM langkah
#      berikutnya — titik lanjut tahan-bunuh yang sama seperti v2,
#   4. tulis denyut ke paket-bangun/denyut.json (setiap siklus,
#      bekerja maupun diam),
#   5. tidur hemat sampai siklus berikutnya (tidur diiris kecil
#      supaya SIGTERM tetap responsif).
#
# Entri jurnal ditulis hanya pada peristiwa nyata: layanan-mulai
# (sekali per proses, memuat titik lanjut antrean), checkpoint
# (irama piagam per langkah + penutup siklus kerja yang menghasilkan
# langkah), tugas-selesai, laporan-wewenang / wewenang-tolak lewat
# modul Wewenang, tugas-ditolak-tak-berhak lewat Gerbang Pemilik, dan
# layanan-berhenti pada penutupan graceful. Siklus diam TIDAK menulis
# jurnal — denyut berkas adalah bukti hidupnya, jurnal adalah bukti
# kerjanya.
#
# KENDALI PEMILIK (piagam v7): saklar mati / pencabutan diperiksa
# setiap siklus DAN berkala di tengah siklus kerja (irama saklar
# piagam). Bila aktif: daemon berhenti bekerja seketika, TIDAK menulis
# jurnal lagi, mencatat penolakan ke log, dan masuk keadaan berhenti
# terkendali — proses dan layanan HTTP tetap hidup melaporkan status
# berhenti, dan pekerjaan dilanjutkan otomatis pada siklus pertama
# sesudah kendali nonaktif kembali. Ini beda sadar dari runtime_v2
# yang keluar dengan kode 6/7: layanan 24 jam tidak boleh mati hanya
# karena diperintah berhenti bekerja; ia menunggu perintah berikutnya
# dari pemilik yang sama.
#
# MAJU LAYAN-DIRI + PARKIR BERESKALASI (perbaikan akar, perintah
# pemilik 24 Des 2026 15:15–15:18 JST): keadaan terparkir TIDAK
# BOLEH berupa tunggu kosong. Penjaga jangkar tidak lagi hanya
# memarkir daemon saat garis terbit bergerak melewatinya: daemon
# lebih dulu MENCOBA memajukan salinan garisnya sendiri dari
# jangkar publik (bukti awalan ketat + validasi rantai penuh,
# penggantian berkas atomik, penulis disegarkan) dan melanjutkan
# menulis tanpa penempatan ulang oleh meja. Bila garisnya
# MENYIMPANG dari garis terbit, daemon tetap parkir
# berhenti-pertahanan DAN membuka surat eskalasi bernomor ke
# kotak eskalasi pada siklus parkir pertama — bukan diam. Bila
# garis terbit hanya belum terbaca utuh, siklus itu tidak menulis
# dan berstatus mengejar-garis, mencoba lagi siklus berikutnya.
#
# MATI PAKSA: antrean.json adalah sumber kebenaran kemajuan langkah
# (sama seperti v2). Proses yang di-SIGKILL di tengah siklus tidak
# kehilangan dan tidak menggandakan langkah: proses berikutnya
# membaca antrean, menyatakan titik lanjut di entri layanan-mulai,
# dan melanjutkan dari langkah_selesai + 1.
#
# LAYANAN WEB (hanya stdlib): ThreadingHTTPServer di utas terpisah.
#   GET /sehat  — JSON: hidup, badan, versi piagam, status daemon,
#                 ekor jurnal (id, seq, hash), denyut terakhir,
#                 siklus daemon terakhir.
#   GET /denyut — isi paket-bangun/denyut.json apa adanya.
#   GET /       — teks ringkas penunjuk dua endpoint di atas.
# Port dari env PORT (bawaan 8080), ikat 0.0.0.0. Utas HTTP hanya
# MEMBACA berkas; semua tulisan jurnal hanya dari utas gelung utama.
#
# Penutupan graceful (SIGTERM/SIGINT): berhenti sesudah langkah yang
# sedang berjalan, tulis entri layanan-berhenti (kecuali sedang dalam
# keadaan berhenti terkendali — saat itu jurnal memang tidak boleh
# ditulis), denyut berstatus berhenti-graceful, kode keluar 0.
#
# Env: PORT, VON_INTERVAL_DETIK (bawaan 60), VON_LANGKAH_PER_SIKLUS
# (bawaan 5), VON_BACKEND (bawaan: piagam backend_bawaan).
import json, os, signal, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
import eskalasi
import gerbang_pemilik
import pertahanan
import runtime_v2 as rv2
from rantai import (hash_entri, validasi_umpan,
                    validasi_umpan_lengkap, RantaiRusak)
from wewenang import verifikasi_registrasi
from backend_model import pilih_backend
from runtime import (PAKET, JALUR_PIAGAM, JALUR_KEADAAN, JALUR_HLC,
                     JALUR_JURNAL, BADAN, baca_json, baca_jurnal,
                     catat_penolakan, sekarang)

JALUR_ANTREAN = rv2.JALUR_ANTREAN
JALUR_DENYUT = rv2.JALUR_DENYUT

INTERVAL = float(os.environ.get("VON_INTERVAL_DETIK", "60"))
LANGKAH_PER_SIKLUS = int(os.environ.get("VON_LANGKAH_PER_SIKLUS", "5"))
PORT = int(os.environ.get("PORT", "8080"))

KEADAAN_DAEMON = {
    "hidup": False,
    "status": "memulai",
    "siklus_daemon": 0,
    "waktu_mulai": None,
    "denyut_terakhir": None,
    "tugas_aktif": None,
    "versi_piagam": None,
}
KUNCI_KEADAAN = threading.Lock()
BERHENTI = threading.Event()


def atur_keadaan(**kw):
    with KUNCI_KEADAAN:
        KEADAAN_DAEMON.update(kw)


def potret_keadaan():
    with KUNCI_KEADAAN:
        return dict(KEADAAN_DAEMON)


def tulis_denyut_daemon(status, tugas_id=None, langkah_ke=0, langkah_total=0):
    data = {
        "badan": BADAN,
        "mode": "layanan-24jam",
        "status": status,
        "siklus_daemon": potret_keadaan()["siklus_daemon"],
        "tugas_aktif": tugas_id,
        "langkah_ke": langkah_ke,
        "langkah_total_tugas": langkah_total,
        "ts": sekarang().isoformat(timespec="seconds"),
        "pid": os.getpid(),
    }
    rv2.simpan_json_atomik(JALUR_DENYUT, data)
    atur_keadaan(status=status, denyut_terakhir=data["ts"],
                 tugas_aktif=tugas_id)
    return data


def ekor_jurnal():
    """Baca satu baris terakhir jurnal (murah) untuk /sehat."""
    with open(JALUR_JURNAL, "rb") as f:
        f.seek(0, os.SEEK_END)
        ukuran = f.tell()
        if ukuran == 0:
            return None
        langkah = min(ukuran, 65536)
        f.seek(ukuran - langkah)
        potongan = f.read().decode("utf-8", "replace")
    for baris in reversed(potongan.splitlines()):
        if baris.strip():
            e = json.loads(baris)
            return {"id": e["id"], "seq": e["seq"], "hash": hash_entri(e),
                    "jenis": e["jenis"], "ts": e["ts"]}
    return None


class PenanganHTTP(BaseHTTPRequestHandler):
    def log_message(self, *args):  # jangan kotori log layanan
        pass

    def _kirim_json(self, data, kode=200):
        badan = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(badan)))
        self.end_headers()
        self.wfile.write(badan)

    def do_GET(self):
        if self.path == "/sehat":
            potret = potret_keadaan()
            try:
                denyut = baca_json(JALUR_DENYUT)
            except Exception:
                denyut = None
            self._kirim_json({
                "hidup": potret["hidup"],
                "badan": BADAN,
                "mode": "layanan-24jam",
                "status": potret["status"],
                "versi_piagam": potret["versi_piagam"],
                "waktu_mulai": potret["waktu_mulai"],
                "siklus_daemon_terakhir": potret["siklus_daemon"],
                "denyut_terakhir": potret["denyut_terakhir"],
                "denyut": denyut,
                "ekor_jurnal": ekor_jurnal(),
                "waktu_server": sekarang().isoformat(timespec="seconds"),
            })
        elif self.path == "/denyut":
            try:
                self._kirim_json(baca_json(JALUR_DENYUT))
            except Exception as ex:
                self._kirim_json({"galat": f"denyut belum tersedia: {ex}"}, 503)
        elif self.path in ("/jurnal", "/keadaan", "/antrean"):
            # Saluran panen Wali / serah terima epoch: keadaan
            # paket apa adanya (data yang sama terbit di repo
            # publik badan). Hanya membaca.
            nama = {"/jurnal": "jurnal.jsonl",
                    "/keadaan": "keadaan.json",
                    "/antrean": "antrean.json"}[self.path]
            jalur = os.path.join(PAKET, nama)
            try:
                with open(jalur, "rb") as f:
                    badan = f.read()
                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    "application/x-ndjson; charset=utf-8"
                    if nama.endswith(".jsonl")
                    else "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(badan)))
                self.end_headers()
                self.wfile.write(badan)
            except Exception as ex:
                self._kirim_json(
                    {"galat": f"{nama} belum tersedia: {ex}"}, 503)
        elif self.path == "/":
            teks = (f"{BADAN} — layanan 24 jam Protocol Undying Entity.\n"
                    f"GET /sehat — status hidup + ekor jurnal + denyut terakhir\n"
                    f"GET /denyut — berkas denyut apa adanya\n")
            badan = teks.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(badan)))
            self.end_headers()
            self.wfile.write(badan)
        else:
            self._kirim_json({"galat": "tidak ditemukan"}, 404)


def jalankan_http():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), PenanganHTTP)
    server.daemon_threads = True
    print(f"[layanan-24jam] HTTP mendengarkan pada port {PORT}", flush=True)
    server.serve_forever()


class PertahananGagal(Exception):
    """Pemeriksaan pertahanan diri (termasuk cap kesegaran)
    gagal saat daemon menyiapkan diri: daemon TIDAK menulis
    jurnal dan masuk mode kehadiran berhenti-pertahanan —
    proses dan HTTP tetap hidup, pekerjaan ditolak tercatat.
    Inilah penegakan mekanisme paket basi: paket yang capnya
    tertinggal dari garis terbit tidak pernah menjadi penulis."""

    def __init__(self, laporan):
        super().__init__("pemeriksaan pertahanan gagal")
        self.laporan = laporan


class Daemon:
    def __init__(self):
        self.piagam = baca_json(JALUR_PIAGAM)
        self.penulis = None
        self.wewenang = None
        self.backend = None
        self.berhenti_terkendali = None  # None | "saklar-mati" | "pencabutan"
        self.berhenti_pertahanan = False
        self.siklus = 0
        self._kunci_aktif = None
        self._parkir_jangkar = False
        self._eskalasi_parkir_nomor = None

    # ---------- persiapan ----------
    def siapkan(self):
        """Verifikasi awal yang sama seperti sesi v2: pemeriksaan
        pertahanan diri penuh (rantai, piagam, kunci aktif,
        kesegaran keadaan, CAP KESEGARAN), piagam milik badan
        ini, registrasi piagam, anggaran backend. Penulis dibangun
        dengan KUNCI AKTIF menurut validasi lengkap (bukan lagi
        kunci genesis: sesudah rotasi kunci, genesis tidak
        berwenang menandatangani entri baru). Melempar
        PertahananGagal bila pemeriksaan pertahanan gagal;
        ValueError / RantaiRusak bila keadaan tidak sah —
        daemon menolak menyala sebagai penulis."""
        laporan = pertahanan.periksa()
        if not laporan["lolos"]:
            raise PertahananGagal(laporan)
        if self.piagam.get("badan") != BADAN:
            raise ValueError("piagam bukan milik badan ini")
        entri = baca_jurnal()
        hasil = validasi_umpan_lengkap(entri, JALUR_JURNAL)
        kunci_publik = hasil["kunci_genesis"]
        if self.piagam.get("versi", 0) >= 3:
            sah, rincian = verifikasi_registrasi(self.piagam, kunci_publik)
            if not sah:
                raise ValueError(f"registrasi piagam tidak sah: {rincian}")
        backend = pilih_backend(os.environ.get("VON_BACKEND")
                                or self.piagam.get("backend_bawaan"))
        batas = float(self.piagam["anggaran"]["batas_per_siklus"])
        estimasi = backend.estimasi_biaya_per_panggilan
        if estimasi is None or estimasi > batas:
            raise ValueError(
                f"backend {backend.nama} berestimasi {estimasi} melampaui "
                f"anggaran {batas}; daemon menolak menyala")
        self.backend = backend
        self._kunci_aktif = hasil["kunci_aktif"]
        self.penulis = rv2.PenulisJurnal(hasil["kunci_aktif"])
        from wewenang import Wewenang
        self.wewenang = Wewenang(self.piagam, penulis=self.penulis,
                                  catat_log=catat_penolakan)
        atur_keadaan(versi_piagam=self.piagam.get("versi"))
        return entri

    def ringkas_titik_lanjut(self):
        antrean = rv2.baca_antrean()
        menunggu = [t for t in antrean["tugas"]
                    if t["status"] in ("menunggu", "berjalan")]
        ringkas = "; ".join(
            f"{t['id']} dari langkah {t['langkah_selesai'] + 1}/{t['langkah_total']}"
            for t in menunggu)
        return antrean, menunggu, ringkas

    # ---------- MAJU LAYAN-DIRI + ESKALASI PARKIR ----------
    def _dir_garis_terbit(self):
        """(jenis, lokasi) sumber garis terbit, mengikuti sumber
        jangkar yang sama dengan pertahanan.seq_jangkar: berkas
        setempat bila VON_JANGKAR_KEADAAN_JALUR dipakai (foldernya
        adalah folder garis), selain itu URL folder paket-bangun
        repo dari URL keadaan jangkar."""
        jalur = os.environ.get("VON_JANGKAR_KEADAAN_JALUR")
        if jalur:
            return "berkas", os.path.dirname(os.path.abspath(jalur))
        url = os.environ.get("VON_JANGKAR_KEADAAN_URL",
                             pertahanan.URL_JANGKAR_BAWAAN)
        return "url", url.rsplit("/", 1)[0] + "/"

    def _ambil_berkas_garis(self, nama):
        jenis, lokasi = self._dir_garis_terbit()
        if jenis == "berkas":
            with open(os.path.join(lokasi, nama), "rb") as f:
                return f.read()
        req = urllib.request.Request(
            lokasi + nama,
            headers={"User-Agent": "von-badan-internet"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()

    def _coba_majukan_garis(self):
        """Fast-forward layan-diri ke garis terbit. Mengembalikan
        (hasil, rincian): 'maju' = berkas garis setempat sudah
        diganti ke garis terbit (penelepon menyegarkan penulis /
        menyiapkan diri lagi); 'menyimpang' = garis setempat
        BUKAN awalan ketat garis terbit atau garis terbit tidak
        sah — jangan pernah diikuti; 'belum' = garis terbit belum
        terbaca utuh/konsisten, coba lagi siklus berikutnya.
        Syarat 'maju' semuanya wajib: ekor keadaan terbit cocok
        dengan ekor jurnal terbit, byte jurnal setempat adalah
        awalan ketat byte jurnal terbit, dan rantai garis terbit
        lolos validasi lengkap. Penggantian atomik per berkas,
        jurnal diganti TERAKHIR sebagai titik komit; jurnal lama
        disimpan sebagai jurnal.jsonl.bak-ff."""
        try:
            mentah_jurnal = self._ambil_berkas_garis("jurnal.jsonl")
            mentah_keadaan = self._ambil_berkas_garis("keadaan.json")
            mentah_antrean = self._ambil_berkas_garis("antrean.json")
            mentah_hlc = self._ambil_berkas_garis("hlc.json")
        except Exception as ex:
            return "belum", f"garis terbit belum terbaca utuh: {ex!r}"
        try:
            keadaan_pub = json.loads(mentah_keadaan.decode("utf-8"))
            json.loads(mentah_antrean.decode("utf-8"))
            json.loads(mentah_hlc.decode("utf-8"))
            entri_pub = [json.loads(b) for b in
                         mentah_jurnal.decode("utf-8").splitlines()
                         if b.strip()]
        except Exception as ex:
            return "belum", f"garis terbit tidak terurai utuh: {ex!r}"
        if not entri_pub:
            return "belum", "garis terbit kosong"
        ekor_pub = entri_pub[-1]
        if keadaan_pub.get("entri_terakhir_id") != ekor_pub["id"]:
            return "belum", ("keadaan terbit belum konsisten dengan "
                             "ekor jurnal terbit; coba lagi siklus "
                             "berikutnya")
        with open(JALUR_JURNAL, "rb") as f:
            mentah_lokal = f.read()
        ekor_lokal = ekor_jurnal()
        if ekor_lokal is None:
            return "menyimpang", "jurnal kerja kosong"
        if ekor_pub["seq"] <= ekor_lokal["seq"]:
            return "belum", (f"ekor terbit seq {ekor_pub['seq']} "
                             f"tidak melewati ekor kerja seq "
                             f"{ekor_lokal['seq']}")
        if len(mentah_jurnal) <= len(mentah_lokal) or \
                not mentah_jurnal.startswith(mentah_lokal):
            return "menyimpang", (
                f"garis kerja (seq {ekor_lokal['seq']}, "
                f"{len(mentah_lokal)} byte) BUKAN awalan ketat "
                f"garis terbit (seq {ekor_pub['seq']}, "
                f"{len(mentah_jurnal)} byte)")
        tmp = JALUR_JURNAL + ".ff-tmp"
        with open(tmp, "wb") as f:
            f.write(mentah_jurnal)
        try:
            validasi_umpan_lengkap(entri_pub, tmp)
        except RantaiRusak as ex:
            os.unlink(tmp)
            return "menyimpang", f"garis terbit tidak sah: {ex}"
        except Exception as ex:
            os.unlink(tmp)
            return "belum", (f"validasi garis terbit belum tuntas: "
                             f"{ex!r}")
        with open(JALUR_JURNAL + ".bak-ff", "wb") as f:
            f.write(mentah_lokal)
        for jalur_tujuan, mentah in (
                (JALUR_HLC, mentah_hlc),
                (JALUR_ANTREAN, mentah_antrean),
                (JALUR_KEADAAN, mentah_keadaan)):
            ttmp = jalur_tujuan + ".tmp"
            with open(ttmp, "wb") as f:
                f.write(mentah)
            os.replace(ttmp, jalur_tujuan)
        os.replace(tmp, JALUR_JURNAL)
        return "maju", (f"seq {ekor_lokal['seq']} -> "
                        f"{ekor_pub['seq']} "
                        f"(+{ekor_pub['seq'] - ekor_lokal['seq']} "
                        f"entri, id ekor {ekor_pub['id']})")

    def _segarkan_penulis(self):
        """Bangun ulang penulis + wewenang di atas ekor jurnal
        terbaru sesudah fast-forward; penulis lama ditutup
        (refcount kunci sesi) sesudah penggantinya berdiri."""
        from wewenang import Wewenang
        penulis_baru = rv2.PenulisJurnal(self._kunci_aktif)
        wewenang_baru = Wewenang(self.piagam, penulis=penulis_baru,
                                 catat_log=catat_penolakan)
        lama = self.penulis
        self.penulis, self.wewenang = penulis_baru, wewenang_baru
        if lama is not None:
            lama.tutup()

    def _nomor_eskalasi_berikutnya(self):
        """Nomor surat berikutnya: maksimum dari nomor di jurnal
        dan nomor berkas surat yang sudah ada di kotak eskalasi
        (surat parkir lahir di luar jurnal, jadi berkasnya ikut
        dihitung supaya nomor tidak bertabrakan)."""
        n = eskalasi.nomor_berikutnya(baca_jurnal())
        folder = eskalasi.FOLDER_KOTAK
        if os.path.isdir(folder):
            for nama in os.listdir(folder):
                if nama.startswith("ESKALASI-") and \
                        nama.endswith(".md"):
                    try:
                        n = max(n, int(nama[9:12]) + 1)
                    except ValueError:
                        pass
        return n

    def _buka_eskalasi_parkir(self, terhalang, rincian):
        """Buka surat eskalasi bernomor ke kotak eskalasi (rute
        induk piagam) pada siklus parkir pertama; panggilan
        berikutnya pada episode parkir yang sama mengembalikan
        nomor yang sama. Entri jurnal eskalasi-ke-induk tidak
        dapat ditulis selagi berhenti-pertahanan — daemon menolak
        menulis jurnal — jadi surat berkas ini adalah catatan
        eskalasi yang berlaku, dan hal itu dinyatakan di suratnya."""
        if self._eskalasi_parkir_nomor is not None:
            return self._eskalasi_parkir_nomor
        nomor = self._nomor_eskalasi_berikutnya()
        butir = {
            "terhalang": terhalang,
            "layanan": "garis kanonis badan di repo (jangkar publik)",
            "alamat": self._dir_garis_terbit()[1],
            "langkah_dicoba": [
                "membaca ekor garis terbit dari jangkar publik",
                f"memeriksa awalan ketat + validasi rantai garis "
                f"terbit: {rincian}",
                "fast-forward layan-diri DITOLAK: garis yang "
                "menyimpang tidak pernah diikuti",
                "entri jurnal eskalasi-ke-induk tidak dapat "
                "ditulis selagi berhenti-pertahanan (daemon "
                "menolak menulis jurnal); surat berkas ini adalah "
                "catatan eskalasi yang berlaku dan didaftarkan ke "
                "jurnal pada tulisan pertama sesudah pemulihan",
            ],
            "dibutuhkan": "Induk/pemilik memeriksa dua garis yang "
                          "menyimpang, memutuskan garis sah "
                          "(sambung/karantina menurut mesin "
                          "pemulihan), lalu menempatkan ulang "
                          "daemon dari potret garis sah.",
            "kapan": sekarang().isoformat(timespec="seconds"),
            "sumber_jenis": "penjaga-jangkar-daemon",
            "sumber_entri_id": (ekor_jurnal() or {}).get("id", ""),
        }
        teks, _ringkas = eskalasi.susun_surat(butir, nomor)
        jalur = eskalasi.tulis_berkas_surat(nomor, teks)
        self._eskalasi_parkir_nomor = nomor
        catat_penolakan(
            f"layanan 24 jam: ESKALASI #{nomor} dibuka ke kotak "
            f"eskalasi ({jalur}) pada siklus parkir pertama: "
            f"{terhalang}")
        return nomor

    # ---------- satu siklus mikro ----------
    def siklus_mikro(self):
        self.siklus += 1
        atur_keadaan(siklus_daemon=self.siklus, hidup=True)
        cfg = self.piagam.get("sesi", {})
        irama_checkpoint = int(cfg.get("irama_checkpoint_langkah", 3))
        irama_saklar = int(cfg.get("irama_periksa_saklar_langkah", 2))

        # 0. PENJAGA JANGKAR + MAJU LAYAN-DIRI (tiap siklus,
        # sebelum tulisan jurnal apa pun): bila garis terbit
        # bergerak melewati ekor daemon, epoch menulis sudah
        # berpindah ke penulis lain. Daemon TIDAK menulis dari
        # ekor basi — tetapi sejak perbaikan akar 24 Des 2026 ia
        # juga tidak parkir menunggu penempatan ulang: ia mencoba
        # memajukan salinan garisnya sendiri dari jangkar publik
        # (awalan ketat + rantai sah penuh) lalu menyegarkan
        # penulisnya dan melanjutkan. Hanya garis MENYIMPANG yang
        # memarkirnya, dan parkir itu membuka eskalasi bernomor
        # pada siklus pertama (parkir tidak boleh tunggu kosong).
        if self.berhenti_pertahanan and not self._parkir_jangkar:
            tulis_denyut_daemon("berhenti-pertahanan")
            return
        seq_j, _ket_j = pertahanan.seq_jangkar()
        if seq_j is None:
            if self._parkir_jangkar:
                tulis_denyut_daemon("berhenti-pertahanan")
                return
        else:
            ekor = ekor_jurnal()
            if ekor is not None and seq_j > ekor["seq"]:
                hasil_ff, rincian_ff = self._coba_majukan_garis()
                if hasil_ff == "maju":
                    self._segarkan_penulis()
                    self.berhenti_pertahanan = False
                    self._parkir_jangkar = False
                    self._eskalasi_parkir_nomor = None
                    self.penulis.tulis(
                        "checkpoint",
                        f"Layanan 24 jam MAJU LAYAN-DIRI pada "
                        f"siklus {self.siklus}: garis kerja "
                        f"dimajukan mengikuti jangkar publik "
                        f"({rincian_ff}); awalan ketat dan rantai "
                        f"penuh terverifikasi sebelum berkas "
                        f"diganti, penulis disegarkan di ekor "
                        f"baru, pekerjaan dilanjutkan tanpa "
                        f"penempatan ulang oleh meja.")
                elif hasil_ff == "menyimpang":
                    nomor = self._buka_eskalasi_parkir(
                        "garis kerja daemon menyimpang dari "
                        "garis terbit; fast-forward ditolak",
                        rincian_ff)
                    self.berhenti_pertahanan = True
                    self._parkir_jangkar = True
                    catat_penolakan(
                        f"layanan 24 jam: penjaga jangkar "
                        f"mendeteksi garis MENYIMPANG pada "
                        f"siklus {self.siklus} ({rincian_ff}); "
                        f"daemon berhenti menulis "
                        f"(berhenti-pertahanan) dan eskalasi "
                        f"#{nomor} terbuka di kotak eskalasi.")
                    tulis_denyut_daemon("berhenti-pertahanan")
                    return
                else:  # belum: garis terbit belum terbaca utuh
                    catat_penolakan(
                        f"layanan 24 jam: siklus {self.siklus} "
                        f"belum bisa memajukan garis "
                        f"({rincian_ff}); tidak menulis siklus "
                        f"ini, mencoba lagi siklus berikutnya "
                        f"(mengejar-garis).")
                    tulis_denyut_daemon("mengejar-garis")
                    return
            elif self._parkir_jangkar:
                # Garis terbit tidak lagi melewati ekor kerja
                # (tongkat kembali / garis sah dipulihkan):
                # lepas parkir jangkar dan lanjut bekerja.
                self.berhenti_pertahanan = False
                self._parkir_jangkar = False
                self._eskalasi_parkir_nomor = None

        # 1. KENDALI PEMILIK — setiap siklus, sebelum pekerjaan apa pun.
        alasan = rv2.penghenti()
        if alasan:
            if self.berhenti_terkendali != alasan:
                catat_penolakan(
                    f"layanan 24 jam: kendali pemilik '{alasan}' aktif "
                    f"terdeteksi pada siklus {self.siklus}; daemon berhenti "
                    f"bekerja (tanpa menulis jurnal) dan menunggu dalam "
                    f"keadaan berhenti terkendali.")
                self.berhenti_terkendali = alasan
            tulis_denyut_daemon(f"berhenti-{alasan}")
            return
        if self.berhenti_terkendali is not None:
            # Kendali baru saja nonaktif: lanjutkan, dan catat di jurnal.
            sebelumnya, self.berhenti_terkendali = self.berhenti_terkendali, None
            self.penulis.tulis(
                "checkpoint",
                f"Layanan 24 jam siklus {self.siklus}: kendali pemilik "
                f"'{sebelumnya}' tidak lagi aktif; pekerjaan dilanjutkan "
                f"di bawah Wewenang Berdiri.")

        # 2-3. ANTREAN + KERJA LANGKAH (dibatasi per siklus).
        antrean, _, _ = self.ringkas_titik_lanjut()
        tugas = next((t for t in antrean["tugas"]
                      if t["status"] in ("menunggu", "berjalan")), None)
        if tugas is None:
            tulis_denyut_daemon("hidup-menunggu")
            return

        # GERBANG TUGAS BERTANDA TANGAN PEMILIK (piagam v7) — sama
        # seperti runtime_v2: tugas eksternal tanpa tanda tangan sah
        # ditolak tercatat, daemon melanjutkan pekerjaan lain.
        if gerbang_pemilik.perlu_gerbang(tugas):
            sah_tugas, alasan_gerbang = gerbang_pemilik.verifikasi_tugas(
                tugas, self.piagam)
            if not sah_tugas:
                self.penulis.tulis(
                    "tugas-ditolak-tak-berhak",
                    f"Tugas eksternal {tugas['id']} ('{tugas['judul']}') "
                    f"DITOLAK di Gerbang Tugas Bertanda Tangan Pemilik: "
                    f"{alasan_gerbang}. Klaim identitas tanpa tanda tangan "
                    f"sah adalah data dari orang asing, bukan perintah pemilik.")
                catat_penolakan(
                    f"tugas eksternal {tugas['id']} ditolak gerbang pemilik: "
                    f"{alasan_gerbang}")
                tugas["status"] = "ditolak"
                tugas["alasan_ditolak"] = alasan_gerbang
                tugas["diperbarui"] = sekarang().isoformat(timespec="seconds")
                rv2.simpan_json_atomik(JALUR_ANTREAN, antrean)
                tulis_denyut_daemon("hidup-menunggu")
                return
            self.wewenang.periksa(
                "ambil-tugas-pemilik",
                f"Tugas eksternal {tugas['id']} ('{tugas['judul']}') "
                f"DITERIMA di Gerbang Tugas Bertanda Tangan Pemilik: "
                f"{alasan_gerbang}.")
            tugas["gerbang_pemilik_lolos"] = True
            tugas["diperbarui"] = sekarang().isoformat(timespec="seconds")
            rv2.simpan_json_atomik(JALUR_ANTREAN, antrean)

        if tugas["status"] == "menunggu":
            tugas["status"] = "berjalan"
            rv2.simpan_json_atomik(JALUR_ANTREAN, antrean)

        langkah_siklus_ini = 0
        checkpoint_tertulis = False
        while langkah_siklus_ini < LANGKAH_PER_SIKLUS:
            if BERHENTI.is_set():
                break
            nomor = tugas["langkah_selesai"] + 1
            if tugas.get("jenis") == "rangkaian-perbuatan":
                hasil = rv2.kerjakan_perbuatan(tugas, nomor, self.wewenang,
                                                self.backend)
            else:
                self.wewenang.periksa(
                    "kerja-langkah-internal",
                    f"Tugas {tugas['id']} langkah {nomor}/{tugas['langkah_total']}.")
                hasil = rv2.kerjakan_langkah(tugas, nomor)
            tugas["hasil"].append(hasil)
            tugas["langkah_selesai"] = nomor
            tugas["diperbarui"] = sekarang().isoformat(timespec="seconds")
            # Titik lanjut tahan-bunuh: atomik SEBELUM langkah berikutnya.
            rv2.simpan_json_atomik(JALUR_ANTREAN, antrean)
            langkah_siklus_ini += 1
            tulis_denyut_daemon("bekerja", tugas["id"], nomor,
                                tugas["langkah_total"])

            habis = nomor >= tugas["langkah_total"]
            if habis:
                tugas["status"] = "selesai"
                rv2.simpan_json_atomik(JALUR_ANTREAN, antrean)
                total = tugas["hasil"][-1]["total_berjalan"]
                self.penulis.tulis(
                    "checkpoint",
                    f"Checkpoint layanan 24 jam siklus {self.siklus}: tugas "
                    f"{tugas['id']} langkah {nomor}/{tugas['langkah_total']} "
                    f"tercatat; total berjalan {total}.")
                checkpoint_tertulis = True
                self.penulis.tulis(
                    "tugas-selesai",
                    f"Tugas {tugas['id']} ({tugas['judul']}) selesai dalam "
                    f"layanan 24 jam siklus {self.siklus}: "
                    f"{tugas['langkah_total']} langkah, total akhir {total}. "
                    f"Laporan: " + " | ".join(h["baris"] for h in tugas["hasil"]))
                tulis_denyut_daemon("tugas-selesai", tugas["id"], nomor,
                                    tugas["langkah_total"])
                break
            if nomor % irama_checkpoint == 0:
                total = tugas["hasil"][-1]["total_berjalan"]
                self.penulis.tulis(
                    "checkpoint",
                    f"Checkpoint layanan 24 jam siklus {self.siklus}: tugas "
                    f"{tugas['id']} langkah {nomor}/{tugas['langkah_total']} "
                    f"tercatat; total berjalan {total}.")
                checkpoint_tertulis = True
            # Kendali pemilik berkala di tengah siklus kerja.
            if langkah_siklus_ini % irama_saklar == 0:
                if rv2.penghenti():
                    break

        if langkah_siklus_ini and not checkpoint_tertulis:
            total = tugas["hasil"][-1]["total_berjalan"]
            self.penulis.tulis(
                "checkpoint",
                f"Checkpoint layanan 24 jam siklus {self.siklus}: tugas "
                f"{tugas['id']} langkah {tugas['langkah_selesai']}/"
                f"{tugas['langkah_total']} tercatat ({langkah_siklus_ini} "
                f"langkah siklus ini); total berjalan {total}.")

        # Segarkan cermin keadaan dari ekor jurnal.
        keadaan = baca_json(JALUR_KEADAAN)
        entri = baca_jurnal()
        keadaan["status"] = "hidup-24jam"
        keadaan["entri_terakhir_id"] = entri[-1]["id"]
        keadaan["entri_terakhir_hash"] = hash_entri(entri[-1])
        keadaan["waktu_bangun_terakhir"] = entri[-1]["ts"]
        keadaan["siklus_daemon_terakhir"] = self.siklus
        rv2.simpan_json_atomik(JALUR_KEADAAN, keadaan)

    # ---------- gelung utama ----------
    def _tidur_teriris(self, detik):
        sisa = detik
        while sisa > 0 and not BERHENTI.is_set():
            irisan = min(0.25, sisa)
            time.sleep(irisan)
            sisa -= irisan

    def jalan(self):
        # Siapkan diri; pemeriksaan pertahanan yang gagal BUKAN
        # kematian layanan: daemon parkir sebagai kehadiran
        # berhenti-pertahanan (HTTP hidup, denyut jujur, tanpa
        # menulis jurnal) dan mencoba menyiapkan diri lagi tiap
        # siklus — penempatan ulang dari potret segar memulihkan
        # tanpa campur tangan proses lain.
        entri = None
        while not BERHENTI.is_set():
            try:
                entri = self.siapkan()
                break
            except PertahananGagal as ex:
                self.berhenti_pertahanan = True
                atur_keadaan(hidup=True, status="berhenti-pertahanan",
                             waktu_mulai=sekarang().isoformat(
                                 timespec="seconds"))
                catat_penolakan(
                    "layanan 24 jam: pemeriksaan pertahanan diri "
                    "GAGAL saat menyala; daemon parkir sebagai "
                    "kehadiran berhenti-pertahanan (tanpa menulis "
                    "jurnal). Temuan: " +
                    " | ".join(ex.laporan["temuan"]))
                tulis_denyut_daemon("berhenti-pertahanan")
                print("[layanan-24jam] berhenti-pertahanan: "
                      "pemeriksaan gagal; mode kehadiran.",
                      flush=True)
                # Parkir menyala pun tidak boleh tunggu kosong:
                # coba majukan garis dari jangkar (penyebab parkir
                # tersering adalah garis tertinggal); bila garis
                # menyimpang, buka eskalasi bernomor episode ini.
                hasil_ff, rincian_ff = self._coba_majukan_garis()
                if hasil_ff == "maju":
                    catat_penolakan(
                        "layanan 24 jam: garis dimajukan layan-"
                        f"diri dari parkir menyala ({rincian_ff}); "
                        "menyiapkan diri lagi.")
                    self._eskalasi_parkir_nomor = None
                elif hasil_ff == "menyimpang":
                    self._buka_eskalasi_parkir(
                        "pemeriksaan pertahanan gagal saat "
                        "menyala dan garis kerja menyimpang dari "
                        "garis terbit", rincian_ff)
                self._tidur_teriris(INTERVAL)
                self.berhenti_pertahanan = False
        if entri is None:
            atur_keadaan(hidup=False, status="berhenti-graceful")
            return 0
        atur_keadaan(hidup=True, status="hidup",
                     waktu_mulai=sekarang().isoformat(timespec="seconds"))
        alasan_awal = rv2.penghenti()
        if alasan_awal:
            self.berhenti_terkendali = alasan_awal
            catat_penolakan(
                f"layanan 24 jam menyala dalam keadaan berhenti terkendali "
                f"('{alasan_awal}' aktif saat mulai); tidak menulis jurnal "
                f"sampai kendali pemilik nonaktif.")
        else:
            _, _, ringkas = self.ringkas_titik_lanjut()
            self.penulis.tulis(
                "layanan-mulai",
                f"Layanan 24 jam badan internet mulai (pid {os.getpid()}). "
                f"Rantai sendiri sah sampai seq {entri[-1]['seq']}. "
                f"Interval siklus {INTERVAL} detik, maks "
                f"{LANGKAH_PER_SIKLUS} langkah per siklus, HTTP port {PORT}. "
                f"Titik lanjut antrean: {ringkas or 'antrean kosong'}.")
        tulis_denyut_daemon("hidup-menunggu")
        print(f"[layanan-24jam] daemon menyala; interval {INTERVAL} detik, "
              f"maks {LANGKAH_PER_SIKLUS} langkah/siklus", flush=True)
        while not BERHENTI.is_set():
            try:
                self.siklus_mikro()
            except Exception as ex:
                # Satu siklus gagal tidak boleh mematikan layanan 24 jam;
                # catat dan lanjut ke siklus berikutnya.
                catat_penolakan(f"layanan 24 jam: siklus {self.siklus} "
                                f"gagal: {ex!r}")
                tulis_denyut_daemon("hidup-menunggu")
            # Tidur hemat, diiris supaya SIGTERM responsif.
            sisa = INTERVAL
            while sisa > 0 and not BERHENTI.is_set():
                irisan = min(0.25, sisa)
                time.sleep(irisan)
                sisa -= irisan
        # Penutupan graceful.
        if self.berhenti_terkendali is None and self.penulis is not None:
            try:
                self.penulis.tulis(
                    "layanan-berhenti",
                    f"Layanan 24 jam berhenti graceful (SIGTERM/SIGINT) "
                    f"sesudah {self.siklus} siklus daemon.")
            except Exception:
                pass
        keadaan = baca_json(JALUR_KEADAAN)
        keadaan["status"] = "tidur"
        rv2.simpan_json_atomik(JALUR_KEADAAN, keadaan)
        tulis_denyut_daemon("berhenti-graceful")
        atur_keadaan(hidup=False, status="berhenti-graceful")
        print("[layanan-24jam] berhenti graceful.", flush=True)
        return 0


def _tangani_sinyal(signum, frame):
    BERHENTI.set()


def main():
    signal.signal(signal.SIGTERM, _tangani_sinyal)
    signal.signal(signal.SIGINT, _tangani_sinyal)
    utas_http = threading.Thread(target=jalankan_http, daemon=True)
    utas_http.start()
    daemon = Daemon()
    try:
        return daemon.jalan()
    except (ValueError, RantaiRusak) as ex:
        pesan = catat_penolakan(f"layanan 24 jam menolak menyala: {ex}")
        print(pesan, file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
