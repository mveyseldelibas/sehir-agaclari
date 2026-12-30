"""Il basina etiket + olcut 1, 2 -> cikti/tr/IL.json, cikti/tr/nokta_IL.parquet; radar icin veri/tr/ara_IL.npz (yalniz SA_ARA=1). python cikar.py IL ..."""
import sys, json, warnings
from ortak import *
import pandas as pd, shapely
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.warp import reproject, Resampling
from scipy import ndimage as ndi
warnings.simplefilter("ignore"); TR = VERI / "tr"; CT = CIKTI / "tr"; J = json.load(open(TR / "plan.json")); AD = J["ad"]; SIRA = {q: i for i, q in enumerate(J["sira"])}
YIL = [2018, 2019, 2020, 2021, 2025, 2026]; Y = {y: i for i, y in enumerate(YIL)}; KB = np.arange(.05, .95, .05)
def uydur(b, z):  # NDVI dilimine gore ortanca kayma
    i = np.digitize(b, KB); o = [(b[i == j].mean(), np.median((z - b)[i == j])) for j in range(len(KB) + 1) if (i == j).sum() >= 200]
    return np.array(o).T if o else np.array([[.5], [np.median(z - b) if len(b) else 0.]])
def kayip(b, z1, z2): return (b >= .40) & (b - z1 >= .20) & (b - z2 >= .20) & (z1 < .40) & (z2 < .40)
PAY, LEKE, EN_AZ = .02, 6, 2  # guvenlik payi, en kucuk leke (piksel), yarim basina en az acik gozlem
def cift(b2, z5, z6, tam):  # cift onay + pay + leke -> (kayip, belirsiz)
    LY = kayip(b2, z5, z6) & tam; bo, s = b2.mean(0), np.maximum(z5.mean(0), z6.mean(0)); L = LY.all(0) & (bo - s >= .2 + PAY) & (s < .4 - PAY); lb, n = ndi.label(L, np.ones((3, 3)))
    if n: L = L & (np.bincount(lb.ravel())[lb] >= LEKE)
    return L, LY.any(0) & ~L
def sahip(q, T, h, w):  # onceki karolarda olmayan pikseller (cift sayim yok)
    e = J["karo"][q][0]; o = np.ones((h, w), bool); X, YY = np.meshgrid(T.c + 10 * np.arange(4, w + 4, 8), T.f - 10 * np.arange(4, h + 4, 8))
    for q2 in J["sira"][:SIRA[q]]:
        e2, x0, y0 = J["karo"][q2]; a, b = (X, YY) if e2 == e else Transformer.from_crs(e, e2, always_xy=True).transform(X, YY)
        i = (a >= x0 + 100) & (a < x0 + 109700) & (b <= y0 - 100) & (b > y0 - 109700)
        if i.any(): o &= ~i.repeat(8, 0).repeat(8, 1)[:h, :w]
    return o
def yukle(a):  # goruntu diskten blok blok (bellek)
    f = np.load(a["yol"]); N = np.where(f["ndvi"] == -32768, np.nan, f["ndvi"] / np.float32(10000)).astype("f4"); BY = a["BY"][None].astype(int); AA = f["adet"]
    return {**a, "O": a["O"].astype("f4"), "N": N, "M": f["il"] == a["il"], "A": AA, "b": np.stack([np.take_along_axis(N[t], BY, 0)[0] for t in (0, 1)]), "Ab": np.min([np.take_along_axis(AA[t], BY, 0)[0] for t in (0, 1)], 0)}
