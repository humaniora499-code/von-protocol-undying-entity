# OAuth Gmail Badan Internet — OAuth resmi Google untuk akun
# induk badan sendiri (humaniora499@gmail.com), perintah Han
# 24 Des 2026: "buat oauth untuknya, kamu yang buat".
#
# DUA jalur pernah dibangun di modul ini:
#
# (1) ALUR PERANGKAT (device flow, fungsi mulai()/tukar()) — MATI
#     untuk Gmail. Dokumentasi resmi Google untuk klien "TVs and
#     Limited Input devices" membatasi scope yang boleh diminta
#     lewat endpoint kode perangkat HANYA ke: email, openid,
#     profile, drive.appdata, drive.file, dan youtube. Scope
#     gmail.readonly TIDAK termasuk, jadi jalur ini tidak akan
#     pernah bisa melahirkan akses Gmail — bukan soal berkas
#     kliennya. Fungsi lamanya dipertahankan sebagai catatan dan
#     TIDAK dipakai lagi untuk Gmail.
#
# (2) ALUR KODE OTORISASI DESKTOP (fungsi
#     buat_url_persetujuan()/tukar_kode()) — JALUR SAH untuk
#     Gmail: klien OAuth tipe "Desktop app" + alur kode otorisasi
#     aplikasi terpasang dengan PKCE (S256) dan redirect
#     http://127.0.0.1. Badan membuat URL persetujuan, pemilik
#     akun menyetujui SATU kali di peramban (tindakan kelahiran
#     yang memang harus dilakukan pemilik akun — modul ini TIDAK
#     memalsukan persetujuan), peramban mengalihkan ke
#     127.0.0.1 dengan ?code=..., kode itu diserahkan ke badan,
#     dan badan menukarnya menjadi refresh token yang tersegel.
#     Lihat bagian "Jalur kode otorisasi desktop" di bawah.
#
# Hukum rahasia (selaras modul rahasia + toko kredensial):
#   - client_id/client_secret dibaca dari berkas JSON klien unduhan
#     Google Cloud Console; nilainya tidak pernah dicetak, tidak
#     pernah ditulis ke jurnal/log/bukti.
#   - device_code (alur lama) hanya hidup di berkas serah-terima
#     rahasia 'oauth-menunggu.json' (folder rahasia, izin 600)
#     selama menunggu persetujuan, dan DIHAPUS dari berkas itu
#     sesudah penukaran berhasil. Yang dilihat induk dari berkas
#     itu: user_code + verification_url.
#   - code_verifier PKCE (alur desktop) hanya hidup di berkas
#     rahasia 'oauth-desktop-verifier.json' (izin 600) antara
#     buat_url_persetujuan() dan tukar_kode(), dan berkasnya
#     DIHAPUS sesudah penukaran berhasil. URL persetujuan hanya
#     memuat code_challenge (hash S256-nya), tidak pernah
#     verifier-nya.
#   - refresh token disimpan TERSEGEL di toko kredensial badan
#     (modul toko_kredensial) sebagai layanan "gmail-oauth";
#     nilai tidak pernah keluar selain ke fungsi pakai di modul ini.
#   - access token (berumur pendek) di-cache di berkas rahasia
#     'google-token.json' — bentuk yang sudah dibaca operator_email
#     lewat rahasia.token_google().
#
# Endpoint dapat ditimpa env untuk rangkaian uji tiruan:
#   VON_OAUTH_URL_KODE  (bawaan https://oauth2.googleapis.com/device/code)
#   VON_OAUTH_URL_TOKEN (bawaan https://oauth2.googleapis.com/token)
#   VON_OAUTH_URL_OTENTIKASI (bawaan
#                         https://accounts.google.com/o/oauth2/v2/auth)
#   VON_GMAIL_URL_API   (bawaan https://gmail.googleapis.com/gmail/v1)
#   VON_OAUTH_KLIEN_JSON (jalur berkas JSON klien; bawaan: cari
#                         pola client_secret_*.json di folder
#                         rahasia badan, lalu ~/Downloads, ~/, dan
#                         ~/workspace)
#   VON_OAUTH_KLIEN_DESKTOP_JSON (jalur berkas JSON klien DESKTOP;
#                         bawaan: nama persis
#                         client_secret_badan-bebas-email-desktop.json
#                         di folder rahasia badan, lalu pola unduhan
#                         umum yang berbentuk klien desktop)
import base64, glob, hashlib, json, os, secrets, sys, time
import urllib.parse, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rahasia
import toko_kredensial

SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
GRANT_PERANGKAT = "urn:ietf:params:oauth:grant-type:device_code"
GRANT_KODE = "authorization_code"
LAYANAN = "gmail-oauth"
AKUN_INDUK = "humaniora499@gmail.com"
NAMA_MENUNGGU = "oauth-menunggu.json"
NAMA_CACHE_TOKEN = "google-token.json"
# Jalur desktop (klien "Desktop app"): berkas kliennya dibedakan
# TEGAS dari berkas klien TV lama. Nama persis yang dipakai induk
# saat menaruh unduhan klien desktop di folder rahasia:
NAMA_KLIEN_DESKTOP = "client_secret_badan-bebas-email-desktop.json"
# Berkas klien TV lama (alur perangkat) — TIDAK pernah dipilih
# sebagai klien desktop:
NAMA_KLIEN_TV = "client_secret_badan-bebas-email.json"
# code_verifier PKCE hidup HANYA di berkas rahasia ini (izin 600)
# antara buat_url_persetujuan() dan tukar_kode(), lalu dihapus.
NAMA_VERIFIER = "oauth-desktop-verifier.json"
REDIRECT_BAWAAN = "http://127.0.0.1"


class OAuthGalat(Exception):
    pass


def _url_kode():
    return (os.environ.get("VON_OAUTH_URL_KODE")
            or "https://oauth2.googleapis.com/device/code")


def _url_token():
    return (os.environ.get("VON_OAUTH_URL_TOKEN")
            or "https://oauth2.googleapis.com/token")


def _url_api():
    return (os.environ.get("VON_GMAIL_URL_API")
            or "https://gmail.googleapis.com/gmail/v1")


def _url_otentikasi():
    return (os.environ.get("VON_OAUTH_URL_OTENTIKASI")
            or "https://accounts.google.com/o/oauth2/v2/auth")


# ------------------------------------------------------------------
# Berkas klien OAuth (unduhan Google Cloud Console)
# ------------------------------------------------------------------
def cari_berkas_klien():
    """Jalur berkas JSON klien OAuth, atau None bila belum ada.
    Urutan: env VON_OAUTH_KLIEN_JSON, lalu FOLDER RAHASIA badan
    (modul rahasia — rumah permanen berkas klien sesudah diamankan
    dari unduhan peramban, ditambahkan 24 Des 2026 supaya berkas
    rahasia ini tidak harus tinggal di folder unduhan/ruang kerja),
    lalu pola unduhan baku client_secret_*.json /
    *.apps.googleusercontent.com.json di ~/Downloads, ~/, ~/workspace."""
    env = os.environ.get("VON_OAUTH_KLIEN_JSON")
    if env:
        return env if os.path.exists(env) else None
    pola = []
    for folder in (rahasia.folder_rahasia(),
                   os.path.expanduser("~/Downloads"),
                   os.path.expanduser("~"),
                   os.path.expanduser("~/workspace")):
        pola.append(os.path.join(folder, "client_secret_*.json"))
        pola.append(os.path.join(
            folder, "*.apps.googleusercontent.com.json"))
    for p in pola:
        for jalur in sorted(glob.glob(p)):
            return jalur
    return None


def _baca_klien():
    """{client_id, client_secret} dari berkas klien. Nilai TIDAK
    pernah dikembalikan ke pemanggil selain pemakaian internal
    modul ini, dan tidak pernah dicetak."""
    jalur = cari_berkas_klien()
    if not jalur:
        raise OAuthGalat(
            "berkas JSON klien OAuth belum ditemukan (dicari: env "
            "VON_OAUTH_KLIEN_JSON, ~/Downloads/client_secret_*.json) "
            "— menunggu unduhan tugas peramban dari Google Cloud "
            "Console")
    with open(jalur, encoding="utf-8") as f:
        data = json.load(f)
    inti = data.get("installed") or data.get("web") or data
    if not inti.get("client_id") or not inti.get("client_secret"):
        raise OAuthGalat(
            "berkas klien ditemukan tetapi tidak memuat client_id/"
            "client_secret yang lengkap")
    return {"client_id": inti["client_id"],
            "client_secret": inti["client_secret"],
            "jalur": jalur}


