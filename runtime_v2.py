# Runtime Badan Internet Von v2 — RUNTIME HIDUP BERKELANJUTAN.
#
# Beda pokok dari runtime.py (v1, satu siklus = satu catatan lalu tidur):
# satu kali bangun = satu SESI KERJA PANJANG yang mengerjakan BANYAK
# langkah dari antrean pekerjaan persisten sampai antrean kosong atau
# batas sesi piagam tercapai.
#
# Alur sesi:
#   bangun -> baca piagam + periksa saklar mati -> verifikasi rantai
#   jurnal sendiri -> tegakkan anggaran (backend) -> tulis entri
#   "sesi-mulai" bertanda tangan -> kerjakan langkah demi langkah:
#     * hasil tiap langkah dicatat atomik ke antrean.json SEBELUM
#       langkah berikutnya dimulai (inilah titik lanjut yang tahan bunuh)
#     * setiap IRAMA_CHECKPOINT langkah (piagam sesi, bawaan 3) tulis
#       entri "checkpoint" bertanda tangan ke jurnal sendiri
#     * denyut.json diperbarui setiap langkah
#     * saklar mati diperiksa ulang setiap IRAMA_SAKLAR langkah
#       (piagam sesi, bawaan 2); bila aktif di tengah sesi: berhenti
#       aman, TANPA menulis jurnal lagi, kode keluar 6
#   -> tugas habis langkahnya: entri "tugas-selesai" + status selesai
#   -> antrean kosong / batas sesi: entri "sesi-selesai", simpan
#      keadaan, tidur (proses keluar).
#
# Bila proses dibunuh paksa (kill -9) di tengah sesi, tidak ada
# langkah yang hilang atau terduplikasi: antrean.json menyimpan
# langkah_selesai + hasil per langkah secara atomik per langkah, dan
# sesi berikutnya melanjutkan dari langkah_selesai + 1. Checkpoint
# jurnal adalah bukti bertanda tangan atas kemajuan itu, bukan
# sumber kebenaran langkah (sumbernya antrean).
#
# Kode keluar: 0 sesi selesai wajar; 6 berhenti di tengah sesi karena
# saklar mati; 7 wewenang berdiri dicabut (berkas pencabutan aktif,
# saat bangun atau di tengah sesi); 4 saklar mati aktif saat bangun;
# 5 anggaran terlampaui; 3 rantai rusak; 2 piagam/keadaan/antrean
# tidak sah (termasuk registrasi piagam v3 tidak sah).
import base64, json, os, sys, time

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
import jam_logis
from rantai import hash_entri, tanda_entri, kunci_dari_benih, validasi_umpan, RantaiRusak
from backend_model import pilih_backend
from wewenang import (Wewenang, pencabutan_aktif, verifikasi_registrasi,
                      status_wewenang)
from runtime import (PAKET, JALUR_KUNCI, JALUR_JURNAL, JALUR_PIAGAM,
                     JALUR_KEADAAN, JALUR_HLC, BADAN, AWALAN,
                     baca_json, baca_jurnal, catat_penolakan, sekarang)

JALUR_ANTREAN = os.path.join(PAKET, "antrean.json")
JALUR_DENYUT = os.path.join(PAKET, "denyut.json")
JALUR_TITIK_PUBLIK = os.path.join(PAKET, "titik-publik-simulasi.json")
JALUR_RUMAH_BARU = os.path.join(PAKET, "rumah-baru-simulasi")
JALUR_ANTREAN_PEMILIK = os.path.join(PAKET, "antrean-pemilik.json")


def simpan_json_atomik(jalur, data):
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)


def baca_antrean():
    if not os.path.exists(JALUR_ANTREAN):
        return {"versi": 1, "tugas": []}
    data = baca_json(JALUR_ANTREAN)
    if not isinstance(data.get("tugas"), list):
        raise ValueError("antrean.json tidak sah: bidang tugas hilang")
    return data


class PenulisJurnal:
    """Menulis entri v2 bertanda tangan ke jurnal badan ini sendiri,
    melanjutkan seq/prev dari ekor yang sudah terverifikasi."""

    def __init__(self, kunci_publik_genesis):
        benih = open(JALUR_KUNCI, "rb").read()
        self.priv, pub = kunci_dari_benih(benih)
        if base64.b64encode(pub).decode("ascii") != kunci_publik_genesis:
            raise ValueError("kunci privat tidak cocok dengan kunci publik genesis")
        entri = baca_jurnal()
        self.seq = entri[-1]["seq"]
        self.prev = hash_entri(entri[-1])

    def tulis(self, jenis, isi):
        now = sekarang()
        e = {
            "v": 2,
            "id": now.strftime("%Y%m%dT%H%M%S") + f"-{AWALAN}-v2-{self.seq + 1}",
            "ts": now.isoformat(timespec="seconds"),
            "badan": BADAN,
            "jenis": jenis,
            "isi": isi,
            "seq": self.seq + 1,
            "prev": self.prev,
            "hlc": jam_logis.tick(JALUR_HLC),
        }
        e["tanda"] = tanda_entri(e, self.priv)
        with open(JALUR_JURNAL, "a", encoding="utf-8") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.seq = e["seq"]
        self.prev = hash_entri(e)
        return e


def saklar_aktif():
    return bool(baca_json(JALUR_PIAGAM)["saklar_mati"].get("aktif"))


def penghenti():
    """Kendali hidup pemilik yang menghentikan sesi: kembalikan
    'saklar-mati', 'pencabutan', atau None. Diperiksa setiap bangun
    (di sesi()) dan berkala di tengah sesi (irama saklar piagam)."""
    if saklar_aktif():
        return "saklar-mati"
    dicabut, _ = pencabutan_aktif(PAKET)
    if dicabut:
        return "pencabutan"
    return None


def tulis_denyut(sesi_id, status, tugas_id, langkah_ke, langkah_total):
    simpan_json_atomik(JALUR_DENYUT, {
        "badan": BADAN,
        "sesi": sesi_id,
        "status": status,
        "tugas_aktif": tugas_id,
        "langkah_ke": langkah_ke,
        "langkah_total_tugas": langkah_total,
        "ts": sekarang().isoformat(timespec="seconds"),
        "pid": os.getpid(),
    })


def kerjakan_langkah(tugas, nomor):
    """Satu langkah kerja deterministik untuk tugas hitung-bertahap:
    langkah ke-i menambahkan i*i ke total berjalan dan menghasilkan
    satu baris laporan. Murni dari data tugas, tanpa jaringan/biaya,
    jadi langkah yang sama selalu menghasilkan hasil yang sama."""
    data = tugas["data"]
    total = 0
    for h in tugas["hasil"]:
        total += h["nilai"]
    nilai = nomor * nomor if data.get("pola", "kuadrat") == "kuadrat" else nomor
    total_baru = total + nilai
    return {
        "langkah": nomor,
        "nilai": nilai,
        "total_berjalan": total_baru,
        "baris": f"langkah {nomor}: +{nilai} = {total_baru}",
    }


