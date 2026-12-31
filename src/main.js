import * as THREE from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {EffectComposer} from 'three/examples/jsm/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/examples/jsm/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/examples/jsm/postprocessing/OutputPass.js';
import {picker} from './pick.js';
const $=s=>document.querySelector(s),EXPORT=new URLSearchParams(location.search).has('export'),clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t,sm=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)};
const FONT='"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic UI","Noto Sans JP",sans-serif';
async function unpack(id){const b=Uint8Array.from(atob($('#'+id).textContent),c=>c.charCodeAt(0));return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()}
const [nb,tb,hb,gb]=await Promise.all(['d-net','d-trips','d-trips-h','d-glb'].map(unpack));
const N=JSON.parse(new TextDecoder().decode(nb)),L=N.lines;
// ── 運行データ（時刻は3時からの秒） ──
const T0=3600,DAY=86400,BK=300;
function readDay(b,name,act){const [NT,NP]=new Uint32Array(b,0,2);let o=8;const off=new Uint32Array(b,o,NT+1);o+=4*(NT+1);const tt=new Uint16Array(b,o,NP);o+=2*NP;const ss=new Uint16Array(b,o,NP);o+=2*NP;const ln=new Uint8Array(b,o,NT),nm=new Uint8Array(b,o+NT,NT),buckets=Array.from({length:Math.ceil((T0+DAY)/BK)+2},()=>[]);
 for(let i=0;i<NT;i++)for(let k=Math.floor(tt[off[i]]*2/BK);k<=Math.floor(tt[off[i+1]-1]*2/BK)&&k<buckets.length;k++)buckets[k].push(i);
 const peak=Math.max(...act);return{off,tt,ss,ln,nm,buckets,name,act,peak,peakH:act.indexOf(peak)/6+3}}
