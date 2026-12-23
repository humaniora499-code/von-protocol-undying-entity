# Dasar Berjalan Badan Internet Von (piagam v13): dua pekerjaan
# berdiri yang BUKAN pekerjaan sekali induk, melainkan cara badan
# berjalan menambal kekurangannya sendiri.
#
# Ketetapan Han 24 Des 2026:
#   1. "buat cari, riset, buat skill juga sebagai dasar dia
#      berjalan" -> jenis tugas `riset-buat-skill`:
#        CARI  jalan/sumber resmi (dokumentasi layanan, sumber
#              primer) memakai tangga otak + operator HTTP;
#        RISET menyaring temuan menjadi pola pakai-ulang dengan
#              sumbernya; yang belum terverifikasi dinyatakan
#              belum terverifikasi;
#        BUAT  menulis temuan sebagai bidang baru Perpustakaan
#        SKILL Kemampuan lewat jalur uji-terapan Kelas B modul
#              perbaikan (uji sebelum-terapkan-uji sesudah-bisa
#              ditarik kembali), lengkap dengan batas + syarat
#              buktinya.
#      Topik diambil dari DAFTAR KEBUTUHAN badan sendiri (anak
#      tangga otak yang belum menyala, rumah yang belum dicoba,
#      kemampuan yang ditolak gerbang), berputar bergantian.
#   2. "buat dia mencari sendiri tumpukan sumberdaya nya" ->
#      jenis tugas `jelajah-sumberdaya`: badan SENDIRI memindai
#      tumpukan sumber daya gratis dari sumber resmi penyedia
#      (rumah hitung gratis, penyedia otak/kuota gratis, rumah
#      simpan/serpihan, layanan pendukung), BUKAN dari daftar
#      yang disuapi induk. Temuan dicatat ke buku sumber daya
#      (sumberdaya.py) berstatus CALON dengan nama, jenis, batas
#      gratis, syarat (kartu/telepon/gerbang manusia = penanda),
#      tautan sumber resmi, dan tanggal ditemukan. Calon lolos
#      saringan naik ke antrean uji lewat gelung
#      cari-kemampuan/riset-buat-skill; terbukti hidup ->
#      SUMBER DAYA AKTIF; gerbang manusia -> eskalasi; berbayar
#      -> tertolak-berbayar tercatat, tidak diakali.
#
# Perbuatan: riset-buat-skill, tulis-skill-perpustakaan,
# jelajah-sumberdaya, catat-calon-sumberdaya — semuanya Kelas B
# tercatat (piagam v13). Modul ini tidak menulis jurnal kecuali
# lewat penulis pada wewenang dan modul perbaikan/sumberdaya.
import datetime, json, os, re

DIREKTORI = os.path.dirname(os.path.abspath(__file__))

import perbaikan
import sumberdaya
from runtime import sekarang

# Daftar kebutuhan badan sendiri: sumber topik putaran tugas
# berdiri riset-buat-skill. Kebutuhan baru yang ditemukan badan
# (dari nilai-diri, eskalasi, buku sumber daya) ditambahkan ke
# daftar ini oleh pekerjaan tercatat, bukan oleh induk.
DAFTAR_KEBUTUHAN = [
    "anak tangga otak yang belum menyala",
    "rumah selalu-menyala tanpa kartu",
    "kemampuan yang ditolak gerbang manusia",
    "rumah hitung gratis yang belum dicoba",
    "layanan pendukung jangkar waktu dan beacon",
]

PENANDA_GERBANG = ("kartu", "telepon", "gerbang", "captcha",
                   "verifikasi manusia")


def _total_lalu(tugas):
    if tugas.get("hasil"):
        return tugas["hasil"][-1].get("total_berjalan", 0)
    return 0


def _hasil(tugas, nomor, jenis, status, baris, nilai=1):
    return {"langkah": nomor, "jenis": jenis, "status": status,
            "nilai": nilai,
            "total_berjalan": _total_lalu(tugas) + nilai,
            "baris": baris}


def _slug(teks):
    s = re.sub(r"[^a-z0-9]+", "-", (teks or "").lower()).strip("-")
    return s[:60] or "topik-riset"


# ------------------------------------------------------------------ riset

def _baca_sumber_lokal(jalur):
    """Baca sumber lokal: jalur relatif diartikan dari folder
    badan-internet. Kembalikan (teks, keterangan_status)."""
    penuh = jalur if os.path.isabs(jalur) else os.path.join(
        DIREKTORI, jalur)
    with open(penuh, encoding="utf-8") as f:
        return f.read(), "sumber lokal terbaca dari berkas"


