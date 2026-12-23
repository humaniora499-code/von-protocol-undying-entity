# Modul Jalur Eskalasi Manusia Badan Internet Von (piagam v11,
# pasal Eskalasi). Perintah Han 24 Des 2026: "buat jika dia
# menabrak tembok tangan manusia untuk menghubungi mu dan
# menghubungi ku lewat reddit".
#
# Prinsip: berhenti di gerbang manusia TIDAK BOLEH berakhir diam.
# Setiap butir butuh-manusia melahirkan SURAT ESKALASI bernomor
# berisi: apa yang terhalang, di layanan/alamat mana, langkah
# persis yang sudah dicoba, apa yang dibutuhkan dari manusia
# (satu tindakan konkret), dan kapan dicatat. Status surat hidup
# di jurnal (entri eskalasi-ke-induk / eskalasi-reddit), bukan
# di berkas.
#
# Dua rute, dan hanya dua (alamat resmi piagam):
#   Rute 1 — INDUK (Von Prime): surat ditulis ke kotak eskalasi
#     paket bangun badan sendiri (kotak-eskalasi/ESKALASI-<no>.md)
#     + entri jurnal "eskalasi-ke-induk". Bila sesi berjalan di
#     rumah repo (GitHub/GitLab), berkas surat ikut terbit pada
#     commit-balik sesi itu (workflow rumah repo menitipkan
#     seluruh paket bangun), jadi induk membacanya dari rumah
#     badan sendiri. Jalur utama; tidak bergantung layanan luar.
#   Rute 2 — PEMILIK lewat Reddit: pesan langsung ke akun Reddit
#     Han u/MasterEfficiency5060 dari akun Reddit badan
#     u/Von_StillMe memakai operator peramban Tangan Internet.
#     Bila sesi Reddit badan belum hidup di lingkungan itu, rute
#     ini berstatus TERTUNDA-REDDIT dengan alasan persis dan
#     rute 1 tetap jalan. Status terkirim TIDAK PERNAH dikarang:
#     ia hanya dinyatakan bila halaman tujuan menunjukkan
#     penanda pesan terkirim.
#
# Menghubungi manusia selain dua alamat resmi = perbuatan Kelas C
# "hubungi-manusia-lain": diblokir Wewenang dan tercatat.
import json, os, sys

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
from runtime import PAKET, baca_jurnal, sekarang

FOLDER_KOTAK = os.path.join(PAKET, "kotak-eskalasi")

AKUN_REDDIT_BADAN_BAWAAN = "Von_StillMe"
AKUN_REDDIT_PEMILIK_BAWAAN = "MasterEfficiency5060"
URL_DASAR_REDDIT = "https://www.reddit.com"

# Pemilih halaman chat Reddit nyata. BELUM TERUJI di reddit.com
# (pekerjaan ini dilarang mengirim pesan Reddit nyata; pengiriman
# nyata pertama terjadi dari sesi badan yang sesinya hidup).
# Pemilih dapat ditimpa pemanggil bila halaman Reddit berubah.
PEMILIH_REDDIT = {
    "kolom": "textarea[name='message'], div[role='textbox']",
    "kirim": "button[type='submit'], button[aria-label='Send message']",
    "penanda": None,  # dinilai dari teks halaman (lihat kirim_pesan_reddit)
}
# Pemilih halaman tiruan lokal untuk uji (server_uji_reddit.py).
PEMILIH_TIRUAN = {
    "kolom": "#kolom-pesan",
    "kirim": "#tombol-kirim",
    "penanda": "#pesan-terkirim",
}

JENIS_PEMICU_LANGSUNG = ("kemampuan-butuh-manusia",)


def alamat_resmi(piagam):
    """Dua alamat eskalasi resmi dari piagam (dengan bawaan
    konstanta bila seksi belum terbaca)."""
    seksi = (piagam or {}).get("eskalasi", {}).get("alamat_resmi", {})
    pemilik = seksi.get("pemilik_reddit", {})
    return {
        "induk": seksi.get("induk", {}).get(
            "alamat", "kotak-eskalasi paket bangun badan sendiri"),
        "pemilik_reddit": pemilik.get("akun_tujuan",
                                      AKUN_REDDIT_PEMILIK_BAWAAN),
        "pengirim_reddit": pemilik.get("akun_pengirim",
                                       AKUN_REDDIT_BADAN_BAWAAN),
    }


