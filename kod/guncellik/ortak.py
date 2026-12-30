"""Yesil kaybi katmaninin ortak yollari. SA_KAYNAK: WorldCover'in oldugu kok (kod/ortak.py ile ayni); SA_GUNCELLIK: ara dosya klasoru."""
import os
from pathlib import Path
from importlib.util import find_spec
os.environ["PROJ_LIB"] = os.environ["PROJ_DATA"] = str(Path(find_spec("rasterio").origin).parent / "proj_data")
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2", GDAL_HTTP_TIMEOUT="60", GDAL_CACHEMAX="128", AWS_NO_SIGN_REQUEST="YES")
import numpy as np, rasterio
KOK = Path(__file__).resolve().parents[2]  # deponun koku
GUNCEL = Path(os.environ.get("SA_GUNCELLIK", KOK / "veri" / "guncellik")); VERI = GUNCEL / "veri"; CIKTI = GUNCEL / "cikti"
WC = Path(os.environ.get("SA_KAYNAK", KOK.parents[1] / "evren-katkilari")) / "turkiye-3b-atlas" / "cikti" / "wc"  # il=XX/worldcover_30m.tif
for d in (VERI / "tr", CIKTI / "tr"): d.mkdir(parents=True, exist_ok=True)
