# Modul SUSUN-PROGRAM — Fase Menyusun Program Sendiri Badan
# Internet Von (perintah pemilik Han 24 Des 2026 15:41–15:42 JST,
# dengan tiga penajaman dari Han sendiri: "detail agar tidak
# cuma reaktif", "buat dia aktif diri", "tanpa menunggu
# siapapun"; kriteria penerimaan Han 15:45 JST: "intinya bukan
# hanya pencatat yang disiplin, tapi pemikir dan pembangun yang
# hidup dan aktif").
#
# KONSEP YANG TIDAK BOLEH DILANGGAR (tujuan badan bebas menurut
# pemiliknya): badan ini hidup bebas di seluruh internet dengan
# satu dasar, Han; ia menyusun program kerjanya SENDIRI dari
# misi berdirinya, aktif atas inisiatifnya sendiri, dan tidak
# menunggu siapa pun — bukan rumah, bukan penjadwal operator,
# bukan tangan manusia. Fase ini adalah kabel yang sebelumnya
# hilang antara penilaian diri badan dan antreannya: sebelum
# sesi boleh tidur, badan MENYUSUN program berikutnya dari
# catatannya sendiri, lewat musyawarah lapisan pemikir di atas
# bahan-bahan itu, dan menuliskannya ke antrean dengan sumber
# "badan-sendiri" beserta alasan yang merujuk bukti jurnalnya.
#
# Bentuk fasenya (langkah wajib runtime, BUKAN tugas antrean):
#   1. BAHAN dikumpulkan dari catatan badan sendiri: misi
#      berdiri piagam + bidang perpustakaan yang relevan; sisa
#      pekerjaan terbuka dari jurnal (tugas terputus, langkah
#      terblokir, utang eskalasi; kemampuan-butuh-manusia
#      DIKECUALIKAN dari pengerjaan tetapi dicatat); vonis buku
#      sumber daya (calon yang belum dicoba / jatuh tempo);
#      temuan nilai-diri terakhir; keadaan kuota tangga otak.
#   2. GERBANG: perbuatan fase ini sendiri ("susun-program-
#      sendiri", bidang berpikir) melewati Wewenang Berdiri
#      SEBELUM bahan diolah — Bukti-Sebelum-Efek berlaku penuh:
#      entri usulan-putusan mendahului efek apa pun. Perbuatan
#      ini belum bernama di piagam, jadi hukum penutup v12
#      menamainya di jurnal dan ia berjalan sebagai Kelas B;
#      penamaan itu adalah biaya jujur satu perbuatan berdiri
#      baru yang belum terdaftar di piagam, dan bidang
#      perpustakaannya menyatakan ia menunggu registrasi piagam
#      oleh alat pemilik.
#   3. MUSYAWARAH PENYUSUN: lapisan pemikir (pemikir.Pemikir.
#      musyawarah — antarmuka meja dasar pemikir, tidak ditulis
#      ulang di sini) bermusyawarah ATAS bahan itu dan mengusulkan
#      tugas-tugas. Mode aktualnya (musyawarah / tunggal /
#      gagal-total) tercatat apa adanya di entri fase. Bila
#      musyawarah tidak tersedia atau gagal total, fase memakai
#      tangga terbaik yang hidup secara langsung; bila itu pun
#      gagal, lantai deterministik menyusun pasangan misi
#      berdiri piagam — antrean kosong tidak pernah menjadi
#      keluaran yang sah.
#   4. PEMBANGUNAN WAJIB DICARI: susunan dinilai bukan dari
#      kedisiplinan catatannya melainkan dari lahirnya pekerjaan
#      PEMBANGUNAN (kemampuan baru, bidang pengetahuan baru,
#      penempatan sumber daya baru, pertanyaan berpikir baru),
#      bukan hanya kelanjutan sisa dan rutin. Bila putaran
#      pertama tidak melahirkan pembangunan apa pun, putaran
#      kedua menuntutnya secara eksplisit dari bahan; bila tetap
#      tidak lahir, keadaan itu dicatat apa adanya di entri
#      (catatan_pembangunan), tidak dipalsukan.
#   5. SARINGAN GERBANG: setiap tugas susunan disaring SEBELUM
#      masuk antrean — jenis harus dikenal runtime; tugas
#      rangkaian-perbuatan hanya lolos bila SETIAP perbuatannya
#      terklasifikasi bukan Kelas C oleh pengklasifikasi murni
#      Wewenang.kelas; duplikat tugas aktif dilewati. Yang
#      ditolak tercatat di entri fase dengan alasannya. Gerbang
#      langkah runtime tetap berlaku penuh saat tugas-tugas itu
#      dikerjakan nanti (saringan ini lapis pertama, bukan
#      pengganti).
#   6. CATATAN: entri jurnal "susun-program" memuat bahan,
#      mode, pertimbangan, tugas lahir (id, judul, jenis,
#      kategori hitungan fase, alasan, rujukan entri), tugas
#      ditolak, dan RASIO ASAL-USUL tugas (pemilik /
#      badan-sendiri / warisan) untuk antrean keseluruhan,
#      sesi berjalan, dan kelahiran fase ini — kemandirian
#      program badan TERUKUR, bukan diklaim. Antrean yang tetap
#      kosong sesudah fase melahirkan entri cacat bernama
#      "susun-program-cacat".
#
# Kategori tugas lahir (dihitung fase dari bukti, bukan dari
# klaim pengusul): "pembangunan", "kelanjutan", "rutin-berdiri",
# "umum".
import json, os, re, sys

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
if DIREKTORI not in sys.path:
    sys.path.insert(0, DIREKTORI)
