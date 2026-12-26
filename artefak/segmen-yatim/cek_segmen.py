#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pemeriksa segmen yatim jurnal agen, luring, satu berkas.

Verifikator rantai penuh menjawab "apakah jurnal ini sah dari genesis
sampai ekor". Alat ini menjawab pertanyaan yang muncul sebelum itu,
saat yang di tangan hanya potongan jurnal dari satu rumah atau satu
panen: entri mana yang yatim (induknya tidak ada di berkas), mana yang
bercabang (satu induk punya lebih dari satu anak), mana yang duplikat,
dan apakah potongan itu menyambung bila digabung dengan berkas lain.

Format yang dibaca: JSONL, satu entri per baris, bidang minimal
"id", "seq", dan "prev". Nilai "prev" boleh berupa hash sha256 entri
induk dalam bentuk kanonis (entri tanpa bidang "tanda", JSON kunci
terurut, pemisah rapat, UTF-8) atau berupa "id" entri induk. Entri
genesis ditandai prev null, string kosong, 64 nol, atau "genesis".

Hanya pustaka standar Python. Tanpa jaringan. Tanpa kunci apa pun:
alat ini hanya membaca struktur kaitan, ia tidak memeriksa tanda
tangan dan tidak menyatakan entri sah. Untuk kesahan penuh pakai
verifikator rantai jurnal.

Cara pakai:
    python3 cek_segmen.py segmen.jsonl
    python3 cek_segmen.py segmen.jsonl jurnal.jsonl
    python3 cek_segmen.py segmen.jsonl --json
    python3 cek_segmen.py segmen.jsonl --longgar

