"""Sehir Agaclari tanitim kareleri: bassiz Chrome, 1280x720 (Trafik Nabzi tn_kare2.py'den uyarlandi).
Kullanim: python video_kare.py URL KLASOR   ardindan: python video_yap.py KLASOR"""
import asyncio, base64, json, os, subprocess, sys
import aiohttp

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9357
URL, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ud = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "veri", "chrome_profil")
p = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={ud}", "--window-size=1280,720",
                      "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--no-first-run", "about:blank"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# (il, merkez gorunum, yakin nokta) - yakin nokta: il merkezinde en yogun 200 m hucre (paketle ciktisindan secildi)
SAHNE = os.environ.get("SA_SAHNE")
SAHNELER = json.loads(SAHNE) if SAHNE else [
    ["07", [30.7521, 36.9291], [30.7860, 36.9171]],
    ["61", [39.7184, 40.9832], [39.7404, 40.9599]],
    ["01", [35.3166, 37.0042], [35.3556, 37.0305]],
]


async def ana():
    async with aiohttp.ClientSession() as s:
        for _ in range(50):
            try:
                h = await (await s.get(f"http://127.0.0.1:{PORT}/json")).json(); break
            except Exception:
                await asyncio.sleep(0.3)
        ws_url = [x for x in h if x["type"] == "page"][0]["webSocketDebuggerUrl"]
        async with s.ws_connect(ws_url, max_msg_size=0) as ws:
            n = [0]

            async def cmd(m, **pr):
                n[0] += 1; i = n[0]; await ws.send_str(json.dumps({"id": i, "method": m, "params": pr}))
                async for msg in ws:
                    d = json.loads(msg.data)
                    if d.get("id") == i: return d

            async def ev(js):
                d = await cmd("Runtime.evaluate", expression=js, awaitPromise=True, returnByValue=True)
                return d.get("result", {}).get("result", {}).get("value")
            k = [0]

            async def kare(bekle=0.4, tekrar=1):
                await asyncio.sleep(bekle)
                await ev("new Promise(r=>{const f=()=>harita.loaded()?r(1):setTimeout(f,100);f()})")
                await ev("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                d = await cmd("Page.captureScreenshot", format="png")
                for _ in range(tekrar):
                    open(os.path.join(OUT, f"k{k[0]:04d}.png"), "wb").write(base64.b64decode(d["result"]["data"])); k[0] += 1

            async def kay(a, b, z0, z1, adim):  # a merkezinden b'ye, z0'dan z1'e yumusak gecis
                for t in range(1, adim + 1):
                    u = t / adim; u = u * u * (3 - 2 * u)
                    c = [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]; z = z0 + (z1 - z0) * u
                    await ev(f"harita.jumpTo({{center:{json.dumps(c)},zoom:{z},offset:[170,0]}})")
                    await kare(0.15, 1)

            await cmd("Page.enable"); await cmd("Runtime.enable")
            await cmd("Emulation.setDeviceMetricsOverride", width=1280, height=720, deviceScaleFactor=1, mobile=False)
            await cmd("Page.navigate", url=URL); await asyncio.sleep(3)
            await ev("new Promise(r=>{const f=()=>window.hazir?r(1):setTimeout(f,300);f()})"); await asyncio.sleep(3)
            for j, (il, merkez, yakin) in enumerate(SAHNELER):
                await ev(f'sec("{il}", false).then(()=>harita.jumpTo({{center:{json.dumps(merkez)},zoom:12.6,offset:[170,0]}}))')
                await kare(2.5, 14 if j == 0 else 10)
                await kay(merkez, yakin, 12.6, 16.3, 34)
                await kare(0.5, 10)
                if j == 0:  # bir agaca tiklama: bilgi kutusu
                    print("popup", await ev("""(()=>{const d=VERI['%s'];const c=harita.getCenter();let b=-1,bd=1e9;
                        for(let i=0;i<d.n;i++){const dx=d.lon[i]-c.lng,dy=d.lat[i]-c.lat,q=dx*dx+dy*dy;if(q<bd&&d.boy[i]>=8){bd=q;b=i}}
                        harita.jumpTo({center:[d.lon[b],d.lat[b]],zoom:17.2,offset:[170,0]});
                        pop.setLngLat([d.lon[b],d.lat[b]]).setHTML(`<b>Ağaç tepesi</b><br>Boy: ~${d.boy[b]} m<br>Taç çapı: ~${(d.tac[b]/10).toFixed(1)} m (kaba)<br><span style="color:#5d6b63">kanopi haritasından çıkarım</span>`).addTo(harita);
                        return d.boy[b]})()""" % il))
                    await kare(1.0, 18)
                    await ev("pop.remove()")
                # 3B ağaçlar: yakın noktada eğik bakış, kamera yavaşça döner, rüzgâr kareye bağlı (RZ_SABIT)
                if os.environ.get("SA_3B", "1") == "1":
                    b0 = -30 + 25 * j
                    await ev(f"gorunum(true, false).then(()=>harita.jumpTo({{center:{json.dumps(yakin)},zoom:17.3,pitch:64,bearing:{b0},offset:[170,0]}}))")
                    await asyncio.sleep(4)
                    for t in range(int(os.environ.get("SA_3B_KARE", "60"))):
                        await ev(f"(window.RZ_SABIT={t / 12:.4f}, harita.jumpTo({{center:{json.dumps(yakin)},zoom:{17.3 - t * 0.004:.4f},pitch:64,bearing:{b0 + t * 0.55:.3f},offset:[170,0]}}), harita.triggerRepaint())")
                        await kare(0.05 if t else 2.0, 1)
                    await ev("delete window.RZ_SABIT; gorunum(false, false).then(()=>harita.jumpTo({pitch:0,bearing:0}))")
                    await asyncio.sleep(1.5)
            print("kare", k[0])
try:
    asyncio.run(ana())
finally:
    p.terminate()
