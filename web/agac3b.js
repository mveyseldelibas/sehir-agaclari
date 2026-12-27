// 3B ağaç katmanı: MapLibre özel katmanı (custom layer) içinde three.js ile örneklenmiş (instanced) ağaçlar.
// Ağaç biçimleri, rüzgâr ve taç gölgelemesi Türkiye 3B görüntüleyicisinden (turkiye-3b-goruntuleyici) alındı.
// Konum, boy ve taç çapı Şehir Ağaçları noktalarından gelir. TÜR BİLİNMİYOR: model, boy/taç oranına göre temsilî seçilir.
// Yakındaki ağaçlar Quaternius "Stylized Nature MegaKit" (CC0 1.0) glTF modelleriyle, uzaktakiler basit taç biçimleriyle çizilir.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { ruzgarUygula, RZ, RK, RS, TG } from "./ruzgar.js";

// taç biçimi (b): 0 yuvarlak, 1 oval, 2 konik, 3 dar konik, 4 çalı
const TUR = { 0: ["CommonTree_5", "CommonTree_3", "CommonTree_4"], 1: ["CommonTree_3", "CommonTree_4"],
  2: ["Pine_5", "Pine_4", "Pine_2"], 3: ["Pine_5", "Pine_4"], 4: ["Bush_Common", "Bush_Common_Flowers"] };
const TABAN = [2.2, 2.2, 0.8, 0.8, 2.2];   // biçim geometrisinin orijininin zeminden yüksekliği (rüzgâr gölgelendiricisi için)
const GUNES = new THREE.Vector3(-0.55, 1, 0.42).normalize();   // güneş yönü (x doğu, y yukarı, z güney): öğleden önce, güneydoğudan

export const AYAR = { ruzgar: true, gorunur: false, enAzZoom: 14.6 };

// biçim seçimi görüntüleyicideki kuralla aynı: uzun ve dar taç → dar konik, diğerleri konuma bağlı karışık yuvarlak/oval
export function bicim(lon, lat, h, r) {
  const s = Math.abs(Math.sin(lon * 12.9898e4 + lat * 78.233e4) * 43758.5453) % 1;
  return h >= 8 && h / Math.max(1, 2 * r) >= 2.2 ? 3 : s < 0.7 ? 0 : 1;
}

// Enlem/boylam -> harita merkezine göre metre (x doğu, z güney). MapLibre'nin kendi Merkator hesabıyla aynı olmalı:
// sabit "derece başına metre" katsayıları (111320 / 110540) merkezden 1 km uzakta ~6 m kaymaya yol açıyordu.
export function yerel(mc, s, lon, lat) {
  const my = (180 - (180 / Math.PI) * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360))) / 360;
  return [((180 + lon) / 360 - mc.x) / s, (my - mc.y) / s];
}

function kume(parca) {
  const p = [], n = [];
  for (const [x, y, z, r] of parca) { const q = new THREE.SphereGeometry(r, 9, 7).translate(x, y, z).toNonIndexed();
    p.push(...q.attributes.position.array); n.push(...q.attributes.normal.array); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(n, 3)); return g;
}

