// Filmin altı sahnesi. Her sahne, yerel zamana (sn) göre tamamen belirlenimlidir: update(t) -> görüntü ayarları.
import * as THREE from 'three';
import { clamp, lerp, smooth, outExpo, outBack, rng, canvasTex, brushed, ropeTex, studio, metal, glow, setGlow, mesh, box, instances } from './core.js';
import { buildCity } from './city.js';
import { buildLogo } from './logo.js';

const BLUE = 0x3f73ad, ROSE = 0xcdb4a8, STEEL = 0xaab2bc, ICE = 0x6db4ff, WARM = 0xffd9b8;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const cyl = (r, h, n = 48, r2 = r) => new THREE.CylinderGeometry(r, r2, h, n);
const cam = (fov) => new THREE.PerspectiveCamera(fov, 1, .05, 6000);
const softbox = (r) => studio(r, [[0, 8, 2, 9, 3, 0xffffff, 7], [-9, 2, 3, 2, 9, 0x8fc0ff, 6], [9, 1, 1, 2, 8, 0xffd2b4, 5], [0, -7, 5, 8, 1.5, 0x4a78b8, 2], [3, 3, 9, 1.2, 5, 0xffffff, 3]]);

const shop = (r) => studio(r, [[0, 8, 2, 12, 5, 0xffffff, 6], [-9, 2, 3, 4, 11, 0x9cc6ff, 5], [9, 1, 2, 4, 10, 0xffdcc2, 5], [4, 4, 9, 3, 6, 0xffffff, 3.5], [-4, 0, 9, 2, 8, 0xcfe2ff, 2]], 0x27323f);

// 1 — Dokunuş
export function touch(r) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x010204);
  scene.environment = softbox(r);
  const plate = metal(0x59616c, .5, { roughnessMap: brushed(false, [2, 2]) });
  mesh(box(16, 16, .4), plate, 0, 0, -.35, scene);
  const arrow = new THREE.Shape([[0, .46], [.44, 0], [.17, 0], [.17, -.42], [-.17, -.42], [-.17, 0], [-.44, 0]].map(p => new THREE.Vector2(...p)));
  const make = (y, down) => {
    const g = new THREE.Group(); g.position.y = y; scene.add(g);
    mesh(new THREE.TorusGeometry(1.12, .1, 24, 128), metal(0xc6ccd4, .16), 0, 0, -.13, g);
    const ring = glow(down ? 0xffb596 : ICE, .02); mesh(new THREE.TorusGeometry(.97, .045, 16, 128), ring, 0, 0, -.08, g).castShadow = false;
    const cap = new THREE.Group(); g.add(cap);
    const c = mesh(new THREE.LatheGeometry([[0, .1], [.72, .1], [.82, .07], [.88, 0], [.88, -.3]].map(p => new THREE.Vector2(...p)).reverse(), 96), metal(0x8d96a2, .34, { side: THREE.DoubleSide }), 0, 0, 0, cap); c.rotation.x = Math.PI / 2;
    const icon = glow(down ? 0xffb596 : 0xa6d2ff, .1);
    const a = mesh(new THREE.ExtrudeGeometry(arrow, { depth: .03, bevelEnabled: true, bevelSize: .015, bevelThickness: .015 }), icon, 0, 0, .1, cap); if (down) a.rotation.z = Math.PI;
    return { ring, icon, cap };
  };
  const up = make(1.45, false), dn = make(-1.45, true);
  const key = new THREE.PointLight(0x63adff, 0, 12, 1.6); key.position.set(0, 1.45, .75); scene.add(key);
  const c = cam(30);
  return { scene, camera: c, focus: V(0, 1.45, 0), aperture: .035, portrait: 1.45, update(t, aspect) {
    const p = smooth(1.45, 1.6, t) - smooth(1.8, 2.05, t), on = outExpo(1.55, 2.3, t);
    const idle = .3 + .15 * Math.sin(t * 3); up.cap.position.z = -.1 * p;
    setGlow(up.ring, idle * .5 + on * 3.6); setGlow(up.icon, .25 + on * 1.7); setGlow(dn.ring, .1); setGlow(dn.icon, .18);
    key.intensity = on * 16;
    scene.environmentRotation.set(0, lerp(-1.3, .7, smooth(0, 4, t)), 0); scene.environmentIntensity = .12 + .5 * smooth(0, 1.6, t);
    const k = smooth(-.8, 4.6, t); c.position.set(lerp(-4.2, .6, k), lerp(-.6, .4, k), lerp(4.6, 9.6, k)); this.target.set((aspect < 1 ? .1 : 1) * lerp(-.55, -2.1, k), lerp(1.35, .22, k), 0);
    return { exposure: 1.1, bloom: .2, fade: smooth(0, .7, t) };
  }, target: V(0, 0, 0) };
}

