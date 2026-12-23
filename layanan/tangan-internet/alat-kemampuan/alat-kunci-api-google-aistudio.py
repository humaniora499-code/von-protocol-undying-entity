# Alat kemampuan "kunci-api-google-aistudio" — disusun otomatis oleh gelung
# cari-kemampuan Badan Internet dari dokumentasi resmi yang dibaca
# pada langkah cari. Alat ini HANYA bicara ke tuan rumah uji yang
# dinyatakan; ia bukan alat umum untuk layanan nyata.
# Kebutuhan: Menerbitkan kunci API Google AI Studio (Gemini API) dari akun induk badan sendiri humaniora499@gmail.com lewat konsol AI Studio memakai operator peramban/API badan, menyimpan nilai kunci HANYA di toko kredensial tersegel badan (nama layanan 'google-aistudio', nama kunci tercatat di jurnal sebagai Kelas B, nilai tidak pernah), lalu membuktikan anak tangga gemini menjawab memakai kunci milik akun badan sendiri — bukan lagi konektor rumah.
# Batas: hanya tuan rumah uji yang dinyatakan
# Cara menarik kembali: hapus berkas ini dan tarik bidang
# perpustakaan "kunci-api-google-aistudio" lewat jalur penarikan modul
# perbaikan.
import json, sys
sys.path.insert(0, '/home/hatch/workspace/undying-entity/badan-internet/tangan-internet/modul')
import operator_http

TUAN_RUMAH = ''
JALUR = '/'


def jalankan():
    sesi = operator_http.SesiHTTP("alat-kunci-api-google-aistudio")
    r = sesi.minta("GET", TUAN_RUMAH + JALUR)
    return {"status": r.status_code, "teks": r.text,
             "url_akhir": r.url}


if __name__ == "__main__":
    hasil = jalankan()
    print(json.dumps({"status": hasil["status"],
                       "url_akhir": hasil["url_akhir"],
                       "panjang_teks": len(hasil["teks"]),
                       "cuplikan": hasil["teks"][:200]}))
