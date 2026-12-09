"""Il basina kentsel alan maskesi (~300 m hucre) -> veri/kent_maske/il=XX.tif + ozet.json
Tanim: ESA WorldCover 2021 (10 m urunun atlas 30 m ornegi) sinif 50 (yapilasmis) payi >= %25 olan ~300 m hucreler;
en az ~1 km2 bitisik kume; kenara 1 hucre pay; il siniri icinde. Kullanim: python kent_maske.py [il_kodu ...]"""
import json, sys

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import rasterize
from scipy import ndimage as ndi

from ortak import *


def il_maske(kod, iller):
    src = WC / f"il={kod}" / "worldcover_30m.tif"
    with rasterio.open(src) as d:
        A = d.read(1); tr = d.transform
    h, w = (A.shape[0] // HUCRE) * HUCRE, (A.shape[1] // HUCRE) * HUCRE
    b = (A[:h, :w] == 50).reshape(h // HUCRE, HUCRE, w // HUCRE, HUCRE).mean((1, 3))
    m = b >= YOGUN_ESIK
    lab, n = ndi.label(m, structure=np.ones((3, 3)))
    if n:
        say = ndi.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, 1 + np.nonzero(say >= EN_AZ_HUCRE)[0])
    m = ndi.binary_dilation(m, iterations=GENISLET)
    tr2 = rasterio.Affine(tr.a * HUCRE, 0, tr.c, 0, tr.e * HUCRE, tr.f)
    poly = iller.loc[iller.kod == kod].geometry.values[0]
    icinde = rasterize([(poly, 1)], out_shape=m.shape, transform=tr2, dtype="uint8").astype(bool)
    m &= icinde
    out = MASKE / f"il={kod}.tif"
    prof = dict(driver="GTiff", height=m.shape[0], width=m.shape[1], count=1, dtype="uint8", crs="EPSG:4326",
                transform=tr2, compress="deflate")
    with rasterio.open(out, "w", **prof) as o: o.write(m.astype("uint8"), 1)
    # il merkezi kenti: en buyuk bitisik kentsel kume (kapsam A)
    lab, n = ndi.label(m, structure=np.ones((3, 3)))
    mm = lab == (1 + int(np.argmax(ndi.sum(m, lab, range(1, n + 1))))) if n else m
    with rasterio.open(MASKE / f"il={kod}_merkez.tif", "w", **prof) as o: o.write(mm.astype("uint8"), 1)
    latc = tr.f + tr.e * A.shape[0] / 2
    hucre_km2 = (abs(tr2.a) * 111.32 * np.cos(np.radians(latc))) * (abs(tr2.e) * 110.57)
    return {"il": kod, "kent_km2": round(float(m.sum() * hucre_km2), 1), "hucre": int(m.sum())}


if __name__ == "__main__":
    iller = gpd.read_parquet(ILLER)
    kodlar = sys.argv[1:] or sorted(iller.kod)
    ozet_f = MASKE / "ozet.json"
    ozet = json.loads(ozet_f.read_text()) if ozet_f.exists() else {}
    for k in kodlar:
        if not (WC / f"il={k}" / "worldcover_30m.tif").exists():
            print(k, "worldcover yok"); continue
        ozet[k] = il_maske(k, iller); print(ozet[k], flush=True)
    ozet_f.write_text(json.dumps(ozet, indent=1, ensure_ascii=False))
    print("toplam kent km2", round(sum(v["kent_km2"] for v in ozet.values())))
