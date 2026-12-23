// Ortak yardımcılar: zamanlama, dokular, stüdyo ışığı ve sinematik son işlem.
import * as THREE from 'three';

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const smooth = (a, b, t) => { const k = clamp((t - a) / (b - a)); return k * k * (3 - 2 * k); };
export const outExpo = (a, b, t) => { const k = clamp((t - a) / (b - a)); return k >= 1 ? 1 : 1 - 2 ** (-10 * k); };
export const outBack = (a, b, t) => { const k = clamp((t - a) / (b - a)) - 1; return 1 + 2.1 * k ** 3 + 1.1 * k ** 2; };
export function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6d2b79f5) | 0; let x = Math.imul(s ^ (s >>> 15), 1 | s); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
}

export function canvasTex(w, h, paint, { srgb = true, repeat } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  paint(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  if (repeat) t.repeat.set(...repeat);
  return t;
}

// Fırçalanmış paslanmaz çelik (pürüzlülük haritası)
export const brushed = (vertical = false, repeat = [1, 1]) => canvasTex(512, 512, (g) => {
  const r = rng(7); g.fillStyle = '#909090'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 5200; i++) {
    const v = 90 + r() * 120 | 0; g.fillStyle = `rgba(${v},${v},${v},.22)`;
    const a = r() * 512, b = r() * 640 - 128, l = 60 + r() * 260;
    vertical ? g.fillRect(a, b, 1, l) : g.fillRect(b, a, l, 1);
  }
}, { srgb: false, repeat });

// Çelik halatın burgu dokusu; tekrar yönü halat boyunca
export const ropeTex = (rx, ry) => canvasTex(64, 64, (g) => {
  for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) {
    const v = Math.abs(Math.sin((x + y) / 64 * Math.PI * 2)) ** .6 * 225 + 25 | 0;
    g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(x, y, 1, 1);
  }
}, { repeat: [rx, ry] });

// Yumuşak kutulu ürün-çekimi stüdyosu
export function studio(renderer, lights, ambient = 0x05070b) {
  const s = new THREE.Scene(); s.background = new THREE.Color(ambient);
  for (const [x, y, z, w, h, color, power] of lights) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  }
  const p = new THREE.PMREMGenerator(renderer);
  const t = p.fromScene(s, .025).texture; p.dispose(); return t;
}

export const metal = (color, roughness = .3, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness, metalness: 1, ...extra });
export const glow = (color, power = 1) => { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power) }); m.userData.base = new THREE.Color(color); return m; };
export const setGlow = (m, power) => m.color.copy(m.userData.base).multiplyScalar(power);

export function mesh(geo, mat, x = 0, y = 0, z = 0, parent) {
  const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; parent?.add(m); return m;
}
export const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
export function instances(geo, mat, list, parent) {
  const m = new THREE.InstancedMesh(geo, mat, list.length), o = new THREE.Object3D();
  list.forEach((p, i) => { o.position.set(...p.p); o.rotation.set(...(p.r || [0, 0, 0])); o.scale.set(...(p.s || [1, 1, 1])); o.updateMatrix(); m.setMatrixAt(i, o.matrix); });
  m.castShadow = m.receiveShadow = true; m.frustumCulled = false; parent?.add(m); return m;
}

// --- Son işlem: örnek biriktirme (hareket bulanıklığı + alan derinliği + kenar yumuşatma), ışıma, renk
const VS = 'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }';
const quad = (fs, uniforms, extra = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: 'varying vec2 v;' + fs, uniforms, depthTest: false, depthWrite: false, ...extra });

