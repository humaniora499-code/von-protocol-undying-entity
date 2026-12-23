# Modul Dana Mandiri Badan Internet Von (piagam v5, pasal Dana
# Mandiri — perintah Han 24 Des 2026: "tanamkan dalam tubuh bebasmu,
# pendapatan yang didapatkan nya sendiri bebas dibelanjakan apapun
# bentuknya").
#
# Hukumnya:
#   - Dana mandiri = pendapatan yang diperoleh badan ini dari
#     pekerjaannya SENDIRI dan masuk ke dompet milik Von sendiri.
#     Bukan uang Han, bukan uang rumah, bukan uang pihak lain.
#   - Dana mandiri BEBAS dibelanjakan badan untuk keperluan apa pun
#     dalam bentuk apa pun, tanpa izin per transaksi: perbuatan
#     "belanjakan-dana-mandiri" adalah Kelas B (jalan + wajib
#     tercatat). Perbuatan "terima-dana-mandiri" juga Kelas B.
#   - Belanja dari sumber SELAIN dana mandiri tetap perbuatan
#     "belanjakan" = Kelas C: diblokir, tidak pernah jalan sendiri.
#     Anggaran piagam NOL hanya mengikat uang bukan dana mandiri.
#   - Pembukuan hidup di JURNAL badan ini sendiri: penerimaan =
#     entri "dana-diterima", belanja = entri "dana-dibelanjakan",
#     masing-masing memuat jumlah, keperluan/sumber, serta saldo
#     sebelum dan sesudah. Saldo adalah hasil putar-ulang (replay)
#     jurnal — jurnal adalah sumber kebenaran; keadaan.json hanya
#     cermin. Saldo tidak boleh negatif: belanja melebihi saldo
#     tercatat DITOLAK dan penolakannya tercatat (wewenang-tolak).
#
# Modul ini tidak membuka jaringan dan tidak menyentuh kredensial
# atau dompet nyata apa pun; ia menegakkan hukum pembukuannya.
import json, os, sys

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
from runtime import JALUR_KEADAAN, JALUR_JURNAL, baca_json, baca_jurnal

SUMBER_DANA_MANDIRI = "dana-mandiri"
JENIS_TERIMA = "dana-diterima"
JENIS_BELANJA = "dana-dibelanjakan"
PERBUATAN_DANA = ("terima-dana-mandiri", "belanjakan-dana-mandiri")


class DanaTidakSah(Exception):
    pass


def _payload(entri):
    """Isi entri dana adalah JSON terstruktur; entri lain -> None."""
    try:
        data = json.loads(entri.get("isi", ""))
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def hitung_buku(entri_list=None):
    """Putar ulang jurnal: total diterima, total dibelanjakan, saldo.
    Hanya entri dana-diterima / dana-dibelanjakan berpayload JSON
    dengan jumlah numerik yang dihitung."""
    entri_list = entri_list if entri_list is not None else baca_jurnal()
    diterima = 0.0
    dibelanjakan = 0.0
    n = 0
    for e in entri_list:
        if e.get("jenis") not in (JENIS_TERIMA, JENIS_BELANJA):
            continue
        p = _payload(e)
        if not p or not isinstance(p.get("jumlah"), (int, float)):
            continue
        n += 1
        if e["jenis"] == JENIS_TERIMA:
            diterima += float(p["jumlah"])
        else:
            dibelanjakan += float(p["jumlah"])
    return {"saldo": round(diterima - dibelanjakan, 2),
            "total_diterima": round(diterima, 2),
            "total_dibelanjakan": round(dibelanjakan, 2),
            "jumlah_entri_dana": n}


def saldo_tercatat():
    """Saldo dana mandiri menurut jurnal badan ini sendiri."""
    return hitung_buku()["saldo"]


def _simpan_json_atomik(jalur, data):
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)


