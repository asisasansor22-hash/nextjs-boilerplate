// Asis logosunun 3B yeniden çizimi. Koordinatlar özgün 400x111 px logodan alındı (1 birim = 10 px).
import * as THREE from 'three';
import { lerp, smooth, outExpo, canvasTex, metal, glow, mesh, box, setGlow } from './core.js';

const OX = 200, OY = 55.5, u = (x, y) => new THREE.Vector2((x - OX) / 10, (OY - y) / 10);
const poly = (pts) => new THREE.Shape(pts.map(p => u(...p)));
const W = (x, y) => [125 + x / 6, 15 + y / 6]; // kelime bölümünün ölçüm ızgarası
const path = (s, ...c) => { const S = new THREE.Shape(); S.moveTo(...u(...W(...s))); for (const q of c) { const p = q.map(k => u(...W(...k))); p.length === 1 ? S.lineTo(p[0].x, p[0].y) : S.bezierCurveTo(p[0].x, p[0].y, p[1].x, p[1].y, p[2].x, p[2].y); } return S; };

const BLUE = poly([[11.2, 0], [100.5, 0], [79, 22.4], [33.2, 22.4], [33.2, 88.5], [44, 88.5], [22.3, 110.5], [.5, 88.5], [11.2, 88.5]]);
const ROSE = poly([[107, 0], [129, 22.4], [118.4, 22.4], [118.4, 110.7], [28.5, 110.7], [50.3, 88.4], [96, 88.4], [96, 22.4], [85, 22.4]]);
const A = path([45, 433], [[245, 92]], [[262, 63], [280, 50], [302, 50]], [[325, 50], [344, 63], [360, 92]], [[552, 433]], [[470, 433]], [[410, 326]], [[228, 326]], [[265, 262]], [[366, 262]], [[300, 152]], [[132, 433]]);
const S = (d) => path([990 + d, 53], [[690 + d, 53]], [[628 + d, 53], [585 + d, 100], [585 + d, 158]], [[585 + d, 216], [628 + d, 263], [690 + d, 263]], [[890 + d, 263]], [[930 + d, 263], [957 + d, 287], [957 + d, 316]], [[957 + d, 345], [930 + d, 368], [890 + d, 368]], [[593 + d, 368]], [[593 + d, 433]], [[900 + d, 433]], [[968 + d, 433], [1013 + d, 380], [1013 + d, 318]], [[1013 + d, 250], [955 + d, 197], [880 + d, 197]], [[700 + d, 197]], [[674 + d, 197], [658 + d, 180], [658 + d, 158]], [[658 + d, 136], [674 + d, 119], [700 + d, 119]], [[990 + d, 119]]);
const I = [[53, 121], [149, 433]].map(([a, b]) => path([1086, a], [[1155, a]], [[1155, b]], [[1086, b]]));

