"""HF veri seti klasoru: hf/data/<il>.parquet + hf/README.md (kart, ozet ve sinama dosyalarindan uretilir) + ornek gorsel.
Yukleme: python hf_paket.py --yukle   (depo 08.12.2026'dan beri sahip onayiyla herkese acik)"""
import json, shutil, sys

from ortak import *

HF = KOK / "hf"; (HF / "data").mkdir(parents=True, exist_ok=True)
DEPO = "mvdelibas/tr-sehir-agaclari"
OZ = json.loads((VERI / "ozet.json").read_text(encoding="utf-8"))
S = json.loads((VERI / "sinama.json").read_text())
n_top = sum(v["n"] for v in OZ.values())
km_top = sum(v["kent_km2"] for v in OZ.values())
osm = sum(S[k]["osm_agac"] for k in OZ if k in S)
def agir(m): return sum(S[k][m] * S[k]["osm_agac"] for k in OZ if S.get(k, {}).get("osm_agac")) / osm
t = lambda x: f"{x:,}".replace(",", ".")
yuzde = lambda x: f"%{round(x * 100)}"
yz_en = lambda x: f"{round(x * 100)} %"
TOP = json.loads((VERI / "toplu.json").read_text(encoding="utf-8"))
satir = "\n".join(
    f"| {k} {v['ad']} | {v['kapsam']} | {t(round(v['kent_km2']))} | {t(v['n'])} | {v['boy_ortanca']:.0f} / {v['boy_p90']:.0f} | "
    f"{t(S[k]['osm_agac'])} | {yuzde(S[k]['eslesme_5m'])} ({yuzde(S[k]['sans_5m'])}) | {yuzde(S[k]['eslesme_10m'])} ({yuzde(S[k]['sans_10m'])}) |"
    if S.get(k, {}).get("osm_agac") else
    f"| {k} {v['ad']} | {v['kapsam']} | {t(round(v['kent_km2']))} | {t(v['n'])} | {v['boy_ortanca']:.0f} / {v['boy_p90']:.0f} | 0 | – | – |"
    for k, v in OZ.items())
boy_tr = boy_en = ""
B = TOP.get("boy") or {}
if B.get("n"):
    v1 = lambda x: f"{x:.1f}".replace(".", ",")
    _il = sorted(B.get("il", {}).items(), key=lambda kv: -kv[1])[:3]
    dag_tr = ", ".join(f"{OZ[k]['ad']} {n}" for k, n in _il)
    dag_en = ", ".join(f"{OZ[k]['ad']} {n}" for k, n in _il)
    boy_tr = (f"\n**Boy:** OSM'de `height` etiketi olup 5 m içinde eşleşen {t(B['n'])} ağaçta (en çok: {dag_tr}) ortalama mutlak fark {v1(B['mae'])} m, "
              f"Spearman {f"{B['spearman']:.2f}".replace(".", ",")}. Küçük ve bölgesel bir örnek.\n")
    boy_en = (f" For {t(B['n'])} matched OSM trees with a `height` tag (largest shares: {dag_en}), the mean absolute height difference is {B['mae']:.1f} m "
              f"(Spearman {B['spearman']:.2f}); a small, regional sample.")

yil = {}
for v in OZ.values():
    for y, p in v["goruntu_yil"].items(): yil[y] = yil.get(y, 0) + p * (1 - v["goruntu_yok"]) * v["n"] / n_top
yil = {y: p for y, p in sorted(yil.items()) if p >= 0.005}
yil_tr = ", ".join(f"{y} {yuzde(p)}" for y, p in yil.items()); yil_en = ", ".join(f"{y}: {yz_en(p)}" for y, p in yil.items())