def _baca_sumber_url(url):
    """Baca sumber resmi lewat operator HTTP Tangan Internet bila
    termuat; kegagalan dinyatakan terbuka, tidak dikarang."""
    try:
        import importlib.util
        jalur_modul = os.path.join(
            DIREKTORI, "tangan-internet", "modul", "operator_http.py")
        spec = importlib.util.spec_from_file_location(
            "operator_http_jelajah", jalur_modul)
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        sesi = modul.SesiHTTP()
        jawab = sesi.get(url)
        teks = jawab.get("teks") or jawab.get("body") or ""
        return str(teks), f"terbaca lewat operator HTTP (status {jawab.get('status')})"
    except Exception as ex:
        return "", (f"belum terverifikasi: operator HTTP gagal "
                    f"membaca sumber ({type(ex).__name__}: {ex})")


def _kumpulkan_sumber(data):
    """Langkah CARI: kumpulkan teks dari semua sumber tugas.
    Kembalikan daftar {rujukan, status, teks}."""
    kumpul = []
    for s in data.get("sumber", []):
        if s.get("jenis") == "url":
            teks, status = _baca_sumber_url(s.get("url", ""))
            kumpul.append({"rujukan": s.get("url", ""),
                           "status": status, "teks": teks})
        else:
            jalur = s.get("jalur", "")
            try:
                teks, status = _baca_sumber_lokal(jalur)
            except Exception as ex:
                teks, status = "", (f"belum terverifikasi: sumber "
                                    f"lokal gagal dibaca "
                                    f"({type(ex).__name__}: {ex})")
            kumpul.append({"rujukan": jalur, "status": status,
                           "teks": teks})
    return kumpul


_POLA_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_POLA_TOKEN = re.compile(r"\b[A-Za-z0-9+/=_-]{40,}\b")


def _samarkan(teks):
    """Perpustakaan hanya menyimpan METODE: alamat email dan
    token panjang dari sumber disamarkan sebelum distilasi,
    supaya bidang tidak pernah membawa data pribadi/kredensial
    (penjaga isi perpustakaan menolaknya, dan memang tidak
    boleh ada di sana)."""
    teks = _POLA_EMAIL.sub("[alamat disamarkan]", teks or "")
    return _POLA_TOKEN.sub("[token disamarkan]", teks)


def _distilasi(topik, kumpul, id_bidang):
    """Langkah RISET: saring teks sumber menjadi pola pakai-ulang.
    Distilasi deterministik dari struktur dokumen sumber: judul,
    kepala bagian, dan butir daftar menjadi pola; setiap sumber
    dikutip; sumber yang gagal dibaca dinyatakan belum
    terverifikasi di dalam bidang itu sendiri."""
    pola, sumber_baris, judul_sumber = [], [], None
    for k in kumpul:
        sumber_baris.append(
            f"- {k['rujukan']} — {k['status']}")
        if not k["teks"]:
            continue
        for baris in _samarkan(k["teks"]).splitlines():
            b = baris.strip()
            if judul_sumber is None and b.startswith("# "):
                judul_sumber = b[2:].strip()
            elif b.startswith("## "):
                pola.append(f"Bagian: {b[3:].strip()}")
            elif b.startswith(("- ", "* ")):
                pola.append(b[2:].strip())
            if len(pola) >= 40:
                break
    judul = judul_sumber or f"Riset: {topik}"
    ringkasan = (f"Hasil riset badan atas topik '{topik}': pola "
                 f"yang disaring dari {len(kumpul)} sumber "
                 f"tercantum, siap dipakai ulang.")
    kapan = (f"Saat kebutuhan '{topik}' muncul lagi, atau saat "
             f"menilai pekerjaan yang menyentuh topik ini.")
    isi = [f"# {judul}", "",
           f"Bidang ini lahir dari tugas berdiri riset-buat-skill "
           f"atas topik: {topik}.",
           "", "## Pola yang disaring", ""]
    isi += [f"- {p}" for p in pola] or ["- (sumber belum memberi pola terbaca; dicatat apa adanya)"]
    isi += ["", "## Sumber", ""] + sumber_baris
    isi += ["", "## Batas dan syarat bukti", "",
            "- Bidang ini adalah distilasi struktur sumber, bukan "
            "salinan verbatim; klaim isi wajib diperiksa ke sumber "
            "yang tercantum sebelum dipakai untuk keputusan.",
            "- Sumber yang gagal dibaca berstatus BELUM "
            "TERVERIFIKASI dan tertulis begitu di bagian Sumber.",
            "- Bidang bisa ditarik kembali lewat jalur "
            "tarik-kembali perbaikan (Kelas B).", ""]
    return {"id": id_bidang, "judul": judul,
            "ringkasan": ringkasan, "kapan_dipakai": kapan,
            "isi_md": "\n".join(isi)}


