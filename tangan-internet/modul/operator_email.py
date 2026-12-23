# Operator Email Tangan Internet — membaca kotak surat akun induk
# badan sendiri (Google) lewat API resmi Gmail, untuk pekerjaan yang
# dulu harus dilakukan tangan rumah: menemukan email verifikasi dari
# sebuah layanan, mengambil tautan verifikasinya, membukanya, dan
# memastikan keberhasilan dari halaman hasil.
#
# Jalan akses (pola API dulu):
#   1. API resmi Gmail dengan token OAuth akun induk itu sendiri.
#      Jalan menetapnya adalah ALUR PERANGKAT resmi Google (modul
#      oauth_gmail): refresh token akun induk TERSEGEL di toko
#      kredensial badan (layanan 'gmail-oauth'); access token
#      berumur pendek ditukar segar dari refresh token itu dan
#      di-cache di berkas rahasia 'google-token.json' (modul
#      rahasia, izin 600, di luar paket publik). Penyiapan itu
#      sendiri adalah SATU tindakan kelahiran yang tersisa
#      (persetujuan OAuth membutuhkan pemilik akun menyetujui akses
#      satu kali di peramban); modul ini TIDAK memalsukan akses —
#      bila token belum ada, status_akses() menyatakan persis itu
#      dan semua fungsi baca menolak jalan dengan alasan yang
#      tercatat.
#   2. Mode uji tiruan (mode="tiruan"): sumber pesan dari berkas
#      fixture lokal, dipakai rangkaian uji; tidak menyentuh jaringan
#      dan tidak menyentuh akun nyata.
#
# Membuka tautan verifikasi dilakukan lewat operator HTTP (sesi
# badan sendiri) dan keberhasilan dinilai dari halaman hasil:
# status 2xx/3xx DAN penanda teks keberhasilan yang dinyatakan
# pemanggil (atau, tanpa penanda, dari ketiadaan penanda kegagalan
# bawaan). Hasilnya dict terstruktur, bukan klaim bebas.
import base64, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rahasia
import operator_http

GMAIL_API = "https://gmail.googleapis.com/gmail/v1/users/me"

# Penanda yang pada halaman hasil verifikasi umumnya berarti GAGAL.
PENANDA_GAGAL_BAWAAN = ("link has expired", "tautan kedaluwarsa",
                        "invalid link", "verification failed",
                        "tautan tidak valid", "sudah kedaluwarsa")

POLA_URL = re.compile(r"https?://[^\s\"'<>\)\]]+")


class EmailGalat(Exception):
    pass


def status_akses():
    """Keadaan akses email yang sebenarnya, tanpa menutupi:
    {token_ada, siap_baca, tindakan_kelahiran_tersisa}.

    Sumber token, berurutan:
      1. Refresh token OAuth TERSEGEL di toko kredensial badan
         (layanan 'gmail-oauth', modul oauth_gmail — alur perangkat
         resmi Google). Inilah jalan menetap: access token ditukar
         segar dari refresh token itu setiap kedaluwarsa.
      2. Cache access token di berkas rahasia google-token.json.
    Bila keduanya belum ada, dinyatakan persis begitu."""
    try:
        import oauth_gmail
        if oauth_gmail.token_tersegel_ada():
            return {"token_ada": True, "siap_baca": True,
                    "sumber_token": "toko-kredensial:gmail-oauth",
                    "tindakan_kelahiran_tersisa": None}
    except Exception:
        pass
    token = rahasia.token_google()
    if not token:
        return {
            "token_ada": False,
            "siap_baca": False,
            "tindakan_kelahiran_tersisa": (
                "penyiapan OAuth akun induk lewat alur perangkat "
                "(modul oauth_gmail): berkas JSON klien dari Google "
                "Cloud Console -> oauth_gmail.mulai() -> pemilik akun "
                "menyetujui SATU kali di verification_url dengan "
                "user_code -> oauth_gmail.tukar() menyegel refresh "
                "token ke toko kredensial. Sampai itu terjadi, "
                "operator email hanya berjalan dalam mode uji "
                "tiruan."),
        }
    return {"token_ada": True, "siap_baca": True,
            "sumber_token": "berkas-rahasia:google-token.json",
            "tindakan_kelahiran_tersisa": None}