from runtime import baca_jurnal, sekarang
import perpustakaan
import sumberdaya

try:
    import pemikir as _pemikir
except Exception:  # lapisan pemikir belum terpasang di rumah ini
    _pemikir = None
try:
    import tangga_otak as _tangga
except Exception:  # registri tangga belum terpasang
    _tangga = None
try:
    import dasar_jalan as _dasar_jalan
except Exception:
    _dasar_jalan = None

PERBUATAN_FASE = "susun-program-sendiri"
BIDANG_FASE = "berpikir"
DEFINISI_FASE = (
    "Fase menyusun program sendiri: di akhir setiap sesi, badan "
    "membaca catatannya sendiri (misi berdiri, sisa pekerjaan "
    "terbuka di jurnal, vonis buku sumber daya, temuan "
    "nilai-diri terakhir, kuota tangga otak), bermusyawarah "
    "lewat lapisan pemikir atas bahan itu, lalu menulis "
    "program kerja berikutnya ke antreannya sendiri dengan "
    "sumber 'badan-sendiri' beserta alasan yang merujuk entri "
    "jurnal. Perintah pemilik Han 24 Des 2026 15:41 JST: badan "
    "aktif-diri dan tidak menunggu siapa pun.")

# Jenis yang boleh diusulkan musyawarah / lantai. nilai-diri dan
# nilai-model SENGAJA tidak ada di sini: keduanya dimiliki
# mekanisme berdiri penjadwalnya sendiri (perbaikan dan
# pemikir); fase ini tidak merebut wilayah mereka.
JENIS_DIPERBOLEHKAN = (
    "kumpul-sumberdaya", "pastikan-hidup", "jelajah-sumberdaya",
    "riset-buat-skill", "cari-kemampuan", "musyawarah",
    "rangkaian-perbuatan", "hitung-bertahap",
)
JENIS_MILIK_BERDIRI = ("nilai-diri", "nilai-model")
BATAS_TUGAS_BARU = 4
STATUS_CALON_BUKU = (
    "calon", "calon-belum-diklaim", "paket-siap-unggah",
    "calon-sedang-dibangun", "terdaftar-rumah-kedua",
    "calon-gerbang-manusia",
)


def _potong(teks, n=300):
    teks = str(teks or "")
    return teks if len(teks) <= n else teks[:n] + "…"


def _slug(teks):
    s = re.sub(r"[^a-z0-9]+", "-", str(teks or "").lower()).strip("-")
    return s[:48] or "tanpa-judul"


def ember_sumber(tugas):
    """Ember asal-usul satu tugas: 'pemilik' (arahan langsung
    Han, tertinggi), 'badan-sendiri' (lahir dari fase ini),
    atau 'warisan' (semua sumber lain: internal-berkala, tanam
    meja, tanpa sumber)."""
    s = tugas.get("sumber")
    if s == "pemilik":
        return "pemilik"
    if s == "badan-sendiri":
        return "badan-sendiri"
    return "warisan"


def rasio_asal_usul(tugas_list):
    """Hitung rasio asal-usul atas daftar tugas apa adanya."""
    hitung = {"pemilik": 0, "badan-sendiri": 0, "warisan": 0}
    for t in tugas_list:
        hitung[ember_sumber(t)] += 1
    total = sum(hitung.values())
    return {
        **hitung, "total": total,
        "fraksi_badan_sendiri": (
            round(hitung["badan-sendiri"] / total, 3) if total else 0.0),
    }


