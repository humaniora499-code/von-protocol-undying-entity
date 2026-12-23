# Operator HTTP/API Tangan Internet — klien umum pola "API dulu".
#
# Pola resmi untuk tiap layanan, urutan jalan yang selalu dicoba:
#   1. API resmi layanan (dokumentasi/endpoint publiknya),
#   2. token pribadi akun sendiri (dari berkas rahasia, tidak pernah
#      dicetak),
#   3. antarmuka web (operator peramban) bila dua jalan di atas tidak
#      ada.
# Fungsi pola_api_dulu() menegakkan urutan itu secara mekanis untuk
# sebuah operasi: ia menerima daftar calon jalan berurutan dan hanya
# turun ke jalan berikutnya bila jalan sebelumnya menyatakan tidak
# tersedia (bukan gagal total — kegagalan dicatat apa adanya).
#
# Sesi: cookie sesi disimpan ke berkas rahasia 'sesi-cookie.json'
# lewat modul rahasia (izin 600, di luar paket publik). Kepala sesi
# tambahan (mis. Authorization) disuntik pemanggil per permintaan
# dan tidak pernah disimpan selain yang pemanggil simpan sendiri ke
# berkas rahasia.
import json, os, sys
from http.cookiejar import Cookie

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rahasia

try:
    import requests
except ImportError:  # lingkungan lokal tangan-internet tanpa requests
    requests = None

AGEN_PENGGUNA = ("VonBadanInternet/1.0 (Tangan Internet; "
                 "akun milik badan sendiri)")


class OperatorHTTPGalat(Exception):
    pass


class SesiHTTP:
    """Satu sesi HTTP berkepala tetap + cookie persisten rahasia."""

    def __init__(self, nama_sesi="utama"):
        if requests is None:
            raise OperatorHTTPGalat(
                "paket requests tidak tersedia di lingkungan ini")
        self.nama = nama_sesi
        self.sesi = requests.Session()
        self.sesi.headers.update({"User-Agent": AGEN_PENGGUNA})
        self._muat_cookie()

    # -- cookie persisten (berkas rahasia) -------------------------
    def _berkas_cookie(self):
        return f"sesi-cookie-{self.nama}.json"

    def _muat_cookie(self):
        data = rahasia.baca_json_rahasia(self._berkas_cookie())
        if not data:
            return
        for c in data.get("cookies", []):
            self.sesi.cookies.set_cookie(Cookie(
                version=0, name=c["name"], value=c["value"],
                port=None, port_specified=False,
                domain=c.get("domain", ""), domain_specified=bool(
                    c.get("domain")),
                domain_initial_dot=False, path=c.get("path", "/"),
                path_specified=True, secure=bool(c.get("secure")),
                expires=c.get("expires"), discard=False,
                comment=None, comment_url=None, rest={},
                rfc2109=False))

    def simpan_cookie(self):
        data = {"cookies": [
            {"name": c.name, "value": c.value, "domain": c.domain,
             "path": c.path, "secure": c.secure,
             "expires": c.expires}
            for c in self.sesi.cookies]}
        rahasia.simpan_json_rahasia(self._berkas_cookie(), data)
        return self._berkas_cookie()

    # -- permintaan ------------------------------------------------
    def minta(self, metode, url, kepala=None, data=None, json_data=None,
              batas_waktu=30, simpan_sesi=True):
        """Satu permintaan HTTP. Kembalikan dict ringkasan aman:
        {status, url_akhir, panjang, kepala_jawaban_ringkas} + teks
        bila diminta lewat ambil_teks(). Nilai kepala Authorization
        tidak pernah masuk ringkasan."""
        r = self.sesi.request(
            metode, url, headers=kepala or {}, data=data,
            json=json_data, timeout=batas_waktu)
        if simpan_sesi:
            self.simpan_cookie()
        return r

    def ringkasan(self, respons):
        return {"status": respons.status_code,
                "url_akhir": respons.url,
                "panjang_teks": len(respons.text or "")}


def pasang_otorisasi_dasar(sesi, nama_layanan):
    """Pasang kepala HTTP Basic Auth dari Toko Kredensial Badan
    Sendiri untuk layanan yang memakai otorisasi dasar. Nilai
    sandi hanya masuk kepala sesi di ingatan proses; tidak pernah
    dikembalikan atau dicatat. Kembalikan ringkasan aman."""
    import base64 as _b64
    import toko_kredensial
    akun = toko_kredensial.akun_untuk(nama_layanan)
    sandi = toko_kredensial.sandi_untuk(nama_layanan)
    mentah = f"{akun}:{sandi}".encode("utf-8")
    sesi.sesi.headers.update(
        {"Authorization": "Basic " + _b64.b64encode(mentah).decode("ascii")})
    return {"layanan": nama_layanan, "akun": akun,
            "otorisasi": "basic-terpasang-dari-toko"}


def pola_api_dulu(operasi, jalan_jalan):
    """Tegakkan urutan jalan resmi untuk satu operasi.

    jalan_jalan: daftar dict berurutan, masing-masing
    {nama, tersedia: bool/fungsi, jalankan: fungsi}.
    Kembalikan (nama_jalan_terpilih, hasil). Jalan yang tidak
    tersedia dilewati tercatat; jalan yang tersedia tetapi GAGAL
    melempar — pola ini tidak menyembunyikan kegagalan dengan turun
    diam-diam ke antarmuka web."""
    jejak = []
    for jalan in jalan_jalan:
        tersedia = jalan.get("tersedia", True)
        if callable(tersedia):
            tersedia = tersedia()
        jejak.append({"jalan": jalan["nama"],
                      "tersedia": bool(tersedia)})
        if not tersedia:
            continue
        hasil = jalan["jalankan"]()
        return jalan["nama"], hasil, jejak
    raise OperatorHTTPGalat(
        f"tidak ada jalan tersedia untuk operasi {operasi!r}; "
        f"jejak: {json.dumps(jejak, ensure_ascii=False)}")
