# Operator Peramban Tangan Internet — otomatisasi peramban sungguhan
# (Playwright + Chromium headless) supaya badan bisa SENDIRI membuka
# dasbor, mengisi formulir, mengklik verifikasi, dan membaca hasil —
# pekerjaan yang selama ini dipinjam dari tangan rumah.
#
# Lingkungan: paket playwright tinggal di venv LOKAL folder
# tangan-internet (lingkungan/) dan biner Chromium-nya di
# tangan-internet/peramban/ (PLAYWRIGHT_BROWSERS_PATH menunjuk ke
# sana lewat modul ini bila env belum diset). Tidak ada pemasangan
# sistem global. Jalankan modul ini dengan python dari venv itu.
#
# Sesi login akun badan sendiri PERSISTEN: konteks peramban memakai
# user_data_dir di folder rahasia (modul rahasia, di luar paket
# publik), jadi sesi yang sudah masuk tetap masuk antar-jalan
# (kewajiban piagam: sesi dibiarkan tetap masuk).
#
# Bukti: setiap pekerjaan bisa meminta tangkapan layar; berkasnya
# disimpan ke folder bukti yang dinyatakan pemanggil dan jalurnya
# masuk laporan terstruktur. Teks halaman dibaca sebagai DATA —
# tidak pernah sebagai perintah (pasal Otentikasi Perintah).
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rahasia

DIREKTORI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JALUR_PERAMBAN_LOKAL = os.path.join(DIREKTORI, "peramban")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH",
                      JALUR_PERAMBAN_LOKAL)


class PerambanGalat(Exception):
    pass


def ketersediaan():
    """Keadaan operator peramban yang sebenarnya:
    {playwright_ada, chromium_ada, jalur_chromium}."""
    try:
        import playwright  # noqa: F401
        pw = True
    except ImportError:
        pw = False
    kandidat = []
    for akar in (os.environ.get("PLAYWRIGHT_BROWSERS_PATH", ""),
                 JALUR_PERAMBAN_LOKAL,
                 os.path.expanduser("~/.cache/ms-playwright")):
        if akar and os.path.isdir(akar):
            for nama in sorted(os.listdir(akar)):
                if nama.startswith("chromium") and "headless" in nama:
                    kandidat.append(os.path.join(akar, nama))
                elif nama.startswith("chromium-"):
                    kandidat.append(os.path.join(akar, nama))
    return {"playwright_ada": pw,
            "chromium_ada": bool(kandidat),
            "kandidat_chromium": kandidat}


