// Boğaz esintili prosedürel şehir: gökyüzü, su, binalar ve asma köprü aynı ışık fonksiyonunu paylaşır.
import * as THREE from 'three';
import { rng, mesh, box, instances, glow } from './core.js';

export const GLSL_SKY = `
uniform float dawn;
const vec3 SUN=normalize(vec3(.30,.075,-1.));
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vn(p); p=p*2.03+7.1; a*=.5; } return s; }
vec3 skyBase(vec3 d){
  float y=max(d.y,0.), s=max(dot(d,SUN),0.);
  vec3 night=mix(vec3(.030,.055,.12),vec3(.003,.007,.022),pow(y,.45));
  vec3 day=mix(vec3(1.05,.50,.27),vec3(.52,.36,.42),smoothstep(0.,.16,y)); day=mix(day,vec3(.13,.24,.46),smoothstep(.08,.55,y));
  day=mix(day*vec3(.55,.68,.95),day,pow(s,1.5)); day+=vec3(1.,.42,.14)*pow(s,14.)*.7;
  return mix(night+vec3(.10,.045,.03)*exp(-y*14.),day,dawn);
}
vec3 sky(vec3 d){
  vec3 c=skyBase(d); float s=max(dot(d,SUN),0.);
  if(d.y>.0){ vec2 q=d.xz/(d.y+.12); float n=smoothstep(.45,.8,fbm(q*vec2(.55,1.5)+3.)); float lit=pow(s,4.);
    c=mix(c,mix(vec3(.02,.03,.06),mix(vec3(.42,.33,.42),vec3(1.5,.72,.42),lit),dawn),n*.62*smoothstep(0.,.08,d.y)); }
  c+=vec3(1.,.62,.32)*(smoothstep(.99935,.9997,s)*16.+pow(s,300.)*2.)*smoothstep(.35,.9,dawn);
  return c;
}`;

