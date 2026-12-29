"""Dogruluk sinamasi: OSM natural=tree dugumleri (kentsel maske icinde) ile CHM'den cikarilan noktalar.
- Eslesme: OSM agacinin R m icinde (3 ve 5 m) bir CHM noktasi var mi. Sans tabani: ayni OSM noktalari rastgele yone 40-80 m
  kaydirilip (yine kentsel maskede) ayni olcum. OSM eksik oldugu icin kesinlik (yanlis nokta orani) olculemez.
- Boy: 5 m icinde en yakin CHM noktasi ile OSM height (1-40 m) farki.
- Bina: CHM noktalarinin bina tabani (Microsoft ML + OSM) icine dusme payi. Eslesme ve boy YALNIZ yayimlanan (bina disi) noktalarla olculur.
Cikti: veri/sinama.json. Kullanim: python sina.py [il ...]"""
import gc, json, sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

from ortak import *
from atlas_suz import maskede

BINA = ATLAS / "cikti" / "bina"


def m_xy(lon, lat, lat0):
    return np.c_[lon * 111320 * np.cos(np.radians(lat0)), lat * 110574]


def bina_ici(kod, T):
    """Bina tabani icine dusen noktalar (onbellek: ham_nokta/il=XX.bina.parquet)."""
    cik = VERI / "ham_nokta" / f"il={kod}.bina.parquet"; bf = BINA / f"il={kod}" / "bina.parquet"
    if cik.exists():
        s = pd.read_parquet(cik).bina_ici.values
        if len(s) == len(T): return s
    ic = np.zeros(len(T), bool)
    if not bf.exists() or not len(T): return ic
    B = gpd.read_parquet(bf, columns=["geometry"]).cx[T.lon.min():T.lon.max(), T.lat.min():T.lat.max()]
    ag = shapely.STRtree(B.geometry.values); pts = shapely.points(T.lon.values, T.lat.values)
    for s in range(0, len(T), 500_000):
        ic[s + np.unique(ag.query(pts[s:s + 500_000], predicate="within")[0])] = True
    pd.Series(ic).to_frame("bina_ici").to_parquet(cik); del B, ag, pts; gc.collect()
    return ic


def il(kod, nokta_f):
    T = pd.read_parquet(nokta_f); ic_b = bina_ici(kod, T); pay = round(float(ic_b.mean()), 3) if len(T) else None
    T = T[~ic_b].reset_index(drop=True)
    mf = maske_yolu(kod)  # kapsamla ayni maske
    with rasterio.open(mf) as d: m = d.read(1).astype(bool); tr = d.transform
    O = pd.read_parquet(VERI / "osm_agac.parquet"); O = O[O.il == kod]
    O = O[maskede(m, tr, O.lon.values, O.lat.values)].reset_index(drop=True)
    lat0 = float(T.lat.mean()) if len(T) else 39.0
    tree = cKDTree(m_xy(T.lon.values, T.lat.values, lat0))
    sonuc = {"il": kod, "nokta": int(len(T)), "osm_agac": int(len(O)), "bina_ici_pay": pay}
    if len(O):
        P = m_xy(O.lon.values, O.lat.values, lat0)
        d, i = tree.query(P, distance_upper_bound=10.0)
        sonuc["eslesme_10m"] = round(float((d <= 10).mean()), 3)
        sonuc["eslesme_3m"] = round(float((d <= 3).mean()), 3); sonuc["eslesme_5m"] = round(float((d <= 5).mean()), 3)
        rng = np.random.default_rng(int(kod) if kod.isdigit() else 0)
        acilar = rng.uniform(0, 2 * np.pi, len(O)); r = rng.uniform(40, 80, len(O))
        Q = P + np.c_[np.cos(acilar) * r, np.sin(acilar) * r]
        qlon = Q[:, 0] / (111320 * np.cos(np.radians(lat0))); qlat = Q[:, 1] / 110574
        ic = maskede(m, tr, qlon, qlat)
        dq, _ = tree.query(Q[ic], distance_upper_bound=10.0)
        sonuc["sans_10m"] = round(float((dq <= 10).mean()), 3) if ic.any() else None
        sonuc["sans_3m"] = round(float((dq <= 3).mean()), 3) if ic.any() else None
        sonuc["sans_5m"] = round(float((dq <= 5).mean()), 3) if ic.any() else None
        h = O.height.values; ok = (d <= 5) & np.isfinite(h) & (h >= 1) & (h <= 40)
        if ok.sum():
            ch = T.boy_m.values[i[ok]].astype(float); fark = ch - h[ok]
            sonuc["boy_n"] = int(ok.sum()); sonuc["boy_mae_m"] = round(float(np.abs(fark).mean()), 2)
            sonuc["boy_ortanca_fark_m"] = round(float(np.median(fark)), 2)
            sonuc["boy_spearman"] = round(float(spearmanr(ch, h[ok]).statistic), 2) if ok.sum() >= 5 else None
            sonuc["_ciftler"] = np.c_[ch, h[ok]].round(1).tolist()
        sonuc["mesafe_ortanca_m"] = round(float(np.median(tree.query(P)[0])), 1)
        sonuc["osm_height_var"] = int((np.isfinite(h) & (h >= 1) & (h <= 40)).sum())
    return sonuc


if __name__ == "__main__":
    out = VERI / "sinama.json"
    S = json.loads(out.read_text()) if out.exists() else {}
    kodlar = sys.argv[1:] or sorted(p.stem.split("=")[1].split(".")[0] for p in (VERI / "ham_nokta").glob("il=*.parquet") if ".bina" not in p.name)
    for k in kodlar:
        S[k] = il(k, VERI / "ham_nokta" / f"il={k}.parquet")
        print({a: b for a, b in S[k].items() if a != "_ciftler"}, flush=True)
        out.write_text(json.dumps(S, ensure_ascii=False))
