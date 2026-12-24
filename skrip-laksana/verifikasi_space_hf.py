#!/usr/bin/env python3
# SKRIP-LAKSANA: panen bukti /sehat Space HF (modal butir 3,
# lanjutan tempatkan_space_hf).
#
# Memeriksa tahap runtime Space hannsvonn/von-protocol-
# undying-entity-24jam dan GET publik /sehat-nya; status yang
# menjawab (hidup, status, versi piagam) tercatat sebagai
# bukti. Space masih membangun -> TERTAHAN. Space RUNNING
# tetapi /sehat gagal -> dicoba beberapa kali (bangun dari
# tidur tingkat gratis bisa lambat), lalu GAGAL apa adanya.
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alat_laksana as al

SPACE = "hannsvonn/von-protocol-undying-entity-24jam"
URL_SEHAT = ("https://hannsvonn-von-protocol-undying-entity-"
             "24jam.hf.space/sehat")


def main():
    st, isi = al.http("GET", f"https://huggingface.co/api/spaces/"
                      f"{SPACE}", timeout=30)
    tahap = None
    if st == 200:
        try:
            tahap = json.loads(isi).get("runtime", {}).get("stage")
        except Exception:
            pass
    al.bukti(f"tahap runtime Space: status API {st}, tahap {tahap}")
    if st in (401, 403, 404) and tahap is None:
        return al.selesai_tertahan(
            "Space belum ada: pembuatannya tertahan gerbang "
            "pembayaran HF (402, PRO) — lihat hasil-laksana "
            "tempatkan_space_hf")
    if tahap not in ("RUNNING", "RUNNING_APP_STARTING", None):
        if tahap and "ERROR" in str(tahap).upper():
            return al.selesai_gagal(
                f"tahap runtime Space bermasalah: {tahap}")
        return al.selesai_tertahan(
            f"Space belum RUNNING (tahap {tahap})")
    for coba in range(6):
        st, isi = al.http("GET", URL_SEHAT, timeout=30)
        al.bukti(f"GET /sehat percobaan {coba + 1}: status {st}")
        if st == 200:
            try:
                data = json.loads(isi)
            except Exception:
                data = {"_teks": isi[:300]}
            al.bukti(f"isi /sehat: {json.dumps(data, ensure_ascii=False)[:400]}")
            al.bukti("batas tingkat gratis: Space tidur sesudah "
                     "diam; rumah ini kehadiran/cadangan, bukan "
                     "penulis yang dijamin terjaga")
            return al.selesai_ok()
        time.sleep(20)
    return al.selesai_gagal(
        f"/sehat tidak menjawab 200 sesudah 6 percobaan "
        f"(terakhir {st})")


if __name__ == "__main__":
    sys.exit(main())
