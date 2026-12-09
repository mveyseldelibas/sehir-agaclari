"""Kentsel maskeye gore hangi CHM karesinden hangi satir araliklarinin okunacagini cikarir -> veri/chm_plan.json
Satir maliyeti ~6 KB (deflate, tam genislik 65 536 px seritler). Kullanim: python chm_plan.py [il ...]"""
import json, sys

import numpy as np
import rasterio
import shapely
from pyproj import Transformer

from ortak import *

T4 = Transformer.from_crs(4326, 3857, always_xy=True)
RES = 1.194328566955889
PAY = 30  # m, maske kenarina ek


def araliklar(satirlar):
    s = np.unique(satirlar)
    if not len(s): return []
    kir = np.nonzero(np.diff(s) > 1)[0]
    bas = np.r_[s[0], s[kir + 1]]; son = np.r_[s[kir], s[-1]]
    return [[int(a), int(b) + 1] for a, b in zip(bas, son)]


KAPSAM = os.environ.get("SA_KAPSAM", "")  # "merkez" -> yalniz il merkezi kenti


def il_plan(kod, kareler):
    with rasterio.open(MASKE / (f"il={kod}_merkez.tif" if KAPSAM == "merkez" else f"il={kod}.tif")) as d:
        m = d.read(1).astype(bool); tr = d.transform
    r, c = np.nonzero(m)
    if not len(r): return {}
    # hucre kutulari -> 3857
    lon0 = tr.c + c * tr.a; lon1 = lon0 + tr.a
    lat1 = tr.f + r * tr.e; lat0 = lat1 + tr.e
    x0, y0 = T4.transform(lon0, lat0); x1, y1 = T4.transform(lon1, lat1)
    x0, y0, x1, y1 = (np.asarray(v) for v in (x0, y0, x1, y1))
    plan = {}
    for q, g in kareler:
        gx0, gy0, gx1, gy1 = g
        sec = (x1 > gx0) & (x0 < gx1) & (y1 > gy0) & (y0 < gy1)
        if not sec.any(): continue
        ra = np.floor((gy1 - y1[sec] - PAY) / RES).astype(int).clip(0, 65535)
        rb = np.ceil((gy1 - y0[sec] + PAY) / RES).astype(int).clip(0, 65536)
        ca = np.floor((x0[sec] - gx0 - PAY) / RES).astype(int).clip(0, 65535)
        cb = np.ceil((x1[sec] - gx0 + PAY) / RES).astype(int).clip(0, 65536)
        sat = np.concatenate([np.arange(a, b) for a, b in zip(ra, rb)])
        plan[q] = {"satir": araliklar(sat), "sutun": [int(ca.min()), int(cb.max())], "hucre": int(sec.sum())}
    return plan


if __name__ == "__main__":
    kf = json.load(open(CHM_KARELER))["features"]
    kareler = []
    for f in kf:
        g = shapely.geometry.shape(f["geometry"]).bounds
        xa, ya = T4.transform(g[0], g[1]); xb, yb = T4.transform(g[2], g[3])
        kareler.append((f["properties"]["tile"], (xa, ya, xb, yb)))
    ozet = json.loads((MASKE / "ozet.json").read_text())
    kodlar = sys.argv[1:] or sorted(ozet)
    out = VERI / ("chm_plan_merkez.json" if KAPSAM == "merkez" else "chm_plan.json")
    P = json.loads(out.read_text()) if out.exists() else {}
    for k in kodlar:
        P[k] = il_plan(k, kareler)
        n = sum(b - a for v in P[k].values() for a, b in v["satir"])
        print(k, len(P[k]), "kare", n, "satir", round(n * 6 / 1024), "MB~", flush=True)
    out.write_text(json.dumps(P))
    tum = sum(b - a for p in P.values() for v in p.values() for a, b in v["satir"])
    print("toplam satir", tum, "~GB", round(tum * 6 / 1024 / 1024, 1))