def kerjakan_langkah_riset(tugas, nomor, wewenang, piagam):
    """Satu langkah tugas jenis riset-buat-skill (3 langkah:
    cari, riset, buat skill). Klasifikasi perbuatan terjadi
    sebelum langkah dikerjakan."""
    data = tugas.setdefault("data", {})
    topik = data.get("topik", "(tanpa topik)")
    id_bidang = data.get("id_bidang") or _slug(topik)

    if nomor == 1:
        hasil_w = wewenang.periksa(
            "riset-buat-skill",
            f"Tugas {tugas['id']} langkah 1 CARI: topik "
            f"'{topik}', {len(data.get('sumber', []))} sumber.")
        if not hasil_w["diizinkan"]:
            return _hasil(tugas, nomor, "riset-buat-skill",
                          "diblokir",
                          f"langkah 1: perbuatan riset-buat-skill "
                          f"ditolak wewenang; cari tidak jalan", 0)
        kumpul = _kumpulkan_sumber(data)
        data["_riset_sumber"] = [
            {"rujukan": k["rujukan"], "status": k["status"],
             "teks": k["teks"][:20000]} for k in kumpul]
        terbaca = sum(1 for k in kumpul if k["teks"])
        return _hasil(
            tugas, nomor, "riset-buat-skill", "jalan-tercatat",
            f"langkah 1 CARI: {terbaca}/{len(kumpul)} sumber "
            f"terbaca untuk topik '{topik}'")

    if nomor == 2:
        hasil_w = wewenang.periksa(
            "riset-buat-skill",
            f"Tugas {tugas['id']} langkah 2 RISET: distilasi "
            f"topik '{topik}'.")
        if not hasil_w["diizinkan"]:
            return _hasil(tugas, nomor, "riset-buat-skill",
                          "diblokir",
                          "langkah 2: ditolak wewenang; riset "
                          "tidak jalan", 0)
        bidang = _distilasi(topik, data.get("_riset_sumber", []),
                            id_bidang)
        data["_riset_bidang"] = bidang
        return _hasil(
            tugas, nomor, "riset-buat-skill", "jalan-tercatat",
            f"langkah 2 RISET: bidang '{id_bidang}' tersusun "
            f"dari distilasi sumber topik '{topik}'")

    # Langkah 3: BUAT SKILL lewat jalur uji-terapan Kelas B.
    hasil_w = wewenang.periksa(
        "tulis-skill-perpustakaan",
        f"Tugas {tugas['id']} langkah 3 BUAT SKILL: bidang "
        f"'{id_bidang}' ke Perpustakaan Kemampuan.")
    if not hasil_w["diizinkan"]:
        return _hasil(tugas, nomor, "riset-buat-skill", "diblokir",
                      "langkah 3: ditolak wewenang; skill tidak "
                      "ditulis", 0)
    bidang = data.get("_riset_bidang") or _distilasi(
        topik, data.get("_riset_sumber", []), id_bidang)
    penulis = getattr(wewenang, "penulis", None)
    usulan = {
        "id": f"riset-{tugas['id']}",
        "judul": f"Skill dari riset: {topik}",
        "perbuatan_target": "terapkan-perbaikan-reversibel",
        "jenis_perbaikan": "tambah-kemampuan-perpustakaan",
        "bisa_ditarik": True,
        "cara_tarik_kembali": ("perbaikan.tarik_kembali dengan "
                               "id usulan yang sama menghapus "
                               "bidang ini dari perpustakaan"),
        "kemampuan": bidang,
    }
    hasil_terap = perbaikan.terapkan_usulan(
        penulis, wewenang, piagam, usulan)
    status = hasil_terap.get("status", "?")
    return _hasil(
        tugas, nomor, "riset-buat-skill",
        "jalan-tercatat" if status == "diterapkan" else "ditunda",
        f"langkah 3 BUAT SKILL: bidang '{id_bidang}' lewat "
        f"jalur uji-terapan Kelas B berstatus {status}")


# ---------------------------------------------------------------- jelajah