const DAYS={weekday:readDay(tb,'平日ダイヤ',N.active),holiday:readDay(hb,'土休日ダイヤ',N.activeHoliday)},PEAK=Math.max(DAYS.weekday.peak,DAYS.holiday.peak);   // グラフの目盛りは共通にして比べやすくする
let day,off,tt,ss,ln,nm,buckets,act;const setDay=k=>{day=k;({off,tt,ss,ln,nm,buckets,act}=DAYS[k])};setDay(new URLSearchParams(location.search).get('day')==='holiday'?'holiday':'weekday');
// ── 画面 ──
const cv=$('#gl'),hud=$('#hud'),hc=hud.getContext('2d'),R=new THREE.WebGLRenderer({canvas:cv,antialias:true,powerPreference:'high-performance',preserveDrawingBuffer:EXPORT});
R.toneMapping=THREE.ACESFilmicToneMapping;const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(40,1,.1,260);scene.fog=new THREE.Fog(0,38,85);scene.background=new THREE.Color();
const hemi=new THREE.HemisphereLight('#cfe4ff','#1a2438',1),sun=new THREE.DirectionalLight('#fff2dc',2);scene.add(hemi,sun);
const rt=new THREE.WebGLRenderTarget(4,4,{type:THREE.HalfFloatType,samples:4}),comp=new EffectComposer(R,rt),bloom=new UnrealBloomPass(new THREE.Vector2(4,4),.5,.55,.35);comp.addPass(new RenderPass(scene,cam));comp.addPass(bloom);comp.addPass(new OutputPass());
const ctl=new OrbitControls(cam,cv);Object.assign(ctl,{enableDamping:true,dampingFactor:.08,minDistance:1.2,maxDistance:120,maxPolarAngle:Math.PI*.47});
let VW=1,VH=1;function size(w,h,dpr){VW=w;VH=h;R.setPixelRatio(dpr);R.setSize(w,h,false);comp.setPixelRatio(dpr);comp.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();hud.width=w*dpr;hud.height=h*dpr;hc.setTransform(dpr,0,0,dpr,0,0)}
const fit=()=>EXPORT?size(1920,1080,1):size(innerWidth,innerHeight,Math.min(devicePixelRatio,2));
// ── 色：濃い紺などは明るくする ──
const col=L.map(l=>{const c=new THREE.Color(l.color),h={};c.getHSL(h,THREE.SRGBColorSpace);if(h.l<.5)c.setHSL(h.h,h.s,mix(h.l,.52,.85),THREE.SRGBColorSpace);return c}),css=col.map(c=>'#'+c.getHexString());
// ── Blenderで作った地形・ランドマーク・車両 ──
const glb=await new GLTFLoader().parseAsync(gb,'');const by={};glb.scene.traverse(x=>{by[x.name]=x});
const landMat=by['陸地'].material=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.95}),rivMat=new THREE.MeshStandardMaterial({roughness:.3,emissive:'#2f7fb8'});by['川'].material=by['湖'].material=rivMat;
const trainSrc=by['電車'];trainSrc.parent.remove(trainSrc);scene.add(glb.scene);
const lamps=[];glb.scene.traverse(x=>{if(x.isMesh&&x.material.name==='明かり'){x.material=x.material.clone();lamps.push(x.material)}});
const strip=(p,c,o,dash)=>{const v=[];for(let i=0;i<p.length;i+=3)v.push(new THREE.Vector3(p[i],p[i+2]+.01,-p[i+1]));const m=dash?new THREE.LineDashedMaterial({color:c,transparent:true,opacity:o,dashSize:.22,gapSize:.13}):new THREE.LineBasicMaterial({color:c,transparent:true,opacity:o}),l=new THREE.Line(new THREE.BufferGeometry().setFromPoints(v),m);if(dash)l.computeLineDistances();scene.add(l)};
strip(N.pref,'#ffe9b8',.85);for(const g of N.ghost)strip(g.p,'#c3d2e4',.6,true);   // 県境と、時刻表データのない路線
// ── 路線 ──
const paths=L.map(l=>{const a=new Float32Array(l.path.length);for(let i=0;i<a.length;i+=3){a[i]=l.path[i]/1000;a[i+1]=l.path[i+2]/1000;a[i+2]=-l.path[i+1]/1000}return a});
const tubes=paths.map((a,k)=>{const n=a.length/3,id=[];for(let i=0;i<n;i+=3)id.push(i);if(id.at(-1)!==n-1)id.push(n-1);const S=6,r=.046,P=[],Nn=[],I=[];
 id.forEach((i,j)=>{const p=id[Math.max(j-1,0)]*3,q=id[Math.min(j+1,id.length-1)]*3;let x=a[q]-a[p],z=a[q+2]-a[p+2];const h=Math.hypot(x,z)||1;x/=h;z/=h;for(let s=0;s<S;s++){const t=s/S*Math.PI*2,c=Math.cos(t),d=Math.sin(t);P.push(a[i*3]-z*c*r,a[i*3+1]+d*r,a[i*3+2]+x*c*r);Nn.push(-z*c,d,x*c);if(j){const b=j*S;I.push(b-S+s,b+s,b+(s+1)%S,b-S+s,b+(s+1)%S,b-S+(s+1)%S)}}});
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(Nn,3));g.setIndex(I);const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:col[k].clone().multiplyScalar(.5),emissive:col[k],emissiveIntensity:.12,roughness:.6,side:THREE.DoubleSide}));scene.add(m);return m});
// ── 駅：円盤と、地下ホームまでの縦の線 ──
const SN=N.stations.length,disc=new THREE.InstancedMesh(new THREE.CylinderGeometry(1,1,.03,18),new THREE.MeshStandardMaterial({color:'#fff',emissive:'#fff',emissiveIntensity:.3}),SN),M4=new THREE.Matrix4();
{const v=[];N.stations.forEach((s,i)=>{const r=.035+.075*Math.sqrt(s.n/320);M4.makeScale(r,1,r).setPosition(s.x,s.z+.02,-s.y);disc.setMatrixAt(i,M4);});scene.add(disc);}
// ── 電車と光の尾 ──
const MAX=300,TAIL=6,parts=[];trainSrc.updateMatrixWorld(true);trainSrc.traverse(x=>{if(!x.isMesh)return;const n=x.material.name,m=n==='車体'?new THREE.MeshStandardMaterial({color:'#fff',roughness:.4}):n==='車窓'?new THREE.MeshBasicMaterial({color:'#fff3cf'}):new THREE.MeshStandardMaterial({color:'#1d2733'});
 if(n==='車体')m.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>','totalEmissiveRadiance+=vColor*uGlow;').replace('#include <common>','#include <common>\nuniform float uGlow;');s.uniforms.uGlow=glow};
 const im=new THREE.InstancedMesh(x.geometry,m,MAX);im.frustumCulled=false;im.userData.body=n==='車体';if(im.userData.body)im.setColorAt(0,col[0]);parts.push(im);scene.add(im)});
