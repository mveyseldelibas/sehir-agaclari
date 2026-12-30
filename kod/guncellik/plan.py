"""Nokta -> MGRS karosu -> 1024'luk COG blogu plani -> veri/tr/plan.json, veri/tr/nokta.parquet"""
import json, requests
from ortak import *
import pandas as pd, pyarrow.parquet as pq
from pyproj import Transformer
TR = VERI / "tr"
K = {}; body = dict(collections=["sentinel-2-c1-l2a"], bbox=[25.6, 35.7, 44.9, 42.2], datetime="2025-07-10T00:00:00Z/2025-07-17T00:00:00Z", limit=100); url = "https://earth-search.aws.element84.com/v1/search"
while True:
    j = requests.post(url, json=body, timeout=90).json()
    for f in j["features"]:
        a = f["assets"]["red"]; t = a.get("proj:transform") or f["properties"].get("proj:transform"); e = f["properties"].get("proj:epsg") or int(str(f["properties"]["proj:code"]).split(":")[1])
        K[f["properties"]["grid:code"]] = (int(e), t[2], t[5])
    n = [l for l in j.get("links", []) if l["rel"] == "next"]
    if not n or not j["features"]: break
    body = n[0]["body"]
print("karo", len(K))
P = []
for p in sorted((KOK / "hf/data").glob("*.parquet")):
    d = pq.ParquetFile(p).read(columns=["agac_id", "lon", "lat", "tac_cap_m", "worldcover", "goruntu_tarihi"]).to_pandas(); d["il"] = int(p.stem); d["yil"] = pd.to_datetime(d.goruntu_tarihi).dt.year.clip(2018, 2020).astype("u2"); P.append(d.drop(columns="goruntu_tarihi"))
P = pd.concat(P, ignore_index=True); XY = {e: Transformer.from_crs(4326, e, always_xy=True).transform(P.lon.values, P.lat.values) for e in {v[0] for v in K.values()}}
karo = np.full(len(P), -1, "i2"); ad = sorted(K); IC = {}
for i, q in enumerate(ad):
    e, x0, y0 = K[q]; x, y = XY[e]; IC[i] = np.flatnonzero((x >= x0 + 100) & (x < x0 + 109700) & (y <= y0 - 100) & (y > y0 - 109700))
sira = []; kal = np.ones(len(P), bool)
while kal.any() and IC:
    i = max(IC, key=lambda i: kal[IC[i]].sum()); s = IC[i][kal[IC[i]]]
    if not len(s): break
    karo[s] = i; kal[s] = False; sira.append(i); del IC[i]
P["karo"] = karo; print("karosuz nokta", int(kal.sum()), "secilen karo", len(sira)); r = np.full(len(P), -1); c = r.copy()
for i in sira:
    e, x0, y0 = K[ad[i]]; s = karo == i; c[s] = (XY[e][0][s] - x0) // 10; r[s] = (y0 - XY[e][1][s]) // 10
P["r"], P["c"] = r.astype("i2"), c.astype("i2"); g = P[P.karo >= 0].groupby(["karo", P.r // 1024, P.c // 1024]).size()
B = [[ad[k], int(a), int(b), int(n)] for (k, a, b), n in g.items()]; print("blok", len(B), "noktalarin %99.5'i:", int((np.cumsum(sorted([b[3] for b in B])[::-1]) < .995 * len(P)).sum()))
json.dump(dict(karo={ad[i]: K[ad[i]] for i in sira}, sira=[ad[i] for i in sira], ad=ad, blok=B), open(TR / "plan.json", "w")); P.to_parquet(TR / "nokta.parquet", index=False)