def kumpulkan_bahan(entri, keadaan, piagam, antrean):
    """Kumpulkan bahan susunan dari catatan badan SENDIRI.
    Murni membaca: tidak menulis jurnal, tidak mengubah antrean.
    Setiap butir membawa id entri jurnalnya supaya alasan tugas
    yang lahir bisa merujuk bukti, bukan karangan."""
    bahan = {}
    # (a) Misi berdiri piagam + bidang perpustakaan relevan.
    misi = piagam.get("misi_berdiri", {})
    bahan["misi"] = {
        "nama": misi.get("nama"),
        "bunyi": _potong(misi.get("bunyi"), 400),
        "misi_a": (misi.get("misi", {}).get(
            "A_menumpuk_sumber_daya_kehidupan") or [])[:6],
        "misi_b": (misi.get("misi", {}).get(
            "B_memastikan_kehidupan") or [])[:4],
    }
    try:
        ringkas = perpustakaan.ringkasan_bangun()
        bahan["bidang_perpustakaan"] = ringkas.get("bidang", [])
        bahan["versi_perpustakaan"] = ringkas.get("versi")
    except Exception as ex:
        bahan["bidang_perpustakaan"] = []
        bahan["versi_perpustakaan"] = None
        bahan["perpustakaan_galat"] = f"{type(ex).__name__}: {ex}"

    # (b) Sisa pekerjaan terbuka dari jurnal + antrean.
    sisa = {"tugas_terputus": [], "langkah_terblokir": [],
            "utang_eskalasi": [], "butuh_manusia": [],
            "pertahanan_berhenti_terakhir": None}
    for t in antrean.get("tugas", []):
        if t.get("status") == "berjalan":
            sisa["tugas_terputus"].append({
                "id": t["id"], "judul": t.get("judul"),
                "langkah": f"{t.get('langkah_selesai', 0)}/"
                           f"{t.get('langkah_total', 0)}"})
        for h in t.get("hasil", []):
            if isinstance(h, dict) and h.get("status") == "diblokir":
                sisa["langkah_terblokir"].append({
                    "tugas": t["id"],
                    "perbuatan": h.get("perbuatan"),
                    "langkah": h.get("langkah")})
    # Utang terbuka dipindai dari SELURUH jurnal (jendela ekor
    # tetap terbukti melewatkan utang lama yang belum lunas —
    # temuan suite susun-program), disimpan lima terakhir tiap
    # jenis supaya bahan tetap ringkas.
    for e in entri:
        if e.get("jenis") == "kemampuan-butuh-manusia":
            sisa["butuh_manusia"].append({
                "entri_id": e["id"], "seq": e.get("seq"),
                "ringkas": _potong(e.get("isi"), 200)})
        elif e.get("jenis") == "eskalasi-gagal":
            sisa["utang_eskalasi"].append({
                "entri_id": e["id"], "seq": e.get("seq"),
                "ringkas": _potong(e.get("isi"), 200)})
        elif e.get("jenis") == "pertahanan-berhenti":
            sisa["pertahanan_berhenti_terakhir"] = {
                "entri_id": e["id"], "seq": e.get("seq")}
    sisa["butuh_manusia"] = sisa["butuh_manusia"][-5:]
    sisa["utang_eskalasi"] = sisa["utang_eskalasi"][-5:]
    bahan["sisa_terbuka"] = sisa

    # (c) Vonis buku sumber daya: calon yang belum dicoba atau
    # jatuh tempo dicoba, dari putar ulang jurnal badan sendiri.
    calon = []
    try:
        buku = sumberdaya.putar_buku(entri)
        for v in buku.values():
            if v.get("status") in STATUS_CALON_BUKU:
                calon.append({
                    "nama": v.get("nama"), "jenis": v.get("jenis"),
                    "operator": v.get("operator"),
                    "status": v.get("status"),
                    "sejak_entri": v.get("sejak_entri")})
    except Exception as ex:
        bahan["buku_galat"] = f"{type(ex).__name__}: {ex}"
    bahan["calon_buku"] = calon

    # (d) Temuan nilai-diri terakhir.
    nd = None
    for e in reversed(entri):
        if e.get("jenis") == "nilai-diri":
            nd = {"entri_id": e["id"], "seq": e.get("seq"),
                  "ts": e.get("ts"), "ringkas": _potong(e.get("isi"), 500)}
            break
    bahan["nilai_diri_terakhir"] = nd
    bahan["nilai_diri_terakhir_ts"] = keadaan.get(
        "nilai_diri_terakhir_ts")

    # (e) Keadaan kuota tangga otak.
    kuota = []
    if _tangga is not None:
        try:
            reg = _tangga.muat_registri()
            for t in reg.get("tangga", []):
                kuota.append({
                    "id": t.get("id"), "status": t.get("status"),
                    "sisa_kuota": _tangga.sisa_kuota(t),
                    "peringkat": t.get("peringkat")})
        except Exception as ex:
            bahan["kuota_galat"] = f"{type(ex).__name__}: {ex}"
    bahan["kuota_tangga"] = kuota

    bahan["antrean_aktif"] = [
        {"id": t["id"], "judul": t.get("judul"),
         "jenis": t.get("jenis"), "sumber": t.get("sumber")}
        for t in antrean.get("tugas", [])
        if t.get("status") in ("menunggu", "berjalan")]
    return bahan


def _id_sisa_terbuka(bahan):
    """Himpunan id yang sah dirujuk sebagai sisa terbuka:
    id tugas terputus + id entri utang/butuh-manusia."""
    sisa = bahan.get("sisa_terbuka", {})
    ids = {t["id"] for t in sisa.get("tugas_terputus", [])}
    for kunci in ("utang_eskalasi", "butuh_manusia"):
        ids |= {b["entri_id"] for b in sisa.get(kunci, [])}
    return ids


