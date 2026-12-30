"""81 il ozeti -> cikti/tr/ozet.json, ozet.csv. python ozet.py (eksik il varsa yazar)"""
import json
from ortak import *
import pandas as pd
CT = CIKTI / "tr"; ad = json.load(open(KOK / "web/veri/il_adlari.json", encoding="utf-8")); ad = {int(k): v for k, v in ad.items()} if isinstance(ad, dict) else {int(a): b for a, b in ad}
eksik = [i for i in range(1, 82) if not (CT / f"{i:02d}.json").exists()]; print("eksik il", eksik)
d = pd.DataFrame([json.load(open(CT / f"{i:02d}.json")) for i in range(1, 82) if i not in eksik]).drop(columns="kayma"); d.insert(1, "ad", d.il.map(ad))
o1 = d.o1_yapay >= 70; o2 = d.o2_geri <= 20; az = d.o2_erken < 100
d["sinif"] = ["guvenilir" if a and (b or c) else "guvenilmez" if (not a and not b and not c) else "dikkat" for a, b, c in zip(o1, o2, az)]
d["olcut2"] = ["olculemedi" if c else "gecti" if b else "kaldi" for b, c in zip(o2, az)]; d["olcut1"] = o1.map({True: "gecti", False: "kaldi"})
dg = d["hala yesil"] + d["muhtemelen kayip"] + d.belirsiz; d["degerlendirilen_yuzde"] = (100 * dg / d.nokta).round(1); d["veri_yetersiz_yuzde"] = (100 * d["veri yetersiz"] / d.nokta).round(1)
d.to_csv(CT / "ozet.csv", index=False, encoding="utf-8-sig"); T = d[["nokta", "hala yesil", "muhtemelen kayip", "belirsiz", "bilinmiyor", "tarla", "veri yetersiz", "kayip_ha", "yeni_yesil_ha"]].sum(); t = T["hala yesil"] + T["muhtemelen kayip"] + T.belirsiz
print(T.to_dict(), "kayip %", round(100 * T["muhtemelen kayip"] / t, 2), "belirsiz %", round(100 * T.belirsiz / t, 2), "degerlendirilen %", round(100 * t / T.nokta, 1)); print(d.sinif.value_counts().to_dict(), d.olcut1.value_counts().to_dict(), d.olcut2.value_counts().to_dict())
k = ["il", "ad", "kayip_yuzde", "kayip_ha", "yeni_yesil_ha", "belirsiz", "degerlendirilen_yuzde", "veri_yetersiz_yuzde", "o1_yapay", "o2_erken", "o2_geri", "sinif"]
print(d.sort_values("kayip_yuzde", ascending=False)[k].to_string(index=False)); (CT / "ozet.json").write_text(json.dumps(dict(toplam={a: float(b) for a, b in T.items()}, iller=json.loads(d.to_json(orient="records"))), ensure_ascii=False), encoding="utf-8")
