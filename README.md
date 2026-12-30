# Şehir Ağaçları

Türkiye kentlerindeki ağaç tepeleri için açık bir nokta veri seti ve harita: 81 ilde 16.967.389 nokta, 15.646 km² kentsel alan. Her nokta için
konum, tahmini boy, kaba taç çapı ve kaynak görüntünün çekim tarihi var. Her ilde ildeki bütün kentsel alanlar kapsanıyor.

> **Kanopi yüksekliği haritasından çıkarım, tek tek ağaç ölçümü değil.** Noktalar, Meta ve WRI'nin 1 m çözünürlüklü küresel kanopi
> yüksekliği haritasındaki (uydu görüntüsünden yapay zekâ ile tahmin edilmiş) yerel tepelerdir. Küçük ve genç sokak ağaçlarının çoğu
> görünmez; bitişik taçlar tek ağaç ya da birkaç ağaç sayılabilir. Tür bilgisi yok.

- Harita: https://huggingface.co/spaces/mvdelibas/sehir-agaclari (yerelde `python -m http.server -d web`). İki görünüm var:
  **2B noktalar** (boya ya da yeşil kaybına göre renk, sınama paneli; yeşil kaybı için `?d=1`) ve **3B ağaçlar** (sokak ölçeğinde, 3B binalarla; `?g=3b`)
- Veri seti: https://huggingface.co/datasets/mvdelibas/tr-sehir-agaclari (il başına parquet)
- Aynı ağaçlar 3B şehir görünümünde: https://huggingface.co/spaces/mvdelibas/turkiye-3b-sehir-demo