export function buildLogo() {
  const scene = new THREE.Scene(); scene.background = new THREE.Color(.8, .82, .85);
  // Logonun özgün renk geçişleri, logo koordinatlarında boyanır
  const paint = (stops, x0, y0, x1, y1, hard) => { const t = canvasTex(1600, 444, (g) => { g.scale(4, 4); const l = g.createLinearGradient(x0, y0, x1, y1); stops.forEach(([k, c]) => l.addColorStop(k, c)); g.fillStyle = l; g.fillRect(0, 0, 400, 111); }); t.repeat.set(1 / 40, 1 / 11.1); t.offset.set(.5, .5); return t; };
  const face = (map) => new THREE.MeshPhysicalMaterial({ map, metalness: .5, roughness: .3, clearcoat: .5, clearcoatRoughness: .15, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: .3 });
  const mB = face(paint([[0, '#4a76a4'], [.16, '#5a7cab'], [.36, '#a3b0cf'], [.5, '#7b92bb'], [.66, '#446f9f'], [.85, '#3f5f85'], [1, '#35475f']], 12, 0, 44, 111));
  const mR = face(paint([[0, '#a8928a'], [.22, '#cbbab3'], [.45, '#ece4e1'], [.68, '#e6dcd8'], [.8, '#cfc0b9'], [1, '#eee7e4']], 118, 0, 80, 111));
  const mW = face(paint([[0, '#4b77a5'], [.2, '#517daa'], [.38, '#8f9fc4'], [.61, '#5479a8'], [.62, '#3a4d68'], [1, '#4676a6']], 0, 24, 0, 87));
  const edgeB = metal(0x5f8fc4, .22), edgeR = metal(0xb59a8e, .25);
  const ex = (shape, m, edge, depth, bevel) => { const g = new THREE.Group(); mesh(new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: true, bevelSize: bevel, bevelOffset: -bevel, bevelThickness: bevel, bevelSegments: 4, curveSegments: 40 }), [m, edge], 0, 0, .25, g); return g; };
  const mark = new THREE.Group(), word = new THREE.Group(); scene.add(mark, word);
  const blue = ex(BLUE, mB, edgeB, .5, .1), rose = ex(ROSE, mR, edgeR, .5, .1); mark.add(blue, rose);
  const letters = [ex(A, mW, edgeB, .45, .05), ex(S(0), mW, edgeB, .45, .05), new THREE.Group(), ex(S(635), mW, edgeB, .45, .05)]; I.forEach(s => letters[2].add(ex(s, mW, edgeB, .45, .05))); word.add(...letters);

  // logodaki asansör: kasa, iki kanat, gösterge, buton paneli
  const at = (x0, x1, y0, y1, z, d, m, p = mark) => mesh(box((x1 - x0) / 10, (y1 - y0) / 10, d), m, ((x0 + x1) / 2 - OX) / 10, (OY - (y0 + y1) / 2) / 10, z, p);
  const fr = metal(0xb39b90, .3); at(44, 85.5, 32.5, 34.6, .12, .3, fr); at(44, 85.5, 81, 83, .12, .3, fr); at(44, 45.3, 32.5, 83, .12, .3, fr); at(84.2, 85.5, 32.5, 83, .12, .3, fr);
  const dmap = paint([[0, '#b8a59c'], [1, '#f1ebe8']], 0, 34, 0, 78); const dm = new THREE.MeshStandardMaterial({ map: canvasTex(64, 256, (g) => { const l = g.createLinearGradient(0, 0, 0, 256); l.addColorStop(0, '#b29f96'); l.addColorStop(1, '#f1ebe8'); g.fillStyle = l; g.fillRect(0, 0, 64, 256); }), metalness: .55, roughness: .3 }); dmap.dispose();
  const inside = glow(0xfff3e4, 3); at(45.3, 84.2, 34.6, 81, .012, .02, inside).castShadow = false;
  const doors = [at(45.3, 64.55, 34.6, 81, .1, .08, dm), at(64.95, 84.2, 34.6, 81, .1, .08, dm)]; const home = doors.map(d => d.position.x);
  // kanatlar kasanın içinde kesilir, duvarın içine kayıyormuş gibi görünür
  dm.clippingPlanes = [new THREE.Plane(new THREE.Vector3(1, 0, 0), (OX - 44.6) / 10), new THREE.Plane(new THREE.Vector3(-1, 0, 0), -(OX - 84.9) / 10)]; dm.clipShadows = true;
  const wallMat = new THREE.MeshStandardMaterial({ color: 0xf4f6f8, roughness: .9, envMapIntensity: .5 });
  at(58.5, 70.5, 27.3, 31.3, .17, .1, metal(0x4c5f78, .3)); const disp = glow(0x8cc4ff, 1.4); at(59.2, 69.8, 28, 30.6, .23, .02, disp);
  at(88, 92.6, 41.5, 69.7, .2, .1, metal(0xcab5ab, .3)); const pb = new THREE.MeshBasicMaterial({ color: 0x2f62a5 }); at(89.4, 91.2, 44, 48, .26, .03, pb); for (let i = 0; i < 5; i++) at(89.6, 91, 50 + i * 2.2, 51.3 + i * 2.2, .26, .03, pb);

  const wall = mesh(new THREE.PlaneGeometry(300, 300), wallMat, 0, 0, 0, scene); wall.castShadow = false;
  const key = new THREE.DirectionalLight(0xffffff, 2.3); key.position.set(-14, 22, 30); key.castShadow = true; Object.assign(key.shadow.camera, { left: -30, right: 30, top: 24, bottom: -24, near: 1, far: 90 }); key.shadow.mapSize.set(4096, 4096); key.shadow.radius = 6; key.shadow.bias = -.0005; key.shadow.normalBias = .03; scene.add(key, key.target);
  const spot = new THREE.PointLight(0xffffff, 0, 30, 1.2); scene.add(spot);
  const v = (x, y) => new THREE.Vector3(x, y, 0);
  return {
    scene, doorCenter: v((64.75 - OX) / 10, (OY - 57.7) / 10),
    center: (tall) => tall ? v(-13.5, -4.6) : v(0, -1.6),
    pose(t, tall) {
      const close = 1 - smooth(.35, 1.45, t); doors.forEach((d, i) => { d.position.x = home[i] + (i ? 1 : -1) * 1.72 * close; }); setGlow(inside, 3 * close + .02);
      const b = 1 - outExpo(1.5, 2.6, t), r = 1 - outExpo(1.75, 2.85, t); blue.position.set(0, 26 * b, 3 * b); rose.position.set(0, -26 * r, 3 * r); blue.visible = t > 1.48; rose.visible = t > 1.73;
      word.scale.setScalar(tall ? .78 : 1); word.position.set(tall ? -13.5 - 6.62 * .78 : 0, tall ? -10.6 : 0, 0);
      letters.forEach((l, i) => { const k = 1 - outExpo(2.5 + i * .16, 3.5 + i * .16, t); l.position.set(3 * k, 0, 9 * k); l.rotation.y = .9 * k; l.visible = t > 2.5 + i * .16; });
    },
    sweep(t) { const k = smooth(3.6, 5.2, t); spot.position.set(lerp(-26, 28, k), 3, 4.5); spot.intensity = 45 * Math.sin(Math.PI * k); }
  };
}
