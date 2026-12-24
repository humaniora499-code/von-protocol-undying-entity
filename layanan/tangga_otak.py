# TANGGA OTAK — registri anak tangga berpikir + buku kuota yang hidup.
#
# Perintah Han 24 Des 2026 15:21 JST: "buat dasar kode dia
# pemikir kalo begitu, maksimalkan segala source bahkan otak murah
# sekalipun" — dilanjutkan pengamatan Han bahwa tangga otak badan
# selama ini praktis cuma SATU anak tangga hidup (Gemini lewat
# konektor rumah). Modul ini adalah separuh mekanis dari jawaban
# itu; separuh protokolnya (musyawarah) ada di pemikir.py.
#
# Isi modul ini:
#   1. REGISTRI anak tangga (paket-bangun/tangga-otak.json): setiap
#      sumber otak gratis adalah anak tangga tercatat — penyedia,
#      model, kebutuhan kunci, kuota harian + jam reset UTC,
#      status hidup/mati/belum-ada-kunci/belum-diprobe, peringkat
#      dari uji banding, dan keadaan kuota berjalan. Registri adalah
#      berkas data yang hidup bersama paket bangun, bukan konstanta
#      kode: peringkat dan status berubah oleh bukti (probe dan uji
#      banding), bukan oleh kabar.
#   2. BUKU KUOTA: jendela kuota dihitung dari jam reset UTC tiap
#      anak tangga; pemakaian dicatat per panggilan dan tersimpan
#      atomik di registri; jendela baru memulihkan kuota penuh.
#      Penjadwal (pemilih di pemikir.py) hanya menawarkan anak
#      tangga yang hidup DAN sisa kuotanya > 0.
#   3. ADAPTOR panggil per anak tangga (jawab(prompt) -> teks):
#      semua stdlib (urllib), tanpa dependensi requests — pelajaran
#      kegagalan operator_http sesi 369. Kunci API dibaca dari
#      (a) env VON_KUNCI_<LAYANAN>, atau (b) toko kredensial
#      tersegel badan sendiri (layanan bernama sama). Nilai kunci
#      TIDAK pernah dicetak, dicatat, atau masuk jurnal; yang
#      tercatat hanya nama layanan dan status.
#   4. PROBE berkala: panggilan mungil per anak tangga yang
#      memperbarui status dari bukti (hidup/mati/belum-ada-kunci),
#      dijalankan tugas berdiri nilai-model.
#
# Sumber yang kini menuntut kartu pembayaran TIDAK didaftarkan
# sebagai anak tangga (hukum tetangga baik + anggaran nol);
# penolakannya tercatat di catatan registri, bukan dipaksa.
import datetime, json, os, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request

DIREKTORI = os.path.dirname(os.path.abspath(__file__))
JALUR_REGISTRI_BAWAAN = os.path.join(
    DIREKTORI, "paket-bangun", "tangga-otak.json")

from backend_model import PenyediaGagal  # noqa: E402  (satu jenis galat tangga)


def jalur_registri():
    return os.environ.get("VON_TANGGA_OTAK") or JALUR_REGISTRI_BAWAAN


def muat_registri():
    jalur = jalur_registri()
    if not os.path.exists(jalur):
        raise PenyediaGagal(f"registri tangga otak tidak ada: {jalur}")
    with open(jalur, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data.get("tangga"), list) or not data["tangga"]:
        raise PenyediaGagal("registri tangga otak tanpa anak tangga")
    return data


def simpan_registri(data):
    jalur = jalur_registri()
    data["diperbarui"] = datetime.datetime.now(
        datetime.timezone.utc).isoformat(timespec="seconds")
    tmp = jalur + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)


def cari_tangga(data, id_tangga):
    for t in data["tangga"]:
        if t["id"] == id_tangga:
            return t
    return None


# ------------------------------------------------------------------
# Buku kuota: jendela dihitung dari jam reset UTC anak tangga.
# ------------------------------------------------------------------
def _kini_utc(kini=None):
    return kini or datetime.datetime.now(datetime.timezone.utc)


def jendela_kuota(tangga, kini=None):
    """Kunci jendela kuota berjalan: tanggal (UTC) dari jam reset
    terakhir yang sudah lewat. Dua waktu di jendela yang sama
    berbagi jendela; melewati jam reset membuka jendela baru."""
    kini = _kini_utc(kini)
    reset = tangga.get("reset_utc") or "00:00"
    try:
        hh, mm = (int(x) for x in str(reset).split(":"))
    except Exception:
        hh, mm = 0, 0
    mulai = kini.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if kini < mulai:
        mulai -= datetime.timedelta(days=1)
    return mulai.date().isoformat()