![Şehir Ağaçları](https://huggingface.co/spaces/mvdelibas/sehir-agaclari/resolve/main/sehir-agaclari.gif)

## Sürüm 2 (29.12.2026)

Kanopi haritasının ikinci sürümüne (CHMv2, 2026) geçildi. Aynı OSM ağaçlarında, yalnız yayımlanan noktalarla ölçülen fark:

| | Sürüm 1 (CHM v1) | Sürüm 2 (CHM v2) |
|---|---|---|
| Nokta | 8.646.682 | 16.967.389 |
| 5 m içinde (şans) | %15 (%5) | **%26 (%10)** |
| 10 m içinde (şans) | %35 (%17) | **%53 (%30)** |

En az 100 OSM ağacı olan 51 ilin 49'unda sürüm 2 önde, 37'sinde fark kesin (%95 güven aralığı sıfırın üstünde), kesin kötüleşen il yok
(`kod/kiyas_v1_v2.py`). Boy tahmini belirgin biçimde iyileşmedi: iki sürümün de bulduğu 149 boylu OSM ağacında ortalama hata 3,9 m'ye karşı 4,2 m.
**`agac_id` değerleri değişti**, sürüm 1 numaralarıyla eşleşmez. Yeni sütun: `goruntu_tarihi`.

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
| `goruntu_tarihi` | Kanopi haritasının o yerde kullandığı uydu görüntüsünün çekim tarihi. Bu tarihten sonra dikilen ya da kesilen ağaçlar yansımaz |

**Kentsel alan:** ESA WorldCover 2021'de yapılaşmış sınıfın payı %25 ve üstü olan ~300 m hücreler; en az ~1 km² bitişik küme,
kenarlara ~300 m pay, il sınırı içinde (`kod/kent_maske.py`). Parklar ve kent ormanlarının kenarı içeride, büyük kent dışı ormanlar dışarıda kalır.

**Yöntem** (`kod/agac_cikar_v2.py`): kanopi yüksekliği + 0,4 m titreşim → Gauss yumuşatma (σ 1 piksel) → 7×7 piksel
(~8 m) penceresinde yerel en büyük → 3 m ve üstü tepeler. Bina tabanı (Microsoft ML + OSM) içine düşen tepeler çıkarılır: çatı ya da
çatıya sarkan taç, gövde konumu olamaz (81 ilde 1.164.508 nokta, %6,4).

**Kapsam:** 81 ilin hepsinde ildeki bütün kentsel alanlar; bütün iller aynı okuyucuyla çıkarıldı.

## Sınama: OSM ağaçlarıyla

OSM'de tek tek işaretlenmiş `natural=tree` düğümleri (kentsel alan içinde) bağımsız bir karşılaştırma verir: yöntem OSM'yi hiç görmedi.
Bir OSM ağacının R metre içinde bir nokta varsa "eşleşti" sayılır. **Şans** sütunu aynı OSM ağaçlarını rastgele yöne 40–80 m kaydırıp
aynı ölçümü yapar: noktalar zaten sık olduğu için rastgele bir yer de bir noktaya yakın düşebilir, gerçek başarı ikisinin farkıdır.
OSM eksik olduğu için ters yönü, yani yanlış nokta oranını ölçmek mümkün değil.

<!-- TABLO -->
| İl | Kapsam | Kentsel km² | Nokta | Boy ortanca / %90 (m) | OSM ağacı | 5 m içinde (şans) | 10 m içinde (şans) | En yakına ortanca uzaklık (m) |
|---|---|---|---|---|---|---|---|---|
| 01 Adana | kentsel | 351 | 440.402 | 6 / 12 | 4.280 | %26 (%11) | %55 (%35) | 9,0 |
| 02 Adıyaman | kentsel | 84 | 91.551 | 6 / 12 | 216 | %17 (%3) | %35 (%18) | 14,9 |
| 03 Afyonkarahisar | kentsel | 267 | 182.864 | 6 / 10 | 557 | %41 (%12) | %77 (%32) | 6,1 |
| 04 Ağrı | kentsel | 77 | 50.543 | 9 / 16 | 15 | %20 (%13) | %87 (%33) | 6,8 |
| 05 Amasya | kentsel | 99 | 119.771 | 6 / 11 | 401 | %18 (%8) | %45 (%28) | 11,5 |
| 06 Ankara | kentsel | 956 | 876.242 | 6 / 10 | 15.179 | %24 (%9) | %44 (%26) | 12,0 |
| 07 Antalya | kentsel | 945 | 1.221.343 | 5 / 14 | 1.217 | %24 (%8) | %56 (%28) | 8,7 |
| 08 Artvin | kentsel | 24 | 42.994 | 7 / 16 | 7 | %57 (%0) | %86 (%29) | 4,4 |
| 09 Aydın | kentsel | 247 | 341.177 | 5 / 10 | 198 | %44 (%16) | %90 (%43) | 5,5 |
| 10 Balıkesir | kentsel | 335 | 476.026 | 5 / 10 | 42.179 | %23 (%12) | %52 (%32) | 9,5 |
| 11 Bilecik | kentsel | 69 | 84.520 | 6 / 12 | 54 | %44 (%4) | %68 (%35) | 5,7 |
| 12 Bingöl | kentsel | 29 | 32.500 | 6 / 12 | 148 | %30 (%18) | %70 (%46) | 6,7 |
| 13 Bitlis | kentsel | 30 | 37.104 | 7 / 13 | 231 | %24 (%6) | %42 (%14) | 30,8 |
| 14 Bolu | kentsel | 79 | 97.603 | 7 / 14 | 82 | %46 (%15) | %85 (%40) | 5,6 |
| 15 Burdur | kentsel | 104 | 140.964 | 6 / 12 | 80 | %45 (%20) | %79 (%48) | 5,6 |
| 16 Bursa | kentsel | 479 | 553.228 | 5 / 12 | 2.242 | %19 (%6) | %40 (%20) | 13,9 |
| 17 Çanakkale | kentsel | 147 | 150.012 | 5 / 12 | 3.977 | %31 (%9) | %62 (%28) | 7,5 |
| 18 Çankırı | kentsel | 49 | 40.596 | 6 / 12 | 317 | %35 (%15) | %72 (%50) | 6,4 |
| 19 Çorum | kentsel | 116 | 99.201 | 6 / 10 | 452 | %40 (%11) | %73 (%39) | 6,2 |
| 20 Denizli | kentsel | 280 | 345.928 | 6 / 11 | 322 | %26 (%11) | %53 (%32) | 9,3 |
| 21 Diyarbakır | kentsel | 202 | 137.466 | 6 / 10 | 1.221 | %30 (%12) | %70 (%33) | 7,0 |
| 22 Edirne | kentsel | 124 | 88.824 | 6 / 11 | 2.957 | %33 (%8) | %58 (%26) | 7,9 |
| 23 Elâzığ | kentsel | 95 | 91.284 | 6 / 10 | 901 | %52 (%10) | %86 (%32) | 4,8 |
| 24 Erzincan | kentsel | 73 | 65.832 | 7 / 11 | 236 | %48 (%16) | %89 (%51) | 5,1 |
| 25 Erzurum | kentsel | 112 | 69.072 | 7 / 13 | 135 | %47 (%19) | %83 (%48) | 5,4 |
| 26 Eskişehir | kentsel | 198 | 165.585 | 6 / 11 | 1.081 | %72 (%16) | %90 (%43) | 3,4 |
| 27 Gaziantep | kentsel | 277 | 199.642 | 6 / 12 | 46 | %37 (%13) | %78 (%30) | 5,9 |
| 28 Giresun | kentsel | 63 | 114.981 | 5 / 11 | 236 | %39 (%7) | %71 (%32) | 6,5 |
| 29 Gümüşhane | kentsel | 13 | 11.981 | 6 / 11 | 85 | %31 (%9) | %65 (%26) | 7,4 |
| 30 Hakkâri | kentsel | 27 | 17.172 | 7 / 13 | 10 | %30 (%10) | %80 (%40) | 6,3 |
| 31 Hatay | kentsel | 382 | 685.002 | 5 / 11 | 59 | %48 (%5) | %81 (%36) | 5,3 |
| 32 Isparta | kentsel | 116 | 165.593 | 6 / 11 | 415 | %34 (%12) | %60 (%38) | 7,6 |
| 33 Mersin | kentsel | 478 | 579.709 | 5 / 10 | 115 | %25 (%7) | %60 (%22) | 8,8 |
| 34 İstanbul | kentsel | 1.358 | 1.525.124 | 7 / 14 | 11.942 | %33 (%13) | %60 (%36) | 7,7 |
| 35 İzmir | kentsel | 866 | 987.839 | 5 / 11 | 5.492 | %26 (%8) | %50 (%24) | 9,9 |
| 36 Kars | kentsel | 70 | 37.998 | 8 / 15 | 15 | %67 (%7) | %93 (%47) | 4,2 |
| 37 Kastamonu | kentsel | 72 | 120.467 | 7 / 14 | 171 | %30 (%11) | %67 (%41) | 7,4 |
| 38 Kayseri | kentsel | 379 | 316.800 | 6 / 10 | 993 | %45 (%16) | %87 (%44) | 5,4 |
| 39 Kırklareli | kentsel | 109 | 79.390 | 6 / 12 | 840 | %38 (%9) | %67 (%32) | 6,4 |
| 40 Kırşehir | kentsel | 73 | 67.129 | 6 / 10 | 196 | %29 (%10) | %63 (%32) | 8,3 |
| 41 Kocaeli | kentsel | 440 | 533.364 | 6 / 13 | 3.710 | %25 (%9) | %53 (%26) | 9,3 |
| 42 Konya | kentsel | 723 | 537.293 | 6 / 10 | 1.266 | %17 (%7) | %36 (%21) | 19,0 |
| 43 Kütahya | kentsel | 109 | 109.120 | 6 / 11 | 117 | %39 (%29) | %88 (%68) | 5,7 |
| 44 Malatya | kentsel | 141 | 165.629 | 6 / 10 | 141 | %33 (%9) | %62 (%29) | 7,8 |
| 45 Manisa | kentsel | 276 | 316.821 | 5 / 11 | 765 | %22 (%6) | %49 (%21) | 10,3 |
| 46 Kahramanmaraş | kentsel | 219 | 234.278 | 6 / 12 | 108 | %53 (%12) | %82 (%41) | 4,6 |
| 47 Mardin | kentsel | 135 | 51.581 | 5 / 9 | 326 | %39 (%3) | %57 (%10) | 7,3 |
| 48 Muğla | kentsel | 317 | 478.390 | 5 / 12 | 914 | %29 (%10) | %61 (%33) | 8,0 |
| 49 Muş | kentsel | 43 | 35.307 | 8 / 15 | 38 | %66 (%21) | %95 (%40) | 3,6 |
| 50 Nevşehir | kentsel | 141 | 104.679 | 5 / 9 | 131 | %40 (%11) | %79 (%30) | 6,3 |
| 51 Niğde | kentsel | 129 | 90.628 | 6 / 10 | 96 | %49 (%7) | %78 (%31) | 5,3 |
| 52 Ordu | kentsel | 82 | 122.939 | 5 / 15 | 568 | %34 (%6) | %66 (%22) | 6,8 |
| 53 Rize | kentsel | 38 | 48.871 | 8 / 19 | 0 | – | – | – |
| 54 Sakarya | kentsel | 293 | 462.994 | 6 / 15 | 666 | %19 (%6) | %40 (%20) | 13,8 |
| 55 Samsun | kentsel | 227 | 245.512 | 7 / 16 | 718 | %27 (%8) | %54 (%22) | 9,0 |
| 56 Siirt | kentsel | 37 | 20.259 | 5 / 9 | 5 | %80 (%0) | %100 (%60) | 2,7 |
| 57 Sinop | kentsel | 50 | 72.224 | 9 / 16 | 39 | %38 (%5) | %72 (%18) | 6,4 |
| 58 Sivas | kentsel | 119 | 91.578 | 6 / 12 | 8.420 | %19 (%7) | %42 (%23) | 13,1 |
| 59 Tekirdağ | kentsel | 326 | 170.037 | 6 / 11 | 1.197 | %22 (%4) | %37 (%12) | 19,9 |
| 60 Tokat | kentsel | 119 | 160.528 | 6 / 13 | 419 | %36 (%12) | %74 (%35) | 6,4 |
| 61 Trabzon | kentsel | 114 | 209.413 | 5 / 13 | 142 | %34 (%10) | %56 (%31) | 9,1 |
| 62 Tunceli | kentsel | 13 | 15.807 | 6 / 10 | 51 | %59 (%10) | %84 (%29) | 4,2 |
| 63 Şanlıurfa | kentsel | 241 | 119.048 | 6 / 10 | 96 | %38 (%8) | %78 (%31) | 5,6 |
| 64 Uşak | kentsel | 90 | 78.198 | 6 / 10 | 57 | %47 (%7) | %86 (%19) | 5,1 |
| 65 Van | kentsel | 161 | 154.317 | 6 / 12 | 226 | %19 (%15) | %72 (%39) | 6,7 |
| 66 Yozgat | kentsel | 118 | 94.709 | 6 / 11 | 987 | %21 (%7) | %43 (%26) | 12,0 |
| 67 Zonguldak | kentsel | 109 | 217.341 | 7 / 16 | 13 | %62 (%38) | %85 (%69) | 3,9 |
| 68 Aksaray | kentsel | 162 | 94.810 | 6 / 9 | 9 | %44 (%33) | %100 (%56) | 5,2 |
| 69 Bayburt | kentsel | 11 | 4.575 | 7 / 15 | 24 | %33 (%4) | %75 (%29) | 6,3 |
| 70 Karaman | kentsel | 66 | 36.274 | 5 / 9 | 54 | %35 (%7) | %72 (%32) | 6,8 |
| 71 Kırıkkale | kentsel | 83 | 59.681 | 6 / 10 | 95 | %39 (%5) | %66 (%22) | 5,9 |
| 72 Batman | kentsel | 86 | 51.171 | 6 / 10 | 1.413 | %34 (%9) | %65 (%27) | 6,8 |
| 73 Şırnak | kentsel | 60 | 28.305 | 5 / 8 | 50 | %2 (%6) | %32 (%16) | 111,1 |
| 74 Bartın | kentsel | 32 | 51.432 | 8 / 17 | 71 | %22 (%10) | %58 (%27) | 7,7 |
| 75 Ardahan | kentsel | 21 | 8.568 | 7 / 15 | 53 | %74 (%8) | %94 (%28) | 3,5 |
| 76 Iğdır | kentsel | 41 | 42.111 | 7 / 14 | 0 | – | – | – |
| 77 Yalova | kentsel | 101 | 122.710 | 5 / 11 | 0 | – | – | – |
| 78 Karabük | kentsel | 58 | 124.622 | 7 / 12 | 11 | %55 (%9) | %64 (%55) | 4,4 |
| 79 Kilis | kentsel | 22 | 16.904 | 6 / 12 | 0 | – | – | – |
| 80 Osmaniye | kentsel | 114 | 178.109 | 6 / 13 | 141 | %26 (%12) | %69 (%30) | 7,4 |
| 81 Düzce | kentsel | 124 | 255.793 | 5 / 13 | 1.378 | %31 (%8) | %55 (%24) | 8,2 |
| **81 il toplam** | | 15.646 | 16.967.389 | | 123.815 | **%26 (%10)** | **%53 (%30)** | |
<!-- /TABLO -->

OSM ağacı 30'dan az olan illerde oranlar birkaç ağaca dayanır, tek başına okunmamalı.

Okuma:
- OSM'deki ağaçların %26'sının 5 m içinde bir nokta var; şans düzeyi %10 (10 m'de %53'e karşı %30). Yani noktalar gerçek ağaçlarla ilişkili ama
  **tek tek sokak ağaçlarını yakalamıyor**. OSM'de işaretlenenlerin çoğu genç sokak ağacı (Amasya'da boy etiketlilerin ortancası 2 m);
  bunlar 1 m'lik, görüntüden tahmin edilmiş bulanık kanopi haritasında 3 m'lik tepe olarak görünmüyor. Kanopi haritasının dayandığı
  görüntüler de birkaç yıl eski (noktaların %93'ü 2018–2020, çoğu 2019), sonradan dikilenler yok.
- Seçici işaretlenmiş illerde (Eskişehir, Aydın, Erzincan, Kütahya, Kayseri) 10 m oranı %87–90'a çıkıyor; büyük, eski ağaçlar daha iyi
  bulunuyor. Çok sayıda genç ağacın toplu işaretlendiği illerde (Balıkesir 42 bin, Ankara 15 bin, Sivas 8 bin OSM ağacı) oran düşük.
- **Boy:** OSM'de `height` etiketi olup 5 m içinde eşleşen 331 ağaçta (170'i Kocaeli, 33 İzmir, 26 Bursa, 22 Nevşehir, 20 İstanbul, kalanı 7 ilde)
  ortalama mutlak fark 3,4 m, sıra ilişkisi (Spearman) 0,57. Küçük ve tek bölgeye yığılmış bir örnek;
  OSM boylarının nasıl ölçüldüğü de bilinmiyor. Erzurum'daki 960 boy etiketli ağaç kentsel alan dışında kaldığı için sınamaya girmedi.
  Kanopi haritasının kendi doğruluğu için kaynak makaleye bakın (CHMv2, arXiv:2603.06382: ayrılmış hava LiDAR'ına karşı ortalama mutlak hata 3,0 m, aynı sınamada CHMv1 4,3 m; çok uzun ağaçlar hâlâ kısa tahmin ediliyor. Türkiye için yayımlanmış ayrı bir ölçüm yok).
- **Taç çapı** bir kuraldır; çoğu noktada `0,8 × boy + 2` üst sınırına dayanıyor (ortanca 6–7 m). Görsel amaçlıdır.

Kullanım önerisi: kentin hangi mahallesinde ağaç örtüsü var/yok, büyük ağaçlar nerede, 3B şehir görselleştirmesi, gölge ve serinlik
çalışmalarına kaba girdi. **Ağaç envanteri, kesim/dikim kararı ya da sayım için kullanılmamalı.**

## Yeşil kaybı katmanı

Haritada "Yeşil kaybı" rengi, noktanın çevresindeki 10 m'lik alanın 2018-2020 yazından 2025 ve 2026 yazına yeşilliğini kaybedip kaybetmediğini
gösterir (Sentinel-2, NDVI). **Yeşilin kaybını gösterir, tek tek kesilen ağacı değil.** Yeni dikilen ağaçlar görünmez.

- Kural: yılın en açık 8 günü iki ayrı yarıya bölünür; iki yarı da 2025 ve 2026'nın ikisinde kayıp demeli (yıl farkı düzeltildikten sonra düşüş ≥ 0,20,
  son NDVI < 0,40) ve leke en az 0,06 ha olmalı. Yalnız biri kayıp diyorsa ya da leke küçükse "belirsiz".