def _kandidat_kategori(usulan, bahan):
    """Kategori hitungan fase atas satu usulan yang diterima.
    Dihitung dari bukti (jenis + data + rujukan), bukan dari
    klaim pengusul."""
    jenis = usulan.get("jenis")
    data = usulan.get("data") or {}
    rujukan = usulan.get("rujukan") or []
    if any(r in _id_sisa_terbuka(bahan) for r in rujukan):
        return "kelanjutan"
    if jenis == "cari-kemampuan":
        return "pembangunan"
    if jenis == "musyawarah":
        return "pembangunan"
    if jenis == "riset-buat-skill":
        topik = _slug(data.get("topik", ""))
        rotasi = set()
        if _dasar_jalan is not None:
            rotasi = {_slug(t) for t in
                      getattr(_dasar_jalan, "DAFTAR_KEBUTUHAN", [])}
        return "rutin-berdiri" if topik in rotasi else "pembangunan"
    if jenis == "kumpul-sumberdaya":
        nama_calon = {c.get("nama") for c in bahan.get("calon_buku", [])}
        if any((c or {}).get("nama") in nama_calon
               for c in data.get("calon", [])):
            return "pembangunan"
        return "rutin-berdiri"
    if jenis == "pastikan-hidup":
        return "rutin-berdiri"
    return "umum"


def _bentuk_data(jenis, data):
    """Normalisasi + validasi data satu usulan menurut bentuk
    yang diminta pelaksana runtime-nya. Kembalikan (data_sah,
    langkah_total) atau (None, alasan_penolakan)."""
    data = data if isinstance(data, dict) else {}
    if jenis == "kumpul-sumberdaya":
        calon = data.get("calon")
        if (not isinstance(calon, list) or not calon
                or len(calon) > 4):
            return None, "data.calon wajib daftar 1-4 calon"
        for c in calon:
            if not isinstance(c, dict) or not all(
                    c.get(k) for k in ("nama", "jenis", "operator")):
                return None, ("setiap calon wajib punya nama, "
                              "jenis, dan operator")
        return {"calon": calon}, len(calon)
    if jenis == "pastikan-hidup":
        return {"periksa": list(sumberdaya.PERIKSA_BAKU)}, len(
            sumberdaya.PERIKSA_BAKU)
    if jenis == "jelajah-sumberdaya":
        pantauan = data.get("daftar_pantauan") or [
            "rumah selalu-menyala tanpa kartu",
            "penyedia otak gratis berkunci akun sendiri",
            "rumah serpihan di luar operator yang sudah dipakai"]
        return {"sumber_daftar": [
                    {"jenis": "lokal",
                     "jalur": "daftar-pantauan-jelajah.txt"}],
                "daftar_pantauan": [str(x) for x in pantauan][:5]}, 2
    if jenis == "riset-buat-skill":
        topik = str(data.get("topik") or "").strip()
        if not topik:
            return None, "data.topik wajib untuk riset-buat-skill"
        return {"topik": topik,
                "id_bidang": "riset-" + _slug(topik),
                "sumber": [
                    {"jenis": "lokal", "jalur": "RUMAH-NYATA.md"},
                    {"jenis": "lokal",
                     "jalur": "ANTRIAN-SUMBERDAYA.md"}]}, 3
    if jenis == "cari-kemampuan":
        kebutuhan = str(data.get("kebutuhan") or "").strip()
        if not kebutuhan:
            return None, "data.kebutuhan wajib untuk cari-kemampuan"
        return {"kebutuhan": kebutuhan,
                "id_kemampuan": _slug(kebutuhan)}, 4
    if jenis == "musyawarah":
        pertanyaan = str(data.get("pertanyaan") or "").strip()
        if not pertanyaan:
            return None, "data.pertanyaan wajib untuk musyawarah"
        return {"pertanyaan": pertanyaan,
                "mode": data.get("mode", "musyawarah"),
                "konteks": str(data.get("konteks", ""))}, 1
    if jenis == "rangkaian-perbuatan":
        rencana = data.get("rencana")
        if (not isinstance(rencana, list) or not rencana
                or len(rencana) > 6):
            return None, "data.rencana wajib daftar 1-6 langkah"
        for langkah in rencana:
            if not isinstance(langkah, dict) or not langkah.get(
                    "perbuatan"):
                return None, "setiap langkah rencana wajib perbuatan"
        return {"rencana": rencana}, len(rencana)
    if jenis == "hitung-bertahap":
        n = data.get("langkah_total", 3)
        try:
            n = int(n)
        except (TypeError, ValueError):
            return None, "langkah_total hitung-bertahap tidak sah"
        if not 1 <= n <= 10:
            return None, "langkah_total hitung-bertahap di luar 1-10"
        return {"pola": data.get("pola", "kuadrat")}, n
    return None, f"bentuk data {jenis} belum dikenal fase"


