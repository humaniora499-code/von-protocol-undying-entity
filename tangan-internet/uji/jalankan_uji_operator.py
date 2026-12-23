# Uji operator Tangan Internet — email tiruan, HTTP, peramban.
#
# Fase:
#   A — EMAIL TIRUAN ujung ke ujung: fixture email verifikasi ->
#       cari -> baca -> ekstrak tautan -> buka lewat operator HTTP
#       ke server uji lokal -> nilai berhasil dari halaman hasil.
#       Termasuk kasus negatif: tautan token salah dinilai GAGAL.
#   B — HTTP/API: pola_api_dulu memilih jalan API resmi lebih dulu;
#       sesi cookie tersimpan ke berkas rahasia (izin 600) dan
#       termuat kembali oleh sesi baru; status_akses email jujur
#       (token OAuth nyata BELUM ada -> siap_baca False + tindakan
#       kelahiran tercatat, bukan keberhasilan palsu).
#   C — PERAMBAN ujung ke ujung (python venv lokal + Chromium
#       headless lokal): buka /formulir -> isi nama+email -> klik
#       kirim -> mendarat di /dasbor (cookie sesi persisten) ->
#       tangkapan layar bukti; jalan kedua membuktikan profil
#       persisten (langsung /dasbor tanpa isi ulang formulir);
#       tautan verifikasi dibuka peramban dan teks berhasil dibaca.
#
# Semua hanya 127.0.0.1. Folder rahasia diarahkan ke folder uji
# (VON_RAHASIA_TANGAN) supaya rahasia nyata tidak tersentuh.
# Bukti: uji/bukti-operator.json (+ tangkapan-peramban.png).
import json, os, stat, sys, tempfile

TI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UJI = os.path.join(TI, "uji")
sys.path.insert(0, os.path.join(TI, "modul"))
sys.path.insert(0, UJI)

RAHASIA_UJI = tempfile.mkdtemp(prefix="rahasia-uji-tangan-")
os.environ["VON_RAHASIA_TANGAN"] = RAHASIA_UJI

import server_uji  # noqa: E402
import rahasia, operator_http, operator_email  # noqa: E402


