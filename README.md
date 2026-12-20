# Şehir Ağaçları

Türkiye kentlerindeki ağaç tepeleri için açık bir nokta veri seti ve harita: 81 ilde 8.646.682 nokta, 15.646 km² kentsel alan. Her nokta için
konum, tahmini boy ve kaba taç çapı var. Her ilde ildeki bütün kentsel alanlar kapsanıyor.

> **Kanopi yüksekliği haritasından çıkarım, tek tek ağaç ölçümü değil.** Noktalar, Meta ve WRI'nin 1 m çözünürlüklü küresel kanopi
> yüksekliği haritasındaki (uydu görüntüsünden yapay zekâ ile tahmin edilmiş) yerel tepelerdir. Küçük ve genç sokak ağaçlarının çoğu
> görünmez; bitişik taçlar tek ağaç ya da birkaç ağaç sayılabilir. Tür bilgisi yok.

- Harita: https://huggingface.co/spaces/mvdelibas/sehir-agaclari (yerelde `python -m http.server -d web`). İki görünüm var:
  **2B noktalar** (boya göre renk, sınama paneli) ve **3B ağaçlar** (sokak ölçeğinde, 3B binalarla; `?g=3b`)
- Veri seti: https://huggingface.co/datasets/mvdelibas/tr-sehir-agaclari (il başına parquet)
- Aynı ağaçlar 3B şehir görünümünde: https://huggingface.co/spaces/mvdelibas/turkiye-3b-sehir-demo