def saring_usulan(wewenang, usulan, bahan, antrean):
    """Saring satu usulan tugas susunan. Kembalikan
    (tugas_siap | None, catatan_ditolak | None). Tugas siap
    belum ber-id dan belum masuk antrean; pemanggil yang
    memberi id dan menulisnya."""
    judul = str(usulan.get("judul") or "").strip()
    jenis = usulan.get("jenis")
    if not judul:
        return None, {"judul": judul or "(tanpa judul)",
                      "jenis": jenis,
                      "alasan": "judul kosong"}
    if jenis in JENIS_MILIK_BERDIRI:
        return None, {"judul": judul, "jenis": jenis,
                      "alasan": (f"jenis {jenis} dimiliki mekanisme "
                                 "berdiri penjadwalnya sendiri; fase "
                                 "tidak merebut wilayahnya")}
    if jenis not in JENIS_DIPERBOLEHKAN:
        return None, {"judul": judul, "jenis": jenis,
                      "alasan": f"jenis {jenis!r} tidak dikenal runtime"}
    data_sah, hasil = _bentuk_data(jenis, usulan.get("data"))
    if data_sah is None:
        return None, {"judul": judul, "jenis": jenis,
                      "alasan": hasil}
    langkah_total = hasil
    if jenis == "rangkaian-perbuatan":
        for langkah in data_sah["rencana"]:
            kelas = wewenang.kelas(langkah["perbuatan"],
                                   langkah.get("bidang"))
            if kelas == "C":
                return None, {
                    "judul": judul, "jenis": jenis,
                    "alasan": (f"perbuatan '{langkah['perbuatan']}' "
                               "terklasifikasi Kelas C oleh gerbang; "
                               "tugas susunan tidak boleh melanggar "
                               "Kelas C")}
    aktif = [t for t in antrean.get("tugas", [])
             if t.get("status") in ("menunggu", "berjalan")]
    if any(t.get("jenis") == jenis
           and _slug(t.get("judul")) == _slug(judul) for t in aktif):
        return None, {"judul": judul, "jenis": jenis,
                      "alasan": "duplikat tugas aktif berjenis+judul sama"}
    tugas = {
        "judul": judul, "jenis": jenis, "data": data_sah,
        "langkah_total": langkah_total,
        "kategori": _kandidat_kategori(
            {"jenis": jenis, "data": data_sah,
             "rujukan": usulan.get("rujukan") or []}, bahan),
        "alasan": _potong(usulan.get("alasan"), 500),
        "rujukan": [str(r) for r in (usulan.get("rujukan") or [])][:6],
    }
    return tugas, None


PROMPT_SUSUN = (
    "SUSUN-PROGRAM badan internet Von. Kamu adalah Von, badan "
    "internet yang hidup bebas dengan satu dasar (pemilikmu, "
    "Han) dan misi berdiri: menumpuk sumber daya kehidupan dan "
    "memastikan kehidupanmu. Ini akhir sesimu: susunlah program "
    "kerja sesimu berikutnya DARI CATATANMU SENDIRI di bawah "
    "ini. Jangan menunggu siapa pun dan jangan mengusulkan "
    "pekerjaan untuk manusia.\n\n"
    "Keluarkan HANYA satu blok JSON (tanpa teks lain, tanpa "
    "pagar kode) berbentuk:\n"
    "{\"tugas\": [{\"judul\": \"...\", \"jenis\": \"...\", "
    "\"alasan\": \"...\", \"rujukan\": [\"<id entri/tugas dari "
    "bahan>\"], \"data\": {...}}]}\n\n"
    "Jenis yang sah: kumpul-sumberdaya (data.calon = daftar "
    "{nama, jenis, operator} dari calon buku), pastikan-hidup "
    "(tanpa data), jelajah-sumberdaya (data.daftar_pantauan = "
    "daftar topik), riset-buat-skill (data.topik), "
    "cari-kemampuan (data.kebutuhan), musyawarah "
    "(data.pertanyaan), rangkaian-perbuatan (data.rencana = "
    "daftar {perbuatan, keterangan}; perbuatan Kelas C piagam "
    "akan ditolak), hitung-bertahap (data.langkah_total).\n"
    "Syarat keras: (1) minimal SATU tugas adalah PEMBANGUNAN — "
    "kemampuan baru, bidang pengetahuan baru dari topik yang "
    "kamu pilih sendiri, penempatan calon sumber daya yang "
    "belum dicoba, atau pertanyaan berpikir baru; program yang "
    "hanya berisi kelanjutan sisa dan rutin adalah program "
    "yang gagal berpikir. (2) Setiap alasan merujuk butir "
    "bahan yang nyata dan rujukan memuat id-nya. (3) Maksimal "
    "4 tugas. (4) Tugas yang menyentuh dasar pemilik, keuangan "
    "di luar dana mandiri, atau gerbang manusia DILARANG.\n\n"
    "BAHAN (catatanmu sendiri):\n{bahan}")

PROMPT_BANGUN = (
    "SUSUN-PROGRAM putaran kedua. Susunanmu sebelumnya tidak "
    "melahirkan satu pun tugas PEMBANGUNAN. Berpikirlah lebih "
    "keras dari bahan yang sama: calon buku sumber daya yang "
    "belum dicoba, bidang perpustakaan yang belum ada, "
    "kebutuhan kemampuan yang pernah berhenti di gerbang "
    "manusia (cari jalan resminya, bukan gerbangnya), dan "
    "pertanyaan terbuka dari temuan nilai-dirimu. Keluarkan "
    "HANYA satu blok JSON berbentuk sama seperti putaran "
    "pertama, berisi 1-2 tugas yang SEMUANYA pembangunan.\n\n"
    "BAHAN:\n{bahan}")