def main():
    bukti = {"uji": "operator-tangan-internet", "fase": {}}
    lolos_semua = True

    srv = server_uji.buat_server()
    dasar = f"http://127.0.0.1:{srv.server_address[1]}"

    # ---------- FASE A: email tiruan ujung ke ujung ----------
    fixture = {
        "pesan": [{
            "id": "tiruan-1",
            "dari": "Layanan Uji <no-reply@layanan-uji.local>",
            "subjek": "Verifikasi email Anda — Layanan Uji",
            "waktu": "2026-12-24T02:00:00+09:00",
            "cuplikan": "Klik tautan untuk verifikasi",
            "teks": ("Halo, verifikasi email Anda di sini: "
                     f"{dasar}/verifikasi?t={server_uji.TOKEN_SAH} "
                     "Tautan berlaku 24 jam."),
            "html": (f'<p><a href="{dasar}/verifikasi?'
                     f't={server_uji.TOKEN_SAH}">Verifikasi</a></p>'),
        }, {
            "id": "tiruan-2",
            "dari": "Layanan Uji <no-reply@layanan-uji.local>",
            "subjek": "Verifikasi email Anda — Layanan Uji",
            "waktu": "2026-12-24T02:01:00+09:00",
            "cuplikan": "tautan lama",
            "teks": f"Tautan lama: {dasar}/verifikasi?t=token-salah",
            "html": "",
        }]}
    jalur_fixture = os.path.join(RAHASIA_UJI, "fixture-email.json")
    with open(jalur_fixture, "w", encoding="utf-8") as f:
        json.dump(fixture, f, ensure_ascii=False)

    kotak = operator_email.KotakSurat("tiruan", jalur_fixture)
    hasil = operator_email.verifikasi_dari_email(
        kotak, "verifikasi", pola_tautan="/verifikasi",
        penanda_berhasil="verifikasi berhasil")
    negatif = operator_email.buka_tautan_verifikasi(
        f"{dasar}/verifikasi?t=token-salah", "verifikasi berhasil")
    fase_a = {
        "lolos": bool(hasil["berhasil"] and not negatif["berhasil"]),
        "email_terpilih": hasil["email_id"],
        "status_http": hasil["status_http"],
        "alasan": hasil["alasan"],
        "kasus_negatif": {"berhasil": negatif["berhasil"],
                          "alasan": negatif["alasan"]},
    }
    bukti["fase"]["A_email_tiruan"] = fase_a
    lolos_semua &= fase_a["lolos"]

    # ---------- FASE B: HTTP/API + sesi + kejujuran akses ----------
    sesi = operator_http.SesiHTTP("uji")
    nama_jalan, hasil_jalan, jejak = operator_http.pola_api_dulu(
        "buka-dasar-situs", [
            {"nama": "api-resmi",
             "tersedia": True,
             "jalankan": lambda: sesi.minta("GET", f"{dasar}/status")},
            {"nama": "antarmuka-web",
             "tersedia": True,
             "jalankan": lambda: "tidak-boleh-terpilih"},
        ])
    # Sesi cookie: POST formulir menetapkan cookie; sesi menyimpannya
    # ke berkas rahasia; sesi BARU memuatnya dan /dasbor terbuka.
    sesi.minta("POST", f"{dasar}/kirim",
               data={"nama": "Von Uji", "email": "von@uji.local"})
    berkas_cookie = sesi._berkas_cookie()
    izin = rahasia.izin_berkas(berkas_cookie)
    sesi2 = operator_http.SesiHTTP("uji")
    r_dasbor = sesi2.minta("GET", f"{dasar}/dasbor")
    akses = operator_email.status_akses()
    fase_b = {
        "lolos": bool(
            nama_jalan == "api-resmi"
            and hasil_jalan.status_code == 200
            and izin == 0o600
            and r_dasbor.status_code == 200
            and akses["siap_baca"] is False
            and akses["token_ada"] is False
            and akses["tindakan_kelahiran_tersisa"]),
        "jalan_terpilih": nama_jalan,
        "jejak_pola": jejak,
        "izin_berkas_cookie": oct(izin) if izin else None,
        "dasbor_dari_sesi_dimuat_ulang": r_dasbor.status_code,
        "status_akses_email": akses,
    }
    bukti["fase"]["B_http_api"] = fase_b
    lolos_semua &= fase_b["lolos"]

    # ---------- FASE C: peramban ujung ke ujung ----------
    fase_c = {"lolos": False}
    try:
        import operator_peramban
        sedia = operator_peramban.ketersediaan()
        jalur_png = os.path.join(UJI, "tangkapan-peramban.png")
        rencana = [
            {"aksi": "kunjungi", "url": f"{dasar}/formulir"},
            {"aksi": "isi", "pemilih": "#nama", "nilai": "Von Uji"},
            {"aksi": "isi", "pemilih": "#email",
             "nilai": "von@uji.local"},
            {"aksi": "klik", "pemilih": "#tombol-kirim"},
            {"aksi": "tunggu-teks", "teks": "Dasbor Layanan Uji"},
            {"aksi": "teks", "pemilih": "#sapaan"},
        ]
        with operator_peramban.SesiPeramban("uji") as s:
            hasil1 = s.jalankan_rencana(rencana, folder_bukti=UJI,
                                        nama_bukti="tangkapan-peramban.png")
            teks_dasbor = hasil1["jejak"][-1]["hasil"]["teks"]
        # Jalan kedua: profil persisten -> langsung ke /dasbor.
        with operator_peramban.SesiPeramban("uji") as s2:
            s2.kunjungi(f"{dasar}/dasbor")
            langsung = "Dasbor Layanan Uji" in s2.teks()
            s2.kunjungi(f"{dasar}/verifikasi?t={server_uji.TOKEN_SAH}")
            verif = "Verifikasi berhasil" in s2.teks()
        fase_c = {
            "lolos": bool(hasil1["langkah_selesai"] == 6
                          and "Selamat datang" in teks_dasbor
                          and langsung and verif
                          and os.path.exists(jalur_png)),
            "ketersediaan": sedia,
            "url_akhir": hasil1["url_akhir"],
            "teks_dasbor": teks_dasbor,
            "profil_persisten_langsung_dasbor": langsung,
            "verifikasi_lewat_peramban": verif,
            "bukti_tangkapan": jalur_png,
        }
    except Exception as ex:
        fase_c = {"lolos": False, "galat": f"{type(ex).__name__}: {ex}"}
    bukti["fase"]["C_peramban"] = fase_c
    lolos_semua &= fase_c["lolos"]

    bukti["lolos_semua"] = bool(lolos_semua)
    bukti["folder_rahasia_uji"] = RAHASIA_UJI
    with open(os.path.join(UJI, "bukti-operator.json"), "w",
              encoding="utf-8") as f:
        json.dump(bukti, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(bukti, ensure_ascii=False, indent=2))
    srv.shutdown()
    return 0 if lolos_semua else 1


if __name__ == "__main__":
    sys.exit(main())
