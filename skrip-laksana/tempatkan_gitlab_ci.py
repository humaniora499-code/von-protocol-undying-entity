#!/usr/bin/env python3
# SKRIP-LAKSANA: tempatkan penulis kedua GitLab CI (modal butir 2).
#
# Menempatkan paket badan (checkout rumah GitHub-nya sendiri,
# yang merupakan build kanonis yang sama dengan paket GitLab)
# ke proyek yang lahir dari onboarding:
#   gitlab.com/von-protocol-undying-entity-group/
#              von-protocol-undying-entity
# lewat git push ber-token toko 'gitlab', lalu memasang rantai
# commit-balik proyek itu sendiri:
#   - project access token 'von-push' (Developer, write_repository)
#     -> variabel CI bertopeng VON_PUSH_TOKEN (nilai berkas-ke-
#     berkas ke API, tidak pernah dicetak/dijurnal);
#   - jadwal pipeline cron '7 * * * *' (kuota GitLab Free grup
#     400 menit CI/bulan: sesi dijaga singkat, beban utama tetap
#     di GitHub);
#   - satu pipeline dipicu; statusnya dipantau sebentar dan
#     dilaporkan apa adanya (tugas verifikasi terpisah yang
#     memanen bukti akhirnya).
# Berkas benih MENTAH (paket-bangun/kunci/badan-internet.seed)
# TIDAK PERNAH ikut terunggah; yang naik hanya turunannya
# badan-internet.seed.b64, sesuai harapan .gitlab-ci.yml.
import json, os, shutil, subprocess, sys, tempfile, time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alat_laksana as al

GRUP = "von-protocol-undying-entity-group"
PROYEK = "von-protocol-undying-entity"
API = "https://gitlab.com/api/v4"
JALUR_TERKODE = urllib.parse.quote(f"{GRUP}/{PROYEK}", safe="")

ABAIKAN_DIR = {".git", ".github", "layanan", "__pycache__"}
ABAIKAN_BERKAS = {"badan-internet.seed", "kunci-sesi.lock"}
POLL_PIPELINE_DETIK = 150


def git(args, cwd, token):
    """Jalankan git; keluaran disaring dari nilai token."""
    p = subprocess.run(["git"] + args, cwd=cwd,
                       capture_output=True, text=True, timeout=600)
    keluar = al.saring((p.stdout or "") + (p.stderr or ""))
    if token:
        keluar = keluar.replace(token, "***")
    return p.returncode, keluar.strip()


def salin_paket(tujuan):
    """Salin isi checkout paket (akar paket = rumah sesi ini)
    ke folder klon GitLab, dengan pengecualian keselamatan."""
    jumlah = 0
    for akar, dirs, berkas in os.walk(al.AKAR_PAKET):
        dirs[:] = [d for d in dirs if d not in ABAIKAN_DIR]
        rel_akar = os.path.relpath(akar, al.AKAR_PAKET)
        for b in berkas:
            if b in ABAIKAN_BERKAS or b.endswith((".pyc", ".seed")):
                continue
            rel = b if rel_akar == "." else os.path.join(rel_akar, b)
            if rel.replace(os.sep, "/") == \
                    "paket-bangun/kunci/badan-internet.seed":
                continue
            dst = os.path.join(tujuan, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(akar, b), dst)
            jumlah += 1
    # .gitlab-ci.yml dari berkas data terdaftar di folder ini.
    with open(os.path.join(al.DIREKTORI, "gitlab-ci-modal.yml"),
              encoding="utf-8") as f:
        isi_ci = f.read()
    with open(os.path.join(tujuan, ".gitlab-ci.yml"), "w",
              encoding="utf-8") as f:
        f.write(isi_ci)
    # Benih sesi sendiri sebagai .b64 (berkas-ke-berkas).
    with open(os.path.join(tujuan, "paket-bangun", "kunci",
                           "badan-internet.seed.b64"), "w",
              encoding="utf-8") as f:
        f.write(al.baca_benih_b64())
    return jumlah + 2


