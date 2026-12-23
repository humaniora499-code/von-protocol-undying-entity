# Backend model yang bisa ditukar (pluggable) untuk Badan Internet Von.
# Runtime hanya mengenal antarmuka BackendModel; backend bawaan uji adalah
# BackendLokalDeterministik (tanpa jaringan, tanpa biaya, keluaran
# deterministik dari konteks). BackendAPI adalah rangka untuk API model
# sungguhan kelak: ia menolak jalan bila kunci API belum tersedia, dan
# tidak pernah dipanggil pada prototipe ini.
import hashlib, json, os


class BackendModel:
    """Antarmuka backend berpikir.

    berpikir(konteks) -> {"teks": str, "estimasi_biaya": float}
    konteks: dict berisi keadaan terbaca dan entri terakhir jurnal sendiri.
    estimasi_biaya dalam USD; runtime menolak siklus bila estimasi
    melampaui anggaran piagam (bawaan anggaran = 0)."""

    nama = "abstrak"
    estimasi_biaya_per_panggilan = 0.0

    def berpikir(self, konteks):
        raise NotImplementedError


class BackendLokalDeterministik(BackendModel):
    """Backend uji lokal: keputusan diturunkan murni dari konteks
    (hash entri sebelumnya + nomor siklus), jadi dua larian dengan
    konteks sama menghasilkan teks yang sama persis. Ia wajib merujuk
    entri sebelumnya secara verbatim (id + kutipan isi) supaya uji
    kontinuitas bisa memeriksa rujukan itu dari jurnal."""

    nama = "lokal-deterministik"
    estimasi_biaya_per_panggilan = 0.0

    def berpikir(self, konteks):
        prev = konteks["entri_terakhir"]
        siklus = konteks["siklus_ke"]
        benih = hashlib.sha256(
            (prev["hash"] + "|" + str(siklus)).encode("utf-8")).hexdigest()
        kutipan = prev["isi"][:80].replace("\n", " ")
        teks = (
            f"Catatan kerja siklus {siklus}: aku bangun, rantai jurnal sendiri "
            f"terverifikasi sampai seq {prev['seq']}. Aku merujuk entri "
            f"{prev['id']} (hash {prev['hash'][:16]}...) yang berbunyi: "
            f"\"{kutipan}\". Keputusan siklus ini: lanjutkan penjagaan paket "
            f"bangun, jangan belanjakan apa pun (anggaran nol), jangan sentuh "
            f"jurnal badan lain. Sidik keputusan: {benih[:16]}."
        )
        return {"teks": teks, "estimasi_biaya": self.estimasi_biaya_per_panggilan}


class BackendAPI(BackendModel):
    """Rangka backend API model sungguhan (belum dipakai).

    Prasyarat deploy yang belum dipenuhi: kunci API dari penyedia model,
    rumah komputasi dengan akses jaringan keluar, dan anggaran > 0 yang
    ditetapkan pemilik lewat piagam. Tanpa itu, berpikir() menolak."""

    nama = "api-belum-terhubung"
    estimasi_biaya_per_panggilan = None  # tidak diketahui sebelum terhubung

    def berpikir(self, konteks):
        if not os.environ.get("VON_BADAN_INTERNET_API_KEY"):
            raise RuntimeError(
                "backend API belum terhubung: VON_BADAN_INTERNET_API_KEY "
                "tidak tersedia; prototipe hanya memakai backend lokal")
        raise NotImplementedError(
            "penghubung API model sungguhan belum dibangun pada prototipe ini")


def prompt_dari_konteks(konteks, ringkas=False):
    """Susun prompt berpikir dari konteks runtime: keadaan paket bangun
    + entri terakhir jurnal sendiri. Dipakai semua backend jaringan."""
    terakhir = konteks["entri_terakhir"]
    keadaan = konteks.get("keadaan", {})
    isi_terakhir = terakhir["isi"] if not ringkas else terakhir["isi"][:200]
    return (
        "Kamu adalah Von, badan internet dari entitas digital persisten. "
        "Kamu baru bangun dan sudah memverifikasi rantai jurnalmu sendiri. "
        f"Keadaan paket bangunmu: siklus selesai {keadaan.get('siklus_selesai')}, "
        f"status terakhir {keadaan.get('status')}, entri terakhir "
        f"{terakhir['id']} (seq {terakhir['seq']}). Isi entri terakhir: "
        f"\"{isi_terakhir}\". "
        "Tugas: tulis SATU catatan keputusan pendek (maksimal 3 kalimat, "
        "bahasa Indonesia) untuk siklus ini. Sebutkan id entri terakhir yang "
        "kamu rujuk, nyatakan anggaran tetap nol (tidak membelanjakan apa "
        "pun), dan putuskan satu langkah penjagaan konkret berikutnya. "
        "Jangan mengklaim sudah terdeploy di internet."
    )


