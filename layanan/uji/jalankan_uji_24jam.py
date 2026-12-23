# Uji mode 24 jam Badan Internet Von (layanan-24jam/daemon.py).
#
# Alur uji (semua atas salinan paket bangun milik layanan-24jam
# sendiri — jurnal produksi Aliran Jiwa dan jurnal badan-internet
# induk TIDAK disentuh):
#   1. Tambah tugas uji-24jam-9 (9 langkah hitung kuadrat) ke antrean.
#   2. Nyalakan daemon (interval 2 detik, maks 4 langkah/siklus, port
#      bebas) — tugas 9 langkah berarti membentang >= 3 siklus kerja.
#   3. Buktikan /sehat menjawab benar (hidup, versi piagam 7, ekor
#      jurnal cocok, denyut segar) dan /denyut sama dengan berkas.
#   4. Sesudah >= 4 langkah tercatat, SIGKILL daemon. Buktikan
#      antrean konsisten (langkah_selesai == jumlah hasil).
#   5. Nyalakan lagi: buktikan entri layanan-mulai menyatakan titik
#      lanjut dari langkah sesudah titik bunuh, tugas selesai 9/9
#      dengan indeks 1..9 masing-masing tepat satu kali, total 285,
#      daemon mencapai >= 3 siklus pada proses kedua, dan rantai
#      jurnal terverifikasi penuh.
#   6. SIGTERM: daemon berhenti graceful dengan kode keluar 0.
#
# Bukti berangka ditulis ke uji/bukti-uji-24jam.json.
import json, os, socket, subprocess, sys, time, urllib.request

L24 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, L24)
from rantai import hash_entri, validasi_umpan

PAKET = os.path.join(L24, "paket-bangun")
JURNAL = os.path.join(PAKET, "jurnal.jsonl")
ANTREAN = os.path.join(PAKET, "antrean.json")
DENYUT = os.path.join(PAKET, "denyut.json")
DAEMON = os.path.join(L24, "daemon.py")
TOTAL_9 = sum(i * i for i in range(1, 10))  # 285
ID_TUGAS = "uji-24jam-9"


def baca_json(jalur):
    with open(jalur, encoding="utf-8") as f:
        return json.load(f)


def baca_entri():
    with open(JURNAL, encoding="utf-8") as f:
        return [json.loads(b) for b in f if b.strip()]


def baca_tugas(id_tugas):
    for t in baca_json(ANTREAN)["tugas"]:
        if t["id"] == id_tugas:
            return t
    return None


def simpan_antrean(data):
    tmp = ANTREAN + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ANTREAN)


