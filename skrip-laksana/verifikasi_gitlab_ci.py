#!/usr/bin/env python3
# SKRIP-LAKSANA: panen bukti akhir penulis kedua GitLab CI
# (modal butir 2, lanjutan tempatkan_gitlab_ci).
#
# Memeriksa pipeline terakhir ref main di proyek
# von-protocol-undying-entity-group/von-protocol-undying-entity:
#   - status job 'sesi' hijau;
#   - commit-balik 'sesi: badan bangun dan bekerja di GitLab CI'
#     muncul di proyek (sha tercatat);
#   - jurnal proyek yang ditarik dari API divalidasi rantai
#     penuh secara lokal (rantai.validasi_umpan_lengkap) dan
#     ekornya tercatat.
# Pipeline masih berjalan -> TERTAHAN (bukan gagal). Pipeline
# gagal -> GAGAL dengan potongan jejak job 'sesi' (disaring).
import os, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alat_laksana as al

GRUP = "von-protocol-undying-entity-group"
PROYEK = "von-protocol-undying-entity"
API = "https://gitlab.com/api/v4"
JALUR_TERKODE = urllib.parse.quote(f"{GRUP}/{PROYEK}", safe="")
PESAN_KOMIT = "sesi: badan bangun dan bekerja di GitLab CI"


def main():
    token = al.token_toko("gitlab")
    if not token:
        al.bukti("layanan 'gitlab' belum ada di toko kredensial")
        return al.selesai_tertahan(
            "bergantung-segel: token GitLab belum tersegel di toko")
    st, proyek = al.http_json(
        "GET", f"{API}/projects/{JALUR_TERKODE}", token=token,
        timeout=30)
    if st != 200 or not isinstance(proyek, dict):
        return al.selesai_gagal(
            f"proyek tidak terjangkau (status {st})")
    id_proyek = proyek["id"]

    st, daftar = al.http_json(
        "GET", f"{API}/projects/{id_proyek}/pipelines?ref=main"
               f"&per_page=5", token=token, timeout=30)
    if st != 200 or not isinstance(daftar, list) or not daftar:
        return al.selesai_tertahan(
            f"belum ada pipeline ref main yang terbaca "
            f"(status {st})")
    terakhir = daftar[0]
    id_pipa, status = terakhir.get("id"), terakhir.get("status")
    al.bukti(f"pipeline terakhir ref main: id {id_pipa}, "
             f"status {status}")
    st_d, det = al.http_json(
        "GET", f"{API}/projects/{id_proyek}/pipelines/{id_pipa}",
        token=token, timeout=30)
    if isinstance(det, dict):
        al.bukti(f"rincian pipeline {id_pipa}: sumber="
                 f"{det.get('source')}, failure_reason="
                 f"{det.get('failure_reason')}, yaml_errors="
                 f"{det.get('yaml_errors')}")
    if status in ("created", "waiting_for_resource", "preparing",
                  "pending", "running", "scheduled"):
        return al.selesai_tertahan(
            f"pipeline {id_pipa} masih berstatus {status}")
    if status != "success":
        st, jobs = al.http_json(
            "GET", f"{API}/projects/{id_proyek}/pipelines/"
                   f"{id_pipa}/jobs", token=token, timeout=30)
        potongan = ""
        if isinstance(jobs, list):
            for j in jobs:
                al.bukti(f"job pipeline {id_pipa}: "
                         f"{j.get('name')} -> {j.get('status')}")
                if j.get("name") == "sesi":
                    st, jejak = al.http(
                        "GET", f"{API}/projects/{id_proyek}/jobs/"
                               f"{j['id']}/trace", token=token,
                        timeout=30)
                    potongan = al.saring(jejak)[-600:]
        if not potongan:
            # Tidak ada jejak job 'sesi': kegagalan kemungkinan
            # di tingkat konfigurasi. Lint berkas CI dari repo.
            berkas_ci = urllib.parse.quote(".gitlab-ci.yml",
                                           safe="")
            st, mentah = al.http(
                "GET", f"{API}/projects/{id_proyek}/repository/"
                       f"files/{berkas_ci}/raw?ref=main",
                token=token, mentah=True, timeout=30)
            if st == 200:
                st, lint = al.http_json(
                    "POST", f"{API}/projects/{id_proyek}/ci/lint",
                    token=token,
                    data={"content": mentah.decode(
                        "utf-8", "replace")},
                    bentuk="json", timeout=30)
                if isinstance(lint, dict):
                    al.bukti(f"lint .gitlab-ci.yml: valid="
                             f"{lint.get('valid')}, errors="
                             f"{lint.get('errors')}, warnings="
                             f"{lint.get('warnings')}")
        return al.selesai_gagal(
            f"pipeline {id_pipa} berakhir {status}. Jejak job "
            f"'sesi' (ekor): {potongan}")

    st, jobs = al.http_json(
        "GET", f"{API}/projects/{id_proyek}/pipelines/{id_pipa}/jobs",
        token=token, timeout=30)
    job_sesi = None
    if isinstance(jobs, list):
        job_sesi = next((j for j in jobs
                         if j.get("name") == "sesi"), None)
    al.bukti(f"job 'sesi' pada pipeline {id_pipa}: "
             f"{job_sesi.get('status') if job_sesi else 'tidak ditemukan'}")
    if not job_sesi or job_sesi.get("status") != "success":
        return al.selesai_gagal(
            "pipeline sukses tetapi job 'sesi' tidak hijau/"
            "tidak ditemukan")

    st, komit = al.http_json(
        "GET", f"{API}/projects/{id_proyek}/repository/commits"
               f"?ref_name=main&per_page=20", token=token,
        timeout=30)
    sha_balik = None
    if isinstance(komit, list):
        for k in komit:
            if (k.get("title") or "") == PESAN_KOMIT:
                sha_balik = k.get("id")
                break
    al.bukti(f"commit-balik '{PESAN_KOMIT}': "
             f"{'sha ' + sha_balik if sha_balik else 'BELUM ADA'}")
    if not sha_balik:
        return al.selesai_tertahan(
            "pipeline hijau tetapi commit-balik sesi GitLab CI "
            "belum muncul di proyek")

    berkas = urllib.parse.quote("paket-bangun/jurnal.jsonl",
                                 safe="")
    st, mentah = al.http(
        "GET", f"{API}/projects/{id_proyek}/repository/files/"
               f"{berkas}/raw?ref=main",
        token=token, mentah=True, timeout=120)
    if st != 200:
        return al.selesai_gagal(
            f"jurnal proyek tidak tertarik (status {st})")
    import io, json
    entri = [json.loads(b) for b in
             io.BytesIO(mentah).read().decode("utf-8").splitlines()
             if b.strip()]
    sys.path.insert(0, al.AKAR_PAKET)
    from rantai import validasi_umpan_lengkap
    berkas_tmp = os.path.join(al.AKAR_PAKET, "paket-bangun",
                              ".jurnal-gitlab-tarik.jsonl")
    try:
        with open(berkas_tmp, "wb") as f:
            f.write(mentah)
        val = validasi_umpan_lengkap(entri, berkas_tmp)
    finally:
        if os.path.exists(berkas_tmp):
            os.remove(berkas_tmp)
    al.bukti(f"jurnal proyek GitLab: {len(entri)} entri, "
             f"validasi rantai penuh SAH, ekor seq "
             f"{val['seq_ekor']} id {entri[-1].get('id')}")
    return al.selesai_ok()


if __name__ == "__main__":
    sys.exit(main())