// 2 — Kuyu
export function shaft(r) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x01040a); scene.fog = new THREE.FogExp2(0x061327, .017);
  scene.environment = softbox(r);
  const F = 5, N = 60, H = F * N, W = 2.3;
  const rand = rng(3);
  const wall = canvasTex(512, 512, (g) => {
    g.fillStyle = '#4c5563'; g.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 9000; i++) { const v = rand() * 120 + 40 | 0; g.fillStyle = `rgba(${v},${v + 6},${v + 14},.12)`; const s = rand() * 14; g.fillRect(rand() * 512, rand() * 512, s, s); }
    g.fillStyle = 'rgba(10,14,20,.55)'; for (const x of [128, 256, 384]) g.fillRect(x, 0, 2, 512); g.fillRect(0, 250, 512, 3);
    const l = g.createLinearGradient(0, 0, 0, 512); // ışık şeridinden uzaklaştıkça kararan beton
    [[0, .93], [.3, .8], [.6, .45], [.85, .1], [1, 0]].forEach(([k, a]) => l.addColorStop(k, `rgba(2,5,12,${a})`)); g.fillStyle = l; g.fillRect(0, 0, 512, 512);
  }, { repeat: [1, N] });
  const wm = new THREE.MeshBasicMaterial({ map: wall, color: new THREE.Color(1.5, 1.75, 2.1) });
  for (let i = 0; i < 4; i++) { const m = mesh(new THREE.PlaneGeometry(W * 2, H), wm, 0, 0, 0, scene); m.rotation.y = i * Math.PI / 2; m.position.set(-Math.sin(i * Math.PI / 2) * W, H / 2, -Math.cos(i * Math.PI / 2) * W); }
  const strips = [], ledge = [], doors = [], gaps = [], brackets = [];
  for (let i = 0; i < N; i++) for (let s = 0; s < 4; s++) {
    const a = s * Math.PI / 2, x = Math.sin(a), z = Math.cos(a), y = i * F;
    strips.push({ p: [x * (W - .1), y, z * (W - .1)], r: [0, a, 0], s: [W * 1.9, .05, .05] });
    ledge.push({ p: [x * (W - .05), y - .16, z * (W - .05)], r: [0, a, 0], s: [W * 2, .2, .3] });
    if (s === 2) { for (const q of [-.56, .56]) doors.push({ p: [q, y + 1.45, -W + .06], s: [1.08, 2.4, .06] }); gaps.push({ p: [0, y + 1.45, -W + .08], s: [.03, 2.4, .03] }, { p: [0, y + 2.72, -W + .08], s: [2.2, .03, .03] }); }
    if (s % 2) brackets.push({ p: [x * (W - .2), y + 2.4, 0], s: [.4, .14, .6] });
  }
  const blue = glow(0x86c0ff, 5), warm = glow(0xffc79a, 3);
  instances(box(1, 1, 1), blue, strips, scene); instances(box(1, 1, 1), metal(0x3a4452, .5), ledge, scene);
  instances(box(1, 1, 1), metal(ROSE, .32), doors, scene); instances(box(1, 1, 1), warm, gaps, scene); instances(box(1, 1, 1), metal(0x5a6675, .4), brackets, scene);
  for (const s of [-1, 1]) { mesh(box(.08, H, .34), metal(0xdfe6ee, .14), s * (W - .38), H / 2, 0, scene); mesh(box(.3, H, .07), metal(0xdfe6ee, .14), s * (W - .52), H / 2, 0, scene); }
  const ropes = []; for (let i = 0; i < 6; i++) ropes.push({ p: [(i - 2.5) * .15, H / 2, .75] });
  const rt = ropeTex(1, 900); instances(cyl(.032, H, 8), metal(0xd8dde4, .3, { map: rt }), ropes, scene);
  const cw = new THREE.Group(); scene.add(cw); // karşı ağırlık
  for (let i = 0; i < 16; i++) mesh(box(2.1, .3, .4), metal(i % 2 ? 0x2f5f97 : 0x3d73b0, .4), 0, i * .33, 1.75, cw);
  for (const s of [-1, 1]) mesh(box(.14, 5.8, .5), metal(ROSE, .3), s * 1.12, 2.6, 1.75, cw);
  const lamp = new THREE.PointLight(0x9ccaff, 2.6, 16, 1.4), lamp2 = new THREE.PointLight(0x9ccaff, 2.6, 16, 1.4); scene.add(lamp, lamp2);
  const c = cam(74); c.near = .02; const dist = (t) => 6 + 5 * t + 5.2 * t ** 2.35;
  return { scene, camera: c, focus: null, aperture: 0, portrait: 1.25, target: V(0, 0, 0), upv: V(0, 0, 1), update(t) {
    const y = dist(t); rt.offset.y = -t * 3;
    c.position.set(.35 * Math.sin(t * .7), y, .1 + .25 * Math.cos(t * .8)); this.target.set(.3 * Math.sin(t * .9), y + 10, lerp(-4.5, -.6, smooth(0, 1.8, t)));
    const a = lerp(-.3, .5, smooth(0, 4, t)); this.upv.set(Math.sin(a), 0, Math.cos(a));
    cw.position.y = dist(1.9) + 6 - (t - 1.9) * 34; lamp.position.set(0, y + 3, 0); lamp2.position.set(0, y + 11, 0);
    return { exposure: 1.15, bloom: .22 + .5 * smooth(3.3, 4, t), white: .0, vignette: .8 };
  } };
}

