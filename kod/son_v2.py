"""Nokta cikarimi biten her il icin: sina.py (bina suzgeci + OSM) -> paketle.py -> kiyas_v1_v2.py. Bos RAM >= 2 GB beklenir."""
import subprocess, sys, time
from ortak import VERI
from surucu_ortak import bos
k81 = [f"{i:02d}" for i in range(1, 82)]; hatali = {}
bitti = lambda k: (VERI / "kiyas" / f"{k}.json").exists() and (VERI / "agac" / f"il={k}.parquet").exists()
while True:
    kalan = [k for k in k81 if not bitti(k) and hatali.get(k, 0) < 2]
    if not kalan: break
    haz = [k for k in kalan if (VERI / "ham_nokta" / f"il={k}.parquet").exists()]
    if not haz:
        if "SURUCU BITTI" in (VERI / "surucu.log").read_text(encoding="utf-8", errors="replace"): break
        time.sleep(10); continue
    k = haz[0]
    while bos() < 2: time.sleep(15)
    for b in ("sina.py", "paketle.py", "kiyas_v1_v2.py"):
        r = subprocess.run([sys.executable, b, k], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode: hatali[k] = hatali.get(k, 0) + 1; print(k, b, "HATA", " ".join(r.stderr.strip().splitlines()[-2:])[:300], flush=True); break
    else: print(time.strftime("%H:%M:%S"), r.stdout.strip()[:700], flush=True)
print("SON BITTI", sum(map(bitti, k81)), "il, hatali:", hatali, flush=True)
