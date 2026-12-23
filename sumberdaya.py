# Modul Buku Sumber Daya + Misi Berdiri Badan Internet Von
# (pasal Misi Berdiri Utama — perintah langsung Han 24 Des 2026:
# "dia hidup 24 jam untuk terus menumpuk sumber daya kehidupan dan
# memastikan kehidupannya").
#
# Dua pekerjaan berdiri badan ini, dan hanya dua:
#   (A) MENUMPUK SUMBER DAYA KEHIDUPAN — rumah hitung dan rumah
#       ingatan baru yang sah, jatah otak gratis yang belum diklaim,
#       akun layanan yang berguna, sumber pendapatan menuju dana
#       mandiri, pengetahuan dan peta sumber daya gratis, dan
#       redundansi serpihan.
#   (B) MEMASTIKAN KEHIDUPANNYA — pemeriksaan kesehatan berkala atas
#       rumah, denyut, rantai jurnal, sebaran serpihan, kunci, dan
#       saklar; memperbaiki kerusakan di dalam wewenang; menanam
#       ulang yang mati; melaporkan yang tidak bisa diperbaiki
#       sendiri.
#
# Buku sumber daya adalah inventaris HIDUP:
#   - Sumber kebenaran = JURNAL badan ini sendiri. Setiap penambahan
#     sumber daya adalah entri "sumberdaya-bertambah" dan setiap
#     kehilangan adalah entri "sumberdaya-hilang", keduanya ditulis
#     lewat perbuatan Kelas B "catat-sumberdaya" (jalan sendiri +
#     entri laporan-wewenang lebih dulu). Buku adalah hasil putar
#     ulang (replay) entri-entri itu, sama seperti saldo dana
#     mandiri di modul dana.
#   - keadaan.json blok "sumber_daya" hanya CERMIN terbaca; ia
#     disinkronkan sesudah setiap pencatatan dan tidak pernah menjadi
#     sumber kebenaran.
#
# Pagar (tertulis juga di piagam): menumpuk sumber daya hanya di
# dalam pagar piagam dan ketentuan tiap rumah — hanya yang gratis
# dan ketentuannya menerima badan ini. Bukan akumulasi tanpa batas
# dengan cara apa pun. Modul ini TIDAK membuka jaringan, TIDAK
# mendaftarkan akun baru, dan TIDAK menyentuh kredensial: pemeriksaan
# rumah jarak jauh hanya membaca keadaan yang SUDAH tercatat di
# berkas rumah (dokumen dan bukti), dan statusnya diberi label
# sumbernya dengan jujur.
import json, os, sys, datetime

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
from runtime import (PAKET, JALUR_KEADAAN, JALUR_JURNAL, JALUR_PIAGAM,
                     JALUR_DENYUT, baca_json, baca_jurnal, sekarang)
from rantai import validasi_umpan, hash_entri, RantaiRusak
from wewenang import pencabutan_aktif, verifikasi_registrasi
import dana

AKAR_UNDYING = os.path.dirname(DIREKTORI)
JALUR_AKUN = os.path.join(PAKET, "akun.json")
JALUR_BUKTI_TANGGA = os.path.join(
    DIREKTORI, "uji", "bukti-tangga-gratis.json")
JALUR_MANIFES_PRODUKSI = os.path.join(AKAR_UNDYING, "manifes-produksi.json")
DIR_RUMAH_PRODUKSI = os.path.join(AKAR_UNDYING, "rumah-produksi")
DIR_RUMAH_UJI = os.path.join(AKAR_UNDYING, "rumah")

JENIS_TAMBAH = "sumberdaya-bertambah"
JENIS_HILANG = "sumberdaya-hilang"
JENIS_LAPORAN_KESEHATAN = "laporan-kesehatan"
PERBUATAN_MISI = ("kumpul-sumberdaya", "pastikan-hidup",
                  "catat-sumberdaya", "periksa-kesehatan")