var glow={value:.5};
const tail=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshBasicMaterial({transparent:true,opacity:.55,blending:THREE.AdditiveBlending,depthWrite:false}),MAX*TAIL);tail.frustumCulled=false;tail.setColorAt(0,col[0]);scene.add(tail);
const on=L.map(()=>true),count=new Int32Array(L.length);let total=0,trainScale=1.15;
const P=[0,0,0,0,0,0,0];let named=[];const WHITE=new THREE.Color('#fff'),VIA=L.findIndex(l=>l.id==='Tobu.JRTobuConnection'),TN=L.findIndex(l=>l.id==='Tobu.Nikko');
function at(i,T,r){const a=off[i],b=off[i+1]-1,k=T/2;if(k<tt[a]||k>tt[b])return false;let lo=a,hi=b;while(hi-lo>1){const m=lo+hi>>1;tt[m]<=k?lo=m:hi=m}
 const d=tt[hi]-tt[lo],u=d?clamp((k-tt[lo])/d):0,e=u*.55+u*u*(3-2*u)*.45,s=mix(ss[lo],ss[hi],e);let dir=Math.sign(ss[hi]-ss[lo]);if(!dir)dir=Math.sign(ss[b]-ss[a])||1;
 const p=paths[ln[i]],n=p.length/3,f=clamp(s/40,0,n-1.001),j=Math.floor(f),g=f-j,q=j*3;let x=p[q+3]-p[q],y=p[q+4]-p[q+1],z=p[q+5]-p[q+2];const h=(Math.hypot(x,y,z)||1)*dir;x/=h;y/=h;z/=h;
 r[0]=mix(p[q],p[q+3],g)+z*.045;r[1]=mix(p[q+1],p[q+4],g)+.03;r[2]=mix(p[q+2],p[q+5],g)-x*.045;r[3]=x;r[4]=y;r[5]=z;r[6]=L[ln[i]].inside[j];return true}
function trains(T){let n=0,m=0;total=0;named=[];count.fill(0);const c=new THREE.Color(),sc=trainScale,B=buckets[Math.floor(T/BK)]||[];
 for(const i of B){if(!at(i,T,P))continue;const k=ln[i];if(P[6]){count[k===VIA?TN:k]++;total++}if(P[6]&&nm[i]&&on[k])named.push({t:N.names[nm[i]],p:[P[0],P[1],P[2]],c:css[k]});if(!on[k]||n>=MAX)continue;const [x,y,z,a,b,d]=P,h=Math.hypot(a,d)||1,rx=-d/h,rz=a/h,ux=-b*rz*-1*0;
  // 進行方向 f=(a,b,d)、右 r=(-d,0,a)/h、上 u=r×f
  const u0=0*d-rz*b,u1=rz*a-rx*d,u2=rx*b-0*a;M4.set(rx*sc,u0*sc,-a*sc,x,0,u1*sc,-b*sc,y,rz*sc,u2*sc,-d*sc,z,0,0,0,1);for(const p of parts)p.setMatrixAt(n,M4);parts.find(p=>p.userData.body).setColorAt(n,c.copy(col[k]).lerp(WHITE,.35));n++;
  let q=[x,y+.04,z];for(let t=1;t<=TAIL;t++){if(!at(i,T-t*26,P))break;const w=[P[0],P[1]+.04,P[2]],dx=q[0]-w[0],dy=q[1]-w[1],dz=q[2]-w[2],len=Math.hypot(dx,dy,dz);if(len>.01){const s=.05*sc*(1-t/(TAIL+1.5)),hh=Math.hypot(dx,dz)||1,X=-dz/hh*s,Z=dx/hh*s;M4.set(X,0,dx,(q[0]+w[0])/2,0,s*.4,dy,(q[1]+w[1])/2,Z,0,dz,(q[2]+w[2])/2,0,0,0,1);tail.setMatrixAt(m,M4);tail.setColorAt(m++,c.copy(col[k]).multiplyScalar(1.1*(1-(t-1)/TAIL)))}q=w}}
 for(const p of parts){p.count=n;p.instanceMatrix.needsUpdate=true;if(p.instanceColor)p.instanceColor.needsUpdate=true}tail.count=m;tail.instanceMatrix.needsUpdate=true;tail.instanceColor.needsUpdate=true}