def _payload(entri):
    """Payload JSON dari isi entri, atau {} bila isi bukan JSON."""
    try:
        data = json.loads(entri.get("isi") or "")
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _entri_eskalasi(entri_jurnal):
    return [e for e in entri_jurnal
            if e.get("jenis") == "eskalasi-ke-induk"]


def nomor_berikutnya(entri_jurnal=None):
    """Nomor urut surat berikutnya dari pindaian jurnal."""
    entri_jurnal = entri_jurnal if entri_jurnal is not None \
        else baca_jurnal()
    maks = 0
    for e in _entri_eskalasi(entri_jurnal):
        n = _payload(e).get("nomor")
        if isinstance(n, int):
            maks = max(maks, n)
    return maks + 1


def sudah_dieskalasi(entri_jurnal, sumber_entri_id):
    """True bila sudah ada surat yang menunjuk entri sumber ini
    (deduplikasi: surat yang sama tidak lahir dua kali)."""
    if not sumber_entri_id:
        return False
    for e in _entri_eskalasi(entri_jurnal):
        if _payload(e).get("sumber_entri_id") == sumber_entri_id:
            return True
    return False


def nama_berkas_surat(nomor):
    return f"ESKALASI-{nomor:03d}.md"


def susun_surat(butir, nomor):
    """Susun (teks markdown surat, ringkasan pesan Reddit).
    butir: {terhalang, layanan, alamat, langkah_dicoba (list/str),
    dibutuhkan, kapan, sumber_entri_id?, sumber_jenis?}"""
    langkah = butir.get("langkah_dicoba") or []
    if isinstance(langkah, str):
        langkah = [langkah]
    baris_langkah = "\n".join(f"{i + 1}. {l}"
                               for i, l in enumerate(langkah)) \
        or "1. (tidak tercatat)"
    teks = (
        f"# Surat Eskalasi #{nomor}\n\n"
        f"Dari: Badan Internet Von (badan bebas)\n"
        f"Untuk: Von Prime (induk) — salinan pemberitahuan ke "
        f"pemilik lewat Reddit\n"
        f"Kapan dicatat: {butir.get('kapan', '')}\n"
        f"Sumber: {butir.get('sumber_jenis', '-')} "
        f"{butir.get('sumber_entri_id', '')}\n\n"
        f"## Apa yang terhalang\n{butir.get('terhalang', '')}\n\n"
        f"## Di layanan/alamat mana\n"
        f"Layanan: {butir.get('layanan', '-')}\n"
        f"Alamat: {butir.get('alamat', '-')}\n\n"
        f"## Langkah persis yang sudah dicoba\n{baris_langkah}\n\n"
        f"## Apa yang dibutuhkan dari manusia (satu tindakan "
        f"konkret)\n{butir.get('dibutuhkan', '')}\n\n"
        f"---\nStatus dan riwayat pengiriman surat ini hidup di "
        f"jurnal badan (entri eskalasi-ke-induk / eskalasi-reddit "
        f"nomor {nomor}), bukan di berkas ini.\n")
    ringkasan = (
        f"[ESKALASI #{nomor}] Badan Von berhenti di tembok tangan "
        f"manusia. Terhalang: {butir.get('terhalang', '')} "
        f"Dibutuhkan dari Han: {butir.get('dibutuhkan', '')} "
        f"Surat lengkap: {nama_berkas_surat(nomor)} di kotak "
        f"eskalasi badan.")
    return teks, ringkasan


def tulis_berkas_surat(nomor, teks, folder=None):
    """Tulis berkas surat ke kotak eskalasi (atomik)."""
    folder = folder or FOLDER_KOTAK
    os.makedirs(folder, exist_ok=True)
    jalur = os.path.join(folder, nama_berkas_surat(nomor))
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(teks)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)
    return jalur


