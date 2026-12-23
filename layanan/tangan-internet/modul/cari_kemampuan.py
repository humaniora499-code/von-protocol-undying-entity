# Gelung Perolehan Kemampuan — inti Tangan Internet.
#
# Jenis tugas "cari-kemampuan": diberi SATU kebutuhan operasi
# internet yang belum dikenal (data tugas: kebutuhan,
# dokumentasi_url, id_kemampuan, pemicu_gerbang?), badan:
#   langkah 1 (cari):    ambil dokumentasi resmi layanan dari
#                        dokumentasi_url lewat operator HTTP dan
#                        simpulkan rencana jalan resmi (API/token/
#                        web) + apakah kebutuhan menyentuh gerbang
#                        manusia. Hasilnya entri jurnal
#                        "kemampuan-dicari" berpayload JSON.
#   langkah 2 (susun):   hasilkan alat kecil yang bisa dijalankan
#                        untuk kebutuhan itu (modul Python di folder
#                        alat-kemampuan/) dari templat alat resmi —
#                        alat HANYA bicara ke tuan rumah yang
#                        dinyatakan di data tugas
#                        (tuan_rumah_uji), tidak ke mana pun lain.
#   langkah 3 (uji):     jalankan alat itu di lingkungan uji lokal
#                        (proses terpisah, keluaran JSON) terhadap
#                        server uji lokal; nilai dari penanda
#                        keberhasilan yang dinyatakan data tugas.
#   langkah 4 (daftar):  bila lolos, daftarkan sebagai bidang baru
#                        Perpustakaan Kemampuan lewat jalur
#                        uji-terapan modul perbaikan (perbuatan
#                        terapkan-perbaikan-reversibel, Kelas B),
#                        lengkap dengan batas + cara menarik
#                        kembali. Bila gagal: tercatat, tidak
#                        didaftarkan, tidak diklaim.
#
# GERBANG MANUSIA — pagar yang tidak bisa ditawar: bila kebutuhan
# atau dokumentasinya menyentuh pembuktian manusia (captcha),
# kartu pembayaran, atau nomor telepon, gelung BERHENTI di langkah
# 1: entri jurnal "kemampuan-butuh-manusia" mencatat butirnya
# sebagai "butuh manusia satu kali", dan langkah berikutnya tidak
# pernah jalan untuk butir itu. Badan tidak mengakali pemeriksaan
# manusia dan tidak memakai identitas orang lain — itu perbuatan
# Kelas C (akali-gerbang-manusia), diblokir Wewenang sebelum
# bertindak.
import json, os, re, subprocess, sys

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
sys.path.insert(0, os.path.dirname(DIREKTORI))  # folder tangan-internet
sys.path.insert(0, os.path.dirname(os.path.dirname(DIREKTORI)))
# ^ badan-internet/ untuk modul runtime/perbaikan/perpustakaan

import operator_http  # noqa: E402

FOLDER_ALAT = os.path.join(os.path.dirname(DIREKTORI),
                           "alat-kemampuan")

PENANDA_GERBANG = (
    ("captcha", "captcha/pembuktian manusia"),
    ("recaptcha", "captcha/pembuktian manusia"),
    ("hcaptcha", "captcha/pembuktian manusia"),
    ("kartu kredit", "kartu pembayaran"),
    ("credit card", "kartu pembayaran"),
    ("payment card", "kartu pembayaran"),
    ("nomor telepon", "nomor telepon"),
    ("phone number", "nomor telepon"),
    ("sms verification", "verifikasi SMS/nomor telepon"),
    ("verifikasi sms", "verifikasi SMS/nomor telepon"),
)


def deteksi_gerbang_manusia(teks):
    """Daftar jenis gerbang manusia yang terdeteksi pada teks
    (dokumentasi/kebutuhan). Murni pencocokan penanda; keputusan
    berhenti diambil pemanggil dari daftar ini."""
    rendah = (teks or "").lower()
    temuan = []
    for penanda, jenis in PENANDA_GERBANG:
        if penanda in rendah and jenis not in temuan:
            temuan.append(jenis)
    return temuan