// ── 昼と夜 ──
const mixc=(a,b,t)=>new THREE.Color(a).lerp(new THREE.Color(b),t);
function sky(T){const h=T/3600+3,d=sm(4.7,7.2,h)*(1-sm(16.2,18.6,h)),g=Math.max(0,1-Math.abs(h-5.7)/1.3)+Math.max(0,1-Math.abs(h-17.3)/1.4);
 scene.background=mixc('#050914','#1b3854',d).lerp(new THREE.Color('#5a3a4e'),g*.45);scene.fog.color.copy(scene.background);landMat.color.copy(mixc('#5f7396','#ffffff',d)).lerp(new THREE.Color('#ffb48a'),g*.25);rivMat.color.copy(mixc('#1d4f7a','#4aa3d8',d));rivMat.emissiveIntensity=mix(.35,.12,d);
 hemi.intensity=mix(2.1,1.0,d);sun.intensity=mix(1.1,2.0,d);sun.color.copy(mixc('#a9c0ff','#fff4e2',d)).lerp(new THREE.Color('#ff9a5c'),g*.6);const a=(h-6)/12*Math.PI;sun.position.set(Math.cos(a)*24,7+Math.max(0,Math.sin(a))*13,14);bloom.strength=mix(.5,.16,d);glow.value=mix(.9,.6,d);for(const m of lamps)m.emissiveIntensity=mix(1.6,.2,d);const D=cam.position.distanceTo(ctl.target);scene.fog.near=D+14;scene.fog.far=D+60;return d}
