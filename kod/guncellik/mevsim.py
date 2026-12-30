"""Turkiye geneli: 2019 mayis-ekim NDVI. python mevsim.py kayip|yesil|tarla N"""
import sys, time, warnings, requests, cikar as C, pandas as pd, numpy as np
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
from ortak import *
warnings.simplefilter("ignore")
g, n = sys.argv[1], int(sys.argv[2]); D = {"kayip": "muhtemelen kayip", "yesil": "hala yesil", "tarla": "tarla"}[g]; L = []
for i in range(1, 82):
    b = pd.read_parquet(C.CT / f"nokta_{i:02d}.parquet", columns=["durum", "ham"]); m = (b.durum == D).values & ((b.ham == "muhtemelen kayip").values if g == "tarla" else True); a = pd.read_parquet(C.TR / "nokta.parquet", filters=[("il", "==", i)], columns=["lon", "lat"]).reset_index(drop=True)[m]; L.append(a.assign(il=i))
S = pd.concat(L).sample(n, random_state=11).reset_index(drop=True)
def ara(p, ay):
    for t in range(5):
        try:
            r = requests.post("https://earth-search.aws.element84.com/v1/search", json=dict(collections=["sentinel-2-c1-l2a"], intersects=dict(type="Point", coordinates=[p.lon, p.lat]), datetime=f"2019-{ay:02d}-01T00:00:00Z/2019-{ay:02d}-28T23:59:59Z", limit=30), timeout=60).json()["features"]; break
        except Exception: time.sleep(2 * t + 1)
    return sorted(r, key=lambda f: f["properties"]["eo:cloud_cover"])[:3]
def oku(f, b, lon, lat):
    s = f["assets"][b]
    for t in range(5):
        try:
            with rasterio.open(s["href"]) as o:
                x, y = Transformer.from_crs(4326, o.crs, always_xy=True).transform(lon, lat); r, c = o.index(x, y); k = 0 if b == "scl" else 1
                v = o.read(1, window=((r - k, r + k + 1), (c - k, c + k + 1)), boundless=True, fill_value=0).astype("f4")
            if b == "scl": return v[0, 0]
            m = s["raster:bands"][0]; v[v == 0] = np.nan; return v * m["scale"] + m.get("offset", 0)
        except Exception: time.sleep(2 * t + 1)
    return np.nan
def deger(a):
    p, ay = a
    for f in ara(p, ay):
        if oku(f, "scl", p.lon, p.lat) in (4, 5, 6, 7):
            r, i = oku(f, "red", p.lon, p.lat), oku(f, "nir", p.lon, p.lat); return float(np.nanmedian((i - r) / (i + r)))
    return np.nan
AY = [5, 6, 7, 8, 9, 10]
with ThreadPoolExecutor(16) as X: v = np.array(list(X.map(deger, [(p, a) for p in S.itertuples() for a in AY]))).reshape(-1, len(AY))
for j, a in enumerate(AY): S[f"a{a}"] = v[:, j]
S["enaz"] = S[["a5", "a6", "a9", "a10"]].min(axis=1); S.to_csv(CIKTI / f"tr/mevsim_tr_{g}.csv", index=False); ok = S.enaz.notna(); print(g, "n", int(ok.sum()), "yil boyu yesil degil %", round(100 * float((S.enaz[ok] < .30).mean()), 1), "ortanca", S[[f"a{a}" for a in AY]].median().round(2).tolist())