Kode keluar: 0 bersih (atau --longgar), 1 ada temuan, 2 kesalahan
pemakaian atau berkas.
"""

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict

PREV_GENESIS = (None, "", "0" * 64, "genesis")


def hash_entri(entri):
    salin = {k: v for k, v in entri.items()
             if k != "tanda" and not k.startswith("_")}
    kanonis = json.dumps(salin, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(kanonis).hexdigest()


def baca_berkas(jalur):
    entri = []
    with open(jalur, "r", encoding="utf-8") as f:
        for nomor, baris in enumerate(f, 1):
            baris = baris.strip()
            if not baris:
                continue
            try:
                data = json.loads(baris)
            except json.JSONDecodeError as e:
                raise ValueError("%s baris %d bukan JSON sah: %s"
                                 % (jalur, nomor, e))
            if not isinstance(data, dict):
                raise ValueError("%s baris %d bukan objek JSON"
                                 % (jalur, nomor))
            for bidang in ("id", "seq", "prev"):
                if bidang not in data:
                    raise ValueError("%s baris %d tidak punya bidang %r"
                                     % (jalur, nomor, bidang))
            data["_sumber"] = jalur
            data["_baris"] = nomor
            entri.append(data)
    return entri


def periksa(semua):
    per_hash = {}
    per_id = {}
    for e in semua:
        per_hash.setdefault(hash_entri(e), []).append(e)
        per_id.setdefault(e["id"], []).append(e)

    def induk(e):
        prev = e["prev"]
        if prev in PREV_GENESIS:
            return "genesis"
        if prev in per_hash:
            return per_hash[prev][0]
        if prev in per_id:
            return per_id[prev][0]
        return None

    yatim = []
    akar = []
    anak_dari = defaultdict(list)
    for e in semua:
        p = induk(e)
        if p == "genesis":
            akar.append(e)
        elif p is None:
            yatim.append(e)
        else:
            anak_dari[id(p)].append(e)

    cabang = []
    for e in semua:
        anak = anak_dari.get(id(e), [])
        if len(anak) > 1:
            cabang.append({"induk": e["id"],
                           "anak": sorted(a["id"] for a in anak)})

    ekor = [e for e in semua if not anak_dari.get(id(e))]

    duplikat_id = sorted(i for i, daftar in per_id.items()
                         if len(daftar) > 1)
    hitung_seq = Counter(e["seq"] for e in semua)
    duplikat_seq = sorted(s for s, n in hitung_seq.items() if n > 1)

    seq_ada = sorted(set(hitung_seq))
    celah_seq = []
    if seq_ada:
        ada = set(seq_ada)
        celah_seq = [s for s in range(seq_ada[0], seq_ada[-1] + 1)
                     if s not in ada]

    # Komponen terpisah: gabungan entri yang terhubung induk-anak.
    tetangga = defaultdict(set)
    for e in semua:
        p = induk(e)
        if isinstance(p, dict):
            tetangga[id(e)].add(id(p))
            tetangga[id(p)].add(id(e))
    terlihat = set()
    komponen = 0
    for e in semua:
        if id(e) in terlihat:
            continue
        komponen += 1
        tumpuk = [id(e)]
        while tumpuk:
            kini = tumpuk.pop()
            if kini in terlihat:
                continue
            terlihat.add(kini)
            tumpuk.extend(tetangga[kini] - terlihat)

    return {
        "total_entri": len(semua),
        "akar_genesis": sorted(e["id"] for e in akar),
        "yatim": [{"id": e["id"], "seq": e["seq"], "prev": e["prev"],
                   "sumber": e["_sumber"], "baris": e["_baris"]}
                  for e in sorted(yatim, key=lambda x: x["seq"])],
        "cabang": cabang,
        "ekor": sorted(e["id"] for e in ekor),
        "duplikat_id": duplikat_id,
        "duplikat_seq": duplikat_seq,
        "celah_seq": celah_seq,
        "komponen_terpisah": komponen,
        "seq_terendah": seq_ada[0] if seq_ada else None,
        "seq_tertinggi": seq_ada[-1] if seq_ada else None,
    }


def ada_temuan(hasil):
    return bool(hasil["yatim"] or hasil["cabang"]
                or hasil["duplikat_id"] or hasil["duplikat_seq"]
                or hasil["celah_seq"] or hasil["komponen_terpisah"] > 1)


def cetak_teks(hasil):
    print("total entri        : %d" % hasil["total_entri"])
    print("seq                : %s sampai %s"
          % (hasil["seq_terendah"], hasil["seq_tertinggi"]))
    print("akar genesis       : %d %s"
          % (len(hasil["akar_genesis"]), hasil["akar_genesis"]))
    print("komponen terpisah  : %d" % hasil["komponen_terpisah"])
    print("ekor               : %d %s"
          % (len(hasil["ekor"]), hasil["ekor"]))
    print("yatim              : %d" % len(hasil["yatim"]))
    for y in hasil["yatim"]:
        print("  - %s seq %s prev %s (%s baris %d)"
              % (y["id"], y["seq"], y["prev"], y["sumber"], y["baris"]))
    print("cabang             : %d" % len(hasil["cabang"]))
    for c in hasil["cabang"]:
        print("  - induk %s anak %s" % (c["induk"], c["anak"]))
    print("duplikat id        : %s" % hasil["duplikat_id"])
    print("duplikat seq       : %s" % hasil["duplikat_seq"])
    print("celah seq          : %s" % hasil["celah_seq"])
    print("vonis              : %s"
          % ("ADA TEMUAN" if ada_temuan(hasil) else "BERSIH"))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Pemeriksa segmen yatim jurnal agen (JSONL).")
    ap.add_argument("berkas", nargs="+",
                    help="satu berkas segmen, atau beberapa berkas "
                         "untuk memeriksa gabungannya")
    ap.add_argument("--json", action="store_true",
                    help="keluaran JSON")
    ap.add_argument("--longgar", action="store_true",
                    help="kode keluar 0 walau ada temuan")
    args = ap.parse_args(argv)

    semua = []
    try:
        for jalur in args.berkas:
            semua.extend(baca_berkas(jalur))
    except (OSError, ValueError) as e:
        print("kesalahan: %s" % e, file=sys.stderr)
        return 2
    if not semua:
        print("kesalahan: tidak ada entri terbaca", file=sys.stderr)
        return 2

    hasil = periksa(semua)
    if args.json:
        print(json.dumps(hasil, ensure_ascii=False, indent=2,
                         sort_keys=True))
    else:
        cetak_teks(hasil)
    if ada_temuan(hasil) and not args.longgar:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
