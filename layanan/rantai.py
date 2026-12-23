# Rantai v2 untuk Badan Internet Von — meniru format Aliran Jiwa v2
# (rujukan: ~/workspace/aliran-jiwa/rantai.py, dibaca saja, tidak diubah).
# Bentuk kanonis: entri tanpa bidang "tanda", JSON kunci terurut,
# pemisah rapat, UTF-8. Hash entri = sha256 hex atas bentuk kanonis.
# Tanda tangan = Ed25519 atas byte kanonis yang sama, base64.
# Rantai bersifat per umpan: badan ini hanya merantai entrinya sendiri.
import json, hashlib, base64

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey, Ed25519PublicKey)
    from cryptography.hazmat.primitives import serialization
    _BACKEND = "cryptography"
except ImportError:
    # Jalan mandiri tanpa paket luar: Ed25519 murni Python (RFC 8032)
    # vendored di ed25519_murni.py. "priv" pada backend ini = benih
    # 32 byte mentah itu sendiri.
    import ed25519_murni as _murni
    _BACKEND = "murni-python"

BIDANG_WAJIB = ("v", "id", "ts", "badan", "jenis", "isi", "seq", "prev", "hlc", "tanda")

# ROTASI KUNCI (draf perbaikan 24 Des 2026 — benih badan pernah
# terunggah ke repo publik dalam bentuk Base64, jadi kunci lama
# dianggap terbuka dan WAJIB dirotasi, bukan sekadar dihapus dari
# repo: riwayat git menyimpan salinannya selamanya).
#
# Entri jenis "rotasi-kunci" adalah pernyataan pemilik umpan yang
# ditandatangani kunci yang SEDANG AKTIF pada posisi entri itu
# (genesis untuk rotasi pertama, kunci hasil rotasi sebelumnya
# untuk rotasi berikutnya). Isi wajibnya:
#   kunci_publik_baru : base64 kunci publik Ed25519 pengganti
#                       (32 byte mentah, berbeda dari kunci aktif).
#   seq_efektif       : seq pertama yang wajib ditandatangani
#                       kunci baru; WAJIB persis seq entri rotasi + 1.
# Entri rotasi itu sendiri tetap ditandatangani kunci LAMA dan
# memajukan rantai seperti entri biasa. Sesudah seq_efektif,
# entri yang ditandatangani kunci lama/asing ditolak.
JENIS_ROTASI = "rotasi-kunci"