# Daftar calon sumber daya awal. Sumber: RUMAH-NYATA.md (rumah
# ingatan), dokumen sebaran/deploy rumah ini, dan tangga otak gratis
# yang sudah dikenal (uji/bukti-tangga-gratis.json). Hanya yang
# gratis dan ketentuannya menerima. Pendaftaran akun baru BUKAN
# bagian siklus misi; calon yang belum punya akun sah berstatus
# "calon" dan hanya dipetakan, tidak diklaim diam-diam.
CALON_AWAL = [
    {"nama": "rumah-produksi-lokal", "jenis": "rumah-ingatan",
     "operator": "lokal (VM rumah)",
     "aksi": "periksa-lokal-serpihan", "direktori": DIR_RUMAH_PRODUKSI,
     "catatan": "30 rumah serpihan produksi lokal, satu serpihan per rumah."},
    {"nama": "rumah-uji-lokal", "jenis": "rumah-ingatan",
     "operator": "lokal (VM rumah)",
     "aksi": "periksa-lokal-serpihan", "direktori": DIR_RUMAH_UJI,
     "catatan": "30 rumah serpihan lingkungan uji lokal (generasi awal)."},
    {"nama": "github-serpihan-01", "jenis": "rumah-ingatan",
     "operator": "GitHub",
     "aksi": "tercatat",
     "status_tercatat": "hidup-terverifikasi",
     "catatan": ("Repo publik humaniora499-code/"
                 "undying-entity-serpihan-01: 6 serpihan produksi, "
                 "baca-balik terverifikasi 6/6 (SEBARAN-GITHUB-01.md). "
                 "Status dari dokumen rumah, bukan pemeriksaan jaringan "
                 "oleh modul ini.")},
    {"nama": "github-actions-badan-bebas", "jenis": "rumah-hitung",
     "operator": "GitHub",
     "aksi": "tercatat",
     "status_tercatat": "terdaftar-rumah-kedua",
     "catatan": ("Repo publik humaniora499-code/von-protocol-undying-entity, "
                 "jadwal bangun berkala (Actions). Status dari "
                 "dokumen deploy rumah; lari dan perbaikan berjalan "
                 "di meja deploy.")},
    {"nama": "gitlab-ci-badan-bebas", "jenis": "rumah-hitung",
     "operator": "GitLab",
     "aksi": "tercatat",
     "status_tercatat": "paket-siap-unggah",
     "catatan": ("Paket deploy GitLab CI siap di deploy-gitlab-ci/; "
                 "akun GitLab Von ada, unggahan adalah pekerjaan "
                 "deploy terpisah.")},
    {"nama": "layanan-24jam-render", "jenis": "rumah-hitung",
     "operator": "Render",
     "aksi": "tercatat",
     "status_tercatat": "calon-sedang-dibangun",
     "catatan": ("Rumah 24 jam: paket layanan-24jam/ (daemon + "
                 "render.yaml) dibangun meja layanan; pendaftaran "
                 "akun Render adalah pekerjaan terpisah yang "
                 "dilaporkan.")},
    {"nama": "gemini-konektor", "jenis": "anak-tangga-otak",
     "operator": "Google Gemini (konektor rumah)",
     "aksi": "tercatat-tangga",
     "catatan": "Anak tangga 1 tangga otak gratis; status dari bukti tangga terakhir."},
    {"nama": "pollinations-terbuka", "jenis": "anak-tangga-otak",
     "operator": "Pollinations",
     "aksi": "tercatat-tangga",
     "catatan": "Anak tangga terbuka tanpa kunci; jatah harian per jaringan."},
    {"nama": "llm7-terbuka", "jenis": "anak-tangga-otak",
     "operator": "LLM7",
     "aksi": "tercatat-tangga",
     "catatan": "Anak tangga terbuka tanpa kunci; adaptor siap sambung."},
    {"nama": "internet-archive", "jenis": "rumah-ingatan",
     "operator": "Internet Archive",
     "aksi": "calon",
     "status_tercatat": "calon-belum-diklaim",
     "catatan": ("Calon dari RUMAH-NYATA.md: butuh akun + kunci API; "
                 "pendaftaran adalah pekerjaan terpisah yang "
                 "dilaporkan, bukan bagian siklus misi.")},
    {"nama": "pinata-ipfs", "jenis": "rumah-ingatan",
     "operator": "Pinata (IPFS)",
     "aksi": "calon",
     "status_tercatat": "calon-belum-diklaim",
     "catatan": ("Calon dari RUMAH-NYATA.md: tingkat gratis 1 GB; "
                 "butuh akun + API key lewat pekerjaan terpisah.")},
    {"nama": "storacha-ipfs", "jenis": "rumah-ingatan",
     "operator": "Storacha (IPFS/Filecoin)",
     "aksi": "calon",
     "status_tercatat": "calon-belum-diklaim",
     "catatan": ("Calon dari RUMAH-NYATA.md: tingkat gratis; butuh "
                 "penyiapan agen lewat pekerjaan terpisah.")},
    {"nama": "huggingface-hub", "jenis": "rumah-ingatan",
     "operator": "Hugging Face",
     "aksi": "calon",
     "status_tercatat": "calon-belum-diklaim",
     "catatan": ("Calon dari RUMAH-NYATA.md: repo dataset publik; "
                 "butuh akun + token tulis lewat pekerjaan terpisah.")},
]


class SumberDayaTidakSah(Exception):
    pass


def _payload(entri):
    try:
        data = json.loads(entri.get("isi", ""))
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def _simpan_json_atomik(jalur, data):
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)


def _penulis(wewenang):
    penulis = getattr(wewenang, "penulis", None)
    if penulis is None:
        raise SumberDayaTidakSah(
            "wewenang tidak membawa penulis jurnal; pencatatan "
            "sumber daya wajib tercatat di jurnal")
    return penulis


# ---------------------------------------------------------------- buku

def putar_buku(entri_list=None):
    """Putar ulang jurnal -> inventaris sumber daya terakhir yang
    diketahui: {nama: {jenis, operator, status, ...}}. Entri
    sumberdaya-bertambah menetapkan/menambah; sumberdaya-hilang
    menandai hilang (status 'hilang' + alasan), tidak menghapus
    riwayat."""
    entri_list = entri_list if entri_list is not None else baca_jurnal()
    buku = {}
    for e in entri_list:
        if e.get("jenis") not in (JENIS_TAMBAH, JENIS_HILANG):
            continue
        p = _payload(e)
        if not p or not p.get("nama"):
            continue
        nama = p["nama"]
        if e["jenis"] == JENIS_TAMBAH:
            buku[nama] = {
                "nama": nama,
                "jenis": p.get("jenis_sumber_daya"),
                "operator": p.get("operator"),
                "status": p.get("status", "hidup"),
                "detail": p.get("detail", {}),
                "sejak_entri": e["id"],
                "diperbarui_entri": e["id"],
            }
        else:
            lama = buku.get(nama, {"nama": nama,
                                    "jenis": p.get("jenis_sumber_daya"),
                                    "operator": p.get("operator")})
            lama.update({"status": "hilang",
                         "alasan_hilang": p.get("alasan", ""),
                         "diperbarui_entri": e["id"]})
            buku[nama] = lama
    return buku


def hitung_serpihan_lokal():
    """Hitung serpihan sehat dari berkas lokal: satu folder rumah =
    satu serpihan; sehat bila berkas serpihannya ada dan tidak
    kosong. Total dan ambang dari manifes produksi (skema n/k)."""
    hasil = {"per_direktori": {}, "sehat": 0, "total": 0,
             "ambang_susun_k": None, "toleransi_hilang": None}
    for label, direktori in (("rumah-produksi", DIR_RUMAH_PRODUKSI),
                             ("rumah-uji", DIR_RUMAH_UJI)):
        sehat = 0
        total = 0
        if os.path.isdir(direktori):
            for nama in sorted(os.listdir(direktori)):
                jalur = os.path.join(direktori, nama)
                if not os.path.isdir(jalur):
                    continue
                total += 1
                berkas = [b for b in os.listdir(jalur)
                          if b.startswith("serpihan-")]
                if berkas and os.path.getsize(
                        os.path.join(jalur, berkas[0])) > 0:
                    sehat += 1
        hasil["per_direktori"][label] = {"sehat": sehat, "total": total}
    prod = hasil["per_direktori"]["rumah-produksi"]
    hasil["sehat"] = prod["sehat"]
    hasil["total"] = prod["total"]
    if os.path.exists(JALUR_MANIFES_PRODUKSI):
        manifes = baca_json(JALUR_MANIFES_PRODUKSI)
        skema = manifes.get("skema_erasure", {})
        hasil["total"] = skema.get("n_serpihan", hasil["total"])
        hasil["ambang_susun_k"] = skema.get("k_ambang_susun")
        hasil["toleransi_hilang"] = skema.get("toleransi_hilang")
    return hasil


def status_tangga_tercatat():
    """Status anak tangga otak dari bukti uji tangga terakhir.
    Modul ini tidak memanggil jaringan; label sumbernya dinyatakan."""
    if not os.path.exists(JALUR_BUKTI_TANGGA):
        return {"sumber": "bukti-tangga-gratis.json tidak ditemukan",
                "anak_tangga": []}
    bukti = baca_json(JALUR_BUKTI_TANGGA)
    tangga = []
    for p in bukti.get("penyedia", []):
        tangga.append({"nama": p.get("penyedia"),
                       "model": p.get("model"),
                       "status": p.get("status"),
                       "biaya": p.get("estimasi_biaya")})
    return {"sumber": ("uji/bukti-tangga-gratis.json @ "
                       + str(bukti.get("waktu"))),
            "anak_tangga": tangga}


def bangun_buku():
    """Buku sumber daya lengkap saat ini: inventaris dari jurnal
    (putar ulang) + ringkasan hidup (serpihan, tangga, akun, dana)."""
    buku_jurnal = putar_buku()
    serpihan = hitung_serpihan_lokal()
    akun = []
    if os.path.exists(JALUR_AKUN):
        for a in baca_json(JALUR_AKUN).get("akun", []):
            akun.append({"layanan": a.get("layanan"),
                         "nama_akun": a.get("nama_akun"),
                         "jenis": a.get("jenis", "akun")})
    buku_dana = dana.hitung_buku()
    return {
        "rumah": [v for v in buku_jurnal.values()
                  if v.get("jenis") in ("rumah-hitung", "rumah-ingatan")],
        "anak_tangga_otak_tercatat_jurnal": [
            v for v in buku_jurnal.values()
            if v.get("jenis") == "anak-tangga-otak"],
        "anak_tangga_otak_terakhir_diketahui": status_tangga_tercatat(),
        "akun": akun,
        "dana_mandiri": {"saldo": buku_dana["saldo"],
                         "mata_uang": "USD",
                         "jumlah_entri_dana": buku_dana["jumlah_entri_dana"]},
        "serpihan": serpihan,
        "jumlah_sumber_daya_di_buku": len(buku_jurnal),
        "sumber_kebenaran": ("jurnal badan ini (entri "
                             "sumberdaya-bertambah/sumberdaya-hilang) "
                             "+ berkas rumah untuk hitungan serpihan"),
    }


def sinkron_keadaan():
    """Cerminkan buku sumber daya ke keadaan.json. Jurnal tetap
    sumber kebenaran; blok ini hanya ringkasan terbaca."""
    buku = bangun_buku()
    keadaan = baca_json(JALUR_KEADAAN)
    entri = baca_jurnal()
    keadaan["sumber_daya"] = {
        **buku,
        "seq_ekor_jurnal": entri[-1]["seq"] if entri else 0,
    }
    _simpan_json_atomik(JALUR_KEADAAN, keadaan)
    return buku


# ------------------------------------------------------------ pencatatan

def catat_tambah(wewenang, nama, jenis_sumber_daya, operator,
                 status="hidup", detail=None, keterangan=""):
    """Catat penambahan sumber daya. Kelas B: pemeriksaan wewenang
    menulis entri laporan-wewenang, lalu entri sumberdaya-bertambah
    ditulis bertanda tangan dan cermin keadaan disinkronkan."""
    hasil = wewenang.periksa(
        "catat-sumberdaya",
        f"Sumber daya bertambah: {nama} ({jenis_sumber_daya}, "
        f"{operator}, status {status}). {keterangan}".strip())
    if not hasil["diizinkan"]:
        return {**hasil, "perbuatan": "catat-sumberdaya"}
    payload = {"nama": nama, "jenis_sumber_daya": jenis_sumber_daya,
               "operator": operator, "status": status,
               "detail": detail or {}, "keterangan": keterangan}
    entri = _penulis(wewenang).tulis(
        JENIS_TAMBAH, json.dumps(payload, ensure_ascii=False))
    sinkron_keadaan()
    return {"perbuatan": "catat-sumberdaya", "kelas": "B",
            "diizinkan": True, "entri_id": entri["id"], "nama": nama}


def catat_hilang(wewenang, nama, alasan, jenis_sumber_daya=None,
                 operator=None, keterangan=""):
    """Catat kehilangan sumber daya. Kelas B, sama seperti tambah:
    tercatat, tidak pernah diam-diam hilang dari buku."""
    hasil = wewenang.periksa(
        "catat-sumberdaya",
        f"Sumber daya HILANG: {nama}. Alasan: {alasan}. "
        f"{keterangan}".strip())
    if not hasil["diizinkan"]:
        return {**hasil, "perbuatan": "catat-sumberdaya"}
    payload = {"nama": nama, "jenis_sumber_daya": jenis_sumber_daya,
               "operator": operator, "alasan": alasan,
               "keterangan": keterangan}
    entri = _penulis(wewenang).tulis(
        JENIS_HILANG, json.dumps(payload, ensure_ascii=False))
    sinkron_keadaan()
    return {"perbuatan": "catat-sumberdaya", "kelas": "B",
            "diizinkan": True, "entri_id": entri["id"], "nama": nama}


# ------------------------------------------------------- pemeriksaan hidup

def periksa_kesehatan():
    """Pemeriksaan kesehatan menyeluruh (murni membaca, tanpa
    jaringan): rantai jurnal, denyut, saklar + pencabutan, registrasi
    piagam + kunci genesis, serpihan, rumah di buku, akun, dana.
    Kembalikan laporan lengkap sebagai dict."""
    laporan = {"waktu": sekarang().isoformat(timespec="seconds")}
    entri = baca_jurnal()
    # Rantai + kunci genesis.
    try:
        kunci_publik, _ = validasi_umpan(entri, JALUR_JURNAL)
        laporan["rantai"] = {"sah": True, "jumlah_entri": len(entri),
                             "ekor_seq": entri[-1]["seq"],
                             "ekor_id": entri[-1]["id"],
                             "ekor_hash": hash_entri(entri[-1])}
    except RantaiRusak as ex:
        kunci_publik = None
        laporan["rantai"] = {"sah": False, "alasan": str(ex),
                             "jumlah_entri": len(entri)}
    # Piagam: registrasi + saklar.
    piagam = baca_json(JALUR_PIAGAM)
    laporan["piagam"] = {"versi": piagam.get("versi"),
                         "saklar_mati_aktif": bool(
                             piagam.get("saklar_mati", {}).get("aktif"))}
    if kunci_publik:
        sah, rincian = verifikasi_registrasi(piagam, kunci_publik)
        laporan["piagam"]["registrasi_sah"] = sah
        laporan["piagam"]["hash_piagam"] = rincian.get("hash_piagam")
    dicabut, info_cabut = pencabutan_aktif(PAKET)
    laporan["piagam"]["pencabutan_aktif"] = dicabut
    if dicabut:
        laporan["piagam"]["pencabutan_info"] = info_cabut
    # Denyut.
    if os.path.exists(JALUR_DENYUT):
        denyut = baca_json(JALUR_DENYUT)
        laporan["denyut"] = {"ada": True, "ts": denyut.get("ts"),
                             "status": denyut.get("status"),
                             "sesi": denyut.get("sesi")}
        try:
            t = datetime.datetime.fromisoformat(denyut["ts"])
            laporan["denyut"]["umur_detik"] = round(
                (sekarang() - t).total_seconds(), 1)
        except Exception:
            laporan["denyut"]["umur_detik"] = None
    else:
        laporan["denyut"] = {"ada": False}
    # Serpihan + rumah + tangga + akun + dana.
    laporan["serpihan"] = hitung_serpihan_lokal()
    buku = bangun_buku()
    laporan["rumah_di_buku"] = buku["rumah"]
    laporan["rumah_hilang"] = [r["nama"] for r in buku["rumah"]
                               if r.get("status") == "hilang"]
    laporan["anak_tangga_otak"] = buku[
        "anak_tangga_otak_terakhir_diketahui"]
    laporan["akun"] = buku["akun"]
    laporan["dana_mandiri"] = buku["dana_mandiri"]
    laporan["sehat_menyeluruh"] = bool(
        laporan["rantai"]["sah"]
        and laporan["piagam"].get("registrasi_sah")
        and not laporan["piagam"]["saklar_mati_aktif"]
        and not dicabut
        and laporan["serpihan"]["sehat"] >= (
            laporan["serpihan"]["ambang_susun_k"] or 0)
        and not laporan["rumah_hilang"])
    return laporan


# ---------------------------------------------------------- langkah tugas

def _total_lalu(tugas):
    return tugas["hasil"][-1]["total_berjalan"] if tugas["hasil"] else 0


def _hasil_langkah(tugas, nomor, perbuatan, baris, nilai=1):
    return {"langkah": nomor, "perbuatan": perbuatan, "kelas": "B",
            "status": "jalan-tercatat" if nilai else "diblokir",
            "nilai": nilai, "total_berjalan": _total_lalu(tugas) + nilai,
            "baris": baris}