# ------------------------------------------------------------------
# Berkas klien DESKTOP (tipe "Desktop app") — dibedakan tegas dari
# berkas klien TV lama. Penanda bentuk desktop: blok "installed"
# memuat redirect_uris loopback (http://localhost / 127.0.0.1).
# JSON klien TV/limited-input TIDAK punya redirect_uris sama
# sekali, jadi bentuk ini tidak bisa tertukar dengan berkas TV.
# ------------------------------------------------------------------
def _inti_klien(data):
    return data.get("installed") or data.get("web") or data


def _terlihat_desktop(data):
    """True bila JSON klien berbentuk klien aplikasi terpasang
    (desktop): punya redirect_uris loopback. Hanya membaca BENTUK
    (nama bidang + nilai redirect_uris, yang bukan rahasia);
    client_id/client_secret tidak disentuh di sini."""
    try:
        inti = _inti_klien(data)
        for uri in inti.get("redirect_uris") or []:
            if "127.0.0.1" in uri or "localhost" in uri:
                return True
    except Exception:
        return False
    return False


def cari_berkas_klien_desktop():
    """Jalur berkas JSON klien DESKTOP, atau None bila belum ada.
    Urutan: env VON_OAUTH_KLIEN_DESKTOP_JSON, lalu nama persis
    NAMA_KLIEN_DESKTOP di folder rahasia badan, lalu pola unduhan
    umum (client_secret_*.json / *.apps.googleusercontent.com.json
    di folder rahasia, ~/Downloads, ~/, ~/workspace) dengan syarat
    bentuknya klien desktop. Berkas TV lama (NAMA_KLIEN_TV)
    dilewati selalu, dan calon yang bentuknya bukan desktop
    (mis. klien TV lain) juga dilewati — jalur ini tidak pernah
    diam-diam memakai berkas TV."""
    env = os.environ.get("VON_OAUTH_KLIEN_DESKTOP_JSON")
    if env:
        return env if os.path.exists(env) else None
    persis = os.path.join(rahasia.folder_rahasia(), NAMA_KLIEN_DESKTOP)
    if os.path.exists(persis):
        return persis
    for folder in (rahasia.folder_rahasia(),
                   os.path.expanduser("~/Downloads"),
                   os.path.expanduser("~"),
                   os.path.expanduser("~/workspace")):
        calon = []
        for pola in ("client_secret_*.json",
                     "*.apps.googleusercontent.com.json"):
            calon.extend(glob.glob(os.path.join(folder, pola)))
        for jalur in sorted(calon):
            if os.path.basename(jalur) == NAMA_KLIEN_TV:
                continue
            try:
                with open(jalur, encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                continue
            if _terlihat_desktop(data):
                return jalur
    return None


def _baca_klien_desktop():
    """{client_id, client_secret, jalur} dari berkas klien
    DESKTOP. Nilai tidak pernah dicetak/dikembalikan selain
    pemakaian internal. Menolak tegas bila berkas yang ditemukan
    bentuknya bukan desktop (mis. berkas TV)."""
    jalur = cari_berkas_klien_desktop()
    if not jalur:
        raise OAuthGalat(
            "berkas JSON klien DESKTOP belum ditemukan (dicari: "
            "env VON_OAUTH_KLIEN_DESKTOP_JSON, "
            f"{NAMA_KLIEN_DESKTOP} di folder rahasia badan, lalu "
            "pola unduhan umum berbentuk desktop di ~/Downloads, "
            "~/, ~/workspace) — berkas klien TV lama TIDAK bisa "
            "dipakai untuk jalur ini; menunggu unduhan klien "
            "'Desktop app' dari Google Cloud Console")
    with open(jalur, encoding="utf-8") as f:
        data = json.load(f)
    if not _terlihat_desktop(data):
        raise OAuthGalat(
            "berkas yang ditemukan BUKAN klien desktop (tidak ada "
            "redirect_uris loopback di blok installed) — jalur "
            "kode otorisasi desktop menolak memakai berkas klien "
            "TV/web")
    inti = _inti_klien(data)
    if not inti.get("client_id") or not inti.get("client_secret"):
        raise OAuthGalat(
            "berkas klien desktop ditemukan tetapi tidak memuat "
            "client_id/client_secret yang lengkap")
    return {"client_id": inti["client_id"],
            "client_secret": inti["client_secret"],
            "jalur": jalur}


def _klien_untuk_refresh():
    """Klien untuk menukar refresh token: klien DESKTOP bila
    berkasnya ada (refresh token Gmail lahir dari jalur desktop,
    dan Google hanya menerima penukaran dari klien penerbitnya),
    selainnya berkas klien umum seperti perilaku lama."""
    if cari_berkas_klien_desktop():
        return _baca_klien_desktop()
    return _baca_klien()


# ------------------------------------------------------------------
# Panggilan HTTP (stdlib; form-urlencoded seperti API Google)
# ------------------------------------------------------------------
def _post_form(url, bidang):
    req = urllib.request.Request(
        url, data=urllib.parse.urlencode(bidang).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        try:
            return ex.code, json.loads(ex.read().decode("utf-8"))
        except Exception:
            return ex.code, {}
    except Exception as ex:
        raise OAuthGalat(
            f"panggilan ke endpoint OAuth gagal ({type(ex).__name__})"
        ) from ex


def _get_json(url, token_akses):
    req = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {token_akses}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        try:
            return ex.code, json.loads(ex.read().decode("utf-8"))
        except Exception:
            return ex.code, {}
    except Exception as ex:
        raise OAuthGalat(
            f"panggilan ke Gmail API gagal ({type(ex).__name__})"
        ) from ex


# ------------------------------------------------------------------
# Langkah 1 — mulai: minta kode perangkat, tulis berkas serah-terima
# ------------------------------------------------------------------
def mulai():
    """Minta kode perangkat ke Google dan tulis berkas serah-terima
    rahasia oauth-menunggu.json (izin 600). Kembalikan ringkasan
    AMAN untuk induk: {user_code, verification_url,
    kedaluwarsa_detik, berkas_serah}. device_code TIDAK ada di
    ringkasan ini (hanya di berkas rahasia)."""
    klien = _baca_klien()
    kode_http, jawab = _post_form(_url_kode(), {
        "client_id": klien["client_id"], "scope": SCOPE})
    if kode_http != 200 or not jawab.get("device_code"):
        raise OAuthGalat(
            f"Google menolak permintaan kode perangkat (status "
            f"{kode_http}, galat {jawab.get('error', '?')})")
    sekarang = int(time.time())
    serah = {
        "status": "menunggu-persetujuan",
        "user_code": jawab["user_code"],
        "verification_url": jawab.get(
            "verification_url", "https://www.google.com/device"),
        "device_code": jawab["device_code"],
        "dibuat": sekarang,
        "kedaluwarsa": sekarang + int(jawab.get("expires_in", 1800)),
        "interval": int(jawab.get("interval", 5)),
        "scope": SCOPE,
        "akun": AKUN_INDUK,
    }
    jalur = rahasia.simpan_json_rahasia(NAMA_MENUNGGU, serah)
    return {"user_code": serah["user_code"],
            "verification_url": serah["verification_url"],
            "kedaluwarsa_detik": int(jawab.get("expires_in", 1800)),
            "berkas_serah": jalur}


def keadaan_menunggu():
    """Ringkasan aman berkas serah-terima (tanpa device_code):
    {ada, status, user_code, verification_url, kedaluwarsa}."""
    data = rahasia.baca_json_rahasia(NAMA_MENUNGGU)
    if not data:
        return {"ada": False, "status": None}
    return {"ada": True, "status": data.get("status"),
            "user_code": data.get("user_code"),
            "verification_url": data.get("verification_url"),
            "kedaluwarsa": data.get("kedaluwarsa")}


def _tandai_menunggu(status, **tambahan):
    data = rahasia.baca_json_rahasia(NAMA_MENUNGGU) or {}
    data["status"] = status
    data.update(tambahan)
    rahasia.simpan_json_rahasia(NAMA_MENUNGGU, data)


# ------------------------------------------------------------------
# Langkah 2 — tukar: polling sampai disetujui, segel refresh token
# ------------------------------------------------------------------
def _simpan_refresh_ke_toko(refresh_token):
    """Segel refresh token ke toko kredensial sebagai layanan
    'gmail-oauth' (nilai tersegel; entri diganti bila sudah ada)."""
    if not toko_kredensial.ada_toko():
        raise OAuthGalat(
            "toko kredensial badan belum dibuat — buat WADAH tokonya "
            "dulu (buat_toko/buat_toko_kosong), baru tukar() bisa "
            "menyimpan refresh token tersegel. Prasyaratnya wadah, "
            "bukan nilai induk: layanan gmail-oauth bersandi sendiri "
            "dan tidak menyentuh entri induk")
    nama_ada = [d["layanan"] for d in toko_kredensial.daftar_layanan()]
    if LAYANAN in nama_ada:
        payload = toko_kredensial.buka()
        payload["layanan"][LAYANAN] = {
            "akun": AKUN_INDUK, "sandi": refresh_token}
        toko_kredensial._simpan(payload)
    else:
        toko_kredensial.tambah_layanan(
            LAYANAN, AKUN_INDUK, pakai_sandi_induk=False,
            sandi_sendiri=refresh_token)
    return True


def _cache_token_akses(token_akses, expires_in):
    sekarang = int(time.time())
    rahasia.simpan_json_rahasia(NAMA_CACHE_TOKEN, {
        "access_token": token_akses,
        "diperoleh": sekarang,
        "kedaluwarsa": sekarang + int(expires_in or 3600)})


def tukar(batas_detik=1800, tidur=time.sleep):
    """Polling endpoint token sampai persetujuan selesai (atau
    batas habis/ditolak/kedaluwarsa), lalu segel refresh token ke
    toko kredensial. Kembalikan ringkasan AMAN. Prasyarat diperiksa
    SEBELUM polling supaya kode perangkat tidak hangus percuma:
    berkas klien ada, berkas serah-terima ada, toko kredensial ada.
    """
    klien = _baca_klien()
    serah = rahasia.baca_json_rahasia(NAMA_MENUNGGU)
    if not serah or not serah.get("device_code"):
        raise OAuthGalat(
            "tidak ada penukaran yang menunggu — jalankan mulai() "
            "dulu")
    if serah.get("status") == "selesai":
        raise OAuthGalat("penukaran ini sudah selesai sebelumnya")
    if not toko_kredensial.ada_toko():
        raise OAuthGalat(
            "toko kredensial badan belum dibuat — buat WADAH tokonya "
            "dulu (buat_toko/buat_toko_kosong), baru tukar() "
            "dijalankan (kode perangkat belum dipakai, persetujuan "
            "tidak hangus; nilai induk tidak disyaratkan)")
    interval = max(1, int(serah.get("interval", 5)))
    deadline = time.time() + batas_detik
    while True:
        kode_http, jawab = _post_form(_url_token(), {
            "client_id": klien["client_id"],
            "client_secret": klien["client_secret"],
            "device_code": serah["device_code"],
            "grant_type": GRANT_PERANGKAT})
        if kode_http == 200 and jawab.get("access_token"):
            refresh = jawab.get("refresh_token")
            if not refresh:
                raise OAuthGalat(
                    "Google menjawab tanpa refresh_token — penukaran "
                    "tidak bisa disimpan sebagai akses menetap")
            _simpan_refresh_ke_toko(refresh)
            _cache_token_akses(jawab["access_token"],
                               jawab.get("expires_in"))
            bersih = {k: v for k, v in serah.items()
                      if k != "device_code"}
            bersih["status"] = "selesai"
            bersih["selesai"] = int(time.time())
            rahasia.simpan_json_rahasia(NAMA_MENUNGGU, bersih)
            return {"tersimpan_ke_toko": True, "layanan": LAYANAN,
                    "akun": AKUN_INDUK,
                    "access_token_kedaluwarsa_detik":
                        int(jawab.get("expires_in") or 3600)}
        galat = jawab.get("error")
        if galat == "authorization_pending":
            pass
        elif galat == "slow_down":
            interval += 5
        elif galat in ("access_denied", "expired_token"):
            _tandai_menunggu(f"gagal-{galat}")
            raise OAuthGalat(
                f"persetujuan berakhir: {galat} — jalankan mulai() "
                "untuk kode baru")
        else:
            raise OAuthGalat(
                f"endpoint token menjawab galat tak terduga: "
                f"{galat or kode_http}")
        if time.time() + interval > deadline:
            raise OAuthGalat(
                "batas waktu polling habis; persetujuan belum "
                "selesai (kode perangkat tidak dipakai lagi sesudah "
                "kedaluwarsanya)")
        tidur(interval)


# ------------------------------------------------------------------
# Jalur kode otorisasi DESKTOP — jalur sah untuk Gmail
# (klien "Desktop app" + PKCE S256 + redirect http://127.0.0.1)
# ------------------------------------------------------------------
def _hapus_berkas_rahasia(nama):
    """Hapus satu berkas dari folder rahasia (nama divalidasi
    seperti di modul rahasia). True bila berkasnya ada dan lenyap."""
    if "/" in nama or "\\" in nama or nama.startswith("."):
        raise ValueError(f"nama berkas rahasia tidak sah: {nama!r}")
    jalur = os.path.join(rahasia.folder_rahasia(), nama)
    if os.path.exists(jalur):
        os.remove(jalur)
        return True
    return False


def _tantangan_pkce(verifier):
    ringkasan = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(ringkasan).rstrip(b"=").decode(
        "ascii")


def buat_url_persetujuan(port=None):
    """Hasilkan URL persetujuan Google untuk alur desktop + PKCE.
    code_verifier BARU dibuat setiap panggilan dan disimpan HANYA
    di berkas rahasia NAMA_VERIFIER (izin 600, folder rahasia);
    yang keluar ke pemanggil hanya URL (memuat code_challenge,
    BUKAN verifier) + redirect_uri. URL ini aman dibagikan ke
    induk untuk dibuka di peramban yang masuk sebagai akun induk.
    Kembalikan {url, redirect_uri, berkas_verifier}."""
    klien = _baca_klien_desktop()
    verifier = secrets.token_urlsafe(64)
    redirect = (REDIRECT_BAWAAN if port is None
                else f"http://127.0.0.1:{int(port)}")
    jalur = rahasia.simpan_json_rahasia(NAMA_VERIFIER, {
        "code_verifier": verifier,
        "redirect_uri": redirect,
        "dibuat": int(time.time()),
        "scope": SCOPE,
        "akun": AKUN_INDUK})
    parameter = {
        "client_id": klien["client_id"],
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "code_challenge": _tantangan_pkce(verifier),
        "code_challenge_method": "S256",
    }
    url = (_url_otentikasi() + "?"
           + urllib.parse.urlencode(parameter))
    return {"url": url, "redirect_uri": redirect,
            "berkas_verifier": jalur}


def keadaan_verifier():
    """Ringkasan aman berkas verifier: {ada, dibuat, redirect_uri}.
    Nilai verifier TIDAK pernah keluar dari fungsi ini."""
    data = rahasia.baca_json_rahasia(NAMA_VERIFIER)
    if not data or not data.get("code_verifier"):
        return {"ada": False}
    return {"ada": True, "dibuat": data.get("dibuat"),
            "redirect_uri": data.get("redirect_uri")}


def tukar_kode(code):
    """Tukar kode otorisasi (dari redirect 127.0.0.1 sesudah
    persetujuan peramban) menjadi token: POST ke endpoint token
    dengan code_verifier dari berkas rahasia, segel refresh token
    ke toko kredensial sebagai layanan 'gmail-oauth' (pembantu
    yang sama dengan alur lama), cache access token, lalu HAPUS
    berkas verifier. Prasyarat toko diperiksa SEBELUM kode dipakai
    supaya kode tidak hangus percuma. Kembalikan ringkasan AMAN.
    """
    code = (code or "").strip()
    if not code:
        raise OAuthGalat("kode otorisasi kosong")
    if not toko_kredensial.ada_toko():
        raise OAuthGalat(
            "toko kredensial badan belum dibuat — buat WADAH "
            "tokonya dulu (buat_toko/buat_toko_kosong), baru "
            "tukar_kode() dijalankan (kode belum dipakai, "
            "persetujuan tidak hangus; nilai induk tidak "
            "disyaratkan)")
    simpan = rahasia.baca_json_rahasia(NAMA_VERIFIER)
    if not simpan or not simpan.get("code_verifier"):
        raise OAuthGalat(
            "tidak ada code_verifier yang menunggu — jalankan "
            "buat_url_persetujuan() dulu, setujui URL-nya di "
            "peramban, lalu serahkan kodenya")
    klien = _baca_klien_desktop()
    kode_http, jawab = _post_form(_url_token(), {
        "client_id": klien["client_id"],
        "client_secret": klien["client_secret"],
        "code": code,
        "code_verifier": simpan["code_verifier"],
        "grant_type": GRANT_KODE,
        "redirect_uri": simpan.get("redirect_uri") or REDIRECT_BAWAAN})
    if kode_http != 200 or not jawab.get("access_token"):
        raise OAuthGalat(
            f"penukaran kode otorisasi gagal (status {kode_http}, "
            f"galat {jawab.get('error', '?')}) — kode otorisasi "
            "hanya berlaku sekali; buat URL persetujuan baru bila "
            "perlu mengulang")
    refresh = jawab.get("refresh_token")
    if not refresh:
        raise OAuthGalat(
            "Google menjawab tanpa refresh_token — penukaran "
            "tidak bisa disimpan sebagai akses menetap (pastikan "
            "URL dibuat dengan access_type=offline + prompt=consent "
            "lewat buat_url_persetujuan())")
    _simpan_refresh_ke_toko(refresh)
    _cache_token_akses(jawab["access_token"], jawab.get("expires_in"))
    _hapus_berkas_rahasia(NAMA_VERIFIER)
    return {"tersimpan_ke_toko": True, "layanan": LAYANAN,
            "akun": AKUN_INDUK,
            "access_token_kedaluwarsa_detik":
                int(jawab.get("expires_in") or 3600)}


# ------------------------------------------------------------------
# Token akses dari refresh token tersegel
# ------------------------------------------------------------------
def token_tersegel_ada():
    """True bila toko kredensial memuat layanan gmail-oauth.
    Hanya membaca NAMA layanan — nilai tidak dibuka."""
    try:
        if not toko_kredensial.ada_toko():
            return False
        return LAYANAN in [d["layanan"]
                           for d in toko_kredensial.daftar_layanan()]
    except Exception:
        return False


def _refresh_token():
    # Fungsi pakai internal: nilai hanya masuk panggilan token.
    return toko_kredensial.sandi_untuk(LAYANAN)


def token_akses(paksa_baru=False):
    """Access token Gmail yang berlaku: dari cache berkas rahasia
    google-token.json bila belum kedaluwarsa, selainnya ditukar
    dari refresh token tersegel dan cache diperbarui. Nilai hanya
    dikembalikan ke fungsi pakai (kepala Authorization)."""
    if not paksa_baru:
        cache = rahasia.token_google()
        if cache and int(cache.get("kedaluwarsa") or 0) > \
                int(time.time()) + 30:
            return cache["access_token"]
    if not token_tersegel_ada():
        raise OAuthGalat(
            "refresh token gmail-oauth belum tersegel di toko "
            "kredensial — selesaikan alur kode otorisasi desktop "
            "(buat_url_persetujuan + persetujuan pemilik di "
            "peramban + tukar_kode) dulu")
    klien = _klien_untuk_refresh()
    kode_http, jawab = _post_form(_url_token(), {
        "client_id": klien["client_id"],
        "client_secret": klien["client_secret"],
        "refresh_token": _refresh_token(),
        "grant_type": "refresh_token"})
    if kode_http != 200 or not jawab.get("access_token"):
        raise OAuthGalat(
            f"penukaran refresh token gagal (status {kode_http}, "
            f"galat {jawab.get('error', '?')})")
    _cache_token_akses(jawab["access_token"], jawab.get("expires_in"))
    return jawab["access_token"]


# ------------------------------------------------------------------
# Status hidup
# ------------------------------------------------------------------
def status():
    """{token_tersegel, bisa_dipakai, jumlah_pesan, alasan}.
    Bukti hidup = panggilan users/me/profile yang berhasil; yang
    dilaporkan hanya JUMLAH pesan, tidak ada isi/token."""
    if not token_tersegel_ada():
        return {"token_tersegel": False, "bisa_dipakai": False,
                "jumlah_pesan": None,
                "alasan": ("refresh token gmail-oauth belum tersegel "
                           "di toko kredensial")}
    try:
        token = token_akses()
        kode_http, profil = _get_json(
            f"{_url_api()}/users/me/profile", token)
        if kode_http != 200:
            return {"token_tersegel": True, "bisa_dipakai": False,
                    "jumlah_pesan": None,
                    "alasan": (f"Gmail API menolak profil (status "
                               f"{kode_http})")}
        return {"token_tersegel": True, "bisa_dipakai": True,
                "jumlah_pesan": profil.get("messagesTotal"),
                "alasan": None}
    except OAuthGalat as ex:
        return {"token_tersegel": True, "bisa_dipakai": False,
                "jumlah_pesan": None, "alasan": str(ex)}
