"""CHMv2 karolarinin goruntu cekim tarihleri (metadata/<quadkey>.geojson) -> veri/tarih/<quadkey>.npz: 4096x4096 (~8 m) uint16, 2000-01-01'den gun (0: yok).
Ham geojson islendikten sonra silinir. Kullanim: python goruntu_tarihi.py   (biten karolar atlanir)"""
import datetime as dt, json, math, sys, time, urllib.error, urllib.request
from concurrent.futures import ProcessPoolExecutor

from ortak import *
import numpy as np
from rasterio.features import rasterize
from rasterio.transform import from_bounds

TD = VERI / "tarih"; TD.mkdir(exist_ok=True); N = 4096
TABAN = CHM2_URL.replace("/vsicurl/", "").rsplit("/chm/", 1)[0] + "/metadata/%s.geojson"
D0 = dt.date(2000, 1, 1)


def sinir(q):  # quadkey -> bati, guney, dogu, kuzey (derece)
    x = y = 0
    for c in q: x = x * 2 + (int(c) & 1); y = y * 2 + (int(c) >> 1)
    n = 2 ** len(q); la = lambda v: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * v / n))))
    return x / n * 360 - 180, la(y + 1), (x + 1) / n * 360 - 180, la(y)


def karo(q):
    cik = TD / f"{q}.npz"
    if cik.exists(): return 0
    for den in range(4):
        try:
            with urllib.request.urlopen(TABAN % q, timeout=60) as r: d = json.loads(r.read())
            break
        except (OSError, ValueError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code in (403, 404): d = {"features": []}; break
            if den == 3: raise
            time.sleep(4 * (den + 1))
    sek = []
    for f in d["features"]:
        t = f["properties"].get("acq_date")
        if t and f.get("geometry"): sek.append((f["geometry"], (dt.date.fromisoformat(t[:10]) - D0).days))
    # izgara enlemde dogrusal (Mercator degil); noktalar da ayni izgarayla aranir
    a = rasterize(sek, out_shape=(N, N), transform=from_bounds(*sinir(q), N, N), fill=0, dtype="int32") if sek else np.zeros((N, N), "int32")
    g = cik.with_suffix(f".{os.getpid()}.tmp.npz"); np.savez_compressed(g, a=a.astype("uint16")); os.replace(g, cik); return 1


if __name__ == "__main__":
    Q = sorted({p.stem for p in PARCA.glob("*/*.parquet")})[::int(os.environ.get("SA_YON", "1"))]; t0 = time.time()
    with ProcessPoolExecutor(int(os.environ.get("SA_IS", "8"))) as h:
        for i, _ in enumerate(h.map(karo, Q), 1):
            if i % 50 == 0: print(i, len(Q), f"{time.time()-t0:.0f} s", flush=True)
    print("TARIH BITTI", len(list(TD.glob("*.npz"))), f"{time.time()-t0:.0f} s")
