# Uji OAuth Gmail Badan Internet — alur perangkat resmi Google,
# sisi lokal (perintah Han 24 Des 2026: "buat oauth untuknya, kamu
# yang buat").
#
# Berjalan melawan server OAuth+Gmail TIRUAN lokal (127.0.0.1) —
# tidak ada panggilan ke Google nyata, tidak ada kredensial nyata.
# Folder rahasia + benih segel UJI di temp; toko nyata tidak
# tersentuh; jurnal badan tidak ditulis sama sekali oleh uji ini.
#
#   Fase A — MULAI: berkas klien tiruan -> oauth_gmail.mulai() ->
#     berkas serah-terima oauth-menunggu.json lahir izin 600,
#     memuat user_code + verification_url; ringkasan yang
#     dikembalikan TIDAK memuat device_code; status() sebelum ada
#     token menjawab token_tersegel=False dengan jujur.
#   Fase B — TUKAR: tukar() berjalan di utas (polling menerima
#     authorization_pending), persetujuan tiruan diberikan lewat
#     GET /setujui, polling berhasil; refresh token tiruan TERSEGEL
#     di toko sebagai layanan 'gmail-oauth'; berkas serah-terima
#     sesudah selesai TIDAK lagi memuat device_code.
#   Fase C — STATUS: oauth_gmail.status() memanggil profil tiruan
#     -> bisa_dipakai=True, jumlah_pesan=4242; cache token dibuang
#     lalu status() lagi -> jalur penukaran refresh token terbukti
#     (penghitung server naik) dan tetap 4242.
#   Fase D — OPERATOR EMAIL TERSAMBUNG: operator_email
#     .status_akses() menyatakan siap_baca dari toko; KotakSurat
#     mode gmail membaca daftar pesan tiruan lewat API dengan
#     access token hasil segel (GMAIL_API diarahkan ke server
#     tiruan di proses uji ini saja).
#   Fase E — PINDAI RAHASIA: nilai client_secret tiruan, refresh
#     token tiruan, kedua access token tiruan, dan device_code
#     TIDAK muncul di berkas bukti ini maupun di berkas
#     serah-terima akhir.
#
# Bukti: uji/bukti-oauth-gmail.json.
import json, os, secrets, stat, subprocess, sys, tempfile
import threading, time
import urllib.request

TI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODUL = os.path.join(TI, "modul")
UJI = os.path.join(TI, "uji")
sys.path.insert(0, MODUL)
sys.path.insert(0, UJI)

import server_oauth_uji as srv_modul

SANDI_INDUK_UJI = "sandi-induk-tiruan-oauth-bukan-asli"
RAHASIA_KLIEN_UJI = "rahasia-klien-uji-zzz-bukan-asli"
NILAI_TERLARANG = [RAHASIA_KLIEN_UJI, srv_modul.TOKEN_SEGAR,
                   srv_modul.TOKEN_AKSES[0], srv_modul.TOKEN_AKSES[1],
                   srv_modul.KODE_PERANGKAT]