// 3 — Tahrik makinesi (dişlisiz)
export function machine(r) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0a1524); scene.environment = shop(r); scene.fog = new THREE.Fog(0x0a1524, 9, 24);
  const R = 1.6, rot = new THREE.Group(); scene.add(rot);
  const prof = [[1.25, -.66], [R + .16, -.66], [R + .16, -.56]]; // halat yivleri
  for (let i = 0; i < 6; i++) { const z = (i - 2.5) * .18; prof.push([R + .05, z - .085]); for (let k = 0; k <= 6; k++) { const a = Math.PI * k / 6; prof.push([R + .05 - Math.sin(a) * .06, z - Math.cos(a) * .06]); } }
  prof.push([R + .16, .56], [R + .16, .66], [1.25, .66], [1.25, -.66]);
  const s = mesh(new THREE.LatheGeometry(prof.map(p => new THREE.Vector2(...p)), 160), metal(0xb8c0ca, .24, { side: THREE.DoubleSide }), 0, 0, 0, rot); s.rotation.x = Math.PI / 2;
  const web = new THREE.Shape(); web.absarc(0, 0, 1.3, 0, 7); for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3, h = new THREE.Path(); h.absarc(Math.cos(a) * .82, Math.sin(a) * .82, .27, 0, 7, true); web.holes.push(h); }
  mesh(new THREE.ExtrudeGeometry(web, { depth: .22, bevelEnabled: true, bevelSize: .025, bevelThickness: .025, curveSegments: 48 }), metal(ROSE, .3, {}), 0, 0, .28, rot);
  const hub = mesh(cyl(.36, .5, 64), metal(0x7f8a97, .34), 0, 0, .5, rot); hub.rotation.x = Math.PI / 2;
  const bolts = []; for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6 + .26; bolts.push({ p: [Math.cos(a) * 1.17, Math.sin(a) * 1.17, .56], r: [Math.PI / 2, a, 0] }); if (i < 6) bolts.push({ p: [Math.cos(a * 2) * .24, Math.sin(a * 2) * .24, .78], r: [Math.PI / 2, a, 0], s: [.75, 1, .75] }); }
  instances(cyl(.062, .09, 6), metal(0xe8ecf0, .2), bolts, rot);
  // motor gövdesi: Asis mavisi, soğutma kanatlı
  const paint = new THREE.MeshPhysicalMaterial({ color: 0x2360a8, metalness: .2, roughness: .35, clearcoat: 1, clearcoatRoughness: .12 });
  const body = mesh(cyl(1.75, 1.9, 96), paint, 0, 0, -1.75, scene); body.rotation.x = Math.PI / 2;
  const fins = []; for (let i = 0; i < 64; i++) { const a = i / 64 * Math.PI * 2; fins.push({ p: [Math.cos(a) * 1.82, Math.sin(a) * 1.82, -1.75], r: [0, 0, a], s: [.28, .045, 1.65] }); } instances(box(1, 1, 1), paint, fins, scene);
  for (const z of [-.86, -2.72]) { const f = mesh(new THREE.TorusGeometry(1.86, .09, 16, 128), metal(0xc3cad3, .22), 0, 0, z, scene); }
  const cap = mesh(cyl(1.5, .3, 96, 1.7), paint, 0, 0, -2.85, scene); cap.rotation.x = -Math.PI / 2;
  // fren kampanası ve pabuçlar
  for (const q of [-1, 1]) { const g = new THREE.Group(); g.rotation.z = q * 1.02; scene.add(g); mesh(box(.75, .42, .5), metal(ROSE, .34), 0, 2.16, -1.05, g); mesh(cyl(.13, .6, 24), metal(0xe6eaee, .15), 0, 2.55, -1.05, g); }
  // şase
  for (const z of [-.95, -2.5]) { mesh(box(5.4, .12, .5), metal(0x3a4656, .45), 0, -2.02, z, scene); mesh(box(5.4, .5, .1), metal(0x3a4656, .45), 0, -2.3, z, scene); mesh(box(5.4, .12, .5), metal(0x3a4656, .45), 0, -2.6, z, scene); mesh(box(1.8, .9, .4), paint, 0, -1.6, z, scene); }
  mesh(new THREE.PlaneGeometry(40, 40), metal(0x20262f, .38, { roughnessMap: brushed(false, [6, 6]) }), 0, -2.7, 0, scene).rotation.x = -Math.PI / 2;
  // halatlar
  const L = 8, K = 2.6, arc = ropeTex(K * Math.PI * R, 1), side = [ropeTex(1, K * L), ropeTex(1, K * L)];
  const ra = metal(0xe2e6ea, .34, { map: arc }), rs = side.map(map => metal(0xe2e6ea, .34, { map }));
  for (let i = 0; i < 6; i++) { const z = (i - 2.5) * .18; mesh(new THREE.TorusGeometry(R + .05, .058, 12, 120, Math.PI), ra, 0, 0, z, scene); [-1, 1].forEach((q, j) => mesh(cyl(.058, L, 12), rs[j], q * (R + .05), -L / 2, z, scene)); }
  const key = new THREE.SpotLight(0xffffff, 330, 30, .6, .8); key.position.set(4, 7, 6); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0004; key.shadow.normalBias = .02; key.shadow.radius = 5; scene.add(key, key.target);
  const rim = new THREE.PointLight(ICE, 40, 20); rim.position.set(-5, 2, -4); scene.add(rim);
  const c = cam(32);
  return { scene, camera: c, focus: V(0, 1.2, .5), aperture: .045, portrait: 1.5, target: V(0, 0, 0), update(t) {
    const ang = 2.2 * t + .35 * t * t; rot.rotation.z = -ang; arc.offset.x = ang * R * K; side[0].offset.y = -ang * R * K; side[1].offset.y = ang * R * K;
    const k = smooth(-.6, 4.4, t), a = lerp(1.15, .42, k), d = lerp(4.0, 9.6, k); c.position.set(Math.sin(a) * d, lerp(1.9, 1.5, k), Math.cos(a) * d + .3);
    this.target.set(lerp(.25, -.35, k), lerp(1.25, -.35, k), lerp(0, -.5, k)); this.focus.set(lerp(.4, 0, k), lerp(1.4, .3, k), .55);
    scene.environmentRotation.y = lerp(-.6, .9, k);
    return { exposure: 1.05, bloom: .12 };
  } };
}