KART = f"""---
license: odbl
language:
- tr
- en
pretty_name: Şehir Ağaçları (City Trees of Turkey)
tags:
- geospatial
- trees
- urban-forestry
- canopy-height
- turkey
- gis
size_categories:
- 10M<n<100M
configs:
- config_name: default
  data_files: data/*.parquet
---

# Şehir Ağaçları

Türkiye kentlerinde ağaç tepeleri: {len(OZ)} il, {t(n_top)} nokta, her ilde bütün kentsel alanlar. Her noktada konum, tahmini boy, kaba taç çapı ve kaynak görüntünün çekim tarihi var. Dosyalar il başına (`data/07.parquet` Antalya gibi).

Harita (2B noktalar ve 3B ağaçlar): https://huggingface.co/spaces/mvdelibas/sehir-agaclari · kod ve sınama: https://github.com/mveyseldelibas/sehir-agaclari

> **Kanopi yüksekliği haritasından çıkarım, tek tek ağaç ölçümü değil.** Noktalar Meta ve WRI'nin 1 m kanopi yüksekliği haritasındaki
> (CHMv2, uydu görüntüsünden model tahmini) yerel tepelerdir. Küçük ve genç sokak ağaçlarının çoğu görünmez, bitişik taçlar birleşebilir ya da bölünebilir. Tür bilgisi yok.

**Sürüm 2 (29.12.2026):** kanopi haritasının ikinci sürümüne geçildi. Aynı OSM ağaçlarında 5 m içinde nokta bulma oranı %15'ten (şans %5) %26'ya (şans %10),
10 m'de %35'ten (%17) %53'e (%30) çıktı; nokta sayısı 8,6 milyondan 17 milyona. Boy tahmini belirgin biçimde iyileşmedi.
**`agac_id` değerleri değişti**, sürüm 1 ile eşleşmez. Sürüm 1: bu deponun `v1` etiketi (`revision="v1"`).

| Sütun | Açıklama |
|---|---|
| `agac_id` | `il-sıra` |
| `lon`, `lat` | WGS84, tepe pikselinin merkezi (~1,2 m piksel) |
| `boy_m` | kanopi yüksekliği, tam metre (**model tahmini**) |
| `tac_cap_m` | kaba taç çapı: komşu tepeye uzaklık, ~15 m ve `0,8 × boy + 2` sınırlarından küçüğü (**kural, ölçüm değil**) |
| `rakim_m` | zemin yüksekliği, Copernicus GLO-30 |
| `worldcover` | ESA WorldCover 2021 sınıfı |
| `il_kod`, `kapsam` | `kentsel`: ildeki bütün kentsel alanlar (bu sürümde bütün iller) |
| `goruntu_tarihi` | o yerde kullanılan uydu görüntüsünün çekim tarihi; sonrasında dikilen ya da kesilen ağaçlar yansımaz |

Görüntü yılları (noktaların payı): {yil_tr}.

Kentsel alan: WorldCover 2021'de yapılaşmış payı %25 ve üstü olan ~300 m hücreler (en az ~1 km² küme, ~300 m kenar payı).
Yöntem: Gauss yumuşatma (σ 1 piksel), 7×7 piksel yerel en büyük, 3 m ve üstü tepeler; bina tabanı (Microsoft ML + OSM) içine düşen tepeler çıkarıldı.

## Sınama (OSM `natural=tree`, yöntem OSM'yi görmedi)

Bir OSM ağacının 5 ya da 10 m içinde nokta varsa eşleşti sayılır. Parantez içi şans düzeyi: aynı OSM ağaçları rastgele yöne 40–80 m kaydırılınca.
OSM eksik olduğundan yanlış nokta oranı ölçülemez. Toplam {t(osm)} OSM ağacında 5 m içinde {yuzde(agir('eslesme_5m'))} (şans {yuzde(agir('sans_5m'))}),
10 m içinde {yuzde(agir('eslesme_10m'))} (şans {yuzde(agir('sans_10m'))}). Yani noktalar gerçek ağaçlarla ilişkili ama tek tek sokak ağaçlarını yakalamıyor:
OSM'de işaretlenenlerin çoğu genç sokak ağacı, 1 m'lik bulanık kanopi haritasında 3 m'lik tepe olarak görünmüyor.
{boy_tr}Kanopi haritasının yazarları ayrılmış hava LiDAR'ına karşı 3,0 m ortalama mutlak hata bildiriyor (Türkiye için ayrı ölçüm yok).

| İl | Kapsam | Kentsel km² | Nokta | Boy ortanca / %90 (m) | OSM ağacı | 5 m (şans) | 10 m (şans) |
|---|---|---|---|---|---|---|---|
{satir}

Uygun kullanım: mahallelerde ağaç örtüsü, büyük ağaçların yeri, 3B şehir görselleştirmesi, gölge/serinlik çalışmalarına kaba girdi.
**Ağaç envanteri, kesim/dikim kararı ya da ağaç sayımı için kullanılmamalı.**

Kod ve yöntem: https://github.com/mveyseldelibas/sehir-agaclari

## English

Tree-crown points for {len(OZ)} Turkish provinces ({n_top:,} points, all urban areas of every province), with location, estimated height and a rough crown
diameter. **Derived from a canopy height map, not a measurement of individual trees.** Points are local maxima (≥ 3 m, 7×7 px window after
Gaussian smoothing) of the 1 m canopy height map (CHMv2) by Meta and WRI, inside urban areas defined from ESA WorldCover 2021; peaks inside building
footprints are removed. Crown diameter is a rule, not a measurement. Against OpenStreetMap `natural=tree` nodes ({osm:,} trees), {yz_en(agir('eslesme_5m'))}
have a point within 5 m and {yz_en(agir('eslesme_10m'))} within 10 m, versus {yz_en(agir('sans_5m'))} and {yz_en(agir('sans_10m'))} for randomly shifted locations: the points follow real
tree cover but miss most individual street trees.{boy_en} Not for tree inventories or counts.
Version 2 (29 Dec 2026) moved from CHM v1 to CHMv2: on the same trees version 1 reached 15 % (chance 5 %) within 5 m and 35 % (17 %) within 10 m.
Tree IDs changed; version 1 stays available as `revision="v1"`. `goruntu_tarihi` is the acquisition date of the source image at each point ({yil_en}).

## Kaynaklar / Sources

- Canopy height: Meta and World Resources Institute (WRI), Version 2 High Resolution Canopy Height Maps (CHMv2, 2026), CC BY 4.0, https://registry.opendata.aws/dataforgood-fb-forestsv2/ ; source imagery © 2016 Vantor (copyright line; see `goruntu_tarihi` for acquisition dates). arXiv:2603.06382
- © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium (CC BY 4.0)
- Copernicus DEM GLO-30: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA
- Building footprints (filter) and province boundaries: Microsoft Global ML Building Footprints (ODbL) and © OpenStreetMap contributors (ODbL)
- Validation: © OpenStreetMap contributors (ODbL); no OSM data is included in the points

Licence: ODbL 1.0.
"""

