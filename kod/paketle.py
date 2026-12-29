"""ham_nokta -> yayin dosyalari.
- veri/agac/il=XX.parquet : agac_id, lon, lat, boy_m, tac_cap_m, rakim_m, worldcover, il_kod, kapsam
  Bina tabani (Microsoft ML + OSM) icine dusen tepeler cikarilir (cati ya da cati ustune sarkan tac: govde konumu olamaz).
- web/veri/il/XX.bin : N*float32 lon, N*float32 lat, N*uint8 boy, N*uint8 tac_cap*10  (haritada hizli cizim)
- web/veri/iller.json, veri/ozet.json
Kullanim: python paketle.py [il ...]"""
import gc, json, sys

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from ortak import *
from ortak import kapsam as kapsam_bul

HAM = VERI / "ham_nokta"
WEB = KOK / "web" / "veri"; (WEB / "il").mkdir(parents=True, exist_ok=True)
BINA = ATLAS / "cikti" / "bina"


def bina_ici(T, kod):
    bf = HAM / f"il={kod}.bina.parquet"
    if bf.exists():
        s = pd.read_parquet(bf).bina_ici.values
        if len(s) == len(T): return s
    B = gpd.read_parquet(BINA / f"il={kod}" / "bina.parquet", columns=["geometry"])
    B = B.cx[T.lon.min():T.lon.max(), T.lat.min():T.lat.max()]
    ag = shapely.STRtree(B.geometry.values); pts = shapely.points(T.lon.values, T.lat.values)
    ic = np.zeros(len(T), bool)
    for s in range(0, len(T), 500_000):
        ic[s + np.unique(ag.query(pts[s:s + 500_000], predicate="within")[0])] = True
    pd.Series(ic).to_frame("bina_ici").to_parquet(bf); del B, ag, pts; gc.collect()
    return ic


def goruntu_tarihi(lon, lat):
    """CHMv2 kaynak goruntusunun cekim tarihi (goruntu_tarihi.py ciktisi, ~8 m). Bilinmiyorsa NaT."""
    n = 1024; x = ((lon + 180) / 360 * n).astype(int); y = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n).astype(int)
    g = np.zeros(len(lon), "int64")
    for tx, ty in np.unique(np.c_[x, y], axis=0):
        s = (x == tx) & (y == ty); q = "".join(str((tx >> i & 1) + 2 * (ty >> i & 1)) for i in range(9, -1, -1)); f = VERI / "tarih" / f"{q}.npz"
        if not f.exists(): raise FileNotFoundError(f)
        a = np.load(f)["a"]; N = len(a); la = lambda v: np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * v / n))))
        b, k = tx / n * 360 - 180, la(ty); r = ((k - lat[s]) / (k - la(ty + 1)) * N).astype(int); c = ((lon[s] - b) / (360 / n) * N).astype(int)
        g[s] = a[np.clip(r, 0, N - 1), np.clip(c, 0, N - 1)]
    return pd.Series(pd.to_datetime("2000-01-01") + pd.to_timedelta(g, unit="D")).where(g > 0)


def il(kod, ad):
    T = pd.read_parquet(HAM / f"il={kod}.parquet")
    n0 = len(T)
    ic = bina_ici(T, kod); T = T[~ic].copy()
    kapsam = kapsam_bul(kod)
    T = T.sort_values(["lat", "lon"]).reset_index(drop=True)
    out = pd.DataFrame({
        "agac_id": [f"{kod}-{i:07d}" for i in range(len(T))],
        "lon": T.lon.round(6).values, "lat": T.lat.round(6).values,
        "boy_m": T.boy_m.round(0).astype("uint8").values,
        "tac_cap_m": (2 * T.tac_yaricap_m).round(1).astype("float32").values,
        "rakim_m": T.rakim_m.astype("float32").values,
        "worldcover": T.wc.astype("uint8").values,
        "il_kod": kod, "kapsam": kapsam})
    trh = goruntu_tarihi(out.lon.values, out.lat.values); out["goruntu_tarihi"] = trh.dt.date
    yil = trh.dt.year.dropna().astype(int)
    tmp = AGAC / f"il={kod}.parquet.tmp"; out.to_parquet(tmp, compression="zstd", index=False); os.replace(tmp, AGAC / f"il={kod}.parquet")
    b = (out.lon.values.astype("<f4").tobytes() + out.lat.values.astype("<f4").tobytes() + out.boy_m.values.astype("u1").tobytes()
         + np.clip(out.tac_cap_m.values * 10, 0, 255).astype("u1").tobytes())
    (WEB / "il" / f"{kod}.bin").write_bytes(b)
    with open(MASKE / "ozet.json") as f: km2 = json.load(f)[kod]["kent_km2"]
    import rasterio
    with rasterio.open(MASKE / f"il={kod}_merkez.tif") as d:
        mm = d.read(1); r, c = np.nonzero(mm); lon_m, lat_m = d.transform * (c.mean() + 0.5, r.mean() + 0.5)
        if kapsam == "merkez":  # merkez kapsaminda alan merkez maskesinden
            hk = abs(d.transform.a) * 111.32 * np.cos(np.radians(lat_m)) * abs(d.transform.e) * 110.57
            km2 = round(float(mm.sum() * hk), 1)
    return {"kod": kod, "ad": ad, "n": int(len(out)), "bina_ici_cikan": int(n0 - len(out)), "kapsam": kapsam, "kent_km2": km2,
            "merkez": [round(float(lon_m), 4), round(float(lat_m), 4)], "bbox": [round(float(out.lon.min()), 4), round(float(out.lat.min()), 4), round(float(out.lon.max()), 4), round(float(out.lat.max()), 4)],
            "boy_ortanca": float(np.median(out.boy_m)), "boy_p90": float(np.percentile(out.boy_m, 90)),
            "tac_ortanca": round(float(np.median(out.tac_cap_m)), 1),
            "goruntu_yil": {str(y): round(float(p), 4) for y, p in yil.value_counts(normalize=True).sort_index().items()}, "goruntu_yok": round(float(trh.isna().mean()), 4)}


if __name__ == "__main__":
    iller = gpd.read_parquet(ILLER)[["kod", "ad"]]; AD = dict(zip(iller.kod, iller.ad))
    oz_f = VERI / "ozet.json"; OZ = json.loads(oz_f.read_text(encoding="utf-8")) if oz_f.exists() else {}
    kodlar = sys.argv[1:] or sorted(p.name[3:5] for p in HAM.glob("il=*.parquet") if ".bina" not in p.name)
    for k in kodlar:
        OZ[k] = il(k, AD[k]); print(OZ[k], flush=True)
    OZ = dict(sorted(OZ.items()))
    oz_f.write_text(json.dumps(OZ, ensure_ascii=False, indent=1), encoding="utf-8")
    S = json.loads((VERI / "sinama.json").read_text()) if (VERI / "sinama.json").exists() else {}
    web = [{**{a: v[a] for a in ("kod", "ad", "n", "kapsam", "merkez", "bbox", "boy_ortanca", "tac_ortanca", "goruntu_yil")},
            "sinama": {a: b for a, b in S.get(k, {}).items() if a in ("osm_agac", "eslesme_5m", "sans_5m", "eslesme_10m", "sans_10m")}}
           for k, v in OZ.items()]
    (WEB / "iller.json").write_text(json.dumps(web, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("toplam agac", sum(v["n"] for v in OZ.values()), "il", len(OZ))
