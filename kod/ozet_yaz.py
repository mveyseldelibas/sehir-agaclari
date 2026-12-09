"""README'deki sinama tablosunu ve toplu sayilari veri/ozet.json + veri/sinama.json'dan uretir.
README'de <!-- TABLO --> ... <!-- /TABLO --> arasini degistirir; toplu sayilari veri/toplu.json'a yazar."""
import json, re

import numpy as np
from scipy.stats import spearmanr

from ortak import *

OZ = json.loads((VERI / "ozet.json").read_text(encoding="utf-8"))
S = json.loads((VERI / "sinama.json").read_text())
t = lambda x: f"{x:,}".replace(",", ".")
y = lambda x: f"%{round(x * 100)}"
v_ = lambda x: f"{x:.1f}".replace(".", ",")


def toplu(ks):
    ks = [k for k in ks if S.get(k, {}).get("osm_agac")]
    n = sum(S[k]["osm_agac"] for k in ks)
    r = {m: sum(S[k][m] * S[k]["osm_agac"] for k in ks) / n for m in ("eslesme_5m", "sans_5m", "eslesme_10m", "sans_10m")} if n else {}
    return n, r


satirlar = []
for k, v in OZ.items():
    s = S.get(k, {})
    eo = (f"{t(s['osm_agac'])} | {y(s['eslesme_5m'])} ({y(s['sans_5m'])}) | {y(s['eslesme_10m'])} ({y(s['sans_10m'])}) | {v_(s['mesafe_ortanca_m'])}"
          if s.get("osm_agac") else "0 | – | – | –")
    satirlar.append(f"| {k} {v['ad']} | {v['kapsam']} | {t(round(v['kent_km2']))} | {t(v['n'])} | {v['boy_ortanca']:.0f} / {v['boy_p90']:.0f} | {eo} |")
n_all, r_all = toplu(OZ)
n_noB, r_noB = toplu([k for k in OZ if k != "10"])
cift = np.array([c for k in OZ for c in S.get(k, {}).get("_ciftler", [])]) if any(S.get(k, {}).get("_ciftler") for k in OZ) else np.zeros((0, 2))
boy = {}
if len(cift):
    f = cift[:, 0] - cift[:, 1]
    boy = {"n": int(len(cift)), "mae": float(np.abs(f).mean()), "ortanca_fark": float(np.median(f)),
           "spearman": float(spearmanr(cift[:, 0], cift[:, 1]).statistic) if len(cift) >= 5 else None,
           "osm_ortanca": float(np.median(cift[:, 1])), "chm_ortanca": float(np.median(cift[:, 0])),
           "il": {k: S[k]["boy_n"] for k in OZ if S.get(k, {}).get("boy_n")}}
T = {"il": len(OZ), "nokta": sum(v["n"] for v in OZ.values()), "km2": sum(v["kent_km2"] for v in OZ.values()),
     "bina_ici_cikan": sum(v["bina_ici_cikan"] for v in OZ.values()), "osm": n_all, **{k: round(x, 4) for k, x in r_all.items()},
     "balikesir_haric": {"osm": n_noB, **{k: round(x, 4) for k, x in r_noB.items()}}, "boy": boy}
(VERI / "toplu.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
tablo = ("| İl | Kapsam | Kentsel km² | Nokta | Boy ortanca / %90 (m) | OSM ağacı | 5 m içinde (şans) | 10 m içinde (şans) | En yakına ortanca uzaklık (m) |\n"
         "|---|---|---|---|---|---|---|---|---|\n" + "\n".join(satirlar) +
         f"\n| **{len(OZ)} il toplam** | | {t(round(T['km2']))} | {t(T['nokta'])} | | {t(n_all)} | **{y(r_all['eslesme_5m'])} ({y(r_all['sans_5m'])})** | **{y(r_all['eslesme_10m'])} ({y(r_all['sans_10m'])})** | |")
R = KOK / "README.md"; s = R.read_text(encoding="utf-8")
if "<!-- TABLO -->" in s:
    s = re.sub(r"<!-- TABLO -->.*?<!-- /TABLO -->", lambda _: f"<!-- TABLO -->\n{tablo}\n<!-- /TABLO -->", s, flags=re.S)
    R.write_text(s, encoding="utf-8")
print(json.dumps({k: v for k, v in T.items()}, ensure_ascii=False))
