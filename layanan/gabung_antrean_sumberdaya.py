# Gabung SATU LANGKAH: antrean MAKSIMALKAN SUMBER DAYA -> antrean asli.
#
# Pemakaian:  python3 gabung_antrean_sumberdaya.py
#
# Menggabungkan isi antrean-sumberdaya-siap-gabung.json ke
# paket-bangun/antrean.json dengan aman:
# - Mengambil kunci sesi yang sama dengan runtime (kunci_sesi.pegang,
#   tanpa menunggu). Bila sesi badan lain sedang menulis, penggabungan
#   MENOLAK jalan (kode keluar 8, pesan jelas) — jalankan lagi saat
#   tidak ada sesi aktif. Ini disengaja: simpan-balik antrean oleh
#   sesi yang sedang berjalan akan menimpa penggabungan yang nekat.
# - Tugas yang id-nya sudah ada di antrean asli dilewati (idempoten;
#   menjalankan skrip ini dua kali tidak menggandakan apa pun).
# - Penulisan antrean atomik (tmp + fsync + os.replace), pola yang
#   sama dengan runtime.
# - Skrip ini TIDAK menulis jurnal dan TIDAK menjalankan tugas apa
#   pun; sesudah tergabung, tugas dikerjakan sesi badan sendiri.
import json, os, sys

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIREKTORI)
import kunci_sesi  # noqa: E402

JALUR_SIAP = os.path.join(DIREKTORI, "antrean-sumberdaya-siap-gabung.json")
JALUR_ANTREAN = os.path.join(DIREKTORI, "paket-bangun", "antrean.json")


def simpan_atomik(jalur, data):
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)


def main():
    if kunci_sesi.pegang() is None:
        print(kunci_sesi.pesan_terkunci("penggabung antrean"),
              file=sys.stderr)
        return 8
    try:
        siap = json.load(open(JALUR_SIAP, encoding="utf-8"))
        antrean = json.load(open(JALUR_ANTREAN, encoding="utf-8"))
        ada = {t["id"] for t in antrean["tugas"]}
        ditambah, dilewati = [], []
        for t in siap["tugas"]:
            if t["id"] in ada:
                dilewati.append(t["id"])
            else:
                antrean["tugas"].append(t)
                ditambah.append(t["id"])
        if ditambah:
            simpan_atomik(JALUR_ANTREAN, antrean)
        print(f"tergabung: {len(ditambah)} tugas baru "
              f"({', '.join(ditambah) if ditambah else '-'})")
        print(f"dilewati (sudah ada): {len(dilewati)} tugas")
        print(f"total antrean sekarang: {len(antrean['tugas'])} tugas")
        return 0
    finally:
        kunci_sesi.lepas()


if __name__ == "__main__":
    sys.exit(main())
