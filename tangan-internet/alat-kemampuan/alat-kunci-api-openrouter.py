# Alat kemampuan "kunci-api-openrouter" — disusun otomatis oleh gelung
# cari-kemampuan Badan Internet dari dokumentasi resmi yang dibaca
# pada langkah cari. Alat ini HANYA bicara ke tuan rumah uji yang
# dinyatakan; ia bukan alat umum untuk layanan nyata.
# Kebutuhan: Menerbitkan kunci API OpenRouter dari akun badan sendiri (masuk dengan akun induk humaniora499@gmail.com di openrouter.ai), menyimpan nilai kunci HANYA di toko kredensial tersegel badan (nama layanan 'openrouter', nama kunci tercatat di jurnal sebagai Kelas B, nilai tidak pernah), lalu membuktikan anak tangga openrouter model :free menjawab panggilan nyata. Inilah obat penolakan 401 'mati tanpa kunci' pada uji tangga 24 Des 2026.
# Batas: hanya tuan rumah uji yang dinyatakan
# Cara menarik kembali: hapus berkas ini dan tarik bidang
# perpustakaan "kunci-api-openrouter" lewat jalur penarikan modul
# perbaikan.
import json, sys
sys.path.insert(0, '/home/hatch/workspace/undying-entity/badan-internet/tangan-internet/modul')
import operator_http

TUAN_RUMAH = ''
JALUR = '/'


def jalankan():
    sesi = operator_http.SesiHTTP("alat-kunci-api-openrouter")
    r = sesi.minta("GET", TUAN_RUMAH + JALUR)
    return {"status": r.status_code, "teks": r.text,
             "url_akhir": r.url}


if __name__ == "__main__":
    hasil = jalankan()
    print(json.dumps({"status": hasil["status"],
                       "url_akhir": hasil["url_akhir"],
                       "panjang_teks": len(hasil["teks"]),
                       "cuplikan": hasil["teks"][:200]}))
