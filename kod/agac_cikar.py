"""Meta/WRI 1 m kanopi yuksekligi haritasindan (CHM, CC BY 4.0) kentsel alandaki agac tepelerini cikarir.
Yontem atlasla (turkiye-3b-atlas/kod/tr_il.py st_agac) AYNI: CHM + 0,4 m titresim -> Gauss (sigma 1 px) ->
7x7 yerel en buyuk -> tepe >= 3 m. Tac yaricapi: en yakin komsu tepeye uzakligin yarisi, en cok 8 piksel ve 0,4*boy+1 m.
Bu bir CHM cikarimidir: tek tek agac olcumu degildir.
Okuma: chm_plan.json'daki satir araliklari; ham CHM diske YAZILMAZ, yalniz noktalar (veri/parca/<il>/<kare>_<satir>.parquet).
Kullanim: python agac_cikar.py il [il ...]   (yeniden baslatilabilir: biten parcalar atlanir)"""
import json, math, sys, time

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.windows import Window
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from ortak import *
from atlas_suz import maskede

GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
                CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="3", GDAL_CACHEMAX=64)
CH, OV, SUT = 500, 24, 4096
Tm = Transformer.from_crs(3857, 4326, always_xy=True)


def ara(arr, tr_, ln, lt):
    cc = ((ln - tr_.c) / tr_.a).astype(int); rr = ((lt - tr_.f) / tr_.e).astype(int)
    return arr[np.clip(rr, 0, arr.shape[0] - 1), np.clip(cc, 0, arr.shape[1] - 1)]


def tepeler(blk, r_ofs, gm):
    """blk: uint8 CHM (satir x sutun). Dondurur: satir, sutun (blk icinde), boy, yaricap"""
    f = blk.astype("float32")
    f += np.random.default_rng(r_ofs).random(f.shape, dtype=np.float32) * 0.4
    sm = ndi.gaussian_filter(f, 1.0); mx = ndi.maximum_filter(sm, size=7)
    pr, pc = np.nonzero((sm == mx) & (sm >= 3.0))
    if not len(pr): return pr, pc, None, None
    nn, _ = cKDTree(np.c_[pr, pc]).query(np.c_[pr, pc], k=2) if len(pr) > 1 else (np.array([[0, 99.0]]), None)
    hp = blk[pr, pc].astype("float32")
    rad = np.minimum(np.minimum(nn[:, 1] * gm * 0.5, 8 * gm), 0.4 * hp + 1.0)
    return pr, pc, hp, rad




