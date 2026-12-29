"""Meta/WRI kanopi yuksekligi haritasi v2'den (CHMv2, CC BY 4.0) kentsel alandaki agac tepelerini cikarir.
Tepe bulma agac_cikar.py ile AYNI: CHM + 0,4 m titresim -> Gauss (sigma 1 px) -> 7x7 yerel en buyuk -> tepe >= 3 m.
Fark: v2 karolari z10 ve 512 piksel bloklu, bu yuzden yalniz maskeye degen pencereler okunur; titresim piksel konumundan
turetilir (pencere sinirinda ayni piksel ayni titresimi alir). Bu bir CHM cikarimidir, tek tek agac olcumu degildir.
Kullanim: python agac_cikar_v2.py il [il ...]   (biten kareler atlanir)"""
import math, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

from ortak import *
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
                GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="3", GDAL_HTTP_TIMEOUT="60", GDAL_CACHEMAX=96)
Rm, B, PAY, IS = 6378137.0, 2048, 24, int(os.environ.get("SA_IS", "4"))
W10 = 2 * math.pi * Rm / 1024
X = lambda lo: np.radians(lo) * Rm
Y = lambda la: np.log(np.tan(np.pi / 4 + np.radians(la) / 2)) * Rm
LO = lambda x: np.degrees(x / Rm)
LA = lambda y: np.degrees(2 * np.arctan(np.exp(y / Rm)) - np.pi / 2)
qk = lambda x, y: "".join(str((x >> i & 1) + 2 * (y >> i & 1)) for i in range(9, -1, -1))


def karo_var(q):
    """Karo depoda yoksa (acik deniz) False; ag hatasi sessizce atlanmaz."""
    for den in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request((CHM2_URL % q).replace("/vsicurl/", ""), method="HEAD"), timeout=30): return True
        except urllib.error.HTTPError as e:
            if e.code in (403, 404): return False
        except OSError: pass
        time.sleep(5 * (den + 1))
    raise RuntimeError(f"karo denetlenemedi: {q}")


def titresim(r0, c0, sekil):
    r = np.arange(r0, r0 + sekil[0], dtype=np.uint32)[:, None]; c = np.arange(c0, c0 + sekil[1], dtype=np.uint32)[None, :]
    h = r * np.uint32(73856093) ^ c * np.uint32(19349663)
    h ^= h >> np.uint32(15); h *= np.uint32(0x2C1B3C6D); h ^= h >> np.uint32(12); h *= np.uint32(0x297A2D39); h ^= h >> np.uint32(15)
    return (h >> np.uint32(8)).astype("float32") * np.float32(0.4 / 2**24)


def tepeler(blk, r0, c0, gm):
    f = blk.astype("float32"); f += titresim(r0, c0, f.shape)
    sm = ndi.gaussian_filter(f, 1.0); mx = ndi.maximum_filter(sm, size=7)
    pr, pc = np.nonzero((sm == mx) & (sm >= 3.0))
    if not len(pr): return pr, pc, None, None
    nn = cKDTree(np.c_[pr, pc]).query(np.c_[pr, pc], k=2)[0][:, 1] if len(pr) > 1 else np.array([99.0])
    hp = blk[pr, pc].astype("float32")
    return pr, pc, hp, np.minimum(np.minimum(nn * gm * 0.5, 8 * gm), 0.4 * hp + 1.0)


def ara(arr, t, ln, lt):
    cc = ((ln - t.c) / t.a).astype(int); rr = ((lt - t.f) / t.e).astype(int)
    return arr[np.clip(rr, 0, arr.shape[0] - 1), np.clip(cc, 0, arr.shape[1] - 1)]