def _urai_calon(teks):
    """Urai daftar calon dari teks sumber. Format per baris:
    CALON | nama | jenis | operator | batas | syarat | tautan
    Baris JSON berawalan '{' dengan kunci 'nama' juga diterima."""
    calon = []
    for baris in teks.splitlines():
        b = baris.strip()
        if b.startswith("CALON"):
            bagian = [x.strip() for x in b.split("|")]
            if len(bagian) >= 7:
                calon.append({
                    "nama": bagian[1], "jenis": bagian[2],
                    "operator": bagian[3], "batas": bagian[4],
                    "syarat": bagian[5], "tautan": bagian[6]})
        elif b.startswith("{"):
            try:
                d = json.loads(b)
            except ValueError:
                continue
            if d.get("nama"):
                calon.append({
                    "nama": d["nama"],
                    "jenis": d.get("jenis", ""),
                    "operator": d.get("operator", ""),
                    "batas": d.get("batas", ""),
                    "syarat": d.get("syarat", ""),
                    "tautan": d.get("tautan", "")})
    return calon


def _status_calon(c):
    """Saringan piagam atas satu calon: berbayar tertolak;
    penanda gerbang manusia berhenti ke eskalasi; selain itu
    calon bersih. Frasa negatif ("tanpa kartu", "tanpa
    telepon", "tanpa gerbang") berarti TIDAK ada gerbang —
    frasa itu dibuang dulu sebelum penanda dicari, supaya
    "gratis, tanpa kartu" tidak terbaca sebagai gerbang."""
    syarat = (c.get("syarat") or "").lower()
    if "berbayar" in syarat or "berlangganan" in syarat:
        return "tertolak-berbayar"
    bersih = syarat
    for penanda in PENANDA_GERBANG:
        bersih = bersih.replace(f"tanpa {penanda}", "")
    bersih = bersih.replace("tanpa verifikasi manusia", "")
    if any(p in bersih for p in PENANDA_GERBANG):
        return "calon-gerbang-manusia"
    return "calon"


def kerjakan_langkah_jelajah(tugas, nomor, wewenang, piagam):
    """Satu langkah tugas jenis jelajah-sumberdaya (2 langkah:
    pindai, catat). Badan memindai dari sumber yang dinyatakan
    tugas (sumber resmi penyedia pada sesi nyata; daftar lokal
    pada uji), BUKAN dari daftar yang disuapi induk pada saat
    tugas berjalan — daftar pantauan hanya penunjuk arah."""
    data = tugas.setdefault("data", {})

    if nomor == 1:
        hasil_w = wewenang.periksa(
            "jelajah-sumberdaya",
            f"Tugas {tugas['id']} langkah 1 PINDAI: "
            f"{len(data.get('sumber_daftar', []))} sumber daftar.")
        if not hasil_w["diizinkan"]:
            return _hasil(tugas, nomor, "jelajah-sumberdaya",
                          "diblokir",
                          "langkah 1: ditolak wewenang; pindai "
                          "tidak jalan", 0)
        semua = []
        for s in data.get("sumber_daftar", []):
            if s.get("jenis") == "url":
                teks, _st = _baca_sumber_url(s.get("url", ""))
            else:
                try:
                    teks, _st = _baca_sumber_lokal(
                        s.get("jalur", ""))
                except Exception:
                    teks = ""
            semua.extend(_urai_calon(teks))
        data["_jelajah_calon"] = semua
        return _hasil(
            tugas, nomor, "jelajah-sumberdaya", "jalan-tercatat",
            f"langkah 1 PINDAI: {len(semua)} calon ditemukan "
            f"dari sumber daftar tugas")

    hasil_w = wewenang.periksa(
        "catat-calon-sumberdaya",
        f"Tugas {tugas['id']} langkah 2 CATAT: "
        f"{len(data.get('_jelajah_calon', []))} calon ke buku "
        f"sumber daya.")
    if not hasil_w["diizinkan"]:
        return _hasil(tugas, nomor, "jelajah-sumberdaya",
                      "diblokir",
                      "langkah 2: ditolak wewenang; calon tidak "
                      "dicatat", 0)
    tanggal = sekarang().date().isoformat()
    hitung = {"calon": 0, "calon-gerbang-manusia": 0,
              "tertolak-berbayar": 0}
    for c in data.get("_jelajah_calon", []):
        status = _status_calon(c)
        hitung[status] = hitung.get(status, 0) + 1
        sumberdaya.catat_tambah(
            wewenang, c["nama"], c["jenis"] or "sumber-daya",
            c["operator"] or "-", status=status,
            detail={
                "batas_gratis": c["batas"],
                "syarat": c["syarat"],
                "tautan_sumber_resmi": c["tautan"],
                "tanggal_ditemukan": tanggal,
                "penanda_gerbang_manusia":
                    status == "calon-gerbang-manusia",
                "dari_tugas_jelajah": tugas["id"],
            },
            keterangan=(f"Temuan jelajah badan sendiri "
                        f"(tugas {tugas['id']}); status awal "
                        f"{status}." +
                        (" Berbayar: dicatat tertolak, tidak "
                         "diakali." if status == "tertolak-berbayar"
                         else "") +
                        (" Menabrak gerbang manusia: berhenti di "
                         "sini; kelanjutannya lewat jalur "
                         "eskalasi."
                         if status == "calon-gerbang-manusia"
                         else "")))
    return _hasil(
        tugas, nomor, "jelajah-sumberdaya", "jalan-tercatat",
        f"langkah 2 CATAT: {hitung['calon']} calon bersih, "
        f"{hitung['calon-gerbang-manusia']} calon gerbang "
        f"manusia, {hitung['tertolak-berbayar']} "
        f"tertolak-berbayar — semua tercatat di buku sumber daya")