// Kabin: parçaları ayrı ayrı uçup yerine oturabilen ortak model
const LAND = [.35, .6, .85, 1.1, 1.35, 1.6, 1.85, 2.1, 2.35, 2.6];
function makeCabin(glass) {
  const g = new THREE.Group(), parts = [], w = 2.2, h = 2.5, d = 2.1;
  const part = (n, off, rot = [0, 0, 0]) => { const p = new THREE.Group(); p.userData = { at: LAND[n], off: V(...off), rot }; g.add(p); parts.push(p); return p; };
  const wall = metal(0xd9c3b8, .5, { metalness: .6, roughnessMap: brushed(true, [1, 1]) }), chrome = metal(0xdde3ea, .14), frame = metal(BLUE, .4, { metalness: .55 }), dark = metal(0x2b323c, .4);
  const pane = new THREE.MeshPhysicalMaterial({ color: 0xbcd8f2, metalness: 0, roughness: .04, transparent: true, opacity: .16, side: THREE.DoubleSide, depthWrite: false });
  const floor = part(0, [0, -3, 0]); mesh(box(w, .1, d), dark, 0, -.05, 0, floor);
  const stone = canvasTex(512, 512, (c) => { const r = rng(5); c.fillStyle = '#58616e'; c.fillRect(0, 0, 512, 512); for (let i = 0; i < 9000; i++) { const v = r() * 200 | 0; c.fillStyle = `rgba(${v},${v},${v + 12},.25)`; c.fillRect(r() * 512, r() * 512, 2, 2); } c.strokeStyle = '#c9ada0'; c.lineWidth = 5; c.strokeRect(46, 46, 420, 420); });
  mesh(box(w - .06, .02, d - .06), new THREE.MeshStandardMaterial({ map: stone, roughness: .18, metalness: .1 }), 0, .01, 0, floor);
  const sling = part(1, [0, 4.5, 0]); mesh(box(w + .5, .2, .2), frame, 0, h + .26, 0, sling); for (const s of [-1, 1]) for (const y of [h + .3, -.2]) mesh(box(.12, .24, .3), chrome, s * (w / 2 + .22), y, 0, sling);
  for (const s of [-1, 1]) { const u = part(2, [s * 4, 0, 0], [0, 0, s * .8]); mesh(box(.1, h + .6, .24), frame, s * (w / 2 + .1), h / 2, 0, u); }
  mesh(box(w + .5, .16, .24), frame, 0, -.2, 0, floor);
  const back = part(3, [0, 0, -5]); if (glass) mesh(box(w, h, .025), pane, 0, h / 2, -d / 2, back).castShadow = false; else for (let i = -1; i < 2; i++) mesh(box(w / 3 - .02, h - .02, .04), i ? wall : metal(0xe6ebf0, .05), i * w / 3, h / 2, -d / 2, back);
  for (const s of [-1, 1]) for (let i = -1; i < 2; i++) { const p = part(4 + (i + 1), [s * 5, i * .8, i], [0, s * 1.6, 0]); const m = mesh(box(.04, h - .02, d / 3 - .02), glass ? pane : wall, s * w / 2, h / 2, i * d / 3, p); if (glass) m.castShadow = false; }
  if (glass) for (const x of [-1, 1]) for (const z of [-1, 1]) mesh(box(.05, h, .05), chrome, x * w / 2, h / 2, z * d / 2, back);
  const ceil = part(7, [0, 4, 0], [0, .9, 0]); mesh(box(w, .1, d), dark, 0, h + .05, 0, ceil);
  const led = glow(WARM, 0); mesh(box(w * .72, .02, d * .72), led, 0, h - .01, 0, ceil).castShadow = false;
  const rail = part(7, [0, 0, 5]); for (const s of [-1, 1]) { const b = mesh(cyl(.026, d * .8, 20), chrome, s * (w / 2 - .1), 1, 0, rail); b.rotation.x = Math.PI / 2; } const b = mesh(cyl(.026, w * .8, 20), chrome, 0, 1, -d / 2 + .1, rail); b.rotation.z = Math.PI / 2;
  const cop = part(8, [3, 1.5, 3], [0, 2, 0]); mesh(box(.03, 1.5, .26), metal(0xeef1f4, .2), w / 2 - .04, 1.3, .5, cop); const btn = glow(ICE, 2); for (let i = 0; i < 12; i++) { const q = mesh(cyl(.03, .02, 20), btn, w / 2 - .06, .95 + (i >> 1) * .11, .45 + (i % 2) * .1, cop); q.rotation.z = Math.PI / 2; }
  mesh(box(.02, .16, .17), glow(ICE, 1.5), w / 2 - .055, 1.85, .5, cop);
  const head = part(8, [0, 3, 3]); mesh(box(w + .1, .28, .12), wall, 0, h - .1, d / 2 + .06, head); for (const s of [-1, 1]) mesh(box(.16, h - .2, .1), wall, s * (w / 2 - .06), h / 2 - .1, d / 2 + .05, head); mesh(box(.42, .13, .02), glow(ICE, 1.6), 0, h - .1, d / 2 + .125, head);
  const doors = [-1, 1].map(s => { const p = part(9, [s * 4, 0, .6]); const m = mesh(box(.92, h - .26, .05), glass ? pane : wall, s * .465, h / 2 - .12, d / 2 + .03, p); if (glass) m.castShadow = false; return p; });
  const lamp = new THREE.PointLight(WARM, 0, 9, 1.4); lamp.position.set(0, h - .35, 0); g.add(lamp);
  return { g, parts, led, lamp, doors, h, d };
}