- Sonuç: noktaların %60'ı değerlendirilebildi; bunların %4,1'i yeşil kaybı (yaklaşık 6.100 ha), %2,8'i belirsiz.
- İç denetim: (1) ağaçlı yere yapay olarak ağaçsız yerin değerleri konunca kaybın en az %70'i yakalanmalı; (2) 2020-2021'de kayıp görünen yerlerin en çok %20'si
  sonradan yeniden yeşermiş olmalı. 69 ilde sorun yok (10'unda ikinci denetim için örnek az), 9 ilde biri, 3 ilde (Adıyaman, Kırşehir, Malatya) ikisi de kaldı;
  bu üç ilde oran verilmiyor. Sentinel-1 radarıyla ayrı kontrol 9 il merkezinin 8'inde geçti, Antalya'da kaldı.
- Tekrar: aynı ölçüm başka günlerin görüntüleriyle yapılınca kayıp noktalarının Malatya, Denizli ve Van'da %90-94'ü yine kayıp çıktı. Trabzon'da açık gün az
  olduğu için bu sınama tutmadı; az gözlemli noktalar bu yüzden "veri yetersiz" sayılıyor. **İl ve mahalle ölçeğinde okuyun, tek noktayı kanıt saymayın.**
- Sınır: kaybolan yeşil sökülmüş bir meyve bahçesi de olabilir. Rastgele 80 kayıp noktanın %8,8'i yıl boyu yeşil değildi (tek yıllık ürün ya da kuruyan ot
  olabilir); hâlâ yeşil noktalarda bu pay %6,2.