![Şehir Ağaçları](https://huggingface.co/spaces/mvdelibas/sehir-agaclari/resolve/main/sehir-agaclari.gif)

## Ne var

| Sütun | Açıklama |
|---|---|
| `agac_id` | `il-sıra`, örn. `07-0000123` |
| `lon`, `lat` | WGS84, kanopi haritasındaki tepe pikselinin merkezi (~1,2 m piksel) |
| `boy_m` | Tepe pikselinin kanopi yüksekliği, tam metre. **Model tahmini**, ölçüm değil |
| `tac_cap_m` | Kaba taç çapı: en yakın komşu tepeye uzaklık, 16 piksel (~15 m) üst sınır ve `0,8 × boy + 2` kuralından küçük olanı. **Kural, ölçüm değil** |
| `rakim_m` | Zemin yüksekliği (Copernicus GLO-30) |
| `worldcover` | Noktadaki ESA WorldCover 2021 sınıfı (10 ağaç, 50 yapılaşmış…) |
| `il_kod`, `kapsam` | `kentsel`: ildeki bütün kentsel alanlar (bu sürümde bütün iller) |

**Kentsel alan:** ESA WorldCover 2021'de yapılaşmış sınıfın payı %25 ve üstü olan ~300 m hücreler; en az ~1 km² bitişik küme,
kenarlara ~300 m pay, il sınırı içinde (`kod/kent_maske.py`). Parklar ve kent ormanlarının kenarı içeride, büyük kent dışı ormanlar dışarıda kalır.

**Yöntem** (`kod/agac_cikar.py`, 3B atlasla aynı): kanopi yüksekliği + 0,4 m titreşim → Gauss yumuşatma (σ 1 piksel) → 7×7 piksel
(~8 m) penceresinde yerel en büyük → 3 m ve üstü tepeler. Bina tabanı (Microsoft ML + OSM) içine düşen tepeler çıkarılır: çatı ya da
çatıya sarkan taç, gövde konumu olamaz (81 ilde 350.767 nokta, %3,9).

**Kapsam:** 81 ilin hepsinde ildeki bütün kentsel alanlar. 10 ilde (01, 02, 05, 07, 08, 09, 10, 11, 12, 61) noktalar Türkiye 3B
atlasında aynı yöntemle daha önce çıkarılmıştı, kentsel maskeyle süzüldü. Diğer 71 ilde kanopi haritası yalnız kentsel satırlar için akış
hâlinde okundu (tahminen ~28 GB), ham raster diske yazılmadı.
Yeni okuyucu ile atlas aynı alanda karşılaştırıldı (Bilecik il merkezi): 11.368 ve 11.341 nokta, %86'sı 1,5 m içinde örtüşüyor, ortanca boy farkı 0.

## Sınama: OSM ağaçlarıyla

OSM'de tek tek işaretlenmiş `natural=tree` düğümleri (kentsel alan içinde) bağımsız bir karşılaştırma verir: yöntem OSM'yi hiç görmedi.
Bir OSM ağacının R metre içinde bir nokta varsa "eşleşti" sayılır. **Şans** sütunu aynı OSM ağaçlarını rastgele yöne 40–80 m kaydırıp
aynı ölçümü yapar: noktalar zaten sık olduğu için rastgele bir yer de bir noktaya yakın düşebilir, gerçek başarı ikisinin farkıdır.
OSM eksik olduğu için ters yönü, yani yanlış nokta oranını ölçmek mümkün değil.

<!-- TABLO -->
| İl | Kapsam | Kentsel km² | Nokta | Boy ortanca / %90 (m) | OSM ağacı | 5 m içinde (şans) | 10 m içinde (şans) | En yakına ortanca uzaklık (m) |
|---|---|---|---|---|---|---|---|---|
| 01 Adana | kentsel | 351 | 224.557 | 6 / 12 | 4.280 | %12 (%6) | %32 (%18) | 16,2 |
| 02 Adıyaman | kentsel | 84 | 33.272 | 6 / 12 | 216 | %3 (%1) | %8 (%3) | 76,0 |
| 03 Afyonkarahisar | kentsel | 267 | 89.834 | 6 / 11 | 557 | %28 (%8) | %64 (%22) | 7,7 |
| 04 Ağrı | kentsel | 77 | 35.109 | 7 / 13 | 15 | %13 (%7) | %67 (%33) | 7,5 |
| 05 Amasya | kentsel | 99 | 67.967 | 6 / 13 | 401 | %12 (%6) | %33 (%18) | 19,8 |
| 06 Ankara | kentsel | 956 | 435.913 | 6 / 11 | 15.179 | %10 (%4) | %25 (%14) | 23,5 |
| 07 Antalya | kentsel | 945 | 572.195 | 6 / 13 | 1.217 | %11 (%4) | %30 (%14) | 18,5 |
| 08 Artvin | kentsel | 24 | 21.385 | 7 / 15 | 7 | %29 (%0) | %57 (%0) | 8,7 |
| 09 Aydın | kentsel | 247 | 166.454 | 5 / 11 | 198 | %34 (%7) | %68 (%29) | 6,4 |
| 10 Balıkesir | kentsel | 335 | 246.631 | 6 / 11 | 42.179 | %13 (%6) | %35 (%19) | 15,9 |
| 11 Bilecik | kentsel | 69 | 45.539 | 6 / 12 | 54 | %39 (%4) | %67 (%17) | 6,7 |
| 12 Bingöl | kentsel | 29 | 19.452 | 6 / 11 | 148 | %22 (%6) | %57 (%26) | 8,3 |
| 13 Bitlis | kentsel | 30 | 21.591 | 6 / 11 | 231 | %19 (%4) | %37 (%10) | 78,8 |
| 14 Bolu | kentsel | 79 | 60.656 | 7 / 14 | 82 | %22 (%11) | %46 (%23) | 10,7 |
| 15 Burdur | kentsel | 104 | 73.336 | 6 / 11 | 80 | %22 (%12) | %61 (%30) | 8,4 |
| 16 Bursa | kentsel | 479 | 299.558 | 6 / 13 | 2.242 | %11 (%3) | %28 (%11) | 23,3 |
| 17 Çanakkale | kentsel | 147 | 82.001 | 6 / 12 | 3.977 | %21 (%5) | %46 (%19) | 11,0 |
| 18 Çankırı | kentsel | 49 | 23.469 | 6 / 11 | 317 | %27 (%11) | %59 (%33) | 8,2 |
| 19 Çorum | kentsel | 116 | 54.869 | 6 / 11 | 452 | %21 (%8) | %48 (%22) | 10,6 |
| 20 Denizli | kentsel | 280 | 167.699 | 6 / 11 | 322 | %13 (%5) | %32 (%17) | 16,2 |
| 21 Diyarbakır | kentsel | 202 | 70.588 | 6 / 11 | 1.221 | %22 (%7) | %48 (%21) | 10,5 |
| 22 Edirne | kentsel | 124 | 44.269 | 6 / 11 | 2.957 | %15 (%4) | %33 (%12) | 17,5 |
| 23 Elâzığ | kentsel | 95 | 40.093 | 6 / 10 | 901 | %40 (%7) | %75 (%26) | 6,1 |
| 24 Erzincan | kentsel | 73 | 44.433 | 6 / 11 | 236 | %37 (%14) | %75 (%39) | 6,5 |
| 25 Erzurum | kentsel | 112 | 39.899 | 7 / 11 | 135 | %24 (%10) | %54 (%33) | 9,0 |
| 26 Eskişehir | kentsel | 198 | 93.066 | 7 / 13 | 1.081 | %39 (%12) | %80 (%35) | 5,6 |
| 27 Gaziantep | kentsel | 277 | 85.253 | 6 / 11 | 46 | %24 (%0) | %46 (%15) | 10,5 |
| 28 Giresun | kentsel | 63 | 74.163 | 5 / 11 | 236 | %34 (%6) | %66 (%25) | 7,0 |
| 29 Gümüşhane | kentsel | 13 | 7.863 | 6 / 11 | 85 | %19 (%5) | %52 (%21) | 9,7 |
| 30 Hakkâri | kentsel | 27 | 9.603 | 6 / 12 | 10 | %10 (%0) | %40 (%30) | 13,0 |
| 31 Hatay | kentsel | 382 | 311.672 | 6 / 12 | 59 | %15 (%7) | %44 (%19) | 11,5 |
| 32 Isparta | kentsel | 116 | 81.174 | 6 / 10 | 415 | %22 (%10) | %40 (%27) | 12,9 |
| 33 Mersin | kentsel | 478 | 268.540 | 5 / 11 | 115 | %22 (%3) | %54 (%13) | 9,7 |
| 34 İstanbul | kentsel | 1.358 | 834.751 | 7 / 14 | 11.942 | %16 (%8) | %42 (%24) | 12,3 |
| 35 İzmir | kentsel | 866 | 415.183 | 6 / 13 | 5.492 | %14 (%3) | %28 (%10) | 22,6 |
| 36 Kars | kentsel | 70 | 25.948 | 7 / 13 | 15 | %27 (%7) | %87 (%13) | 5,5 |
| 37 Kastamonu | kentsel | 72 | 67.826 | 7 / 13 | 171 | %15 (%5) | %42 (%23) | 11,5 |
| 38 Kayseri | kentsel | 379 | 136.464 | 6 / 10 | 993 | %33 (%11) | %74 (%31) | 6,9 |
| 39 Kırklareli | kentsel | 109 | 44.340 | 6 / 11 | 840 | %24 (%6) | %45 (%20) | 13,0 |
| 40 Kırşehir | kentsel | 73 | 37.457 | 6 / 11 | 196 | %22 (%7) | %56 (%26) | 9,1 |
| 41 Kocaeli | kentsel | 440 | 319.891 | 6 / 13 | 3.710 | %21 (%7) | %47 (%22) | 11,0 |
| 42 Konya | kentsel | 723 | 241.943 | 6 / 10 | 1.266 | %10 (%2) | %24 (%10) | 39,5 |
| 43 Kütahya | kentsel | 109 | 53.049 | 6 / 12 | 117 | %39 (%16) | %82 (%47) | 6,3 |
| 44 Malatya | kentsel | 141 | 82.641 | 6 / 10 | 141 | %16 (%4) | %45 (%18) | 11,8 |
| 45 Manisa | kentsel | 276 | 138.138 | 5 / 12 | 765 | %11 (%4) | %30 (%12) | 24,1 |
| 46 Kahramanmaraş | kentsel | 219 | 113.554 | 6 / 12 | 108 | %26 (%6) | %70 (%32) | 7,1 |
| 47 Mardin | kentsel | 135 | 29.015 | 5 / 10 | 326 | %14 (%2) | %29 (%6) | 33,9 |
| 48 Muğla | kentsel | 317 | 232.121 | 5 / 12 | 914 | %12 (%5) | %35 (%16) | 15,6 |
| 49 Muş | kentsel | 43 | 23.774 | 7 / 12 | 38 | %45 (%13) | %87 (%37) | 5,5 |
| 50 Nevşehir | kentsel | 141 | 42.572 | 6 / 10 | 131 | %28 (%6) | %60 (%15) | 7,5 |
| 51 Niğde | kentsel | 129 | 37.662 | 6 / 11 | 96 | %27 (%3) | %57 (%19) | 8,9 |
| 52 Ordu | kentsel | 82 | 79.344 | 5 / 12 | 568 | %23 (%4) | %50 (%13) | 9,7 |
| 53 Rize | kentsel | 38 | 24.560 | 7 / 14 | 0 | – | – | – |
| 54 Sakarya | kentsel | 293 | 300.515 | 6 / 14 | 666 | %13 (%4) | %30 (%16) | 19,7 |
| 55 Samsun | kentsel | 227 | 143.520 | 7 / 14 | 718 | %17 (%4) | %37 (%14) | 15,4 |
| 56 Siirt | kentsel | 37 | 8.628 | 5 / 10 | 5 | %40 (%0) | %100 (%20) | 5,1 |
| 57 Sinop | kentsel | 50 | 37.690 | 9 / 17 | 39 | %20 (%5) | %33 (%13) | 19,3 |
| 58 Sivas | kentsel | 119 | 51.409 | 6 / 11 | 8.420 | %9 (%4) | %24 (%12) | 26,2 |
| 59 Tekirdağ | kentsel | 326 | 90.598 | 6 / 11 | 1.197 | %13 (%2) | %25 (%7) | 42,8 |
| 60 Tokat | kentsel | 119 | 90.051 | 7 / 12 | 419 | %21 (%6) | %58 (%23) | 9,0 |
| 61 Trabzon | kentsel | 114 | 115.948 | 5 / 12 | 142 | %24 (%8) | %45 (%22) | 13,1 |
| 62 Tunceli | kentsel | 13 | 9.465 | 6 / 10 | 51 | %47 (%6) | %69 (%20) | 5,4 |
| 63 Şanlıurfa | kentsel | 241 | 47.655 | 6 / 10 | 96 | %22 (%2) | %51 (%7) | 9,9 |
| 64 Uşak | kentsel | 90 | 33.694 | 5 / 10 | 57 | %30 (%9) | %61 (%19) | 7,6 |
| 65 Van | kentsel | 161 | 91.837 | 6 / 11 | 226 | %8 (%6) | %34 (%27) | 15,8 |
| 66 Yozgat | kentsel | 118 | 52.204 | 6 / 11 | 987 | %10 (%3) | %24 (%13) | 26,6 |
| 67 Zonguldak | kentsel | 109 | 110.314 | 8 / 15 | 13 | %54 (%0) | %92 (%31) | 4,9 |
| 68 Aksaray | kentsel | 162 | 46.168 | 6 / 11 | 9 | %67 (%0) | %100 (%0) | 3,5 |
| 69 Bayburt | kentsel | 11 | 2.629 | 7 / 13 | 24 | %29 (%0) | %62 (%4) | 7,6 |
| 70 Karaman | kentsel | 66 | 13.871 | 5 / 9 | 54 | %9 (%4) | %39 (%7) | 13,9 |
| 71 Kırıkkale | kentsel | 83 | 27.037 | 6 / 10 | 95 | %21 (%1) | %45 (%10) | 11,0 |
| 72 Batman | kentsel | 86 | 30.539 | 6 / 12 | 1.413 | %18 (%7) | %53 (%21) | 9,2 |
| 73 Şırnak | kentsel | 60 | 15.165 | 6 / 10 | 50 | %2 (%2) | %20 (%12) | 109,5 |
| 74 Bartın | kentsel | 32 | 28.645 | 7 / 14 | 71 | %21 (%3) | %51 (%8) | 9,8 |
| 75 Ardahan | kentsel | 21 | 5.809 | 7 / 15 | 53 | %55 (%4) | %85 (%23) | 4,5 |
| 76 Iğdır | kentsel | 41 | 28.483 | 6 / 11 | 0 | – | – | – |
| 77 Yalova | kentsel | 101 | 70.789 | 6 / 12 | 0 | – | – | – |
| 78 Karabük | kentsel | 58 | 61.036 | 6 / 12 | 11 | %55 (%9) | %73 (%18) | 3,7 |
| 79 Kilis | kentsel | 22 | 5.693 | 6 / 11 | 0 | – | – | – |
| 80 Osmaniye | kentsel | 114 | 86.815 | 6 / 13 | 141 | %11 (%5) | %33 (%16) | 16,8 |
| 81 Düzce | kentsel | 124 | 148.139 | 5 / 12 | 1.378 | %11 (%5) | %28 (%14) | 23,9 |
| **81 il toplam** | | 15.646 | 8.646.682 | | 123.815 | **%15 (%6)** | **%36 (%18)** | |
<!-- /TABLO -->

OSM ağacı 30'dan az olan illerde oranlar birkaç ağaca dayanır, tek başına okunmamalı.

Okuma:
- OSM'deki ağaçların yalnız %15'inin 5 m içinde bir nokta var; şans düzeyi %6 (10 m'de %36'ya karşı %18). Yani noktalar gerçek ağaçlarla ilişkili ama
  **tek tek sokak ağaçlarını yakalamıyor**. OSM'de işaretlenenlerin çoğu genç sokak ağacı (Amasya'da boy etiketlilerin ortancası 2 m);
  bunlar 1 m'lik, görüntüden tahmin edilmiş bulanık kanopi haritasında 3 m'lik tepe olarak görünmüyor. Kanopi haritasının dayandığı
  görüntüler de birkaç yıl eski, sonradan dikilenler yok.