// 4 — Montaj
export function assembly(r) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0a1524); scene.environment = shop(r); scene.fog = new THREE.Fog(0x0a1524, 10, 26);
  const cab = makeCabin(false); scene.add(cab.g);
  const grid = canvasTex(1024, 1024, (g) => { g.fillStyle = '#16263a'; g.fillRect(0, 0, 1024, 1024); g.strokeStyle = '#3d6b9c'; for (let i = 0; i <= 8; i++) { g.lineWidth = i % 4 ? 2 : 4; const p = i * 128; g.beginPath(); g.moveTo(p, 0); g.lineTo(p, 1024); g.moveTo(0, p); g.lineTo(1024, p); g.stroke(); } }, { repeat: [10, 10] });
  mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ map: grid, roughness: .5, metalness: .5 }), 0, -.35, 0, scene).rotation.x = -Math.PI / 2;
  const key = new THREE.SpotLight(0xffffff, 420, 30, .55, .9); key.position.set(-4, 8, 7); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0004; key.shadow.normalBias = .02; key.shadow.radius = 5; key.target.position.set(0, 1, 0); scene.add(key, key.target);
  const rim = new THREE.PointLight(ICE, 50, 20); rim.position.set(4, 3, -5); scene.add(rim);
  const c = cam(34);
  return { scene, camera: c, focus: V(0, 1.2, .8), aperture: .02, portrait: 1.35, target: V(0, 1.2, 0), update(t) {
    for (const p of cab.parts) { const u = p.userData, k = 1 - outExpo(u.at - .7, u.at + .25, t); p.position.copy(u.off).multiplyScalar(k); p.rotation.set(...u.rot.map(x => x * k)); p.visible = t > u.at - .72; }
    const on = t < 2.95 ? 0 : t < 3.03 ? .7 : t < 3.12 ? .15 : 1; setGlow(cab.led, on * 5); cab.lamp.intensity = on * 9;
    const op = smooth(2.95, 3.9, t) * .8; cab.doors.forEach((p, i) => p.position.x += (i ? 1 : -1) * op);
    const a = lerp(-.95, .5, smooth(-.5, 4.3, t)), d = lerp(8.2, 6.7, smooth(0, 4, t)); c.position.set(Math.sin(a) * d, lerp(2.9, 1.7, smooth(0, 4, t)), Math.cos(a) * d);
    return { exposure: 1.1, bloom: .16 };
  } };
}

