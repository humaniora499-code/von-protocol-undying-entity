# Server uji lokal Tangan Internet — HANYA 127.0.0.1, tanpa jaringan
# luar. Melayani:
#   GET  /formulir     halaman formulir (nama + email) + tombol kirim
#   POST /kirim        menerima formulir, mengalihkan ke /dasbor
#   GET  /dasbor       halaman "dasbor" bertanda sesi (cookie) —
#                      tanpa cookie sesi, mengalihkan ke /formulir
#   GET  /verifikasi?t=TOKEN   tautan verifikasi tiruan: token yang
#                      dikenal -> halaman berhasil; selainnya ->
#                      halaman "tautan tidak valid"
#   GET  /status       JSON keadaan server (untuk asersi uji)
# Server ini tiruan penuh: tidak mewakili layanan nyata mana pun.
import json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

TOKEN_SAH = "token-uji-123"
KEADAAN = {"kirim": [], "verifikasi_terbuka": [], "masuk": []}
# Sandi yang diharapkan halaman /masuk; diisi rangkaian uji toko
# kredensial dengan nilai induk TIRUAN (bukan sandi nyata mana pun).
SANDI_MASUK_HARAPAN = None

HTML_MASUK = """<!DOCTYPE html>
<html><head><title>Masuk — Layanan Uji</title></head>
<body>
<h1>Masuk Layanan Uji</h1>
<form method="post" action="/masuk-periksa">
  <label>Akun <input id="akun" name="akun" type="text"></label>
  <label>Sandi <input id="sandi" name="sandi" type="password"></label>
  <button id="tombol-masuk" type="submit">Masuk</button>
</form>
</body></html>"""

HTML_MASUK_GAGAL = """<!DOCTYPE html>
<html><head><title>Masuk Gagal</title></head>
<body><h1>Masuk Gagal</h1><p>Sandi salah.</p></body></html>"""

HTML_FORMULIR = """<!DOCTYPE html>
<html><head><title>Masuk — Layanan Uji</title></head>
<body>
<h1>Formulir Uji</h1>
<form method="post" action="/kirim">
  <label>Nama <input id="nama" name="nama" type="text"></label>
  <label>Email <input id="email" name="email" type="email"></label>
  <button id="tombol-kirim" type="submit">Kirim</button>
</form>
</body></html>"""

HTML_DASBOR = """<!DOCTYPE html>
<html><head><title>Dasbor — Layanan Uji</title></head>
<body>
<h1>Dasbor Layanan Uji</h1>
<p id="sapaan">Selamat datang di dasbor. Sesi Anda aktif.</p>
<p>Email terverifikasi: <span id="status-verifikasi">belum</span></p>
</body></html>"""

HTML_VERIFIKASI_OK = """<!DOCTYPE html>
<html><head><title>Verifikasi Berhasil</title></head>
<body><h1>Email Terverifikasi</h1>
<p>Verifikasi berhasil. Akun Anda kini aktif.</p></body></html>"""

HTML_VERIFIKASI_GAGAL = """<!DOCTYPE html>
<html><head><title>Verifikasi Gagal</title></head>
<body><h1>Gagal</h1>
<p>Maaf, tautan tidak valid atau sudah kedaluwarsa.</p></body></html>"""


class Penangan(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _kirim(self, kode, isi, tipe="text/html; charset=utf-8",
               kepala=None):
        badan = isi.encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", tipe)
        self.send_header("Content-Length", str(len(badan)))
        for k, v in (kepala or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(badan)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/formulir":
            self._kirim(200, HTML_FORMULIR)
        elif u.path == "/dasbor":
            if "sesi_uji=aktif" in (self.headers.get("Cookie") or ""):
                self._kirim(200, HTML_DASBOR)
            else:
                self._kirim(302, "", kepala={"Location": "/formulir"})
        elif u.path == "/verifikasi":
            token = (parse_qs(u.query).get("t") or [""])[0]
            KEADAAN["verifikasi_terbuka"].append(token)
            if token == TOKEN_SAH:
                self._kirim(200, HTML_VERIFIKASI_OK)
            else:
                self._kirim(200, HTML_VERIFIKASI_GAGAL)
        elif u.path == "/masuk":
            self._kirim(200, HTML_MASUK)
        elif u.path == "/status":
            self._kirim(200, json.dumps(KEADAAN),
                        tipe="application/json")
        else:
            self._kirim(404, "tidak ada")

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/masuk-periksa":
            panjang = int(self.headers.get("Content-Length") or 0)
            mentah = self.rfile.read(panjang).decode("utf-8", "replace")
            bidang = dict(p.split("=", 1) for p in mentah.split("&")
                          if "=" in p)
            from urllib.parse import unquote_plus
            sandi = unquote_plus(bidang.get("sandi", ""))
            akun = unquote_plus(bidang.get("akun", ""))
            KEADAAN["masuk"].append({"akun": akun,
                                     "sandi_cocok": bool(
                                         SANDI_MASUK_HARAPAN
                                         and sandi == SANDI_MASUK_HARAPAN)})
            if SANDI_MASUK_HARAPAN and sandi == SANDI_MASUK_HARAPAN:
                self._kirim(302, "", kepala={
                    "Location": "/dasbor",
                    "Set-Cookie": "sesi_uji=aktif; Path=/"})
            else:
                self._kirim(200, HTML_MASUK_GAGAL)
        elif u.path == "/kirim":
            panjang = int(self.headers.get("Content-Length") or 0)
            mentah = self.rfile.read(panjang).decode("utf-8", "replace")
            KEADAAN["kirim"].append(mentah)
            self._kirim(302, "", kepala={
                "Location": "/dasbor",
                "Set-Cookie": "sesi_uji=aktif; Path=/"})
        else:
            self._kirim(404, "tidak ada")


def buat_server(port=0):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Penangan)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv
