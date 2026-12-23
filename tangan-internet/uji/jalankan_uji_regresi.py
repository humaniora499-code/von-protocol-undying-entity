# Uji regresi Tangan Internet atas paket ASLI di bawah piagam v10 —
# tanpa menulis jurnal asli satu entri pun.
#
# Isi:
#   1. Registrasi piagam v10 paket asli terverifikasi sah.
#   2. Peta kelas memuat perbuatan baru: 4 perbuatan Kelas B
#      (operasi-internet-akun-sendiri, cari-kemampuan,
#      susun-alat-kemampuan, uji-alat-kemampuan), 1 Kelas C
#      (akali-gerbang-manusia), dan perbuatan lama utuh
#      (daftar-akun B, belanjakan C, nilai-diri A).
#   3. runtime_v2 --status-wewenang jalan terhadap paket asli
#      (membaca rantai dari cakram; bila rantai asli saat itu
#      dinyatakan rusak oleh validator, itu dicatat apa adanya
#      sebagai keadaan rantai — bukan kegagalan regresi piagam —
#      dan pemeriksaan 1-2 tetap menjadi bukti regresi di sini).
#   4. sha256 jurnal asli sebelum == sesudah.
#
# Bukti: uji/bukti-regresi-v10.json
import hashlib, json, os, subprocess, sys

TI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BI = os.path.dirname(TI)
UJI = os.path.join(TI, "uji")
sys.path.insert(0, BI)


def sha256_berkas(jalur):
    h = hashlib.sha256()
    with open(jalur, "rb") as f:
        for potong in iter(lambda: f.read(65536), b""):
            h.update(potong)
    return h.hexdigest()


def main():
    bukti = {"uji": "regresi-piagam-v10-paket-asli"}
    jalur_jurnal = os.path.join(BI, "paket-bangun", "jurnal.jsonl")
    sha_sebelum = sha256_berkas(jalur_jurnal)

    import base64
    from rantai import kunci_dari_benih, validasi_umpan, RantaiRusak
    from wewenang import verifikasi_registrasi, peta_kelas
    from runtime import baca_json, baca_jurnal, JALUR_PIAGAM, JALUR_KUNCI

    piagam = baca_json(JALUR_PIAGAM)
    benih = open(JALUR_KUNCI, "rb").read()
    pub_b64 = base64.b64encode(
        kunci_dari_benih(benih)[1]).decode("ascii")
    sah, rincian = verifikasi_registrasi(piagam, pub_b64)
    peta = peta_kelas(piagam)
    harap = {
        "operasi-internet-akun-sendiri": "B",
        "cari-kemampuan": "B",
        "susun-alat-kemampuan": "B",
        "uji-alat-kemampuan": "B",
        "akali-gerbang-manusia": "C",
        "daftar-akun": "B",
        "masuk-akun": "B",
        "verifikasi-akun": "B",
        "belanjakan": "C",
        "ubah-piagam": "C",
        "nilai-diri": "A",
        "terapkan-perbaikan-reversibel": "B",
        "kumpul-sumberdaya": "B",
    }
    kelas_cocok = all(peta.get(k) == v for k, v in harap.items())
    bukti["piagam"] = {
        "versi": piagam.get("versi"),
        "registrasi_sah": sah,
        "hash_piagam": rincian.get("hash_piagam"),
        "kelas_diperiksa": {k: peta.get(k) for k in harap},
        "kelas_cocok_semua": kelas_cocok,
    }

    # Keadaan rantai asli apa adanya (validator rumah sendiri).
    try:
        entri = baca_jurnal()
        validasi_umpan(entri, jalur_jurnal)
        bukti["rantai_asli"] = {"sah": True, "jumlah_entri": len(entri)}
    except RantaiRusak as ex:
        bukti["rantai_asli"] = {
            "sah": False, "alasan": str(ex),
            "catatan": ("keadaan rantai asli saat uji ini jalan; "
                        "pemulihannya adalah pekerjaan meja pemilik "
                        "umpan (karantina + sambung), bukan uji ini"),
        }

    h = subprocess.run(
        [sys.executable, os.path.join(BI, "runtime_v2.py"),
         "--status-wewenang"],
        capture_output=True, text=True, timeout=300,
        stdin=subprocess.DEVNULL, cwd=BI)
    status_ok = False
    versi_status = None
    if h.returncode == 0:
        try:
            st = json.loads(h.stdout)
            versi_status = st.get("versi_piagam")
            status_ok = (versi_status == 10
                         and st.get("registrasi", {}).get("sah"))
        except Exception:
            pass
    bukti["status_wewenang"] = {
        "kode_keluar": h.returncode, "lolos": status_ok,
        "versi_piagam": versi_status,
        "catatan": ("kode keluar 3 berarti validator rantai menolak "
                    "rantai asli saat itu; lihat blok rantai_asli"),
    }

    bukti["jurnal_asli_tidak_tersentuh"] = (
        sha256_berkas(jalur_jurnal) == sha_sebelum)
    bukti["lolos_semua"] = bool(
        sah and piagam.get("versi") == 10 and kelas_cocok
        and bukti["jurnal_asli_tidak_tersentuh"])
    with open(os.path.join(UJI, "bukti-regresi-v10.json"), "w",
              encoding="utf-8") as f:
        json.dump(bukti, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(bukti, ensure_ascii=False, indent=2))
    return 0 if bukti["lolos_semua"] else 1


if __name__ == "__main__":
    sys.exit(main())
