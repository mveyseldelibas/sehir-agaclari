"""Yayindaki v1 ile yeni v2 noktalari (ikisi de bina suzgecinden gecmis) ayni OSM agaclariyla. Cikti: veri/kiyas/<il>.json
net = eslesme - sans (OSM agaclari rastgele yone 40-80 m kaydirilir, 10 tekrar). Aralik: 250 m kume onyuklemesi."""
import json, sys
from ortak import *
import numpy as np, pandas as pd, rasterio
from scipy.spatial import cKDTree
from atlas_suz import maskede
V1 = KOK.parent / "veri" / "ham_nokta"; V2 = VERI / "ham_nokta"; CIK = VERI / "kiyas"; CIK.mkdir(exist_ok=True)
OSM = pd.read_parquet(VERI / "osm_agac.parquet")

def yukle(d, k):
    T = pd.read_parquet(d / f"il={k}.parquet", columns=["lon", "lat", "boy_m"]); b = pd.read_parquet(d / f"il={k}.bina.parquet").bina_ici.values
    assert len(T) == len(b), (d, k); return T[~b].reset_index(drop=True), float(b.mean())

def il(k):
    with rasterio.open(maske_yolu(k)) as d: M = d.read(1).astype(bool); t = d.transform
    O = OSM[OSM.il == k]; O = O[maskede(M, t, O.lon.values, O.lat.values)].reset_index(drop=True)
    s = {"il": k, "osm": len(O)}; rng = np.random.default_rng(int(k)); iz = {}
    if len(O):
        l0 = float(O.lat.mean()); xy = lambda D: np.c_[D.lon.values * 111194.9 * np.cos(np.radians(l0)), D.lat.values * 111194.9]
        p = xy(O); kay = [np.c_[np.cos(a) * r, np.sin(a) * r] for a, r in ((rng.uniform(0, 2 * np.pi, len(p)), rng.uniform(40, 80, len(p))) for _ in range(10))]
        kume = np.unique((p // 250).astype(int), axis=0, return_inverse=True)[1].ravel(); s["kume"] = int(kume.max() + 1)
    for ad, d in (("v1", V1), ("v2", V2)):
        T, b = yukle(d, k); r = {"nokta": len(T), "bina_ici": round(b, 3), "boy_ortanca": float(T.boy_m.median())}
        if len(O):
            tr = cKDTree(xy(T)); u, i = tr.query(p); q = [tr.query(p + z)[0] for z in kay]
            for m in (3, 5, 10): r[f"e{m}"] = round(float((u <= m).mean()), 4); r[f"s{m}"] = round(float(np.mean([(z <= m).mean() for z in q])), 4)
            iz[ad] = (u <= 5) - np.mean([z <= 5 for z in q], axis=0)
            h = O.height.values; ok = (u <= 5) & (h >= 1) & (h <= 40); iz[ad + "b"] = (ok, np.abs(T.boy_m.values[i] - h))
        s[ad] = r
    if len(O):
        f = iz["v2"] - iz["v1"]; n = s["kume"]; a = np.bincount(kume, f, n); c = np.bincount(kume, minlength=n)
        w = rng.integers(0, n, (2000, n)); s["net_fark"] = round(float(f.mean()), 4)
        s["net_aralik"] = [round(float(x), 4) for x in np.percentile(a[w].sum(1) / c[w].sum(1), [2.5, 97.5])]
        o = iz["v1b"][0] & iz["v2b"][0]
        if o.any(): s["boy_ortak"] = {"n": int(o.sum()), "v1": round(float(iz["v1b"][1][o].mean()), 2), "v2": round(float(iz["v2b"][1][o].mean()), 2)}
    (CIK / f"{k}.json").write_text(json.dumps(s)); return s

if __name__ == "__main__":
    for k in sys.argv[1:]: print(json.dumps(il(k)), flush=True)