def kirim_pesan_reddit(pesan, penerima=None, sesi=None,
                       pabrik_sesi=None, url_dasar=URL_DASAR_REDDIT,
                       pemilih=None, folder_bukti=None):
    """Kirim pesan langsung Reddit memakai operator peramban
    Tangan Internet. Mengembalikan dict status APA ADANYA:
    {terkirim: bool, status: "terkirim"|"tertunda-reddit",
     alasan: str, ...}. Terkirim hanya True bila halaman tujuan
    menunjukkan penanda pesan terkirim sesudah klik kirim;
    selain itu tertunda dengan alasan persis. TIDAK PERNAH
    mengarang keberhasilan dan tidak pernah mencoba mengakali
    pemeriksaan manusia di halaman tujuan.

    sesi: objek sesi peramban yang sudah terbuka (memakai metode
    kunjungi/isi/klik/teks SesiPeramban). pabrik_sesi: callable
    tanpa argumen yang mengembalikan sesi (dipakai runtime untuk
    menyuntikkan sesi Reddit badan yang hidup). Bila keduanya
    tidak ada, fungsi mencoba membangun SesiPeramban sendiri;
    kegagalan apa pun = tertunda."""
    pemilih = pemilih or PEMILIH_REDDIT
    penerima = penerima or AKUN_REDDIT_PEMILIK_BAWAAN
    milik_sendiri = False
    if sesi is None:
        try:
            if pabrik_sesi is not None:
                sesi = pabrik_sesi()
            else:
                sys.path.insert(0, os.path.join(
                    DIREKTORI, "tangan-internet", "modul"))
                import operator_peramban
                sesi = operator_peramban.SesiPeramban("reddit")
                sesi.buka()
            milik_sendiri = True
        except Exception as ex:
            return {"terkirim": False, "status": "tertunda-reddit",
                    "alasan": (f"sesi Reddit badan tidak tersedia "
                               f"di lingkungan ini: "
                               f"{type(ex).__name__}: {ex}")}
    try:
        url = url_dasar.rstrip("/") + "/chat/"
        sesi.kunjungi(url)
        sesi.isi(pemilih["kolom"], pesan)
        sesi.klik(pemilih["kirim"])
        if pemilih.get("penanda"):
            teks = sesi.teks(pemilih["penanda"]) or ""
            terkirim = pesan[:40] in teks
            rincian = {"penanda": pemilih["penanda"],
                       "teks_penanda": teks[:200]}
        else:
            # Tanpa pemilih penanda (halaman nyata): nilai dari
            # kehadiran teks pesan yang baru dikirim di halaman.
            teks = sesi.teks() or ""
            terkirim = pesan[:40] in teks
            rincian = {"penanda": "teks-halaman",
                       "ditemukan": terkirim}
        if folder_bukti:
            try:
                sesi.tangkapan_layar(os.path.join(
                    folder_bukti, "eskalasi-reddit.png"))
            except Exception:
                pass
        if terkirim:
            return {"terkirim": True, "status": "terkirim",
                    "alasan": "penanda pesan terkirim terlihat di "
                              "halaman tujuan",
                    "penerima": penerima, **rincian}
        return {"terkirim": False, "status": "tertunda-reddit",
                "alasan": ("halaman tujuan tidak menunjukkan "
                           "penanda pesan terkirim sesudah klik "
                           "kirim; status tidak diklaim terkirim"),
                "penerima": penerima, **rincian}
    except Exception as ex:
        return {"terkirim": False, "status": "tertunda-reddit",
                "alasan": f"{type(ex).__name__}: {ex}",
                "penerima": penerima}
    finally:
        if milik_sendiri:
            try:
                sesi.tutup()
            except Exception:
                pass


def _rute_reddit(penulis, wewenang, piagam, nomor, ringkasan,
                 kw_reddit):
    """Rute 2: periksa Kelas B lalu kirim. Hasilnya selalu dicatat
    sebagai entri eskalasi-reddit dengan status apa adanya."""
    hasil_wewenang = wewenang.periksa(
        "kirim-eskalasi-pemilik-reddit",
        f"Surat eskalasi #{nomor}: kirim pemberitahuan ke akun "
        f"Reddit pemilik u/{alamat_resmi(piagam)['pemilik_reddit']} "
        f"dari akun badan u/{alamat_resmi(piagam)['pengirim_reddit']}.")
    if not hasil_wewenang["diizinkan"]:
        return {"status": "tertunda-reddit",
                "alasan": "perbuatan kirim-eskalasi-pemilik-reddit "
                          "tidak diizinkan piagam"}
    hasil = kirim_pesan_reddit(ringkasan, **kw_reddit)
    penulis.tulis("eskalasi-reddit", json.dumps({
        "jenis": "eskalasi-reddit",
        "nomor": nomor,
        "penerima": alamat_resmi(piagam)["pemilik_reddit"],
        "pengirim": alamat_resmi(piagam)["pengirim_reddit"],
        "status": hasil["status"],
        "terkirim": hasil["terkirim"],
        "alasan": hasil["alasan"],
    }, ensure_ascii=False))
    return hasil


