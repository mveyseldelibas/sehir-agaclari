"""Atlasta agac noktasi olan illerde (Meta/WRI CHM'den ayni yontemle cikarilmis) kentsel maskeye dusen noktalari alir
-> veri/ham_nokta/il=XX.parquet  (lon, lat, boy_m, tac_yaricap_m, rakim_m, wc)
Kullanim: python atlas_suz.py [il ...]"""
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import rasterio

from ortak import *

HAM = VERI / "ham_nokta"; HAM.mkdir(exist_ok=True)


def maskede(m, tr, lon, lat):
    c = ((lon - tr.c) / tr.a).astype(int); r = ((lat - tr.f) / tr.e).astype(int)
    ok = (r >= 0) & (r < m.shape[0]) & (c >= 0) & (c < m.shape[1])
    out = np.zeros(len(lon), bool); out[ok] = m[r[ok], c[ok]]; return out


def il(kod):
    with rasterio.open(MASKE / f"il={kod}.tif") as d: m = d.read(1).astype(bool); tr = d.transform
    pf = pq.ParquetFile(ATLAS_AGAC / f"il={kod}" / "agac.parquet")
    parca = []
    for b in pf.iter_batches(batch_size=1_000_000, columns=["lon", "lat", "boy_m", "tac_yaricap_m", "rakim_m", "wc"]):
        d = b.to_pandas(); parca.append(d[maskede(m, tr, d.lon.values, d.lat.values)])
    T = pd.concat(parca, ignore_index=True)
    tmp = HAM / f"il={kod}.parquet.tmp"; T.to_parquet(tmp, compression="zstd"); os.replace(tmp, HAM / f"il={kod}.parquet")
    print(kod, "il geneli", pf.metadata.num_rows, "kentsel", len(T), flush=True)


if __name__ == "__main__":
    for k in sys.argv[1:] or ["01", "02", "05", "07", "08", "09", "10", "11", "12", "61"]: il(k)