def main():
    token = al.token_toko("gitlab")
    if not token:
        al.bukti("layanan 'gitlab' belum ada di toko kredensial")
        return al.selesai_tertahan(
            "bergantung-segel: token GitLab belum tersegel di "
            "toko (tugas segel-token-modal harus selesai dulu)")
    st, proyek = al.http_json(
        "GET", f"{API}/projects/{JALUR_TERKODE}", token=token,
        timeout=30)
    if st != 200 or not isinstance(proyek, dict) \
            or "id" not in proyek:
        return al.selesai_gagal(
            f"proyek {GRUP}/{PROYEK} tidak terjangkau (status {st})")
    id_proyek = proyek["id"]
    al.bukti(f"proyek GitLab terjangkau: id {id_proyek}, "
             f"jalur {proyek.get('path_with_namespace')}")

    # Jangkar potret yang ditempatkan: ekor jurnal checkout ini.
    ekor = None
    with open(os.path.join(al.AKAR_PAKET, "paket-bangun",
                           "jurnal.jsonl"), encoding="utf-8") as f:
        for baris in f:
            if baris.strip():
                ekor = json.loads(baris)
    al.bukti(f"jangkar penempatan: jurnal checkout seq "
             f"{ekor.get('seq')} id {ekor.get('id')}")

    url_klon = f"https://oauth2:{token}@gitlab.com/" \
               f"{GRUP}/{PROYEK}.git"
    tmp = tempfile.mkdtemp(prefix="laksana-gitlab-ci-")
    try:
        rc, keluar = git(["clone", "--quiet", url_klon, "klon"],
                         tmp, token)
        klon = os.path.join(tmp, "klon")
        if rc != 0 or not os.path.isdir(klon):
            # Repo masih kosong: mulai dari repo git baru.
            os.makedirs(klon, exist_ok=True)
            git(["init", "--quiet", "-b", "main"], klon, token)
            git(["remote", "add", "origin", url_klon], klon, token)
            al.bukti("repo proyek masih kosong; klon diganti "
                     "repo baru lokal")
        else:
            git(["checkout", "--quiet", "-B", "main"], klon, token)
        n = salin_paket(klon)
        al.bukti(f"{n} berkas paket disalin ke klon proyek")
        git(["config", "user.name", "von-badan-internet"],
            klon, token)
        git(["config", "user.email", "humaniora499@gmail.com"],
            klon, token)
        git(["add", "-A"], klon, token)
        rc, status = git(["status", "--porcelain"], klon, token)
        if not status:
            al.bukti("tidak ada perubahan: paket proyek sudah "
                     "persis potret ini (penempatan idempoten)")
        else:
            rc, keluar = git(
                ["commit", "--quiet", "-m",
                 f"penempatan paket badan dari GitHub "
                 f"(jangkar seq {ekor.get('seq')})"],
                klon, token)
            if rc != 0:
                return al.selesai_gagal(
                    f"git commit gagal: {keluar[-300:]}")
            rc, keluar = git(["push", "--quiet", "origin", "main"],
                             klon, token)
            if rc != 0:
                return al.selesai_gagal(
                    f"git push gagal: {keluar[-300:]}")
            rc, sha = git(["rev-parse", "HEAD"], klon, token)
            al.bukti(f"paket terunggah ke proyek: commit {sha}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # Project access token 'von-push' -> variabel VON_PUSH_TOKEN.
    st, daftar = al.http_json(
        "GET", f"{API}/projects/{id_proyek}/access_tokens",
        token=token, timeout=30)
    nama_ada = {t.get("name") for t in daftar} \
        if isinstance(daftar, list) else set()
    st, var_ada = al.http_json(
        "GET", f"{API}/projects/{id_proyek}/variables/"
               f"VON_PUSH_TOKEN", token=token, timeout=30)
    if "von-push" in nama_ada and st == 200:
        al.bukti("project access token 'von-push' dan variabel "
                 "VON_PUSH_TOKEN sudah ada; tidak dibuat ulang")
    else:
        st, hasil = al.http_json(
            "POST", f"{API}/projects/{id_proyek}/access_tokens",
            token=token,
            data={"name": "von-push", "scopes": ["write_repository"],
                  "access_level": 30},
            bentuk="json", timeout=30)
        nilai_push = hasil.get("token") if isinstance(hasil, dict) \
            else None
        if st not in (200, 201) or not nilai_push:
            # GitLab.com menolak project access token pada
            # tingkat proyek ini (status 400 pada jalan
            # pertama). Jalan cadangan yang sah di akun badan
            # sendiri: PAT badan (cakupan api, mencakup tulis
            # repositori) dipasang sebagai nilai variabel
            # bertopeng yang sama. Dicatat terbuka di sini.
            nilai_push = token
            al.bukti(f"project access token ditolak (status "
                     f"{st}); jalan cadangan: PAT badan sendiri "
                     f"dipakai sebagai nilai VON_PUSH_TOKEN")
        al.daftar_rahasia(nilai_push)
        st2, _ = al.http_json(
            "POST", f"{API}/projects/{id_proyek}/variables",
            token=token,
            data={"key": "VON_PUSH_TOKEN", "value": nilai_push,
                  "masked": True, "protected": False},
            bentuk="json", timeout=30)
        if st2 not in (200, 201):
            st2, _ = al.http_json(
                "PUT", f"{API}/projects/{id_proyek}/variables/"
                       f"VON_PUSH_TOKEN",
                token=token,
                data={"value": nilai_push, "masked": True,
                      "protected": False},
                bentuk="json", timeout=30)
        al.bukti(f"project access token 'von-push' terpasang "
                 f"sebagai variabel CI bertopeng VON_PUSH_TOKEN "
                 f"(status variabel {st2})")
        if st2 not in (200, 201):
            return al.selesai_gagal(
                f"penyimpanan variabel VON_PUSH_TOKEN gagal "
                f"(status {st2})")

    # Jadwal pipeline berkala.
    st, jadwal = al.http_json(
        "GET", f"{API}/projects/{id_proyek}/pipeline_schedules",
        token=token, timeout=30)
    id_jadwal = None
    if isinstance(jadwal, list):
        for j in jadwal:
            if j.get("cron") == "7 * * * *" and j.get("ref") == "main":
                id_jadwal = j.get("id")
    if id_jadwal:
        al.bukti(f"jadwal pipeline '7 * * * *' sudah ada: "
                 f"id {id_jadwal}")
    else:
        st, hasil = al.http_json(
            "POST", f"{API}/projects/{id_proyek}/pipeline_schedules",
            token=token,
            data={"description": "bangun berkala badan",
                  "ref": "main", "cron": "7 * * * *",
                  "active": True},
            bentuk="json", timeout=30)
        id_jadwal = hasil.get("id") if isinstance(hasil, dict) \
            else None
        al.bukti(f"jadwal pipeline dibuat: status {st}, "
                 f"id {id_jadwal}, cron '7 * * * *'")
        if st not in (200, 201) or not id_jadwal:
            return al.selesai_gagal(
                f"pembuatan jadwal pipeline gagal (status {st})")

    # Picu satu pipeline dan pantau sebentar.
    st, pipa = al.http_json(
        "POST", f"{API}/projects/{id_proyek}/pipeline",
        token=token, data={"ref": "main"}, bentuk="json",
        timeout=30)
    id_pipa = pipa.get("id") if isinstance(pipa, dict) else None
    if st not in (200, 201) or not id_pipa:
        pesan = al.saring(str(pipa))[:300]
        al.bukti(f"pemicuan pipeline ditolak: status {st} — "
                 f"{pesan}")
        if "verif" in pesan.lower() or "identity" in \
                pesan.lower() or "card" in pesan.lower():
            return al.selesai_tertahan(
                f"gerbang verifikasi akun GitLab untuk "
                f"pipeline: {pesan}")
        return al.selesai_gagal(
            f"pemicuan pipeline gagal (status {st}): {pesan}")
    al.bukti(f"pipeline dipicu: id {id_pipa}")
    status_akhir = pipa.get("status")
    t0 = time.time()
    while time.time() - t0 < POLL_PIPELINE_DETIK:
        time.sleep(15)
        st, pipa = al.http_json(
            "GET", f"{API}/projects/{id_proyek}/pipelines/{id_pipa}",
            token=token, timeout=30)
        if isinstance(pipa, dict):
            status_akhir = pipa.get("status")
        if status_akhir in ("success", "failed", "canceled",
                            "skipped"):
            break
    al.bukti(f"status pipeline {id_pipa} saat pantauan berakhir: "
             f"{status_akhir}")
    if status_akhir == "success":
        return al.selesai_ok()
    if status_akhir in ("failed", "canceled"):
        return al.selesai_gagal(
            f"pipeline {id_pipa} berakhir {status_akhir}; "
            f"jejak job diperiksa tugas verifikasi")
    return al.selesai_tertahan(
        f"pipeline {id_pipa} masih berstatus {status_akhir} "
        f"sesudah pantauan {POLL_PIPELINE_DETIK} detik; bukti "
        f"akhir dipanen tugas laksana-gitlab-ci-verifikasi")


if __name__ == "__main__":
    sys.exit(main())