def il_isle(il):
    rng = np.random.default_rng(il); d = pd.read_parquet(TR / "nokta.parquet", filters=[("il", "==", il)]).reset_index(drop=True).astype({"karo": int, "r": int, "c": int, "yil": int}); d["ndvi_temel"] = np.nan; d["ndvi_son"] = np.nan; d["ham"] = "veri yetersiz"; BL = []
    wc = rasterio.open(WC / f"il={il:02d}" / "worldcover_30m.tif"); G = d.groupby(["karo", d.r // 1024, d.c // 1024]).indices; XY = {}; HB, HZ = {}, {}
    for (k, br, bc), ix in G.items():
        q = AD[k]; e, x0, y0 = J["karo"][q]; yol = TR / "blok3" / f"{q[5:]}_{br}_{bc}.npz"; h, w = np.load(yol)["il"].shape; T = rasterio.Affine(10, 0, x0 + bc * 10240, 0, -10, y0 - br * 10240)
        if e not in XY: XY[e] = Transformer.from_crs(4326, e, always_xy=True).transform(d.lon.values, d.lat.values)
        x, y = XY[e]; s = np.flatnonzero((x > T.c - 30) & (x < T.c + w * 10 + 30) & (y < T.f + 30) & (y > T.f - h * 10 - 30)); g = shapely.buffer(shapely.points(x[s], y[s]), np.maximum(d.tac_cap_m.values[s], 2) / 2, quad_segs=3)
        O = rasterize(((a, 1) for a in g), out_shape=(h * 5, w * 5), transform=rasterio.Affine(2, 0, T.c, 0, -2, T.f), dtype="u1").reshape(h, 5, w, 5).mean((1, 3)).astype("f4")
        r, c = d.r.values[ix] - br * 1024, d.c.values[ix] - bc * 1024; yy = d.yil.values[ix]; BY = np.full((h, w), np.bincount(yy - 2018).argmax(), "u1"); BY[r, c] = yy - 2018
        W = np.zeros((h, w), "u1"); reproject(rasterio.band(wc, 1), W, dst_transform=T, dst_crs=f"EPSG:{e}", resampling=Resampling.nearest)
        BL.append(dict(yol=yol, il=il, k=(q, br, bc), ix=ix, r=r, c=c, O=O.astype("f2"), BY=BY, W=W, S=sahip(q, T, h, w))); a = yukle(BL[-1]); m0 = a["M"] & (a["O"] >= .25) & (W != 40)
        for hv in (0, 1):
            for by in (0, 1, 2):
                mb = m0 & (BY == by)
                for t in (2020, 2021, 2025, 2026):
                    if by == 2 and t < 2025: continue
                    bb, n = a["b"][hv], a["N"][hv, Y[t]]; m = mb & np.isfinite(bb + n); HB.setdefault((hv, by, t), []).append(bb[m]); HZ.setdefault((hv, by, t), []).append(n[m])
    KY = {k_: uydur(np.concatenate(HB[k_]), np.concatenate(HZ[k_])) for k_ in HB}; HB = HZ = None
    def duz(a, hv, t, z=None, i=None):  # yil duzeltmesi temel yila gore
        z = a["N"][hv, Y[t]] if z is None else z; b, by = (a["b"][hv], a["BY"]) if i is None else (a["b"][hv][i], a["BY"][i]); o = np.full(z.shape, np.nan, "f4")
        for v in (0, 1, 2):
            m = by == v
            if m.any() and (hv, v, t) in KY: o[m] = z[m] - np.interp(b[m], *KY[hv, v, t])
        return o
    ya, er, gr, ha, yy_, eh = [], 0, 0, 0, 0, 0; LL = {}
    for a in BL:
        a = yukle(a); z5, z6 = (np.stack([duz(a, v, t) for v in (0, 1)]) for t in (2025, 2026)); b2, M, O = a["b"], a["M"], a["O"]; AD_ = a["A"]; tam = M & np.isfinite(b2 + z5 + z6).all(0) & (np.minimum(AD_[:, 4], AD_[:, 5]).min(0) >= EN_AZ) & (a["Ab"] >= EN_AZ); deg = tam & (b2 >= .4).all(0); L, LB = cift(b2, z5, z6, tam); b = b2.mean(0); nt = a["W"] != 40; r, c = a["r"], a["c"]
        d.loc[a["ix"], "ndvi_temel"] = b[r, c]; d.loc[a["ix"], "ndvi_son"] = np.fmax(z5, z6).mean(0)[r, c]; d.loc[a["ix"], "ham"] = np.select([~tam[r, c], L[r, c], LB[r, c], (b2 >= .4).all(0)[r, c]], ["veri yetersiz", "muhtemelen kayip", "belirsiz", "hala yesil"], "bilinmiyor")
        ha += int((L & nt & (O > 0) & a["S"]).sum()); n = a["N"]; yg = M & nt & (n[:, 0] < .25).all(0) & (n[:, 1] < .25).all(0) & (n[:, 4] >= .45).all(0) & (n[:, 5] >= .45).all(0); lb, n = ndi.label(yg, np.ones((3, 3)))
        if n: al = np.r_[0, ndi.sum(yg, lb, range(1, n + 1))]; yy_ += int(((al[lb] >= 3) & a["S"]).sum())
        e0, e1 = (np.stack([duz(a, v, t) for v in (0, 1)]) for t in (2020, 2021)); E = cift(b2, e0, e1, tam & np.isfinite(e0 + e1).all(0))[0] & nt & (O > 0) & (a["BY"] < 2) & a["S"]; er += int(E.sum()); gr += int((E & (z5 >= .4).all(0) & (z6 >= .4).all(0)).sum()); eh += int((E & L).sum())
        P = np.argwhere(deg & ~L & ~LB & nt & (O >= .5)); bos = tam & (O == 0) & (b2 < .3).all(0)
        if len(P) and bos.sum() > 50:
            P = P[rng.permutation(len(P))[:3000]]; ok = np.zeros(len(P), bool); q = P.copy(); h, w = b.shape
            for _ in range(60):
                z = np.clip(P + rng.integers(-20, 21, P.shape), 0, [h - 1, w - 1]); s = ~ok & bos[z[:, 0], z[:, 1]]; q[s] = z[s]; ok |= s
            P, q = P[ok], q[ok]; i = (P[:, 0], P[:, 1]); zz = np.stack([[duz(a, hv, t, a["N"][hv, Y[t]][q[:, 0], q[:, 1]], i) for t in (2025, 2026)] for hv in (0, 1)]); bi = b2[:, i[0], i[1]]; s = zz.mean(0).max(0); ya.append(np.all([kayip(bi[h_], *zz[h_]) for h_ in (0, 1)], 0) & (bi.mean(0) - s >= .2 + PAY) & (s < .4 - PAY))  # leke sarti haric
        if os.environ.get("SA_ARA"): LL["%s_%d_%d" % a["k"]] = np.stack([L & nt, tam, nt, LB]); 
    if os.environ.get("SA_ARA"): np.savez_compressed(TR / f"ara_{il:02d}.npz", **LL)
    ya = np.concatenate(ya) if ya else np.zeros(0); d["durum"] = np.where(d.worldcover == 40, "tarla", d.ham); dg = d.durum.isin(["muhtemelen kayip", "hala yesil", "belirsiz"]); say = d.durum.value_counts().to_dict(); ky = say.get("muhtemelen kayip", 0)
    R = dict(il=il, nokta=len(d), **{k: int(say.get(k, 0)) for k in ("hala yesil", "muhtemelen kayip", "belirsiz", "bilinmiyor", "tarla", "veri yetersiz")}, kayip_yuzde=round(100 * ky / max(1, int(dg.sum())), 2), kayip_ha=round(ha / 100, 1), yeni_yesil_ha=round(yy_ / 100, 1),
             o1_yapay=round(100 * float(ya.mean()), 1) if len(ya) else None, o1_n=len(ya), o2_erken=er, o2_geri=round(100 * gr / er, 2) if er else None, o2_hala_kayip=round(100 * eh / er, 1) if er else None, kayma={f"{2018+k[1]}>{k[2]}": round(float(np.median(v[1])), 3) for k, v in KY.items() if k[0] == 0})
    d[["agac_id", "yil", "ndvi_temel", "ndvi_son", "durum", "ham"]].to_parquet(CT / f"nokta_{il:02d}.parquet", index=False); (CT / f"{il:02d}.json").write_text(json.dumps(R, ensure_ascii=False)); return R
if __name__ == "__main__":
    for a in sys.argv[1:]: print(json.dumps(il_isle(int(a)), ensure_ascii=False), flush=True)
