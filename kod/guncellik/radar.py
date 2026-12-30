"""Radar 3b: il merkezindeki en cok noktali 4 blok; python radar.py IL  (once SA_ARA=1 ile cikar). -> cikti/tr/radar_IL.json"""
import sys, time, json, warnings
from ortak import *
import pandas as pd, planetary_computer as pc, pystac_client, cikar as C
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling as R
from rasterio.features import rasterize
from rasterio.warp import transform_bounds
from scipy import ndimage as ndi
import shapely
from pyproj import Transformer
warnings.simplefilter("ignore"); il = int(sys.argv[1]); rng = np.random.default_rng(il); t0 = time.time(); J = C.J
d = pd.read_parquet(C.TR / "nokta.parquet", filters=[("il", "==", il)]).reset_index(drop=True).astype({"karo": int, "r": int, "c": int}); dd = pd.read_parquet(C.CT / f"nokta_{il:02d}.parquet"); assert (d.agac_id.values == dd.agac_id.values).all()
G = d.groupby(["karo", d.r // 1024, d.c // 1024]).size().sort_values(ascending=False).index[:4]; A = np.load(C.TR / f"ara_{il:02d}.npz")
cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace); an = lambda i: (i.properties["sat:orbit_state"], i.properties["sat:relative_orbit"])
def ac(f, *a):
    for n in range(6):
        try: return f(*a)
        except Exception:
            if n == 5: raise
            time.sleep(4 * n + 2)
TOP = dict(kb=[], ks=[], kh=[], lv=[], lh=[], lg=[], lo=[], yv=[], yh=[], yo=[])
for bi, (k, br, bc) in enumerate(G):
    q = C.AD[k]; e, x0, y0 = J["karo"][q]; f = np.load(C.TR / "blok3" / f"{q[5:]}_{br}_{bc}.npz"); h, w = f["il"].shape; T = rasterio.Affine(10, 0, x0 + bc * 10240, 0, -10, y0 - br * 10240); bb = transform_bounds(e, 4326, T.c, T.f - h * 10, T.c + w * 10, T.f)
    I = {y: ac(lambda: list(cat.search(collections=["sentinel-1-rtc"], bbox=bb, datetime=f"{y}-06-01/{y}-09-30").items())) for y in (2019, 2025, 2026)}; sy = {y: Counter(map(an, L)) for y, L in I.items()}; or_ = set.intersection(*[set(s) for s in sy.values()])
    if not or_: print(il, q, "ortak yorunge yok"); continue
    yon = max(or_, key=lambda o: min(s[o] for s in sy.values()))
    def oku(a):
        def g():
            with rasterio.open(a[0].assets[a[1]].href) as o, WarpedVRT(o, crs=f"EPSG:{e}", transform=T, width=w, height=h, resampling=R.bilinear) as v: z = v.read(1).astype("f4"); return np.where(z > 0, z, np.nan)
        return ac(g)
    V = {}
    with ThreadPoolExecutor(10) as X:
        for y, L in I.items():
            L = [i for i in L if an(i) == yon]; L = L[::max(1, len(L) // 10)][:10]
            for b_ in ("vv", "vh"): V[b_, y] = np.nanmean(np.stack(list(X.map(oku, [(i, b_) for i in L]))), 0)
    dB = lambda v: 10 * np.log10(v); F = {b_: (dB(V[b_, 2019]), dB((V[b_, 2025] + V[b_, 2026]) / 2)) for b_ in ("vv", "vh")}; fin = np.isfinite(sum(a + b for a, b in F.values()))
    N = np.where(f["ndvi"] == -32768, np.nan, f["ndvi"] / np.float32(10000)); N = N.mean(0); b = N[1]; L, tam, nt, LB = A[f"{q}_{br}_{bc}"]; x, y = Transformer.from_crs(4326, e, always_xy=True).transform(d.lon.values, d.lat.values)
    s = np.flatnonzero((x > T.c - 30) & (x < T.c + w * 10 + 30) & (y < T.f + 30) & (y > T.f - h * 10 - 30)); g = shapely.buffer(shapely.points(x[s], y[s]), np.maximum(d.tac_cap_m.values[s], 2) / 2, quad_segs=3)
    O = rasterize(((a, 1) for a in g), out_shape=(h * 5, w * 5), transform=rasterio.Affine(2, 0, T.c, 0, -2, T.f), dtype="u1").reshape(h, 5, w, 5).mean((1, 3))
    t = tam & nt & fin & (O > 0) & (b >= .4); kt = t & ~L & ~LB & (b - np.fmax(N[4], N[5]) < .12); hu = lambda r, c: bi * 0 + np.digitize(b[r, c], np.arange(.45, .9, .1)) * 100 + np.digitize(F["vh"][0][r, c], np.arange(-26, -8, 1.5)); fark = lambda r, c, r2, c2: np.stack([F[p][1][r2, c2] - F[p][0][r, c] for p in ("vv", "vh")], 1)
    r, c = np.nonzero(kt); TOP["kb"].append(fark(r, c, r, c)); TOP["kh"].append(hu(r, c)); r, c = np.nonzero(t & L); lb, _ = ndi.label(L, np.ones((3, 3))); TOP["lv"].append(fark(r, c, r, c)); TOP["lh"].append(hu(r, c)); TOP["lg"].append(lb[r, c] + bi * 10 ** 6); TOP["lo"].append(O[r, c])
    P = np.argwhere(t & ~L & ~LB); P = P[rng.permutation(len(P))[:15000]]; bos = tam & (O == 0) & (b < .3) & fin; ok = np.zeros(len(P), bool); u = P.copy()
    for _ in range(60):
        z = np.clip(P + rng.integers(-20, 21, P.shape), 0, [h - 1, w - 1]); s = ~ok & bos[z[:, 0], z[:, 1]]; u[s] = z[s]; ok |= s
    P, u = P[ok], u[ok]; TOP["yv"].append(fark(P[:, 0], P[:, 1], u[:, 0], u[:, 1])); TOP["yh"].append(hu(P[:, 0], P[:, 1])); TOP["yo"].append(O[P[:, 0], P[:, 1]]); print(il, q, br, bc, yon, "kayip", len(r), f"{time.time()-t0:.0f} s", flush=True)
Z = {k: np.concatenate(v) for k, v in TOP.items() if v}; SN = {q: np.percentile(Z["kb"][Z["kh"] == q], [10, 90], axis=0) for q in np.unique(Z["kh"]) if (Z["kh"] == q).sum() >= 100}
def dis(v, h):
    o = np.full(len(v), np.nan)
    for q in np.unique(h):
        if q in SN: i = h == q; o[i] = ((v[i] < SN[q][0]) | (v[i] > SN[q][1])).mean(1)
    return o
a, y = dis(Z["lv"], Z["lh"]), dis(Z["yv"], Z["yh"]); kn = [.1, .25, .5]; wl = np.bincount(np.digitize(Z["lo"], kn), minlength=4) / len(a); yp = np.digitize(Z["yo"], kn); YY = sum(wl[j] * np.nanmean(y[yp == j]) for j in range(4) if wl[j]); v = ~np.isnan(a); _, g = np.unique(Z["lg"][v], return_inverse=True); tp, sy = np.bincount(g, a[v]), np.bincount(g); B = []
for _ in range(1000): s = rng.choice(len(sy), len(sy)); B.append((tp[s].sum() / sy[s].sum() - .2) / (YY - .2))
O = dict(il=il, kayip=round(100 * float(np.nanmean(a)), 1), yapay=round(100 * float(YY), 1), destek=round(100 * float((np.nanmean(a) - .2) / (YY - .2)), 1), aralik=[round(100 * float(x), 1) for x in np.percentile(B, [2.5, 97.5])], piksel=int(v.sum()), kume=len(sy)); O["gecti"] = O["destek"] >= 70 and O["aralik"][0] >= 50
print(O); (C.CT / f"radar_{il:02d}.json").write_text(json.dumps(O))