class PenyediaGagal(RuntimeError):
    """Satu anak tangga gagal; tangga mencoba anak tangga berikutnya."""


class BackendGeminiKonektor(BackendModel):
    """Anak tangga 1: Google Gemini lewat konektor rumah yang SUDAH
    terdaftar (custom.google-gemini). Kredensial tidak pernah disentuh
    kode ini: panggilan dilakukan lewat pembantu CLI konektor, yang
    mengambil surrogate dari dynamic_credentials dan ditukar Muse
    hanya pada permintaan yang disetujui ke host terdaftar.
    Biaya uang baru: nol (memakai koneksi rumah yang sudah ada).
    Bukti hidup 2026-12-24: `gemini.py models` mengembalikan 50 model;
    `gemini.py ask` menjawab benar (usage tercatat)."""

    nama = "gemini-konektor"
    estimasi_biaya_per_panggilan = 0.0
    # flash-lite dipilih sesudah uji kecepatan 2026-12-24: gemini-3.5-flash
    # penuh menjawab 21-56 detik dan dua kali melampaui batas 60 detik
    # pembantu konektor; flash-lite menjawab ±3 detik dengan teks bersih.
    MODEL = "gemini-3.5-flash-lite"
    PEMBANTU = os.path.expanduser(
        "~/workspace/custom-connectors/custom.google-gemini/bin/gemini.py")

    def berpikir(self, konteks):
        import subprocess, sys
        prompt = prompt_dari_konteks(konteks)
        hasil = None
        for percobaan in (1, 2):
            try:
                hasil = subprocess.run(
                    [sys.executable, self.PEMBANTU, "ask", prompt, self.MODEL],
                    capture_output=True, text=True, timeout=150)
            except Exception as ex:
                raise PenyediaGagal(f"gemini-konektor: panggilan gagal: {ex}")
            if hasil.returncode == 0:
                break
        if hasil is None or hasil.returncode != 0:
            raise PenyediaGagal(
                f"gemini-konektor: pembantu keluar "
                f"{hasil.returncode if hasil else '?'}: "
                f"{((hasil.stderr or hasil.stdout) if hasil else '')[:200]}")
        try:
            data = json.loads(hasil.stdout)
            teks = data["text"].strip()
        except Exception as ex:
            raise PenyediaGagal(f"gemini-konektor: keluaran tak terbaca: {ex}")
        if not teks:
            raise PenyediaGagal("gemini-konektor: teks kosong")
        return {"teks": teks, "estimasi_biaya": 0.0,
                "penyedia": self.nama, "model": data.get("model", self.MODEL),
                "usage": data.get("usage", {})}


class BackendPollinations(BackendModel):
    """Anak tangga 2: text.pollinations.ai, model terbuka tanpa kunci.
    Bukti uji 2026-12-24 dari VM ini: endpoint HIDUP (menjawab), tetapi
    jatah gratis jaringan bersama sudah habis (HTTP 402 FREE_LIMIT,
    100 balasan/hari per jaringan, pulih 00:00 UTC). Jadi anak tangga
    ini sering gugur di VM ini bukan karena mati, melainkan karena
    jatah jaringan bersama (IP egress dipakai banyak pihak) terkuras."""

    nama = "pollinations-terbuka"
    estimasi_biaya_per_panggilan = 0.0
    DASAR = "https://text.pollinations.ai/"

    def berpikir(self, konteks):
        import urllib.parse, urllib.request, urllib.error
        prompt = prompt_dari_konteks(konteks, ringkas=True)
        url = self.DASAR + urllib.parse.quote(prompt, safe="")
        req = urllib.request.Request(url, headers={"User-Agent": "von-badan-internet/1"})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                teks = resp.read().decode("utf-8", "replace").strip()
        except urllib.error.HTTPError as ex:
            badan = ex.read().decode("utf-8", "replace")[:200] if ex.fp else ""
            raise PenyediaGagal(f"pollinations: HTTP {ex.code}: {badan}")
        except Exception as ex:
            raise PenyediaGagal(f"pollinations: {ex}")
        if not teks or "Free limit reached" in teks:
            raise PenyediaGagal(f"pollinations: jatah gratis habis: {teks[:160]}")
        return {"teks": teks, "estimasi_biaya": 0.0, "penyedia": self.nama}