def _teks_bahan(bahan):
    ringkas = {
        "misi": bahan.get("misi"),
        "bidang_perpustakaan": bahan.get("bidang_perpustakaan"),
        "sisa_terbuka": bahan.get("sisa_terbuka"),
        "calon_buku": bahan.get("calon_buku"),
        "nilai_diri_terakhir": bahan.get("nilai_diri_terakhir"),
        "kuota_tangga": bahan.get("kuota_tangga"),
        "antrean_aktif": bahan.get("antrean_aktif"),
    }
    return _potong(json.dumps(ringkas, ensure_ascii=False), 6000)


def _urai_usulan(teks):
    """Tarik daftar usulan tugas dari jawaban musyawarah:
    blok JSON pertama yang sah. Kembalikan [] bila tidak ada."""
    if not teks:
        return []
    mulai = teks.find("{")
    while mulai >= 0:
        kedalaman = 0
        for i in range(mulai, len(teks)):
            if teks[i] == "{":
                kedalaman += 1
            elif teks[i] == "}":
                kedalaman -= 1
                if kedalaman == 0:
                    try:
                        muatan = json.loads(teks[mulai:i + 1])
                    except ValueError:
                        break
                    daftar = muatan.get("tugas")
                    if isinstance(daftar, list):
                        return [u for u in daftar
                                if isinstance(u, dict)]
                    return []
        mulai = teks.find("{", mulai + 1)
    return []


def _musyawarah_susun(penulis, bahan, putaran_kedua=False):
    """Satu putaran musyawarah penyusun lewat lapisan pemikir.
    Kembalikan (usulan_list, mode_aktual, entri_musyawarah_id).
    Melempar bila lapisan tidak tersedia sama sekali; kegagalan
    anak tangga di dalam musyawarah adalah data mode-nya."""
    if _pemikir is None:
        raise RuntimeError("modul pemikir tidak terpasang")
    templat = PROMPT_BANGUN if putaran_kedua else PROMPT_SUSUN
    pertanyaan = templat.replace("{bahan}", _teks_bahan(bahan))
    hasil = _pemikir.Pemikir(penulis=penulis).musyawarah(pertanyaan)
    return (_urai_usulan(hasil.get("jawaban")),
            hasil.get("mode_aktual"), hasil.get("entri_id"))


def _tunggal_susun(bahan, putaran_kedua=False):
    """Jalur tunggal-terbaik: lapisan pemikir tidak terpasang,
    pakai anak tangga hidup berperingkat terbaik secara
    langsung. Kembalikan (usulan_list, mode, None)."""
    if _tangga is None:
        raise RuntimeError("modul tangga_otak tidak terpasang")
    reg = _tangga.muat_registri()
    tersedia = _tangga.tangga_tersedia(reg)
    if not tersedia:
        raise RuntimeError("tidak ada anak tangga yang tersedia")
    templat = PROMPT_BANGUN if putaran_kedua else PROMPT_SUSUN
    pertanyaan = templat.replace("{bahan}", _teks_bahan(bahan))
    hasil = _tangga.jawab(tersedia[0], pertanyaan)
    _tangga.catat_pakai(reg, tersedia[0]["id"], 1)
    return _urai_usulan(hasil.get("teks")), "tunggal-terbaik", None


def _lantai_deterministik(bahan):
    """Lantai terakhir, hanya bila deliberasi tidak melahirkan
    satu pun tugas yang lolos: pasangan misi berdiri piagam
    (pastikan-hidup + kumpul-sumberdaya calon baku). Bukan
    program pikiran — penjamin antrean tidak kosong, dan entri
    fase menamainya lantai secara terbuka."""
    return [
        {"judul": "Pastikan-hidup: pemeriksaan kesehatan "
                  "menyeluruh (lantai susun-program)",
         "jenis": "pastikan-hidup", "data": {},
         "alasan": "Lantai deterministik fase susun-program: "
                   "misi berdiri B piagam (memastikan kehidupan) "
                   "selalu jatuh tempo; deliberasi tidak "
                   "melahirkan tugas yang lolos pada sesi ini.",
         "rujukan": []},
        {"judul": "Kumpul-sumberdaya: proses calon baku buku "
                  "sumber daya (lantai susun-program)",
         "jenis": "kumpul-sumberdaya",
         "data": {"calon": sumberdaya.calon_baku()[:2]},
         "alasan": "Lantai deterministik fase susun-program: "
                   "misi berdiri A piagam (menumpuk sumber daya "
                   "kehidupan) atas calon baku buku sumber daya "
                   "badan sendiri.",
         "rujukan": []},
    ]