function golgeDokusu() {
  const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d");
  const g = x.createRadialGradient(32, 32, 2, 32, 32, 31); g.addColorStop(0, "rgba(0,0,0,1)"); g.addColorStop(0.55, "rgba(0,0,0,.65)"); g.addColorStop(1, "rgba(0,0,0,0)");
  x.fillStyle = g; x.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// kaynak(): yüklü il verileri dizisi [{ n, lon, lat, boy, tac }]
export function agac3bKatmani(harita, kaynak, { N = 60000, yakinN = 900, yakinM = 320, doga = "doga/" } = {}) {
  let r, sahne, kamera, M, golge, govde, tac, DOGA = null, kirli = true, merkez = null;
  const L = new THREE.Matrix4(), P = new THREE.Matrix4();
  const katman = {
    id: "agac3b", type: "custom", renderingMode: "3d",
    onAdd(map, gl) {
      r = new THREE.WebGLRenderer({ canvas: map.getCanvas(), context: gl, antialias: true });
      r.autoClear = false; r.outputColorSpace = THREE.SRGBColorSpace;
      sahne = new THREE.Scene(); kamera = new THREE.Camera();
      sahne.add(new THREE.HemisphereLight(0xe3eef7, 0x6f6a52, 1.35));
      const gun = new THREE.DirectionalLight(0xfff3df, 2.3); gun.position.copy(GUNES); sahne.add(gun);
      // uzak ağaçlar: görüntüleyicideki basit taç biçimleri
      const yap = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95 });
      const G = [kume([[0, 0.05, 0, 0.78], [0.42, -0.15, 0.2, 0.55], [-0.4, -0.1, -0.25, 0.58], [0.1, 0.4, -0.3, 0.5], [-0.2, -0.2, 0.42, 0.5]]),
        kume([[0, 0.2, 0, 0.62], [0.25, -0.25, 0.15, 0.52], [-0.22, -0.3, -0.18, 0.5], [0, 0.6, 0, 0.42]]),
        new THREE.ConeGeometry(1, 1, 12, 3), new THREE.ConeGeometry(1, 1, 10, 3),
        kume([[0, 0, 0, 0.7], [0.4, -0.2, 0.1, 0.5], [-0.35, -0.25, -0.15, 0.5]])];
      const c = new THREE.Color();
      tac = G.map((g, b) => { const m = new THREE.InstancedMesh(g, b ? yap.clone() : yap, N); const igne = b === 2 || b === 3;
        for (let i = 0; i < N; i++) m.setColorAt(i, c.setHSL(igne ? 0.33 + Math.random() * 0.03 : 0.22 + Math.random() * 0.07,
          igne ? 0.38 : 0.42 + Math.random() * 0.18, igne ? 0.1 + Math.random() * 0.04 : 0.14 + Math.random() * 0.07));
        ruzgarUygula(m.material, { taban: TABAN[b], yaprak: true }); return m; });
      govde = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1.25, 1, 6).translate(0, 0.5, 0),
        new THREE.MeshStandardMaterial({ color: 0x4a3a2c, roughness: 1 }), N);
      ruzgarUygula(govde.material, { taban: 0 });
      // yere düşen yumuşak gölge: güneşin tersine kaydırılmış bulanık leke (gölge haritası yerine; hızlı)
      golge = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2),
        new THREE.MeshBasicMaterial({ map: golgeDokusu(), color: 0x1d2a1f, transparent: true, opacity: 0.34, depthWrite: false }), N);
      for (const m of [...tac, govde, golge]) { m.count = 0; m.frustumCulled = false; sahne.add(m); }
      // yakın ağaçlar: CC0 glTF modelleri
      const Y = new GLTFLoader(), modeller = {};
      Promise.all([...new Set(Object.values(TUR).flat())].map(ad => Y.loadAsync(doga + ad + ".gltf").then(g => {
        g.scene.updateMatrixWorld(true); const parcalar = []; let ymax = 0, rmax = 0;
        g.scene.traverse(o => { if (!o.isMesh) return;
          const geo = o.geometry.clone().applyMatrix4(o.matrixWorld); geo.computeBoundingBox(); ymax = Math.max(ymax, geo.boundingBox.max.y);
          const m = o.material; if (m.map) m.map.anisotropy = 8;
          const yaprak = /Leaves|Leaf|Flowers/i.test(m.name);
          if (yaprak) { const bb = geo.boundingBox; rmax = Math.max(rmax, -bb.min.x, bb.max.x, -bb.min.z, bb.max.z); }
          if (yaprak) { m.transparent = false; m.alphaTest = 0.3; m.side = THREE.DoubleSide; m.roughness = 0.8; }
          ruzgarUygula(m, { yaprak });
          const im = new THREE.InstancedMesh(geo, m, yakinN); im.count = 0; im.frustumCulled = false;
          for (let i = 0; i < yakinN; i++) { const k = Math.random(); im.setColorAt(i, c.setRGB(0.82 + k * 0.18, 0.86 + Math.random() * 0.14, 0.72 + k * 0.2)); }
          sahne.add(im); parcalar.push(im); });
        modeller[ad] = { parcalar, h: ymax, r: rmax || ymax * 0.3, n: 0 }; })))
        .then(() => { DOGA = modeller; kirli = true; harita.triggerRepaint(); })
        .catch(e => console.warn("ağaç modelleri yüklenemedi; basit biçimler kullanılıyor", e));
      map.on("moveend", () => { kirli = true; map.triggerRepaint(); });
    },
    render(gl, matrix) {
      if (!AYAR.gorunur || harita.getZoom() < AYAR.enAzZoom) return;
      if (kirli) kur();
      if (!merkez) return;
      const m = matrix?.defaultProjectionData?.mainMatrix || matrix;   // MapLibre 4 / 5
      kamera.projectionMatrix = P.fromArray(m).multiply(L);
      RZ.value = window.RZ_SABIT ?? (performance.now() / 1000) % 3600; RK.value = AYAR.ruzgar ? 1 : 0; RS.value = 1; TG.value = 1;
      r.resetState(); r.render(sahne, kamera);
      if (AYAR.ruzgar && window.RZ_SABIT === undefined) harita.triggerRepaint();
    }
  };

  // görünen alandaki ağaçları örneklere yaz (kamera durunca). Koordinat: merkeze göre metre, x doğu, y yukarı, z güney.
  function kur() {
    kirli = false;
    const c = harita.getCenter(), b = harita.getBounds(), dx = (b.getEast() - b.getWest()) * 0.25, dy = (b.getNorth() - b.getSouth()) * 0.25;
    const W = b.getWest() - dx, E = b.getEast() + dx, S = b.getSouth() - dy, K = b.getNorth() + dy * 3;   // ufka doğru (kuzey değil, ekranın üstü) bol pay
    const mc = maplibregl.MercatorCoordinate.fromLngLat(c, 0), s = mc.meterInMercatorCoordinateUnits();
    L.makeTranslation(mc.x, mc.y, 0).scale(new THREE.Vector3(s, -s, s)).multiply(new THREE.Matrix4().makeRotationX(Math.PI / 2));
    merkez = c;
    // aday ağaçlar: kutu içinde, uzaklığa göre sıralı (en yakın N)
    const aday = []; for (const d of kaynak()) for (let i = 0; i < d.n; i++) { const lo = d.lon[i], la = d.lat[i];
      if (lo < W || lo > E || la < S || la > K) continue; const [x, z] = yerel(mc, s, lo, la); aday.push([x * x + z * z, d, i, x, z]); }
    if (aday.length > N) aday.sort((a, b) => a[0] - b[0]);
    const say = [0, 0, 0, 0, 0]; let ng = 0;
    if (DOGA) for (const md of Object.values(DOGA)) md.n = 0;
    const v = new THREE.Vector3(), q = new THREE.Quaternion(), sc = new THREE.Vector3(), mt = new THREE.Matrix4(), yuk = new THREE.Vector3(0, 1, 0);
    for (const [d2, d, i, x, z] of aday) { if (ng >= N) break;
      const lo = d.lon[i], la = d.lat[i], h = d.boy[i], rr = d.tac[i] / 20, bb = bicim(lo, la, h, rr);
      const H = Math.max(2, h), R = Math.max(0.8, Math.min(rr, H * 0.6));
      q.setFromAxisAngle(yuk, (lo * 1e5) % 6.28);
      // gölge lekesi: güneşin tersine, boya göre uzayan
      const gu = H * 0.42; sc.set(R * 2.3 + gu * 0.35, 1, R * 2.1); v.set(x - GUNES.x * gu, 0.04, z - GUNES.z * gu);
      mt.compose(v, new THREE.Quaternion(), sc); golge.setMatrixAt(ng, mt);
      if (DOGA && d2 < yakinM * yakinM) {
        const liste = TUR[bb], md = DOGA[liste[Math.floor(Math.abs(lo * 1e6 + la * 1e6)) % liste.length]];
        if (md && md.n < yakinN) { const k = Math.min(H, 25) / md.h;
          // taç genişliği veriden: model tacının yarıçapı R'ye eşitlenir (biçim bozulmasın diye boy ölçeğinin 0,6-1,7 katı)
          const kx = Math.min(Math.max(R / md.r, k * 0.6), k * 1.7);
          sc.set(kx, k, kx); v.set(x, -0.15, z); mt.compose(v, q, sc);
          for (const pp of md.parcalar) pp.setMatrixAt(md.n, mt); md.n++;
          govde.setMatrixAt(ng, mt.makeScale(0, 0, 0)); ng++; continue; } }
      const ch = bb === 2 || bb === 3 ? H * 0.8 : Math.min(H * 0.7, R * 1.8);
      sc.set(bb === 3 ? R * 0.6 : R, bb === 2 || bb === 3 ? ch : ch / 2, bb === 3 ? R * 0.6 : R);
      v.set(x, H - ch / 2, z); mt.compose(v, q, sc); tac[bb].setMatrixAt(say[bb]++, mt);
      const gh = H - ch * 0.7, gr = 0.08 + H * 0.012; sc.set(gr, gh, gr); v.set(x, 0, z); mt.compose(v, q, sc); govde.setMatrixAt(ng++, mt);
    }
    tac.forEach((m, b) => { m.count = say[b]; m.instanceMatrix.needsUpdate = true; });
    govde.count = ng; govde.instanceMatrix.needsUpdate = true; golge.count = ng; golge.instanceMatrix.needsUpdate = true;
    if (DOGA) for (const md of Object.values(DOGA)) for (const pp of md.parcalar) { pp.count = md.n; pp.instanceMatrix.needsUpdate = true; }
    katman.sayi = ng;
  }
  katman.yenile = () => { kirli = true; harita.triggerRepaint(); };
  return katman;
}