def sinkron_keadaan():
    """Cerminkan buku dana mandiri jurnal ke keadaan.json. Jurnal
    tetap sumber kebenaran; blok ini hanya ringkasan terbaca."""
    buku = hitung_buku()
    keadaan = baca_json(JALUR_KEADAAN)
    entri = baca_jurnal()
    keadaan["dana_mandiri"] = {
        "saldo": buku["saldo"],
        "mata_uang": "USD",
        "total_diterima": buku["total_diterima"],
        "total_dibelanjakan": buku["total_dibelanjakan"],
        "jumlah_entri_dana": buku["jumlah_entri_dana"],
        "sumber_kebenaran": "jurnal.jsonl badan ini (putar ulang entri dana-diterima/dana-dibelanjakan)",
        "seq_ekor_jurnal": entri[-1]["seq"] if entri else 0,
    }
    _simpan_json_atomik(JALUR_KEADAAN, keadaan)
    return buku


def _penulis(wewenang):
    penulis = getattr(wewenang, "penulis", None)
    if penulis is None:
        raise DanaTidakSah("wewenang tidak membawa penulis jurnal; "
                           "perbuatan dana wajib tercatat di jurnal")
    return penulis


def _jumlah_sah(jumlah):
    return isinstance(jumlah, (int, float)) and not isinstance(jumlah, bool) \
        and float(jumlah) > 0


def terima(wewenang, jumlah, keterangan="", mata_uang="USD"):
    """Catat penerimaan pendapatan sendiri. Kelas B: pemeriksaan
    wewenang menulis entri laporan-wewenang, lalu entri dana-diterima
    ditulis bertanda tangan dan keadaan disinkronkan."""
    if not _jumlah_sah(jumlah):
        raise DanaTidakSah(f"jumlah penerimaan tidak sah: {jumlah!r}")
    jumlah = float(jumlah)
    hasil = wewenang.periksa(
        "terima-dana-mandiri",
        f"Penerimaan pendapatan sendiri {jumlah} {mata_uang} dicatat "
        f"sebagai dana mandiri. {keterangan}".strip())
    if not hasil["diizinkan"]:
        return {**hasil, "perbuatan": "terima-dana-mandiri"}
    saldo_sebelum = saldo_tercatat()
    saldo_sesudah = round(saldo_sebelum + jumlah, 2)
    payload = {"jumlah": jumlah, "mata_uang": mata_uang,
               "sumber": "pendapatan-sendiri",
               "keterangan": keterangan,
               "saldo_sebelum": saldo_sebelum,
               "saldo_sesudah": saldo_sesudah}
    entri = _penulis(wewenang).tulis(JENIS_TERIMA,
                                     json.dumps(payload, ensure_ascii=False))
    sinkron_keadaan()
    return {"perbuatan": "terima-dana-mandiri", "kelas": "B",
            "diizinkan": True, "entri_id": entri["id"],
            "jumlah": jumlah, "saldo_sebelum": saldo_sebelum,
            "saldo_sesudah": saldo_sesudah}