// ── カメラ ──
const KEY=[[4,0,47,42,0,0,4.5],[6.4,7,15,24,1.5,0,7],[8,9.5,5.5,11.5,3.8,0,3.6],[10,-.5,5.2,5.2,-5.6,.4,-4.2],[12,4.5,6.5,-.5,-2.6,.4,-7.6],[14,14.5,8,-3,8,.3,-13],[16,20,8.5,12,10,0,4],[18,-4,9,25,-3,0,13],[20.5,-17,14,19,-4,0,4],[24.2,3,13,18,2.5,0,4],[28,0,47,42,0,0,4.5]];
const wide=()=>clamp(.95/cam.aspect,1,1.9),spread=()=>{const f=wide();if(f>1)cam.position.sub(ctl.target).multiplyScalar(f).add(ctl.target)};   // 縦長の画面では少し引く
function tour(h){let i=0;while(i<KEY.length-2&&h>=KEY[i+1][0])i++;const k=j=>KEY[clamp(j,0,KEY.length-1)],a=k(i),b=k(i+1),u=clamp((h-a[0])/(b[0]-a[0])),v=j=>{const p=k(i-1),q=k(i+2),D=b[0]-a[0],m0=i?(b[j]-p[j])/(b[0]-p[0])*D:0,m1=i<KEY.length-2?(q[j]-a[j])/(q[0]-a[0])*D:0,u2=u*u,u3=u2*u;return(2*u3-3*u2+1)*a[j]+(u3-2*u2+u)*m0+(3*u2-2*u3)*b[j]+(u3-u2)*m1};cam.position.set(v(1),v(2),v(3));ctl.target.set(v(4),v(5),v(6));spread();cam.lookAt(ctl.target)}
const VIEW={all:[0,47,42,0,0,4.5],utsu:[9.5,5.5,11.5,3.8,0,3.6],nikko:[-.5,5.2,5.2,-5.6,.4,-4.2],nasu:[14.5,8,-3,8,.3,-13],south:[-4,9,25,-3,0,13],top:[0,66,3.01,0,0,3]};let auto=true,fly=null;
// ── 文字情報（動画にも焼き込む） ──
const geo=(lo,la)=>[(lo-139.79)*Math.cos(36.66*Math.PI/180)*111.32/2.6,(la-36.66)*110.97/2.6],MARK=[['男体山 2,486m',139.4909,36.7651,1.8],['日光白根山 2,578m',139.3759,36.7986,1.86],['茶臼岳（那須岳）1,915m',139.9629,37.1249,1.38],['中禅寺湖',139.468,36.737,.97],['日光東照宮',139.5992,36.7565,1.2],['宇都宮タワー',139.8859,36.5704,.9],['あしかがフラワーパーク',139.5183,36.3152,.33],['谷中湖（渡良瀬遊水地）',139.683,36.225,.05],['東北新幹線（線路のみ）',139.945,36.79,.2],['野岩鉄道（線路のみ）',139.70,36.93,.55],['東北本線（時刻は推定）',140.128,37.035,.42]].map(m=>[m[0],...geo(m[1],m[2]),m[3]]);
const lab=[...N.stations.slice(0,170).map(s=>({t:s.name,p:[s.x,s.z+.06,-s.y],a:0,n:s.lines.length})),...MARK.map(m=>({t:m[0],p:[m[1],m[3],-m[2]],a:0,mark:1}))];lab.splice(8,0,...lab.splice(-MARK.length));
const V3=new THREE.Vector3(),SUB=L.map((l,i)=>i).filter(i=>L[i].id!=='Tobu.JRTobuConnection');
function rr(x,y,w,h,r){hc.beginPath();hc.roundRect(x,y,w,h,r);hc.fill()}
const say=(h,n)=>h<5.4&&n<20?(n?'始発が動きだす':'始発を待つ、静かな線路'):h<6.8?'始発から、通勤・通学の列車が増えていく':h<9?'朝。県内がいちばんにぎわう時間':h<16?'日中。街と、日光・鬼怒川などの観光地を結ぶ':h<19.6?'夕方から夜。帰りの列車が増える':h<23.6?'夜。本数が少しずつ減っていく':n?'終電の時間。最後の列車が終点へ向かう':'県内の列車がすべて止まり、次の始発を待つ';
function shade(x,y,rx,ry){hc.save();hc.translate(x,y);hc.scale(rx,ry);const g=hc.createRadialGradient(0,0,0,0,0,1);g.addColorStop(0,'rgba(5,10,24,.86)');g.addColorStop(.55,'rgba(5,10,24,.7)');g.addColorStop(1,'rgba(5,10,24,0)');hc.fillStyle=g;hc.fillRect(-1,-1,2,2);hc.restore()}
let G={x:0,y:0,w:1,h:1};
function drawHUD(T,step){const W=VW,H=VH,c=hc,small=W<760,u=small?.62:clamp(Math.min(W/1920,H/1080),.6,1.6),h=T/3600+3,hh=Math.floor(h)%24,mm=Math.floor(h*60)%60;c.clearRect(0,0,W,H);c.textBaseline='alphabetic';
 const f=(z,w=600)=>c.font=`${w} ${z*u}px ${FONT}`;const pad=44*u;
 // 駅名
 const used=[];const pw=Math.min(W,(small?300:560)*u+pad);used.push([0,0,pw,(small?250:270)*u],[0,H-(EXPORT?190*u:64+150*u),W,H]);if(!small)used.push([W-330*u,0,W,(110+SUB.length*30+40)*u]);
 // 名前のある列車（特急・SL）。駅名より優先して読めるよう、先に置き場所を決める
 for(const t of named){V3.set(t.p[0],t.p[1]+.12,t.p[2]).project(cam);const x=(V3.x+1)/2*W,y=(1-V3.y)/2*H-12*u;if(V3.z>1||x<0||x>W)continue;f(15,700);const w=c.measureText(t.t).width+16*u,bx=[x-w/2,y-22*u,x+w/2,y];if(used.some(b=>bx[0]<b[2]&&bx[2]>b[0]&&bx[1]<b[3]&&bx[3]>b[1]))continue;used.push(bx);c.fillStyle=t.t.startsWith('SL')?'#ffd06e':'rgba(8,16,34,.88)';rr(...bx.slice(0,2),w,22*u,6*u);c.fillStyle=t.t.startsWith('SL')?'#10192b':'#fff';c.textAlign='center';c.fillText(t.t,x,y-6*u)}
 let shown=0;const lim=small?12:34;for(const l of lab){V3.set(...l.p).project(cam);const x=(V3.x+1)/2*W,y=(1-V3.y)/2*H;f(l.mark?17:l.n>=2?21:17,l.mark?500:700);l.w=l.w&&l.wu===u?l.w:c.measureText(l.t).width;l.wu=u;const bx=[x-l.w/2-8*u,y-40*u,x+l.w/2+8*u,y-10*u];let ok=V3.z<1&&x>0&&x<W&&y>30*u&&y<H&&shown<lim&&V3.set(...l.p).distanceTo(cam.position)<130;if(ok)for(const b of used)if(bx[0]<b[2]&&bx[2]>b[0]&&bx[1]<b[3]&&bx[3]>b[1]){ok=false;break}if(ok){used.push(bx);shown++}
  l.a=clamp(l.a+(ok?1:-1)*step*4);if(l.a<=0)continue;c.globalAlpha=l.a;c.textAlign='center';c.lineJoin='round';c.lineWidth=5*u;c.strokeStyle='rgba(6,12,26,.82)';c.strokeText(l.t,x,y-17*u);c.fillStyle=l.mark?'#ffd9a0':'#fff';c.fillText(l.t,x,y-17*u);c.globalAlpha=1}
 // 左上
 shade(0,0,760*u,400*u);
 c.textAlign='left';c.fillStyle='#cfe0f5';f(24,600);c.fillText('栃木の電車 24時間',pad,58*u);f(112,700);c.fillStyle='#fff';const S=`${String(hh).padStart(2,'0')}:${String(mm).padStart(2,'0')}`;c.fillText(S,pad-5*u,160*u);const sw=c.measureText(S).width;f(22,500);c.fillStyle='#cfe0f5';c.fillText(DAYS[day].name,pad+sw+12*u,158*u);
 f(26,700);c.fillStyle='#ffe08a';const ct=`いま 県内を ${total.toLocaleString()} 本が走行中`;c.fillText(ct,pad,205*u);f(20,500);c.fillStyle='#e6eefb';c.fillText(say(h,total),pad,238*u);
 // 右：路線ごとの本数
 if(!small){const x=W-300*u,y0=pad+6*u;shade(W,200*u,560*u,620*u);f(19,700);c.fillStyle='#cfe0f5';c.fillText('県内を走行中の本数',x-20*u,y0+14*u);let y=y0+50*u,sub=0;
  for(const i of SUB){const n=count[i];sub+=n;c.globalAlpha=on[i]?1:.3;c.fillStyle=css[i];rr(x-20*u,y-14*u,16*u,16*u,4*u);c.fillStyle='#f3f7ff';f(18,600);c.textAlign='left';c.fillText(L[i].name,x+6*u,y);c.fillStyle=css[i];rr(x+164*u,y-12*u,Math.max(n?3*u:0,n*3.6*u),12*u,3*u);c.fillStyle='#f3f7ff';c.textAlign='right';c.fillText(n,W-pad+4*u,y);c.globalAlpha=1;y+=30*u}
  }
 // 下：1日の本数
 const gx=pad,gw=W-pad*2,gh=74*u,gy=EXPORT?H-66*u-gh:H-64-30*u-gh;G={x:gx,y:gy,w:gw,h:gh};const g3=c.createLinearGradient(0,gy-70*u,0,H);g3.addColorStop(0,'rgba(5,10,24,0)');g3.addColorStop(.4,'rgba(5,10,24,.72)');c.fillStyle=g3;c.fillRect(0,gy-70*u,W,H);
 const X=v=>gx+(v-4)/24*gw,Y=v=>gy+gh-v/PEAK*gh,area=e=>{c.beginPath();c.moveTo(gx,gy+gh);for(let k=6;k<=144;k++){const v=k/6+3;if(v>e){const p=act[k-1],q=act[k];c.lineTo(X(e),Y(mix(p,q,clamp((e-v)*6+1))));break}c.lineTo(X(v),Y(act[k]))}c.lineTo(X(Math.min(e,28)),gy+gh);c.closePath()};
 c.fillStyle='rgba(150,185,225,.28)';area(28);c.fill();if(day==='holiday'){const w=DAYS.weekday.act;c.beginPath();for(let k=6;k<=144;k++)c.lineTo(X(k/6+3),Y(w[k]));c.strokeStyle='rgba(207,224,245,.75)';c.lineWidth=1.5*u;c.setLineDash([5*u,4*u]);c.stroke();c.setLineDash([])}c.fillStyle='rgba(255,208,110,.85)';area(h);c.fill();c.fillStyle='#fff';c.fillRect(X(h)-1.5*u,gy-8*u,3*u,gh+8*u);
 f(17,500);c.textAlign='center';c.fillStyle='#cfe0f5';for(let v=4;v<=28;v+=small?6:2)c.fillText(`${v%24}時`,clamp(X(v),pad+10*u,W-pad-10*u),gy+gh+24*u);
 c.textAlign='left';f(17,600);const {peak,peakH}=DAYS[day];c.fillText(day==='holiday'?'1日の走行本数（点線は平日）':'1日の走行本数',gx,gy-14*u);c.textAlign='center';const pm=Math.round(peakH*60);if(!small)c.fillText(`最多 ${peak.toLocaleString()}本（${Math.floor(pm/60)}:${String(pm%60).padStart(2,'0')}ごろ）`,X(peakH)+120*u,gy-14*u);
 c.textAlign=small?'left':'right';f(13.5,500);c.fillStyle='#a9bdd6';c.fillText(small?'Mini Tokyo 3D / © OpenStreetMap / 国土地理院 / *時刻は推定（gtfs-gis.jp）':'時刻表・線路：Mini Tokyo 3D (MIT)　県境・川：© OpenStreetMap contributors　地形：国土地理院 標高タイル（高さは1.9倍）　*本数：gtfs-gis.jp（CC BY 4.0）、時刻は推定',small?pad:W-pad,small?gy-34*u:EXPORT?H-14*u:gy-14*u)}