def il(kod):
    with rasterio.open(maske_yolu(kod)) as d: M = d.read(1).astype(bool); t = d.transform
    with rasterio.open(ATLAS / "cikti" / "zemin" / f"il={kod}" / "yukseklik.tif") as d: Z = d.read(1); zt = d.transform
    with rasterio.open(WC / f"il={kod}" / "worldcover_30m.tif") as d: WCv = d.read(1); wt = d.transform
    od = PARCA / kod; od.mkdir(exist_ok=True); t0 = time.time()

    def ic(lo, la):
        c = np.floor((lo - t.c) / t.a).astype(int); r = np.floor((la - t.f) / t.e).astype(int)
        g = (r >= 0) & (c >= 0) & (r < M.shape[0]) & (c < M.shape[1]); o = np.zeros(len(lo), bool); o[g] = M[r[g], c[g]]; return o

    def degiyor(x0, y0, x1, y1):  # 3857 kutusu maskeye degiyor mu
        ra, rb = int(math.floor((LA(y1) - t.f) / t.e)), int(math.floor((LA(y0) - t.f) / t.e)) + 1
        ca, cb = int(math.floor((LO(x0) - t.c) / t.a)), int(math.floor((LO(x1) - t.c) / t.a)) + 1
        return rb > 0 and cb > 0 and bool(M[max(ra, 0):rb, max(ca, 0):cb].any())

    r, c = np.nonzero(M)
    x0, x1 = X(t.c + c.min() * t.a), X(t.c + (c.max() + 1) * t.a); y1, y0 = Y(t.f + r.min() * t.e), Y(t.f + (r.max() + 1) * t.e)
    yari = math.pi * Rm; say = 0
    for ty in range(int((yari - y1) // W10), int((yari - y0) // W10) + 1):
        for tx in range(int((x0 + yari) // W10), int((x1 + yari) // W10) + 1):
            kx, ky = tx * W10 - yari, yari - ty * W10
            if not degiyor(kx, ky - W10, kx + W10, ky): continue
            q = qk(tx, ty); pf = od / f"{q}.parquet"
            if pf.exists(): continue
            if not karo_var(q): print(f"[{kod}] karo yok: {q}", flush=True); continue
            yerel = threading.local()

            def ac(yeni=False):
                if yeni or not hasattr(yerel, "d"): yerel.d = rasterio.open(CHM2_URL % q)
                return yerel.d

            def pencere(rc):
                r0, c0 = rc
                with rasterio.Env(**GDAL_ENV):
                    for den in range(6):
                        try:
                            d = ac(den > 0); T = d.transform; s0, s1 = max(r0 - PAY, 0), min(r0 + B + PAY, d.height); q0, q1 = max(c0 - PAY, 0), min(c0 + B + PAY, d.width)
                            blk = d.read(1, window=Window(q0, s0, q1 - q0, s1 - s0)); break
                        except rasterio.errors.RasterioIOError:
                            if den == 5: raise
                            time.sleep(10 * (den + 1))
                gm = T.a * math.cos(math.radians(LA(T.f - (r0 + B / 2) * T.a)))
                pr, pc, hp, rad = tepeler(blk, s0, q0, gm)
                if hp is None: return None
                R, C = pr + s0, pc + q0; k = (R >= r0) & (R < r0 + B) & (C >= c0) & (C < c0 + B)
                lo, la = LO(T.c + (C[k] + 0.5) * T.a), LA(T.f - (R[k] + 0.5) * T.a); m = ic(lo, la)
                if not m.any(): return None
                lo, la = lo[m], la[m]
                return pd.DataFrame({"lon": lo, "lat": la, "boy_m": hp[k][m], "tac_yaricap_m": rad[k][m].round(1).astype("float32"),
                                     "rakim_m": ara(Z, zt, lo, la).round(0).astype("float32"), "wc": ara(WCv, wt, lo, la).astype("uint8")})

            res = W10 / 32768
            isler = [(a, b) for a in range(0, 32768, B) for b in range(0, 32768, B)
                     if degiyor(kx + b * res, ky - (a + B) * res, kx + (b + B) * res, ky - a * res)]
            with ThreadPoolExecutor(IS) as h: P = [p for p in h.map(pencere, isler) if p is not None]
            df = pd.concat(P, ignore_index=True) if P else pd.DataFrame()
            tmp = pf.with_suffix(".tmp"); df.to_parquet(tmp); os.replace(tmp, pf); say += len(isler)
    parts = [x for x in (pd.read_parquet(f) for f in sorted(od.glob("*.parquet"))) if len(x)]
    T = pd.concat(parts, ignore_index=True).drop_duplicates(["lon", "lat"])
    hn = VERI / "ham_nokta"; hn.mkdir(exist_ok=True)
    tmp = hn / f"il={kod}.parquet.tmp"; T.to_parquet(tmp, compression="zstd"); os.replace(tmp, hn / f"il={kod}.parquet")
    print(f"{time.strftime('%H:%M:%S')} [{kod}] {len(T)} agac, {say} pencere, {time.time()-t0:.0f} s", flush=True)


if __name__ == "__main__":
    for k in sys.argv[1:]: il(k)