if __name__ == "__main__":
    for f in (HF / "data").glob("*.parquet"): f.unlink()
    for k in OZ: shutil.copy2(AGAC / f"il={k}.parquet", HF / "data" / f"{k}.parquet")
    g = KOK / "web" / "sehir-agaclari.gif"
    if g.exists(): shutil.copy2(g, HF / "sehir-agaclari.gif"); KART = KART.replace("# Şehir Ağaçları\n", "# Şehir Ağaçları\n\n![Şehir Ağaçları](sehir-agaclari.gif)\n*(Görsel sürüm 1 ile çekildi.)*\n", 1)
    (HF / "README.md").write_text(KART, encoding="utf-8")
    print("kart yazildi;", len(OZ), "il", n_top, "nokta")
    if "--yukle" in sys.argv:
        from huggingface_hub import HfApi
        api = HfApi()
        if "v1" not in [r.name for r in api.list_repo_refs(DEPO, repo_type="dataset").tags]: api.create_tag(DEPO, tag="v1", repo_type="dataset", tag_message="CHM v1")
        api.upload_folder(repo_id=DEPO, repo_type="dataset", folder_path=str(HF), delete_patterns=["data/*.parquet"],
                          commit_message="Sürüm 2: CHMv2 ile 17 M nokta, görüntü tarihi sütunu")
        print("yuklendi:", DEPO, "private =", api.repo_info(DEPO, repo_type="dataset").private)