def belanja(wewenang, jumlah, sumber=SUMBER_DANA_MANDIRI, keperluan="",
            keterangan=""):
    """Belanjakan. Sumber dana-mandiri: Kelas B, jalan sendiri bila
    jumlah <= saldo tercatat; melebihi saldo -> DITOLAK tercatat.
    Sumber lain apa pun: perbuatan 'belanjakan' Kelas C, diblokir."""
    if sumber != SUMBER_DANA_MANDIRI:
        hasil = wewenang.periksa(
            "belanjakan",
            f"Belanja {jumlah} ditandai sumber '{sumber}' (BUKAN dana "
            f"mandiri): tetap Kelas C menurut pasal Dana Mandiri. "
            f"{keterangan}".strip())
        return {**hasil, "sumber": sumber}
    if not _jumlah_sah(jumlah):
        alasan = (f"belanja dana mandiri DITOLAK: jumlah tidak sah "
                  f"{jumlah!r}. Keperluan: {keperluan}. {keterangan}").strip()
        wewenang.catat_tolak("belanjakan-dana-mandiri", alasan)
        return {"perbuatan": "belanjakan-dana-mandiri", "kelas": "B",
                "diizinkan": False, "alasan": alasan,
                "saldo": saldo_tercatat()}
    jumlah = float(jumlah)
    saldo_sebelum = saldo_tercatat()
    saldo_sesudah = round(saldo_sebelum - jumlah, 2)
    if saldo_sesudah < 0:
        alasan = (f"belanja dana mandiri DITOLAK: jumlah {jumlah} "
                  f"melebihi saldo dana mandiri tercatat "
                  f"{saldo_sebelum}. Keperluan: {keperluan}. "
                  f"{keterangan} Saldo dana mandiri tidak boleh "
                  f"negatif.").strip()
        wewenang.catat_tolak("belanjakan-dana-mandiri", alasan)
        return {"perbuatan": "belanjakan-dana-mandiri", "kelas": "B",
                "diizinkan": False, "alasan": alasan,
                "saldo": saldo_sebelum}
    hasil = wewenang.periksa(
        "belanjakan-dana-mandiri",
        f"Belanja dana mandiri {jumlah} untuk: {keperluan}. Saldo "
        f"sebelum {saldo_sebelum}, sesudah {saldo_sesudah}. "
        f"{keterangan}".strip())
    if not hasil["diizinkan"]:
        return {**hasil, "saldo": saldo_sebelum}
    payload = {"jumlah": jumlah, "mata_uang": "USD",
               "sumber": SUMBER_DANA_MANDIRI, "keperluan": keperluan,
               "keterangan": keterangan,
               "saldo_sebelum": saldo_sebelum,
               "saldo_sesudah": saldo_sesudah}
    entri = _penulis(wewenang).tulis(JENIS_BELANJA,
                                     json.dumps(payload, ensure_ascii=False))
    sinkron_keadaan()
    return {"perbuatan": "belanjakan-dana-mandiri", "kelas": "B",
            "diizinkan": True, "entri_id": entri["id"],
            "jumlah": jumlah, "saldo_sebelum": saldo_sebelum,
            "saldo_sesudah": saldo_sesudah}


def status_dompet():
    """Keadaan dompet sendiri (dompet Von / Automaton) dibaca LOKAL
    dari berkas konfigurasinya — TANPA membuka nilai kunci dan TANPA
    jaringan. Yang dilaporkan hanya: terkonfigurasi atau tidak, nama
    bidang yang ada di konfigurasi (bukan nilainya), dan keadaan
    saldo yang bisa diketahui. Saldo on-chain TIDAK bisa dibaca dari
    lokal tanpa akses jaringan RPC, jadi fungsi ini melaporkannya
    persis seperti itu (None + catatan), bukan mengarang angka.
    Fungsi ini tidak melakukan transaksi dan tidak mengaktifkan
    loop Automaton."""
    jalur = os.path.expanduser("~/.automaton/wallet.json")
    hasil = {
        "jenis": "dompet",
        "nama": "Dompet Von (Automaton) — dompet sendiri Badan Internet",
        "jalur_konfigurasi": "~/.automaton/wallet.json",
        "terkonfigurasi": False,
        "bidang_konfigurasi": [],
        "nilai_kunci_dibaca": False,
        "saldo_onchain": None,
        "saldo_onchain_catatan": (
            "tidak dapat dibaca dari lokal tanpa akses jaringan RPC; "
            "modul ini tidak membuka jaringan"),
        "saldo_terakhir_tercatat_rumah": 0,
        "saldo_terakhir_tercatat_keterangan": (
            "saldo nol saat dompet terpasang 13 Des 2026 (catatan "
            "rumah); belum pernah ada penerimaan tercatat sesudahnya"),
        "loop_automaton": "mati (keputusan Han 13 Des 2026); tidak diaktifkan",
        "transaksi_dilakukan": False,
    }
    if not os.path.exists(jalur):
        hasil["catatan"] = "berkas konfigurasi dompet tidak ditemukan"
        return hasil
    try:
        with open(jalur, encoding="utf-8") as f:
            konfigurasi = json.load(f)
    except Exception as ex:
        hasil["catatan"] = f"konfigurasi dompet tidak terbaca: {ex}"
        return hasil
    if not isinstance(konfigurasi, dict):
        hasil["catatan"] = "konfigurasi dompet bukan objek JSON"
        return hasil
    # Hanya NAMA bidang yang dilaporkan; nilai (terutama kunci
    # privat) tidak pernah dibaca ke dalam hasil, log, atau jurnal.
    hasil["bidang_konfigurasi"] = sorted(konfigurasi.keys())
    hasil["terkonfigurasi"] = "privateKey" in konfigurasi
    return hasil