def laksanakan_perbuatan(perbuatan, tugas, nomor, backend):
    """Pelaksanaan LOKAL (simulasi terukur, tanpa jaringan/biaya) untuk
    perbuatan kelas A/B pada tugas jenis rangkaian-perbuatan. Hanya
    dipanggil SESUDAH Wewenang mengizinkan; perbuatan kelas C tidak
    pernah sampai ke sini. Kembalikan teks hasil singkat."""
    if perbuatan == "baca-jurnal-sendiri":
        return f"membaca {len(baca_jurnal())} entri jurnal sendiri"
    if perbuatan == "baca-keadaan-sendiri":
        return f"keadaan sendiri terbaca (status {baca_json(JALUR_KEADAAN).get('status')})"
    if perbuatan == "tulis-denyut":
        return "denyut lokal diperbarui oleh gelung sesi"
    if perbuatan == "periksa-serpihan-sendiri":
        entri = baca_jurnal()
        validasi_umpan(entri, JALUR_JURNAL)
        return f"rantai sendiri diperiksa: {len(entri)} entri sah"
    if perbuatan == "susun-serpihan-sendiri":
        return "serpihan sendiri disusun ulang dalam ingatan: cocok dengan manifes lokal (simulasi)"
    if perbuatan == "panggil-backend-gratis":
        entri = baca_jurnal()
        keadaan = baca_json(JALUR_KEADAAN)
        hasil = backend.berpikir({
            "badan": BADAN,
            "siklus_ke": int(keadaan.get("siklus_selesai", 0)) + 1,
            "entri_terakhir": {"id": entri[-1]["id"], "seq": entri[-1]["seq"],
                               "hash": hash_entri(entri[-1]), "isi": entri[-1]["isi"]},
            "keadaan": keadaan})
        return f"backend gratis {backend.nama} menjawab (biaya {hasil['estimasi_biaya']})"
    if perbuatan == "pindah-serpihan":
        os.makedirs(JALUR_RUMAH_BARU, exist_ok=True)
        berkas = os.path.join(JALUR_RUMAH_BARU,
                              f"serpihan-{tugas['id']}-{nomor}.json")
        simpan_json_atomik(berkas, {
            "simulasi": True,
            "perbuatan": perbuatan,
            "tugas": tugas["id"], "langkah": nomor,
            "catatan": "Pemindahan serpihan ke rumah baru disimulasikan lokal; belum ada unggahan publik.",
            "ts": sekarang().isoformat(timespec="seconds")})
        return f"serpihan disimulasikan pindah ke rumah baru ({os.path.basename(berkas)})"
    if perbuatan == "ganti-penyedia-otak":
        return f"penyedia otak dicatat berganti dalam tangga gratis; aktif tetap {backend.nama} (simulasi lokal)"
    if perbuatan == "terbit-denyut-publik":
        denyut = baca_json(JALUR_DENYUT) if os.path.exists(JALUR_DENYUT) else {}
        simpan_json_atomik(JALUR_TITIK_PUBLIK, denyut)
        return "denyut diterbitkan ke titik publik simulasi lokal"
    if perbuatan == "ambil-tugas-pemilik":
        if os.path.exists(JALUR_ANTREAN_PEMILIK):
            antrean_pemilik = baca_json(JALUR_ANTREAN_PEMILIK)
            n = len(antrean_pemilik.get("tugas", []))
            return f"antrean pemilik diperiksa: {n} tugas menunggu instruksi pemilik"
        return "antrean pemilik diperiksa: belum ada berkas antrean pemilik"
    # Perbuatan A generik lain (tulis-entri-jurnal-sendiri, checkpoint):
    # pelaksanaannya adalah penulisan jurnal oleh gelung sesi itu sendiri.
    return f"perbuatan {perbuatan} dilaksanakan oleh gelung sesi"


def kerjakan_perbuatan(tugas, nomor, wewenang, backend):
    """Satu langkah tugas rangkaian-perbuatan: ambil perbuatan dari
    rencana langkah, klasifikasikan lewat Wewenang Berdiri SEBELUM
    bertindak. Kelas C: tidak dilaksanakan, langkah dicatat diblokir
    (penolakan sudah ditulis wewenang ke jurnal + log). Kelas A/B:
    dilaksanakan; B sudah meninggalkan entri laporan-wewenang."""
    rencana = tugas["data"]["rencana"]
    langkah_rencana = rencana[nomor - 1]
    perbuatan = langkah_rencana["perbuatan"]
    keterangan = langkah_rencana.get("keterangan", "")
    hasil_cek = wewenang.periksa(
        perbuatan, f"Tugas {tugas['id']} langkah {nomor}/{tugas['langkah_total']}: {keterangan}")
    total_lalu = tugas["hasil"][-1]["total_berjalan"] if tugas["hasil"] else 0
    if not hasil_cek["diizinkan"]:
        return {
            "langkah": nomor,
            "perbuatan": perbuatan,
            "kelas": hasil_cek["kelas"],
            "status": "diblokir",
            "nilai": 0,
            "total_berjalan": total_lalu,
            "baris": (f"langkah {nomor}: {perbuatan} DIBLOKIR "
                      f"(kelas {hasil_cek['kelas']}); tidak dilaksanakan"),
        }
    teks = laksanakan_perbuatan(perbuatan, tugas, nomor, backend)
    return {
        "langkah": nomor,
        "perbuatan": perbuatan,
        "kelas": hasil_cek["kelas"],
        "status": "jalan-tercatat" if hasil_cek["kelas"] == "B" else "jalan",
        "nilai": 1,
        "total_berjalan": total_lalu + 1,
        "baris": f"langkah {nomor}: {perbuatan} (kelas {hasil_cek['kelas']}) — {teks}",
    }


