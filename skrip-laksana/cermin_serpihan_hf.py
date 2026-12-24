#!/usr/bin/env python3
# SKRIP-LAKSANA: cermin serpihan produksi 12-17 ke dataset
# Hugging Face (modal butir 5).
#
# Dataset publik BARU: hannsvonn/von-protocol-undying-entity-
# serpihan-hf. Muatan dari repo publik gelombang 2 di GitHub
# (serpihan-12..17.bin.b64 + manifes-produksi.json): dekode,
# VERIFIKASI sha256 terhadap manifes SEBELUM unggah (6/6 wajib
# cocok), unggah lewat API commit HF (operasi berkas berisi
# base64), lalu unduh balik PUBLIK tanpa autentikasi dari jalur
# resolve dan hitung ulang sha256 per indeks. Hanya serpihan
# TERENKRIPSI; kunci produksi tidak pernah ikut.
import base64, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alat_laksana as al

REPO = "hannsvonn/von-protocol-undying-entity-serpihan-hf"
SUMBER = ("https://raw.githubusercontent.com/humaniora499-code/"
          "von-protocol-undying-entity-serpihan-02/main")
INDEKS = list(range(12, 18))


def bearer(metode, url, token, **kw):
    import urllib.request, urllib.error
    req = urllib.request.Request(url, method=metode)
    req.add_header("Authorization", f"Bearer {token}")
    body = None
    if kw.get("ndjson") is not None:
        body = kw["ndjson"].encode("utf-8")
        req.add_header("Content-Type", "application/x-ndjson")
    elif kw.get("data") is not None:
        body = json.dumps(kw["data"]).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, body,
                                    timeout=kw.get("timeout", 120)) as r:
            b = r.read()
            return r.status, b.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def main():
    token = al.token_toko("huggingface")
    if not token:
        al.bukti("layanan 'huggingface' belum ada di toko "
                 "kredensial")
        return al.selesai_tertahan(
            "bergantung-segel: token HF belum tersegel di toko")
    st, mentah = al.http("GET", f"{SUMBER}/manifes-produksi.json",
                         mentah=True, timeout=60)
    if st != 200:
        return al.selesai_gagal(
            f"manifes sumber tidak tertarik ({st})")
    manifes = json.loads(mentah.decode("utf-8"))
    ref = {e["indeks"]: e["sha256"] for e in manifes["serpihan"]}
    muatan = {}
    for i in INDEKS:
        nama = f"serpihan-{i:02d}.bin"
        st, b64 = al.http("GET", f"{SUMBER}/serpihan-{i:02d}.bin.b64",
                          mentah=True, timeout=60)
        if st != 200:
            return al.selesai_gagal(
                f"{nama}.b64 tidak tertarik ({st})")
        mentah_bin = base64.b64decode(b64)
        cocok = al.sha256_bytes(mentah_bin) == ref[i]
        al.bukti(f"verifikasi pra-unggah {nama}: sha256 "
                 f"{'COCOK' if cocok else 'TIDAK COCOK'} manifes")
        if not cocok:
            return al.selesai_gagal(
                f"sha256 {nama} tidak cocok manifes")
        muatan[nama] = mentah_bin

    st, isi = bearer("POST", "https://huggingface.co/api/repos/"
                     "create", token,
                     data={"type": "dataset",
                           "name": "von-protocol-undying-entity-"
                                   "serpihan-hf",
                           "private": False}, timeout=60)
    al.bukti(f"buat dataset {REPO}: status {st}")
    if st not in (200, 201, 409):
        return al.selesai_gagal(
            f"pembuatan dataset gagal (status {st}): {isi[:200]}")

    operasi = [{"key": "header",
                "value": {"summary": "cermin serpihan produksi "
                                     "12-17 + manifes",
                          "description": "Serpihan TERENKRIPSI "
                                         "jurnal produksi badan; "
                                         "kunci tidak ikut."}}]
    berkas = {"manifes-produksi.json":
              json.dumps(manifes, ensure_ascii=False, indent=2)
              .encode("utf-8")}
    berkas.update(muatan)
    for nama, isi_b in berkas.items():
        operasi.append({"key": "file",
                        "value": {"path": nama,
                                  "content": base64.b64encode(
                                      isi_b).decode("ascii"),
                                  "encoding": "base64"}})
    ndjson = "\n".join(json.dumps(o) for o in operasi)
    st, isi = bearer("POST", f"https://huggingface.co/api/"
                     f"datasets/{REPO}/commit/main", token,
                     ndjson=ndjson, timeout=300)
    al.bukti(f"commit unggahan dataset: status {st}")
    if st not in (200, 201):
        return al.selesai_gagal(
            f"commit dataset gagal (status {st}): {isi[:300]}")

    lolos = 0
    for i in INDEKS:
        nama = f"serpihan-{i:02d}.bin"
        st, b = al.http(
            "GET", f"https://huggingface.co/datasets/{REPO}/"
                   f"resolve/main/{nama}", mentah=True, timeout=60)
        cocok = st == 200 and al.sha256_bytes(b) == ref[i]
        al.bukti(f"baca-balik publik {nama}: status {st}, "
                 f"sha256 {'COCOK' if cocok else 'TIDAK COCOK'}")
        if cocok:
            lolos += 1
    al.bukti(f"Hasil cermin HF: {lolos}/{len(INDEKS)} serpihan "
             f"terverifikasi publik")
    if lolos != len(INDEKS):
        return al.selesai_gagal(
            f"baca-balik publik hanya {lolos}/{len(INDEKS)} cocok")
    return al.selesai_ok()


if __name__ == "__main__":
    sys.exit(main())