// 5 — Şafakta şehir
export function city(r) {
  const { scene, uniforms, bridge } = buildCity(r);
  scene.environment = studio(r, [[2, 1, -9, 14, 3, 0xffb07a, 5], [0, 9, 0, 14, 14, 0x5f7fb8, 1], [-9, 1, 2, 3, 9, 0x6da0e8, 2], [6, 4, 9, 3, 5, 0xffffff, 1.6]], 0x0a1222);
  const cab = makeCabin(true); cab.g.scale.setScalar(2.4); scene.add(cab.g); setGlow(cab.led, 5); cab.lamp.distance = 0;
  const X = 23.4, Z = 6, rm = metal(0xb9c6d6, .25);
  for (const z of [-2.9, 2.9]) mesh(box(.35, 262, .3), rm, 20.5, 131, Z + z, scene);
  const sl = glow(ICE, 1.5); for (const z of [-3.3, 3.3]) mesh(box(.08, 262, .08), sl, 20.3, 131, Z + z, scene);
  const arms = []; for (let i = 0; i < 65; i++) arms.push({ p: [20.4, i * 4, Z], s: [.25, .18, 6] }); instances(box(1, 1, 1), rm, arms, scene);
  const sun = new THREE.DirectionalLight(0xffb07c, 0); sun.position.set(30, 20, -100); scene.add(sun);
  const c = cam(40), T = 7;
  return { scene, camera: c, focus: null, aperture: 0, portrait: 1.3, target: V(0, 0, 0), update(t, aspect) {
    const y = 34 + 196 * smooth(-1.2, T + 1.2, t); cab.g.position.set(X, y, Z); cab.lamp.intensity = lerp(80, 30, smooth(3, 6, t));
    const dawn = smooth(.8, 6.6, t); uniforms.dawn.value = dawn; sun.intensity = dawn * 5; scene.environmentIntensity = .35 + dawn * .9; bridge.color.setRGB(lerp(.05, .16, dawn), lerp(.07, .1, dawn), lerp(.12, .11, dawn)); setGlow(sl, lerp(2.4, .7, dawn));
    const k = smooth(.6, T + .6, t); c.position.set(lerp(27.5, 50, k), y + lerp(-5, 9, k), lerp(27, 58, k)); this.target.set(lerp(24.5, aspect < 1 ? 29 : 36, k), y + lerp(5, -2, k), lerp(5, 0, k));
    return { exposure: lerp(1.25, .95, dawn), bloom: .2, vignette: .5 };
  } };
}

