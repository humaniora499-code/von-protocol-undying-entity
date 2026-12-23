# Alat kemampuan "tangga-otak-berkunci" — disusun otomatis oleh gelung
# cari-kemampuan Badan Internet dari dokumentasi resmi yang dibaca
# pada langkah cari. Alat ini HANYA bicara ke tuan rumah uji yang
# dinyatakan; ia bukan alat umum untuk layanan nyata.
# Kebutuhan: Menyusun adapter backend groq, openrouter, dan hf-router yang membaca kunci dari toko kredensial tersegel badan (tidak pernah dari berkas biasa), memasukkannya ke BackendTanggaGratis sesudah anak tangga tanpa kunci, lalu menguji ulang SELURUH tangga dengan panggilan berpikir nyata satu per satu: gemini, groq, openrouter-free, hf-router, pollinations, llm7. Hasil tiap anak tangga (menjawab / gagal + sebab persis) ditulis ke jurnal dan bukti uji tangga diperbarui, supaya buku sumber daya membaca status nyata, bukan status 24 Des yang lama.
# Batas: hanya tuan rumah uji yang dinyatakan
# Cara menarik kembali: hapus berkas ini dan tarik bidang
# perpustakaan "tangga-otak-berkunci" lewat jalur penarikan modul
# perbaikan.
import json, sys
sys.path.insert(0, '/home/hatch/workspace/undying-entity/badan-internet/tangan-internet/modul')
import operator_http

TUAN_RUMAH = ''
JALUR = '/'


def jalankan():
    sesi = operator_http.SesiHTTP("alat-tangga-otak-berkunci")
    r = sesi.minta("GET", TUAN_RUMAH + JALUR)
    return {"status": r.status_code, "teks": r.text,
             "url_akhir": r.url}


if __name__ == "__main__":
    hasil = jalankan()
    print(json.dumps({"status": hasil["status"],
                       "url_akhir": hasil["url_akhir"],
                       "panjang_teks": len(hasil["teks"]),
                       "cuplikan": hasil["teks"][:200]}))