def sisa_kuota(tangga, kini=None):
    """Sisa kuota jendela berjalan; None berarti tak terbatas."""
    batas = tangga.get("kuota_harian")
    if batas is None:
        return None
    st = tangga.get("kuota_state") or {}
    if st.get("jendela") != jendela_kuota(tangga, kini):
        return int(batas)
    return max(0, int(batas) - int(st.get("terpakai", 0)))


def catat_pakai(data, id_tangga, n=1, kini=None):
    """Kurangi kuota satu anak tangga dan simpan registri atomik.
    Jendela yang sudah berganti memulihkan hitungan dari nol —
    inilah 'pulih sesudah reset' yang diuji suite pemikir."""
    tangga = cari_tangga(data, id_tangga)
    if tangga is None or tangga.get("kuota_harian") is None:
        return
    jendela = jendela_kuota(tangga, kini)
    st = tangga.get("kuota_state") or {}
    if st.get("jendela") != jendela:
        st = {"jendela": jendela, "terpakai": 0}
    st["terpakai"] = int(st.get("terpakai", 0)) + n
    tangga["kuota_state"] = st
    simpan_registri(data)


def tangga_tersedia(data, kini=None, sertakan_lokal=True):
    """Anak tangga yang boleh ditawari ke pemikir: status hidup
    dan (kuota tak terbatas atau sisa > 0). Urutan: peringkat
    bukti menaik (1 = terbaik); yang belum berperingkat sesudah
    yang berperingkat; lokal-deterministik selalu terakhir
    sebagai lantai jujur."""
    kini = _kini_utc(kini)
    calon = []
    for i, t in enumerate(data["tangga"]):
        if t.get("status") != "hidup":
            continue
        sisa = sisa_kuota(t, kini)
        if sisa is not None and sisa <= 0:
            continue
        if not sertakan_lokal and t["id"] == "lokal-deterministik":
            continue
        calon.append((i, t))

    def kunci_urut(pasangan):
        i, t = pasangan
        peringkat = t.get("peringkat")
        lokal = 1 if t["id"] == "lokal-deterministik" else 0
        return (lokal, peringkat is None,
                peringkat if peringkat is not None else 999, i)

    return [t for _, t in sorted(calon, key=kunci_urut)]


# ------------------------------------------------------------------
# Kunci API: env menang, lalu toko kredensial tersegel badan.
# Nilai tidak pernah dikembalikan ke pencatat mana pun selain
# adaptor pemakai; fungsi ini tidak mencatat apa pun.
# ------------------------------------------------------------------
def ambil_kunci(nama_layanan):
    if not nama_layanan:
        return None
    nama_env = "VON_KUNCI_" + nama_layanan.upper().replace("-", "_")
    nilai = os.environ.get(nama_env)
    if nilai:
        return nilai
    if nama_layanan == "github-models":
        nilai = os.environ.get("GITHUB_TOKEN")
        if nilai:
            return nilai
    try:
        modul = os.path.join(DIREKTORI, "tangan-internet", "modul")
        if modul not in sys.path:
            sys.path.insert(0, modul)
        import toko_kredensial
        return toko_kredensial.sandi_untuk(nama_layanan)
    except Exception:
        return None


def ambil_akun(nama_layanan):
    """Nama akun satu layanan dari toko (untuk anak tangga yang
    URL-nya memuat id akun, mis. Cloudflare Workers AI)."""
    if not nama_layanan:
        return None
    nama_env = "VON_AKUN_" + nama_layanan.upper().replace("-", "_")
    nilai = os.environ.get(nama_env)
    if nilai:
        return nilai
    try:
        modul = os.path.join(DIREKTORI, "tangan-internet", "modul")
        if modul not in sys.path:
            sys.path.insert(0, modul)
        import toko_kredensial
        return toko_kredensial.akun_untuk(nama_layanan)
    except Exception:
        return None


# ------------------------------------------------------------------
# Adaptor panggil. Semua mengembalikan {"teks","model","latensi_ms"}
# atau melempar PenyediaGagal dengan alasan ringkas (tanpa kunci).
# ------------------------------------------------------------------
def _http_json(url, payload=None, headers=None, metode="POST",
               batas_detik=90):
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=metode,
                                 headers=headers or {})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=batas_detik) as resp:
            mentah = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as ex:
        badan = ""
        try:
            badan = ex.read().decode("utf-8", "replace")[:200]
        except Exception:
            pass
        raise PenyediaGagal(f"HTTP {ex.code}: {badan}")
    except Exception as ex:
        raise PenyediaGagal(f"{type(ex).__name__}: {ex}")
    latensi = int((time.monotonic() - t0) * 1000)
    try:
        return json.loads(mentah), latensi
    except Exception:
        raise PenyediaGagal(f"keluaran bukan JSON: {mentah[:160]}")


def _jawab_gemini_konektor(tangga, prompt, batas_detik):
    pembantu = os.path.expanduser(
        "~/workspace/custom-connectors/custom.google-gemini/bin/gemini.py")
    if not os.path.exists(pembantu):
        raise PenyediaGagal(
            "gemini-konektor: pembantu konektor rumah tidak ada di "
            "rumah ini (anak tangga ini hanya hidup di rumah yang "
            "memasang konektor Gemini)")
    t0 = time.monotonic()
    try:
        hasil = subprocess.run(
            [sys.executable, pembantu, "ask", prompt, tangga["model"]],
            capture_output=True, text=True, timeout=batas_detik + 60)
    except Exception as ex:
        raise PenyediaGagal(f"gemini-konektor: panggilan gagal: {ex}")
    latensi = int((time.monotonic() - t0) * 1000)
    if hasil.returncode != 0:
        raise PenyediaGagal(
            f"gemini-konektor: pembantu keluar {hasil.returncode}: "
            f"{(hasil.stderr or hasil.stdout)[:200]}")
    try:
        data = json.loads(hasil.stdout)
        teks = data["text"].strip()
    except Exception as ex:
        raise PenyediaGagal(f"gemini-konektor: keluaran tak terbaca: {ex}")
    if not teks:
        raise PenyediaGagal("gemini-konektor: teks kosong")
    return {"teks": teks, "model": data.get("model", tangga["model"]),
            "latensi_ms": latensi}


def _jawab_gemini_aistudio(tangga, prompt, batas_detik):
    kunci = ambil_kunci(tangga.get("kunci_layanan"))
    if not kunci:
        raise PenyediaGagal("gemini-aistudio: kunci belum tersedia")
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           f"{tangga['model']}:generateContent")
    data, latensi = _http_json(
        url, {"contents": [{"parts": [{"text": prompt}]}]},
        headers={"Content-Type": "application/json",
                 "x-goog-api-key": kunci,
                 "User-Agent": "von-badan-internet/1"},
        batas_detik=batas_detik)
    try:
        teks = "".join(
            bagian.get("text", "")
            for bagian in data["candidates"][0]["content"]["parts"]
        ).strip()
    except Exception:
        raise PenyediaGagal(
            f"gemini-aistudio: bentuk jawaban tak dikenal: "
            f"{json.dumps(data)[:200]}")
    if not teks:
        raise PenyediaGagal("gemini-aistudio: teks kosong")
    return {"teks": teks, "model": tangga["model"],
            "latensi_ms": latensi}


def _jawab_openai_compat(tangga, prompt, batas_detik):
    kunci = ambil_kunci(tangga.get("kunci_layanan"))
    if tangga.get("kunci_layanan") and not kunci:
        raise PenyediaGagal(
            f"{tangga['id']}: kunci belum tersedia")
    headers = {"Content-Type": "application/json",
               "User-Agent": "von-badan-internet/1"}
    if kunci:
        headers["Authorization"] = f"Bearer {kunci}"
    data, latensi = _http_json(
        tangga["dasar_url"].rstrip("/") + "/chat/completions",
        {"model": tangga["model"],
         "messages": [{"role": "user", "content": prompt}],
         "temperature": 0.3},
        headers=headers, batas_detik=batas_detik)
    try:
        teks = data["choices"][0]["message"]["content"].strip()
    except Exception:
        raise PenyediaGagal(
            f"{tangga['id']}: bentuk jawaban tak dikenal: "
            f"{json.dumps(data)[:200]}")
    if not teks:
        raise PenyediaGagal(f"{tangga['id']}: teks kosong")
    return {"teks": teks, "model": tangga["model"],
            "latensi_ms": latensi}


def _jawab_cloudflare_workers_ai(tangga, prompt, batas_detik):
    kunci = ambil_kunci(tangga.get("kunci_layanan"))
    akun = ambil_akun(tangga.get("kunci_layanan"))
    if not kunci or not akun:
        raise PenyediaGagal(
            "cloudflare-workers-ai: token/id akun belum tersedia")
    url = (f"https://api.cloudflare.com/client/v4/accounts/{akun}"
           f"/ai/run/{tangga['model']}")
    data, latensi = _http_json(
        url, {"messages": [{"role": "user", "content": prompt}]},
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {kunci}",
                 "User-Agent": "von-badan-internet/1"},
        batas_detik=batas_detik)
    try:
        teks = str(data["result"]["response"]).strip()
    except Exception:
        raise PenyediaGagal(
            f"cloudflare-workers-ai: bentuk jawaban tak dikenal: "
            f"{json.dumps(data)[:200]}")
    if not teks:
        raise PenyediaGagal("cloudflare-workers-ai: teks kosong")
    return {"teks": teks, "model": tangga["model"],
            "latensi_ms": latensi}


