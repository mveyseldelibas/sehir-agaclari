"""Ortak yollar ve sabitler. SA_KAYNAK ortam degiskeni evren-katkilari kokunu gosterir (atlas ciktilari orada)."""
import os
from pathlib import Path

import rasterio as _rio  # PostgreSQL PROJ veritabani karismasin: rasterio kendi proj_data klasorunu kullansin
os.environ["PROJ_LIB"] = os.environ["PROJ_DATA"] = str(Path(_rio.__file__).parent / "proj_data")

KOK = Path(__file__).resolve().parents[1]
KAYNAK = Path(os.environ.get("SA_KAYNAK", KOK.parents[1] / "evren-katkilari"))
ATLAS = KAYNAK / "turkiye-3b-atlas"
WC = ATLAS / "cikti" / "wc"            # il=XX/worldcover_30m.tif (ESA WorldCover 2021, CC BY 4.0)
ILLER = ATLAS / "ham" / "iller.parquet"  # il sinirlari (OSM, ODbL)
ATLAS_AGAC = ATLAS / "cikti" / "agac"  # onceki atlas calismasi (il=XX/agac.parquet)
PBF = KAYNAK / "lidar-veri" / "ham" / "turkey.osm.pbf"
VERI = KOK / "veri"
MASKE = VERI / "kent_maske"
AGAC = VERI / "agac"                   # il=XX.parquet (yayin)
ATLAS_ILLERI = {"01", "02", "05", "07", "08", "09", "10", "11", "12", "61"}  # atlasta butun kentsel alan zaten var
KAPSAM = os.environ.get("SA_KAPSAM", "")  # "merkez": 71 ilde yalniz il merkezi kenti (07.12 surumu); bos: butun kentsel alan
PARCA = VERI / ("parca_merkez" if KAPSAM == "merkez" else "parca")  # CHM okuma parcalari


def kapsam(kod):
    return "merkez" if KAPSAM == "merkez" and kod not in ATLAS_ILLERI else "kentsel"


def maske_yolu(kod):
    return MASKE / (f"il={kod}_merkez.tif" if kapsam(kod) == "merkez" else f"il={kod}.tif")
CHM_URL = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/%s.tif"  # surum 1
CHM2_URL = "/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/%s.tif"  # CHMv2 (surum 2)
CHM_KARELER = ATLAS / "ham" / "chm_tiles.geojson"

# kentsel alan tanimi (WorldCover 2021, sinif 50 = yapilasmis)
HUCRE = 10        # 10 x 10 WorldCover pikseli (~300 m)
YOGUN_ESIK = 0.25 # hucrede yapilasmis pay
EN_AZ_HUCRE = 12  # ~1 km2 bitisik kentsel alan
GENISLET = 1      # kenara 1 hucre (~300 m) pay

for d in (VERI, MASKE, AGAC, PARCA):
    d.mkdir(parents=True, exist_ok=True)
