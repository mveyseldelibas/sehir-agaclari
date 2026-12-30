"""Durum katmani: web/veri/durum/XX.bin (il .bin ile ayni sira, nokta basina 1 bayt) + durum.json. python web.py"""
import json
from ortak import *
import pandas as pd
W = KOK / "web/veri"; (W / "durum").mkdir(exist_ok=True); KOD = {"hala yesil": 0, "muhtemelen kayip": 1, "belirsiz": 2, "bilinmiyor": 3, "tarla": 4, "veri yetersiz": 5}
O = {r["il"]: r for r in json.load(open(CIKTI / "tr/ozet.json", encoding="utf-8"))["iller"]}; J = {}; top = np.zeros(6, int)
for i in range(1, 82):
    b = (W / f"il/{i:02d}.bin").read_bytes(); n = len(b) // 10; lon, lat = np.frombuffer(b, "<f4", n), np.frombuffer(b, "<f4", n, 4 * n)
    a = pd.read_parquet(VERI / "tr/nokta.parquet", filters=[("il", "==", i)]); d = pd.read_parquet(CIKTI / f"tr/nokta_{i:02d}.parquet")
    assert n == len(a) == len(d) and (a.agac_id.values == d.agac_id.values).all() and np.array_equal(a.lon.values.astype("f4"), lon) and np.array_equal(a.lat.values.astype("f4"), lat), i
    k = d.durum.map(KOD); assert k.notna().all(); k = k.values.astype("u1"); (W / f"durum/{i:02d}.bin").write_bytes(k.tobytes()); s = np.bincount(k, minlength=6); top += s; r = O[i]; assert s[1] == r["muhtemelen kayip"]
    J[f"{i:02d}"] = dict(say=s.tolist(), kayip=round(100 * s[1] / s[:3].sum(), 1), deg=round(100 * s[:3].sum() / n), ha=r["kayip_ha"], sinif=r["sinif"])
(W / "durum.json").write_text(json.dumps(J, separators=(",", ":")), encoding="utf-8"); print(len(J), top.tolist(), top.sum())
