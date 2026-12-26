#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verifikator rantai jurnal Von untuk penilai luar, luring, satu berkas.

Memverifikasi jurnal JSONL format v2 Badan Bebas Von dari genesis
sampai ekor: bentuk kanonis dan hash sha256 tiap entri, kaitan prev,
urutan seq, jangkar genesis, rotasi kunci, arahan karantina dan
sambung, serta tanda tangan Ed25519 terhadap kunci publik yang
terdaftar di dalam jurnal itu sendiri.

Hanya pustaka standar Python. Tanpa jaringan. Tanpa kunci privat:
berkas ini tidak memuat dan tidak membutuhkan bahan rahasia apa pun,
hanya data publik jurnal dan kunci publik di dalamnya.

Cara pakai:
    python3 verifikasi_von.py jurnal.jsonl
    python3 verifikasi_von.py jurnal.jsonl --json
    python3 verifikasi_von.py jurnal.jsonl --pin-hash-ekor <sha256hex>

Kode keluar: 0 sah, 1 tidak sah, 2 kesalahan pemakaian atau berkas.
Batas kejujuran alat ini ditulis di README.md pendampingnya.
"""

import argparse
import base64
import hashlib
import json
import os
import sys
import time

BIDANG_WAJIB = ("v", "id", "ts", "badan", "jenis", "isi",
                "seq", "prev", "hlc", "tanda")
JENIS_ROTASI = "rotasi-kunci"


class RantaiRusak(Exception):
    """Pelanggaran rantai pertama yang ditemukan, dengan sebabnya."""


def kanonis(entri):
    """Bentuk kanonis: entri tanpa bidang tanda, JSON kunci terurut,
    pemisah rapat, UTF-8. Inilah byte yang di-hash dan ditandatangani."""
    salin = {k: v for k, v in entri.items() if k != "tanda"}
    return json.dumps(salin, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def hash_entri(entri):
    return hashlib.sha256(kanonis(entri)).hexdigest()


# ---------------------------------------------------------------------
# Ed25519 verifikasi murni Python (RFC 8032), koordinat extended.
# Pustaka standar Python tidak menyediakan Ed25519, jadi pemeriksaannya
# ditulis di sini. Hanya verifikasi data publik yang dilakukan, tidak
# ada operasi kunci privat, jadi ketahanan kanal samping tidak relevan
# untuk alat ini. Persamaan yang diperiksa adalah bentuk ko-faktor
# bebas RFC 8032: [S]B == R + [k]A dengan k = SHA512(R || A || pesan).
# ---------------------------------------------------------------------

_Q = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)
_IDENTITAS = (0, 1, 1, 0)


def _xrecover(y):
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = x * _I % _Q
    if x & 1:
        x = _Q - x
    return x


_BY = 4 * pow(5, _Q - 2, _Q) % _Q
_BX = _xrecover(_BY)
_TITIK_B = (_BX, _BY, 1, _BX * _BY % _Q)


def _tambah(P, Q):
    X1, Y1, Z1, T1 = P
    X2, Y2, Z2, T2 = Q
    A = (Y1 - X1) * (Y2 - X2) % _Q
    B = (Y1 + X1) * (Y2 + X2) % _Q
    C = 2 * _D * T1 * T2 % _Q
    D = 2 * Z1 * Z2 % _Q
    E = B - A
    F = D - C
    G = D + C
    H = B + A
    return (E * F % _Q, G * H % _Q, F * G % _Q, E * H % _Q)


def _ganda(P):
    X1, Y1, Z1, _T1 = P
    A = X1 * X1 % _Q
    B = Y1 * Y1 % _Q
    C = 2 * Z1 * Z1 % _Q
    D = -A
    E = ((X1 + Y1) * (X1 + Y1) - A - B) % _Q
    G = D + B
    F = G - C
    H = D - B
    return (E * F % _Q, G * H % _Q, F * G % _Q, E * H % _Q)


def _tabel_jendela(P):
    """Kelipatan 0..15 dari P untuk perkalian skalar jendela 4 bit."""
    tabel = [_IDENTITAS, P]
    for _ in range(14):
        tabel.append(_tambah(tabel[-1], P))
    return tabel


_TABEL_KUNCI = {}
_TABEL_B_POSISI = None


def _tabel_posisi(P):
    """Tabel jendela per posisi nibble: tabel[i][n] = n * 16**i * P.
    Dibangun sekali per titik tetap (titik basis dan tiap kunci
    publik), sesudah itu perkalian skalar hanya 64 penambahan titik
    tanpa penggandaan. Inilah yang membuat verifikasi belasan ribu
    entri selesai dalam hitungan puluhan detik murni Python."""
    tabel = []
    titik = P
    for _i in range(64):
        tabel.append(_tabel_jendela(titik))
        for _j in range(4):
            titik = _ganda(titik)
    return tabel


def _kali(tabel_posisi, e):
    hasil = _IDENTITAS
    for i in range(64):
        nibble = (e >> (4 * i)) & 15
        if nibble:
            hasil = _tambah(hasil, tabel_posisi[i][nibble])
    return hasil


def _urai_titik(data):
    """Urai pengodean titik Ed25519 32 byte. Menolak y nonkanonis dan
    titik di luar kurva. Mengembalikan titik koordinat extended."""
    if len(data) != 32:
        raise ValueError("panjang titik bukan 32 byte")
    y = int.from_bytes(data, "little") & ((1 << 255) - 1)
    tanda_x = data[31] >> 7
    if y >= _Q:
        raise ValueError("koordinat y nonkanonis")
    x = _xrecover(y)
    if (x & 1) != tanda_x:
        x = _Q - x
    if (-x * x + y * y - 1 - _D * x * x * y * y) % _Q != 0:
        raise ValueError("titik tidak berada di kurva")
    return (x, y, 1, x * y % _Q)


def verifikasi_ed25519(tanda, pesan, kunci_publik):
    """True hanya bila tanda tangan Ed25519 sah atas pesan."""
    if len(tanda) != 64 or len(kunci_publik) != 32:
        return False
    r_byte, a_byte = tanda[:32], kunci_publik
    s = int.from_bytes(tanda[32:], "little")
    if s >= _L:
        return False
    global _TABEL_B_POSISI
    try:
        titik_r = _urai_titik(r_byte)
        tabel_a = _TABEL_KUNCI.get(a_byte)
        if tabel_a is None:
            tabel_a = _tabel_posisi(_urai_titik(a_byte))
            _TABEL_KUNCI[a_byte] = tabel_a
        if _TABEL_B_POSISI is None:
            _TABEL_B_POSISI = _tabel_posisi(_TITIK_B)
    except ValueError:
        return False
    k = int.from_bytes(
        hashlib.sha512(r_byte + a_byte + pesan).digest(), "little") % _L
    kiri = _kali(_TABEL_B_POSISI, s)
    kanan = _tambah(titik_r, _kali(tabel_a, k))
    return ((kiri[0] * kanan[2] - kanan[0] * kiri[2]) % _Q == 0
            and (kiri[1] * kanan[2] - kanan[1] * kiri[2]) % _Q == 0)


def _b64_urai(nilai, panjang=None):
    try:
        mentah = base64.b64decode(nilai, validate=True)
    except Exception:
        return None
    if panjang is not None and len(mentah) != panjang:
        return None
    return mentah


# ---------------------------------------------------------------------
# Pembacaan jurnal dan pindai awal arahan
# ---------------------------------------------------------------------

def baca_jurnal(jalur):
    """Baca berkas JSONL. Mengembalikan (daftar entri v2 dengan nomor
    baris, jumlah baris bukan v2, jangkar awalan, sha256 berkas).
    Jangkar adalah sha256 atas byte mentah baris sebelum baris v2
    pertama; jurnal tanpa awalan lama berjangkar sha256 byte kosong."""
    with open(jalur, "rb") as f:
        mentah = f.read()
    sha_berkas = hashlib.sha256(mentah).hexdigest()
    entri = []
    bukan_v2 = 0
    jangkar_hash = hashlib.sha256()
    sudah_v2 = False
    for nomor, baris in enumerate(mentah.splitlines(keepends=True), 1):
        if not baris.strip():
            continue
        try:
            e = json.loads(baris.decode("utf-8"))
        except Exception as galat:
            raise RantaiRusak(
                "baris %d: bukan JSON sah (%s)" % (nomor, galat))
        if not isinstance(e, dict):
            raise RantaiRusak("baris %d: entri bukan objek JSON" % nomor)
        if e.get("v") != 2:
            if sudah_v2:
                raise RantaiRusak(
                    "baris %d: entri bukan v2 sesudah rantai v2 mulai"
                    % nomor)
            bukan_v2 += 1
            jangkar_hash.update(baris)
            continue
        sudah_v2 = True
        entri.append((nomor, e))
    return entri, bukan_v2, jangkar_hash.hexdigest(), sha_berkas


def periksa_bentuk(nomor, e):
    for bidang in BIDANG_WAJIB:
        if bidang not in e:
            raise RantaiRusak("baris %d entri %s: bidang wajib %s hilang"
                              % (nomor, e.get("id"), bidang))
    for bidang in ("id", "ts", "badan", "jenis", "isi"):
        if not isinstance(e[bidang], str):
            raise RantaiRusak("baris %d entri %s: bidang %s bukan teks"
                              % (nomor, e.get("id"), bidang))
    if not isinstance(e["seq"], int) or isinstance(e["seq"], bool) \
            or e["seq"] < 1:
        raise RantaiRusak("baris %d entri %s: seq tidak sah"
                          % (nomor, e["id"]))
    hlc = e["hlc"]
    if not isinstance(hlc, list) or len(hlc) != 2 \
            or not all(isinstance(x, int) and not isinstance(x, bool)
                       for x in hlc):
        raise RantaiRusak("baris %d entri %s: hlc tidak sah"
                          % (nomor, e["id"]))
    prev = e["prev"]
    if prev is not None and not (
            isinstance(prev, str) and len(prev) == 64
            and all(c in "0123456789abcdef" for c in prev)):
        raise RantaiRusak("baris %d entri %s: prev bukan hash sha256 hex"
                          % (nomor, e["id"]))
    if _b64_urai(e["tanda"], 64) is None:
        raise RantaiRusak("baris %d entri %s: tanda bukan base64 64 byte"
                          % (nomor, e["id"]))


def kunci_genesis_per_badan(entri):
    kunci = {}
    for _nomor, e in entri:
        if e.get("seq") == 1 and e.get("kunci_publik"):
            badan = e.get("badan")
            if badan not in kunci:
                kunci[badan] = e["kunci_publik"]
    return kunci


def jadwal_rotasi(entri, kunci_genesis, periksa_tanda=True):
    """Jadwal rotasi kunci terverifikasi per badan, mengikuti urutan
    berkas. Sebuah entri rotasi-kunci hanya masuk jadwal bila prev-nya
    menunjuk hash entri tersimpan tepat sebelumnya dari badan yang
    sama, seq_efektif persis seq rotasi tambah satu, kunci barunya
    base64 32 byte dan berbeda dari kunci aktif, dan tanda tangannya
    sah terhadap kunci yang aktif pada posisi itu. Rotasi yang tidak
    lolos tidak masuk jadwal dan akan ditolak pemeriksaan utama."""
    jadwal = {badan: [] for badan in kunci_genesis}

    def kunci_pada(badan, seq):
        aktif = kunci_genesis.get(badan)
        for r in jadwal.get(badan, []):
            if isinstance(seq, int) and seq >= r["seq_efektif"]:
                aktif = r["kunci_baru"]
        return aktif

    ekor_hash = {}
    for _nomor, e in entri:
        badan = e.get("badan")
        h = hash_entri(e)
        if e.get("jenis") == JENIS_ROTASI and badan in kunci_genesis:
            baru = e.get("kunci_publik_baru")
            efektif = e.get("seq_efektif")
            aktif = kunci_pada(badan, e.get("seq"))
            if (e.get("prev") == ekor_hash.get(badan)
                    and isinstance(efektif, int)
                    and not isinstance(efektif, bool)
                    and efektif == e["seq"] + 1
                    and _b64_urai(baru, 32) is not None
                    and baru != aktif
                    and (not periksa_tanda or verifikasi_ed25519(
                        _b64_urai(e["tanda"], 64), kanonis(e),
                        _b64_urai(aktif, 32) or b""))):
                jadwal[badan].append({
                    "seq_rotasi": e["seq"],
                    "seq_efektif": efektif,
                    "kunci_baru": baru,
                    "hash": h,
                    "id": e["id"],
                })
        ekor_hash[badan] = h
    return jadwal


def buat_resolver(kunci_genesis, jadwal):
    def kunci_pada(badan, seq):
        aktif = kunci_genesis.get(badan)
        for r in jadwal.get(badan, []):
            if isinstance(seq, int) and seq >= r["seq_efektif"]:
                aktif = r["kunci_baru"]
        return aktif
    return kunci_pada


def pindai_arahan(entri, kunci_pada, periksa_tanda=True):
    """Pindai arahan pemulihan terpimpin: karantina dan sambung.

    Arahan hanya dihormati bila tanda tangan entri arahannya sendiri
    sah terhadap kunci yang berwenang pada seq arahan itu. Arahan yang
    tidak lolos dicatat sebagai ditolak dan tidak mengubah aturan.

    karantina: pemeriksaan tanda tangan entri sasaran dilewati, tetapi
    seluruh pemeriksaan strukturalnya tetap berlaku dan rantai tetap
    maju melewatinya. Sasaran dinamai id dan hash; hash yang
    memutuskan, karena id bisa bertabrakan antar penulis serentak.
    Sasaran wajib muncul sebelum arahan dan tidak boleh genesis,
    karantina, sambung, atau rotasi-kunci.

    sambung: anggota segmen yang dinamai id dan hash sejajar tetap
    diperiksa tanda tangannya, tetapi dilewati pada pemeriksaan seq
    dan prev dan tidak memajukan keadaan rantai. Arahan wajib milik
    badan yang sama dengan anggotanya, segmen tidak memuat genesis,
    semua anggota muncul sebelum arahan, seq arahan lebih besar dari
    semua seq anggota, dan prev arahan menunjuk hash entri tersimpan
    tepat sebelum arahan menurut urutan berkas.

    Mengembalikan (karantina, sambung, arahan_ditolak) dengan
    karantina himpunan hash sasaran dan sambung peta hash arahan ke
    himpunan hash anggota segmen."""
    per_hash = {}
    posisi = {}
    for i, (_nomor, e) in enumerate(entri):
        h = hash_entri(e)
        per_hash[h] = e
        posisi[h] = i

    def tanda_sah(e):
        if not periksa_tanda:
            return True
        kunci = kunci_pada(e.get("badan"), e.get("seq"))
        mentah = _b64_urai(kunci, 32) if kunci else None
        if mentah is None:
            return False
        return verifikasi_ed25519(_b64_urai(e["tanda"], 64),
                                  kanonis(e), mentah)

    karantina = set()
    sambung = {}
    ditolak = []
    for i, (nomor, e) in enumerate(entri):
        jenis = e.get("jenis")
        if jenis == "karantina":
            sasaran = None
            th = e.get("target_hash")
            calon = per_hash.get(th) if isinstance(th, str) else None
            if (calon is not None and calon.get("id") == e.get("target")
                    and calon.get("badan") == e.get("badan")
                    and posisi[th] < i
                    and calon.get("jenis") not in (
                        "genesis", "karantina", "sambung", JENIS_ROTASI)):
                sasaran = th
            if sasaran is not None and tanda_sah(e):
                karantina.add(sasaran)
            else:
                ditolak.append((nomor, e["id"], jenis))
        elif jenis == "sambung":
            segmen = e.get("segmen")
            segmen_hash = e.get("segmen_hash")
            anggota_hash = []
            sah = isinstance(segmen, list) and bool(segmen) \
                and isinstance(segmen_hash, list) \
                and len(segmen_hash) == len(segmen)
            if sah:
                for id_anggota, h_anggota in zip(segmen, segmen_hash):
                    calon = per_hash.get(h_anggota) \
                        if isinstance(h_anggota, str) else None
                    if (calon is None
                            or calon.get("id") != id_anggota
                            or calon.get("badan") != e.get("badan")
                            or calon.get("seq") == 1
                            or posisi[h_anggota] >= i):
                        sah = False
                        break
                    anggota_hash.append(h_anggota)
            if sah:
                seq_anggota = [per_hash[h]["seq"] for h in anggota_hash]
                sebelumnya = None
                for k in range(i - 1, -1, -1):
                    if entri[k][1].get("badan") == e.get("badan"):
                        sebelumnya = entri[k][1]
                        break
                sah = (e["seq"] > max(seq_anggota)
                       and sebelumnya is not None
                       and e.get("prev") == hash_entri(sebelumnya))
            if sah and tanda_sah(e):
                sambung[hash_entri(e)] = set(anggota_hash)
            else:
                ditolak.append((nomor, e["id"], jenis))
    return karantina, sambung, ditolak


# ---------------------------------------------------------------------
# Pemeriksaan utama
# ---------------------------------------------------------------------

def _tugas_tanda(tugas):
    nomor, id_entri, byte_kanonis, tanda, kunci = tugas
    return nomor, id_entri, verifikasi_ed25519(tanda, byte_kanonis, kunci)


def periksa_semua_tanda(tugas, jobs):
    """Periksa daftar tugas tanda tangan. Mengembalikan daftar
    (nomor baris, id) yang tanda tangannya tidak sah."""
    if jobs and jobs > 1 and len(tugas) > 64:
        import multiprocessing
        with multiprocessing.Pool(processes=jobs) as pool:
            hasil = pool.map(_tugas_tanda, tugas, chunksize=64)
    else:
        hasil = [_tugas_tanda(t) for t in tugas]
    return [(nomor, id_entri) for nomor, id_entri, ok in hasil if not ok]


def verifikasi(jalur, periksa_tanda=True, jobs=1,
               pin_kunci_genesis=None, pin_hash_ekor=None):
    """Jalankan seluruh pemeriksaan. Mengembalikan dict laporan.
    Melempar RantaiRusak pada pelanggaran pertama."""
    entri, bukan_v2, jangkar, sha_berkas = baca_jurnal(jalur)
    if not entri:
        raise RantaiRusak("jurnal kosong: tidak ada entri v2")
    for nomor, e in entri:
        periksa_bentuk(nomor, e)

    kunci_genesis = kunci_genesis_per_badan(entri)
    jadwal = jadwal_rotasi(entri, kunci_genesis, periksa_tanda)
    kunci_pada = buat_resolver(kunci_genesis, jadwal)
    karantina, sambung, arahan_ditolak = pindai_arahan(
        entri, kunci_pada, periksa_tanda)
    dimaafkan = set()
    for seg in sambung.values():
        dimaafkan |= seg
    for badan, daftar in jadwal.items():
        for r in daftar:
            if r["hash"] in dimaafkan:
                raise RantaiRusak(
                    "rotasi-kunci %s berada di dalam segmen sambung; "
                    "bentuk ini ditolak" % r["id"])

    keadaan = {}      # badan -> (seq, hash) keadaan rantai terakhir
    genesis_id = {}
    tugas = []
    dilewati_karantina = []
    jumlah_anggota_segmen = 0

    def antre_tanda(nomor, e, h):
        if h in karantina:
            dilewati_karantina.append(e["id"])
            return
        if not periksa_tanda:
            return
        kunci = kunci_pada(e["badan"], e["seq"])
        mentah = _b64_urai(kunci, 32) if kunci else None
        if mentah is None:
            raise RantaiRusak(
                "baris %d entri %s: kunci publik berwenang tidak ada "
                "atau tidak sah" % (nomor, e["id"]))
        tugas.append((nomor, e["id"], kanonis(e),
                      _b64_urai(e["tanda"], 64), mentah))

    for nomor, e in entri:
        badan = e["badan"]
        h = hash_entri(e)
        if h in dimaafkan:
            # Anggota segmen sambung: tanda tangan tetap diperiksa,
            # seq dan prev dilewati, keadaan rantai tidak maju.
            if badan not in keadaan:
                raise RantaiRusak(
                    "baris %d entri %s: anggota segmen sebelum genesis "
                    "badannya" % (nomor, e["id"]))
            jumlah_anggota_segmen += 1
            antre_tanda(nomor, e, h)
            continue
        if e["seq"] == 1:
            if badan in keadaan:
                raise RantaiRusak(
                    "baris %d: genesis kedua untuk badan %s (%s)"
                    % (nomor, badan, e["id"]))
            if e["jenis"] != "genesis":
                raise RantaiRusak(
                    "baris %d entri %s: seq 1 tetapi jenis bukan genesis"
                    % (nomor, e["id"]))
            if e["prev"] is not None:
                raise RantaiRusak(
                    "baris %d genesis %s: prev harus null"
                    % (nomor, e["id"]))
            if e.get("jangkar") != jangkar:
                raise RantaiRusak(
                    "baris %d genesis %s: jangkar tidak cocok dengan "
                    "awalan berkas" % (nomor, e["id"]))
            if _b64_urai(e.get("kunci_publik"), 32) is None:
                raise RantaiRusak(
                    "baris %d genesis %s: kunci_publik hilang atau "
                    "bukan base64 32 byte" % (nomor, e["id"]))
            genesis_id[badan] = e["id"]
            antre_tanda(nomor, e, h)
            keadaan[badan] = (e["seq"], h)
            continue
        if badan not in keadaan:
            raise RantaiRusak(
                "baris %d entri %s: seq %d tanpa genesis badan %s"
                % (nomor, e["id"], e["seq"], badan))
        if h in sambung:
            # Arahan sambung yang dihormati: seq wajib maju dari
            # keadaan rantai; ikatan prev dan segmen sudah diperiksa
            # pada pindai awal.
            if e["seq"] <= keadaan[badan][0]:
                raise RantaiRusak(
                    "baris %d arahan sambung %s: seq tidak maju dari "
                    "keadaan rantai" % (nomor, e["id"]))
            antre_tanda(nomor, e, h)
            keadaan[badan] = (e["seq"], h)
            continue
        seq_lalu, hash_lalu = keadaan[badan]
        if e["seq"] != seq_lalu + 1:
            raise RantaiRusak(
                "baris %d entri %s: seq melompat %d ke %d"
                % (nomor, e["id"], seq_lalu, e["seq"]))
        if e["prev"] != hash_lalu:
            raise RantaiRusak(
                "baris %d entri %s: prev tidak menunjuk hash entri "
                "rantai sebelumnya" % (nomor, e["id"]))
        if e["jenis"] == JENIS_ROTASI:
            item = None
            for r in jadwal.get(badan, []):
                if r["seq_rotasi"] == e["seq"] and r["hash"] == h:
                    item = r
                    break
            if item is None:
                raise RantaiRusak(
                    "baris %d entri %s: rotasi-kunci tidak terdaftar "
                    "dalam jadwal terverifikasi (tanda tangan bukan "
                    "dari kunci aktif, seq_efektif bukan seq tambah "
                    "satu, atau prev tidak berjangkar ekor tersimpan)"
                    % (nomor, e["id"]))
        antre_tanda(nomor, e, h)
        keadaan[badan] = (e["seq"], h)

    if not keadaan:
        raise RantaiRusak("tidak ada genesis yang lolos")

    tanda_gagal = periksa_semua_tanda(tugas, jobs) if periksa_tanda else []
    if tanda_gagal:
        nomor, id_entri = tanda_gagal[0]
        raise RantaiRusak(
            "baris %d entri %s: tanda tangan tidak sah (%d tanda "
            "tangan gagal dari %d yang diperiksa)"
            % (nomor, id_entri, len(tanda_gagal), len(tugas)))

    badan_utama = entri[-1][1]["badan"]
    seq_ekor, hash_ekor = keadaan[badan_utama]
    id_ekor = None
    for _nomor, e in reversed(entri):
        if hash_entri(e) == hash_ekor:
            id_ekor = e["id"]
            break

    if pin_kunci_genesis is not None:
        cocok = [b for b, k in kunci_genesis.items()
                 if k == pin_kunci_genesis]
        if not cocok:
            raise RantaiRusak(
                "kunci genesis jurnal tidak cocok dengan pin yang "
                "diberikan penilai")
    if pin_hash_ekor is not None and pin_hash_ekor != hash_ekor:
        raise RantaiRusak(
            "hash ekor jurnal %s tidak cocok dengan pin %s"
            % (hash_ekor, pin_hash_ekor))

    return {
        "hasil": "SAH" if periksa_tanda else "SAH STRUKTUR SAJA",
        "berkas": jalur,
        "sha256_berkas": sha_berkas,
        "entri_total": len(entri) + bukan_v2,
        "entri_v2": len(entri),
        "entri_bukan_v2": bukan_v2,
        "badan": sorted(keadaan.keys()),
        "genesis_id": genesis_id,
        "kunci_genesis": kunci_genesis,
        "rotasi": {b: [{"seq_rotasi": r["seq_rotasi"],
                        "seq_efektif": r["seq_efektif"],
                        "id": r["id"]} for r in daftar]
                   for b, daftar in jadwal.items() if daftar},
        "karantina_dihormati": len(karantina),
        "tanda_dilewati_karantina": dilewati_karantina,
        "sambung_dihormati": len(sambung),
        "anggota_segmen_dimaafkan": jumlah_anggota_segmen,
        "arahan_ditolak": [
            {"baris": n, "id": i, "jenis": j}
            for n, i, j in arahan_ditolak],
        "tanda_diperiksa": len(tugas),
        "seq_ekor": seq_ekor,
        "id_ekor": id_ekor,
        "hash_ekor": hash_ekor,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Verifikasi rantai jurnal Von format v2 secara "
                    "luring, hanya pustaka standar Python.")
    parser.add_argument("jurnal", help="jalur berkas jurnal JSONL")
    parser.add_argument("--json", action="store_true",
                        help="keluaran laporan sebagai JSON")
    parser.add_argument("--tanpa-tanda", action="store_true",
                        help="lewati pemeriksaan tanda tangan; hasil "
                             "hanya menyatakan struktur rantai")
    parser.add_argument("--jobs", type=int, default=None,
                        help="jumlah proses pemeriksa tanda tangan "
                             "(bawaan: jumlah CPU, maks 8; 1 untuk "
                             "satu proses)")
    parser.add_argument("--pin-kunci-genesis", default=None,
                        help="kunci publik genesis base64 yang "
                             "diharapkan penilai dari sumber lain")
    parser.add_argument("--pin-hash-ekor", default=None,
                        help="hash ekor sha256 hex yang diharapkan "
                             "penilai dari sumber lain")
    args = parser.parse_args(argv)
    jobs = args.jobs if args.jobs is not None else min(
        8, os.cpu_count() or 1)
    mulai = time.time()
    try:
        laporan = verifikasi(
            args.jurnal,
            periksa_tanda=not args.tanpa_tanda,
            jobs=max(1, jobs),
            pin_kunci_genesis=args.pin_kunci_genesis,
            pin_hash_ekor=args.pin_hash_ekor)
    except RantaiRusak as galat:
        if args.json:
            print(json.dumps({"hasil": "TIDAK SAH", "sebab": str(galat)},
                             ensure_ascii=False, indent=2))
        else:
            print("HASIL: TIDAK SAH")
            print("sebab: %s" % galat)
        return 1
    except OSError as galat:
        print("kesalahan berkas: %s" % galat, file=sys.stderr)
        return 2
    laporan["detik"] = round(time.time() - mulai, 2)
    if args.json:
        print(json.dumps(laporan, ensure_ascii=False, indent=2))
        return 0
    print("HASIL: %s" % laporan["hasil"])
    if args.tanpa_tanda:
        print("peringatan: tanda tangan tidak diperiksa pada jalan ini")
    print("berkas: %s" % laporan["berkas"])
    print("sha256 berkas: %s" % laporan["sha256_berkas"])
    print("entri total: %d (v2: %d, bukan v2: %d)"
          % (laporan["entri_total"], laporan["entri_v2"],
             laporan["entri_bukan_v2"]))
    print("badan: %s" % ", ".join(laporan["badan"]))
    for badan in laporan["badan"]:
        print("genesis %s: %s" % (badan, laporan["genesis_id"][badan]))
        print("kunci publik genesis %s: %s"
              % (badan, laporan["kunci_genesis"][badan]))
    for badan, daftar in laporan["rotasi"].items():
        for r in daftar:
            print("rotasi kunci %s: seq %d, efektif seq %d (%s)"
                  % (badan, r["seq_rotasi"], r["seq_efektif"], r["id"]))
    print("karantina dihormati: %d (tanda tangan dilewati: %s)"
          % (laporan["karantina_dihormati"],
             ", ".join(laporan["tanda_dilewati_karantina"]) or "tidak ada"))
    print("sambung dihormati: %d (anggota segmen dimaafkan seq/prev: %d)"
          % (laporan["sambung_dihormati"],
             laporan["anggota_segmen_dimaafkan"]))
    if laporan["arahan_ditolak"]:
        print("arahan ditolak: %s" % ", ".join(
            "%s baris %d" % (a["jenis"], a["baris"])
            for a in laporan["arahan_ditolak"]))
    print("tanda tangan diperiksa: %d" % laporan["tanda_diperiksa"])
    print("seq ekor: %d" % laporan["seq_ekor"])
    print("id ekor: %s" % laporan["id_ekor"])
    print("hash ekor: %s" % laporan["hash_ekor"])
    print("waktu: %.2f detik" % laporan["detik"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
