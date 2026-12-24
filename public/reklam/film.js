// Kurgu: sahne sırası, yazılar ve tek karenin çizimi. render(t) aynı t için hep aynı kareyi verir.
import * as THREE from 'three';
import { Post, smooth, outExpo } from './core.js';
import * as S from './scenes.js';

export const DURATION = 33;
const CUTS = [[0, S.touch], [4, S.shaft], [8, S.machine], [12, S.assembly], [16, S.city], [23, S.arrival], [26, S.finale]];
const TITLES = [
  [.7, 3.75, 'Her yükseliş', 'bir dokunuşla başlar.'],
  [4.5, 7.7, 'Hızla', 'yol alır.'],
  [8.5, 11.75, 'Güçle', 'hareket eder.'],
  [12.5, 15.75, 'Titizlikle', 'kurulur.'],
  [17.2, 22.3, 'Ve şehir', 'ayaklarınızın altında.'],
];

export function createFilm(canvas, w, h, { samples = 1, msaa = 4, fps = 24 } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(w, h, false); renderer.shadowMap.enabled = true; renderer.localClippingEnabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const post = new Post(renderer, w, h, msaa), shots = [], right = new THREE.Vector3(), upv = new THREE.Vector3(), aspect = w / h;
  const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = i / b | 0; } return r; };
  const shot = (i) => shots[i] ||= CUTS[i][1](renderer);
  function render(t) {
    let i = CUTS.length - 1; while (t < CUTS[i][0]) i--;
    const s = shot(i), c = s.camera, t0 = t - CUTS[i][0]; let look;
    const base = s.fov ||= c.fov; c.aspect = aspect;
    if (aspect < 1 && s.portrait !== 1) c.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(base / 2)) * s.portrait));
    post.begin();
    for (let n = 0; n < samples; n++) {
      look = s.update(t0 + (n + .5) / samples * (samples > 1 ? .55 / fps : 0), aspect);
      if (s.upv) c.up.copy(s.upv); c.lookAt(s.target);
      if (samples > 1 && s.focus && s.aperture) { // ince mercek: odak düzlemi sabit kalır
        right.setFromMatrixColumn(c.matrixWorld.compose(c.position, c.quaternion, c.scale), 0); upv.setFromMatrixColumn(c.matrixWorld, 1);
        const a = n * 2.39996, rad = Math.sqrt((n + .5) / samples) * s.aperture, d = c.position.distanceTo(s.focus), q = c.quaternion.clone();
        c.position.addScaledVector(right, Math.cos(a) * rad).addScaledVector(upv, Math.sin(a) * rad); c.quaternion.copy(q);
        c.rotateY(Math.atan(Math.cos(a) * rad / d)); c.rotateX(-Math.atan(Math.sin(a) * rad / d));
      }
      if (samples > 1) c.setViewOffset(w, h, halton(n + 1, 2) - .5, halton(n + 1, 3) - .5, w, h); else c.clearViewOffset();
      c.updateProjectionMatrix(); c.updateMatrixWorld();
      post.sample(s.scene, c, 1 / samples);
    }
    post.end(look, t);
  }
  return { render, renderer, warm: () => CUTS.forEach((_, i) => shot(i)), dispose: () => renderer.dispose() };
}

export function drawTitles(g, w, h, t) {
  g.clearRect(0, 0, w, h); const tall = w < h, m = Math.min(w, h), x = w * .07;
  g.textBaseline = 'alphabetic'; g.shadowColor = 'rgba(0,8,20,.55)';
  for (const [a, b, l1, l2] of TITLES) {
    if (t < a || t > b) continue; const size = m * (tall ? .082 : .074), y = h * (tall ? .8 : .86);
    [[l1, 600, 0], [l2, 300, .22]].forEach(([s, wt, d], i) => {
      const k = outExpo(a + d, a + d + .9, t), o = smooth(a + d, a + d + .4, t) * (1 - smooth(b - .3, b, t));
      g.globalAlpha = o; g.shadowBlur = m * .03; g.fillStyle = '#fff'; g.font = `${wt} ${size}px Sora, sans-serif`; g.letterSpacing = `${-size * .02}px`; g.textAlign = 'left'; g.fillText(s, x, y + i * size * 1.18 + (1 - k) * size * .6);
    });
  }
  const o = smooth(30, 30.8, t) * (1 - smooth(32.55, 33, t));
  if (o > 0) { g.shadowBlur = 0; g.shadowColor = 'transparent'; g.globalAlpha = o; g.fillStyle = '#23405f'; g.textAlign = 'center'; const size = m * (tall ? .062 : .058); g.font = `300 ${size}px Sora, sans-serif`; g.letterSpacing = '0px'; g.fillText('Güvenle yükselin.', w / 2, h * (tall ? .77 : .82) + (1 - outExpo(30, 31, t)) * size * .5); }
  g.globalAlpha = 1;
}
