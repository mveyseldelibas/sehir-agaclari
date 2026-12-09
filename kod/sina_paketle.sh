#!/usr/bin/env bash
# Yeni iller: sinama + paketleme, her il oncesi bos RAM >= 2 GB. Gunluk: veri/sina_paket.log
set -o pipefail
cd "$(dirname "$0")"
ATLAS=" 01 02 05 07 08 09 10 11 12 61 "
for k in $(seq -w 1 81); do
  while true; do
    f=$(powershell -NoProfile -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)"); f=${f//[^0-9]/}
    [ "${f:-0}" -ge 2048 ] && break
    echo "$(date +%H:%M:%S) [$k] bos RAM ${f} MB, bekleniyor"; sleep 60
  done
  [[ "$ATLAS" == *" $k "* ]] || python sina.py "$k" 2>&1 | grep -v "PROJ:" | cut -c1-300 || echo "[$k] SINA HATA"
  python paketle.py "$k" 2>&1 | grep -v "PROJ:" | cut -c1-200 || echo "[$k] PAKET HATA"
done
echo "$(date +%H:%M:%S) SINA PAKET BITTI"
