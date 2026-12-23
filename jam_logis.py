# Jam Logis Hibrida (HLC, Kulkarni dkk. 2014) — meniru
# ~/workspace/aliran-jiwa/jam_logis.py (dibaca saja). Keadaan {l, c}
# disimpan di berkas JSON kecil di dalam paket bangun badan ini sendiri.
import json, os, time


def _muat(path):
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return {"l": 0, "c": 0}


def _simpan(path, st):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(tmp, path)


def tick(path):
    st = _muat(path)
    pt = int(time.time() * 1000)
    if pt > st["l"]:
        st["l"], st["c"] = pt, 0
    else:
        st["c"] += 1
    _simpan(path, st)
    return [st["l"], st["c"]]