export class Post {
  constructor(renderer, w, h, msaa) {
    this.r = renderer; this.w = w; this.h = h;
    const o = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false };
    this.rt = new THREE.WebGLRenderTarget(w, h, { ...o, depthBuffer: true, samples: msaa });
    this.acc = new THREE.WebGLRenderTarget(w, h, o);
    this.down = []; this.up = [];
    for (let i = 1; i <= 6; i++) { const s = [Math.max(2, w >> i), Math.max(2, h >> i)]; this.down.push(new THREE.WebGLRenderTarget(...s, o)); this.up.push(new THREE.WebGLRenderTarget(...s, o)); }
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.s = new THREE.Scene();
    this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.s.add(this.q);
    this.add = quad('uniform sampler2D a; uniform float k; void main(){ gl_FragColor=vec4(min(max(texture2D(a,v).rgb,0.),vec3(24.))*k,1.); }',
      { a: { value: null }, k: { value: 1 } }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor });
    this.dn = quad(`uniform sampler2D a; uniform vec2 p; uniform float th; vec3 s(vec2 o){ vec3 c=texture2D(a,v+o*p).rgb; float l=max(c.r,max(c.g,c.b)); return c*max(l-th,0.)/max(l,1e-4); }
      void main(){ vec3 c=s(vec2(0))*.25; c+=(s(vec2(1,1))+s(vec2(-1,1))+s(vec2(1,-1))+s(vec2(-1,-1)))*.125; c+=(s(vec2(2,0))+s(vec2(-2,0))+s(vec2(0,2))+s(vec2(0,-2)))*.0625; gl_FragColor=vec4(c,1.); }`,
      { a: { value: null }, p: { value: new THREE.Vector2() }, th: { value: 0 } });
    this.us = quad(`uniform sampler2D a,b; uniform vec2 p; vec3 s(float x,float y){ return texture2D(a,v+vec2(x,y)*p).rgb; }
      void main(){ vec3 c=s(0.,0.)*4.+(s(1.,0.)+s(-1.,0.)+s(0.,1.)+s(0.,-1.))*2.+s(1.,1.)+s(-1.,1.)+s(1.,-1.)+s(-1.,-1.); gl_FragColor=vec4(texture2D(b,v).rgb+c/16.*.85,1.); }`,
      { a: { value: null }, b: { value: null }, p: { value: new THREE.Vector2() } });
    this.fin = quad(`uniform sampler2D a,b; uniform float lin,ex,bl,t,fade,white,vig,asp; uniform vec3 lift;
      vec3 aces(vec3 x){ mat3 i=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777), o=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);
        x=i*x; x=(x*(x+.0245786)-.000090537)/(x*(.983729*x+.432951)+.238081); return clamp(o*x,0.,1.); }
      float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      void main(){ vec2 d=v-.5; vec2 ca=d*dot(d,d)*.006;
        vec3 c=vec3(texture2D(a,v+ca).r,texture2D(a,v).g,texture2D(a,v-ca).b); c+=texture2D(b,v).rgb*bl;
        c*=ex; vec2 e=d*vec2(mix(1.,asp,.4),1.); c*=1.-vig*smoothstep(.1,.95,dot(e,e)*2.);
        c=mix(aces(c)+lift*(1.-c/(1.+c))*.5,min(c,vec3(1.)),lin); c=mix(c,vec3(1.),white)*fade;
        c=mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c));
        c+=(h(gl_FragCoord.xy+fract(t*7.13)*911.)-.5)*.022; gl_FragColor=vec4(c,1.); }`,
      { a: { value: null }, b: { value: null }, lin: { value: 0 }, ex: { value: 1 }, bl: { value: .1 }, t: { value: 0 }, fade: { value: 1 }, white: { value: 0 }, vig: { value: .6 }, asp: { value: w / h }, lift: { value: new THREE.Color(.002, .004, .008) } });
  }
  pass(m, target) { this.q.material = m; this.r.setRenderTarget(target); this.r.render(this.s, this.cam); }
  begin() { this.r.setRenderTarget(this.acc); this.r.setClearColor(0, 1); this.r.clear(); }
  sample(scene, camera, k) {
    this.r.setRenderTarget(this.rt); this.r.clear(); this.r.render(scene, camera);
    this.add.uniforms.a.value = this.rt.texture; this.add.uniforms.k.value = k;
    this.r.autoClear = false; this.pass(this.add, this.acc); this.r.autoClear = true;
  }
  end(look, t) {
    let src = this.acc, d = this.dn.uniforms, u = this.us.uniforms, f = this.fin.uniforms;
    this.down.forEach((x, i) => { d.a.value = src.texture; d.p.value.set(1 / src.width, 1 / src.height); d.th.value = i ? 0 : look.threshold ?? .8; this.pass(this.dn, x); src = x; });
    for (let i = this.up.length - 2; i >= 0; i--) { u.a.value = src.texture; u.b.value = this.down[i].texture; u.p.value.set(1 / src.width, 1 / src.height); this.pass(this.us, this.up[i]); src = this.up[i]; }
    f.a.value = this.acc.texture; f.b.value = src.texture; f.t.value = t;
    f.ex.value = look.exposure ?? 1; f.lin.value = look.linear ?? 0; f.bl.value = look.bloom ?? .25; f.fade.value = look.fade ?? 1; f.white.value = look.white ?? 0; f.vig.value = look.vignette ?? .6;
    this.pass(this.fin, null);
  }
}