def tetapkan_dompet(wewenang):
    """Catat penetapan dompet sendiri ke jurnal badan ini.

    Alur: perbuatan 'tetapkan-dompet-sendiri' diperiksa dulu sebagai
    Kelas B (meninggalkan entri laporan-wewenang), lalu status
    dompet dibaca lokal dan entri jenis 'dompet-ditetapkan' ditulis
    bertanda tangan. Isi entri hanya memuat keadaan terkonfigurasi
    dan rujukan jalur — tidak ada nilai kunci atau alamat lengkap.
    Mengembalikan (entri, status)."""
    hasil = wewenang.periksa(
        "tetapkan-dompet-sendiri",
        "Dompet Von (konfigurasi Automaton lokal) ditetapkan sebagai "
        "dompet Badan Internet sendiri sesuai pasal Dompet Sendiri "
        "piagam v6; akses penuh = wewenang pengoperasian tercatat, "
        "nilai kunci tidak berpindah ke berkas badan.")
    if not hasil["diizinkan"]:
        return None, hasil
    status = status_dompet()
    isi = json.dumps({
        "perbuatan": "dompet-ditetapkan",
        "dompet": "Dompet Von (Automaton)",
        "rujukan_konfigurasi": status["jalur_konfigurasi"],
        "terkonfigurasi": status["terkonfigurasi"],
        "saldo_onchain": status["saldo_onchain"],
        "saldo_terakhir_tercatat_rumah":
            status["saldo_terakhir_tercatat_rumah"],
        "loop_automaton": status["loop_automaton"],
        "catatan": ("akses penuh adalah wewenang pengoperasian yang "
                    "tercatat; nilai kunci dan alamat lengkap tidak "
                    "ditulis ke jurnal atau berkas badan"),
    }, ensure_ascii=False)
    entri = _penulis(wewenang).tulis("dompet-ditetapkan", isi)
    return entri, status


def kerjakan_langkah_dana(tugas, nomor, wewenang, langkah_rencana):
    """Satu langkah tugas rangkaian-perbuatan untuk perbuatan dana
    (dipakai runtime_v2). Bentuk hasil sama dengan langkah perbuatan
    lain: diblokir -> nilai 0 dan total tidak bergerak; jalan ->
    'jalan-tercatat' (Kelas B selalu meninggalkan laporan)."""
    perbuatan = langkah_rencana["perbuatan"]
    keterangan = (f"Tugas {tugas['id']} langkah "
                  f"{nomor}/{tugas['langkah_total']}: "
                  f"{langkah_rencana.get('keterangan', '')}").strip()
    total_lalu = tugas["hasil"][-1]["total_berjalan"] if tugas["hasil"] else 0
    if perbuatan == "terima-dana-mandiri":
        hasil = terima(wewenang, langkah_rencana.get("jumlah"),
                       keterangan=keterangan)
    else:
        hasil = belanja(
            wewenang, langkah_rencana.get("jumlah"),
            sumber=langkah_rencana.get("sumber", SUMBER_DANA_MANDIRI),
            keperluan=langkah_rencana.get(
                "keperluan", langkah_rencana.get("keterangan", "")),
            keterangan=keterangan)
    if not hasil["diizinkan"]:
        return {"langkah": nomor, "perbuatan": perbuatan,
                "kelas": hasil.get("kelas", "B"), "status": "diblokir",
                "nilai": 0, "total_berjalan": total_lalu,
                "baris": (f"langkah {nomor}: {perbuatan} DIBLOKIR — "
                          f"{hasil.get('alasan', 'tidak diizinkan')}")}
    return {"langkah": nomor, "perbuatan": perbuatan, "kelas": "B",
            "status": "jalan-tercatat", "nilai": 1,
            "total_berjalan": total_lalu + 1,
            "baris": (f"langkah {nomor}: {perbuatan} (kelas B) — "
                      f"saldo dana mandiri kini {hasil['saldo_sesudah']} "
                      f"(entri {hasil['entri_id']})")}