def _kepala_auth():
    """Kepala Authorization dari access token yang berlaku: cache
    berkas rahasia bila belum kedaluwarsa; selainnya ditukar segar
    dari refresh token tersegel lewat modul oauth_gmail."""
    import time
    token = rahasia.token_google()
    if token and int(token.get("kedaluwarsa") or 0) > \
            int(time.time()) + 30:
        return {"Authorization": f"Bearer {token['access_token']}"}
    try:
        import oauth_gmail
        segar = oauth_gmail.token_akses()
        return {"Authorization": f"Bearer {segar}"}
    except Exception:
        pass
    if token:
        return {"Authorization": f"Bearer {token['access_token']}"}
    raise EmailGalat("token OAuth akun induk belum tersedia "
                     "(lihat status_akses())")


def _dekode_b64url(teks):
    teks = teks.encode("ascii")
    teks += b"=" * (-len(teks) % 4)
    return base64.urlsafe_b64decode(teks).decode("utf-8", "replace")


def _kumpulkan_teks(payload):
    """Gabungkan teks biasa dari pohon payload Gmail (text/plain
    didahulukan, text/html sebagai cadangan)."""
    kumpul = {"text/plain": [], "text/html": []}

    def jalan(node):
        mime = node.get("mimeType", "")
        badan = node.get("body", {})
        if mime in kumpul and badan.get("data"):
            try:
                kumpul[mime].append(_dekode_b64url(badan["data"]))
            except Exception:
                pass
        for anak in node.get("parts", []) or []:
            jalan(anak)

    jalan(payload or {})
    return "\n".join(kumpul["text/plain"]), "\n".join(kumpul["text/html"])


def ekstrak_tautan(teks_biasa, teks_html="", pola_harus=None):
    """Semua tautan http(s) dari isi email; bila pola_harus diberi,
    hanya tautan yang mengandung pola itu. Urutan: tautan dari teks
    biasa dulu, lalu HTML. Duplikat dibuang, urutan dipertahankan."""
    mentah = POLA_URL.findall(teks_biasa or "")
    mentah += POLA_URL.findall((teks_html or "").replace("&amp;", "&"))
    hasil, terlihat = [], set()
    for u in mentah:
        u = u.rstrip(".,;")
        if pola_harus and pola_harus not in u:
            continue
        if u not in terlihat:
            terlihat.add(u)
            hasil.append(u)
    return hasil


class KotakSurat:
    """Sumber pesan: 'gmail' (API resmi, token akun induk) atau
    'tiruan' (fixture lokal untuk uji)."""

    def __init__(self, mode="gmail", jalur_fixture=None, sesi=None):
        self.mode = mode
        self.sesi = sesi or operator_http.SesiHTTP("email")
        self._fixture = None
        if mode == "tiruan":
            if not jalur_fixture:
                raise EmailGalat("mode tiruan butuh jalur_fixture")
            with open(jalur_fixture, encoding="utf-8") as f:
                self._fixture = json.load(f)["pesan"]
        elif mode != "gmail":
            raise EmailGalat(f"mode kotak surat tidak dikenal: {mode}")

    # -- daftar/cari ------------------------------------------------
    def cari(self, kueri, maks=10):
        """Daftar ringkas pesan cocok: {id, dari, subjek, waktu,
        cuplikan}. Kueri mode gmail = sintaks pencarian Gmail;
        mode tiruan = kata kunci bebas dicocokkan ke dari/subjek/
        cuplikan."""
        if self.mode == "tiruan":
            kata = (kueri or "").lower()
            hasil = []
            for p in self._fixture:
                gabungan = " ".join([p.get("dari", ""), p.get("subjek", ""),
                                     p.get("cuplikan", "")]).lower()
                if not kata or kata in gabungan:
                    hasil.append({k: p.get(k) for k in
                                  ("id", "dari", "subjek", "waktu",
                                   "cuplikan")})
            return hasil[:maks]
        resp = self.sesi.sesi.get(
            f"{GMAIL_API}/messages",
            headers=_kepala_auth(),
            params={"q": kueri, "maxResults": maks}, timeout=30)
        if resp.status_code != 200:
            raise EmailGalat(
                f"Gmail API menolak daftar pesan: status "
                f"{resp.status_code}")
        hasil = []
        for m in resp.json().get("messages", []):
            det = self.sesi.sesi.get(
                f"{GMAIL_API}/messages/{m['id']}",
                headers=_kepala_auth(),
                params={"format": "metadata",
                        "metadataHeaders": ["From", "Subject", "Date"]},
                timeout=30)
            if det.status_code != 200:
                continue
            d = det.json()
            kepala = {h["name"].lower(): h["value"] for h in
                      d.get("payload", {}).get("headers", [])}
            hasil.append({"id": m["id"], "dari": kepala.get("from"),
                          "subjek": kepala.get("subject"),
                          "waktu": kepala.get("date"),
                          "cuplikan": d.get("snippet")})
        return hasil

    # -- baca penuh --------------------------------------------------
    def baca(self, id_pesan):
        """Isi penuh satu pesan: {id, dari, subjek, teks, html}."""
        if self.mode == "tiruan":
            for p in self._fixture:
                if p["id"] == id_pesan:
                    return {"id": p["id"], "dari": p.get("dari"),
                            "subjek": p.get("subjek"),
                            "teks": p.get("teks", ""),
                            "html": p.get("html", "")}
            raise EmailGalat(f"pesan tiruan {id_pesan} tidak ada")
        resp = self.sesi.sesi.get(
            f"{GMAIL_API}/messages/{id_pesan}",
            headers=_kepala_auth(),
            params={"format": "full"}, timeout=30)
        if resp.status_code != 200:
            raise EmailGalat(
                f"Gmail API menolak baca pesan: status "
                f"{resp.status_code}")
        d = resp.json()
        kepala = {h["name"].lower(): h["value"] for h in
                  d.get("payload", {}).get("headers", [])}
        teks, html = _kumpulkan_teks(d.get("payload", {}))
        return {"id": id_pesan, "dari": kepala.get("from"),
                "subjek": kepala.get("subject"),
                "teks": teks, "html": html}