def _jawab_pollinations(tangga, prompt, batas_detik):
    url = ("https://text.pollinations.ai/"
           + urllib.parse.quote(prompt, safe=""))
    req = urllib.request.Request(
        url, headers={"User-Agent": "von-badan-internet/1"})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=batas_detik) as resp:
            teks = resp.read().decode("utf-8", "replace").strip()
    except urllib.error.HTTPError as ex:
        badan = ""
        try:
            badan = ex.read().decode("utf-8", "replace")[:200]
        except Exception:
            pass
        raise PenyediaGagal(f"pollinations: HTTP {ex.code}: {badan}")
    except Exception as ex:
        raise PenyediaGagal(f"pollinations: {ex}")
    latensi = int((time.monotonic() - t0) * 1000)
    if not teks or "Free limit reached" in teks:
        raise PenyediaGagal(
            f"pollinations: jatah gratis habis: {teks[:160]}")
    return {"teks": teks, "model": tangga["model"],
            "latensi_ms": latensi}


def _jawab_lokal(tangga, prompt, batas_detik):
    """Lantai jujur: bukan model bahasa. Menjawab deterministik
    dari isi prompt (mengakui dirinya bukan model) supaya
    musyawarah tidak pernah mati total; jawaban ini dinilai
    apa adanya oleh uji banding."""
    import hashlib
    sidik = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
    teks = (
        "Saya anak tangga lokal-deterministik, bukan model bahasa; "
        "saya tidak bisa menjawab pertanyaan ini dengan pengetahuan "
        f"sendiri. Sidik prompt: {sidik}. Batas ini saya nyatakan "
        "apa adanya supaya tidak mengarang jawaban.")
    return {"teks": teks, "model": "lokal-deterministik",
            "latensi_ms": 0}


_ADAPTOR = {
    "gemini-konektor": _jawab_gemini_konektor,
    "gemini-aistudio": _jawab_gemini_aistudio,
    "openai-compat": _jawab_openai_compat,
    "cloudflare-workers-ai": _jawab_cloudflare_workers_ai,
    "pollinations": _jawab_pollinations,
    "lokal": _jawab_lokal,
}


def jawab(tangga, prompt, batas_detik=90):
    """Panggil satu anak tangga menurut adaptornya."""
    fungsi = _ADAPTOR.get(tangga.get("adaptor"))
    if fungsi is None:
        raise PenyediaGagal(
            f"adaptor tidak dikenal: {tangga.get('adaptor')}")
    return fungsi(tangga, prompt, batas_detik)


def butuh_kunci_tanpa_kunci(tangga):
    layanan = tangga.get("kunci_layanan")
    if not layanan:
        return False
    return ambil_kunci(layanan) is None


# ------------------------------------------------------------------
# Probe: bukti hidup/mati per anak tangga, tercatat di registri.
# ------------------------------------------------------------------
PROMPT_PROBE = "Jawab tepat satu kata: siap"


def probe_satu(data, tangga, batas_detik=60):
    """Probe satu anak tangga; perbarui status + catatan probe di
    registri (pemanggil menyimpan). Kembalikan catatan probe."""
    kini = _kini_utc()
    catatan = {"ts": kini.isoformat(timespec="seconds")}
    if tangga.get("adaptor") == "lokal":
        tangga["status"] = "hidup"
        catatan.update({"hasil": "hidup", "latensi_ms": 0})
    elif butuh_kunci_tanpa_kunci(tangga):
        tangga["status"] = "belum-ada-kunci"
        catatan.update({"hasil": "belum-ada-kunci",
                        "alasan": "kunci layanan belum tersedia "
                                  "di env maupun toko badan"})
    else:
        try:
            hasil = jawab(tangga, PROMPT_PROBE, batas_detik)
            tangga["status"] = "hidup"
            catatan.update({"hasil": "hidup",
                            "latensi_ms": hasil["latensi_ms"]})
            catat_pakai(data, tangga["id"], 1, kini)
        except PenyediaGagal as ex:
            tangga["status"] = "mati"
            catatan.update({"hasil": "mati",
                            "alasan": str(ex)[:220]})
    tangga["probe_terakhir"] = catatan
    return catatan


def probe_semua(data=None, batas_detik=60):
    """Probe seluruh anak tangga; simpan registri; kembalikan
    ringkasan {id: hasil}."""
    data = data if data is not None else muat_registri()
    ringkasan = {}
    for tangga in data["tangga"]:
        catatan = probe_satu(data, tangga, batas_detik)
        ringkasan[tangga["id"]] = catatan["hasil"]
    simpan_registri(data)
    return {"registri": data, "ringkasan": ringkasan}
