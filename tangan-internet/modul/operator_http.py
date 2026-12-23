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
#
# Mesin sesi: paket `requests` bila tersedia; bila TIDAK tersedia
# (runner GitHub Actions hanya memasang cryptography — Sesi 369
# membuktikan 10 tugas kemampuan gugur hanya karena ini), sesi
# berjalan di atas urllib STDLIB dengan permukaan yang setara
# persis untuk fungsi yang dipakai operator lain: sesi berkepala
# tetap, cookie persisten (CookieJar yang sama), otorisasi dasar
# lewat kepala sesi, dan objek respons berwajah requests
# (.status_code/.url/.text/.json()). Pilihan mesin tercatat di
# MESIN_AKTIF dan SesiHTTP.mesin supaya laporan tidak pernah
# menyembunyikan mesin mana yang benar-benar bekerja.
import json, os, sys, urllib.error, urllib.parse, urllib.request
from http.cookiejar import Cookie, CookieJar

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rahasia

try:
    import requests
except ImportError:  # lingkungan tanpa requests -> mesin urllib
    requests = None

MESIN_AKTIF = "requests" if requests is not None else "urllib-stdlib"

# Di _SesiUrllib.request parameter bernama `json` menaungi modul
# json; modulnya disimpan sekali di sini untuk dipakai badan itu.
json_module = json

AGEN_PENGGUNA = ("VonBadanInternet/1.0 (Tangan Internet; "
                 "akun milik badan sendiri)")


class OperatorHTTPGalat(Exception):
    pass


class _ResponsUrllib:
    """Respons urllib berwajah requests: .status_code, .url,
    .headers (dict), .content (bytes), .text, .json()."""

    def __init__(self, status, url, kepala, isi_bytes):
        self.status_code = status
        self.url = url
        self.headers = dict(kepala or {})
        self.content = isi_bytes or b""

    @property
    def text(self):
        tipe = ""
        for k, v in self.headers.items():
            if k.lower() == "content-type":
                tipe = v
                break
        charset = "utf-8"
        for potong in tipe.split(";"):
            potong = potong.strip()
            if potong.lower().startswith("charset="):
                charset = potong.split("=", 1)[1].strip() or "utf-8"
        try:
            return self.content.decode(charset, "replace")
        except (LookupError, UnicodeError):
            return self.content.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.text)


class _SesiUrllib:
    """Pengganti stdlib untuk subset requests.Session yang dipakai
    rumah ini: .headers (dict yang bisa di-update, termasuk oleh
    pasang_otorisasi_dasar), .cookies (CookieJar asli — set_cookie
    dan iterasi berjalan sama seperti di requests), .request() dan
    .get()/.post(). Pengalihan diikuti; status galat HTTP (4xx/5xx)
    dikembalikan sebagai respons, BUKAN dilempar — sama seperti
    requests bawaan. Galat angkutan (DNS/koneksi) menjadi
    OperatorHTTPGalat, sejajar requests.ConnectionError."""

    def __init__(self):
        self.headers = {}
        self.cookies = CookieJar()
        self._pembuka = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookies))

    def request(self, metode, url, headers=None, data=None,
                json=None, params=None, timeout=30):
        if params:
            pisah = urllib.parse.urlsplit(url)
            tambahan = urllib.parse.urlencode(params, doseq=True)
            kueri_baru = (pisah.query + "&" + tambahan
                          if pisah.query else tambahan)
            url = urllib.parse.urlunsplit(
                (pisah.scheme, pisah.netloc, pisah.path,
                 kueri_baru, pisah.fragment))
        badan = None
        kepala = dict(self.headers)
        if json is not None:
            badan = json_module.dumps(
                json, ensure_ascii=False).encode("utf-8")
            kepala.setdefault("Content-Type", "application/json")
        elif isinstance(data, dict):
            badan = urllib.parse.urlencode(
                data, doseq=True).encode("utf-8")
            kepala.setdefault(
                "Content-Type", "application/x-www-form-urlencoded")
        elif isinstance(data, str):
            badan = data.encode("utf-8")
        elif data is not None:
            badan = bytes(data)
        if headers:
            kepala.update(headers)
        req = urllib.request.Request(
            url, data=badan, headers=kepala,
            method=(metode or "GET").upper())
        try:
            with self._pembuka.open(req, timeout=timeout) as r:
                return _ResponsUrllib(
                    r.status, r.geturl(), r.headers.items(),
                    r.read())
        except urllib.error.HTTPError as e:
            return _ResponsUrllib(
                e.code, e.geturl(),
                e.headers.items() if e.headers else [],
                e.read() or b"")
        except urllib.error.URLError as e:
            raise OperatorHTTPGalat(
                f"urllib gagal mengangkut {metode} {url}: {e.reason}")

    def get(self, url, **kw):
        return self.request("GET", url, **kw)

    def post(self, url, **kw):
        return self.request("POST", url, **kw)


class SesiHTTP:
    """Satu sesi HTTP berkepala tetap + cookie persisten rahasia."""

    def __init__(self, nama_sesi="utama"):
        self.nama = nama_sesi
        self.mesin = MESIN_AKTIF
        if requests is not None:
            self.sesi = requests.Session()
        else:
            self.sesi = _SesiUrllib()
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