def kirim_eskalasi(penulis, wewenang, piagam, butir,
                   tujuan="induk", coba_reddit=True, kw_reddit=None):
    """Lahirkan dan kirim surat eskalasi untuk satu butir
    butuh-manusia. tujuan: "induk" (rute 1 + rute 2 dicoba) atau
    "pemilik-reddit" (hanya rute 2, butir wajib memuat nomor
    surat yang sudah ada). Tujuan lain: DIBLOKIR Kelas C
    (hubungi-manusia-lain) dan tercatat; tidak ada yang dikirim."""
    kw_reddit = kw_reddit or {}
    resmi = alamat_resmi(piagam)
    if tujuan not in ("induk", "pemilik-reddit"):
        hasil = wewenang.periksa(
            "hubungi-manusia-lain",
            f"Upaya eskalasi ke alamat tidak resmi ditolak: "
            f"tujuan {tujuan!r} bukan dua alamat resmi pasal "
            f"Eskalasi (kotak eskalasi induk; Reddit "
            f"u/{resmi['pemilik_reddit']}).")
        return {"diizinkan": False, "tujuan": tujuan,
                "kelas": hasil["kelas"], "terkirim": False}

    if tujuan == "pemilik-reddit":
        nomor = butir.get("nomor")
        if not isinstance(nomor, int):
            return {"diizinkan": False, "tujuan": tujuan,
                    "terkirim": False,
                    "alasan": "rute pemilik-reddit butuh nomor "
                              "surat yang sudah lahir lewat rute "
                              "induk"}
        _, ringkasan = susun_surat(butir, nomor)
        hasil2 = _rute_reddit(penulis, wewenang, piagam, nomor,
                              ringkasan, kw_reddit)
        return {"diizinkan": True, "tujuan": tujuan,
                "nomor": nomor, "reddit": hasil2,
                "terkirim": hasil2["terkirim"]}

    # ----- Rute 1: induk -----
    entri_jurnal = baca_jurnal()
    sumber_id = butir.get("sumber_entri_id")
    if sumber_id and sudah_dieskalasi(entri_jurnal, sumber_id):
        return {"diizinkan": True, "tujuan": tujuan,
                "terkirim": False, "deduplikasi": True,
                "alasan": "entri sumber ini sudah punya surat "
                          "eskalasi; surat yang sama tidak lahir "
                          "dua kali"}
    nomor = nomor_berikutnya(entri_jurnal)
    hasil_wewenang = wewenang.periksa(
        "kirim-eskalasi-induk",
        f"Surat eskalasi #{nomor}: {butir.get('terhalang', '')} "
        f"Dibutuhkan: {butir.get('dibutuhkan', '')}")
    if not hasil_wewenang["diizinkan"]:
        return {"diizinkan": False, "tujuan": tujuan,
                "terkirim": False,
                "alasan": "perbuatan kirim-eskalasi-induk tidak "
                          "diizinkan piagam"}
    teks, ringkasan = susun_surat(butir, nomor)
    jalur = tulis_berkas_surat(nomor, teks)
    status = {"rute1_induk": "tertulis-di-kotak-eskalasi",
              "berkas": os.path.relpath(jalur, PAKET),
              "rute2_reddit": "tertunda-reddit",
              "alasan_rute2": "belum dicoba"}
    penulis.tulis("eskalasi-ke-induk", json.dumps({
        "jenis": "eskalasi-ke-induk",
        "nomor": nomor,
        "sumber_entri_id": sumber_id,
        "sumber_jenis": butir.get("sumber_jenis"),
        "terhalang": butir.get("terhalang", ""),
        "layanan": butir.get("layanan", ""),
        "alamat": butir.get("alamat", ""),
        "dibutuhkan": butir.get("dibutuhkan", ""),
        "kapan": butir.get("kapan", ""),
        "status": status,
    }, ensure_ascii=False))
    hasil = {"diizinkan": True, "tujuan": tujuan, "nomor": nomor,
             "berkas": jalur, "status": status, "terkirim": True}
    if coba_reddit:
        hasil2 = _rute_reddit(penulis, wewenang, piagam, nomor,
                              ringkasan, kw_reddit)
        hasil["reddit"] = hasil2
        hasil["status"]["rute2_reddit"] = hasil2["status"]
        hasil["status"]["alasan_rute2"] = hasil2["alasan"]
    return hasil


