"""Blok basina yaz ortanca NDVI -> veri/tr/blok3/KARO_r_c.npz (biten atlanir). python indir.py [il kodlari]"""
import sys, time, json, threading, warnings
from ortak import *
os.environ.update(CPL_VSIL_CURL_CACHE_SIZE="200000000", GDAL_INGESTED_BYTES_AT_OPEN="40000", GDAL_HTTP_MULTIPLEX="NO")
import requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from rasterio.windows import Window
from rasterio.warp import reproject, Resampling, transform_bounds
warnings.simplefilter("ignore"); TR = VERI / "tr"; J = json.load(open(TR / "plan.json")); YIL = [2018, 2019, 2020, 2021, 2025, 2026]; ADAY, SEC = int(os.environ.get("SA_ADAY", "14")), int(os.environ.get("SA_SEC", "8")); MOD = os.environ.get("SA_MOD", "yaz"); KL = TR / os.environ.get("SA_KLASOR", "blok3"); KL.mkdir(exist_ok=True); GUN = json.load(open(os.environ["SA_GUN"])) if MOD == "gun" else None
P = pd.read_parquet(TR / "nokta.parquet", columns=["il", "karo", "r", "c"]); t0 = time.time()
B = [tuple(b) for b in J["blok"]]
if sys.argv[1:]:
    s = P.il.isin([int(a) for a in sys.argv[1:]]); g = P[s].groupby(["karo", P.r[s] // 1024, P.c[s] // 1024]).size(); iste = {(J["ad"][k], a, b) for k, a, b in g.index}; B = [b for b in B if b[:3] in iste]
yol = lambda b: KL / f"{b[0][5:]}_{b[1]}_{b[2]}.npz"
if os.environ.get("SA_BLOK"): Q = {tuple(x) for x in json.load(open(os.environ["SA_BLOK"]))}; B = [b for b in B if b[:3] in Q]
top = len(B); B = [b for b in B if not yol(b).exists()]; B.sort(key=lambda b: (J["sira"].index(b[0]), b[1], b[2])); print("blok", top, "kalan", len(B), flush=True)
MS = []
for f in sorted((KOK / "veri/kent_maske").glob("il=??.tif")):
    with rasterio.open(f) as o: MS.append((int(f.stem[3:]), o.read(1), o.transform, tuple(o.bounds)))
kl = {}; ks = threading.Lock()
def sahne(q):
    with ks: k = kl.setdefault(q, threading.Lock())
    with k:
        if (q, "v") in kl: return kl[q, "v"]
        S = {}
        for y in YIL:
            for d in range(6):
                try:
                    r = requests.post("https://earth-search.aws.element84.com/v1/search", json=dict(collections=["sentinel-2-c1-l2a"], datetime=f"{y}-06-01T00:00:00Z/{y}-09-30T23:59:59Z", query={"grid:code": {"eq": q}, "eo:cloud_cover": {"lt": 60}}, limit=100), timeout=60); r.raise_for_status(); break
                except requests.RequestException:
                    if d == 5: raise
                    time.sleep(5 * (d + 1))
            L = r.json()["features"]; L.sort(key=lambda f: f["properties"]["eo:cloud_cover"] + f["properties"].get("s2:nodata_pixel_percentage", 0) / 4); g = {}
            if MOD == "gun": L = [f for f in L if f["properties"]["datetime"][:10] in GUN[str(y)]]
            if MOD in ("yaz", "A", "B"):  # 1 Temmuz - 31 Agustos, 1 Agustos'a yakinlik; bulut 10 puanlik basamakla once
                import datetime as dt
                uz = lambda f: abs((dt.date.fromisoformat(f["properties"]["datetime"][:10]) - dt.date(y, 8, 1)).days)
                L = [f for f in L if f["properties"].get("s2:nodata_pixel_percentage", 0) < 95]; ic = lambda f: uz(f) <= 31 and f["properties"]["eo:cloud_cover"] < 30 and f["properties"].get("s2:nodata_pixel_percentage", 0) < 70
                L.sort(key=lambda f: (not ic(f), f["properties"]["eo:cloud_cover"] // 10, uz(f)))
            for f in L: g.setdefault(f["properties"]["datetime"][:10], f)
            g = list(g.values()); g = g[::2] if MOD == "A" else g[1::2] if MOD == "B" else g; na = sum(ic(f) for f in g) if MOD in ("yaz", "A", "B") else len(g); S[y] = (g[:min(na, ADAY)], g[min(na, ADAY):][:16])
        kl[q, "v"] = S; return S
def oku(u, w):
    for d in range(6):
        try:
            with rasterio.open(u) as o: return o.read(1, window=w)
        except rasterio.errors.RasterioError:
            if d == 5: raise
            time.sleep(3 * d + 1)
IO = ThreadPoolExecutor(30); N1 = 1024
def blok(b):
    q, r, c, n = b; e, x0, y0 = J["karo"][q]; h, w = min(N1, 10980 - r * N1), min(N1, 10980 - c * N1); T = rasterio.Affine(10, 0, x0 + c * 10240, 0, -10, y0 - r * 10240)
    bb = transform_bounds(e, 4326, x0 + c * 10240, y0 - r * 10240 - h * 10, x0 + c * 10240 + w * 10, y0 - r * 10240); IL = np.zeros((h, w), "u1")
    for k, a, tr, s in MS:
        if s[0] < bb[2] and s[2] > bb[0] and s[1] < bb[3] and s[3] > bb[1]:
            m = np.zeros((h, w), "u1"); reproject(a, m, src_transform=tr, src_crs="EPSG:4326", dst_transform=T, dst_crs=f"EPSG:{e}", resampling=Resampling.nearest); IL[m > 0] = k
    M = IL > 0; S = sahne(q); out = np.full((2, len(YIL), h, w), -32768, "i2"); say = []; adet = np.zeros((2, len(YIL), h, w), "u1")
    for yi, y in enumerate(YIL):
        F, EK = S[y]; ws = Window(c * 512, r * 512, w // 2, h // 2); mak = lambda FF: [np.isin(s, [4, 5, 6, 7]).repeat(2, 0).repeat(2, 1) for s in IO.map(lambda f: oku(f["assets"]["scl"]["href"], ws), FF)]
        ok = mak(F); pay = [o[M].mean() if M.any() else 0 for o in ok]
        if EK and sum(p > .5 for p in pay) < 6: F = F + EK; ok += mak(EK); pay += [o[M].mean() if M.any() else 0 for o in ok[len(pay):]]
        ix = [i for i in np.argsort([-p for p in pay], kind="stable")[:SEC] if pay[i] > .02]; ix.sort(key=lambda i: F[i]["properties"]["datetime"]); say.append(len(ix))
        if not ix: continue
        wb = Window(c * N1, r * N1, w, h); A = list(IO.map(lambda a: oku(F[a[0]]["assets"][a[1]]["href"], wb), [(i, b_) for i in ix for b_ in ("red", "nir")])); Z = []
        for j, i in enumerate(ix):
            m = []
            for b_, a in zip(("red", "nir"), A[2 * j:2 * j + 2]):
                rb = F[i]["assets"][b_]["raster:bands"][0]; m.append(a * np.float32(rb["scale"]) + np.float32(rb.get("offset", 0)))
            z = np.clip((m[1] - m[0]) / (m[1] + m[0]), -1, 1); z[~ok[i] | (A[2 * j] == 0)] = np.nan; Z.append(z[M])
        for t in (0, 1):
            if len(Z) > t: adet[t, yi][M] = np.isfinite(np.stack(Z[t::2])).sum(0); v = np.nanmedian(np.stack(Z[t::2]), 0); out[t, yi][M] = np.where(np.isfinite(v), v * 10000, -32768).astype("i2")
    g = yol(b).with_suffix(".tmp.npz"); np.savez_compressed(g, ndvi=out, adet=adet, il=IL); os.replace(g, yol(b)); return b, say
hata = []; bit = 0; X = ThreadPoolExecutor(6); fut = [(b, X.submit(blok, b)) for b in B]
for b, f in fut:
    try: say = f.result()[1]; bit += 1
    except Exception as x: hata.append((b, repr(x)[:200])); print("HATA", b, repr(x)[:200], flush=True)
    if bit % 10 == 0 or min(say) < 4: print(bit, len(B), b[0], b[1], b[2], "gun", say, f"{(time.time()-t0)/60:.1f} dk", flush=True)
print("INDIRME BITTI", bit, "hata", len(hata), f"{(time.time()-t0)/60:.1f} dk", flush=True); os._exit(1 if hata else 0)