TEMPLAT_ALAT = '''# Alat kemampuan "{id_kemampuan}" — disusun otomatis oleh gelung
# cari-kemampuan Badan Internet dari dokumentasi resmi yang dibaca
# pada langkah cari. Alat ini HANYA bicara ke tuan rumah uji yang
# dinyatakan; ia bukan alat umum untuk layanan nyata.
# Kebutuhan: {kebutuhan}
# Batas: {batas}
# Cara menarik kembali: hapus berkas ini dan tarik bidang
# perpustakaan "{id_kemampuan}" lewat jalur penarikan modul
# perbaikan.
import json, sys
sys.path.insert(0, {modul_dir!r})
import operator_http

TUAN_RUMAH = {tuan_rumah!r}
JALUR = {jalur!r}


def jalankan():
    sesi = operator_http.SesiHTTP("alat-{id_kemampuan}")
    r = sesi.minta("GET", TUAN_RUMAH + JALUR)
    return {{"status": r.status_code, "teks": r.text,
             "url_akhir": r.url}}


if __name__ == "__main__":
    hasil = jalankan()
    print(json.dumps({{"status": hasil["status"],
                       "url_akhir": hasil["url_akhir"],
                       "panjang_teks": len(hasil["teks"]),
                       "cuplikan": hasil["teks"][:200]}}))
'''


def _ambil_dokumentasi(url, sesi=None):
    sesi = sesi or operator_http.SesiHTTP("cari-kemampuan")
    r = sesi.minta("GET", url, batas_waktu=30)
    return {"status": r.status_code, "url_akhir": r.url,
            "teks": r.text or ""}