- Seçici işaretlenmiş illerde (Kütahya, Eskişehir, Kayseri, Aydın, Bilecik) 10 m oranı %67–82'ye çıkıyor; büyük, eski ağaçlar daha iyi
  bulunuyor. Çok sayıda genç ağacın toplu işaretlendiği illerde (Balıkesir 42 bin, Ankara 15 bin, Sivas 8 bin OSM ağacı) oran düşük.
- **Boy:** OSM'de `height` etiketi olup 5 m içinde eşleşen 222 ağaçta (143'ü Kocaeli, 18 Nevşehir, 16 Bursa, 13 İstanbul, 10 Ankara, kalanı 6 ilde)
  ortalama mutlak fark 3,8 m, kanopi boyu OSM'den ortanca 1 m düşük, sıra ilişkisi (Spearman) 0,38. Küçük ve tek bölgeye yığılmış bir örnek;
  OSM boylarının nasıl ölçüldüğü de bilinmiyor. Erzurum'daki 960 boy etiketli ağaç kentsel alan dışında kaldığı için sınamaya girmedi.
  Kanopi haritasının kendi doğruluğu için kaynak makaleye bakın (Tolan ve ark. 2024: ayrılmış hava LiDAR'ına karşı ortalama mutlak hata 2,8 m; Türkiye için yayımlanmış ayrı bir ölçüm yok).
- **Taç çapı** bir kuraldır; çoğu noktada `0,8 × boy + 2` üst sınırına dayanıyor (ortanca 6–7 m). Görsel amaçlıdır.

Kullanım önerisi: kentin hangi mahallesinde ağaç örtüsü var/yok, büyük ağaçlar nerede, 3B şehir görselleştirmesi, gölge ve serinlik
çalışmalarına kaba girdi. **Ağaç envanteri, kesim/dikim kararı ya da sayım için kullanılmamalı.**

## Klasörler

- `kod/kent_maske.py`: il başına kentsel alan maskesi (WorldCover 2021)
- `kod/chm_plan.py`: hangi kanopi karesinden hangi satırların okunacağı (`SA_KAPSAM=merkez` ile yalnız en büyük kentsel küme)
- `kod/agac_cikar.py`: kanopi haritasını kentsel satırlar için akış hâlinde okur, tepeleri çıkarır (ham raster diske yazılmaz)
- `kod/atlas_suz.py`: Türkiye 3B atlasında daha önce aynı yöntemle çıkarılmış illerin kentsel noktaları
- `kod/osm_agac.py`, `kod/sina.py`: OSM `natural=tree` çıkarımı ve sınama (`veri/sinama.json`)
- `kod/paketle.py`: bina tabanı süzgeci, il başına parquet (`veri/agac/`) ve harita dosyaları (`web/veri/il/*.bin`)
- `web/`: tek sayfalık harita (MapLibre GL + deck.gl, OpenFreeMap altlığı)
- `web/agac3b.js`, `web/ruzgar.js`: 3B ağaç katmanı (MapLibre özel katmanında three.js, örneklenmiş ağaçlar). Ağaç biçimleri, rüzgâr ve taç
  gölgelemesi [Türkiye 3B görüntüleyicisinden](https://github.com/mveyseldelibas/turkiye-3b-goruntuleyici) alındı. Konum, boy ve taç çapı
  veriden gelir; **ağaç biçimi temsilîdir** (uzun ve dar taç → konik, diğerleri yuvarlak/oval), tür bilinmiyor. Yakın (~320 m) ağaçlar
  `web/doga/` altındaki CC0 modellerle, uzaktakiler basit taç biçimleriyle çizilir; yere düşen gölge güneş yönüne göre kaydırılmış yumuşak bir lekedir.
- `kod/hf_paket.py`, `kod/space_yukle.py`: veri seti kartı ve harita Space'i; `kod/ozet_yaz.py`: README tablosu
- `kod/surucu.sh`, `kod/sina_paketle.sh`: il il çıkarım ve paketleme (boş RAM eşikli); `kod/video_kare.py`, `kod/video_yap.py`: tanıtım videosu

Girdi kökü `SA_KAYNAK` ortam değişkeniyle verilir (WorldCover, il sınırları, bina tabanları ve zemin yüksekliği Türkiye 3B atlas çıktılarından okunur).

## Kaynaklar ve lisans

- Kanopi yüksekliği: Meta ve World Resources Institute (WRI), *High Resolution Canopy Height Maps* (2024), [AWS Open Data](https://registry.opendata.aws/dataforgood-fb-forests/), **CC BY 4.0**; kaynak görüntü © 2016 Maxar. Tolan ve ark. 2024, *Remote Sensing of Environment* 300:113888, doi:10.1016/j.rse.2023.113888
- Kentsel alan ve sınıf: © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium, CC BY 4.0
- Zemin yüksekliği: Copernicus DEM GLO-30, produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA
- Bina tabanları (süzgeç) ve il sınırları: Microsoft Global ML Building Footprints (ODbL) ve © OpenStreetMap katkıcıları (ODbL)
- Sınama: © OpenStreetMap katkıcıları (ODbL); OSM verisi yayımlanan noktalara karışmaz
- Altlık harita ve 3B binalar: [OpenFreeMap](https://openfreemap.org) (OpenMapTiles, © OpenStreetMap katkıcıları)
- 3B ağaç modelleri (yakın ağaçlar): Quaternius, *Stylized Nature MegaKit* (CC0 1.0), `web/doga/LISANS.md`

Veri seti **ODbL 1.0** (bina tabanı süzgeci ODbL veri kullandığı için), kod **MIT** lisanslıdır.

---

## English

**City Trees (Şehir Ağaçları)** is an open point dataset and map of tree crowns in Turkish cities: location, estimated height and a rough
crown diameter for each point.

> **Derived from a canopy height map, not a measurement of individual trees.** Points are local maxima of the 1 m global canopy height
> map by Meta and WRI (itself a model estimate from satellite imagery). Most small or young street trees are missed, and touching crowns
> may be merged or split. No species information.

**Method.** Urban areas are ~300 m cells where ESA WorldCover 2021 built-up share is at least 25 % (clusters of at least ~1 km², plus a ~300 m
margin). Within them the canopy height map is smoothed (Gaussian, σ = 1 px), local maxima in a 7×7 px (~8 m) window with height ≥ 3 m are kept,
and peaks that fall inside a building footprint (Microsoft ML + OSM) are dropped. Crown diameter is a rule (nearest-peak spacing,
capped at 16 px (~15 m) and `0.8 × height + 2`), not a measurement.

**Coverage.** 8,646,682 points in all urban areas of Turkey's 81 provinces (15,646 km²).

**Validation against OpenStreetMap `natural=tree` nodes** (never seen by the method). Across 81 provinces (123,815 OSM trees), 15 % have a
point within 5 m and 36 % within 10 m. A chance baseline (the same OSM trees shifted 40–80 m in a random direction) gives 6 % and 18 %.
So the points track real trees, but they do **not** capture individual street trees. Most mapped OSM trees are young street trees that do not
show up as 3 m peaks in a blurred, model-estimated 1 m canopy map from imagery that is several years old. For 222 matched OSM trees with a
`height` tag (143 of them in Kocaeli), the mean absolute height difference is 3.8 m, the canopy value is 1 m lower at the median, and the
rank correlation is 0.38: a small, regionally clustered sample. The canopy map authors report a mean absolute error of
2.8 m against held-out airborne LiDAR (Tolan et al. 2024); there is no published figure for Turkey.

**Map.** Two views: 2D points coloured by height (with the validation panel) and 3D trees at street scale with 3D buildings (`?g=3b`).
The 3D tree shapes, wind and crown shading come from the Turkey 3D viewer; position, height and crown width come from the data, but the
**tree form is representative** (tall, narrow crowns become conifers), not the species. Near trees use Quaternius CC0 models.

Good for: where a city has tree cover and where the large trees are, 3D city visualisation, rough input to shade and heat studies.
**Not for tree inventories, felling or planting decisions, or tree counts.**

**Sources and licence.** Canopy height: Meta and World Resources Institute (WRI), High Resolution Canopy Height Maps (2024), CC BY 4.0, source
imagery © 2016 Maxar (Tolan et al. 2024, RSE 300:113888). ESA WorldCover 2021 (CC BY 4.0). Copernicus DEM GLO-30. Building footprints:
Microsoft Global ML Building Footprints and © OpenStreetMap contributors (ODbL). Basemap: OpenFreeMap. Dataset: ODbL 1.0. Code: MIT.