export function buildCity() {
  const scene = new THREE.Scene(), uniforms = { dawn: { value: 0 } }, rand = rng(1453);
  const strait = (z) => 270 + 70 * Math.sin(z / 420 + 1), HALF = 165;
  const dome = new THREE.Mesh(new THREE.SphereGeometry(5000, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms, vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `${GLSL_SKY} varying vec3 d; void main(){ gl_FragColor=vec4(sky(normalize(d)),1.); }` }));
  dome.frustumCulled = false; dome.renderOrder = -1; dome.onBeforeRender = (_, __, c) => { dome.position.set(c.position.x, 0, c.position.z); dome.updateMatrixWorld(); dome.modelViewMatrix.multiplyMatrices(c.matrixWorldInverse, dome.matrixWorld); }; scene.add(dome);

  const HAZE = 'vec3 haze(vec3 c,vec3 w){ vec3 r=w-cameraPosition; float d=length(r); vec3 h=normalize(vec3(r.x,abs(r.y)*.2+8.,r.z)); return mix(c,skyBase(h),(1.-exp(-d*d*mix(1.6e-7,3.4e-7,dawn)))*.96); }';
  // zemin + su
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000), new THREE.ShaderMaterial({ uniforms, vertexShader: 'varying vec3 w; void main(){ vec4 p=modelMatrix*vec4(position,1.); w=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }',
    fragmentShader: `${GLSL_SKY} ${HAZE} varying vec3 w; void main(){
      float cx=270.+70.*sin(w.z/420.+1.); float e=abs(w.x-cx); vec3 v=normalize(w-cameraPosition), c;
      if(e<165.){ float dist=length(w-cameraPosition), k=1./(1.+dist*.0012); vec2 p=w.xz*vec2(.11,.16);
        vec2 n=(vec2(vn(p),vn(p+31.))-.5+.5*(vec2(vn(p*3.1),vn(p*3.1+9.))-.5))*.24*k; vec3 N=normalize(vec3(n.x,1.,n.y)), R=reflect(v,N); R.y=abs(R.y);
        float f=.04+.96*pow(1.-max(dot(-v,N),0.),4.); c=mix(vec3(.004,.012,.024)*(1.+dawn*3.),skyBase(R),f);
        vec3 q=normalize(R); float g=pow(max(dot(normalize(vec3(q.x,q.y*.35+.02,q.z)),normalize(vec3(SUN.x,.045,SUN.z))),0.),420.); c+=vec3(1.7,.8,.38)*g*dawn*1.5;
        c+=vec3(1.,.6,.3)*exp(-(165.-e)*.05)*.10*(1.-dawn)*vn(vec2(w.z*.09,0.)); }
      else { vec2 g=abs(fract(w.xz/46.)-.5); float r=smoothstep(.44,.5,max(g.x,g.y)); c=mix(vec3(.006,.009,.015),vec3(.05,.055,.07),dawn)+vec3(1.,.5,.2)*r*.32*(1.-.85*dawn)*(.4+vn(w.xz*.2)); }
      gl_FragColor=vec4(haze(c,w),1.); }` })); ground.rotation.x = -Math.PI / 2; ground.frustumCulled = false; scene.add(ground);

  // binalar
  const facade = (hero) => new THREE.ShaderMaterial({ uniforms, defines: hero ? { HERO: 1 } : {}, vertexShader: `varying vec3 w,n; varying float id; varying float top;
    void main(){ mat4 m=modelMatrix;
    #ifdef USE_INSTANCING
      m=modelMatrix*instanceMatrix;
    #endif
      vec4 p=m*vec4(position,1.); w=p.xyz; n=normalize(normal); id=fract(m[3].x*.137+m[3].z*.071); top=m[3].y*2.; gl_Position=projectionMatrix*viewMatrix*p; }`,
    fragmentShader: `${GLSL_SKY} ${HAZE} varying vec3 w,n; varying float id,top; void main(){
      vec3 v=normalize(w-cameraPosition), c; float roof=step(.5,n.y);
      vec3 base=mix(vec3(.10,.12,.16),vec3(.30,.25,.22),step(.55,id))*(.6+.6*fract(id*7.)); float sl=max(dot(n,normalize(vec3(.3,.25,-1.))),0.);
      vec3 amb=mix(vec3(.02,.03,.06),vec3(.34,.33,.42),dawn); c=base*(amb+vec3(1.9,.95,.5)*sl*dawn);
      #ifdef HERO
        vec2 cs=vec2(2.6,4.); 
      #else
        vec2 cs=vec2(2.8,3.3);
      #endif
      if(roof<.5){ vec2 q=vec2(abs(n.x)>.5?w.z:w.x,w.y)/cs, i=floor(q), f=fract(q); vec2 fw=fwidth(q); float fade=clamp(1.3-max(fw.x,fw.y)*1.3,0.,1.);
        #ifdef HERO
          vec2 m=smoothstep(vec2(0.),fw+.015,f-vec2(.03,.05))*smoothstep(vec2(0.),fw+.015,vec2(.97,.95)-f); float win=m.x*m.y;
        #else
          vec2 m=step(vec2(.2,.28),f)*step(f,vec2(.8,.8)); float win=mix(.36,m.x*m.y,fade);
        #endif
        float r=h21(i+id*91.), on=step(mix(.62,.9,dawn),r); on=mix(mix(.38,.1,dawn),on,fade);
        vec3 warm=mix(vec3(1.,.62,.3),vec3(.75,.86,1.),step(.82,h21(i*1.7+id*13.)));
        vec3 R=reflect(v,n); R.y=abs(R.y); float fr=.08+.92*pow(1.-max(dot(-v,n),0.),3.);
        #ifdef HERO
          R=normalize(R+.012*(vec3(h21(i),h21(i+5.),h21(i+9.))-.5)); vec3 gl=skyBase(R)*(.35+.65*fr)+vec3(.004,.01,.02); c=mix(vec3(.05,.06,.075)*(amb*3.),gl,win); c+=warm*win*on*step(.72,r)*mix(.5,.12,dawn)*(.5+.5*f.y);
        #else
          c=mix(c,skyBase(R)*fr*.8,win*.8); c+=warm*win*on*mix(1.05,.35,dawn)*(.4+r*.8);
        #endif
      }
      gl_FragColor=vec4(haze(c,w),1.); }` });
  const list = [];
  for (let gz = 260; gz > -3400; gz -= 46) for (let gx = -1500; gx < 2100; gx += 46) {
    const z = gz + (rand() - .5) * 10, x = gx + (rand() - .5) * 10, e = Math.abs(x - strait(z)) - HALF; const d = Math.hypot(x, z);
    if (e < 26 || d < 62 || (gz > -40 && gx > 30 && gx < 160)) continue; if (Math.abs(x) > 500 + -z * .75 + 200) continue; if (rand() < .1) continue;
    const hill = 26 * (1 + Math.sin(x / 260 + 2) * Math.cos(z / 330)) * Math.min(1, e / 260), cbd = Math.exp(-(((x + 420) / 260) ** 2) - ((z + 1100) / 420) ** 2) + .8 * Math.exp(-(((x - 900) / 240) ** 2) - ((z + 1500) / 380) ** 2);
    let hh = 13 + rand() * 20 + hill; if (rand() < cbd * .75) hh += 60 + rand() * 170 * cbd; const wx = 20 + rand() * 15, wz = 20 + rand() * 15; list.push({ p: [x, hh / 2, z], s: [wx, hh, wz] });
    if (hh > 110) list.push({ p: [x, hh + 9, z], s: [wx * .6, 18, wz * .6] });
  }
  instances(box(1, 1, 1), facade(false), list, scene);
  mesh(box(40, 262, 40), facade(true), 0, 131, 0, scene);

  // asma köprü
  const bz = -900, cx = strait(bz), bridge = new THREE.MeshBasicMaterial(); const B = new THREE.Group(); B.position.set(cx, 0, bz); scene.add(B);
  mesh(box(560, 4, 20), bridge, 0, 44, 0, B); const S = 150, dots = [], hang = [];
  for (const s of [-1, 1]) { for (const z of [-9, 9]) mesh(box(7, 118, 5), bridge, s * S, 59, z, B); for (const y of [60, 88, 114]) mesh(box(6, 5, 20), bridge, s * S, y, 0, B); }
  const yc = (x) => { const a = Math.abs(x); return a < S ? 51 + 66 * (x / S) ** 2 : 117 - (a - S) * .56; };
  for (const z of [-9, 9]) { const pts = []; for (let x = -270; x <= 270; x += 10) pts.push(new THREE.Vector3(x, yc(x), z)); mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 160, .9, 6), bridge, 0, 0, 0, B);
    for (let x = -265; x <= 265; x += 7.5) { const y = yc(x); dots.push({ p: [x, y + 1, z] }); if (y > 47) hang.push({ p: [x, (y + 46) / 2, z], s: [.35, y - 46, .35] }); dots.push({ p: [x, 47, z], s: [.7, .7, .7] }); } }
  instances(box(1, 1, 1), bridge, hang, B); instances(new THREE.SphereGeometry(1, 8, 6), glow(0x9cc8ff, 3), dots, B);

  // sahilde kubbe ve minare silueti
  const M = new THREE.Group(); M.position.set(strait(-520) - HALF - 34, 0, -520); M.scale.setScalar(1.25); scene.add(M);
  mesh(box(46, 24, 46), bridge, 0, 12, 0, M); const D = (r, x, y, z) => mesh(new THREE.SphereGeometry(r, 32, 16, 0, 7, 0, Math.PI / 2), bridge, x, y, z, M); D(17, 0, 30, 0); mesh(new THREE.CylinderGeometry(17, 17, 8, 32), bridge, 0, 27, 0, M); for (const [x, z] of [[-17, 0], [17, 0], [0, 17], [0, -17]]) D(10, x, 24, z);
  for (const [x, z] of [[-27, 27], [27, 27], [-27, -27], [27, -27]]) { mesh(new THREE.CylinderGeometry(1.5, 2.1, 62, 12), bridge, x, 31, z, M); mesh(new THREE.CylinderGeometry(3, 2.2, 2, 12), bridge, x, 46, z, M); mesh(new THREE.ConeGeometry(2, 13, 12), bridge, x, 68, z, M); }
  return { scene, uniforms, bridge };
}