def il(kod, plan):
    with rasterio.open(maske_yolu(kod)) as d: M = d.read(1).astype(bool); mtr = d.transform
    zd = rasterio.open(ATLAS / "cikti" / "zemin" / f"il={kod}" / "yukseklik.tif"); Z = zd.read(1)
    wd = rasterio.open(WC / f"il={kod}" / "worldcover_30m.tif"); W = wd.read(1)
    od = PARCA / kod; od.mkdir(exist_ok=True)
    t0 = time.time(); bayt = 0
    with rasterio.Env(**GDAL_ENV):
        for q, p in plan.items():
            d = rasterio.open(CHM_URL % q); t2 = d.transform; res = t2.a
            ca, cb = p["sutun"]
            for a, b in p["satir"]:
                for r0 in range(a, b, CH):
                    pf = od / f"{q}_{r0:06d}.parquet"
                    if pf.exists(): continue
                    r1 = min(r0 + CH, b); a0 = max(r0 - OV, 0); a1 = min(r1 + OV, d.height)
                    for den in range(5):  # ag hatasinda yeniden dene
                        try:
                            blk = d.read(1, window=Window(ca, a0, cb - ca, a1 - a0)); break
                        except rasterio.errors.RasterioIOError:
                            if den == 4: raise
                            time.sleep(20 * (den + 1)); d = rasterio.open(CHM_URL % q)
                    bayt += (a1 - a0) * 6000
                    latc = Tm.transform(t2.c + (ca + cb) / 2 * res, t2.f - (a0 + a1) / 2 * res)[1]
                    gm = res * math.cos(math.radians(latc))
                    parca = []
                    for c0 in range(0, blk.shape[1], SUT):
                        s0 = max(c0 - OV, 0); s1 = min(c0 + SUT + OV, blk.shape[1])
                        alt = blk[:, s0:s1]
                        if alt.max() < 3: continue
                        # dilimin kentsel maskeye degip degmedigi (kaba kutu)
                        xa = t2.c + (ca + s0) * res; xb = t2.c + (ca + s1) * res
                        ya = t2.f - a1 * res; yb = t2.f - a0 * res
                        (lo0, lo1), (la0, la1) = Tm.transform([xa, xb], [ya, yb])
                        gr = np.linspace(lo0, lo1, 12); gl = np.linspace(la0, la1, 4)
                        GX, GY = np.meshgrid(gr, gl)
                        if not maskede(M, mtr, GX.ravel(), GY.ravel()).any():
                            # kutu koselerinde maske yoksa bile ince seritler kacmasin: maske hucre kutusu kesisimi
                            r_lo = int((la1 - mtr.f) / mtr.e); r_hi = int((la0 - mtr.f) / mtr.e) + 1
                            c_lo = int((lo0 - mtr.c) / mtr.a); c_hi = int((lo1 - mtr.c) / mtr.a) + 1
                            sub = M[max(r_lo, 0):max(r_hi, 0), max(c_lo, 0):max(c_hi, 0)]
                            if not sub.any(): continue
                        pr, pc, hp, rad = tepeler(alt, r0 * 7 + c0, gm)
                        if hp is None: continue
                        keep = (pr + a0 >= r0) & (pr + a0 < r1) & (pc + s0 >= c0) & (pc + s0 < c0 + SUT)
                        pr, pc, hp, rad = pr[keep], pc[keep], hp[keep], rad[keep]
                        x = t2.c + (ca + s0 + pc + 0.5) * res; y = t2.f - (a0 + pr + 0.5) * res
                        lon, lat = (np.asarray(v) for v in Tm.transform(x, y))
                        k = maskede(M, mtr, lon, lat)
                        if not k.any(): continue
                        lon, lat, hp, rad = lon[k], lat[k], hp[k], rad[k]
                        parca.append(pd.DataFrame({"lon": lon, "lat": lat, "boy_m": hp, "tac_yaricap_m": rad.round(1).astype("float32"),
                                                   "rakim_m": ara(Z, zd.transform, lon, lat).round(0).astype("float32"),
                                                   "wc": ara(W, wd.transform, lon, lat).astype("uint8")}))
                    df = pd.concat(parca, ignore_index=True) if parca else pd.DataFrame()
                    tmp = pf.with_suffix(".tmp"); df.to_parquet(tmp); os.replace(tmp, pf)
            el = time.time() - t0
            print(f"[{kod}] kare {q} tamam, {el:.0f} s, ~{bayt/1e9:.2f} GB", flush=True)
    parts = [pd.read_parquet(f) for f in sorted(od.glob("*.parquet")) if f.stat().st_size > 1500]
    T = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    T = T.drop_duplicates(["lon", "lat"]) if len(T) else T
    hn = VERI / "ham_nokta"; hn.mkdir(exist_ok=True)
    tmp = hn / f"il={kod}.parquet.tmp"; T.to_parquet(tmp, compression="zstd"); os.replace(tmp, hn / f"il={kod}.parquet")
    print(f"[{kod}] {len(T)} agac, {time.time()-t0:.0f} s", flush=True)


if __name__ == "__main__":
    P = json.loads((VERI / ("chm_plan_merkez.json" if KAPSAM == "merkez" else "chm_plan.json")).read_text())
    for k in sys.argv[1:]: il(k, P[k])
