# Server OAuth + Gmail tiruan untuk uji oauth_gmail — HANYA
# 127.0.0.1, tanpa jaringan luar. Meniru permukaan resmi Google:
#   POST /device/code   -> {device_code, user_code, verification_url,
#                          expires_in, interval}
#   POST /token         -> grant device_code: selama belum disetujui
#                          400 {error: authorization_pending}; sesudah
#                          GET /setujui dipanggil -> 200 {access_token,
#                          refresh_token, expires_in}
#                          grant refresh_token: nilai cocok -> 200
#                          {access_token baru}; selainnya 400
#                          {error: invalid_grant}
#                          grant authorization_code (alur desktop):
#                          code cocok + code_verifier hadir -> 200
#                          {access_token, refresh_token, expires_in};
#                          bidang pertukaran DICATAT di
#                          KEADAAN["pertukaran_kode"] supaya uji bisa
#                          membuktikan verifier yang dikirim cocok
#                          dengan challenge di URL persetujuan
#   GET  /gmail/v1/users/me/profile   (Bearer token akses uji) ->
#                          {emailAddress, messagesTotal: 4242}
#   GET  /gmail/v1/users/me/messages  -> satu pesan tiruan
#   GET  /gmail/v1/users/me/messages/m1 -> metadata pesan tiruan
#   GET  /setujui       -> tombol persetujuan tiruan (uji)
# Semua nilai token/kode di sini TIRUAN, bukan kredensial nyata.
import json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

KODE_PERANGKAT = "kode-perangkat-uji-xyz"
KODE_PENGGUNA = "KODE-UJI-4242"
KODE_OTORISASI = "kode-otorisasi-uji-qqq"
TOKEN_SEGAR = "token-segar-uji-bbb"
TOKEN_AKSES = ("token-akses-uji-aaa", "token-akses-uji-ccc")
JUMLAH_PESAN = 4242

KEADAAN = {"disetujui": False, "polling": 0, "penukaran_segar": 0,
           "penukaran_kode": 0, "pertukaran_kode": None}


class Penangan(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _kirim(self, kode, data):
        badan = json.dumps(data).encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(badan)))
        self.end_headers()
        self.wfile.write(badan)

    def _bearer_sah(self):
        kepala = self.headers.get("Authorization") or ""
        return any(kepala == f"Bearer {t}" for t in TOKEN_AKSES)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/setujui":
            KEADAAN["disetujui"] = True
            self._kirim(200, {"disetujui": True})
        elif u.path == "/gmail/v1/users/me/profile":
            if not self._bearer_sah():
                self._kirim(401, {"error": "invalid_credentials"})
            else:
                self._kirim(200, {
                    "emailAddress": "humaniora499@gmail.com",
                    "messagesTotal": JUMLAH_PESAN, "threadsTotal": 99})
        elif u.path == "/gmail/v1/users/me/messages":
            if not self._bearer_sah():
                self._kirim(401, {"error": "invalid_credentials"})
            else:
                self._kirim(200, {"messages": [{"id": "m1"}],
                                  "resultSizeEstimate": 1})
        elif u.path == "/gmail/v1/users/me/messages/m1":
            if not self._bearer_sah():
                self._kirim(401, {"error": "invalid_credentials"})
            else:
                self._kirim(200, {
                    "id": "m1", "snippet": "cuplikan tiruan",
                    "payload": {"headers": [
                        {"name": "From", "value": "uji@contoh.local"},
                        {"name": "Subject", "value": "Pesan Uji"},
                        {"name": "Date",
                         "value": "Thu, 24 Dec 2026 03:00:00 +0900"}]}})
        else:
            self._kirim(404, {"error": "not_found"})

    def do_POST(self):
        u = urlparse(self.path)
        panjang = int(self.headers.get("Content-Length") or 0)
        mentah = self.rfile.read(panjang).decode("utf-8", "replace")
        bidang = {k: v[0] for k, v in parse_qs(mentah).items()}
        if u.path == "/device/code":
            self._kirim(200, {
                "device_code": KODE_PERANGKAT,
                "user_code": KODE_PENGGUNA,
                "verification_url": "https://www.google.com/device",
                "expires_in": 1800, "interval": 1})
        elif u.path == "/token":
            grant = bidang.get("grant_type")
            if grant == ("urn:ietf:params:oauth:grant-type:"
                         "device_code"):
                KEADAAN["polling"] += 1
                if bidang.get("device_code") != KODE_PERANGKAT:
                    self._kirim(400, {"error": "invalid_grant"})
                elif not KEADAAN["disetujui"]:
                    self._kirim(400,
                                {"error": "authorization_pending"})
                else:
                    self._kirim(200, {
                        "access_token": TOKEN_AKSES[0],
                        "refresh_token": TOKEN_SEGAR,
                        "expires_in": 3600, "token_type": "Bearer",
                        "scope": ("https://www.googleapis.com/auth/"
                                  "gmail.readonly")})
            elif grant == "authorization_code":
                KEADAAN["penukaran_kode"] += 1
                KEADAAN["pertukaran_kode"] = {
                    "code": bidang.get("code"),
                    "code_verifier": bidang.get("code_verifier"),
                    "redirect_uri": bidang.get("redirect_uri"),
                    "grant_type": grant}
                if (bidang.get("code") != KODE_OTORISASI
                        or not bidang.get("code_verifier")):
                    self._kirim(400, {"error": "invalid_grant"})
                else:
                    self._kirim(200, {
                        "access_token": TOKEN_AKSES[0],
                        "refresh_token": TOKEN_SEGAR,
                        "expires_in": 3600, "token_type": "Bearer",
                        "scope": ("https://www.googleapis.com/auth/"
                                  "gmail.readonly")})
            elif grant == "refresh_token":
                KEADAAN["penukaran_segar"] += 1
                if bidang.get("refresh_token") != TOKEN_SEGAR:
                    self._kirim(400, {"error": "invalid_grant"})
                else:
                    self._kirim(200, {
                        "access_token": TOKEN_AKSES[1],
                        "expires_in": 3600, "token_type": "Bearer"})
            else:
                self._kirim(400, {"error": "unsupported_grant_type"})
        else:
            self._kirim(404, {"error": "not_found"})


def buat_server(port=0):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Penangan)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv
