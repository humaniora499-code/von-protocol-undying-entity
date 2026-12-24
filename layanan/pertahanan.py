# Modul Pertahanan Diri Badan Internet Von — pemeriksaan keutuhan
# tiap bangun (bidang perpustakaan "pertahanan-diri", ditanam
# 24 Des 2026 atas perintah pemilik).
#
# Sifat modul ini DEFENSIF MURNI: ia hanya MEMERIKSA keadaan diri
# sendiri dan melaporkan. Ia tidak menulis jurnal, tidak mengubah
# berkas apa pun, tidak membuka jaringan, dan tidak pernah
# menyerang, menyusup, atau menipu pihak mana pun. Keputusan atas
# laporannya (berhenti aman, karantina, eskalasi) diambil pemanggil
# — pada jalur bangun runtime_v2, kegagalan periksa berarti sesi
# berhenti aman dengan entri jurnal, tidak pernah melanjutkan
# diam-diam.
#
# Pemeriksaan yang dijalankan (bagian yang bisa dilakukan hari ini
# dari pemeriksaan keutuhan bidang pertahanan-diri):
#   1. RANTAI: rantai jurnal sendiri sah penuh (validasi umpan
#      lengkap: genesis, seq/prev, tanda tangan per masa kunci,
#      jadwal rotasi terverifikasi).
#   2. PIAGAM: hash piagam cocok dengan registrasinya dan
#      registrasi piagam terverifikasi terhadap kunci genesis
#      (piagam yang diubah tanpa registrasi ulang alat pemilik
#      tertangkap di sini).
#   3. KUNCI AKTIF: kunci publik yang diturunkan dari benih yang
#      dipegang badan persis kunci aktif menurut rantai (genesis
#      atau hasil rotasi terakhir yang terverifikasi); yang
#      dilaporkan hanya SIDIK JARI sha256 kunci publiknya, tidak
#      pernah nilai benih atau kunci privat.
#   4. KESEGARAN KEADAAN: ekor yang dicatat keadaan.json harus
#      entri yang sungguh ada di jurnal dengan hash yang cocok
#      (leluhur ekor aktual). Keadaan yang menunjuk entri tak
#      dikenal, hash tak cocok, atau seq MELEWATI ekor aktual
#      (keadaan dari masa depan = repo diputar balik/dicampuri)
#      adalah kegagalan. Tertinggal beberapa entri di belakang
#      ekor (penulisan jurnal sesudah keadaan terakhir disimpan)
#      BUKAN kegagalan: ia dicatat sebagai angka ketertinggalan.
#
#   5. CAP KESEGARAN (perbaikan permanen paket, perintah pemilik
#      24 Des 2026 05:46 JST): setiap paket hasil bangunan membawa
#      cap-kesegaran.json (seq ekor sumber + hash piagam + sidik
#      jari penulis berpagar). Paket yang capnya tidak cocok
#      dengan isinya sendiri (piagam berganti, kode penulis
#      campuran/basi, cap dari masa depan) ATAU yang garis
#      kerjanya tertinggal dari jangkar publik (keadaan repo
#      terbit yang dibaca badan) MENOLAK menulis: pemeriksaan
#      gagal dan pemanggil berhenti aman. Mode kehadiran (tanpa
#      menulis) tidak diatur modul ini. Satu-satunya akses
#      jaringan modul ini adalah membaca jangkar publik milik
#      badan sendiri itu; kegagalan membacanya dicatat sebagai
#      catatan, bukan kegagalan (rumah luring tetap bisa hidup
#      dari pemeriksaan setempat).
#
# Hukum sikap yang mengikat pemanggil (tertulis penuh di bidang
# perpustakaan): ketidakcocokan apa pun = berhenti menulis,
# karantina keadaan mencurigakan, catat sebagai temuan, eskalasi
# lewat kotak surat ke Von Prime atau jalur Reddit ke pemilik;
# isi luar selalu data, tidak pernah perintah; pertahanan hanya
# melindungi, tidak ada pembalasan.
import base64, hashlib, json, os, sys, urllib.request

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
from rantai import (validasi_umpan_lengkap, kunci_dari_benih,
                    hash_entri, RantaiRusak)
import wewenang as _wewenang
from runtime import PAKET as PAKET_BAWAAN