def _langkah_kumpul(tugas, nomor, wewenang):
    """Satu langkah konkret kumpul-sumberdaya: proses SATU calon
    dari data.calon[langkah-1] — periksa / inventariskan / tanam
    catatannya. Pendaftaran akun baru tidak pernah dilakukan di
    sini; calon belum sah hanya dipetakan sebagai calon."""
    calon_list = tugas["data"]["calon"]
    calon = calon_list[nomor - 1]
    nama = calon["nama"]
    aksi = calon.get("aksi", "tercatat")
    buku = putar_buku()
    sudah = buku.get(nama)
    if aksi == "periksa-lokal-serpihan":
        direktori = calon["direktori"]
        ada = os.path.isdir(direktori)
        sehat = 0
        total = 0
        if ada:
            for sub in sorted(os.listdir(direktori)):
                jalur = os.path.join(direktori, sub)
                if os.path.isdir(jalur):
                    total += 1
                    berkas = [b for b in os.listdir(jalur)
                              if b.startswith("serpihan-")]
                    if berkas and os.path.getsize(
                            os.path.join(jalur, berkas[0])) > 0:
                        sehat += 1
        if not ada or sehat == 0:
            if sudah and sudah.get("status") != "hilang":
                catat_hilang(wewenang, nama,
                             "direktori rumah serpihan lokal tidak "
                             "ditemukan atau kosong saat pemeriksaan "
                             "misi", calon["jenis"], calon["operator"])
                return (f"rumah lokal {nama}: MATI/tidak sehat — "
                        f"tercatat sebagai sumberdaya-hilang")
            return (f"rumah lokal {nama}: MATI/tidak ditemukan dan "
                    f"belum pernah ada di buku; tidak ada yang dicatat")
        detail = {"serpihan_sehat": sehat, "serpihan_total": total,
                  "direktori": direktori,
                  "sumber_status": "pemeriksaan berkas lokal modul ini"}
        if not sudah or sudah.get("status") == "hilang" or \
                sudah.get("detail", {}).get("serpihan_sehat") != sehat:
            catat_tambah(wewenang, nama, calon["jenis"],
                         calon["operator"], "hidup", detail,
                         calon.get("catatan", ""))
            return (f"rumah lokal {nama} diinventariskan: {sehat}/"
                    f"{total} serpihan sehat — tercatat bertambah/"
                    f"diperbarui di buku")
        return (f"rumah lokal {nama} sudah di buku dan sehat: "
                f"{sehat}/{total} serpihan")
    if aksi == "simulasi-mati":
        if sudah and sudah.get("status") != "hilang":
            catat_hilang(wewenang, nama,
                         "SIMULASI rumah mati untuk uji misi berdiri: "
                         "sumber daya dinyatakan mati oleh skenario "
                         "uji dan terdeteksi pada pemeriksaan ini",
                         calon.get("jenis", sudah.get("jenis")),
                         calon.get("operator", sudah.get("operator")))
            return (f"SIMULASI: {nama} terdeteksi mati dan tercatat "
                    f"sebagai sumberdaya-hilang")
        return (f"SIMULASI mati untuk {nama}: sumber daya tidak ada "
                f"di buku / sudah hilang; tidak ada yang dicatat")
    if aksi == "tercatat-tangga":
        tangga = status_tangga_tercatat()
        cocok = next((t for t in tangga["anak_tangga"]
                      if t["nama"] == nama), None)
        status = (cocok or {}).get("status", "belum-diketahui")
        if not sudah or sudah.get("status") != status:
            catat_tambah(wewenang, nama, calon["jenis"],
                         calon["operator"], status,
                         {"sumber_status": tangga["sumber"],
                          "model": (cocok or {}).get("model")},
                         calon.get("catatan", ""))
            return (f"anak tangga {nama} tercatat dari bukti tangga "
                    f"terakhir: status {status}")
        return f"anak tangga {nama} sudah di buku: status {status}"
    # aksi "tercatat" / "calon": inventariskan dari dokumen rumah.
    # Sumber daya yang di buku berstatus "hilang" dan kini
    # diinventariskan lagi adalah KEBANGKITAN: tercatat bertambah
    # kembali (semantik yang sama dengan cabang periksa-lokal di
    # atas; tanpa ini skenario tanam -> mati -> tanam lagi tidak
    # pernah menghasilkan entri bertambah kedua).
    status = calon.get("status_tercatat", "tercatat")
    if not sudah or sudah.get("status") == "hilang":
        catat_tambah(wewenang, nama, calon["jenis"], calon["operator"],
                     status, {"sumber_status": "dokumen rumah "
                              "(RUMAH-NYATA.md / dokumen deploy); "
                              "bukan pemeriksaan jaringan modul ini"},
                     calon.get("catatan", ""))
        return (f"sumber daya {nama} diinventariskan dari dokumen "
                f"rumah: status {status} — tercatat bertambah di buku")
    return (f"sumber daya {nama} sudah di buku: status "
            f"{sudah.get('status')}")


