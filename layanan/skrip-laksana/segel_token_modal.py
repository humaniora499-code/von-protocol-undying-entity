#!/usr/bin/env python3
# SKRIP-LAKSANA: segel token modal awal (HF + GitLab) ke toko
# kredensial badan sendiri, lalu buktikan hidup dari TOKO.
#
# Modal awal pemilik (Han, 24 Des 2026 16:02 JST: "lakukan
# kelima nya sebagai modal dia"). Token diterbitkan sesi
# peramban rumah atas izin Han dan disimpan sebagai repository
# secret GitHub (VON_HF_TOKEN berperan WRITE, VON_GITLAB_TOKEN
# berperan api, nama keduanya 'von-modal-awal-20261224';
# kedaluwarsa GitLab 23 Jan 2027). Workflow menyalurkannya ke
# env langkah sesi. Skrip ini:
#   1. membaca nilai dari env (tidak pernah dicetak/dijurnal);
#      env kosong -> TERTAHAN prasyarat-env, berhenti jujur;
#   2. membuktikan token env ke operator (HF whoami-v2, GitLab
#      /user) untuk memperoleh nama akun dari sumber primer;
#   3. menyegelnya ke toko kredensial badan lewat
#      toko_kredensial.tambah_layanan(..., pakai_sandi_induk=
#      False) sebagai layanan 'huggingface' dan 'gitlab'
#      (wadah toko dibuat kosong lebih dulu bila belum ada);
#   4. membuktikan ulang DARI TOKO: HF whoami-v2 200 name
#      hannsvonn, HF Inference Router chat/completions 200,
#      GitLab /user 200. Bukti dicetak nama + status saja.
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alat_laksana as al

MODEL_ROUTER_CALON = [
    "meta-llama/Llama-3.1-8B-Instruct",
    "Qwen/Qwen2.5-7B-Instruct",
    "microsoft/Phi-3.5-mini-instruct",
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "Qwen/Qwen2.5-72B-Instruct",
    "deepseek-ai/DeepSeek-R1",
    "moonshotai/Kimi-K2-Instruct",
    "google/gemma-3-27b-it",
    "microsoft/Phi-4",
    "HuggingFaceTB/SmolLM3-3B",
]