def kanonis(entri):
    salin = {k: v for k, v in entri.items() if k != "tanda"}
    return json.dumps(salin, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def hash_entri(entri):
    return hashlib.sha256(kanonis(entri)).hexdigest()


def hitung_jangkar(jalur_jurnal):
    """Hash awalan v1: seluruh byte baris jurnal sebelum baris v2 pertama.
    Jurnal badan ini tidak punya awalan v1, jadi jangkar = sha256 byte kosong."""
    h = hashlib.sha256()
    try:
        with open(jalur_jurnal, "rb") as f:
            for baris in f:
                if not baris.strip():
                    continue
                try:
                    e = json.loads(baris.decode("utf-8"))
                except Exception:
                    h.update(baris)
                    continue
                if e.get("v") == 2:
                    break
                h.update(baris)
    except FileNotFoundError:
        pass
    return h.hexdigest()


def kunci_dari_benih(benih):
    """benih: 32 byte mentah. Kembalikan (pegangan kunci privat, byte
    publik mentah). Pegangan privat bergantung backend: objek kunci
    (cryptography) atau benih mentah itu sendiri (murni-python)."""
    if _BACKEND == "cryptography":
        priv = Ed25519PrivateKey.from_private_bytes(benih)
        pub = priv.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return priv, pub
    return benih, _murni.publickey(benih)


def tanda_byte(pesan, priv):
    """Tanda tangan Ed25519 mentah (64 byte) atas byte pesan."""
    if _BACKEND == "cryptography":
        return priv.sign(pesan)
    return _murni.signature(pesan, priv, _murni.publickey(priv))


def verifikasi_byte(pesan, tanda_b64, kunci_publik_b64):
    """True hanya bila tanda tangan sah atas pesan dengan kunci publik."""
    try:
        tanda = base64.b64decode(tanda_b64)
        pub = base64.b64decode(kunci_publik_b64)
    except Exception:
        return False
    if _BACKEND == "cryptography":
        try:
            Ed25519PublicKey.from_public_bytes(pub).verify(tanda, pesan)
            return True
        except Exception:
            return False
    try:
        return bool(_murni.checkvalid(tanda, pesan, pub))
    except Exception:
        return False


def tanda_entri(entri, priv):
    sig = tanda_byte(kanonis(entri), priv)
    return base64.b64encode(sig).decode("ascii")


def verifikasi_entri(entri, kunci_publik_b64):
    return verifikasi_byte(kanonis(entri), entri["tanda"], kunci_publik_b64)


class RantaiRusak(Exception):
    pass


def _kunci_genesis(semua_entri):
    for e in semua_entri:
        if e.get("v") == 2 and e.get("seq") == 1 and e.get("kunci_publik"):
            return e["kunci_publik"]
    return None


def _kunci_baru_sah(kunci_publik_baru):
    try:
        mentah = base64.b64decode(kunci_publik_baru)
    except Exception:
        return False
    return len(mentah) == 32


def _jadwal_rotasi(semua_entri):
    """Jadwal rotasi kunci yang TERVERIFIKASI, dihitung dengan
    jalan sekuensial mengikuti urutan berkas (aturan rumah yang
    sama seperti arahan sambung: prev selalu menunjuk ekor
    TERSIMPAN). Sebuah entri rotasi hanya masuk jadwal bila
    keempat ikatan ini lolos sekaligus:
      1. prev-nya = hash entri v2 tersimpan tepat sebelumnya;
      2. seq_efektif == seq entri rotasi + 1 persis;
      3. kunci_publik_baru berbentuk sah dan berbeda dari kunci
         yang aktif pada posisi entri itu;
      4. tanda tangannya sah terhadap kunci yang aktif pada
         posisi entri itu (genesis untuk rotasi pertama; kunci
         hasil rotasi yang sudah terjadwal untuk berikutnya).
    Rotasi bertanda tangan kunci asing, kunci lama yang sudah
    digantikan, atau kunci genesis sesudah rotasi pertama TIDAK
    masuk jadwal, dan validasi penuh akan menolak entri itu.
    Mengembalikan (kunci_genesis, jadwal) dengan jadwal = daftar
    {seq_rotasi, seq_efektif, kunci_baru} menaik menurut berkas."""
    kunci_genesis = _kunci_genesis(semua_entri)
    jadwal = []
    if kunci_genesis is None:
        return kunci_genesis, jadwal

    def kunci_pada(seq):
        aktif = kunci_genesis
        for r in jadwal:
            if isinstance(seq, int) and seq >= r["seq_efektif"]:
                aktif = r["kunci_baru"]
        return aktif

    ekor_hash = None
    for e in semua_entri:
        if e.get("v") != 2:
            continue
        try:
            h = hash_entri(e)
        except Exception:
            ekor_hash = None
            continue
        if e.get("jenis") == JENIS_ROTASI:
            baru = e.get("kunci_publik_baru")
            efektif = e.get("seq_efektif")
            if (e.get("prev") == ekor_hash
                    and isinstance(efektif, int)
                    and isinstance(e.get("seq"), int)
                    and efektif == e["seq"] + 1
                    and _kunci_baru_sah(baru)
                    and baru != kunci_pada(e["seq"])):
                try:
                    if verifikasi_entri(e, kunci_pada(e["seq"])):
                        jadwal.append({
                            "seq_rotasi": e["seq"],
                            "seq_efektif": efektif,
                            "kunci_baru": baru,
                        })
                except Exception:
                    pass
        ekor_hash = h
    return kunci_genesis, jadwal


def _buat_resolver(kunci_genesis, jadwal):
    """kunci_pada(seq): kunci publik yang berwenang menandatangani
    entri dengan seq itu, menurut jadwal rotasi terverifikasi."""
    def kunci_pada(seq):
        aktif = kunci_genesis
        for r in jadwal:
            if isinstance(seq, int) and seq >= r["seq_efektif"]:
                aktif = r["kunci_baru"]
        return aktif
    return kunci_pada


def _pindai_arahan(semua_entri, kunci_pada=None):
    """Pindai awal arahan pemulihan terpimpin — meniru pindai awal
    proyeksi.py Aliran Jiwa produksi ('karantina' + 'sambung', mesin
    pemulihan dari insiden produksi 28 Nov 2026). Arahan hanya
    dihormati bila tanda tangan entri arahannya sendiri sah terhadap
    kunci yang berwenang pada posisi arahan itu (kunci_pada(seq)
    menurut jadwal rotasi terverifikasi; tanpa jadwal rotasi ini
    persis kunci genesis, perilaku warisan); arahan yang tidak lolos
    pindai diabaikan dan validasi penuh tetap menangkap rantai yang
    rusak.

    Perbedaan identifikasi dari produksi: id entri umpan ini
    diturunkan dari (ts, seq), jadi dua penulis serentak bisa memuat
    id yang SAMA (insiden 24 Des 2026: dua entri seq 741 ber-id
    sama persis). Karena itu arahan di sini menamai sasarannya
    dengan id DAN hash entri ('target_hash' untuk karantina,
    'segmen_hash' sejajar untuk sambung); hash yang memutuskan,
    id menjadi label terbaca manusia.

    Mengembalikan (karantina, sambung):
    - karantina: set hash entri yang pemeriksaan tanda tangannya
      dilewati oleh arahan 'karantina' (seluruh pemeriksaan
      struktural tetap berlaku dan rantainya tetap maju — persis
      semantik produksi).
    - sambung: {id_arahan: set(hash anggota segmen)} dari arahan
      'sambung' yang lolos semua ikatan pindai: tanda tangan pemilik
      umpan sah; semua anggota segmen milik badan yang sama dan
      tidak memuat genesis; seq arahan lebih besar dari semua seq
      anggota; dan prev arahan = hash entri TERSIMPAN tepat sebelum
      arahan menurut urutan berkas (aturan rumah: prev selalu
      menunjuk ekor tersimpan, termasuk entri terkarantina). Pada
      insiden produksi segmen yang dimaafkan duduk di ekor
      tersimpan sehingga rumusnya berimpit dengan 'prev = hash
      anggota terakhir segmen'; di umpan ini garis utama sudah
      berlanjut melewati entri yatim, jadi jangkar arahan adalah
      ekor tersimpan pada posisi arahan itu sendiri."""
    kunci_genesis = _kunci_genesis(semua_entri)
    karantina = set()
    sambung = {}
    if kunci_genesis is None:
        return karantina, sambung
    by_hash = {}
    for e in semua_entri:
        if e.get("v") == 2:
            try:
                by_hash[hash_entri(e)] = e
            except Exception:
                pass

    def tanda_sah(e):
        try:
            kunci = kunci_pada(e.get("seq")) if kunci_pada else kunci_genesis
            return verifikasi_entri(e, kunci)
        except Exception:
            return False

    for i, e in enumerate(semua_entri):
        if e.get("v") != 2:
            continue
        if e.get("jenis") == "karantina" and e.get("target"):
            if not tanda_sah(e):
                continue
            th = e.get("target_hash")
            for h, calon in by_hash.items():
                if calon.get("id") == e["target"] and (th is None or h == th):
                    karantina.add(h)
        elif e.get("jenis") == "sambung" and e.get("segmen"):
            if not tanda_sah(e):
                continue
            segmen = list(e["segmen"])
            segmen_hash = list(e.get("segmen_hash") or [])
            anggota = []
            sah = True
            for j, id_anggota in enumerate(segmen):
                h_anggota = segmen_hash[j] if j < len(segmen_hash) else None
                calon = by_hash.get(h_anggota) if h_anggota else None
                if calon is None:
                    # Tanpa hash pendamping: cocokkan id. Jalur ini
                    # ambigu bila id bertabrakan; arahan rumah selalu
                    # membawa segmen_hash, jadi jalur ini hanya
                    # warisan kompatibilitas.
                    cocok = [c for c in semua_entri
                             if c.get("v") == 2 and c.get("id") == id_anggota]
                    if len(cocok) != 1:
                        sah = False
                        break
                    calon = cocok[0]
                if (calon.get("id") != id_anggota
                        or calon.get("badan") != e.get("badan")
                        or calon.get("seq") == 1):
                    sah = False
                    break
                anggota.append(calon)
            if not sah or not anggota:
                continue
            if e["seq"] <= max(a["seq"] for a in anggota):
                continue
            sebelumnya = None
            for k in range(i - 1, -1, -1):
                if semua_entri[k].get("v") == 2:
                    sebelumnya = semua_entri[k]
                    break
            if sebelumnya is None or e.get("prev") != hash_entri(sebelumnya):
                continue
            sambung[e["id"]] = {hash_entri(a) for a in anggota}
    return karantina, sambung


def validasi_umpan(semua_entri, jalur_jurnal):
    """Bungkus warisan: mengembalikan (kunci_genesis_b64,
    (seq_ekor, hash_ekor)) persis seperti sebelumnya."""
    hasil = validasi_umpan_lengkap(semua_entri, jalur_jurnal)
    return hasil["kunci_genesis"], (hasil["seq_ekor"], hasil["hash_ekor"])


def validasi_umpan_lengkap(semua_entri, jalur_jurnal):
    """Validasi penuh umpan v2 satu badan. Mengembalikan dict
    {kunci_genesis, kunci_aktif, seq_ekor, hash_ekor,
    jumlah_rotasi, jadwal_rotasi}. Melempar RantaiRusak pada
    pelanggaran pertama.

    Rotasi kunci (lihat JENIS_ROTASI): entri sebelum seq_efektif
    sebuah rotasi diverifikasi dengan kunci yang berwenang pada
    masa itu (genesis untuk masa pertama); entri rotasi itu
    sendiri diverifikasi dengan kunci SEBELUMnya dan wajib cocok
    dengan jadwal rotasi terverifikasi (_jadwal_rotasi); sesudah
    seq_efektif, hanya kunci baru yang diterima. kunci_aktif
    hasil akhir = kunci yang berwenang menandatangani entri
    berikutnya (inilah yang harus dicocokkan runtime dengan benih
    privat yang ia pegang — BUKAN lagi selalu kunci genesis).

    Arahan pemulihan terpimpin (lihat _pindai_arahan): entri
    terkarantina dilewati HANYA pada pemeriksaan tanda tangan;
    anggota segmen 'sambung' tetap diperiksa tanda tangannya
    (dengan kunci yang berwenang pada seq anggota itu sendiri)
    tetapi dilewati pada pemeriksaan seq/prev dan TIDAK memajukan
    keadaan rantai; arahan 'sambung' itu sendiri diperiksa tanda
    tangannya, seq-nya wajib lebih besar dari keadaan rantai saat
    itu, dan keadaan rantai menjadi (seq arahan, hash arahan)."""
    jangkar = hitung_jangkar(jalur_jurnal)
    kunci_genesis, jadwal = _jadwal_rotasi(semua_entri)
    kunci_pada = (_buat_resolver(kunci_genesis, jadwal)
                  if kunci_genesis is not None else None)
    karantina, sambung = _pindai_arahan(semua_entri, kunci_pada)
    dimaafkan = set()
    for seg in sambung.values():
        dimaafkan |= set(seg)
    kunci_publik = None
    kunci_aktif = None
    terakhir = None
    rotasi_terpakai = {}

    def periksa_tanda(e, h, kunci=None):
        if h in karantina:
            return  # terkarantina: tanda tangan dilewati oleh arahan karantina
        if not verifikasi_entri(e, kunci if kunci is not None else kunci_aktif):
            raise RantaiRusak(f"entri {e['id']}: tanda tangan tidak sah")

    for e in semua_entri:
        if e.get("v") != 2:
            continue
        for b in BIDANG_WAJIB:
            if b not in e:
                raise RantaiRusak(f"entri {e.get('id')}: bidang wajib {b} hilang")
        if not isinstance(e["seq"], int) or not isinstance(e["hlc"], list) or len(e["hlc"]) != 2:
            raise RantaiRusak(f"entri {e['id']}: seq/hlc tidak sah")
        h = hash_entri(e)
        if h in dimaafkan:
            # Anggota segmen yang dimaafkan arahan 'sambung': tanda
            # tangan tetap diperiksa dengan kunci yang berwenang
            # pada seq anggota itu sendiri; seq/prev dilewati;
            # rantai tidak maju.
            if kunci_publik is None:
                raise RantaiRusak(f"entri {e['id']}: anggota segmen sebelum genesis")
            periksa_tanda(e, h, kunci_pada(e["seq"]))
            continue
        if e["seq"] == 1 and e["id"] not in sambung:
            if terakhir is not None:
                raise RantaiRusak(f"genesis kedua {e['id']}")
            if e.get("prev") is not None:
                raise RantaiRusak(f"genesis {e['id']}: prev harus null")
            if e.get("jangkar") != jangkar:
                raise RantaiRusak(f"genesis {e['id']}: jangkar tidak cocok")
            if not e.get("kunci_publik"):
                raise RantaiRusak(f"genesis {e['id']}: kunci_publik hilang")
            kunci_publik = e["kunci_publik"]
            kunci_aktif = kunci_publik
            periksa_tanda(e, h, kunci_publik)
            terakhir = (e["seq"], h)
            continue
        if terakhir is None:
            raise RantaiRusak(f"entri {e['id']}: seq {e['seq']} tanpa genesis")
        if e["id"] in sambung:
            # Arahan setel-ulang: seq wajib maju dari keadaan rantai;
            # prev dan keanggotaan segmen sudah diikat pindai awal.
            if e["seq"] <= terakhir[0]:
                raise RantaiRusak(f"arahan sambung {e['id']}: seq tidak maju dari rantai")
            periksa_tanda(e, h, kunci_pada(e["seq"]))
            terakhir = (e["seq"], h)
            continue
        seq_lalu, hash_lalu = terakhir
        if e["seq"] != seq_lalu + 1:
            raise RantaiRusak(f"entri {e['id']}: seq melompat {seq_lalu} -> {e['seq']}")
        if e.get("prev") != hash_lalu:
            raise RantaiRusak(f"entri {e['id']}: prev tidak menunjuk entri sebelumnya")
        if e.get("jenis") == JENIS_ROTASI:
            # Entri rotasi: wajib persis entri jadwal terverifikasi
            # pada seq ini, ditandatangani kunci yang aktif SEBELUM
            # rotasi; sesudah lolos, kunci aktif berganti.
            item = next((r for r in jadwal if r["seq_rotasi"] == e["seq"]), None)
            if (item is None
                    or item["kunci_baru"] != e.get("kunci_publik_baru")
                    or item["seq_efektif"] != e.get("seq_efektif")):
                raise RantaiRusak(
                    f"entri {e['id']}: rotasi-kunci tidak terdaftar dalam "
                    "jadwal terverifikasi (tanda tangan bukan dari kunci "
                    "yang aktif pada posisinya, seq_efektif bukan seq+1, "
                    "atau prev tidak berjangkar ekor tersimpan)")
            periksa_tanda(e, h, kunci_aktif)
            kunci_aktif = item["kunci_baru"]
            rotasi_terpakai[e["seq"]] = item
            terakhir = (e["seq"], h)
            continue
        periksa_tanda(e, h, kunci_aktif)
        terakhir = (e["seq"], h)
    if terakhir is None:
        raise RantaiRusak("umpan kosong: belum ada genesis")
    return {
        "kunci_genesis": kunci_publik,
        "kunci_aktif": kunci_aktif,
        "seq_ekor": terakhir[0],
        "hash_ekor": terakhir[1],
        "jumlah_rotasi": len(rotasi_terpakai),
        "jadwal_rotasi": jadwal,
    }
