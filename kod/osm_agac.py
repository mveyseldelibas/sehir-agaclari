"""OSM natural=tree dugumleri (yerel Turkiye PBF'si) -> veri/osm_agac.parquet
Sutunlar: osm_id, lon, lat, height, est_height, diameter_crown, circumference, genus, species, leaf_type, il
Yalniz sinama icin; yayinlanan noktalara OSM verisi karismaz."""
import json

import geopandas as gpd
import osmium
import pandas as pd

from ortak import *

ANAHTAR = ("height", "est_height", "diameter_crown", "circumference", "genus", "species", "leaf_type", "denotation")


def sayi(v):
    if v is None: return None
    try: return float(str(v).replace(",", ".").replace("m", "").strip())
    except ValueError: return None


rows = []
for o in osmium.FileProcessor(str(PBF)).with_filter(osmium.filter.EntityFilter(osmium.osm.NODE)).with_filter(osmium.filter.TagFilter(("natural", "tree"))):
    if not o.location.valid(): continue
    t = {k: o.tags.get(k) for k in ANAHTAR}
    rows.append({"osm_id": o.id, "lon": o.location.lon, "lat": o.location.lat, **t})
df = pd.DataFrame(rows)
for k in ("height", "est_height", "diameter_crown", "circumference"): df[k] = df[k].map(sayi)
iller = gpd.read_parquet(ILLER)[["kod", "geometry"]]
p = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs=4326)
j = gpd.sjoin(p, iller, how="left", predicate="within"); j = j[~j.index.duplicated()]
df["il"] = j.kod.reindex(df.index).fillna("00").values
df.to_parquet(VERI / "osm_agac.parquet")
print(len(df), "agac dugumu;", "height", df.height.notna().sum(), "diameter_crown", df.diameter_crown.notna().sum())
print(df.il.value_counts().head(15).to_dict())
