# Uji OAuth Gmail Badan Internet — JALUR KODE OTORISASI DESKTOP
# (klien "Desktop app" + PKCE S256 + redirect http://127.0.0.1).
#
# Latar: alur perangkat Google TIDAK mendukung scope Gmail sama
# sekali (dokumentasi resmi membatasi scope endpoint kode
# perangkat hanya ke email/openid/profile/drive.appdata/
# drive.file/youtube), jadi jalur desktop inilah jalur sahnya.
#
# Berjalan melawan server OAuth+Gmail TIRUAN lokal (127.0.0.1) —
# tidak ada panggilan ke Google nyata, tidak ada kredensial
# nyata. Folder rahasia + benih segel UJI di temp; toko nyata
# tidak tersentuh; jurnal badan tidak ditulis sama sekali.
#
#   Fase A — BERKAS KLIEN: folder rahasia uji memuat DUA berkas:
#     klien TV tiruan (nama lama, tanpa redirect_uris) dan klien
#     DESKTOP tiruan (nama persis
#     client_secret_badan-bebas-email-desktop.json, dengan
#     redirect_uris loopback). cari_berkas_klien_desktop() wajib
#     memilih berkas DESKTOP dan tidak pernah berkas TV.
#     status() sebelum ada token menjawab token_tersegel=False.
#   Fase B — URL PKCE: buat_url_persetujuan() -> URL memuat
#     client_id desktop, redirect_uri http://127.0.0.1,
#     response_type=code, scope gmail.readonly, access_type=
#     offline, prompt=consent, code_challenge_method=S256;
#     code_challenge di URL COCOK dengan hash S256 dari verifier
#     di berkas rahasia (izin 600); nilai verifier TIDAK ada
#     di URL.
#   Fase C — TUKAR KODE: tukar_kode() -> server tiruan menerima
#     grant authorization_code dengan code_verifier yang sama
#     persis; refresh token tiruan TERSEGEL di toko sebagai
#     layanan 'gmail-oauth'; berkas verifier LENYAP sesudahnya.
#   Fase D — STATUS: oauth_gmail.status() -> bisa_dipakai=True,
#     jumlah_pesan=4242; cache token dibuang lalu status() lagi
#     -> jalur penukaran refresh token dengan klien DESKTOP
#     terbukti (penghitung server naik) dan tetap 4242.
#   Fase E — PINDAI RAHASIA: nilai client_secret desktop tiruan,
#     refresh token tiruan, kedua access token tiruan, kode
#     otorisasi tiruan, dan nilai code_verifier TIDAK muncul
#     di berkas bukti ini.
#
# Bukti: uji/bukti-oauth-desktop.json.
import base64, hashlib, json, os, secrets, stat, sys, tempfile
import urllib.parse

TI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODUL = os.path.join(TI, "modul")
UJI = os.path.join(TI, "uji")
sys.path.insert(0, MODUL)
sys.path.insert(0, UJI)

import server_oauth_uji as srv_modul

RAHASIA_DESKTOP_UJI = "rahasia-klien-desktop-uji-zzz-bukan-asli"
RAHASIA_TV_UJI = "rahasia-klien-tv-uji-yyy-bukan-asli"
ID_DESKTOP_UJI = "klien-desktop-uji.apps.googleusercontent.com"
ID_TV_UJI = "klien-tv-uji.apps.googleusercontent.com"


def tantangan(verifier):
    ringkasan = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(ringkasan).rstrip(b"=").decode(
        "ascii")