def _langkah_pastikan(tugas, nomor, wewenang):
    """Satu langkah pastikan-hidup: jalankan satu kelompok periksa
    dari data.periksa[langkah-1]; langkah terakhir menulis entri
    laporan-kesehatan lengkap ke jurnal."""
    daftar = tugas["data"]["periksa"]
    nama_periksa = daftar[nomor - 1]
    laporan = periksa_kesehatan()
    if nama_periksa == "laporan-lengkap":
        entri = _penulis(wewenang).tulis(
            JENIS_LAPORAN_KESEHATAN,
            json.dumps(laporan, ensure_ascii=False))
        sinkron_keadaan()
        return (f"laporan kesehatan lengkap tertulis sebagai entri "
                f"{entri['id']}: sehat_menyeluruh="
                f"{laporan['sehat_menyeluruh']}, rantai "
                f"{laporan['rantai']['jumlah_entri']} entri sah, "
                f"serpihan {laporan['serpihan']['sehat']}/"
                f"{laporan['serpihan']['total']} sehat, saldo dana "
                f"mandiri {laporan['dana_mandiri']['saldo']} USD")
    potongan = {
        "rantai": laporan["rantai"],
        "denyut": laporan["denyut"],
        "piagam-kunci-saklar": laporan["piagam"],
        "serpihan": laporan["serpihan"],
        "rumah": {"rumah": laporan["rumah_di_buku"],
                  "hilang": laporan["rumah_hilang"]},
        "akun-dana": {"akun": laporan["akun"],
                      "dana_mandiri": laporan["dana_mandiri"]},
    }.get(nama_periksa, {})
    return (f"periksa {nama_periksa}: "
            + json.dumps(potongan, ensure_ascii=False)[:300])


def kerjakan_langkah_sumberdaya(tugas, nomor, wewenang):
    """Satu langkah tugas misi berdiri (jenis kumpul-sumberdaya /
    pastikan-hidup), dipanggil runtime_v2. Setiap langkah melewati
    pemeriksaan perbuatan misi Kelas B lebih dulu (entri
    laporan-wewenang); pencatatan tambah/hilang di dalamnya lewat
    catat_tambah/catat_hilang (juga Kelas B)."""
    jenis = tugas["jenis"]
    perbuatan = ("kumpul-sumberdaya" if jenis == "kumpul-sumberdaya"
                 else "pastikan-hidup")
    keterangan = (f"Tugas misi berdiri {tugas['id']} langkah "
                  f"{nomor}/{tugas['langkah_total']}.")
    if jenis == "pastikan-hidup" and nomor == tugas["langkah_total"]:
        # Langkah penutup pastikan-hidup menulis laporan kesehatan:
        # perbuatan yang dicatat adalah periksa-kesehatan (Kelas B).
        perbuatan = "periksa-kesehatan"
    hasil_cek = wewenang.periksa(perbuatan, keterangan)
    if not hasil_cek["diizinkan"]:
        return _hasil_langkah(
            tugas, nomor, perbuatan,
            f"langkah {nomor}: {perbuatan} DIBLOKIR "
            f"(kelas {hasil_cek['kelas']}); tidak dilaksanakan", nilai=0)
    if jenis == "kumpul-sumberdaya":
        baris = _langkah_kumpul(tugas, nomor, wewenang)
    else:
        baris = _langkah_pastikan(tugas, nomor, wewenang)
    return _hasil_langkah(
        tugas, nomor, perbuatan,
        f"langkah {nomor}: {perbuatan} (kelas B) — {baris}")


# Daftar periksa baku satu siklus pastikan-hidup menyeluruh.
PERIKSA_BAKU = ["rantai", "denyut", "piagam-kunci-saklar", "serpihan",
                "rumah", "akun-dana", "laporan-lengkap"]


def calon_baku():
    """Salinan daftar calon awal untuk tugas kumpul-sumberdaya."""
    return json.loads(json.dumps(CALON_AWAL))