- Contains modified Copernicus Sentinel data 2018-2026.

## Klasörler

- `kod/kent_maske.py`: il başına kentsel alan maskesi (WorldCover 2021)
- `kod/chm_plan.py`: hangi kanopi karesinden hangi satırların okunacağı (`SA_KAPSAM=merkez` ile yalnız en büyük kentsel küme)
- `kod/agac_cikar_v2.py`, `kod/surucu_v2.py`: CHMv2'nin yalnız kentsel pencerelerini okur, tepeleri çıkarır (ham raster diske yazılmaz)
- `kod/goruntu_tarihi.py`: kaynak görüntülerin çekim tarihleri
- `kod/kiyas_v1_v2.py`, `kod/kiyas_ozet.py`: iki sürümün aynı OSM ağaçlarında karşılaştırması
- `kod/agac_cikar.py`: sürüm 1'in okuyucusu (CHM v1)
- `kod/atlas_suz.py`: Türkiye 3B atlasında daha önce aynı yöntemle çıkarılmış illerin kentsel noktaları
- `kod/osm_agac.py`, `kod/sina.py`: OSM `natural=tree` çıkarımı ve sınama (`veri/sinama.json`)
- `kod/paketle.py`: bina tabanı süzgeci, il başına parquet (`veri/agac/`) ve harita dosyaları (`web/veri/il/*.bin`)
- `kod/guncellik/`: yeşil kaybı katmanı. Sırayla `plan.py` (Sentinel-2 blok planı), `indir.py` (yaz ortanca NDVI'si), `cikar.py` (il il etiket ve iç denetim),
  `ozet.py`, `web.py` (harita dosyaları); `radar.py` Sentinel-1 kontrolü, `mevsim.py` yıl boyu yeşillik ölçümü
- `web/`: tek sayfalık harita (MapLibre GL + deck.gl, OpenFreeMap altlığı)
- `web/agac3b.js`, `web/ruzgar.js`: 3B ağaç katmanı (MapLibre özel katmanında three.js, örneklenmiş ağaçlar). Ağaç biçimleri, rüzgâr ve taç
  gölgelemesi [Türkiye 3B görüntüleyicisinden](https://github.com/mveyseldelibas/turkiye-3b-goruntuleyici) alındı. Konum, boy ve taç çapı
  veriden gelir; **ağaç biçimi temsilîdir** (uzun ve dar taç → konik, diğerleri yuvarlak/oval), tür bilinmiyor. Yakın (~320 m) ağaçlar
  `web/doga/` altındaki CC0 modellerle, uzaktakiler basit taç biçimleriyle çizilir; yere düşen gölge güneş yönüne göre kaydırılmış yumuşak bir lekedir.
- `kod/hf_paket.py`, `kod/space_yukle.py`: veri seti kartı ve harita Space'i; `kod/ozet_yaz.py`: README tablosu
- `kod/surucu.sh`, `kod/sina_paketle.sh`: il il çıkarım ve paketleme (boş RAM eşikli); `kod/video_kare.py`, `kod/video_yap.py`: tanıtım videosu

Girdi kökü `SA_KAYNAK` ortam değişkeniyle verilir (WorldCover, il sınırları, bina tabanları ve zemin yüksekliği Türkiye 3B atlas çıktılarından okunur).

## Kaynaklar ve lisans

- Yeşil kaybı: Contains modified Copernicus Sentinel data 2018-2026. Sentinel-2 L2A, [Earth Search](https://earth-search.aws.element84.com/v1) (AWS); Sentinel-1 RTC, Microsoft Planetary Computer
- Kanopi yüksekliği: Meta ve World Resources Institute (WRI), *Version 2 High Resolution Canopy Height Maps (CHMv2)* (2026), [AWS Open Data](https://registry.opendata.aws/dataforgood-fb-forestsv2/), **CC BY 4.0**; kaynak görüntü © 2016 Vantor (telif satırı; çekim tarihleri `goruntu_tarihi` sütununda). Yöntem: arXiv:2603.06382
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

**Coverage.** 16,967,389 points in all urban areas of Turkey's 81 provinces (15,646 km²).

**Validation against OpenStreetMap `natural=tree` nodes** (never seen by the method). Across 81 provinces (123,815 OSM trees), 26 % have a
point within 5 m and 53 % within 10 m. A chance baseline (the same OSM trees shifted 40–80 m in a random direction) gives 10 % and 30 %.
Version 1 of this dataset (built on CHM v1) reached 15 % (chance 5 %) and 35 % (17 %) on the same trees. Tree IDs changed in version 2.
So the points track real trees, but they do **not** capture individual street trees. Most mapped OSM trees are young street trees that do not
show up as 3 m peaks in a blurred, model-estimated 1 m canopy map from imagery that is several years old
(93 % of points use 2018–2020 images, mostly 2019; see the `goruntu_tarihi` column for the image date at each point). For 331 matched OSM trees with a
`height` tag (170 of them in Kocaeli), the mean absolute height difference is 3.4 m and the
rank correlation is 0.57: a small, regionally clustered sample. The canopy map authors report a mean absolute error of
3.0 m against held-out airborne LiDAR (arXiv:2603.06382); there is no published figure for Turkey.

**Map.** Two views: 2D points coloured by height (with the validation panel) and 3D trees at street scale with 3D buildings (`?g=3b`).
The 3D tree shapes, wind and crown shading come from the Turkey 3D viewer; position, height and crown width come from the data, but the
**tree form is representative** (tall, narrow crowns become conifers), not the species. Near trees use Quaternius CC0 models.

**Green loss layer** (`?d=1`). Colours each point by whether the 10 m area around it lost its greenness between the summers of 2018–2020 and those of
2025 and 2026 (Sentinel-2 NDVI). **It shows loss of green cover, not the felling of individual trees**, and newly planted trees do not appear.
A loss must be found in two separate sets of clear days, in both 2025 and 2026, and cover at least 0.06 ha. 60 % of points could be assessed;
4.1 % of those show green loss (about 6,100 ha) and 2.8 % are uncertain. Internal checks raised no problem in 69 provinces (in 10 of them one check had too few
samples), one check failed in 9, and both failed in 3 (Adıyaman, Kırşehir, Malatya), where no rate is shown. A separate Sentinel-1 radar check passed
in 8 of 9 city centres and failed in Antalya. Lost green can also be a removed orchard. Read it at province or neighbourhood scale; a single point is not evidence.

Good for: where a city has tree cover and where the large trees are, 3D city visualisation, rough input to shade and heat studies.
**Not for tree inventories, felling or planting decisions, or tree counts.**

**Sources and licence.** Green loss: contains modified Copernicus Sentinel data 2018–2026. Canopy height: Meta and World Resources Institute (WRI), Version 2 High Resolution Canopy Height Maps (CHMv2, 2026), CC BY 4.0, source
imagery © 2016 Vantor (arXiv:2603.06382). ESA WorldCover 2021 (CC BY 4.0). Copernicus DEM GLO-30. Building footprints:
Microsoft Global ML Building Footprints and © OpenStreetMap contributors (ODbL). Basemap: OpenFreeMap. Dataset: ODbL 1.0. Code: MIT.
