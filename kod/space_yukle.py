"""web/ klasorunu statik Hugging Face Space olarak yukler: mvdelibas/sehir-agaclari."""
import shutil, sys, tempfile
from pathlib import Path
from huggingface_hub import HfApi

KOK = Path(__file__).resolve().parents[1]
DEPO = "mvdelibas/sehir-agaclari"

UST = """---
title: Şehir Ağaçları
emoji: 🌳
colorFrom: green
colorTo: yellow
sdk: static
pinned: false
license: odbl
short_description: 81 ilde kent ağaçları, 2B ve 3B; kanopi haritasından çıkarım
---

Türkiye'nin 81 ilindeki kentsel alanlarda ağaç tepesi noktaları: konum, tahmini boy, kaba taç çapı. Sürüm 2: Meta/WRI CHMv2, 17 milyon nokta.
**Kanopi yüksekliği haritasından çıkarım, tek tek ağaç ölçümü değil.** Küçük ve genç sokak ağaçlarının çoğu görünmez.
İki görünüm: 2B noktalar (boya ya da yeşil kaybına göre renk, OSM sınaması) ve 3B ağaçlar (sokak ölçeğinde, 3B binalarla; ağaç biçimi temsilî, tür bilinmiyor).
Yeşil kaybı: 2018-2020 yazından 2025-2026 yazına, 10 m çözünürlüklü Sentinel-2 görüntüsüyle. Yeşilin kaybını gösterir, tek tek kesilen ağacı değil.
Contains modified Copernicus Sentinel data 2018-2026.
3B ağaç modelleri: Quaternius, Stylized Nature MegaKit (CC0).
OSM ağaçlarıyla sınama, yöntem ve lisanslar: veri seti kartı https://huggingface.co/datasets/mvdelibas/tr-sehir-agaclari ,
kod https://github.com/mveyseldelibas/sehir-agaclari

*City Trees: tree-crown points in the urban areas of Turkey's 81 provinces, derived from the Meta/WRI canopy height map (CHMv2)
(not a measurement of individual trees). The green loss layer shows where green cover disappeared between 2018–2020 and 2025–2026 (Sentinel-2),
not the felling of single trees.*
"""


def main():
    api = HfApi()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        shutil.copytree(KOK / "web", t, dirs_exist_ok=True)
        (t / "README.md").write_text(UST, encoding="utf-8")
        api.create_repo(DEPO, repo_type="space", space_sdk="static", exist_ok=True,
                        private="--acik" not in sys.argv)
        api.upload_folder(folder_path=str(t), repo_id=DEPO, repo_type="space",
                          commit_message="Yeşil kaybı katmanı eklendi; nokta bilgi kutusunun hemen kapanması düzeltildi", delete_patterns=["veri/il/*.bin", "veri/durum/*.bin"])
    print("https://huggingface.co/spaces/" + DEPO)


if __name__ == "__main__":
    main()
