import * as F from '/home/user/nextjs-boilerplate/public/reklam/fizik.js';import assert from 'assert';
const {M}=F,e=F.motion(F.TRIP);assert(Math.abs(e.y-16)<1e-9&&Math.abs(e.v)<1e-9&&Math.abs(e.a)<1e-9);
let mv=0,mr=0,tq=0,p=0;const dt=1e-3;for(let t=0;t<F.TRIP;t+=dt){const s=F.motion(t),n=F.motion(t+dt),f=F.forces(s);assert(Math.abs((n.y-s.y)/dt-(s.v+n.v)/2)<1e-5);assert(Math.abs((n.v-s.v)/dt)<=M.a+1e-6);mv=Math.max(mv,s.v);mr=Math.max(mr,f.ratio);tq=Math.max(tq,f.torque);p=Math.max(p,f.torque*s.v/M.r)}
assert(mv<=M.v+1e-9);assert(mr<F.tractionLimit,'halat kayar');
const lim=1.25*M.v+.25/M.v;assert(M.trip>=1.15*M.v&&M.trip<=lim);assert(2*M.r/M.rope>=40);
// serbest düşmede yavaşlama 0,2g-1g; süreklilik; enerji
const mean=F.TEST.vmax/(F.TEST.stop-F.TEST.grip);assert(mean>.2*F.G&&mean<F.G);for(let t=0;t<.8;t+=1e-4){const a=F.drop(t),b=F.drop(t+1e-4);assert(Math.abs(b.s-a.s-(a.v+b.v)/2e4)<1e-6)}
for(const y of[0,5,16]){const b=F.cableLoop(y);assert(Math.abs((9-b)+(y-.3-b)+Math.PI*.2-F.CABLE.L)<1e-9);assert(b>-1.5)}
const s=F.motion(6.5),f=F.forces(s);console.log({seyir:F.TRIP,CW:F.CW,sarilma:F.wrap*180/Math.PI,sinir:F.tractionLimit,enbuyukOran:mr,maxTork:tq,maxkW:p/1000,sabitTork:f.torque,sabitkW:f.torque*8/1000,TEST:F.TEST,ustSinir:lim,cwEnSon:F.cwDrop(1)})
const st=F.forces({y:0,a:0},1.25*M.Q);console.log('125% yük oranı',st.ratio);assert(st.ratio<F.tractionLimit)