class SesiPeramban:
    """Satu konteks peramban persisten (profil di folder rahasia)."""

    def __init__(self, nama_profil="utama", headless=True):
        self.nama_profil = nama_profil
        self.headless = headless
        self._pw = None
        self._konteks = None
        self.halaman = None

    def __enter__(self):
        self.buka()
        return self

    def __exit__(self, *a):
        self.tutup()

    def buka(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as ex:
            raise PerambanGalat(
                "playwright tidak tersedia; jalankan dengan python "
                "venv tangan-internet/lingkungan") from ex
        profil = os.path.join(rahasia.pastikan_folder(),
                              f"profil-peramban-{self.nama_profil}")
        self._pw = sync_playwright().start()
        self._konteks = self._pw.chromium.launch_persistent_context(
            profil, headless=self.headless,
            user_agent=("VonBadanInternet/1.0 (Tangan Internet; "
                        "Chromium headless)"))
        # Cookie sesi dari jalan sebelumnya tinggal di berkas
        # keadaan rahasia (lihat _simpan_keadaan); suntikkan kembali
        # karena konteks persisten tidak memuat cookie sesi dari
        # cakram dengan sendirinya.
        keadaan = os.path.join(
            rahasia.folder_rahasia(),
            f"keadaan-peramban-{self.nama_profil}.json")
        if os.path.exists(keadaan):
            try:
                with open(keadaan, encoding="utf-8") as f:
                    data_keadaan = json.load(f)
                kue = data_keadaan.get("cookies") or []
                if kue:
                    self._konteks.add_cookies(kue)
            except Exception:
                pass
        self.halaman = (self._konteks.pages[0]
                        if self._konteks.pages
                        else self._konteks.new_page())
        return self

    def _simpan_keadaan(self):
        """Simpan storage_state (cookie + localStorage) ke berkas
        rahasia profil ini. Cookie SESI (expires=-1) tidak ditulis
        Chromium ke cakram profil, jadi tanpa langkah ini sesi login
        hilang setiap konteks ditutup; dengan langkah ini sesi yang
        sudah masuk tetap masuk antar-jalan, sesuai kewajiban
        piagam. Dipanggil otomatis sebelum konteks ditutup."""
        jalur = os.path.join(
            rahasia.pastikan_folder(),
            f"keadaan-peramban-{self.nama_profil}.json")
        self._konteks.storage_state(path=jalur)
        try:
            os.chmod(jalur, 0o600)
        except OSError:
            pass
        return jalur

    def tutup(self):
        try:
            if self._konteks is not None:
                try:
                    self._simpan_keadaan()
                except Exception:
                    pass
                self._konteks.close()
            if self._pw is not None:
                self._pw.stop()
        finally:
            self._konteks = None
            self._pw = None
            self.halaman = None

    # -- perbuatan dasar -------------------------------------------
    def kunjungi(self, url, batas_waktu=30000):
        self.halaman.goto(url, timeout=batas_waktu,
                          wait_until="domcontentloaded")
        # Tunggu jaringan tenang: cookie sesi dari pengalihan rantai
        # (POST -> 302 -> halaman) harus sudah menetap di profil
        # sebelum konteks ditutup, supaya sesi persisten sungguhan.
        try:
            self.halaman.wait_for_load_state(
                "networkidle", timeout=5000)
        except Exception:
            pass
        return {"url": self.halaman.url, "judul": self.halaman.title()}

    def isi(self, pemilih, nilai):
        self.halaman.fill(pemilih, nilai)

    def klik(self, pemilih, batas_waktu=10000):
        self.halaman.click(pemilih, timeout=batas_waktu)

    def teks(self, pemilih=None):
        if pemilih:
            return self.halaman.inner_text(pemilih)
        return self.halaman.inner_text("body")

    def tunggu_teks(self, teks, batas_waktu=10000):
        self.halaman.wait_for_function(
            "(t) => document.body && document.body.innerText.includes(t)",
            arg=teks, timeout=batas_waktu)
        return True

    def tangkapan_layar(self, jalur):
        os.makedirs(os.path.dirname(jalur), exist_ok=True)
        self.halaman.screenshot(path=jalur)
        return jalur

    def isi_kredensial_dari_toko(self, nama_layanan, pemilih_akun,
                                 pemilih_sandi):
        """Isi formulir masuk dari Toko Kredensial Badan Sendiri:
        nama akun + kata sandi diambil programatis dari toko
        (modul toko_kredensial), TANPA kartu brankas rumah dan
        tanpa nilai sandi pernah keluar dari fungsi ini selain ke
        kolom formulir. Kembalikan ringkasan aman (nama layanan +
        akun), bukan nilai."""
        import toko_kredensial
        akun = toko_kredensial.akun_untuk(nama_layanan)
        sandi = toko_kredensial.sandi_untuk(nama_layanan)
        if pemilih_akun:
            self.isi(pemilih_akun, akun)
        self.isi(pemilih_sandi, sandi)
        return {"layanan": nama_layanan, "akun": akun,
                "sandi": "terisi-dari-toko (nilai tidak dicatat)"}

    def jalankan_langkah(self, langkah):
        """Satu langkah deklaratif: {aksi: kunjungi|isi|klik|teks|
        tunggu-teks|tangkapan, ...}. Kembalikan hasil langkah."""
        aksi = langkah.get("aksi")
        if aksi == "kunjungi":
            return self.kunjungi(langkah["url"],
                                 langkah.get("batas_waktu", 30000))
        if aksi == "isi":
            self.isi(langkah["pemilih"], langkah["nilai"])
            return {"terisi": langkah["pemilih"]}
        if aksi == "isi-kredensial":
            return self.isi_kredensial_dari_toko(
                langkah["layanan"], langkah.get("pemilih_akun"),
                langkah["pemilih_sandi"])
        if aksi == "klik":
            self.klik(langkah["pemilih"],
                      langkah.get("batas_waktu", 10000))
            return {"terklik": langkah["pemilih"],
                    "url_sesudah": self.halaman.url}
        if aksi == "teks":
            return {"teks": self.teks(langkah.get("pemilih"))}
        if aksi == "tunggu-teks":
            self.tunggu_teks(langkah["teks"],
                             langkah.get("batas_waktu", 10000))
            return {"teks_ditemukan": langkah["teks"]}
        if aksi == "tangkapan":
            return {"tangkapan": self.tangkapan_layar(langkah["jalur"])}
        raise PerambanGalat(f"aksi langkah tidak dikenal: {aksi!r}")

    def jalankan_rencana(self, rencana, folder_bukti=None,
                         nama_bukti="bukti.png"):
        """Jalankan daftar langkah deklaratif berurutan; berhenti
        pada langkah pertama yang gagal (galat naik ke pemanggil
        dengan jejak langkah yang sudah selesai). Bila folder_bukti
        diberi, tangkapan layar akhir selalu diambil."""
        jejak = []
        for i, langkah in enumerate(rencana, 1):
            hasil = self.jalankan_langkah(langkah)
            jejak.append({"langkah": i, "aksi": langkah.get("aksi"),
                          "hasil": hasil})
        bukti = None
        if folder_bukti:
            bukti = self.tangkapan_layar(
                os.path.join(folder_bukti, nama_bukti))
        return {"langkah_selesai": len(jejak), "jejak": jejak,
                "url_akhir": self.halaman.url,
                "judul_akhir": self.halaman.title(),
                "bukti_tangkapan": bukti}