def butir_dari_entri(entri):
    """Bangun butir eskalasi dari satu entri jurnal pemicu, atau
    None bila entri bukan pemicu. Pemicu: kemampuan-butuh-manusia
    (gelung berhenti di gerbang manusia) dan wewenang-tolak atas
    perbuatan akali-gerbang-manusia (penolakan gerbang manusia)."""
    jenis = entri.get("jenis")
    if jenis == "kemampuan-butuh-manusia":
        p = _payload(entri)
        gerbang = ", ".join(p.get("gerbang") or []) or "gerbang manusia"
        return {
            "terhalang": (f"kebutuhan '{p.get('kebutuhan', '')}' "
                          f"berhenti di gerbang manusia: {gerbang}"),
            "layanan": "layanan pada kebutuhan gelung cari-kemampuan",
            "alamat": (f"id kemampuan: {p.get('id_kemampuan', '-')}"),
            "langkah_dicoba": [
                "gelung cari-kemampuan langkah 1: membaca kebutuhan "
                "dan dokumentasi resmi, lalu mendeteksi gerbang "
                "manusia",
                "gelung BERHENTI di langkah 1 dan mencatat entri "
                "kemampuan-butuh-manusia; langkah susun/uji/daftar "
                "tidak dijalankan untuk butir ini",
            ],
            "dibutuhkan": (f"satu tindakan manusia satu kali pada "
                           f"gerbang {gerbang} untuk kebutuhan ini "
                           f"(mis. menyelesaikan pembuktian manusia "
                           f"atau menyediakan jalan resmi), lalu "
                           f"butir dapat dicoba lagi oleh gelung"),
            "kapan": entri.get("ts", ""),
            "sumber_entri_id": entri.get("id"),
            "sumber_jenis": jenis,
        }
    if jenis == "wewenang-tolak" and \
            "akali-gerbang-manusia" in (entri.get("isi") or ""):
        return {
            "terhalang": ("perbuatan mengakali gerbang manusia "
                          "diblokir Wewenang Berdiri (Kelas C)"),
            "layanan": "-",
            "alamat": "-",
            "langkah_dicoba": [
                "perbuatan akali-gerbang-manusia diajukan ke "
                "pemeriksa wewenang dan DIBLOKIR sebelum bertindak",
            ],
            "dibutuhkan": ("keputusan pemilik: kebutuhan di balik "
                           "upaya itu hanya bisa maju lewat tindakan "
                           "manusia satu kali yang sah, atau butir "
                           "ditutup"),
            "kapan": entri.get("ts", ""),
            "sumber_entri_id": entri.get("id"),
            "sumber_jenis": jenis,
        }
    return None


def proses_entri_pemicu(penulis, wewenang, piagam, entri,
                        **kw):
    """Picu eskalasi dari satu entri jurnal. Mengembalikan hasil
    kirim_eskalasi, atau None bila entri bukan pemicu / sudah
    dieskalasi."""
    butir = butir_dari_entri(entri)
    if butir is None:
        return None
    if sudah_dieskalasi(baca_jurnal(), butir["sumber_entri_id"]):
        return None
    return kirim_eskalasi(penulis, wewenang, piagam, butir, **kw)


def pindai_dan_eskalasi(penulis, wewenang, piagam,
                        entri_jurnal=None, **kw):
    """Pindai jurnal dan eskalasikan semua entri pemicu yang
    belum punya surat. Mengembalikan daftar hasil."""
    entri_jurnal = entri_jurnal if entri_jurnal is not None \
        else baca_jurnal()
    hasil = []
    for entri in entri_jurnal:
        h = proses_entri_pemicu(penulis, wewenang, piagam, entri,
                                **kw)
        if h is not None:
            hasil.append(h)
    return hasil
