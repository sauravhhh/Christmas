#!/usr/bin/env python3
"""Merry Christmas bouquet, in the style of the LilyBouquet site.

Generates index.html, icon.svg and manifest.json next to this file.
The page is a single canvas: an ASCII-letter point-cloud Christmas bouquet
(poinsettias, cream roses, holly, gold baubles and berries in a burgundy
paper wrap with a gold ribbon) that grows in as falling dust, blooms open,
then slowly rotates on a black background with a small monospace HUD.
No libraries, no images.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Merry Christmas</title>
<meta name="description" content="A Christmas bouquet that grows and blooms in ASCII letters. Merry Christmas.">
<meta name="theme-color" content="#050505">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<link rel="manifest" href="manifest.json">
<style>
  *{margin:0;padding:0;box-sizing:border-box;-webkit-tap-highlight-color:transparent}
  html,body{height:100%;background:#050505;overflow:hidden}
  body{font-family:Consolas,"JetBrains Mono","Courier New",monospace;
    -webkit-user-select:none;user-select:none}
  #stage{position:fixed;inset:0;background:#050505;touch-action:none;cursor:pointer}
  canvas{display:block;width:100%;height:100%}
  .title{position:fixed;top:calc(env(safe-area-inset-top,0px) + 28px);left:0;right:0;
    padding:0 20px;text-align:center;pointer-events:none;opacity:0;
    animation:fade 2.4s ease 1.1s forwards}
  .title h1{font-family:Georgia,"Times New Roman",serif;font-style:italic;font-weight:400;
    font-size:clamp(31px,8.2vw,45px);line-height:1.08;color:#f5ecd7;
    letter-spacing:.015em;text-wrap:balance;text-shadow:0 2px 24px rgba(0,0,0,.55)}
  .title .rule{width:52px;height:1px;margin:14px auto 0;opacity:.85;
    background:linear-gradient(90deg,transparent,#c9a45c,transparent)}
  .title .wish{font-family:Georgia,"Times New Roman",serif;font-style:italic;
    font-size:clamp(12px,3.35vw,14.5px);line-height:1.45;color:#e6d7b8;
    max-width:560px;margin:12px auto 0;text-wrap:balance;
    text-shadow:0 1px 16px rgba(0,0,0,.6)}
  #hud{position:fixed;left:calc(env(safe-area-inset-left,0px) + 20px);
    bottom:calc(env(safe-area-inset-bottom,0px) + 18px);
    font-size:11.5px;line-height:1.7;letter-spacing:.01em;color:#7f7f7f;
    pointer-events:none;white-space:pre}
  #hud b{font-weight:400;color:#c8c8c8}
  #hint{position:fixed;right:calc(env(safe-area-inset-right,0px) + 20px);
    bottom:calc(env(safe-area-inset-bottom,0px) + 18px);
    font-size:10.5px;line-height:1.7;letter-spacing:.02em;color:#666;
    pointer-events:none;opacity:0;animation:fade 2s ease 4s forwards}
  @media (max-width:380px){
    .title{top:calc(env(safe-area-inset-top,0px) + 22px);padding:0 16px}
    .title .rule{margin-top:12px}
    .title .wish{margin-top:10px}
    #hud{left:calc(env(safe-area-inset-left,0px) + 18px);font-size:11px}
    #hint{right:calc(env(safe-area-inset-right,0px) + 18px);font-size:10px}
  }
  @keyframes fade{to{opacity:1}}
  @media (prefers-reduced-motion:reduce){.title,#hint{animation:none;opacity:1}}
</style>
</head>
<body>
<div id="stage"><canvas id="c"></canvas></div>
<div class="title"><h1>Merry Christmas</h1><div class="rule"></div>
<div class="wish">May your Christmas be merry and bright, to you and yours.</div></div>
<div id="hud"></div>
<div id="hint">tap to bloom again</div>
<script>
"use strict";
const TAU=Math.PI*2;
const INTRO=5.6;
const canvas=document.getElementById("c"),ctx=canvas.getContext("2d");
const colorCv=document.createElement("canvas"),colorCtx=colorCv.getContext("2d");
const maskCv=document.createElement("canvas"),maskCtx=maskCv.getContext("2d");
const hud=document.getElementById("hud");
const reduced=matchMedia("(prefers-reduced-motion:reduce)").matches;

const M={POIN:1,ROSE:2,LEAF:3,GOLD:4,WRAP:5,RIBBON:6,BERRY:7,PINE:8};
const TOKENS=[[" "," "," "],
  [";","poin()","merry{}xmas"], ["(;)","rose()","cream{}rose"],
  [";,","holly;","leaf(){}"],    ["o","gold()","star{}@"],
  [":;","wrap=","paper[]="],     ["=-","bow()","ribbon[]"],
  ["o","berry","@o"],            ["\\/","pine;","sprig()"]];
const AMBIENT=[0,.58,.62,.46,.55,.48,.58,.55,.46];
const SHINE=[0,.10,.06,.10,.45,.08,.40,.50,.08];
const C={
  poinLight:[234,64,76],poinMid:[196,26,44],poinDeep:[118,8,26],poinTip:[255,128,104],
  roseCream:[252,240,218],roseBlush:[242,196,172],roseShade:[186,134,112],
  leafLight:[82,150,88],leafMid:[38,104,58],leafDark:[13,48,28],
  goldLight:[252,220,140],goldMid:[232,178,76],goldDark:[150,102,28],
  wrapLight:[138,42,58],wrapMid:[96,26,42],wrapDark:[52,12,24],
  ribbonLight:[252,228,162],ribbonDark:[176,128,52],
  berryLight:[232,66,80],berryDark:[128,14,30],
  pineLight:[58,132,76],pineDark:[16,62,36]};

let seed=25;
function rnd(){seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);
  t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;}
const clamp=(x,a,b)=>x<a?a:x>b?b:x;
const lerp=(a,b,t)=>a+(b-a)*t;
const sstep=(lo,hi,x)=>{x=clamp((x-lo)/(hi-lo),0,1);return x*x*(3-2*x);};
const mixc=(a,b,t)=>[lerp(a[0],b[0],t),lerp(a[1],b[1],t),lerp(a[2],b[2],t)];
const norm=v=>{const l=Math.hypot(v[0],v[1],v[2])||1;return[v[0]/l,v[1]/l,v[2]/l];};
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function dirFrom(polarDeg,azDeg){const p=polarDeg*Math.PI/180,a=azDeg*Math.PI/180;
  return[Math.sin(p)*Math.sin(a),Math.cos(p),Math.sin(p)*Math.cos(a)];}
function frame(axis,spin){
  const ref=Math.abs(axis[1])>0.9?[0,0,1]:[0,1,0];
  const side=norm(cross(ref,axis)),other=cross(side,axis);
  const c=Math.cos(spin),s=Math.sin(spin);
  return[[c*side[0]+s*other[0],c*side[1]+s*other[1],c*side[2]+s*other[2]],
         axis.slice(),
         [c*other[0]-s*side[0],c*other[1]-s*side[1],c*other[2]-s*side[2]]];}
const DOME=[0,0.55,0],GOLDEN=Math.PI*(3-Math.sqrt(5));

const SP=[],SN=[],SC=[],SM=[],SA=[];
function add(p,n,c,m,arr){SP.push(p[0],p[1],p[2]);const q=norm(n);
  SN.push(q[0],q[1],q[2]);SC.push(c[0],c[1],c[2]);SM.push(m);SA.push(arr);}
function interp(x,xs,ys){if(x<=xs[0])return ys[0];
  for(let i=1;i<xs.length;i++)if(x<=xs[i]){const t=(x-xs[i-1])/(xs[i]-xs[i-1]);
    return ys[i-1]+(ys[i]-ys[i-1])*t;}return ys[ys.length-1];}

/* burgundy paper wrap: folded cone, gold rim */
(function wrap(){
  const stops=[0,.12,.38,.66,.88,1],radii=[2.50,2.28,1.62,.94,.54,.46],
        heights=[.55,.05,-.95,-1.95,-2.62,-2.88];
  [[6,.15,0],[5,.62,.07]].forEach(([corners,turn,gap],layer)=>{
    const NA=230,NS=96;
    for(let ia=0;ia<NA;ia++){const a=TAU*ia/NA;
      for(let is=0;is<NS;is++){const s=is/(NS-1);
        const wedge=Math.abs(((a/TAU*corners+turn)%1)*2-1);
        const q=s*(0.86+0.22*Math.pow(wedge,1.3));
        const fold=Math.sin(a*corners*3+1.3*layer)+0.5*Math.sin(a*corners*5+2.1);
        let r=interp(q,stops,radii)+gap*sstep(.15,.8,q);
        r*=1+0.035*fold*sstep(.02,.35,q)*(1-0.4*q);
        const y=interp(q,stops,heights)-0.09*layer*sstep(.3,.9,q);
        const order=(is*0.7548776662+ia*0.5698402910)%1;
        if(order>0.30+0.62*(r/2.6))continue;
        let tone=clamp(0.42+0.26*fold+0.30*sstep(.9,.1,q),0,1);
        let col=mixc(C.wrapDark,C.wrapLight,tone);
        if(q<0.035&&layer===0)col=mixc(col,C.goldMid,0.8);
        add([r*Math.sin(a),y,r*Math.cos(a)],[Math.sin(a),0.42,Math.cos(a)],col,M.WRAP,
            0.04+0.30*s+rnd()*0.05);
      }}
  });
})();

/* gold ribbon band + bow */
(function ribbon(){
  for(let ia=0;ia<150;ia++){const a=TAU*ia/150;
    for(let ih=0;ih<9;ih++){const h=-1+2*ih/8,r=0.56+0.025*Math.cos(h*2.4);
      add([r*Math.sin(a),-2.68+0.16*h,r*Math.cos(a)],[Math.sin(a),0,Math.cos(a)],
          mixc(C.ribbonDark,C.ribbonLight,0.75+0.25*Math.sin(h*8)),M.RIBBON,0.30+rnd()*0.05);}}
  const front=[0,-2.66,0.64];
  for(const sign of[-1,1]){
    for(let i=0;i<130;i++){const t=i/129;
      const ang=t*TAU,ex=sign*(0.18+0.70*(1-Math.cos(ang))/2),ey=0.42*Math.sin(ang)+0.10*Math.sin(ang*2);
      for(let j=0;j<7;j++){const v=-1+2*j/6;
        add([front[0]+ex,front[1]+ey+v*0.055,front[2]+0.10*Math.sin(ang)+v*0.09],[0,0.3,1],
            mixc(C.ribbonDark,C.ribbonLight,clamp(0.5+0.5*Math.abs(v),0,1)),M.RIBBON,0.34+rnd()*0.05);}}
    for(let i=0;i<90;i++){const t=i/89;
      const ex=sign*(0.12+0.40*t),ey=-0.10-0.95*t;
      for(let j=0;j<7;j++){const v=-1+2*j/6;
        add([front[0]+ex+v*0.09,front[1]+ey,front[2]+0.06+0.10*t+v*0.05],[0,0.25,1],
            mixc(C.ribbonDark,C.ribbonLight,clamp(0.45+0.45*Math.abs(v),0,1)),M.RIBBON,0.36+rnd()*0.05);}}
  }
  for(let i=0;i<320;i++){const v=norm([rnd()*2-1,rnd()*2-1,rnd()*2-1]);
    add([front[0]+v[0]*.13,front[1]+v[1]*.14,front[2]+.06+v[2]*.10],v,C.ribbonLight,M.RIBBON,0.35);}
})();

/* holly-green dome the arrangement sits in */
(function dome(){
  const count=9000;
  for(let i=0;i<count;i++){
    const h=1-2*(i+0.5)/count; if(h<=-0.30)continue;
    const turn=GOLDEN*i,ring=Math.sqrt(1-h*h);
    const d=[ring*Math.sin(turn),h,ring*Math.cos(turn)];
    const r=1.86+0.09*Math.sin(turn*3+h*7)+rnd()*0.05;
    const tone=clamp(0.30+0.45*h+0.35*rnd(),0,1);
    add([DOME[0]+d[0]*r,DOME[1]+d[1]*r,DOME[2]+d[2]*r],d,
        mixc(C.leafDark,C.leafMid,tone),M.LEAF,0.26+0.30*(1-h)/2+rnd()*0.06);
  }
})();

/* holly leaf blades poking out between the flowers */
(function holly(){
  for(let k=0;k<80;k++){
    const axis=dirFrom(18+rnd()*82,rnd()*360),fr=frame(axis,rnd()*TAU);
    const org=[DOME[0]+axis[0]*1.86,DOME[1]+axis[1]*1.86,DOME[2]+axis[2]*1.86];
    const len=0.52+rnd()*0.32,tilt=0.55+rnd()*0.5;
    for(let i=0;i<=13;i++){const s=i/13;
      const wdt=0.16*Math.pow(Math.sin(Math.PI*Math.min(s*1.12,1)),0.7)*(1+0.25*Math.sin(s*22));
      for(let j=0;j<5;j++){const v=-1+2*j/4;
        const along=len*s,side=v*wdt;
        const lift=along*Math.cos(tilt)-0.18*len*s*s,rad=along*Math.sin(tilt);
        const local=[side,lift,rad];
        const w=[0,1,2].map(m=>org[m]+local[0]*fr[0][m]+local[2]*fr[1][m]+local[1]*fr[2][m]);
        const tone=clamp(0.25+0.55*s+0.3*rnd()-0.25*Math.abs(v),0,1);
        add(w,axis,mixc(C.leafDark,C.leafLight,tone),M.LEAF,0.38+rnd()*0.18);
      }}
  }
})();

/* pine sprigs around the rim */
(function pine(){
  for(let k=0;k<30;k++){
    const az=k/30*360+rnd()*8,axis=dirFrom(96+rnd()*14,az),fr=frame(axis,rnd()*TAU);
    const org=[DOME[0]+axis[0]*1.8,DOME[1]+axis[1]*1.8,DOME[2]+axis[2]*1.8];
    const len=0.85+rnd()*0.35;
    for(let i=0;i<46;i++){const s=i/45;
      const spread=(i%2?1:-1)*(0.05+0.20*s)*(0.4+0.6*rnd());
      const local=[spread,len*s*(1-0.25*s),0.30*s];
      const w=[0,1,2].map(m=>org[m]+local[0]*fr[0][m]+local[2]*fr[1][m]+local[1]*fr[2][m]);
      add(w,axis,mixc(C.pineDark,C.pineLight,rnd()),M.PINE,0.34+rnd()*0.16);
    }
  }
})();

/* gold + red baubles, berry clusters */
function sphere(centre,radius,colA,colB,mat,count,arr){
  for(let i=0;i<count;i++){
    const h=1-2*(i+0.5)/count,turn=GOLDEN*i,ring=Math.sqrt(1-h*h);
    const d=[ring*Math.sin(turn),h,ring*Math.cos(turn)];
    add([centre[0]+d[0]*radius,centre[1]+d[1]*radius,centre[2]+d[2]*radius],d,
        mixc(colA,colB,clamp(0.35+0.5*h+0.3*rnd(),0,1)),mat,arr+rnd()*0.08);
  }
}
(function baubles(){
  const spots=[[24,40],[30,160],[26,280],[52,95],[55,215],[50,330],
               [76,20],[80,140],[74,255],[92,80],[95,200],[90,315]];
  spots.forEach(([pol,az],i)=>{
    const d=dirFrom(pol,az),r=0.26+rnd()*0.12;
    const c=[DOME[0]+d[0]*2.02,DOME[1]+d[1]*2.02,DOME[2]+d[2]*2.02];
    if(i%3===2)sphere(c,r,C.berryDark,C.berryLight,M.BERRY,210,0.52);
    else sphere(c,r,C.goldDark,C.goldLight,M.GOLD,210,0.52);
  });
  for(let k=0;k<11;k++){
    const d=dirFrom(34+rnd()*62,rnd()*360);
    const base=[DOME[0]+d[0]*2.06,DOME[1]+d[1]*2.06,DOME[2]+d[2]*2.06];
    for(let b=0;b<7;b++){
      const off=[(rnd()-.5)*.34,(rnd()-.5)*.30,(rnd()-.5)*.34];
      sphere([base[0]+off[0],base[1]+off[1],base[2]+off[2]],0.085,
             C.berryDark,C.berryLight,M.BERRY,42,0.56);
    }
  }
})();

/* gold star topper on a stem, crossed so it reads from every side */
(function star(){
  for(let i=0;i<70;i++){const t=i/69;
    add([(rnd()-.5)*.025,2.12+0.74*t,(rnd()-.5)*.025],[0,0,1],C.goldMid,M.GOLD,0.62+0.2*t);}
  const cy=3.22,R=0.55,r=R*0.46,poly=[];
  for(let i=0;i<10;i++){const a=-Math.PI/2+i*Math.PI/5,rad=i%2?r:R;
    poly.push([rad*Math.cos(a),cy+rad*Math.sin(a)]);}
  const inside=(x,y)=>{let c=false;
    for(let i=0,j=9;i<10;j=i++){const[xi,yi]=poly[i],[xj,yj]=poly[j];
      if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c;}return c;};
  for(let gx=-R;gx<=R;gx+=0.045)for(let gy=-R;gy<=R;gy+=0.045){
    if(!inside(gx,cy+gy))continue;
    const tone=clamp(0.55+0.45*(1-Math.hypot(gx,gy)/R),0,1);
    const col=mixc(C.goldDark,C.goldLight,tone);
    add([gx,cy+gy,0.02],[0,0,1],col,M.GOLD,0.84+rnd()*0.06);
    add([0.02,cy+gy,gx],[1,0,0],col,M.GOLD,0.84+rnd()*0.06);
  }
})();

/* ---------------- flowers (dynamic: they open) ---------------- */
const poinDirs=[dirFrom(10,20)];
for(let k=0;k<5;k++)poinDirs.push(dirFrom(46,k*72+18));
for(let k=0;k<5;k++)poinDirs.push(dirFrom(80,k*72+54));
const poinSize=poinDirs.map((d,i)=>i===0?1.42:1.12+rnd()*0.30);
const poinOrg=poinDirs.map(d=>[DOME[0]+d[0]*1.90,DOME[1]+d[1]*1.90,DOME[2]+d[2]*1.90]);
const poinFrame=poinDirs.map(d=>frame(d,rnd()*TAU));

const PETAL=[];
(function petalTemplate(){
  const layers=[{n:7,len:1,open:1,off:0},{n:5,len:.66,open:.72,off:.45},
                {n:6,len:.82,open:1.18,off:.3,bract:true}];
  layers.forEach(L=>{
    for(let p=0;p<L.n;p++){const phi=L.off+p/L.n*TAU;
      for(let i=0;i<=15;i++){const s=i/15;
        const wdt=0.37*Math.pow(Math.sin(Math.PI*Math.min(s*1.14,1)),0.65);
        for(let j=0;j<7;j++){const v=-1+2*j/6;
          PETAL.push({phi,s,across:v*wdt,len:L.len,open:L.open,bract:!!L.bract,
            tone:clamp(0.18+0.62*s-0.30*Math.abs(v)+0.22*rnd(),0,1),
            vein:Math.abs(v)<0.2});
        }}}
  });
})();

const roseDirs=[];
for(let k=0;k<4;k++)roseDirs.push(dirFrom(30,k*90+62));
for(let k=0;k<6;k++)roseDirs.push(dirFrom(63,k*60+8));
for(let k=0;k<5;k++)roseDirs.push(dirFrom(94,k*72+30));
const roseSize=roseDirs.map(()=>0.60+rnd()*0.20);
const roseOrg=roseDirs.map(d=>[DOME[0]+d[0]*1.98,DOME[1]+d[1]*1.98,DOME[2]+d[2]*1.98]);
const roseFrame=roseDirs.map(d=>frame(d,rnd()*TAU));
const ROSE=[];
for(let i=0;i<=11;i++){const u=i/11;
  for(let j=0;j<34;j++){const ang=j/34*TAU;
    ROSE.push({u,ang,tone:clamp(0.25+0.6*u+0.25*rnd(),0,1),
      swirl:0.5+0.5*Math.sin(3*ang+u*10)});}}

function bloomOf(i,count,t,phase){
  const order=0.34*(i/Math.max(count-1,1));
  const opened=sstep(0,1,(t-0.40)/0.46-order);
  return opened*(0.955+0.045*Math.sin(phase*2+i*1.7));
}

/* ---------------- render ---------------- */
let W=0,H=0,cols=0,rows=0,cellW=5,cellH=7,cx=0,cy=0,scale=100;
let gNear,gCol,gMat,gLight;
function resize(){
  const r=canvas.getBoundingClientRect(),dpr=Math.min(window.devicePixelRatio||1,1.7);
  W=Math.round(r.width*dpr);H=Math.round(r.height*dpr);
  for(const cv of[canvas,colorCv,maskCv]){cv.width=W;cv.height=H;}
  cellW=Math.max(4,Math.round(W/104));cellH=Math.round(cellW*1.4);
  cols=Math.ceil(W/cellW);rows=Math.ceil(H/cellH);
  cx=W/2;cy=H*0.505;
  scale=Math.min(W/5.85,H/8.0);
  gNear=new Float32Array(cols*rows);gCol=new Float32Array(cols*rows*3);
  gMat=new Uint8Array(cols*rows);gLight=new Float32Array(cols*rows);
}
window.addEventListener("resize",resize);resize();

const KEY=norm([-0.5,0.72,0.55]),RIM=norm([0.85,0.3,0.1]);
const TILT=0.42,ct=Math.cos(TILT),st=Math.sin(TILT);
let startT=performance.now(),yawOff=0,dragging=false,lastX=0,moved=0;
const stage=document.getElementById("stage");
stage.addEventListener("pointerdown",e=>{dragging=true;moved=0;lastX=e.clientX;});
stage.addEventListener("pointermove",e=>{if(!dragging)return;
  const dx=e.clientX-lastX;lastX=e.clientX;moved+=Math.abs(dx);yawOff+=dx*0.008;});
stage.addEventListener("pointerup",()=>{dragging=false;
  if(moved<6)startT=performance.now();});

const flakes=Array.from({length:80},()=>({x:rnd(),y:rnd(),s:0.6+rnd()*1.3,
  v:0.008+rnd()*0.02,ph:rnd()*TAU}));
let lastNow=performance.now();

function tick(now){
  requestAnimationFrame(tick);
  const dt=Math.min((now-lastNow)/1000,0.05);lastNow=now;
  const sec=reduced?INTRO+2:(now-startT)/1000;
  const t=Math.min(sec/INTRO,1),introOn=sec<INTRO;
  const phase=TAU*((sec/16)%1);
  const yaw=0.5+phase+yawOff,cyaw=Math.cos(yaw),syaw=Math.sin(yaw);
  const T=[[cyaw,0,syaw],[st*syaw,ct,-st*cyaw],[-ct*syaw,st,ct*cyaw]];
  const panY=-0.35+0.35*sstep(0,1,t);
  const zoom=0.92+0.08*sstep(0,1,t);

  gNear.fill(1e9);gMat.fill(0);gLight.fill(0);
  const dust=[];
  function plot(px,py,pz,nx,ny,nz,col,mat,arrive,idx){
    if(py>0.4)py=0.4+(py-0.4)*0.82;   /* flatten the dome: bouquet, not bauble */
    const x=T[0][0]*px+T[0][1]*py+T[0][2]*pz;
    const y=T[1][0]*px+T[1][1]*py+T[1][2]*pz;
    const z=T[2][0]*px+T[2][1]*py+T[2][2]*pz;
    const f=zoom*14/(14-z);
    const sx=cx+scale*f*x,sy=cy-scale*f*(y-panY);
    if(introOn&&sec<arrive*INTRO){
      if(idx%5===0)dust.push({sx,sy,p:sec/(arrive*INTRO),seed:(idx*0.618)%1,col});
      return;
    }
    const colI=Math.floor(sx/cellW),rowI=Math.floor(sy/cellH);
    if(colI<0||colI>=cols||rowI<0||rowI>=rows)return;
    const cell=rowI*cols+colI,depth=14-z;
    if(depth>=gNear[cell])return;
    let fx=T[0][0]*nx+T[0][1]*ny+T[0][2]*nz;
    let fy=T[1][0]*nx+T[1][1]*ny+T[1][2]*nz;
    let fz=T[2][0]*nx+T[2][1]*ny+T[2][2]*nz;
    if(fz<0){fx=-fx;fy=-fy;fz=-fz;}
    const diffuse=Math.max((fx*KEY[0]+fy*KEY[1]+fz*KEY[2]+0.38)/1.38,0);
    const rim=Math.max(fx*RIM[0]+fy*RIM[1]+fz*RIM[2],0)*Math.pow(1-Math.abs(fz),2);
    let light=AMBIENT[mat]+(1.12-AMBIENT[mat])*diffuse+0.32*rim;
    let r=col[0]*light,g=col[1]*light,b=col[2]*light;
    const mx=KEY[0],my=KEY[1],mz=KEY[2]+1,ml=Math.hypot(mx,my,mz);
    const mirror=Math.max((fx*mx+fy*my+fz*mz)/ml,0);
    const spec=255*SHINE[mat]*Math.pow(mirror,26);
    r+=spec;g+=spec;b+=spec;
    if(introOn){const fresh=Math.exp(-(sec-arrive*INTRO)/0.16);
      const k=0.65*Math.min(fresh,1);
      r+=(255-r)*k;g+=(246-g)*k;b+=(226-b)*k;}
    gNear[cell]=depth;gMat[cell]=mat;
    gCol[cell*3]=Math.min(255,r*1.32);gCol[cell*3+1]=Math.min(255,g*1.32);
    gCol[cell*3+2]=Math.min(255,b*1.32);
    gLight[cell]=0.3*gCol[cell*3]+0.59*gCol[cell*3+1]+0.11*gCol[cell*3+2];
  }

  const nStatic=SM.length;
  for(let i=0;i<nStatic;i++)
    plot(SP[i*3],SP[i*3+1],SP[i*3+2],SN[i*3],SN[i*3+1],SN[i*3+2],
         [SC[i*3],SC[i*3+1],SC[i*3+2]],SM[i],SA[i],i);

  let idx=nStatic,meanBloom=0;
  poinDirs.forEach((axis,fi)=>{
    const b=bloomOf(fi,poinDirs.length,t,phase);meanBloom+=b/poinDirs.length;
    const fr=poinFrame[fi],org=poinOrg[fi],size=poinSize[fi];
    const arrive=0.44+0.30*(fi/poinDirs.length);
    for(const p of PETAL){
      const open=lerp(0.16,1.58*p.open,b);
      const theta=open*(0.42+0.58*p.s);
      const radial=p.len*size*p.s*Math.sin(theta);
      const height=p.len*size*p.s*Math.cos(theta)-0.16*size*p.s*p.s*b;
      const across=p.across*size*(0.34+0.66*b);
      const cup=Math.pow(Math.abs(p.across)/0.30,2)*0.10*size*(1-0.5*b);
      const c=Math.cos(p.phi),s=Math.sin(p.phi);
      const local=[radial*c-across*s,height+cup,radial*s+across*c];
      const w=[0,1,2].map(k=>org[k]+local[0]*fr[0][k]+local[1]*fr[1][k]+local[2]*fr[2][k]);
      const nl=[-Math.sin(theta)*c,Math.cos(theta),-Math.sin(theta)*s];
      const nw=[0,1,2].map(k=>nl[0]*fr[0][k]+nl[1]*fr[1][k]+nl[2]*fr[2][k]);
      let col;
      if(p.bract)col=mixc(C.leafDark,C.leafLight,p.tone);
      else{col=mixc(C.poinDeep,C.poinLight,p.tone);
        if(p.s>0.82)col=mixc(col,C.poinTip,(p.s-0.82)*2.4);
        if(p.vein)col=mixc(col,C.poinDeep,0.35);}
      plot(w[0],w[1],w[2],nw[0],nw[1],nw[2],col,p.bract?M.LEAF:M.POIN,arrive,idx++);
    }
    for(let i=0;i<46;i++){
      const h=1-2*(i+0.5)/46,turn=GOLDEN*i,ring=Math.sqrt(1-h*h);
      const d=[ring*Math.sin(turn),h,ring*Math.cos(turn)],rr=0.085*size*(0.4+0.6*b);
      const local=[d[0]*rr,0.10*size*b+d[1]*rr,d[2]*rr];
      const w=[0,1,2].map(k=>org[k]+local[0]*fr[0][k]+local[1]*fr[1][k]+local[2]*fr[2][k]);
      plot(w[0],w[1],w[2],axis[0],axis[1],axis[2],
           mixc(C.goldDark,C.goldLight,(i%7)/7),M.GOLD,arrive+0.08,idx++);
    }
  });

  roseDirs.forEach((axis,fi)=>{
    const b=bloomOf(fi,roseDirs.length,t,phase+1.3);
    const fr=roseFrame[fi],org=roseOrg[fi],size=roseSize[fi];
    const arrive=0.48+0.30*(fi/roseDirs.length);
    for(const p of ROSE){
      const u=p.u*(0.42+0.58*b);
      const local=[Math.cos(p.ang)*u*size,
                   size*(0.34*(1-p.u*p.u)*(1.25-0.55*b)+0.07*p.swirl*b),
                   Math.sin(p.ang)*u*size];
      const w=[0,1,2].map(k=>org[k]+local[0]*fr[0][k]+local[1]*fr[1][k]+local[2]*fr[2][k]);
      let col=mixc(C.roseShade,C.roseCream,p.tone);
      col=mixc(col,C.roseBlush,0.45*p.swirl*p.u);
      plot(w[0],w[1],w[2],axis[0],axis[1],axis[2],col,M.ROSE,arrive,idx++);
    }
  });

  for(let pass=0;pass<2;pass++)
  for(let rowI=1;rowI<rows-1;rowI++)for(let colI=1;colI<cols-1;colI++){
    const cell=rowI*cols+colI;
    if(gMat[cell])continue;
    const l=cell-1,r=cell+1,u=cell-cols,d=cell+cols;
    const src=(gMat[l]&&gMat[r])?l:(gMat[u]&&gMat[d])?u:0;
    if(src){gMat[cell]=gMat[src];gLight[cell]=gLight[src];
      gCol[cell*3]=gCol[src*3];gCol[cell*3+1]=gCol[src*3+1];gCol[cell*3+2]=gCol[src*3+2];}
  }

  colorCtx.globalCompositeOperation="source-over";
  colorCtx.clearRect(0,0,W,H);maskCtx.clearRect(0,0,W,H);
  maskCtx.font="bold "+Math.round(cellH*1.05)+"px Consolas,\"JetBrains Mono\",\"Courier New\",monospace";
  maskCtx.textBaseline="middle";
  let letters=0;const cache={};
  for(let rowI=0;rowI<rows;rowI++)for(let colI=0;colI<cols;colI++){
    const cell=rowI*cols+colI,mat=gMat[cell];
    if(!mat||gLight[cell]<6)continue;
    letters++;
    const x=colI*cellW,y=rowI*cellH;
    const ck=((gCol[cell*3]>>3)<<10)|((gCol[cell*3+1]>>3)<<5)|(gCol[cell*3+2]>>3);
    colorCtx.fillStyle=cache[ck]||(cache[ck]="rgb("+(gCol[cell*3]|0)+","+(gCol[cell*3+1]|0)+","+(gCol[cell*3+2]|0)+")");
    colorCtx.fillRect(x,y,cellW+0.5,cellH+0.5);
    maskCtx.fillStyle="rgba(255,255,255,0.40)";
    maskCtx.fillRect(x,y,cellW+0.5,cellH+0.5);
    const tier=(gLight[cell]>52?1:0)+(gLight[cell]>118?1:0);
    const tok=TOKENS[mat][tier];
    maskCtx.fillStyle="#fff";
    maskCtx.fillText(tok[(colI+5*rowI)%tok.length],x,y+cellH/2+0.5);
  }
  colorCtx.globalCompositeOperation="destination-in";
  colorCtx.drawImage(maskCv,0,0);
  ctx.fillStyle="#050505";ctx.fillRect(0,0,W,H);
  ctx.globalCompositeOperation="lighter";
  ctx.drawImage(colorCv,0,0);
  ctx.globalCompositeOperation="source-over";

  if(introOn){
    const dot=Math.max(2,Math.round(W*2.4/1080));
    for(const d of dust){
      if(d.p<=0||d.p>=1)continue;
      const e=sstep(0,1,d.p);
      const x0=cx+(d.seed-0.5)*W*0.95,y0=H*0.94-d.seed*H*0.16;
      const x=lerp(x0,d.sx,e)+Math.sin(Math.PI*d.p)*W*0.02*Math.sin(d.seed*40);
      const y=lerp(y0,d.sy,e)-Math.sin(Math.PI*d.p)*H*0.03;
      const c=mixc(d.col,[252,226,160],0.75*Math.pow(1-d.p,1.4));
      ctx.fillStyle="rgb("+(c[0]|0)+","+(c[1]|0)+","+(c[2]|0)+")";
      ctx.fillRect(x,y,dot,dot);
    }
  }

  ctx.fillStyle="rgba(245,240,230,0.55)";
  for(const f of flakes){
    if(!reduced){f.y+=f.v*dt*3.2;f.x+=Math.sin(sec*0.7+f.ph)*0.00012;
      if(f.y>1.02){f.y=-0.02;f.x=rnd();}}
    const s=f.s*Math.max(1,W/620);
    ctx.beginPath();ctx.arc(f.x*W,f.y*H,s,0,TAU);ctx.fill();
  }

  const deg=((yaw*180/Math.PI)%360+360)%360;
  hud.innerHTML="<b>sauravhhh</b>\nrotation "+deg.toFixed(2).padStart(6,"0")+
    "°   bloom "+Math.round(meanBloom*100)+"%\nletters "+letters.toLocaleString("en-US");
}
requestAnimationFrame(tick);
</script>
</body>
</html>
"""

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<rect width="512" height="512" rx="96" fill="#050505"/>
<g fill="#c81e30">
<path d="M256 92c26 52 26 104 0 156-26-52-26-104 0-156z"/>
<path d="M256 92c26 52 26 104 0 156-26-52-26-104 0-156z" transform="rotate(72 256 256)"/>
<path d="M256 92c26 52 26 104 0 156-26-52-26-104 0-156z" transform="rotate(144 256 256)"/>
<path d="M256 92c26 52 26 104 0 156-26-52-26-104 0-156z" transform="rotate(216 256 256)"/>
<path d="M256 92c26 52 26 104 0 156-26-52-26-104 0-156z" transform="rotate(288 256 256)"/>
</g>
<circle cx="256" cy="256" r="26" fill="#e8b24c"/>
<path d="M176 420l80-96 80 96-80 34z" fill="#16543a"/>
</svg>
"""

MANIFEST = """{
  "name": "Merry Christmas",
  "short_name": "Christmas",
  "start_url": ".",
  "display": "standalone",
  "background_color": "#050505",
  "theme_color": "#050505",
  "icons": [{"src": "icon.svg", "sizes": "any", "type": "image/svg+xml"}]
}
"""

README = """# Merry Christmas

A Christmas bouquet in the style of the LilyBouquet site: poinsettias,
cream roses, holly, gold baubles and berries in a burgundy paper wrap with
a gold ribbon and star topper, drawn as an ASCII-letter point cloud on
black. It grows in as falling dust, blooms open, then slowly rotates.
Tap to grow and bloom again; drag to turn it.

Generated by Python: `christmas.py` writes `index.html`, `icon.svg` and
`manifest.json`. No libraries, no images.

Live: https://sauravhhh.com/Christmas/
"""


def main() -> None:
    (HERE / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (HERE / "icon.svg").write_text(ICON_SVG, encoding="utf-8")
    (HERE / "manifest.json").write_text(MANIFEST, encoding="utf-8")
    (HERE / "README.md").write_text(README, encoding="utf-8")
    (HERE / ".nojekyll").write_text("", encoding="utf-8")
    print("wrote index.html, icon.svg, manifest.json, README.md, .nojekyll")


if __name__ == "__main__":
    main()