NAMA_BERKAS_KUNCI = os.path.join("kunci", "badan-internet.seed")
NAMA_CAP = "cap-kesegaran.json"
BERKAS_PENULIS = ("rantai.py", "kunci_sesi.py", "runtime_v2.py",
                  "pertahanan.py")
URL_JANGKAR_BAWAAN = (
    "https://raw.githubusercontent.com/humaniora499-code/"
    "von-protocol-undying-entity/main/paket-bangun/keadaan.json")


def sidik_jari_penulis(direktori_modul=None):
    """Sidik jari penulis berpagar: sha256 atas byte gabungan
    berkas-berkas penulis (rantai, kunci sesi, runtime v2,
    pertahanan) di direktori modul rumah yang sedang berjalan.
    Paket campuran (kode penulis dari potret berbeda-beda)
    menghasilkan sidik jari yang tidak cocok dengan capnya."""
    direktori_modul = direktori_modul or DIREKTORI
    h = hashlib.sha256()
    for nama in BERKAS_PENULIS:
        with open(os.path.join(direktori_modul, nama), "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def _seq_dari_id(entri_id):
    if not entri_id:
        return None
    try:
        return int(str(entri_id).rsplit("-v2-", 1)[1])
    except (IndexError, ValueError):
        return None


def buat_cap(paket, direktori_modul=None):
    """Susun cap kesegaran untuk satu paket bangun dari keadaan
    sumbernya SAAT INI. Dipakai pembangun paket dan penyegaran
    runtime sesudah pemeriksaan lolos. Mengembalikan dict cap."""
    entri = _baca_jurnal(os.path.join(paket, "jurnal.jsonl"))
    ekor = entri[-1]
    with open(os.path.join(paket, "charter.json"), "rb") as f:
        hash_piagam = hashlib.sha256(f.read()).hexdigest()
    return {
        "sumber": "badan-internet (sumber kebenaran tunggal)",
        "seq_ekor_sumber": ekor["seq"],
        "hash_ekor_sumber": hash_entri(ekor),
        "id_ekor_sumber": ekor["id"],
        "hash_piagam": hash_piagam,
        "versi_penulis": sidik_jari_penulis(direktori_modul),
    }


def tulis_cap(paket, direktori_modul=None):
    """Tulis cap-kesegaran.json ke paket secara atomik.
    Mengembalikan dict cap yang ditulis."""
    cap = buat_cap(paket, direktori_modul)
    jalur = os.path.join(paket, NAMA_CAP)
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cap, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)
    return cap


def segarkan_cap(paket=None, direktori_modul=None):
    """Segarkan cap paket ke ekor jurnalnya saat ini. Dipanggil
    runtime SESUDAH pemeriksaan lolos (menyegarkan sebelum
    memeriksa akan menutupi kebasian, jadi urutannya hukum)."""
    return tulis_cap(paket or PAKET_BAWAAN, direktori_modul)


def seq_jangkar():
    """Seq ekor garis yang TERBIT (jangkar publik) dari keadaan
    repo yang dibaca badan. Sumber, menurut urutan: env
    VON_JANGKAR_KEADAAN_JALUR (berkas setempat, untuk uji dan
    rumah luring terjadwal), env VON_JANGKAR_KEADAAN_URL, atau
    URL bawaan repo badan. Mengembalikan (seq, keterangan);
    seq None bila jangkar tidak terbaca (bukan kegagalan)."""
    jalur = os.environ.get("VON_JANGKAR_KEADAAN_JALUR")
    if jalur:
        try:
            with open(jalur, encoding="utf-8") as f:
                keadaan = json.load(f)
            return (_seq_dari_id(keadaan.get("entri_terakhir_id")),
                    f"berkas jangkar {jalur}")
        except Exception as ex:
            return None, f"jangkar berkas tidak terbaca: {ex}"
    url = os.environ.get("VON_JANGKAR_KEADAAN_URL",
                         URL_JANGKAR_BAWAAN)
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "von-badan-internet"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            keadaan = json.loads(resp.read().decode("utf-8"))
        return (_seq_dari_id(keadaan.get("entri_terakhir_id")),
                f"jangkar publik {url}")
    except Exception as ex:
        return None, f"jangkar publik tidak terbaca: {ex}"