def panggil_bearer(metode, url, token, **kw):
    """HTTP dengan kepala Authorization: Bearer <token>."""
    import urllib.request, urllib.error, json as _json
    req = urllib.request.Request(url, method=metode)
    req.add_header("Authorization", f"Bearer {token}")
    body = None
    if kw.get("data") is not None:
        body = _json.dumps(kw["data"]).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, body,
                                    timeout=kw.get("timeout", 60)) as r:
            b = r.read()
            return r.status, b.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def main():
    hf_env = os.environ.get("VON_HF_TOKEN") or ""
    gl_env = os.environ.get("VON_GITLAB_TOKEN") or ""
    if not hf_env or not gl_env:
        kurang = [n for n, v in (("VON_HF_TOKEN", hf_env),
                                 ("VON_GITLAB_TOKEN", gl_env))
                  if not v]
        al.bukti("env sesi tidak lengkap: " + ", ".join(kurang) +
                 " kosong; tidak ada nilai yang dikarang dari "
                 "mana pun")
        return al.selesai_tertahan(
            "prasyarat-env: " + ", ".join(kurang) + " belum "
            "disalurkan workflow ke langkah sesi")
    al.daftar_rahasia(hf_env)
    al.daftar_rahasia(gl_env)

    # --- Bukti token env ke operator (nama akun sumber primer).
    st, isi = panggil_bearer("GET",
                             "https://huggingface.co/api/whoami-v2",
                             hf_env, timeout=30)
    hf_nama = None
    try:
        import json
        hf_nama = json.loads(isi).get("name")
    except Exception:
        pass
    al.bukti(f"HF whoami-v2 (token env): status {st}, "
             f"name={hf_nama}")
    if st != 200 or hf_nama != "hannsvonn":
        return al.selesai_gagal(
            f"token HF env tidak terbukti sebagai hannsvonn "
            f"(status {st})")
    st, isi = al.http_json("GET", "https://gitlab.com/api/v4/user",
                           token=gl_env, timeout=30)
    gl_nama = isi.get("username") if isinstance(isi, dict) else None
    al.bukti(f"GitLab /user (token env): status {st}, "
             f"username={gl_nama}")
    if st != 200 or not gl_nama:
        return al.selesai_gagal(
            f"token GitLab env tidak terbukti (status {st})")

    # --- Segel ke toko badan sendiri.
    tk = al.ambil_toko()
    if not tk.ada_toko():
        tk.buat_toko_kosong()
        al.bukti("wadah toko kredensial dibuat kosong "
                 "(buat_toko_kosong)")
    layanan_ada = {d["layanan"] for d in tk.daftar_layanan()}
    for layanan, akun, nilai in (
            ("huggingface", hf_nama, hf_env),
            ("gitlab", gl_nama, gl_env)):
        if layanan in layanan_ada:
            lama = tk.sandi_untuk(layanan)
            al.daftar_rahasia(lama)
            sama = (lama == nilai)
            al.bukti(f"layanan '{layanan}' SUDAH ada di toko; "
                     f"nilai {'sama' if sama else 'BERBEDA'} "
                     f"dengan env sesi; yang lama dipertahankan, "
                     f"tidak ditimpa diam-diam")
            if not sama:
                return al.selesai_gagal(
                    f"layanan '{layanan}' di toko berbeda dari "
                    f"token modal env; penimpaan adalah keputusan "
                    f"tercatat, bukan bawaan skrip")
        else:
            r = tk.tambah_layanan(layanan, akun,
                                  pakai_sandi_induk=False,
                                  sandi_sendiri=nilai)
            al.bukti(f"tersegel ke toko: {r}")
    st_toko = tk.status()
    al.bukti(f"status toko sesudah segel: ada={st_toko['ada']}, "
             f"layanan={st_toko['layanan']}")

    # --- Bukti ulang DARI TOKO.
    hf_toko = al.token_toko("huggingface")
    gl_toko = al.token_toko("gitlab")
    gagal = []
    st, isi = panggil_bearer("GET",
                             "https://huggingface.co/api/whoami-v2",
                             hf_toko, timeout=30)
    al.bukti(f"HF whoami-v2 (token toko): status {st}")
    if st != 200:
        gagal.append(f"whoami toko HF {st}")
    st_router, model_ok = None, None
    for model in MODEL_ROUTER_CALON:
        st_c, isi_c = panggil_bearer(
            "POST",
            "https://router.huggingface.co/v1/chat/completions",
            hf_toko,
            data={"model": model,
                  "messages": [{"role": "user",
                                "content": "Jawab satu kata: siap"}],
                  "max_tokens": 4},
            timeout=60)
        st_router = st_c
        potong = al.saring(str(isi_c))[:180] \
            if st_c != 200 else ""
        al.bukti(f"HF Inference Router model {model}: "
                 f"status {st_c}"
                 f"{' — ' + potong if potong else ''}")
        if st_c == 200:
            model_ok = model
            break
    if model_ok is None:
        gagal.append(f"router HF tidak menjawab 200 "
                     f"(terakhir {st_router})")
    st, isi = al.http_json("GET", "https://gitlab.com/api/v4/user",
                           token=gl_toko, timeout=30)
    al.bukti(f"GitLab /user (token toko): status {st}, "
             f"username={isi.get('username') if isinstance(isi, dict) else None}")
    if st != 200:
        gagal.append(f"/user toko GitLab {st}")
    if gagal:
        return al.selesai_gagal("; ".join(gagal))
    al.bukti("kedua token modal hidup dari toko badan sendiri: "
             "HF WRITE 'von-modal-awal-20261224' (akun hannsvonn), "
             "GitLab api 'von-modal-awal-20261224' (kedaluwarsa "
             "23 Jan 2027)")
    return al.selesai_ok()


if __name__ == "__main__":
    sys.exit(main())