// 6 — Kapılar açılır
export function arrival(r) {
  const { scene: world, uniforms, bridge } = buildCity(); uniforms.dawn.value = 1; bridge.color.setRGB(.16, .1, .11);
  world.environment = studio(r, [[0, 9, 0, 9, 9, 0xffe2c8, 4], [-9, 1, 2, 4, 9, 0x9cc4f0, 3], [9, 2, 0, 4, 9, 0xffffff, 3], [0, 1, 9, 6, 6, 0xffd0a8, 3]], 0x3a4452);
  const O = V(60, 236, -45), scene = new THREE.Group(); scene.position.copy(O); scene.rotation.y = Math.PI; world.add(scene); // kabin kuzeye, Boğaz'a bakar
  const cab = makeCabin(false); scene.add(cab.g); setGlow(cab.led, 3.5); cab.lamp.intensity = 1.6; cab.lamp.position.z = -.3;
  const h = cab.h, z = cab.d / 2; const disp = document.createElement('canvas'); disp.width = 512; disp.height = 160; const dt = new THREE.CanvasTexture(disp); dt.colorSpace = THREE.SRGBColorSpace;
  mesh(box(1.9, .3, .05), metal(0x20252d, .3), 0, h - .17, z - .03, scene); const dm = mesh(new THREE.PlaneGeometry(.77, .24), new THREE.MeshBasicMaterial({ map: dt, color: new THREE.Color(2.2, 2.2, 2.2) }), 0, h - .17, z - .06, scene); dm.rotation.y = Math.PI;
  mesh(box(7, .1, 3.2), new THREE.MeshStandardMaterial({ color: 0xb9aaa2, roughness: .45 }), 0, -.05, z + 1.75, scene); // seyir terası
  mesh(box(7, .05, .07), metal(0xe2e8ee, .2), 0, 1.02, z + 3.3, scene); for (let i = -3; i <= 3; i++) mesh(box(.04, 1, .05), metal(0xe2e8ee, .2), i * 1.15, .5, z + 3.3, scene);
  const sun = new THREE.DirectionalLight(0xffc79c, 6); sun.position.set(-2.6, 2.6, 9); sun.target.position.set(0, .4, 0); sun.castShadow = true; Object.assign(sun.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: .5, far: 20 }); sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0005; sun.shadow.normalBias = .02; scene.add(sun, sun.target);
  let last = '';
  const c = cam(60); c.near = .06; const put = (v, x, y, q) => v.set(O.x - x, O.y + y, O.z - q);
  return { scene: world, camera: c, focus: null, aperture: 0, portrait: 1.15, target: V(0, 1.3, 9), update(t) {
    const f = t < .35 ? 38 : t < .8 ? 39 : 40; const s = `${f}`; if (s !== last) { last = s; const g = disp.getContext('2d'); g.fillStyle = '#050a12'; g.fillRect(0, 0, 512, 160); g.fillStyle = '#9fd0ff'; g.font = '600 120px Sora, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(s, 300, 86); g.beginPath(); g.moveTo(130, 40); g.lineTo(178, 92); g.lineTo(148, 92); g.lineTo(148, 124); g.lineTo(112, 124); g.lineTo(112, 92); g.lineTo(82, 92); g.fill(); dt.needsUpdate = true; }
    const op = smooth(1, 2.4, t) * .9; cab.doors.forEach((p, i) => { p.position.set((i ? 1 : -1) * op, 0, 0); });
    const k = smooth(1.3, 3.3, t) ** 1.6; put(c.position, 0, lerp(1.5, 1.6, k), lerp(-.95, 3, k)); put(this.target, 0, lerp(2.5, 1.2, smooth(.9, 2.4, t)), 12);
    return { exposure: 1, bloom: .14 + .5 * k, threshold: .9, white: smooth(2.35, 2.95, t), vignette: .5 * (1 - k) };
  } };
}