def main():
    bukti = {"uji": "oauth-gmail-alur-perangkat", "fase": {}}
    lolos_semua = True

    srv = srv_modul.buat_server()
    dasar = f"http://127.0.0.1:{srv.server_address[1]}"

    rahasia_uji = tempfile.mkdtemp(prefix="rahasia-uji-oauth-")
    os.chmod(rahasia_uji, 0o700)
    jalur_benih = os.path.join(rahasia_uji, "benih-uji.seed")
    with open(jalur_benih, "wb") as f:
        f.write(secrets.token_bytes(32))
    os.chmod(jalur_benih, 0o600)
    jalur_klien = os.path.join(rahasia_uji, "klien-uji.json")
    with open(jalur_klien, "w", encoding="utf-8") as f:
        json.dump({"installed": {
            "client_id": "klien-uji.apps.googleusercontent.com",
            "client_secret": RAHASIA_KLIEN_UJI,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"]}}, f)
    os.chmod(jalur_klien, 0o600)

    os.environ["VON_RAHASIA_TANGAN"] = rahasia_uji
    os.environ["VON_KUNCI_TOKO"] = jalur_benih
    os.environ["VON_OAUTH_KLIEN_JSON"] = jalur_klien
    os.environ["VON_OAUTH_URL_KODE"] = dasar + "/device/code"
    os.environ["VON_OAUTH_URL_TOKEN"] = dasar + "/token"
    os.environ["VON_GMAIL_URL_API"] = dasar + "/gmail/v1"

    import rahasia, toko_kredensial, oauth_gmail

    toko_kredensial.buat_toko(SANDI_INDUK_UJI)

    # ---------- FASE A: mulai ----------
    status_awal = oauth_gmail.status()
    mulai = oauth_gmail.mulai()
    jalur_serah = os.path.join(rahasia_uji, "oauth-menunggu.json")
    izin_serah = stat.S_IMODE(os.stat(jalur_serah).st_mode)
    serah = json.loads(open(jalur_serah, encoding="utf-8").read())
    fase_a = {
        "lolos": bool(
            mulai["user_code"] == srv_modul.KODE_PENGGUNA
            and "google.com/device" in mulai["verification_url"]
            and "device_code" not in mulai
            and izin_serah == 0o600
            and serah["status"] == "menunggu-persetujuan"
            and serah["user_code"] == srv_modul.KODE_PENGGUNA
            and status_awal["token_tersegel"] is False
            and status_awal["jumlah_pesan"] is None),
        "izin_berkas_serah": oct(izin_serah),
        "status_serah": serah.get("status"),
        "ringkasan_muat_device_code": "device_code" in mulai,
        "status_sebelum_token": status_awal,
    }
    bukti["fase"]["A_mulai"] = fase_a
    lolos_semua &= fase_a["lolos"]

    # ---------- FASE B: tukar (polling -> disetujui -> tersegel) --
    hasil_tukar = {}

    def jalankan_tukar():
        try:
            hasil_tukar["hasil"] = oauth_gmail.tukar(batas_detik=60)
        except Exception as ex:
            hasil_tukar["galat"] = f"{type(ex).__name__}: {ex}"

    utas = threading.Thread(target=jalankan_tukar)
    utas.start()
    time.sleep(2.5)
    urllib.request.urlopen(dasar + "/setujui", timeout=10).read()
    utas.join(timeout=30)
    serah_akhir = json.loads(open(jalur_serah, encoding="utf-8").read())
    mentah_serah_akhir = open(jalur_serah, "rb").read()
    try:
        nilai_tersegel = toko_kredensial.sandi_untuk("gmail-oauth")
    except Exception:
        nilai_tersegel = None
    fase_b = {
        "lolos": bool(
            hasil_tukar.get("hasil", {}).get("tersimpan_ke_toko")
            and nilai_tersegel == srv_modul.TOKEN_SEGAR
            and srv_modul.KEADAAN["polling"] >= 2
            and serah_akhir.get("status") == "selesai"
            and "device_code" not in serah_akhir
            and srv_modul.KODE_PERANGKAT.encode()
            not in mentah_serah_akhir),
        "jumlah_polling_sebelum_setuju": srv_modul.KEADAAN["polling"],
        "layanan_di_toko": [d["layanan"] for d in
                            toko_kredensial.daftar_layanan()],
        "status_serah_akhir": serah_akhir.get("status"),
        "device_code_masih_di_berkas_serah":
            srv_modul.KODE_PERANGKAT.encode() in mentah_serah_akhir,
        "galat": hasil_tukar.get("galat"),
    }
    bukti["fase"]["B_tukar"] = fase_b
    lolos_semua &= fase_b["lolos"]

    # ---------- FASE C: status hidup + jalur refresh ----------
    st1 = oauth_gmail.status()
    jalur_cache = os.path.join(rahasia_uji, "google-token.json")
    izin_cache = stat.S_IMODE(os.stat(jalur_cache).st_mode)
    os.remove(jalur_cache)
    segar_sebelum = srv_modul.KEADAAN["penukaran_segar"]
    st2 = oauth_gmail.status()
    fase_c = {
        "lolos": bool(
            st1["token_tersegel"] and st1["bisa_dipakai"]
            and st1["jumlah_pesan"] == srv_modul.JUMLAH_PESAN
            and izin_cache == 0o600
            and st2["bisa_dipakai"]
            and st2["jumlah_pesan"] == srv_modul.JUMLAH_PESAN
            and srv_modul.KEADAAN["penukaran_segar"] > segar_sebelum),
        "status_dari_cache": st1,
        "status_sesudah_refresh": st2,
        "penukaran_refresh_terjadi":
            srv_modul.KEADAAN["penukaran_segar"] > segar_sebelum,
        "izin_cache_token": oct(izin_cache),
    }
    bukti["fase"]["C_status"] = fase_c
    lolos_semua &= fase_c["lolos"]

    # ---------- FASE D: operator email tersambung ----------
    import operator_email
    sa = operator_email.status_akses()
    operator_email.GMAIL_API = dasar + "/gmail/v1/users/me"
    kotak = operator_email.KotakSurat(mode="gmail")
    daftar = kotak.cari("uji", maks=5)
    fase_d = {
        "lolos": bool(
            sa["token_ada"] and sa["siap_baca"]
            and sa.get("sumber_token") == "toko-kredensial:gmail-oauth"
            and len(daftar) == 1 and daftar[0]["id"] == "m1"
            and daftar[0]["subjek"] == "Pesan Uji"),
        "status_akses": {k: sa.get(k) for k in
                         ("token_ada", "siap_baca", "sumber_token")},
        "pesan_terbaca": [{"id": p["id"], "subjek": p["subjek"]}
                          for p in daftar],
    }
    bukti["fase"]["D_operator_email"] = fase_d
    lolos_semua &= fase_d["lolos"]

    # ---------- keadaan berkas klien NYATA (di luar uji) ----------
    env_bersih = {k: v for k, v in os.environ.items()
                  if not k.startswith("VON_OAUTH")
                  and k != "VON_RAHASIA_TANGAN"}
    probe = subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, " + repr(MODUL) + ");"
         "import oauth_gmail; print(oauth_gmail.cari_berkas_klien())"],
        capture_output=True, text=True, timeout=60, env=env_bersih)
    ketemu = probe.stdout.strip()
    bukti["berkas_klien_nyata"] = (
        ketemu if ketemu and ketemu != "None"
        else None)
    bukti["keadaan_nyata"] = (
        "berkas klien ditemukan" if bukti["berkas_klien_nyata"]
        else "MENUNGGU berkas JSON klien dari tugas peramban "
             "(belum ada di ~/Downloads / ~/ / ~/workspace)")

    # ---------- FASE E: pindai rahasia ----------
    teks_bukti_sementara = json.dumps(
        {k: v for k, v in bukti.items()}, ensure_ascii=False)
    bocor_bukti = [n for n in NILAI_TERLARANG
                   if n in teks_bukti_sementara]
    bocor_serah = [n for n in NILAI_TERLARANG
                   if n.encode() in mentah_serah_akhir]
    fase_e = {
        "lolos": bool(not bocor_bukti and not bocor_serah),
        "nilai_terlarang_di_bukti": bocor_bukti,
        "nilai_terlarang_di_berkas_serah_akhir": bocor_serah,
    }
    bukti["fase"]["E_pindai_rahasia"] = fase_e
    lolos_semua &= fase_e["lolos"]

    bukti["folder_rahasia_uji"] = rahasia_uji
    bukti["lolos_semua"] = bool(lolos_semua)
    with open(os.path.join(UJI, "bukti-oauth-gmail.json"), "w",
              encoding="utf-8") as f:
        json.dump(bukti, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(bukti, ensure_ascii=False, indent=2))
    srv.shutdown()
    return 0 if lolos_semua else 1


if __name__ == "__main__":
    sys.exit(main())