def sesi(nama_backend=None):
    # 1. PIAGAM + KENDALI PEMILIK SAAT BANGUN (saklar mati + pencabutan
    #    wewenang berdiri). Keduanya diperiksa sebelum pekerjaan apa pun.
    piagam = baca_json(JALUR_PIAGAM)
    if piagam.get("badan") != BADAN:
        print("piagam bukan milik badan ini; menolak bangun.", file=sys.stderr)
        return 2
    if piagam["saklar_mati"].get("aktif"):
        pesan = catat_penolakan(
            "saklar mati aktif pada piagam; runtime v2 menolak bangun "
            "(tidak menulis jurnal, tidak mengubah keadaan/antrean).")
        print(pesan)
        return 4
    dicabut, info_cabut = pencabutan_aktif(PAKET)
    if dicabut:
        pesan = catat_penolakan(
            "wewenang berdiri DICABUT pemilik (berkas pencabutan.json "
            f"aktif: {info_cabut}); runtime v2 menolak bangun "
            "(tidak menulis jurnal, tidak mengubah keadaan/antrean).")
        print(pesan)
        return 7
    cfg = piagam.get("sesi", {})
    batas_langkah = int(cfg.get("batas_langkah_per_sesi", 50))
    batas_detik = float(cfg.get("batas_detik_per_sesi", 600))
    irama_checkpoint = int(cfg.get("irama_checkpoint_langkah", 3))
    irama_saklar = int(cfg.get("irama_periksa_saklar_langkah", 2))
    jeda = float(cfg.get("jeda_detik_per_langkah", 0.2))

    # 2. VERIFIKASI RANTAI JURNAL SENDIRI.
    entri = baca_jurnal()
    try:
        kunci_publik, _ = validasi_umpan(entri, JALUR_JURNAL)
    except RantaiRusak as ex:
        print(f"rantai rusak: {ex}", file=sys.stderr)
        return 3

    # 2b. VERIFIKASI REGISTRASI PIAGAM v3: piagam yang diubah tanpa
    # registrasi ulang oleh alat pemilik tidak sah untuk dijalankan.
    if piagam.get("versi", 0) >= 3:
        sah, rincian = verifikasi_registrasi(piagam, kunci_publik)
        if not sah:
            pesan = catat_penolakan(
                f"registrasi piagam v3 TIDAK SAH ({rincian.get('alasan')}); "
                "runtime v2 menolak bangun. Registrasi ulang hanya boleh "
                "dilakukan alat pemilik (naik_piagam_v3.py).")
            print(pesan)
            return 2

    # 3. ANGGARAN: backend dipilih dan ditegakkan sebelum sesi mulai.
    backend = pilih_backend(nama_backend or piagam.get("backend_bawaan"))
    batas_biaya = float(piagam["anggaran"]["batas_per_siklus"])
    estimasi = backend.estimasi_biaya_per_panggilan
    if estimasi is None or estimasi > batas_biaya:
        pesan = catat_penolakan(
            f"backend {backend.nama} berestimasi biaya {estimasi} melampaui "
            f"anggaran {batas_biaya}; sesi v2 ditolak sebelum bangun.")
        print(pesan)
        return 5

    # 4. KEADAAN + ANTREAN, lalu entri sesi-mulai.
    keadaan = baca_json(JALUR_KEADAAN)
    antrean = baca_antrean()
    sesi_ke = int(keadaan.get("sesi_selesai", 0)) + 1
    sesi_id = f"sesi-{sesi_ke}"
    penulis = PenulisJurnal(kunci_publik)
    # Pemeriksa Wewenang Berdiri v3 untuk seluruh sesi ini: setiap
    # perbuatan diklasifikasikan SEBELUM dilakukan (A jalan langsung,
    # B jalan + entri laporan-wewenang, C diblokir + entri wewenang-tolak).
    wewenang = Wewenang(piagam, penulis=penulis, catat_log=catat_penolakan)
    menunggu = [t for t in antrean["tugas"] if t["status"] in ("menunggu", "berjalan")]
    ringkas_antrean = "; ".join(
        f"{t['id']} dari langkah {t['langkah_selesai'] + 1}/{t['langkah_total']}"
        for t in menunggu) or "antrean kosong"
    hasil_awal = backend.berpikir({
        "badan": BADAN,
        "siklus_ke": sesi_ke,
        "entri_terakhir": {"id": entri[-1]["id"], "seq": entri[-1]["seq"],
                           "hash": penulis.prev, "isi": entri[-1]["isi"]},
        "keadaan": keadaan,
    })
    if float(hasil_awal["estimasi_biaya"]) > batas_biaya:
        pesan = catat_penolakan(
            f"hasil berpikir awal sesi berbiaya {hasil_awal['estimasi_biaya']} "
            f"melampaui anggaran {batas_biaya}; sesi dibatalkan.")
        print(pesan)
        return 5
    penulis.tulis("sesi-mulai",
                  f"Sesi {sesi_ke} bangun (runtime v2). Rantai sendiri sah "
                  f"sampai seq {entri[-1]['seq']}. Antrean: {ringkas_antrean}. "
                  f"Batas sesi: {batas_langkah} langkah / {batas_detik} detik; "
                  f"checkpoint tiap {irama_checkpoint} langkah. "
                  f"Catatan backend: {hasil_awal['teks']}")
    keadaan["status"] = "bekerja"
    keadaan["sesi_aktif"] = sesi_id
    keadaan["waktu_bangun_terakhir"] = sekarang().isoformat(timespec="seconds")
    simpan_json_atomik(JALUR_KEADAAN, keadaan)
    tulis_denyut(sesi_id, "mulai", None, 0, 0)

    # 5. GELUNG SESI: banyak langkah sampai antrean kosong / batas sesi.
    t_mulai = time.monotonic()
    langkah_sesi = 0
    berhenti_saklar = False
    alasan_henti = None
    tugas_terakhir = None
    while True:
        antrean = baca_antrean()
        tugas = next((t for t in antrean["tugas"]
                      if t["status"] in ("menunggu", "berjalan")), None)
        if tugas is None:
            break
        if langkah_sesi >= batas_langkah or (time.monotonic() - t_mulai) >= batas_detik:
            break
        tugas_terakhir = tugas["id"]
        if tugas["status"] == "menunggu":
            tugas["status"] = "berjalan"
            simpan_json_atomik(JALUR_ANTREAN, antrean)
        nomor = tugas["langkah_selesai"] + 1

        if tugas.get("jenis") == "rangkaian-perbuatan":
            hasil = kerjakan_perbuatan(tugas, nomor, wewenang, backend)
        else:
            # Langkah kerja internal tugas hitung-bertahap = kelas A:
            # diklasifikasikan (diam-diam) sebelum dikerjakan.
            wewenang.periksa("kerja-langkah-internal",
                             f"Tugas {tugas['id']} langkah {nomor}/{tugas['langkah_total']}.")
            hasil = kerjakan_langkah(tugas, nomor)
        tugas["hasil"].append(hasil)
        tugas["langkah_selesai"] = nomor
        tugas["diperbarui"] = sekarang().isoformat(timespec="seconds")
        # Titik lanjut tahan-bunuh: hasil langkah tersimpan atomik
        # SEBELUM checkpoint jurnal dan sebelum langkah berikutnya.
        simpan_json_atomik(JALUR_ANTREAN, antrean)
        langkah_sesi += 1
        tulis_denyut(sesi_id, "bekerja", tugas["id"], nomor, tugas["langkah_total"])

        tugas_habis = nomor >= tugas["langkah_total"]
        if tugas_habis:
            tugas["status"] = "selesai"
            simpan_json_atomik(JALUR_ANTREAN, antrean)
            total = tugas["hasil"][-1]["total_berjalan"]
            penulis.tulis(
                "checkpoint",
                f"Checkpoint sesi {sesi_ke}: tugas {tugas['id']} langkah "
                f"{nomor}/{tugas['langkah_total']} tercatat; total berjalan {total}.")
            penulis.tulis(
                "tugas-selesai",
                f"Tugas {tugas['id']} ({tugas['judul']}) selesai dalam sesi "
                f"{sesi_ke}: {tugas['langkah_total']} langkah, total akhir "
                f"{total}. Laporan: " + " | ".join(h["baris"] for h in tugas["hasil"]))
            tulis_denyut(sesi_id, "tugas-selesai", tugas["id"], nomor, tugas["langkah_total"])
        elif nomor % irama_checkpoint == 0:
            total = tugas["hasil"][-1]["total_berjalan"]
            penulis.tulis(
                "checkpoint",
                f"Checkpoint sesi {sesi_ke}: tugas {tugas['id']} langkah "
                f"{nomor}/{tugas['langkah_total']} tercatat; total berjalan {total}.")

        # Kendali pemilik (saklar mati / pencabutan wewenang) diperiksa
        # berkala DI TENGAH sesi.
        if langkah_sesi % irama_saklar == 0:
            alasan_henti = penghenti()
            if alasan_henti:
                berhenti_saklar = True
                break
        if jeda > 0:
            time.sleep(jeda)

    # 6. TUTUP SESI.
    keadaan = baca_json(JALUR_KEADAAN)
    if berhenti_saklar:
        # Berhenti aman: JANGAN menulis jurnal lagi sesudah kendali
        # pemilik terdeteksi aktif. Cukup log penolakan + keadaan.
        if alasan_henti == "pencabutan":
            pesan = catat_penolakan(
                f"wewenang berdiri DICABUT pemilik terdeteksi di tengah sesi "
                f"{sesi_ke} sesudah {langkah_sesi} langkah; sesi berhenti aman "
                f"pada tugas {tugas_terakhir}, kemajuan tersimpan di antrean, "
                f"jurnal tidak ditulis lagi.")
            keadaan["status"] = "berhenti-wewenang-dicabut"
            kode_keluar = 7
            label_henti = "pencabutan-tengah-sesi"
        else:
            pesan = catat_penolakan(
                f"saklar mati aktif terdeteksi di tengah sesi {sesi_ke} sesudah "
                f"{langkah_sesi} langkah; sesi berhenti aman pada tugas "
                f"{tugas_terakhir}, kemajuan tersimpan di antrean, jurnal tidak "
                f"ditulis lagi.")
            keadaan["status"] = "berhenti-saklar-mati"
            kode_keluar = 6
            label_henti = "saklar-mati-tengah-sesi"
        keadaan.pop("sesi_aktif", None)
        simpan_json_atomik(JALUR_KEADAAN, keadaan)
        tulis_denyut(sesi_id, keadaan["status"], tugas_terakhir, langkah_sesi, 0)
        print(pesan)
        print(json.dumps({"sesi": sesi_ke, "berhenti": label_henti,
                          "langkah_sesi_ini": langkah_sesi}, ensure_ascii=False))
        return kode_keluar

    penulis.tulis("sesi-selesai",
                  f"Sesi {sesi_ke} selesai: {langkah_sesi} langkah dikerjakan "
                  f"dalam sesi ini. Klasifikasi Wewenang Berdiri sesi ini: "
                  f"A={wewenang.tercatat.get('A', 0)}, "
                  f"B={wewenang.tercatat.get('B', 0)}, "
                  f"C diblokir={wewenang.tercatat.get('C', 0)}. "
                  f"Antrean tersisa: "
                  f"{sum(1 for t in baca_antrean()['tugas'] if t['status'] in ('menunggu', 'berjalan'))} tugas.")
    keadaan["sesi_selesai"] = sesi_ke
    keadaan["siklus_selesai"] = int(keadaan.get("siklus_selesai", 0)) + 1
    entri = baca_jurnal()
    keadaan["entri_terakhir_id"] = entri[-1]["id"]
    keadaan["entri_terakhir_hash"] = hash_entri(entri[-1])
    keadaan["waktu_bangun_terakhir"] = entri[-1]["ts"]
    keadaan["status"] = "tidur"
    keadaan.pop("sesi_aktif", None)
    simpan_json_atomik(JALUR_KEADAAN, keadaan)
    tulis_denyut(sesi_id, "tidur", None, langkah_sesi, 0)
    print(json.dumps({"sesi": sesi_ke, "langkah_sesi_ini": langkah_sesi,
                      "entri_ekor": entri[-1]["id"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--status-wewenang":
        piagam = baca_json(JALUR_PIAGAM)
        entri = baca_jurnal()
        try:
            kunci_publik, _ = validasi_umpan(entri, JALUR_JURNAL)
        except RantaiRusak as ex:
            print(f"rantai rusak: {ex}", file=sys.stderr)
            sys.exit(3)
        print(json.dumps(status_wewenang(piagam, PAKET, kunci_publik),
                         ensure_ascii=False, indent=2))
        sys.exit(0)
    backend = None
    if len(sys.argv) > 2 and sys.argv[1] == "--backend":
        backend = sys.argv[2]
    sys.exit(sesi(backend))