// 7 — Logo
export function finale(r) {
  const L = buildLogo(); const { scene } = L;
  scene.environment = studio(r, [[0, 9, 4, 12, 4, 0xffffff, 5], [-9, 3, 5, 3, 9, 0xdbe9ff, 4], [9, 2, 5, 3, 9, 0xffe9dc, 4], [0, 0, 11, 14, 6, 0xffffff, .8]], 0x59616c);
  const c = cam(30);
  return { scene, camera: c, focus: null, aperture: 0, portrait: 1, target: V(0, 0, 0), update(t, aspect) {
    const tall = aspect < 1; L.pose(t, tall);
    const k = smooth(.7, 3.3, t), e = tall ? V(-13.55, 7.4, 0) : V(0, 0, 0); const door = L.doorCenter;
    const D = (tall ? 11.5 : 24.5) / Math.tan(THREE.MathUtils.degToRad(15)) / aspect; const creep = 1 - .02 * smooth(3, 7, t);
    const end = L.center(tall);
    this.target.set(lerp(door.x, end.x, k), lerp(door.y, end.y, k), 0);
    c.position.set(this.target.x + Math.sin(lerp(.0, 0, k)) * 10 - 9 * Math.sin(Math.PI * k), this.target.y + 2.5 * Math.sin(Math.PI * k), lerp(tall ? 15 : 9, D * creep, k));
    L.sweep(t);
    return { linear: 1, exposure: 1, bloom: .05, threshold: 1.2, white: 1 - smooth(0, .7, t), vignette: .05, fade: 1 };
  } };
}