def buka_tautan_verifikasi(tautan, penanda_berhasil=None, sesi=None):
    """Buka tautan verifikasi lewat sesi HTTP badan sendiri dan
    nilai hasil dari halaman yang kembali. Kembalikan dict:
    {tautan, status_http, berhasil, alasan}. Berhasil = status
    2xx/3xx, tidak memuat penanda gagal bawaan, dan (bila penanda
    diberi) memuat penanda keberhasilan."""
    sesi = sesi or operator_http.SesiHTTP("verifikasi")
    r = sesi.minta("GET", tautan, batas_waktu=30)
    teks = (r.text or "").lower()
    gagal = [p for p in PENANDA_GAGAL_BAWAAN if p in teks]
    if gagal:
        return {"tautan": tautan, "status_http": r.status_code,
                "berhasil": False,
                "alasan": f"halaman memuat penanda gagal: {gagal}"}
    if penanda_berhasil and penanda_berhasil.lower() not in teks:
        return {"tautan": tautan, "status_http": r.status_code,
                "berhasil": False,
                "alasan": ("penanda keberhasilan tidak ditemukan di "
                           "halaman hasil")}
    if not (200 <= r.status_code < 400):
        return {"tautan": tautan, "status_http": r.status_code,
                "berhasil": False,
                "alasan": f"status HTTP {r.status_code}"}
    return {"tautan": tautan, "status_http": r.status_code,
            "berhasil": True,
            "alasan": "halaman hasil lolos semua penanda"}


def verifikasi_dari_email(kotak, kueri, pola_tautan=None,
                          penanda_berhasil=None, sesi_http=None):
    """Satu pekerjaan utuh: cari email verifikasi -> baca -> ekstrak
    tautan -> buka -> nilai. Kembalikan laporan terstruktur.
    Melempar EmailGalat bila email/tautan tidak ditemukan."""
    daftar = kotak.cari(kueri, maks=5)
    if not daftar:
        raise EmailGalat(f"tidak ada email cocok dengan {kueri!r}")
    pesan = kotak.baca(daftar[0]["id"])
    tautan = ekstrak_tautan(pesan["teks"], pesan["html"], pola_tautan)
    if not tautan:
        raise EmailGalat("email ditemukan tetapi tidak memuat "
                         "tautan yang cocok")
    hasil = buka_tautan_verifikasi(tautan[0], penanda_berhasil,
                                   sesi_http)
    hasil.update({"email_id": pesan["id"], "dari": pesan["dari"],
                  "subjek": pesan["subjek"],
                  "jumlah_tautan_ditemukan": len(tautan)})
    return hasil