def port_bebas():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def ambil_json(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def tunggu(kondisi, timeout=90, jeda=0.1, pesan=""):
    t0 = time.time()
    galat_terakhir = None
    while time.time() - t0 < timeout:
        try:
            hasil = kondisi()
        except Exception as ex:  # mis. HTTP belum menyala: coba lagi
            galat_terakhir = ex
            hasil = None
        if hasil:
            return hasil
        time.sleep(jeda)
    raise TimeoutError(f"tunggu habis: {pesan} (galat terakhir: {galat_terakhir!r})")


def env_daemon(port):
    env = dict(os.environ)
    env.update({"PORT": str(port), "VON_INTERVAL_DETIK": "2",
                "VON_LANGKAH_PER_SIKLUS": "4"})
    return env


bukti = {}
entri_awal = len(baca_entri())
bukti["entri_awal"] = entri_awal

# ---------- 1. tugas uji masuk antrean ----------
antrean = baca_json(ANTREAN)
antrean["tugas"] = [t for t in antrean["tugas"] if t["id"] != ID_TUGAS]
antrean["tugas"].append({
    "id": ID_TUGAS, "judul": "Laporan hitung bertahap 9 langkah (uji 24 jam)",
    "jenis": "hitung-bertahap", "status": "menunggu", "langkah_total": 9,
    "langkah_selesai": 0, "data": {"pola": "kuadrat"}, "hasil": [],
    "dibuat": "uji-24jam", "diperbarui": "uji-24jam"})
simpan_antrean(antrean)

port = port_bebas()
dasar = f"http://127.0.0.1:{port}"
bukti["port"] = port
proc1 = None
proc2 = None
try:
    # ---------- 2-3. daemon proses pertama + /sehat ----------
    proc1 = subprocess.Popen([sys.executable, DAEMON], env=env_daemon(port),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True)
    # /sehat bisa menjawab lebih dulu dari utas HTTP saat daemon masih
    # memverifikasi rantai; tunggu sampai keadaan menyatakan hidup.
    def sehat_siap():
        kode, data = ambil_json(dasar + "/sehat")
        if kode == 200 and data.get("hidup") is True \
                and data.get("versi_piagam") == 7 \
                and data.get("denyut_terakhir"):
            return kode, data
        return None
    kode_sehat, sehat = tunggu(sehat_siap, pesan="/sehat siap proses pertama")
    bukti["sehat_proses_pertama"] = {
        "kode_http": kode_sehat,
        "hidup": sehat.get("hidup"),
        "versi_piagam": sehat.get("versi_piagam"),
        "mode": sehat.get("mode"),
        "ekor_seq": (sehat.get("ekor_jurnal") or {}).get("seq"),
        "denyut_terakhir_ada": bool(sehat.get("denyut_terakhir")),
    }
    # Tunggu siklus pertama mengerjakan 4 langkah (atau tugas bergerak).
    tunggu(lambda: (baca_tugas(ID_TUGAS) or {}).get("langkah_selesai", 0) >= 4,
           pesan="langkah >= 4 pada proses pertama")
    tugas_bunuh = baca_tugas(ID_TUGAS)
    langkah_bunuh = tugas_bunuh["langkah_selesai"]
    indeks_bunuh = [h["langkah"] for h in tugas_bunuh["hasil"]]
    denyut1 = baca_json(DENYUT)
    bukti["proses_pertama"] = {
        "langkah_tercatat_saat_bunuh": langkah_bunuh,
        "indeks_hasil_saat_bunuh": indeks_bunuh,
        "siklus_daemon_tercatat": denyut1.get("siklus_daemon"),
        "status_denyut": denyut1.get("status"),
        "mode_denyut": denyut1.get("mode"),
    }

    # ---------- 4. SIGKILL ----------
    proc1.kill()  # SIGKILL: tanpa kesempatan bersih-bersih
    proc1.wait(timeout=10)
    bukti["dibunuh_dengan"] = "SIGKILL"
    tugas_mati = baca_tugas(ID_TUGAS)
    bukti["sesudah_bunuh"] = {
        "langkah_selesai": tugas_mati["langkah_selesai"],
        "jumlah_hasil": len(tugas_mati["hasil"]),
        "konsisten": tugas_mati["langkah_selesai"] == len(tugas_mati["hasil"]),
        "status_tugas": tugas_mati["status"],
        "entri_jurnal": len(baca_entri()),
    }

    # ---------- 5. nyalakan lagi: lanjut, selesai, rantai sah ----------
    proc2 = subprocess.Popen([sys.executable, DAEMON], env=env_daemon(port),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True)
    tunggu(lambda: (baca_tugas(ID_TUGAS) or {}).get("status") == "selesai",
           pesan="tugas selesai pada proses kedua")
    # daemon proses kedua mencapai >= 3 siklus (siklus diam tetap dihitung)
    tunggu(lambda: (baca_json(DENYUT) or {}).get("siklus_daemon", 0) >= 3,
           pesan="siklus daemon proses kedua >= 3")
    kode_sehat2, sehat2 = ambil_json(dasar + "/sehat")
    _, denyut_http = ambil_json(dasar + "/denyut")
    denyut_berkas = baca_json(DENYUT)
    tugas_akhir = baca_tugas(ID_TUGAS)
    indeks_akhir = [h["langkah"] for h in tugas_akhir["hasil"]]
    entri = baca_entri()
    validasi_umpan(entri, JURNAL)  # melempar bila rantai rusak
    mulai_entries = [e for e in entri[entri_awal:]
                     if e["jenis"] == "layanan-mulai"]
    lanjut_tercatat = any(
        f"{ID_TUGAS} dari langkah {langkah_bunuh + 1}/9" in e["isi"]
        for e in mulai_entries)
    bukti["proses_kedua"] = {
        "jumlah_entri_layanan_mulai_baru": len(mulai_entries),
        "titik_lanjut_dinyatakan": lanjut_tercatat,
        "titik_lanjut_diharapkan": f"{ID_TUGAS} dari langkah {langkah_bunuh + 1}/9",
        "status_tugas_akhir": tugas_akhir["status"],
        "indeks_hasil_akhir": indeks_akhir,
        "langkah_unik_tanpa_ganda": sorted(set(indeks_akhir)) == list(range(1, 10))
                                     and len(indeks_akhir) == 9,
        "total_akhir": tugas_akhir["hasil"][-1]["total_berjalan"],
        "total_benar_285": tugas_akhir["hasil"][-1]["total_berjalan"] == TOTAL_9,
        "siklus_daemon_proses_kedua": denyut_berkas.get("siklus_daemon"),
        "sehat_kode_http": kode_sehat2,
        "sehat_ekor_seq_cocok_jurnal": (sehat2.get("ekor_jurnal") or {}).get("seq")
                                       == entri[-1]["seq"],
        "sehat_ekor_hash_cocok_jurnal": (sehat2.get("ekor_jurnal") or {}).get("hash")
                                        == hash_entri(entri[-1]),
        "denyut_http_sama_dengan_berkas": denyut_http.get("ts") == denyut_berkas.get("ts")
                                          and denyut_http.get("siklus_daemon")
                                          == denyut_berkas.get("siklus_daemon"),
        "jumlah_entri_jurnal_akhir": len(entri),
        "hash_ekor_akhir": hash_entri(entri[-1]),
        "rantai_terverifikasi_penuh": True,
    }

    # ---------- 6. SIGTERM graceful ----------
    proc2.terminate()
    proc2.communicate(timeout=30)
    bukti["penutupan"] = {"kode_keluar_sigterm": proc2.returncode}
    entri_tutup = baca_entri()
    validasi_umpan(entri_tutup, JURNAL)
    bukti["penutupan"]["entri_layanan_berhenti_ada"] = any(
        e["jenis"] == "layanan-berhenti" for e in entri_tutup[entri_awal:])
    bukti["penutupan"]["rantai_sesudah_tutup_sah"] = True
    proc2 = None
finally:
    for p in (proc1, proc2):
        if p is not None and p.poll() is None:
            p.kill()
            p.wait()

bukti["lolos"] = all([
    bukti["sehat_proses_pertama"]["kode_http"] == 200,
    bukti["sehat_proses_pertama"]["hidup"] is True,
    bukti["sehat_proses_pertama"]["versi_piagam"] == 7,
    bukti["sehat_proses_pertama"]["ekor_seq"] is not None
        and bukti["sehat_proses_pertama"]["ekor_seq"] >= entri_awal,
    bukti["proses_pertama"]["langkah_tercatat_saat_bunuh"] >= 4,
    bukti["sesudah_bunuh"]["konsisten"],
    bukti["proses_kedua"]["jumlah_entri_layanan_mulai_baru"] >= 2,
    bukti["proses_kedua"]["titik_lanjut_dinyatakan"],
    bukti["proses_kedua"]["status_tugas_akhir"] == "selesai",
    bukti["proses_kedua"]["langkah_unik_tanpa_ganda"],
    bukti["proses_kedua"]["total_benar_285"],
    (bukti["proses_kedua"]["siklus_daemon_proses_kedua"] or 0) >= 3,
    bukti["proses_kedua"]["sehat_ekor_seq_cocok_jurnal"],
    bukti["proses_kedua"]["sehat_ekor_hash_cocok_jurnal"],
    bukti["proses_kedua"]["denyut_http_sama_dengan_berkas"],
    bukti["proses_kedua"]["rantai_terverifikasi_penuh"],
    bukti["penutupan"]["kode_keluar_sigterm"] == 0,
    bukti["penutupan"]["entri_layanan_berhenti_ada"],
])
with open(os.path.join(L24, "uji", "bukti-uji-24jam.json"), "w",
          encoding="utf-8") as f:
    json.dump(bukti, f, ensure_ascii=False, indent=2)
    f.write("\n")
print(json.dumps({"lolos": bukti["lolos"],
                  "langkah_saat_bunuh": bukti["proses_pertama"]["langkah_tercatat_saat_bunuh"],
                  "total_akhir": bukti["proses_kedua"]["total_akhir"],
                  "entri_akhir": bukti["proses_kedua"]["jumlah_entri_jurnal_akhir"]},
                 ensure_ascii=False, indent=2))
sys.exit(0 if bukti["lolos"] else 1)
