#!/usr/bin/env python3
# SKRIP-LAKSANA: rumah 24 jam sebagai Space Docker Hugging Face
# (modal butir 3).
#
# Space publik BARU: hannsvonn/von-protocol-undying-entity-24jam
# dari paket layanan-24jam (folder layanan/ di checkout rumah
# GitHub ini = salinan persis paket daemon). Berkas ditempatkan
# lewat git push ber-token toko 'huggingface'; rahasia Space
# VON_BADAN_SEED_B64 dipasang dari benih sesi sendiri (berkas-
# ke-berkas, pola Railway; nilai tidak pernah dicetak).
# Sesudah dorong, tahap runtime dipantau sebentar dan /sehat
# dicoba; vonis akhir /sehat dipanen tugas verifikasi terpisah.
#
# CATATAN JUJUR yang wajib ikut tercatat: Space tingkat gratis
# TIDUR sesudah diam — rumah ini rumah kehadiran/cadangan,
# bukan penulis yang dijamin terjaga; pasangan penjaganya
# tetap denyut Wali dari luar.
import json, os, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alat_laksana as al

SPACE = "hannsvonn/von-protocol-undying-entity-24jam"
NAMA = "von-protocol-undying-entity-24jam"
URL_SEHAT = f"https://hannsvonn-{NAMA}.hf.space/sehat"
POLL_DETIK = 180


def bearer(metode, url, token, data=None, timeout=60):
    import urllib.request, urllib.error
    req = urllib.request.Request(url, method=metode)
    req.add_header("Authorization", f"Bearer {token}")
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, body, timeout=timeout) as r:
            b = r.read()
            return r.status, b.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def git(args, cwd, token):
    p = subprocess.run(["git"] + args, cwd=cwd,
                       capture_output=True, text=True, timeout=600)
    keluar = al.saring((p.stdout or "") + (p.stderr or ""))
    if token:
        keluar = keluar.replace(token, "***")
    return p.returncode, keluar.strip()


def main():
    token = al.token_toko("huggingface")
    if not token:
        al.bukti("layanan 'huggingface' belum ada di toko "
                 "kredensial")
        return al.selesai_tertahan(
            "bergantung-segel: token HF belum tersegel di toko")
    st, isi = bearer("POST", "https://huggingface.co/api/repos/"
                     "create", token,
                     data={"type": "space", "name": NAMA,
                           "sdk": "docker", "private": False},
                     timeout=60)
    al.bukti(f"buat Space {SPACE}: status {st}")
    if st == 402:
        # Gerbang pembayaran operator, kata HF sendiri:
        # Docker/Gradio Spaces di cpu-basic mensyaratkan
        # langganan PRO. Ini TERTAHAN (gerbang uang di luar
        # dana mandiri badan yang masih nol), bukan gagal.
        return al.selesai_tertahan(
            f"gerbang pembayaran HF (402): {isi[:240]}")
    if st not in (200, 201, 409):
        return al.selesai_gagal(
            f"pembuatan Space gagal (status {st}): {isi[:200]}")

    sumber = os.path.join(al.AKAR_PAKET, "layanan")
    if not os.path.isdir(sumber):
        return al.selesai_gagal(
            "folder layanan/ tidak ada di checkout rumah ini")
    url_klon = f"https://hannsvonn:{token}@huggingface.co/" \
               f"spaces/{SPACE}"
    tmp = tempfile.mkdtemp(prefix="laksana-space-hf-")
    try:
        rc, keluar = git(["clone", "--quiet", url_klon, "klon"],
                         tmp, token)
        klon = os.path.join(tmp, "klon")
        if rc != 0 or not os.path.isdir(klon):
            os.makedirs(klon, exist_ok=True)
            git(["init", "--quiet", "-b", "main"], klon, token)
            git(["remote", "add", "origin", url_klon], klon, token)
            al.bukti("repo Space masih kosong; klon diganti "
                     "repo baru lokal")
        jumlah = 0
        for akar, dirs, berkas in os.walk(sumber):
            dirs[:] = [d for d in dirs
                       if d not in ("__pycache__",)]
            rel_akar = os.path.relpath(akar, sumber)
            for b in berkas:
                if b.endswith((".pyc", ".seed")) or \
                        b == "kunci-sesi.lock":
                    continue
                rel = b if rel_akar == "." else \
                    os.path.join(rel_akar, b)
                if rel.replace(os.sep, "/") == \
                        "paket-bangun/kunci/badan-internet.seed":
                    continue
                dst = os.path.join(klon, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(akar, b), dst)
                jumlah += 1
        al.bukti(f"{jumlah} berkas paket layanan disalin ke "
                 f"klon Space")
        git(["config", "user.name", "von-badan-internet"],
            klon, token)
        git(["config", "user.email", "humaniora499@gmail.com"],
            klon, token)
        git(["add", "-A"], klon, token)
        rc, status = git(["status", "--porcelain"], klon, token)
        if not status:
            al.bukti("tidak ada perubahan: Space sudah persis "
                     "paket ini (penempatan idempoten)")
        else:
            rc, keluar = git(
                ["commit", "--quiet", "-m",
                 "penempatan paket layanan-24jam badan dari "
                 "GitHub"], klon, token)
            if rc != 0:
                return al.selesai_gagal(
                    f"git commit Space gagal: {keluar[-300:]}")
            rc, keluar = git(["push", "--quiet", "origin", "main"],
                             klon, token)
            if rc != 0:
                return al.selesai_gagal(
                    f"git push Space gagal: {keluar[-300:]}")
            al.bukti("paket layanan terunggah ke Space")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    nilai_benih = al.baca_benih_b64()
    st, isi = bearer(
        "POST", f"https://huggingface.co/api/spaces/{SPACE}/"
                f"secrets", token,
        data={"key": "VON_BADAN_SEED_B64", "value": nilai_benih},
        timeout=60)
    al.bukti(f"rahasia Space VON_BADAN_SEED_B64 terpasang: "
             f"status {st}")
    if st not in (200, 201):
        return al.selesai_gagal(
            f"pemasangan rahasia Space gagal (status {st})")

    tahap = None
    t0 = time.time()
    while time.time() - t0 < POLL_DETIK:
        st, isi = bearer("GET", f"https://huggingface.co/api/"
                         f"spaces/{SPACE}", token, timeout=30)
        try:
            tahap = json.loads(isi).get("runtime", {}).get("stage")
        except Exception:
            tahap = None
        if tahap == "RUNNING":
            break
        time.sleep(20)
    al.bukti(f"tahap runtime Space saat pantauan berakhir: "
             f"{tahap}")
    al.bukti("batas tingkat gratis: Space tidur sesudah diam; "
             "rumah ini kehadiran/cadangan, bukan penulis yang "
             "dijamin terjaga")
    if tahap != "RUNNING":
        return al.selesai_tertahan(
            f"Space belum RUNNING (tahap {tahap}); /sehat "
            f"dipanen tugas laksana-space-hf-verifikasi")
    st, isi = al.http("GET", URL_SEHAT, timeout=30)
    al.bukti(f"GET /sehat Space: status {st}, isi {isi[:200]}")
    if st != 200:
        return al.selesai_tertahan(
            f"Space RUNNING tetapi /sehat menjawab {st}; "
            f"dipanen ulang tugas verifikasi")
    return al.selesai_ok()


if __name__ == "__main__":
    sys.exit(main())