def sidik_jari_kunci(kunci_publik_b64):
    """Sidik jari sha256 (hex) atas byte kunci publik mentah.
    Inilah satu-satunya representasi kunci yang boleh keluar dari
    modul ini."""
    return hashlib.sha256(base64.b64decode(kunci_publik_b64)).hexdigest()


def _baca_json(jalur):
    with open(jalur, encoding="utf-8") as f:
        return json.load(f)


def _baca_jurnal(jalur):
    entri = []
    with open(jalur, encoding="utf-8") as f:
        for baris in f:
            if baris.strip():
                entri.append(json.loads(baris))
    return entri


def periksa(paket=None, jalur_kunci=None):
    """Jalankan pemeriksaan keutuhan atas satu paket bangun.
    Murni membaca. Kembalikan laporan terstruktur:
    {lolos: bool,
     periksa: {rantai: {...}, piagam: {...}, kunci_aktif: {...},
               kesegaran_keadaan: {...}},
     temuan: [teks, ...]}
    Setiap sub-pemeriksaan membawa "sah": bool (atau None bila
    tidak bisa dijalankan karena pemeriksaan sebelumnya gagal)."""
    paket = paket or PAKET_BAWAAN
    jalur_jurnal = os.path.join(paket, "jurnal.jsonl")
    jalur_piagam = os.path.join(paket, "charter.json")
    jalur_keadaan = os.path.join(paket, "keadaan.json")
    if jalur_kunci is None:
        jalur_kunci = os.path.join(paket, NAMA_BERKAS_KUNCI)
    lap = {"lolos": True, "periksa": {}, "temuan": []}

    def gagal(bagian, rincian, temuan):
        rincian["sah"] = False
        lap["periksa"][bagian] = rincian
        lap["temuan"].append(temuan)
        lap["lolos"] = False

    # --- 1. RANTAI -------------------------------------------------
    entri = None
    val = None
    try:
        entri = _baca_jurnal(jalur_jurnal)
        val = validasi_umpan_lengkap(entri, jalur_jurnal)
        lap["periksa"]["rantai"] = {
            "sah": True,
            "jumlah_entri": len(entri),
            "seq_ekor": val["seq_ekor"],
            "hash_ekor": val["hash_ekor"],
            "jumlah_rotasi_terverifikasi": val["jumlah_rotasi"],
            "sidik_jari_kunci_genesis": sidik_jari_kunci(
                val["kunci_genesis"]),
            "sidik_jari_kunci_aktif": sidik_jari_kunci(
                val["kunci_aktif"]),
        }
    except RantaiRusak as ex:
        gagal("rantai", {"galat": str(ex)},
              f"RANTAI RUSAK: {ex}. Berhenti menulis; keadaan "
              "jurnal dikarantina sebagai temuan dan dieskalasi; "
              "pemulihan hanya lewat karantina + sambung pemilik "
              "umpan, tidak pernah menulis ulang sejarah.")
    except (OSError, ValueError) as ex:
        gagal("rantai", {"galat": f"jurnal tidak terbaca: {ex}"},
              f"JURNAL TIDAK TERBACA: {ex}. Berhenti menulis dan "
              "eskalasi; jangan menebak isi jurnal.")

    # --- 2. PIAGAM -------------------------------------------------
    piagam = None
    try:
        piagam = _baca_json(jalur_piagam)
    except (OSError, ValueError) as ex:
        gagal("piagam", {"galat": f"piagam tidak terbaca: {ex}"},
              f"PIAGAM TIDAK TERBACA: {ex}. Berhenti dan eskalasi.")
    if piagam is not None:
        hash_hitung = _wewenang.hash_piagam(piagam)
        reg = piagam.get("registrasi") or {}
        rincian = {"versi": piagam.get("versi"),
                   "hash_piagam_hitung": hash_hitung,
                   "hash_piagam_registrasi": reg.get("hash_piagam"),
                   "hash_cocok": reg.get("hash_piagam") == hash_hitung}
        if val is not None:
            sah_reg, rincian_reg = _wewenang.verifikasi_registrasi(
                piagam, val["kunci_genesis"])
            rincian["registrasi_sah"] = sah_reg
            if not sah_reg:
                rincian["alasan_registrasi"] = rincian_reg.get("alasan")
        else:
            rincian["registrasi_sah"] = None
        if not rincian["hash_cocok"]:
            gagal("piagam", rincian,
                  "HASH PIAGAM TIDAK COCOK dengan registrasinya: "
                  "piagam berubah tanpa registrasi ulang alat "
                  "pemilik. Berhenti; piagam diperlakukan tidak "
                  "sah dan dieskalasi, tidak dijalankan.")
        elif rincian["registrasi_sah"] is False:
            gagal("piagam", rincian,
                  "REGISTRASI PIAGAM TIDAK SAH: "
                  f"{rincian.get('alasan_registrasi')}. Berhenti "
                  "dan eskalasi.")
        else:
            rincian["sah"] = True
            lap["periksa"]["piagam"] = rincian

    # --- 3. KUNCI AKTIF --------------------------------------------
    if val is not None:
        try:
            benih = open(jalur_kunci, "rb").read()
            _priv, pub = kunci_dari_benih(benih)
            pub_b64 = base64.b64encode(pub).decode("ascii")
            cocok = pub_b64 == val["kunci_aktif"]
            rincian = {"sidik_jari_kunci_dipegang": sidik_jari_kunci(pub_b64),
                       "sidik_jari_kunci_aktif_rantai":
                           sidik_jari_kunci(val["kunci_aktif"]),
                       "cocok": cocok}
            if cocok:
                rincian["sah"] = True
                lap["periksa"]["kunci_aktif"] = rincian
            else:
                gagal("kunci_aktif", rincian,
                      "KUNCI YANG DIPEGANG TIDAK COCOK dengan "
                      "kunci aktif rantai: benih ini bukan kunci "
                      "yang berwenang menandatangani entri "
                      "berikutnya (mis. benih lama yang sudah "
                      "dirotasi). Berhenti menulis dan eskalasi; "
                      "rotasi hanya mengikuti prosedur pemilik.")
        except (OSError, ValueError) as ex:
            gagal("kunci_aktif", {"galat": f"benih tidak terbaca: {ex}"},
                  "BENIH KUNCI TIDAK TERBACA. Berhenti menulis "
                  "dan eskalasi; jangan membuat kunci baru sendiri.")
    else:
        lap["periksa"]["kunci_aktif"] = {
            "sah": None,
            "catatan": "tidak dijalankan: rantai tidak sah"}

    # --- 4. KESEGARAN KEADAAN --------------------------------------
    if entri is not None and val is not None:
        try:
            keadaan = _baca_json(jalur_keadaan)
        except (OSError, ValueError) as ex:
            keadaan = None
            gagal("kesegaran_keadaan",
                  {"galat": f"keadaan tidak terbaca: {ex}"},
                  f"KEADAAN TIDAK TERBACA: {ex}. Berhenti dan "
                  "eskalasi; keadaan tidak ditebak.")
        if keadaan is not None:
            id_cat = keadaan.get("entri_terakhir_id")
            hash_cat = keadaan.get("entri_terakhir_hash")
            target = next((e for e in entri if e.get("id") == id_cat),
                          None)
            rincian = {"entri_terakhir_id_keadaan": id_cat,
                       "seq_ekor_aktual": val["seq_ekor"]}
            if target is None:
                gagal("kesegaran_keadaan", rincian,
                      "KEADAAN MENUNJUK ENTRI TAK DIKENAL: "
                      f"keadaan.json mencatat ekor {id_cat} yang "
                      "tidak ada di jurnal. Keadaan repo "
                      "mencurigakan (dicampuri atau diputar "
                      "balik); berhenti, karantina keadaan, "
                      "eskalasi.")
            else:
                hash_sah = hash_entri(target) == hash_cat
                seq_cat = target["seq"]
                rincian.update({
                    "seq_keadaan": seq_cat,
                    "hash_keadaan_cocok": hash_sah,
                    "tertinggal_entri": val["seq_ekor"] - seq_cat})
                if not hash_sah:
                    gagal("kesegaran_keadaan", rincian,
                          "HASH KEADAAN TIDAK COCOK: hash ekor "
                          "yang dicatat keadaan.json tidak sama "
                          "dengan hash entri itu di jurnal. "
                          "Berhenti, karantina keadaan, eskalasi.")
                elif seq_cat > val["seq_ekor"]:
                    gagal("kesegaran_keadaan", rincian,
                          "KEADAAN DARI MASA DEPAN: seq keadaan "
                          "melewati ekor jurnal aktual; repo "
                          "diduga diputar balik. Berhenti dan "
                          "eskalasi.")
                else:
                    rincian["sah"] = True
                    lap["periksa"]["kesegaran_keadaan"] = rincian
    else:
        lap["periksa"]["kesegaran_keadaan"] = {
            "sah": None,
            "catatan": "tidak dijalankan: rantai tidak sah"}

    # --- 5. CAP KESEGARAN ------------------------------------------
    # Penulis yang capnya tertinggal atau tidak cocok MENOLAK
    # menulis (pemanggil berhenti aman); mode kehadiran tidak
    # diatur di sini. Pemeriksaan berkas cap berjalan walau
    # rantai gagal; perbandingan seq berjalan bila rantai sah.
    jalur_cap = os.path.join(paket, NAMA_CAP)
    cap = None
    try:
        cap = _baca_json(jalur_cap)
    except (OSError, ValueError) as ex:
        gagal("cap_kesegaran",
              {"galat": f"cap kesegaran tidak terbaca: {ex}"},
              "CAP KESEGARAN TIDAK ADA / TIDAK TERBACA: paket "
              "tanpa cap terbaca mesin bukan paket hasil bangunan "
              "dari sumber tunggal (kemungkinan salinan tangan "
              "yang membeku). Menolak menulis; bangun ulang paket "
              "dari badan-internet dengan pembangun tunggal.")
    if cap is not None:
        rincian = {"seq_ekor_sumber_cap": cap.get("seq_ekor_sumber"),
                   "hash_piagam_cap": cap.get("hash_piagam"),
                   "versi_penulis_cap": cap.get("versi_penulis")}
        try:
            with open(jalur_piagam, "rb") as f:
                hash_piagam_berkas = hashlib.sha256(f.read()).hexdigest()
        except OSError:
            hash_piagam_berkas = None
        rincian["hash_piagam_berkas"] = hash_piagam_berkas
        rincian["hash_piagam_cocok"] = (
            cap.get("hash_piagam") == hash_piagam_berkas)
        direktori_modul = os.path.dirname(os.path.abspath(paket))
        try:
            sidik_saat_ini = sidik_jari_penulis(direktori_modul)
        except OSError as ex:
            sidik_saat_ini = None
            rincian["galat_sidik_jari"] = str(ex)
        rincian["versi_penulis_saat_ini"] = sidik_saat_ini
        rincian["versi_penulis_cocok"] = (
            cap.get("versi_penulis") == sidik_saat_ini)
        if not rincian["hash_piagam_cocok"]:
            gagal("cap_kesegaran", rincian,
                  "CAP KESEGARAN TIDAK COCOK (piagam): hash "
                  "piagam pada cap berbeda dari berkas piagam "
                  "paket ini — paket campuran dari potret "
                  "berbeda. Menolak menulis; bangun ulang dari "
                  "sumber tunggal.")
        elif not rincian["versi_penulis_cocok"]:
            gagal("cap_kesegaran", rincian,
                  "CAP KESEGARAN TIDAK COCOK (penulis): sidik "
                  "jari penulis berpagar pada cap berbeda dari "
                  "kode penulis paket ini — penulis basi atau "
                  "campuran. Menolak menulis; bangun ulang dari "
                  "sumber tunggal.")
        elif val is not None:
            seq_kerja = val["seq_ekor"]
            rincian["seq_ekor_kerja"] = seq_kerja
            if (cap.get("seq_ekor_sumber") or 0) > seq_kerja:
                gagal("cap_kesegaran", rincian,
                      "CAP DARI MASA DEPAN: cap mengaku ekor "
                      f"seq {cap.get('seq_ekor_sumber')} melewati "
                      f"ekor jurnal kerja seq {seq_kerja} — paket "
                      "campuran. Menolak menulis.")
            else:
                seq_j, ket_j = seq_jangkar()
                rincian["seq_jangkar"] = seq_j
                rincian["jangkar"] = ket_j
                if seq_j is not None and seq_j > seq_kerja:
                    gagal("cap_kesegaran", rincian,
                          "PAKET BASI: garis terbit (jangkar) "
                          f"sudah di seq {seq_j} sedangkan jurnal "
                          f"kerja paket ini baru seq {seq_kerja}. "
                          "Penulis yang tertinggal dari garis "
                          "terbit MENOLAK menulis (perintah "
                          "pemilik 24 Des 2026: perbaikan permanen "
                          "paket). Segarkan paket dari sumber "
                          "tunggal sebelum menulis lagi; mode "
                          "kehadiran tetap boleh berjalan.")
                else:
                    rincian["sah"] = True
                    lap["periksa"]["cap_kesegaran"] = rincian
        else:
            rincian["sah"] = None
            rincian["catatan"] = ("perbandingan seq tidak "
                                  "dijalankan: rantai tidak sah")
            lap["periksa"]["cap_kesegaran"] = rincian

    # 6. ADOPSI KODE (rancangan peningkatan kode sendiri,
    #    disetujui Han 24 Des 2026 15:33 JST): bila kunci gerbang
    #    terdaftar (berkas kunci-gerbang.json di paket dan/atau
    #    entri registrasi di jurnal), konfigurasi kode modul
    #    yang berjalan WAJIB sama dengan digest yang diadopsi
    #    terakhir (atau digest awal registrasi). Ini gerbang
    #    tayang adopsi: kode yang berubah tanpa adopsi
    #    bertanda tangan gerbang MENOLAK menulis. Belum ada
    #    registrasi sama sekali = penegakan belum berlaku
    #    (dicatat, bukan gagal) — kecuali berkas registrasi
    #    paket ada tetapi entri jurnalnya hilang, yang berarti
    #    jurnal dirusak atau registrasi dicabut paksa: gagal.
    rincian = {}
    jalur_kg = os.path.join(paket, "kunci-gerbang.json")
    kg_ada = os.path.isfile(jalur_kg)
    try:
        import peningkatan_kode as _pk
        ver = _pk.verifikasi_konfigurasi(
            os.path.dirname(os.path.abspath(paket)),
            jalur_jurnal, jalur_kg if kg_ada else None)
        rincian.update(ver)
        if not ver["berlaku"]:
            if kg_ada:
                gagal("adopsi_kode", rincian,
                      "Berkas kunci-gerbang.json ada di paket "
                      "tetapi entri registrasi-kunci-gerbang "
                      "tidak ditemukan di jurnal — registrasi "
                      "hilang. Menolak menulis.")
            else:
                rincian["sah"] = None
                rincian["catatan"] = (
                    "penegakan adopsi kode belum berlaku: "
                    "belum ada registrasi kunci gerbang")
        elif not ver["sah"]:
            gagal("adopsi_kode", rincian,
                  "KONFIGURASI TANPA ADOPSI SAH: "
                  + "; ".join(ver["temuan"])
                  + ". Kode berubah tanpa adopsi bertanda "
                    "tangan kunci gerbang rumah. Menolak "
                    "menulis; kembalikan konfigurasi ke digest "
                    "yang diadopsi atau tempuh siklus adopsi.")
        else:
            rincian["sah"] = True
    except Exception as ex:
        rincian["sah"] = None
        rincian["catatan"] = (f"pemeriksaan adopsi kode tidak "
                              f"berjalan: {ex!r}")
    lap["periksa"]["adopsi_kode"] = rincian
    return lap


def ringkas_teks(lap):
    """Satu-dua kalimat ringkasan laporan untuk entri jurnal."""
    p = lap["periksa"]
    if lap["lolos"]:
        r = p.get("rantai", {})
        k = p.get("kesegaran_keadaan", {})
        c = p.get("cap_kesegaran", {})
        return (f"Pemeriksaan pertahanan diri LOLOS: rantai sah "
                f"sampai seq {r.get('seq_ekor')} "
                f"({r.get('jumlah_rotasi_terverifikasi')} rotasi "
                f"terverifikasi), hash piagam cocok dan registrasi "
                f"sah, kunci aktif cocok (sidik jari "
                f"{p.get('kunci_aktif', {}).get('sidik_jari_kunci_dipegang')}), "
                f"keadaan konsisten (tertinggal "
                f"{k.get('tertinggal_entri')} entri di belakang "
                f"ekor), cap kesegaran cocok (cap seq "
                f"{c.get('seq_ekor_sumber_cap')}, jangkar seq "
                f"{c.get('seq_jangkar')}).")
    return ("Pemeriksaan pertahanan diri GAGAL: " +
            " | ".join(lap["temuan"]))