def main():
    bukti = {"uji": "oauth-gmail-kode-otorisasi-desktop", "fase": {}}
    lolos_semua = True

    srv = srv_modul.buat_server()
    dasar = f"http://127.0.0.1:{srv.server_address[1]}"

    rahasia_uji = tempfile.mkdtemp(prefix="rahasia-uji-desktop-")
    os.chmod(rahasia_uji, 0o700)
    jalur_benih = os.path.join(rahasia_uji, "benih-uji.seed")
    with open(jalur_benih, "wb") as f:
        f.write(secrets.token_bytes(32))
    os.chmod(jalur_benih, 0o600)

    # Berkas klien TV tiruan (bentuk lama: TANPA redirect_uris).
    jalur_tv = os.path.join(
        rahasia_uji, "client_secret_badan-bebas-email.json")
    with open(jalur_tv, "w", encoding="utf-8") as f:
        json.dump({"installed": {
            "client_id": ID_TV_UJI,
            "client_secret": RAHASIA_TV_UJI,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token"}}, f)
    os.chmod(jalur_tv, 0o600)
    # Berkas klien DESKTOP tiruan (nama persis + redirect_uris).
    jalur_desktop = os.path.join(
        rahasia_uji,
        "client_secret_badan-bebas-email-desktop.json")
    with open(jalur_desktop, "w", encoding="utf-8") as f:
        json.dump({"installed": {
            "client_id": ID_DESKTOP_UJI,
            "client_secret": RAHASIA_DESKTOP_UJI,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"]}}, f)
    os.chmod(jalur_desktop, 0o600)

    os.environ["VON_RAHASIA_TANGAN"] = rahasia_uji
    os.environ["VON_KUNCI_TOKO"] = jalur_benih
    os.environ["VON_OAUTH_URL_TOKEN"] = dasar + "/token"
    os.environ["VON_GMAIL_URL_API"] = dasar + "/gmail/v1"
    for kunci in ("VON_OAUTH_KLIEN_JSON",
                  "VON_OAUTH_KLIEN_DESKTOP_JSON",
                  "VON_OAUTH_URL_KODE", "VON_OAUTH_URL_OTENTIKASI"):
        os.environ.pop(kunci, None)

    import toko_kredensial, oauth_gmail

    # Wadah toko TANPA nilai induk — prasyarat jalur ini memang
    # wadahnya saja (layanan gmail-oauth bersandi sendiri).
    toko_kredensial.buat_toko_kosong()

    # ---------- FASE A: berkas klien desktop, bukan TV ----------
    ketemu = oauth_gmail.cari_berkas_klien_desktop()
    status_awal = oauth_gmail.status()
    fase_a = {
        "lolos": bool(
            ketemu == jalur_desktop
            and ketemu != jalur_tv
            and status_awal["token_tersegel"] is False
            and status_awal["jumlah_pesan"] is None),
        "berkas_terpilih_adalah_desktop": ketemu == jalur_desktop,
        "berkas_terpilih_adalah_tv": ketemu == jalur_tv,
        "status_sebelum_token": status_awal,
    }
    bukti["fase"]["A_berkas_klien"] = fase_a
    lolos_semua &= fase_a["lolos"]

    # ---------- FASE B: URL persetujuan ber-PKCE ----------
    hasil_url = oauth_gmail.buat_url_persetujuan()
    url = hasil_url["url"]
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    satu = lambda k: (q.get(k) or [None])[0]
    jalur_verifier = os.path.join(
        rahasia_uji, "oauth-desktop-verifier.json")
    izin_verifier = stat.S_IMODE(os.stat(jalur_verifier).st_mode)
    verifier = json.loads(
        open(jalur_verifier, encoding="utf-8").read())["code_verifier"]
    keadaan_v = oauth_gmail.keadaan_verifier()
    fase_b = {
        "lolos": bool(
            urllib.parse.urlparse(url).netloc
            == "accounts.google.com"
            and satu("client_id") == ID_DESKTOP_UJI
            and satu("client_id") != ID_TV_UJI
            and satu("redirect_uri") == "http://127.0.0.1"
            and satu("response_type") == "code"
            and satu("scope") == oauth_gmail.SCOPE
            and satu("access_type") == "offline"
            and satu("prompt") == "consent"
            and satu("code_challenge_method") == "S256"
            and satu("code_challenge") == tantangan(verifier)
            and verifier not in url
            and izin_verifier == 0o600
            and keadaan_v.get("ada") is True
            and verifier not in json.dumps(keadaan_v)),
        "izin_berkas_verifier": oct(izin_verifier),
        "challenge_cocok_hash_verifier":
            satu("code_challenge") == tantangan(verifier),
        "verifier_ada_di_url": verifier in url,
        "redirect_uri": satu("redirect_uri"),
        "access_type": satu("access_type"),
        "prompt": satu("prompt"),
    }
    bukti["fase"]["B_url_pkce"] = fase_b
    lolos_semua &= fase_b["lolos"]

    # ---------- FASE C: tukar kode -> tersegel, verifier lenyap --
    hasil_tukar = oauth_gmail.tukar_kode(srv_modul.KODE_OTORISASI)
    pertukaran = srv_modul.KEADAAN["pertukaran_kode"] or {}
    try:
        nilai_tersegel = toko_kredensial.sandi_untuk("gmail-oauth")
    except Exception:
        nilai_tersegel = None
    verifier_lenyap = not os.path.exists(jalur_verifier)
    fase_c = {
        "lolos": bool(
            hasil_tukar.get("tersimpan_ke_toko")
            and srv_modul.KEADAAN["penukaran_kode"] == 1
            and pertukaran.get("grant_type") == "authorization_code"
            and pertukaran.get("code_verifier") == verifier
            and pertukaran.get("redirect_uri") == "http://127.0.0.1"
            and nilai_tersegel == srv_modul.TOKEN_SEGAR
            and verifier_lenyap
            and oauth_gmail.keadaan_verifier().get("ada") is False),
        "penukaran_ke_server": srv_modul.KEADAAN["penukaran_kode"],
        "verifier_terkirim_cocok":
            pertukaran.get("code_verifier") == verifier,
        "layanan_di_toko": [d["layanan"] for d in
                            toko_kredensial.daftar_layanan()],
        "berkas_verifier_lenyap": verifier_lenyap,
    }
    bukti["fase"]["C_tukar_kode"] = fase_c
    lolos_semua &= fase_c["lolos"]

    # ---------- FASE D: status hidup + jalur refresh desktop ----
    st1 = oauth_gmail.status()
    jalur_cache = os.path.join(rahasia_uji, "google-token.json")
    os.remove(jalur_cache)
    segar_sebelum = srv_modul.KEADAAN["penukaran_segar"]
    st2 = oauth_gmail.status()
    fase_d = {
        "lolos": bool(
            st1["token_tersegel"] and st1["bisa_dipakai"]
            and st1["jumlah_pesan"] == srv_modul.JUMLAH_PESAN
            and st2["bisa_dipakai"]
            and st2["jumlah_pesan"] == srv_modul.JUMLAH_PESAN
            and srv_modul.KEADAAN["penukaran_segar"] > segar_sebelum),
        "status_dari_cache": st1,
        "status_sesudah_refresh": st2,
        "penukaran_refresh_terjadi":
            srv_modul.KEADAAN["penukaran_segar"] > segar_sebelum,
    }
    bukti["fase"]["D_status"] = fase_d
    lolos_semua &= fase_d["lolos"]

    # ---------- FASE E: pindai rahasia ----------
    terlarang = [RAHASIA_DESKTOP_UJI, RAHASIA_TV_UJI,
                 srv_modul.TOKEN_SEGAR, srv_modul.TOKEN_AKSES[0],
                 srv_modul.TOKEN_AKSES[1], srv_modul.KODE_OTORISASI,
                 verifier]
    teks = json.dumps(bukti, ensure_ascii=False)
    bocor = [n for n in terlarang if n in teks]
    fase_e = {"lolos": not bocor, "nilai_terlarang_di_bukti": bocor}
    bukti["fase"]["E_pindai_rahasia"] = fase_e
    lolos_semua &= fase_e["lolos"]

    bukti["folder_rahasia_uji"] = rahasia_uji
    bukti["lolos_semua"] = bool(lolos_semua)
    with open(os.path.join(UJI, "bukti-oauth-desktop.json"), "w",
              encoding="utf-8") as f:
        json.dump(bukti, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(bukti, ensure_ascii=False, indent=2))
    srv.shutdown()
    return 0 if lolos_semua else 1


if __name__ == "__main__":
    sys.exit(main())
