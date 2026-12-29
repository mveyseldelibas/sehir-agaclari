"""81 il icin agac_cikar_v2.py: ayni anda SA_KOL il; her il oncesi bos RAM >= 2 GB, disk >= 5 GB beklenir. Biten iller atlanir."""
import ctypes, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from ortak import VERI

class M(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("y", ctypes.c_ulong)] + [(a, ctypes.c_ulonglong) for a in "abcdefg"]

def bos():
    m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.b / 2**30

kilit = Lock()
def is_(k):
    if (VERI / "ham_nokta" / f"il={k}.parquet").exists(): return
    with kilit:
        while bos() < 2 or shutil.disk_usage("C:/").free < 5 * 2**30:
            print(time.strftime("%H:%M:%S"), f"[{k}] bos RAM {bos():.1f} GB, bekleniyor", flush=True); time.sleep(30)
        time.sleep(3)
    for den in range(3):
        r = subprocess.run([sys.executable, "agac_cikar_v2.py", k], capture_output=True, text=True, encoding="utf-8", errors="replace")
        for s in r.stdout.splitlines(): print(s, flush=True)
        if r.returncode == 0: return
        print(f"[{k}] HATA {den + 1}: " + " ".join(r.stderr.strip().splitlines()[-1:])[:300], flush=True); time.sleep(20)

once = ["26", "38", "41"]
with ThreadPoolExecutor(int(os.environ.get("SA_KOL", "3"))) as h: list(h.map(is_, once + [k for k in (f"{i:02d}" for i in range(1, 82)) if k not in once]))
eksik = [f"{i:02d}" for i in range(1, 82) if not (VERI / "ham_nokta" / f"il={i:02d}.parquet").exists()]
print(time.strftime("%H:%M:%S"), "SURUCU BITTI, eksik:", eksik, flush=True); sys.exit(bool(eksik))