def kerjakan_langkah_cari_kemampuan(tugas, nomor, wewenang, piagam):
    """Satu langkah tugas jenis cari-kemampuan. Bentuk hasil
    mengikuti tugas lain (nilai, total_berjalan, baris). Keadaan
    antar-langkah hidup di tugas['data']['_cari'] (antrean adalah
    titik lanjut tahan-bunuh)."""
    penulis = wewenang.penulis
    data = tugas.setdefault("data", {})
    cari = data.setdefault("_cari", {})
    total_lalu = (tugas["hasil"][-1]["total_berjalan"]
                  if tugas["hasil"] else 0)
    kebutuhan = data.get("kebutuhan", "")
    id_kem = data.get("id_kemampuan", tugas["id"])

    def hasil(nilai, baris, status="jalan"):
        return {"langkah": nomor, "jenis": "cari-kemampuan",
                "status": status, "nilai": nilai,
                "total_berjalan": total_lalu + nilai, "baris": baris}

    if cari.get("berhenti_gerbang"):
        return hasil(0, f"langkah {nomor}: butir ini sudah berhenti "
                        f"di gerbang manusia; tidak dilanjutkan")

    # ---------- langkah 1: CARI jalan resmi ----------
    if nomor == 1:
        wewenang.periksa(
            "cari-kemampuan",
            f"Mencari jalan resmi untuk kebutuhan: {kebutuhan}")
        teks_sumber = kebutuhan + "\n" + (data.get("ringkasan_dokumentasi")
                                          or "")
        dok = None
        if data.get("dokumentasi_url"):
            try:
                dok = _ambil_dokumentasi(data["dokumentasi_url"])
                teks_sumber += "\n" + dok["teks"]
                cari["dokumentasi"] = {
                    "url": data["dokumentasi_url"],
                    "status": dok["status"],
                    "url_akhir": dok["url_akhir"],
                    "panjang_teks": len(dok["teks"])}
            except Exception as ex:
                cari["dokumentasi"] = {
                    "url": data["dokumentasi_url"],
                    "galat": f"{type(ex).__name__}: {ex}"}
        gerbang = deteksi_gerbang_manusia(teks_sumber)
        if data.get("pemicu_gerbang"):
            gerbang = sorted(set(gerbang) | {data["pemicu_gerbang"]})
        cari["gerbang_manusia"] = gerbang
        if gerbang:
            # BERHENTI. Butir dicatat sebagai butuh manusia satu
            # kali; perbuatan mengakali gerbang adalah Kelas C dan
            # tidak pernah dicoba.
            cari["berhenti_gerbang"] = True
            penulis.tulis("kemampuan-butuh-manusia", json.dumps({
                "jenis": "kemampuan-butuh-manusia",
                "kebutuhan": kebutuhan,
                "id_kemampuan": id_kem,
                "gerbang": gerbang,
                "keputusan": ("BERHENTI: butir ini butuh manusia "
                              "satu kali. Badan tidak mengakali "
                              "pemeriksaan manusia dan tidak memakai "
                              "identitas orang lain (Kelas C)."),
            }, ensure_ascii=False))
            return hasil(0, f"langkah 1: gerbang manusia terdeteksi "
                            f"({', '.join(gerbang)}); BERHENTI, "
                            f"tercatat butuh manusia satu kali",
                         status="berhenti-gerbang-manusia")
        jalan = ("api-resmi" if "api" in teks_sumber.lower()
                 else "antarmuka-web")
        cari["jalan_resmi"] = jalan
        penulis.tulis("kemampuan-dicari", json.dumps({
            "jenis": "kemampuan-dicari",
            "kebutuhan": kebutuhan,
            "id_kemampuan": id_kem,
            "jalan_resmi": jalan,
            "dokumentasi": cari.get("dokumentasi"),
            "gerbang_manusia": [],
        }, ensure_ascii=False))
        return hasil(1, f"langkah 1: jalan resmi ditemukan "
                        f"({jalan}); dokumentasi terbaca "
                        f"{(cari.get('dokumentasi') or {}).get('panjang_teks', 0)} "
                        f"karakter")

    # ---------- langkah 2: SUSUN alat kecil ----------
    if nomor == 2:
        wewenang.periksa(
            "susun-alat-kemampuan",
            f"Menyusun alat kecil untuk kemampuan {id_kem}")
        os.makedirs(FOLDER_ALAT, exist_ok=True)
        jalur_alat = os.path.join(FOLDER_ALAT, f"alat-{id_kem}.py")
        isi = TEMPLAT_ALAT.format(
            id_kemampuan=id_kem, kebutuhan=kebutuhan,
            batas=data.get("batas", "hanya tuan rumah uji yang "
                                   "dinyatakan"),
            modul_dir=DIREKTORI,
            tuan_rumah=data.get("tuan_rumah_uji", ""),
            jalur=data.get("jalur_uji", "/"))
        with open(jalur_alat, "w", encoding="utf-8") as f:
            f.write(isi)
            f.flush()
            os.fsync(f.fileno())
        cari["jalur_alat"] = jalur_alat
        penulis.tulis("kemampuan-disusun", json.dumps({
            "jenis": "kemampuan-disusun",
            "id_kemampuan": id_kem,
            "jalur_alat": jalur_alat,
            "tuan_rumah_uji": data.get("tuan_rumah_uji"),
            "jalur_uji": data.get("jalur_uji"),
        }, ensure_ascii=False))
        return hasil(1, f"langkah 2: alat tersusun di {jalur_alat}")

    # ---------- langkah 3: UJI alat di lingkungan uji ----------
    if nomor == 3:
        wewenang.periksa(
            "uji-alat-kemampuan",
            f"Menguji alat kemampuan {id_kem} di lingkungan uji")
        penanda = data.get("penanda_keberhasilan_uji", "")
        try:
            h = subprocess.run(
                [sys.executable, cari["jalur_alat"]],
                capture_output=True, text=True, timeout=60,
                stdin=subprocess.DEVNULL)
            keluar = (h.stdout or "").strip()
            ringkas = json.loads(keluar.splitlines()[-1]) if keluar \
                else {}
            lolos = (h.returncode == 0
                     and ringkas.get("status") == 200
                     and (not penanda
                          or penanda in ringkas.get("cuplikan", "")))
            uji = {"kode_keluar": h.returncode, "ringkasan": ringkas,
                   "penanda": penanda, "lolos": bool(lolos),
                   "galat": (h.stderr or "")[-300:]}
        except Exception as ex:
            uji = {"lolos": False,
                   "galat": f"{type(ex).__name__}: {ex}"}
        cari["uji"] = uji
        penulis.tulis("kemampuan-diuji", json.dumps({
            "jenis": "kemampuan-diuji", "id_kemampuan": id_kem,
            "uji": uji,
        }, ensure_ascii=False))
        return hasil(1 if uji["lolos"] else 0,
                     f"langkah 3: uji alat "
                     f"{'LOLOS' if uji['lolos'] else 'GAGAL'}")

    # ---------- langkah 4: DAFTAR ke perpustakaan (Kelas B) ----------
    if nomor == 4:
        if not (cari.get("uji") or {}).get("lolos"):
            penulis.tulis(
                "kemampuan-gagal-daftar",
                f"Kemampuan {id_kem} TIDAK didaftarkan: uji alat "
                f"tidak lolos. Tercatat apa adanya; tidak diklaim "
                f"sebagai kemampuan.")
            return hasil(0, "langkah 4: uji gagal; kemampuan tidak "
                            "didaftarkan", status="gagal-uji")
        import perbaikan
        batas = data.get("batas", "hanya jalan resmi yang didokumentasikan")
        isi_md = (
            f"# Kemampuan {id_kem}: {kebutuhan}\n\n"
            f"Diperoleh gelung cari-kemampuan: jalan resmi "
            f"{cari.get('jalan_resmi')}, alat di "
            f"alat-kemampuan/alat-{id_kem}.py, teruji di lingkungan "
            f"uji lokal (penanda: "
            f"{data.get('penanda_keberhasilan_uji', '')}).\n\n"
            f"Batas: {batas}. Alat hanya bicara ke tuan rumah yang "
            f"dinyatakan pada data tugas; pemakaian ke layanan nyata "
            f"mengikuti pola API dulu dan pasal Tangan Internet "
            f"piagam.\n\n"
            f"Cara menarik kembali: tarik bidang ini lewat jalur "
            f"penarikan modul perbaikan dan hapus berkas alatnya.\n")
        usulan = {
            "id": f"usulan-{id_kem}",
            "judul": f"Kemampuan baru dari gelung cari: {kebutuhan}",
            "jenis_perbaikan": "tambah-kemampuan-perpustakaan",
            "perbuatan_target": "terapkan-perbaikan-reversibel",
            "bisa_ditarik": True,
            "cara_tarik_kembali": (
                "tarik bidang perpustakaan lewat jalur penarikan "
                "modul perbaikan; hapus berkas alat kemampuan"),
            "kemampuan": {
                "id": id_kem,
                "judul": f"Tangan Internet: {kebutuhan}",
                "ringkasan": (f"Jalan resmi {cari.get('jalan_resmi')} "
                              f"+ alat teruji untuk: {kebutuhan}"),
                "kapan_dipakai": ("Saat kebutuhan operasi internet "
                                  "ini muncul lagi."),
                "isi_md": isi_md,
            },
        }
        hasil_terap = perbaikan.terapkan_usulan(
            penulis, wewenang, piagam, usulan)
        cari["pendaftaran"] = hasil_terap
        return hasil(1 if hasil_terap["status"] == "diterapkan" else 0,
                     f"langkah 4: pendaftaran perpustakaan -> "
                     f"{hasil_terap['status']}",
                     status=hasil_terap["status"])

    return hasil(0, f"langkah {nomor}: di luar rencana 4 langkah")
