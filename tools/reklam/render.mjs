// node render.mjs outDir W H samples start end step [t,t,t]
import {createRequire} from 'module';import fs from 'fs';import path from 'path';import http from 'http';
const r=createRequire('/');const {chromium}=r('playwright');
const [,,out,W,H,N,mode,...a]=process.argv;const root=process.env.ROOT||'/home/user/nextjs-boilerplate/public/reklam',MOD=process.env.MOD||'film',nm='/tmp/claude-0/s/826362613219/scratchpad/w/node_modules';
fs.mkdirSync(out,{recursive:true});
const page0=`<!doctype html><style>@font-face{font-family:Sora;font-weight:300;src:url(/fonts/sora-latin-ext-300-normal.woff2);unicode-range:U+0100-02BA}@font-face{font-family:Sora;font-weight:300;src:url(/fonts/sora-latin-300-normal.woff2);unicode-range:U+0000-00FF,U+0131}@font-face{font-family:Sora;font-weight:600;src:url(/fonts/sora-latin-ext-600-normal.woff2);unicode-range:U+0100-02BA}@font-face{font-family:Sora;font-weight:600;src:url(/fonts/sora-latin-600-normal.woff2);unicode-range:U+0000-00FF,U+0131}</style><script type=importmap>{"imports":{"three":"/three/build/three.module.js"}}</script><canvas id=c></canvas><script type=module>
import {createFilm,drawTitles} from '/${MOD}.js';await Promise.all([300,600].map(w=>document.fonts.load(w+' 40px Sora','aşğıİ')));
const c=document.getElementById('c'),f=createFilm(c,${W},${H},{samples:${N},msaa:0});const o=document.createElement('canvas');o.width=${W};o.height=${H};const g=o.getContext('2d');const T=document.createElement('canvas');T.width=${W};T.height=${H};const tg=T.getContext('2d');
window.shoot=t=>{f.render(t);drawTitles(tg,${W},${H},t);g.drawImage(c,0,0);g.drawImage(T,0,0);return o.toDataURL('image/jpeg',.96).slice(23)};window.ok=1;</script>`;
const srv=http.createServer((q,s)=>{const u=q.url.split('?')[0];if(u=='/'){s.setHeader('content-type','text/html');return s.end(page0)}const f=u.startsWith('/three/')?nm+u:root+u;try{s.setHeader('content-type',f.endsWith('js')?'text/javascript':'application/octet-stream');s.end(fs.readFileSync(f))}catch{s.statusCode=404;s.end()}}).listen(0);
const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage();
p.on('console',m=>['error','warning'].includes(m.type())&&!/ReadPixels|favicon|404/.test(m.text())&&console.log(m.text().slice(0,900)));p.on('pageerror',e=>console.log('ERR',e.stack));
await p.goto('http://localhost:'+srv.address().port+'/');await p.waitForFunction('window.ok',null,{timeout:120000});p.setDefaultTimeout(0);
if(mode=='at')for(const t of a[0].split(',')){const s=Date.now();fs.writeFileSync(path.join(out,`t${(+t).toFixed(2).padStart(5,'0')}.jpg`),Buffer.from(await p.evaluate(t=>shoot(t),+t),'base64'));console.log(t,Date.now()-s,'ms')}
else for(;;){ // kare kuyruğu: her işçi sıradaki kareyi kilitleyerek alır
 let i=-1;for(let k=+a[0];k<+a[1];k++){try{fs.closeSync(fs.openSync(path.join(out,k+'.lock'),'wx'));i=k;break}catch{}}
 if(i<0)break;const n=path.join(out,String(i).padStart(4,'0')+'.jpg');fs.writeFileSync(n+'.tmp',Buffer.from(await p.evaluate(t=>shoot(t),i/24),'base64'));fs.renameSync(n+'.tmp',n)}
await b.close();srv.close();