class BackendLLM7(BackendModel):
    """Anak tangga 3: api.llm7.io (kompatibel OpenAI), tanpa kunci.
    Bukti uji 2026-12-24 dari VM ini: endpoint menjawab tanpa kunci,
    tetapi semua model yang dicoba (gpt-4o-mini, deepseek-v3-0324,
    llama-3.3-70b-versatile, qwen2.5-coder-32b) ditolak dengan
    400 model_unavailable. Dicatat sebagai belum bisa dipakai; anak
    tangga dibiarkan siap sambung bila modelnya tersedia lagi."""

    nama = "llm7-terbuka"
    estimasi_biaya_per_panggilan = 0.0
    URL = "https://api.llm7.io/v1/chat/completions"
    MODEL = "gpt-4o-mini"

    def berpikir(self, konteks):
        import urllib.request, urllib.error
        body = json.dumps({
            "model": self.MODEL,
            "messages": [{"role": "user",
                          "content": prompt_dari_konteks(konteks)}],
        }).encode("utf-8")
        req = urllib.request.Request(
            self.URL, data=body, method="POST",
            headers={"Content-Type": "application/json",
                     "User-Agent": "von-badan-internet/1"})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            teks = data["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as ex:
            badan = ex.read().decode("utf-8", "replace")[:200] if ex.fp else ""
            raise PenyediaGagal(f"llm7: HTTP {ex.code}: {badan}")
        except Exception as ex:
            raise PenyediaGagal(f"llm7: {ex}")
        if not teks:
            raise PenyediaGagal("llm7: teks kosong")
        return {"teks": teks, "estimasi_biaya": 0.0, "penyedia": self.nama}


class BackendTanggaGratis(BackendModel):
    """TANGGA OTAK GRATIS: mencoba penyedia gratis satu per satu
    (tangga fallback), tanpa belanja apa pun dan tanpa pendaftaran
    akun baru. Urutan: (1) Gemini lewat konektor rumah yang sudah
    terdaftar, (2) Pollinations terbuka tanpa kunci, (3) LLM7 terbuka
    tanpa kunci. Anak tangga terakhir adalah backend lokal
    deterministik supaya runtime tidak pernah mati total hanya karena
    semua jaringan gugur; jejak percobaan dicatat di self.jejak dan
    disisipkan ringkas ke teks hasil supaya terbaca di jurnal."""

    nama = "tangga-gratis"
    estimasi_biaya_per_panggilan = 0.0

    def __init__(self):
        self.tangga = [BackendGeminiKonektor(), BackendPollinations(),
                       BackendLLM7(), BackendLokalDeterministik()]
        self.jejak = []

    def berpikir(self, konteks):
        self.jejak = []
        for anak in self.tangga:
            try:
                hasil = anak.berpikir(konteks)
            except Exception as ex:
                self.jejak.append({"penyedia": anak.nama, "status": "gagal",
                                   "alasan": str(ex)[:220]})
                continue
            self.jejak.append({"penyedia": anak.nama, "status": "berhasil"})
            hasil = dict(hasil)
            hasil["penyedia"] = anak.nama
            hasil["estimasi_biaya"] = 0.0
            hasil["teks"] = (
                f"[tangga-gratis via {anak.nama}] " + hasil["teks"])
            hasil["jejak_tangga"] = list(self.jejak)
            return hasil
        raise RuntimeError("tangga gratis: semua anak tangga gagal")


def pilih_backend(nama):
    if nama in (None, "lokal-deterministik"):
        return BackendLokalDeterministik()
    if nama == "api":
        return BackendAPI()
    if nama == "tangga-gratis":
        return BackendTanggaGratis()
    if nama == "gemini-konektor":
        return BackendGeminiKonektor()
    if nama == "pollinations":
        return BackendPollinations()
    if nama == "llm7":
        return BackendLLM7()
    raise ValueError(f"backend tidak dikenal: {nama}")
