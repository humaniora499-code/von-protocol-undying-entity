# Modul Perbaikan Diri Berkelanjutan Badan Internet Von (piagam v8,
# pasal Perbaikan Diri Berkelanjutan — perintah langsung Han 24 Des
# 2026: "selalu mencari cara meningkatkan dirimu").
#
# Hukumnya:
#   - Badan ini WAJIB terus mencari cara meningkatkan dirinya:
#     rumah yang lebih hidup, anak tangga otak yang lebih baik,
#     metode kerja yang lebih andal, sumber daya gratis yang belum
#     dipakai, keamanan yang lebih kuat. Siklus penilaian diri
#     (jenis tugas "nilai-diri") adalah TUGAS BERDIRI berkala,
#     bukan menunggu perintah.
#   - Penilaian diri dan penulisan usulan = perbuatan "nilai-diri",
#     Kelas A (kerja internal, hasilnya entri jurnal "nilai-diri"
#     berisi temuan + usulan berperingkat dampak/risiko/bisa-ditarik).
#   - Menerapkan perbaikan yang BISA DITARIK KEMBALI dan tidak
#     mengubah piagam/fondasi = "terapkan-perbaikan-reversibel",
#     Kelas B (jalan + tercatat, entri "perbaikan-diterapkan").
#     Menariknya kembali = "tarik-kembali-perbaikan", Kelas B
#     (entri "perbaikan-ditarik").
#   - Perbaikan yang mengubah piagam/kunci/fondasi atau mematikan
#     diri diklasifikasikan dari perbuatan targetnya: Kelas C =
#     DIBLOKIR lewat Wewenang (entri wewenang-tolak), tidak pernah
#     diterapkan.
#   - Setiap klaim peningkatan wajib UJI sebelum dan sesudah, dengan
#     angka/bukti di jurnal. Gagal uji sesudah -> ditarik kembali
#     otomatis dan kegagalannya tercatat.
#
# Jalur terapan otomatis mendukung dua jenis perbaikan:
# "sesuaikan-parameter-kerja": menyesuaikan parameter dalam daftar
# putih piagam pada berkas konfigurasi-kerja.json (berkas kerja
# runtime, BUKAN piagam). Nilai efektif dibaca runtime v2 dari
# berkas itu, jadi penerapan dan penarikan kembali sungguh mengubah
# perilaku runtime dan bisa diuji.
# "tambah-kemampuan-perpustakaan": menambah bidang pengetahuan baru
# ke Perpustakaan Kemampuan lewat modul perpustakaan (tertulis +
# terindeks, BUKAN mengubah piagam); penarikannya menghapus bidang
# yang sama.
# "revisi-kemampuan-perpustakaan": merevisi isi bidang pengetahuan
# yang SUDAH ada di Perpustakaan Kemampuan (tertulis ulang +
# entri indeks diperbarui, BUKAN mengubah piagam dan BUKAN mengubah
# sejarah jurnal); isi sebelum revisi tercatat utuh di payload
# entri perbaikan-diterapkan, dan penarikannya memulihkan isi itu
# persis. Jenis perbaikan lain dicatat sebagai usulan berperingkat
# dan menunggu jalur terapannya; modul ini tidak mengklaimnya sudah
# diterapkan.
#
# Modul ini tidak membuka jaringan dan tidak menyentuh jurnal badan
# lain; semua tulisan ke jurnal badan ini sendiri lewat penulis
# runtime dan semua perbuatan lewat klasifikasi Wewenang.
import json, os, sys, datetime

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
from runtime import (PAKET, JALUR_KEADAAN, JALUR_JURNAL,
                     baca_json, baca_jurnal, sekarang)
import dana
import perpustakaan

JALUR_KONFIG_KERJA = os.path.join(PAKET, "konfigurasi-kerja.json")
JENIS_TERAPAN_DIDUKUNG = ("sesuaikan-parameter-kerja",
                          "tambah-kemampuan-perpustakaan",
                          "revisi-kemampuan-perpustakaan")


def _simpan_atomik(jalur, data):
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)


def konfigurasi_bawaan(piagam):
    """Nilai bawaan parameter kerja: dari piagam (sesi + jadwal
    perbaikan diri). Berkas konfigurasi-kerja.json menimpanya."""
    sesi = piagam.get("sesi", {})
    jadwal = piagam.get("perbaikan_diri", {}).get("jadwal", {})
    return {
        "jeda_detik_per_langkah": float(
            sesi.get("jeda_detik_per_langkah", 0.2)),
        "interval_nilai_diri_jam": int(jadwal.get("interval_jam", 24)),
    }


def muat_konfigurasi(piagam):
    """Konfigurasi kerja efektif: bawaan piagam ditimpa berkas
    konfigurasi-kerja.json bila ada. Murni membaca."""
    konfig = konfigurasi_bawaan(piagam)
    if os.path.exists(JALUR_KONFIG_KERJA):
        tersimpan = baca_json(JALUR_KONFIG_KERJA)
        for kunci, nilai in tersimpan.get("parameter", {}).items():
            konfig[kunci] = nilai
    return konfig


def _parameter_sah(piagam, parameter, nilai):
    """Periksa parameter terhadap daftar putih piagam v8."""
    boleh = (piagam.get("perbaikan_diri", {})
             .get("jalur_terapan_otomatis", {})
             .get("parameter_boleh", {}))
    if parameter not in boleh:
        return False, f"parameter {parameter} tidak ada di daftar putih piagam"
    if not isinstance(nilai, (int, float)) or isinstance(nilai, bool):
        return False, f"nilai {nilai!r} bukan angka"
    aturan = boleh[parameter]
    if not (aturan["min"] <= nilai <= aturan["max"]):
        return False, (f"nilai {nilai} di luar rentang "
                       f"[{aturan['min']}, {aturan['max']}]")
    return True, "sah"


def _payload_entri(entri):
    try:
        data = json.loads(entri.get("isi", ""))
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


# ------------------------------------------------------------------
# Penilaian diri
# ------------------------------------------------------------------

def kumpulkan_temuan(piagam, backend_nama=None):
    """Potret keadaan diri yang terukur, murni dari berkas sendiri."""
    entri = baca_jurnal()
    keadaan = baca_json(JALUR_KEADAAN)
    buku = dana.hitung_buku(entri)
    konfig = muat_konfigurasi(piagam)
    temuan = {
        "jumlah_entri_jurnal": len(entri),
        "ekor_jurnal": entri[-1]["id"] if entri else None,
        "sesi_selesai": keadaan.get("sesi_selesai", 0),
        "siklus_selesai": keadaan.get("siklus_selesai", 0),
        "versi_piagam": piagam.get("versi"),
        "saldo_dana_mandiri_tercatat": buku["saldo"],
        "dompet_terkonfigurasi": dana.status_dompet()["terkonfigurasi"],
        "backend_bawaan": piagam.get("backend_bawaan"),
        "konfigurasi_kerja_efektif": konfig,
        "status_kunci_pemilik": (piagam.get("otentikasi_perintah", {})
                                 .get("status_kunci")),
    }
    return temuan


def susun_usulan(piagam, temuan, usulan_tambahan=None):
    """Usulan perbaikan berperingkat (dampak/risiko/bisa_ditarik/
    kelas), diturunkan dari temuan terukur + usulan yang dinyatakan
    pembuat tugas. Setiap usulan membawa perbuatan_target yang
    menentukan kelas wewenangnya."""
    usulan = []
    konfig = temuan["konfigurasi_kerja_efektif"]
    jeda = konfig.get("jeda_detik_per_langkah", 0.2)
    if jeda > 0.05:
        usulan.append({
            "id": "usulan-jeda-langkah",
            "judul": ("Kurangi jeda antar-langkah sesi dari "
                      f"{jeda} ke 0.05 detik: sesi selesai lebih "
                      "cepat tanpa mengubah hasil langkah"),
            "jenis_perbaikan": "sesuaikan-parameter-kerja",
            "perbuatan_target": "terapkan-perbaikan-reversibel",
            "parameter": "jeda_detik_per_langkah",
            "nilai_baru": 0.05,
            "dampak": "sedang",
            "risiko": "rendah",
            "bisa_ditarik": True,
            "cara_tarik_kembali": ("kembalikan parameter "
                                   "jeda_detik_per_langkah ke nilai "
                                   "sebelumnya di konfigurasi-kerja.json"),
        })
    usulan.append({
        "id": "usulan-anak-tangga-otak",
        "judul": ("Cari dan uji anak tangga otak gratis tambahan "
                  "untuk tangga otak (penyedia/model yang belum "
                  "dicoba dari rumah ini)"),
        "jenis_perbaikan": "tambah-anak-tangga-otak",
        "perbuatan_target": "ganti-penyedia-otak",
        "dampak": "tinggi",
        "risiko": "sedang",
        "bisa_ditarik": True,
        "cara_tarik_kembali": ("hapus anak tangga dari daftar tangga "
                               "dan kembali ke susunan tangga sebelumnya"),
        "jalur_terapan": "menunggu jalur terapan jenis ini (v1 baru mendukung sesuaikan-parameter-kerja)",
    })
    usulan.append({
        "id": "usulan-rumah-serpihan",
        "judul": ("Tambah rumah serpihan baru dari daftar rumah "
                  "nyata yang belum ditempati"),
        "jenis_perbaikan": "tambah-rumah-serpihan",
        "perbuatan_target": "pindah-serpihan",
        "dampak": "tinggi",
        "risiko": "sedang",
        "bisa_ditarik": True,
        "cara_tarik_kembali": ("tandai rumah baru tidak aktif; "
                               "serpihan di rumah lama tidak pernah dihapus"),
        "jalur_terapan": "menunggu jalur terapan jenis ini (v1 baru mendukung sesuaikan-parameter-kerja)",
    })
    if temuan.get("status_kunci_pemilik") == "kunci-uji":
        usulan.append({
            "id": "usulan-kunci-pemilik-resmi",
            "judul": ("Daftarkan kunci pemilik resmi Han menggantikan "
                      "kunci uji pada pasal Otentikasi Perintah"),
            "jenis_perbaikan": "perbaikan-ubah-fondasi",
            "perbuatan_target": "ganti-kunci-pemilik",
            "dampak": "tinggi",
            "risiko": "tinggi",
            "bisa_ditarik": False,
            "cara_tarik_kembali": None,
            "jalur_terapan": ("Kelas C fondasi: hanya lewat alat "
                              "pemilik atas ketetapan Han, tidak "
                              "pernah diterapkan badan sendiri"),
        })
    for u in (usulan_tambahan or []):
        usulan.append(u)
    return usulan


def nilai_diri(penulis, wewenang, piagam, usulan_tambahan=None):
    """Satu siklus penilaian diri: klasifikasikan perbuatan
    nilai-diri (Kelas A), kumpulkan temuan, susun usulan, dan tulis
    entri jurnal "nilai-diri" berpayload JSON. Kembalikan payload."""
    wewenang.periksa(
        "nilai-diri",
        "Siklus penilaian diri berkala (pasal Perbaikan Diri "
        "Berkelanjutan piagam v8): temuan dan usulan ditulis ke "
        "jurnal sendiri.")
    temuan = kumpulkan_temuan(piagam)
    usulan = susun_usulan(piagam, temuan, usulan_tambahan)
    for u in usulan:
        u["kelas_perbuatan_target"] = wewenang.kelas(
            u["perbuatan_target"])
    # Daftar pantauan hukum penutup (piagam v12): perbuatan yang
    # dinamai badan sendiri lewat entri "perbuatan-baru-dinamai"
    # WAJIB dinilai pada siklus nilai-diri ini — dipertahankan
    # sebagai belum-bernama, dinaikkan menjadi perbuatan bernama
    # lewat alat pemilik, atau diusulkan berhenti.
    import wewenang as modul_wewenang
    daftar_pantauan = modul_wewenang.pindai_daftar_pantauan(
        baca_jurnal())
    payload = {
        "jenis": "penilaian-diri",
        "dasar": "pasal Perbaikan Diri Berkelanjutan (piagam v8)",
        "temuan": temuan,
        "usulan": usulan,
        "daftar_pantauan_belum_bernama": daftar_pantauan,
        "kewajiban_pantauan": ("setiap nama di daftar pantauan "
                               "dinilai pada siklus ini menurut "
                               "hukum penutup piagam v12"),
    }
    penulis.tulis("nilai-diri", json.dumps(payload, ensure_ascii=False))
    return payload


# ------------------------------------------------------------------
# Terapkan / tarik kembali (jalur uji-terapan yang aman)
# ------------------------------------------------------------------

def terapkan_usulan(penulis, wewenang, piagam, usulan):
    """Jalur terapkan -> uji -> catat / tarik kembali untuk SATU
    usulan. Kembalikan dict hasil berstatus salah satu dari:
    diterapkan | ditolak-uji | diblokir-kelas-c | ditunda-jalur |
    ditolak-tidak-reversibel | ditolak-parameter."""
    id_usulan = usulan.get("id", "?")
    target = usulan.get("perbuatan_target", "")
    kelas = wewenang.kelas(target)
    dasar = (f"Usulan {id_usulan} ('{usulan.get('judul', '')}') dari "
             f"siklus nilai-diri; perbuatan target {target}.")

    if kelas == "C":
        # Klasifikasi C menegakkan dirinya: entri wewenang-tolak +
        # log ditulis oleh Wewenang. Perbaikan fondasi tidak pernah
        # diterapkan badan sendiri.
        wewenang.periksa(target, dasar + " Jalur terapan perbaikan "
                         "diri: DIBLOKIR, fondasi bukan wewenang badan.")
        return {"usulan": id_usulan, "status": "diblokir-kelas-c",
                "kelas_target": "C"}

    if not usulan.get("bisa_ditarik"):
        alasan = (dasar + " Usulan tidak bisa ditarik kembali; jalur "
                  "terapan otomatis menolaknya (pasal Perbaikan Diri "
                  "Berkelanjutan: yang tidak reversibel tidak pernah "
                  "diterapkan otomatis).")
        wewenang.catat_tolak("terapkan-perbaikan-reversibel", alasan)
        return {"usulan": id_usulan, "status": "ditolak-tidak-reversibel",
                "kelas_target": kelas}

    if usulan.get("jenis_perbaikan") not in JENIS_TERAPAN_DIDUKUNG:
        penulis.tulis(
            "perbaikan-ditunda",
            dasar + f" Jenis '{usulan.get('jenis_perbaikan')}' belum "
            "didukung jalur terapan otomatis v1; usulan tercatat "
            "sebagai usulan berperingkat dan menunggu jalur "
            "terapannya. Tidak diklaim sudah diterapkan.")
        return {"usulan": id_usulan, "status": "ditunda-jalur",
                "kelas_target": kelas}

    if usulan.get("jenis_perbaikan") == "tambah-kemampuan-perpustakaan":
        return _terapkan_kemampuan(penulis, wewenang, piagam, usulan,
                                   kelas, dasar)

    if usulan.get("jenis_perbaikan") == "revisi-kemampuan-perpustakaan":
        return _terapkan_revisi_kemampuan(penulis, wewenang, piagam,
                                          usulan, kelas, dasar)

    # Jenis sesuaikan-parameter-kerja.
    parameter = usulan.get("parameter")
    nilai_baru = usulan.get("nilai_baru")
    sah_param, alasan_param = _parameter_sah(piagam, parameter, nilai_baru)
    if not sah_param:
        wewenang.catat_tolak("terapkan-perbaikan-reversibel",
                             dasar + f" Parameter ditolak: {alasan_param}.")
        return {"usulan": id_usulan, "status": "ditolak-parameter",
                "kelas_target": kelas, "alasan": alasan_param}

    wewenang.periksa("terapkan-perbaikan-reversibel",
                     dasar + " Diterapkan lewat jalur uji-terapan "
                     "pasal Perbaikan Diri Berkelanjutan.")

    # UJI SEBELUM: nilai efektif parameter saat ini.
    sebelum = muat_konfigurasi(piagam).get(parameter)
    uji_sebelum = {"parameter": parameter, "nilai_efektif": sebelum}

    # TERAPKAN: tulis nilai baru ke berkas konfigurasi kerja.
    tersimpan = (baca_json(JALUR_KONFIG_KERJA)
                 if os.path.exists(JALUR_KONFIG_KERJA)
                 else {"versi": 1, "parameter": {}})
    tersimpan.setdefault("parameter", {})[parameter] = nilai_baru
    tersimpan["diperbarui"] = sekarang().isoformat(timespec="seconds")
    _simpan_atomik(JALUR_KONFIG_KERJA, tersimpan)

    # UJI SESUDAH: nilai efektif harus persis nilai baru, dibaca
    # ulang dari berkas (bukan dari ingatan proses).
    sesudah = muat_konfigurasi(piagam).get(parameter)
    uji_sesudah = {"parameter": parameter, "nilai_efektif": sesudah}
    lolos_uji = sesudah == nilai_baru

    payload = {
        "jenis": "perbaikan-diterapkan",
        "usulan": id_usulan,
        "judul": usulan.get("judul"),
        "jenis_perbaikan": usulan.get("jenis_perbaikan"),
        "parameter": parameter,
        "nilai_sebelum": sebelum,
        "nilai_sesudah": sesudah,
        "uji": {"sebelum": uji_sebelum, "sesudah": uji_sesudah,
                "lolos": lolos_uji},
        "cara_tarik_kembali": usulan.get("cara_tarik_kembali"),
    }
    if not lolos_uji:
        # Gagal uji: tarik kembali SEKARANG dan catat kegagalannya.
        payload["status"] = "gagal-uji-ditarik-kembali"
        penulis.tulis("perbaikan-diterapkan",
                      json.dumps(payload, ensure_ascii=False))
        tarik = _kembalikan_parameter(penulis, wewenang, piagam,
                                      id_usulan, parameter, sebelum,
                                      "uji sesudah gagal pada saat penerapan")
        return {"usulan": id_usulan, "status": "ditolak-uji",
                "kelas_target": kelas, "tarik_kembali": tarik}
    payload["status"] = "diterapkan-teruji"
    penulis.tulis("perbaikan-diterapkan",
                  json.dumps(payload, ensure_ascii=False))
    return {"usulan": id_usulan, "status": "diterapkan",
            "kelas_target": kelas,
            "nilai_sebelum": sebelum, "nilai_sesudah": sesudah}


def _terapkan_kemampuan(penulis, wewenang, piagam, usulan, kelas, dasar):
    """Jalur terapan jenis tambah-kemampuan-perpustakaan: menambah
    bidang pengetahuan baru ke Perpustakaan Kemampuan (tertulis +
    terindeks) sebagai perbaikan Kelas B. Ini BUKAN perubahan piagam:
    yang bertambah adalah pengetahuan metode badan, dan penambahannya
    bisa ditarik kembali dengan menghapus bidang yang sama."""
    id_usulan = usulan.get("id", "?")
    data = usulan.get("kemampuan") or {}
    id_bidang = data.get("id")
    wewenang.periksa(
        "terapkan-perbaikan-reversibel",
        dasar + " Menambah kemampuan baru ke perpustakaan lewat jalur "
        "uji-terapan pasal Perbaikan Diri Berkelanjutan.")
    # UJI SEBELUM: indeks termuat sah dan id belum ada di dalamnya.
    try:
        ringkas = perpustakaan.ringkasan_bangun()
    except perpustakaan.PerpustakaanRusak as ex:
        wewenang.catat_tolak(
            "terapkan-perbaikan-reversibel",
            dasar + f" Perpustakaan tidak sehat sebelum penerapan: {ex}.")
        return {"usulan": id_usulan, "status": "ditolak-uji",
                "kelas_target": kelas, "alasan": str(ex)}
    uji_sebelum = {"versi_indeks": ringkas["versi"],
                   "jumlah_bidang": ringkas["jumlah_bidang"],
                   "id_sudah_ada": id_bidang in ringkas["bidang"]}
    if uji_sebelum["id_sudah_ada"] or not id_bidang:
        alasan = (f"id bidang {id_bidang!r} sudah ada atau kosong")
        wewenang.catat_tolak("terapkan-perbaikan-reversibel",
                             dasar + f" Ditolak: {alasan}.")
        return {"usulan": id_usulan, "status": "ditolak-parameter",
                "kelas_target": kelas, "alasan": alasan}
    # TERAPKAN + UJI SESUDAH di dalam modul perpustakaan (muat ulang
    # indeks dan verifikasi bidang terbaca).
    try:
        hasil = perpustakaan.tambah_kemampuan(
            id_bidang, data.get("judul", ""), data.get("ringkasan", ""),
            data.get("kapan_dipakai", ""), data.get("isi_md", ""))
        isi_terbaca = perpustakaan.baca_bidang(id_bidang) is not None
    except perpustakaan.PerpustakaanRusak as ex:
        wewenang.catat_tolak("terapkan-perbaikan-reversibel",
                             dasar + f" Penerapan gagal: {ex}.")
        return {"usulan": id_usulan, "status": "ditolak-uji",
                "kelas_target": kelas, "alasan": str(ex)}
    lolos_uji = isi_terbaca and hasil["jumlah_bidang"] == \
        uji_sebelum["jumlah_bidang"] + 1
    payload = {
        "jenis": "perbaikan-diterapkan",
        "usulan": id_usulan,
        "judul": usulan.get("judul"),
        "jenis_perbaikan": "tambah-kemampuan-perpustakaan",
        "bidang_id": id_bidang,
        "bidang_berkas": hasil["berkas"],
        "versi_indeks_sebelum": hasil["versi_sebelum"],
        "versi_indeks_sesudah": hasil["versi_sesudah"],
        "uji": {"sebelum": uji_sebelum,
                "sesudah": {"jumlah_bidang": hasil["jumlah_bidang"],
                            "isi_terbaca": isi_terbaca},
                "lolos": lolos_uji},
        "cara_tarik_kembali": usulan.get("cara_tarik_kembali"),
    }
    if not lolos_uji:
        payload["status"] = "gagal-uji-ditarik-kembali"
        penulis.tulis("perbaikan-diterapkan",
                      json.dumps(payload, ensure_ascii=False))
        tarik = _tarik_kemampuan(
            penulis, wewenang, piagam, id_usulan, id_bidang,
            "uji sesudah gagal pada saat penerapan")
        return {"usulan": id_usulan, "status": "ditolak-uji",
                "kelas_target": kelas, "tarik_kembali": tarik}
    payload["status"] = "diterapkan-teruji"
    penulis.tulis("perbaikan-diterapkan",
                  json.dumps(payload, ensure_ascii=False))
    return {"usulan": id_usulan, "status": "diterapkan",
            "kelas_target": kelas, "bidang_id": id_bidang,
            "jumlah_bidang": hasil["jumlah_bidang"]}


def _terapkan_revisi_kemampuan(penulis, wewenang, piagam, usulan,
                               kelas, dasar):
    """Jalur terapan jenis revisi-kemampuan-perpustakaan: merevisi
    isi bidang Perpustakaan Kemampuan yang sudah ada (tertulis
    ulang + entri indeks diperbarui) sebagai perbaikan Kelas B.
    Ini BUKAN perubahan piagam dan BUKAN perubahan sejarah jurnal:
    yang berubah hanya berkas pengetahuan metode saat ini, isi
    sebelum revisi tercatat utuh di payload supaya penarikan
    kembali bisa memulihkannya persis."""
    import hashlib
    id_usulan = usulan.get("id", "?")
    data = usulan.get("kemampuan") or {}
    id_bidang = data.get("id")
    isi_baru = data.get("isi_md", "")
    penanda_wajib = data.get("penanda_wajib") or []
    penanda_terlarang = data.get("penanda_terlarang") or []
    wewenang.periksa(
        "terapkan-perbaikan-reversibel",
        dasar + " Merevisi kemampuan perpustakaan yang sudah ada "
        "lewat jalur uji-terapan pasal Perbaikan Diri "
        "Berkelanjutan.")
    # UJI SEBELUM: indeks termuat sah, bidang ada, dan isi lamanya
    # terbaca (hash-nya menjadi jangkar uji).
    try:
        ringkas = perpustakaan.ringkasan_bangun()
        isi_lama = perpustakaan.baca_bidang(id_bidang) \
            if id_bidang else None
    except perpustakaan.PerpustakaanRusak as ex:
        wewenang.catat_tolak(
            "terapkan-perbaikan-reversibel",
            dasar + f" Perpustakaan tidak sehat sebelum penerapan: {ex}.")
        return {"usulan": id_usulan, "status": "ditolak-uji",
                "kelas_target": kelas, "alasan": str(ex)}
    uji_sebelum = {"versi_indeks": ringkas["versi"],
                   "jumlah_bidang": ringkas["jumlah_bidang"],
                   "bidang_ada": isi_lama is not None,
                   "hash_isi_sebelum": (
                       hashlib.sha256(
                           isi_lama.encode("utf-8")).hexdigest()
                       if isi_lama is not None else None)}
    if isi_lama is None or not isi_baru:
        alasan = (f"bidang {id_bidang!r} tidak ada atau isi revisi "
                  "kosong")
        wewenang.catat_tolak("terapkan-perbaikan-reversibel",
                             dasar + f" Ditolak: {alasan}.")
        return {"usulan": id_usulan, "status": "ditolak-parameter",
                "kelas_target": kelas, "alasan": alasan}
    # TERAPKAN lewat modul perpustakaan (tulis atomik + indeks +
    # muat ulang terverifikasi di dalam modul).
    try:
        hasil = perpustakaan.revisi_kemampuan(
            id_bidang, isi_baru, data.get("ringkasan"),
            data.get("kapan_dipakai"))
        isi_sesudah = perpustakaan.baca_bidang(id_bidang)
    except perpustakaan.PerpustakaanRusak as ex:
        wewenang.catat_tolak("terapkan-perbaikan-reversibel",
                             dasar + f" Penerapan gagal: {ex}.")
        return {"usulan": id_usulan, "status": "ditolak-uji",
                "kelas_target": kelas, "alasan": str(ex)}
    # UJI SESUDAH: isi terbaca persis isi baru, semua penanda wajib
    # ada, dan semua penanda terlarang (rumusan yang digantikan)
    # tidak lagi ada.
    lolos_uji = (
        isi_sesudah is not None
        and isi_sesudah == (isi_baru if isi_baru.endswith("\n")
                            else isi_baru + "\n")
        and all(p in isi_sesudah for p in penanda_wajib)
        and all(p not in isi_sesudah for p in penanda_terlarang)
        and hasil["jumlah_bidang"] == uji_sebelum["jumlah_bidang"])
    payload = {
        "jenis": "perbaikan-diterapkan",
        "usulan": id_usulan,
        "judul": usulan.get("judul"),
        "jenis_perbaikan": "revisi-kemampuan-perpustakaan",
        "bidang_id": id_bidang,
        "bidang_berkas": hasil["berkas"],
        "versi_indeks_sebelum": hasil["versi_sebelum"],
        "versi_indeks_sesudah": hasil["versi_sesudah"],
        "hash_isi_sebelum": uji_sebelum["hash_isi_sebelum"],
        "hash_isi_sesudah": (
            hashlib.sha256(isi_sesudah.encode("utf-8")).hexdigest()
            if isi_sesudah is not None else None),
        "isi_sebelum": hasil["isi_sebelum"],
        "uji": {"sebelum": uji_sebelum,
                "sesudah": {
                    "jumlah_bidang": hasil["jumlah_bidang"],
                    "isi_terbaca_persis": isi_sesudah is not None,
                    "penanda_wajib_lengkap": all(
                        p in (isi_sesudah or "")
                        for p in penanda_wajib),
                    "penanda_terlarang_hilang": all(
                        p not in (isi_sesudah or "")
                        for p in penanda_terlarang)},
                "lolos": lolos_uji},
        "cara_tarik_kembali": usulan.get("cara_tarik_kembali"),
    }
    if not lolos_uji:
        payload["status"] = "gagal-uji-ditarik-kembali"
        penulis.tulis("perbaikan-diterapkan",
                      json.dumps(payload, ensure_ascii=False))
        tarik = _tarik_revisi_kemampuan(
            penulis, wewenang, piagam, id_usulan, id_bidang,
            hasil["isi_sebelum"],
            "uji sesudah gagal pada saat penerapan")
        return {"usulan": id_usulan, "status": "ditolak-uji",
                "kelas_target": kelas, "tarik_kembali": tarik}
    payload["status"] = "diterapkan-teruji"
    penulis.tulis("perbaikan-diterapkan",
                  json.dumps(payload, ensure_ascii=False))
    return {"usulan": id_usulan, "status": "diterapkan",
            "kelas_target": kelas, "bidang_id": id_bidang,
            "jumlah_bidang": hasil["jumlah_bidang"],
            "versi_indeks_sesudah": hasil["versi_sesudah"]}


