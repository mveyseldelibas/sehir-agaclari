#!/usr/bin/env bash
# 71 il CHM cikarimi. Kapsam SA_KAPSAM ile (bos: butun kentsel alan, "merkez": il merkezi kenti).
# Her il oncesi bos RAM >= 2 GB ve C: diskinde >= 5 GB bos alan beklenir. Gunluk: cagiran yonlendirir.
set -o pipefail
cd "$(dirname "$0")"
P=$( [ "${SA_KAPSAM:-}" = "merkez" ] && echo parca_merkez || echo parca )
ATLAS=" 01 02 05 07 08 09 10 11 12 61 "
for k in $(seq -w 1 81); do
  [[ "$ATLAS" == *" $k "* ]] && continue
  [ -f "../veri/$P/$k/BITTI" ] && continue
  while true; do
    f=$(powershell -NoProfile -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)"); f=${f//[^0-9]/}
    d=$(powershell -NoProfile -c "[int]((Get-PSDrive C).Free/1GB)"); d=${d//[^0-9]/}
    [ "${f:-0}" -ge 2048 ] && [ "${d:-0}" -ge 5 ] && break
    echo "$(date +%H:%M:%S) [$k] bos RAM ${f} MB, disk ${d} GB, bekleniyor"; sleep 60
  done
  if python agac_cikar.py "$k" 2>&1 | grep -v "PROJ:"; then touch "../veri/$P/$k/BITTI"; else echo "$(date +%H:%M:%S) [$k] HATA"; fi
done
echo "$(date +%H:%M:%S) SURUCU BITTI"