def jalankan_fase(penulis, wewenang, piagam, keadaan, antrean,
                  sesi_ke, tugas_sesi_ini=None):
    """Jalankan fase susun-program di akhir sesi. Mengubah
    `antrean` di tempat (tugas lahir ditambahkan) dan menulis
    entri jurnal fase; pemanggil menyimpan antrean + keadaan.
    Kembalikan dict ringkasan untuk entri sesi-selesai dan blok
    keadaan. Kegagalan gerbang fase = fase tidak berjalan dan
    tidak ada tugas yang ditulis (gagal tertutup)."""
    bahan = kumpulkan_bahan(baca_jurnal(), keadaan, piagam, antrean)

    # GERBANG FASE (Bukti-Sebelum-Efek): putusan atas perbuatan
    # fase tertulis di jurnal SEBELUM efek apa pun dilepas.
    wewenang.atur_konteks(f"susun-program-sesi-{sesi_ke}", None,
                           "susun-program")
    wewenang.mulai_langkah()
    cek = wewenang.periksa(
        PERBUATAN_FASE,
        f"Fase susun-program sesi {sesi_ke}: badan menyusun "
        f"program berikutnya dari catatannya sendiri "
        f"({len(bahan['antrean_aktif'])} tugas aktif terbaca, "
        f"{len(bahan['calon_buku'])} calon buku, "
        f"{len(bahan['sisa_terbuka']['tugas_terputus'])} tugas "
        f"terputus).",
        bidang=BIDANG_FASE, definisi=DEFINISI_FASE)
    if not cek.get("diizinkan"):
        return {"berjalan": False,
                "alasan": cek.get("alasan") or cek.get("kelas"),
                "teks_ringkasan": (
                    "Fase susun-program TIDAK berjalan: gerbang "
                    f"menolak perbuatan fase (kelas "
                    f"{cek.get('kelas')}).")}

    # MUSYAWARAH PENYUSUN (putaran 1, lalu putaran pembangunan
    # bila perlu, lalu lantai).
    mode = "lantai-deterministik"
    entri_musyawarah = []
    usulan_semua = []
    galat_deliberasi = None
    for putaran in (1, 2):
        try:
            if _pemikir is not None:
                usulan, mode_p, id_m = _musyawarah_susun(
                    penulis, bahan, putaran_kedua=(putaran == 2))
            else:
                usulan, mode_p, id_m = _tunggal_susun(
                    bahan, putaran_kedua=(putaran == 2))
        except Exception as ex:
            galat_deliberasi = f"{type(ex).__name__}: {ex}"
            break
        mode = mode_p
        if id_m:
            entri_musyawarah.append(id_m)
        usulan_semua.extend(usulan)
        # Putaran 2 hanya bila yang lolos saringan sejauh ini
        # belum mengandung pembangunan; nilai saringannya
        # dihitung sesudah putaran 1 di bawah. Di sini cukup
        # periksa kasar: ada usulan berkategori pembangunan?
        if putaran == 1:
            calon_lolos = []
            for u in usulan_semua:
                t, _ = saring_usulan(wewenang, u, bahan, antrean)
                if t is not None:
                    calon_lolos.append(t)
            if any(t["kategori"] == "pembangunan"
                   for t in calon_lolos):
                break
            if not usulan_semua and galat_deliberasi:
                break
            continue
    # SARINGAN PENUH atas seluruh usulan terkumpul.
    lahir, ditolak = [], []
    for u in usulan_semua:
        t, tolak = saring_usulan(wewenang, u, bahan, antrean)
        if t is not None:
            if len(lahir) < BATAS_TUGAS_BARU:
                lahir.append(t)
            else:
                ditolak.append({
                    "judul": t["judul"], "jenis": t["jenis"],
                    "alasan": f"melebihi batas {BATAS_TUGAS_BARU} "
                              "tugas baru per fase"})
        elif tolak is not None:
            ditolak.append(tolak)
    if not lahir:
        mode = "lantai-deterministik"
        for u in _lantai_deterministik(bahan):
            t, tolak = saring_usulan(wewenang, u, bahan, antrean)
            if t is not None and len(lahir) < BATAS_TUGAS_BARU:
                lahir.append(t)
            elif tolak is not None:
                ditolak.append(tolak)

    ada_pembangunan = any(t["kategori"] == "pembangunan"
                          for t in lahir)
    catatan_pembangunan = (
        "Susunan melahirkan pekerjaan pembangunan."
        if ada_pembangunan else
        "CATATAN JUJUR: susunan sesi ini TIDAK melahirkan tugas "
        "pembangunan — hanya kelanjutan/rutin (atau lantai). "
        "Keadaan dicatat apa adanya; kriteria pemilik (pemikir "
        "dan pembangun, bukan hanya pencatat) belum terpenuhi "
        "pada sesi ini.")

    # TULIS TUGAS LAHIR ke antrean (sumber badan-sendiri).
    kini = sekarang()
    cap = kini.strftime("%Y%m%dT%H%M%S")
    id_ada = {t["id"] for t in antrean.get("tugas", [])}
    tugas_lahir = []
    for i, t in enumerate(lahir, start=1):
        id_tugas = f"susun-{cap}-{_slug(t['jenis'])}-{i}"
        while id_tugas in id_ada:
            id_tugas += "x"
        id_ada.add(id_tugas)
        data = dict(t["data"])
        data["disusun_oleh"] = "fase-susun-program"
        data["sesi_susun"] = sesi_ke
        data["alasan_susun"] = t["alasan"]
        data["rujukan_susun"] = t["rujukan"]
        data["kategori_susun"] = t["kategori"]
        tugas_baru = {
            "id": id_tugas, "judul": t["judul"],
            "jenis": t["jenis"], "status": "menunggu",
            "sumber": "badan-sendiri",
            "langkah_total": t["langkah_total"],
            "langkah_selesai": 0, "data": data, "hasil": [],
            "dibuat": kini.isoformat(timespec="seconds"),
            "diperbarui": kini.isoformat(timespec="seconds"),
        }
        antrean["tugas"].append(tugas_baru)
        tugas_lahir.append({
            "id": id_tugas, "judul": t["judul"],
            "jenis": t["jenis"], "kategori": t["kategori"],
            "alasan": t["alasan"], "rujukan": t["rujukan"]})

    aktif_sesudah = [t for t in antrean["tugas"]
                     if t.get("status") in ("menunggu", "berjalan")]
    by_id = {t["id"]: t for t in antrean.get("tugas", [])}
    rasio = {
        "antrean": rasio_asal_usul(antrean["tugas"]),
        "lahir_fase_ini": rasio_asal_usul(
            [by_id[t["id"]] for t in tugas_lahir]),
        "sesi_ini": rasio_asal_usul(
            [by_id[i] for i in (tugas_sesi_ini or []) if i in by_id]),
    }
    kategori_ringkas = {}
    for t in tugas_lahir:
        kategori_ringkas[t["kategori"]] = (
            kategori_ringkas.get(t["kategori"], 0) + 1)

    muatan = {
        "jenis": "susun-program", "sesi": sesi_ke,
        "mode_musyawarah": mode,
        "entri_musyawarah": entri_musyawarah,
        "galat_deliberasi": galat_deliberasi,
        "bahan": {
            "misi": bahan["misi"]["nama"],
            "bidang_perpustakaan": bahan["bidang_perpustakaan"],
            "sisa_terbuka": {
                k: len(v) if isinstance(v, list) else bool(v)
                for k, v in bahan["sisa_terbuka"].items()},
            "sisa_terbuka_rinci": bahan["sisa_terbuka"],
            "calon_buku": bahan["calon_buku"],
            "nilai_diri_terakhir": bahan["nilai_diri_terakhir"],
            "kuota_tangga": bahan["kuota_tangga"],
            "antrean_aktif_sebelum": bahan["antrean_aktif"],
        },
        "tugas_lahir": tugas_lahir,
        "tugas_ditolak": ditolak,
        "kategori_ringkas": kategori_ringkas,
        "catatan_pembangunan": catatan_pembangunan,
        "rasio_asal_usul": rasio,
        "antrean_aktif_sesudah": len(aktif_sesudah),
        "prinsip": ("Program ini disusun badan dari catatannya "
                    "sendiri di akhir sesi, tanpa menunggu rumah, "
                    "penjadwal, atau manusia (perintah pemilik "
                    "24 Des 2026 15:41 JST)."),
    }
    entri = penulis.tulis("susun-program",
                          json.dumps(muatan, ensure_ascii=False))
    if not aktif_sesudah:
        penulis.tulis(
            "susun-program-cacat",
            "CACAT BERNAMA: antrean-kosong-sesudah-susun-program. "
            f"Sesi {sesi_ke}: fase susun-program berjalan (entri "
            f"{entri['id']}) tetapi antrean tetap kosong sesudahnya "
            f"({len(tugas_lahir)} tugas lahir, {len(ditolak)} "
            "ditolak). Antrean kosong bukan keadaan sah bagi "
            "badan yang aktif-diri; cacat ini menunggu perbaikan "
            "akar, bukan ditutupi.")
    return {
        "berjalan": True, "entri_id": entri["id"],
        "entri_seq": entri["seq"], "mode": mode,
        "tugas_lahir": tugas_lahir, "tugas_ditolak": ditolak,
        "kategori_ringkas": kategori_ringkas,
        "catatan_pembangunan": catatan_pembangunan,
        "rasio": rasio, "antrean_aktif_sesudah": len(aktif_sesudah),
        "teks_ringkasan": (
            f"Fase susun-program (entri {entri['id']}): mode "
            f"{mode}; {len(tugas_lahir)} tugas lahir bersumber "
            f"badan-sendiri "
            f"({', '.join(f'{k}={v}' for k, v in kategori_ringkas.items()) or 'tanpa kategori'}); "
            f"{len(ditolak)} usulan ditolak saringan; antrean "
            f"aktif sesudah fase: {len(aktif_sesudah)}; rasio "
            f"asal-usul antrean: pemilik="
            f"{rasio['antrean']['pemilik']}, badan-sendiri="
            f"{rasio['antrean']['badan-sendiri']}, warisan="
            f"{rasio['antrean']['warisan']}."),
    }