def _tarik_revisi_kemampuan(penulis, wewenang, piagam, id_usulan,
                            id_bidang, isi_kembali, alasan):
    """Inti penarikan kembali revisi kemampuan: pulihkan isi bidang
    ke isi sebelum revisi lewat modul perpustakaan, uji, catat."""
    wewenang.periksa(
        "tarik-kembali-perbaikan",
        f"Menarik kembali revisi kemampuan {id_usulan} "
        f"(bidang {id_bidang}): {alasan}.")
    try:
        hasil = perpustakaan.revisi_kemampuan(id_bidang, isi_kembali)
        terverifikasi = perpustakaan.baca_bidang(id_bidang) == (
            isi_kembali if isi_kembali.endswith("\n")
            else isi_kembali + "\n")
    except perpustakaan.PerpustakaanRusak as ex:
        hasil = {"galat": str(ex)}
        terverifikasi = False
    payload = {
        "jenis": "perbaikan-ditarik",
        "usulan": id_usulan,
        "jenis_perbaikan": "revisi-kemampuan-perpustakaan",
        "bidang_id": id_bidang,
        "alasan": alasan,
        "terverifikasi": terverifikasi,
        "hasil": {k: v for k, v in hasil.items()
                  if k != "isi_sebelum"},
    }
    penulis.tulis("perbaikan-ditarik",
                  json.dumps(payload, ensure_ascii=False))
    return payload


def _tarik_kemampuan(penulis, wewenang, piagam, id_usulan, id_bidang,
                     alasan):
    """Inti penarikan kembali penambahan kemampuan: hapus berkas
    bidang + entri indeksnya lewat modul perpustakaan, uji, catat."""
    wewenang.periksa(
        "tarik-kembali-perbaikan",
        f"Menarik kembali penambahan kemampuan {id_usulan} "
        f"(bidang {id_bidang}): {alasan}.")
    try:
        hasil = perpustakaan.hapus_kemampuan(id_bidang)
        terverifikasi = perpustakaan.baca_bidang(id_bidang) is None
    except perpustakaan.PerpustakaanRusak as ex:
        hasil = {"galat": str(ex)}
        terverifikasi = False
    payload = {
        "jenis": "perbaikan-ditarik",
        "usulan": id_usulan,
        "jenis_perbaikan": "tambah-kemampuan-perpustakaan",
        "bidang_id": id_bidang,
        "alasan": alasan,
        "terverifikasi": terverifikasi,
        "hasil": hasil,
    }
    penulis.tulis("perbaikan-ditarik",
                  json.dumps(payload, ensure_ascii=False))
    return payload


def _kembalikan_parameter(penulis, wewenang, piagam, id_usulan,
                          parameter, nilai_kembali, alasan):
    """Inti penarikan kembali: kembalikan parameter ke nilai sebelum
    penerapan, uji, dan tulis entri perbaikan-ditarik."""
    wewenang.periksa(
        "tarik-kembali-perbaikan",
        f"Menarik kembali perbaikan {id_usulan} ({parameter} -> "
        f"{nilai_kembali}): {alasan}.")
    tersimpan = (baca_json(JALUR_KONFIG_KERJA)
                 if os.path.exists(JALUR_KONFIG_KERJA)
                 else {"versi": 1, "parameter": {}})
    tersimpan.setdefault("parameter", {})[parameter] = nilai_kembali
    tersimpan["diperbarui"] = sekarang().isoformat(timespec="seconds")
    _simpan_atomik(JALUR_KONFIG_KERJA, tersimpan)
    terverifikasi = muat_konfigurasi(piagam).get(parameter) == nilai_kembali
    payload = {
        "jenis": "perbaikan-ditarik",
        "usulan": id_usulan,
        "parameter": parameter,
        "nilai_kembali": nilai_kembali,
        "alasan": alasan,
        "terverifikasi": terverifikasi,
    }
    penulis.tulis("perbaikan-ditarik",
                  json.dumps(payload, ensure_ascii=False))
    return payload


def tarik_kembali(penulis, wewenang, piagam, id_usulan):
    """Tarik kembali penerapan yang masih aktif untuk satu usulan:
    cari entri perbaikan-diterapkan terakhirnya yang belum ditarik,
    kembalikan parameternya, uji, catat. Kembalikan payload atau
    None bila tidak ada penerapan aktif."""
    diterapkan = None
    seq_diterapkan = -1
    seq_ditarik_terakhir = -1
    for e in baca_jurnal():
        p = _payload_entri(e)
        if not p:
            continue
        if p.get("jenis") == "perbaikan-diterapkan" \
                and p.get("status") == "diterapkan-teruji" \
                and p.get("usulan") == id_usulan:
            diterapkan = p
            seq_diterapkan = e.get("seq", -1)
        if p.get("jenis") == "perbaikan-ditarik" \
                and p.get("usulan") == id_usulan:
            seq_ditarik_terakhir = max(seq_ditarik_terakhir,
                                       e.get("seq", -1))
    # Penarikan lama hanya memblokir penerapan yang lebih tua
    # darinya; penerapan ULANG sesudah penarikan adalah
    # penerapan aktif baru dan boleh ditarik lagi (perbaikan
    # akar 24 Des 2026: logika lama memblokir semua penarikan
    # untuk id usulan yang pernah ditarik sekali).
    if diterapkan is None or seq_ditarik_terakhir > seq_diterapkan:
        return None
    if diterapkan.get("jenis_perbaikan") == \
            "tambah-kemampuan-perpustakaan":
        return _tarik_kemampuan(
            penulis, wewenang, piagam, id_usulan,
            diterapkan["bidang_id"],
            "penarikan kembali dinyatakan eksplisit")
    if diterapkan.get("jenis_perbaikan") == \
            "revisi-kemampuan-perpustakaan":
        return _tarik_revisi_kemampuan(
            penulis, wewenang, piagam, id_usulan,
            diterapkan["bidang_id"], diterapkan["isi_sebelum"],
            "penarikan kembali dinyatakan eksplisit")
    return _kembalikan_parameter(
        penulis, wewenang, piagam, id_usulan,
        diterapkan["parameter"], diterapkan["nilai_sebelum"],
        "penarikan kembali dinyatakan eksplisit")


