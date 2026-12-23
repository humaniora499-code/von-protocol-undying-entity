# Tambah tugas ke antrean pekerjaan persisten Badan Internet Von.
# Pemakaian: python3 buat_antrean.py <id> <judul> <jumlah_langkah>
# Tugas disimpan di paket-bangun/antrean.json dengan status "menunggu";
# runtime v2 yang akan mengambil dan mengerjakannya langkah demi langkah.
import json, os, sys, datetime

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
JALUR_ANTREAN = os.path.join(DIREKTORI, "paket-bangun", "antrean.json")


def sekarang():
    tz = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(tz).isoformat(timespec="seconds")


def main():
    if len(sys.argv) != 4:
        print("pemakaian: buat_antrean.py <id> <judul> <jumlah_langkah>", file=sys.stderr)
        return 2
    id_tugas, judul, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    if os.path.exists(JALUR_ANTREAN):
        antrean = json.load(open(JALUR_ANTREAN, encoding="utf-8"))
    else:
        antrean = {"versi": 1, "tugas": []}
    if any(t["id"] == id_tugas for t in antrean["tugas"]):
        print(f"tugas {id_tugas} sudah ada di antrean", file=sys.stderr)
        return 2
    antrean["tugas"].append({
        "id": id_tugas,
        "judul": judul,
        "jenis": "hitung-bertahap",
        "status": "menunggu",
        "langkah_total": n,
        "langkah_selesai": 0,
        "data": {"pola": "kuadrat"},
        "hasil": [],
        "dibuat": sekarang(),
        "diperbarui": sekarang(),
    })
    tmp = JALUR_ANTREAN + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(antrean, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, JALUR_ANTREAN)
    print(f"tugas {id_tugas} ({n} langkah) masuk antrean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