// ── 進行 ──
let T=T0,playing=true,secs=96;const hour=()=>T/3600+3;
function draw(step){sky(T);trainScale=clamp(cam.position.distanceTo(ctl.target)/wide()/16,1,2.9);trains(T);cam.updateMatrixWorld();comp.render();drawHUD(T,step)}
fit();
if(EXPORT){document.body.classList.add('export');window.renderFrame=async(i,n)=>{T=T0+i/n*DAY;tour(hour());draw(1/30);const c=window._c||(window._c=Object.assign(document.createElement('canvas'),{width:1920,height:1080})),x=c.getContext('2d');x.drawImage(cv,0,0,1920,1080);x.drawImage(hud,0,0);return new Promise(r=>c.toBlob(r,'image/jpeg',.93))};
 window.run=async(a,b,n)=>{for(let i=Math.max(0,a-12);i<b;i++){const j=await renderFrame(i,n);if(i>=a)await fetch('/frame?i='+i,{method:'POST',body:j});window.done=i}window.finished=true}}
else{
 addEventListener('resize',fit);const play=$('#play'),scrub=$('#scrub');
 const setPlay=v=>{playing=v;play.textContent=v?'一時停止':'再生';play.setAttribute('aria-pressed',v)};play.onclick=()=>setPlay(!playing);
 const views=[...document.querySelectorAll('[data-v]')],mark=v=>views.forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===v));
 const go=v=>{mark(v);auto=v==='auto';if(auto)fly=null;else{const f=wide(),[x,y,z,a,b,c]=VIEW[v];fly={a:[...cam.position,...ctl.target],b:[a+(x-a)*f,b+(y-b)*f,c+(z-c)*f,a,b,c],t:0}}};views.forEach(b=>b.onclick=()=>go(b.dataset.v));
 ctl.addEventListener('start',()=>{if(auto||fly){auto=false;fly=null;mark('')}});$('#speed').onchange=e=>secs=+e.target.value;
 scrub.oninput=()=>{T=T0+ +scrub.value*60};addEventListener('keydown',e=>{if(e.code==='Space'&&!/BUTTON|INPUT|SELECT|SUMMARY/.test(e.target.tagName)){e.preventDefault();setPlay(!playing)}});
 const days=[...document.querySelectorAll('[data-day]')],chooseDay=k=>{setDay(k);days.forEach(b=>b.setAttribute('aria-pressed',b.dataset.day===k))};days.forEach(b=>b.onclick=()=>chooseDay(b.dataset.day));chooseDay(day);
 // 路線えらび
 const OPN={'JR-East':'JR東日本',Tobu:'東武鉄道'},box=$('#lines'),groups={};L.forEach((l,i)=>(groups[OPN[l.op]||'LRT・第三セクター']??=[]).push(i));
 const upd=()=>{L.forEach((l,i)=>{tubes[i].material.transparent=!on[i];tubes[i].material.opacity=on[i]?1:.07;tubes[i].material.depthWrite=on[i];tubes[i].material.needsUpdate=true});box.querySelectorAll('input').forEach(x=>x.checked=on[x.value])};
 for(const n of ['JR東日本','東武鉄道','LRT・第三セクター']){const d=document.createElement('fieldset');d.append(Object.assign(document.createElement('legend'),{textContent:n}));for(const i of groups[n]||[]){const e=document.createElement('label'),x=Object.assign(document.createElement('input'),{type:'checkbox',value:i,checked:true}),s=document.createElement('i');s.style.background=css[i];x.onchange=()=>{on[i]=x.checked;upd()};e.append(x,s,L[i].name);d.append(e)}box.append(d)}
 const set=fn=>{L.forEach((l,i)=>on[i]=fn(i));upd()};$('#p-all').onclick=()=>set(()=>true);$('#p-sub').onclick=()=>set(i=>L[i].op==='Tobu');$('#p-jr').onclick=()=>set(i=>L[i].op==='JR-East');$('#p-none').onclick=()=>set(()=>false);
 if(matchMedia('(prefers-reduced-motion: reduce)').matches){tour(8);T=T0+4*3600;setPlay(false);go('all')}
 // 路線をクリックすると名前を出す
 const pk=picker(cv,cam,[...L.map((l,i)=>({name:l.name.replace('*','（時刻は推定）'),color:css[i],path:paths[i],on:()=>on[i],mat:tubes[i].material})),...N.ghost.map(g=>({name:g.name+'（線路のみ）',color:'#c3d2e4',path:Float32Array.from(g.p,(_,i)=>i%3===0?g.p[i]:i%3===1?g.p[i+1]:-g.p[i-1]),on:()=>true}))],N.stations.map(s=>({name:s.name,at:[s.x,s.z+.02,-s.y],r:.035+.075*Math.sqrt(s.n/320),lines:s.lines})));
 let last=performance.now();window.tick=now=>{const dt=Math.min(.1,Math.max(0,(now-last)/1000));last=now;if(playing){T+=DAY/secs*dt;if(T>=T0+DAY)T-=DAY}if(auto)tour(hour());else if(fly){fly.t=Math.min(1,fly.t+dt/1.6);const e=sm(0,1,fly.t),v=fly.a.map((p,i)=>mix(p,fly.b[i],e));cam.position.set(...v.slice(0,3));ctl.target.set(...v.slice(3));cam.lookAt(ctl.target);if(fly.t>=1)fly=null}else ctl.update();
  draw(dt);pk.update();if(document.activeElement!==scrub||playing)scrub.value=Math.round((T-T0)/60);scrub.setAttribute('aria-valuetext',`${Math.floor(hour())%24}時${Math.floor(hour()*60)%60}分`);Object.assign(scrub.style,{left:G.x+'px',top:G.y+'px',width:G.w+'px',height:G.h+'px'})};
 window.app={pk,get day(){return day},set day(k){chooseDay(k)},set T(v){T=v},get T(){return T},go,get total(){return total},on};
 (function loop(n){tick(n);requestAnimationFrame(loop)})(last);}
window.ready=true;$('#load').remove();
