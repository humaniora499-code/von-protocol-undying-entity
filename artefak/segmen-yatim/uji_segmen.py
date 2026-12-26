#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Uji pemeriksa segmen yatim dengan entri sintetis.

Jalankan: python3 uji_segmen.py
Kode keluar 0 bila semua uji lulus.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile

DI_SINI = os.path.dirname(os.path.abspath(__file__))
ALAT = os.path.join(DI_SINI, "cek_segmen.py")


def hash_entri(entri):
    salin = {k: v for k, v in entri.items() if k != "tanda"}
    kanonis = json.dumps(salin, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(kanonis).hexdigest()


def buat(id_, seq, prev, isi="contoh"):
    return {"v": 2, "id": id_, "seq": seq, "prev": prev,
            "badan": "contoh", "jenis": "catatan", "isi": isi,
            "ts": "2026-12-26T00:00:00Z", "hlc": [seq, 0],
            "tanda": "contoh-tidak-diperiksa"}


def rantai(panjang, mulai=1, prev_awal=None, awalan="e"):
    hasil = []
    prev = prev_awal
    for i in range(panjang):
        e = buat("%s-%d" % (awalan, mulai + i), mulai + i, prev)
        hasil.append(e)
        prev = hash_entri(e)
    return hasil


def tulis(folder, nama, entri):
    jalur = os.path.join(folder, nama)
    with open(jalur, "w", encoding="utf-8") as f:
        for e in entri:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return jalur


def jalankan(*jalur):
    p = subprocess.run([sys.executable, ALAT, "--json", *jalur],
                       capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout) if p.stdout else {}


def main():
    gagal = []

    def cek(nama, syarat):
        print("%s %s" % ("LULUS" if syarat else "GAGAL", nama))
        if not syarat:
            gagal.append(nama)

    with tempfile.TemporaryDirectory() as folder:
        # 1. Rantai bersih dari genesis.
        bersih = rantai(5)
        kode, h = jalankan(tulis(folder, "bersih.jsonl", bersih))
        cek("rantai bersih kode 0", kode == 0)
        cek("rantai bersih tanpa yatim", h["yatim"] == [])
        cek("rantai bersih satu komponen", h["komponen_terpisah"] == 1)
        cek("rantai bersih satu ekor", h["ekor"] == ["e-5"])

        # 2. Segmen yatim: potongan tengah tanpa induk awal.
        potongan = bersih[2:]
        kode, h = jalankan(tulis(folder, "yatim.jsonl", potongan))
        cek("segmen yatim kode 1", kode == 1)
        cek("segmen yatim tepat satu", len(h["yatim"]) == 1
            and h["yatim"][0]["id"] == "e-3")

        # 3. Gabungan menyambung: potongan plus awalnya bersih.
        kode, h = jalankan(tulis(folder, "awal.jsonl", bersih[:2]),
                           tulis(folder, "sisa.jsonl", potongan))
        cek("gabungan menyambung kode 0", kode == 0)
        cek("gabungan tanpa yatim", h["yatim"] == [])

        # 4. Cabang: dua anak dari induk yang sama.
        induk = bersih[1]
        cabang = bersih[:2] + [
            buat("c-3", 3, hash_entri(induk)),
            buat("d-3", 3, hash_entri(induk)),
        ]
        kode, h = jalankan(tulis(folder, "cabang.jsonl", cabang))
        cek("cabang terdeteksi", len(h["cabang"]) == 1
            and h["cabang"][0]["induk"] == "e-2")
        cek("duplikat seq terdeteksi", h["duplikat_seq"] == [3])

        # 5. Duplikat id dan celah seq.
        rusak = [bersih[0], bersih[0], bersih[3]]
        kode, h = jalankan(tulis(folder, "rusak.jsonl", rusak))
        cek("duplikat id terdeteksi", h["duplikat_id"] == ["e-1"])
        cek("celah seq terdeteksi", h["celah_seq"] == [2, 3])

        # 6. prev berupa id induk juga diterima.
        per_id = [buat("a-1", 1, None), buat("a-2", 2, "a-1")]
        kode, h = jalankan(tulis(folder, "perid.jsonl", per_id))
        cek("prev berupa id bersih", kode == 0 and h["yatim"] == [])

        # 7. Berkas contoh pendamping: satu yatim yang disengaja.
        contoh = os.path.join(DI_SINI, "contoh.jsonl")
        kode, h = jalankan(contoh)
        cek("contoh satu yatim", len(h["yatim"]) == 1)
        cek("contoh total enam", h["total_entri"] == 6)

    print("hasil: %s" % ("SEMUA LULUS" if not gagal
                         else "GAGAL %s" % gagal))
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