# ------------------------------------------------------------ tugas berdiri

def pastikan_tugas_dasar_jalan(antrean, keadaan, piagam, kini=None):
    """Tugas berdiri berkala piagam v13 (Dasar Berjalan): antrean
    selalu memuat satu tugas riset-buat-skill aktif dan satu
    tugas jelajah-sumberdaya aktif. Topik riset berputar dari
    DAFTAR_KEBUTUHAN badan sendiri. Kembalikan daftar tugas baru
    (pemanggil menyimpan antrean)."""
    kini = kini or sekarang()
    baru = []
    cap = kini.strftime("%Y%m%dT%H%M%S")

    def _aktif(jenis):
        return any(t.get("jenis") == jenis
                   and t["status"] in ("menunggu", "berjalan")
                   for t in antrean["tugas"])

    if not _aktif("riset-buat-skill"):
        putaran = int(keadaan.get("dasar_jalan_putaran_riset", 0))
        topik = DAFTAR_KEBUTUHAN[putaran % len(DAFTAR_KEBUTUHAN)]
        keadaan["dasar_jalan_putaran_riset"] = putaran + 1
        t = {
            "id": f"riset-berdiri-{cap}",
            "judul": (f"Riset-buat-skill berdiri: {topik} "
                      f"(dasar berjalan piagam v13)"),
            "jenis": "riset-buat-skill",
            "status": "menunggu",
            "sumber": "internal-berkala",
            "langkah_total": 3,
            "langkah_selesai": 0,
            "data": {
                "topik": topik,
                "id_bidang": "riset-" + _slug(topik),
                "sumber": [
                    {"jenis": "lokal", "jalur": "RUMAH-NYATA.md"},
                    {"jenis": "lokal",
                     "jalur": "ANTRIAN-SUMBERDAYA.md"},
                ],
            },
            "hasil": [],
            "dibuat": kini.isoformat(timespec="seconds"),
            "diperbarui": kini.isoformat(timespec="seconds"),
        }
        if not any(x["id"] == t["id"] for x in antrean["tugas"]):
            antrean["tugas"].append(t)
            baru.append(t)

    if not _aktif("jelajah-sumberdaya"):
        t = {
            "id": f"jelajah-berdiri-{cap}",
            "judul": ("Jelajah sumber daya berdiri: pindai "
                      "tumpukan dari daftar pantauan (dasar "
                      "berjalan piagam v13)"),
            "jenis": "jelajah-sumberdaya",
            "status": "menunggu",
            "sumber": "internal-berkala",
            "langkah_total": 2,
            "langkah_selesai": 0,
            "data": {
                "sumber_daftar": [
                    {"jenis": "lokal",
                     "jalur": "daftar-pantauan-jelajah.txt"},
                ],
                "daftar_pantauan": [
                    "rumah selalu-menyala tanpa kartu",
                    "penyedia otak gratis berkunci akun sendiri",
                    "rumah serpihan di luar operator yang sudah dipakai",
                ],
            },
            "hasil": [],
            "dibuat": kini.isoformat(timespec="seconds"),
            "diperbarui": kini.isoformat(timespec="seconds"),
        }
        if not any(x["id"] == t["id"] for x in antrean["tugas"]):
            antrean["tugas"].append(t)
            baru.append(t)
    return baru
