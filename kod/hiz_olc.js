// Tek karenin cizim suresi: redraw + readPixels (GPU bitene kadar bekler), ekran yenilemesinden bagimsiz.
window.olc2 = async () => {
  const bek = ms => new Promise(r => setTimeout(r, ms)); const o = {};
  while (!window.hazir) await bek(50);
  const gl = harita.painter.context.gl, px = new Uint8Array(4);
  for (const z of [9.6, 11, 13, 16]) {
    harita.jumpTo({ center: [29.0, 41.05], zoom: z, pitch: 0 }); await bek(z < 10 ? 3500 : 1500);
    const s = []; for (let i = 0; i < 40; i++) { harita.jumpTo({ center: [29.0 + (i % 5) * 1e-4, 41.05] }); const t = performance.now(); harita.redraw(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); s.push(performance.now() - t); }
    s.sort((a, b) => a - b); o["z" + z] = [+s[20].toFixed(1), +s[37].toFixed(1)];
  }
  o.n = Object.values(VERI).reduce((a, d) => a + d.n, 0); return JSON.stringify(o);
};