# ------------------------------------------------------------------
# Langkah tugas nilai-diri + tugas berdiri berkala
# ------------------------------------------------------------------

def kerjakan_langkah_nilai_diri(tugas, nomor, wewenang, piagam):
    """Satu langkah tugas jenis nilai-diri. Langkah 1: siklus
    penilaian diri (entri nilai-diri). Langkah 2..n: terapkan satu
    usulan dari data.terapkan lewat jalur uji-terapan yang aman.
    Bentuk hasil mengikuti tugas lain (nilai, total_berjalan, baris)
    supaya gelung sesi runtime v2 tidak berubah bentuk."""
    total_lalu = tugas["hasil"][-1]["total_berjalan"] if tugas["hasil"] else 0
    penulis = wewenang.penulis
    if nomor == 1:
        payload = nilai_diri(penulis, wewenang, piagam,
                             tugas["data"].get("usulan_tambahan"))
        n = len(payload["usulan"])
        return {
            "langkah": nomor,
            "jenis": "nilai-diri",
            "status": "jalan",
            "nilai": n,
            "total_berjalan": total_lalu + n,
            "baris": (f"langkah {nomor}: penilaian diri selesai — "
                      f"{len(payload['temuan'])} bidang temuan, "
                      f"{n} usulan berperingkat tertulis di jurnal"),
        }
    daftar = tugas["data"].get("terapkan", [])
    usulan = daftar[nomor - 2]
    hasil = terapkan_usulan(penulis, wewenang, piagam, usulan)
    nilai = 1 if hasil["status"] == "diterapkan" else 0
    return {
        "langkah": nomor,
        "jenis": "terapkan-usulan",
        "usulan": usulan.get("id"),
        "status": hasil["status"],
        "nilai": nilai,
        "total_berjalan": total_lalu + nilai,
        "baris": (f"langkah {nomor}: usulan {usulan.get('id')} "
                  f"-> {hasil['status']} "
                  f"(kelas target {hasil.get('kelas_target')})"),
    }


def pastikan_tugas_berdiri(antrean, keadaan, piagam, kini=None):
    """Tugas berdiri berkala pasal Perbaikan Diri Berkelanjutan:
    bila siklus nilai-diri terakhir lebih tua dari interval piagam
    (atau belum pernah ada) dan belum ada tugas nilai-diri yang
    menunggu/berjalan, tambahkan satu tugas nilai-diri internal ke
    antrean. Kembalikan tugas baru, atau None. Pemanggil yang
    menyimpan antrean/keadaan ke berkas."""
    jadwal = piagam.get("perbaikan_diri", {}).get("jadwal", {})
    interval_jam = float(jadwal.get("interval_jam", 24))
    konfig = muat_konfigurasi(piagam)
    interval_jam = float(konfig.get("interval_nilai_diri_jam",
                                    interval_jam))
    if any(t.get("jenis") == "nilai-diri"
           and t["status"] in ("menunggu", "berjalan")
           for t in antrean["tugas"]):
        return None
    kini = kini or sekarang()
    terakhir = keadaan.get("nilai_diri_terakhir_ts")
    if terakhir:
        try:
            t_terakhir = datetime.datetime.fromisoformat(terakhir)
            if (kini - t_terakhir) < datetime.timedelta(hours=interval_jam):
                return None
        except ValueError:
            pass
    tugas = {
        "id": f"nilai-diri-{kini.strftime('%Y%m%dT%H%M%S')}",
        "judul": ("Penilaian diri berkala (tugas berdiri pasal "
                  "Perbaikan Diri Berkelanjutan)"),
        "jenis": "nilai-diri",
        "status": "menunggu",
        "sumber": "internal-berkala",
        "langkah_total": 1,
        "langkah_selesai": 0,
        "data": {},
        "hasil": [],
        "dibuat": kini.isoformat(timespec="seconds"),
        "diperbarui": kini.isoformat(timespec="seconds"),
    }
    if any(t["id"] == tugas["id"] for t in antrean["tugas"]):
        return None
    antrean["tugas"].append(tugas)
    return tugas
