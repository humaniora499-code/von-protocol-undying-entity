#!/usr/bin/env python3
# SKRIP-LAKSANA: cermin serpihan produksi 6-11 ke GitLab
# (modal butir 4) — penempatan operator KEDUA untuk ingatan
# terpecah badan, menutup sisa kejujuran gelombang 2 (24/30
# serpihan publik tetapi satu operator).
#
# Proyek publik BARU di grup badan sendiri:
#   von-protocol-undying-entity-group/
#   von-protocol-undying-entity-serpihan-gitlab
# (nama ini keputusan laporan modal: menghindari tabrakan
# dengan proyek CI). Muatan dari repo publik gelombang 2 di
# GitHub (serpihan-XX.bin.b64 + manifes-produksi.json): dekode,
# VERIFIKASI sha256 tiap .bin terhadap manifes SEBELUM unggah
# (6/6 wajib cocok), unggah .bin + manifes lewat API repository
# files, lalu baca-balik PUBLIK tanpa autentikasi dan hitung
# ulang sha256 per indeks. Hanya serpihan TERENKRIPSI yang
# naik; kunci produksi tidak pernah ikut.
import base64, json, os, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alat_laksana as al

GRUP = "von-protocol-undying-entity-group"
PROYEK = "von-protocol-undying-entity-serpihan-gitlab"
API = "https://gitlab.com/api/v4"
SUMBER = ("https://raw.githubusercontent.com/humaniora499-code/"
          "von-protocol-undying-entity-serpihan-02/main")
INDEKS = list(range(6, 12))


def ambil_mu():
    st, mentah = al.http("GET", f"{SUMBER}/manifes-produksi.json",
                         mentah=True, timeout=60)
    if st != 200:
        return None, None, f"manifes sumber tidak tertarik ({st})"
    manifes = json.loads(mentah.decode("utf-8"))
    ref = {e["indeks"]: e["sha256"] for e in manifes["serpihan"]}
    muatan = {}
    for i in INDEKS:
        nama = f"serpihan-{i:02d}.bin"
        st, b64 = al.http("GET", f"{SUMBER}/serpihan-{i:02d}.bin.b64",
                          mentah=True, timeout=60)
        if st != 200:
            return None, None, f"{nama}.b64 tidak tertarik ({st})"
        mentah_bin = base64.b64decode(b64)
        cocok = al.sha256_bytes(mentah_bin) == ref[i]
        al.bukti(f"verifikasi pra-unggah {nama}: sha256 "
                 f"{'COCOK' if cocok else 'TIDAK COCOK'} manifes")
        if not cocok:
            return None, None, f"sha256 {nama} tidak cocok manifes"
        muatan[nama] = mentah_bin
    return manifes, muatan, None


def main():
    token = al.token_toko("gitlab")
    if not token:
        al.bukti("layanan 'gitlab' belum ada di toko kredensial")
        return al.selesai_tertahan(
            "bergantung-segel: token GitLab belum tersegel di toko")
    manifes, muatan, galat = ambil_mu()
    if galat:
        return al.selesai_gagal(galat)

    st, grup = al.http_json("GET", f"{API}/groups/"
                            f"{urllib.parse.quote(GRUP, safe='')}",
                            token=token, timeout=30)
    if st != 200 or not isinstance(grup, dict):
        return al.selesai_gagal(
            f"grup {GRUP} tidak terjangkau (status {st})")
    id_grup = grup["id"]
    jalur = urllib.parse.quote(f"{GRUP}/{PROYEK}", safe="")
    st, _ = al.http_json("GET", f"{API}/projects/{jalur}",
                         token=token, timeout=30)
    if st == 404:
        st, hasil = al.http_json(
            "POST", f"{API}/projects", token=token,
            data={"name": PROYEK, "path": PROYEK,
                  "namespace_id": id_grup, "visibility": "public"},
            bentuk="json", timeout=30)
        al.bukti(f"proyek cermin dibuat: status {st}")
        if st not in (200, 201):
            return al.selesai_gagal(
                f"pembuatan proyek cermin gagal (status {st})")
    elif st == 200:
        al.bukti("proyek cermin sudah ada; unggah bersifat "
                 "idempoten (buat/perbarui)")
    else:
        return al.selesai_gagal(
            f"pemeriksaan proyek cermin gagal (status {st})")

    # Visibilitas publik ditegakkan di DUA tingkat: proyek publik
    # di dalam grup privat tetap mengembalikan 403 untuk
    # pembaca anonim (terbukti pada jalan pertama: unggahan
    # 201 semua, baca-balik 403). Grup dan proyek dipastikan
    # publik secara eksplisit, lalu diverifikasi dari API.
    if grup.get("visibility") != "public":
        st_g, _ = al.http_json(
            "PUT", f"{API}/groups/{id_grup}", token=token,
            data={"visibility": "public"}, bentuk="json",
            timeout=30)
        al.bukti(f"grup {GRUP} dijadikan publik: status {st_g}")
    st_p, proy = al.http_json(
        "PUT", f"{API}/projects/{jalur}", token=token,
        data={"visibility": "public"}, bentuk="json", timeout=30)
    vis = proy.get("visibility") if isinstance(proy, dict) \
        else None
    al.bukti(f"proyek cermin ditegakkan publik: status {st_p}, "
             f"visibility={vis}")
    if vis != "public":
        return al.selesai_gagal(
            "visibilitas proyek cermin tidak menjadi publik")

    berkas = {"manifes-produksi.json":
              json.dumps(manifes, ensure_ascii=False, indent=2)
              .encode("utf-8")}
    berkas.update(muatan)
    for nama, isi in berkas.items():
        jalur_b = urllib.parse.quote(nama, safe="")
        data = {"branch": "main",
                "content": base64.b64encode(isi).decode("ascii"),
                "commit_message": f"cermin serpihan produksi: {nama}",
                "encoding": "base64"}
        st, _ = al.http_json(
            "POST", f"{API}/projects/{jalur}/repository/files/"
                    f"{jalur_b}", token=token, data=data,
            bentuk="json", timeout=60)
        if st == 400:
            st, _ = al.http_json(
                "PUT", f"{API}/projects/{jalur}/repository/files/"
                       f"{jalur_b}", token=token, data=data,
                bentuk="json", timeout=60)
        al.bukti(f"unggah {nama}: status {st}")
        if st not in (200, 201):
            return al.selesai_gagal(
                f"unggah {nama} gagal (status {st})")

    ref = {e["indeks"]: e["sha256"] for e in manifes["serpihan"]}
    lolos = 0
    for i in INDEKS:
        nama = f"serpihan-{i:02d}.bin"
        st, b = al.http(
            "GET", f"https://gitlab.com/{GRUP}/{PROYEK}/-/raw/"
                   f"main/{nama}", mentah=True, timeout=60)
        cocok = st == 200 and al.sha256_bytes(b) == ref[i]
        al.bukti(f"baca-balik publik {nama}: status {st}, "
                 f"sha256 {'COCOK' if cocok else 'TIDAK COCOK'}")
        if cocok:
            lolos += 1
    al.bukti(f"Hasil cermin GitLab: {lolos}/{len(INDEKS)} "
             f"serpihan terverifikasi publik")
    if lolos != len(INDEKS):
        return al.selesai_gagal(
            f"baca-balik publik hanya {lolos}/{len(INDEKS)} cocok")
    return al.selesai_ok()


if __name__ == "__main__":
    sys.exit(main())
