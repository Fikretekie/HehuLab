"""📣 The moving ad page (the SAME file as public/ad/film.html: the customer's live preview = what the machine films). Change film.html, then run:  python3 studio-server/worker/ad_film.py sync"""
PAGE = r'''<!doctype html><html><head><meta charset="utf-8"><title>Ad</title><style>
*{margin:0;box-sizing:border-box}html,body{background:#050608;overflow:hidden}
body{font-family:Inter,"Noto Sans","Noto Sans Ethiopic",system-ui,sans-serif;color:#F2F4F8}
#st{position:absolute;left:0;top:0;overflow:hidden;background:#050608;transform-origin:0 0;--m:#4C8DFF;--b:#2563EB;--bt:#fff;--line:#26344F;--card:#10151F}
.a{position:absolute}.p{position:absolute;display:flex;flex-direction:column;justify-content:center;gap:calc(34px*var(--k));--k:1}
.p.top{justify-content:flex-start}.p.mid{align-items:center;text-align:center}
.t{font-weight:700;letter-spacing:-.03em;line-height:1.1;font-size:calc(var(--ts)*var(--k))}.eth .t{letter-spacing:-.01em;line-height:1.24}
.t em{font-style:normal;color:var(--m)}
.w{display:inline-block;overflow:hidden;vertical-align:top;padding:.05em .02em .16em 0;margin-bottom:-.12em}.w>i{display:inline-block;font-style:normal}
.big{font-weight:800;letter-spacing:-.045em;line-height:1.02;color:var(--m);font-size:calc(var(--bs)*var(--k));font-variant-numeric:tabular-nums;white-space:nowrap}
.lab{font-size:calc(var(--ls)*var(--k));color:#B9C4D8;line-height:1.35;font-weight:500}
.rows{display:grid;gap:calc(20px*var(--k));width:100%}.r{display:flex;align-items:center;justify-content:space-between;gap:28px;border-radius:calc(22px*var(--k));background:var(--card);border:2px solid var(--line);
padding:calc(24px*var(--k)) calc(34px*var(--k));font-size:calc(var(--rs)*var(--k));font-weight:600;text-align:left;line-height:1.25}
.r b{color:var(--m);font-variant-numeric:tabular-nums;white-space:nowrap;font-weight:700}
.st .r{justify-content:flex-start;padding-left:calc(20px*var(--k));gap:calc(34px*var(--k))}.mk{flex:none;width:calc(112px*var(--k));height:calc(114px*var(--k));margin:calc(-6px*var(--k)) 0}.mt{position:absolute;left:0;right:0;bottom:150px;text-align:center;text-shadow:0 3px 18px #000,0 0 6px #000}
.over .r{background:#050608b8;border-color:#ffffff30}.ck{justify-content:flex-start}.ck svg{flex:none;width:1.25em;height:1.25em}
.pic{position:relative;overflow:hidden;border-radius:calc(30px*var(--k));border:2px solid var(--line);background:#0B0D12;flex:none;align-self:center}.pic img{display:block;width:100%;height:100%;object-fit:cover}
.fr{padding:calc(14px*var(--k));background:#0B0E15;border:3px solid #39455E}.fr>div{overflow:hidden;width:100%;height:100%;position:relative}.fr img{height:auto;min-height:100%;object-fit:cover;object-position:top}
.two{display:flex;align-items:center;gap:calc(60px*var(--k));width:100%}.two>div:last-child{flex:1;display:flex;flex-direction:column;gap:calc(30px*var(--k));min-width:0}
.btn{display:inline-flex;align-items:center;justify-content:center;background:var(--b);color:var(--bt);border-radius:99px;font-weight:700;padding:calc(30px*var(--k)) calc(64px*var(--k));font-size:calc(var(--rs)*1.15*var(--k));line-height:1.2}
.old{position:relative;display:table;font-size:calc(var(--bs)*.42*var(--k));color:#8792A8;font-weight:600;line-height:1.1;align-self:flex-start}.mid .old{margin:0 auto}.old i{position:absolute;left:0;top:52%;height:8%;background:var(--m);width:100%;transform-origin:0 0}
.bars{display:grid;gap:calc(26px*var(--k));width:100%}.bar{font-size:calc(var(--rs)*.9*var(--k));font-weight:600;text-align:left}.bar div{display:flex;justify-content:space-between;margin-bottom:8px}.bar b{color:var(--m)}.bar i{display:block;height:calc(34px*var(--k));border-radius:12px;background:var(--b);transform-origin:0 0}
#av{border-radius:36px;overflow:hidden;background:#0B0D12;border:3px solid var(--line);box-shadow:0 30px 80px #000a}#av img{width:100%;height:100%;object-fit:cover;object-position:50% 18%;display:block}
#pill{left:24px;top:24px;background:#050608d9;color:#fff;font-weight:700;border-radius:99px;padding:10px 22px;font-size:26px;letter-spacing:0}
#cap{left:0;right:0;text-align:center;pointer-events:none}#cap span{display:inline-block;background:#050608d9;border-radius:18px;padding:12px 30px;font-weight:700;line-height:1.35;max-width:88%}
.lg{display:block;object-fit:contain}.lg.chip{background:#fff;border-radius:18px;padding:12px 20px}
#small{color:#A9B4C8;font-size:24px;text-align:center;left:0;right:0}
</style></head><body><div id="st"></div><script>
"use strict";
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),out=x=>1-Math.pow(1-cl(x),4),io=x=>{x=cl(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2},
back=x=>{x=cl(x);const c=1.4;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const words=s=>esc(s).replace(/\*([^*]+)\*/g,(_,x)=>x.split(/\s+/).map(y=>'\u0001'+y).join(' ')).split(/\s+/).filter(Boolean)
  .map(x=>`<span class="w"><i>${x[0]==='\u0001'?`<em>${x.slice(1)}</em>`:x}</i></span>`).join(' ');
/* "$1,120" -> the number counts up, the rest stays; a text without a number just appears */
const num=s=>{s=String(s||'');const m=s.match(/\d[\d,]*(?:\.\d+)?/);if(!m)return null;const v=parseFloat(m[0].replace(/,/g,''));return{a:s.slice(0,m.index),b:s.slice(m.index+m[0].length),v,c:/,/.test(m[0])||v>=10000,d:(m[0].split('.')[1]||'').length}};
const show=(s,q)=>{const n=num(s);if(!n)return String(s||'');if(q>=1)return String(s);const x=(n.v*q).toFixed(n.d);return n.a+(n.c?x.replace(/\B(?=(\d{3})+(?!\d))/g,','):x)+n.b};
const hex=h=>{const m=/^#?([0-9a-f]{6})$/i.exec(h||'');const n=parseInt(m?m[1]:'E5383B',16);return[n>>16,n>>8&255,n&255]};
const lum=c=>{const f=c.map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
const mix=(a,b,k)=>a.map((v,i)=>Math.round(v+(b[i]-v)*k)),rgb=c=>`rgb(${c.join(',')})`;
let heroOf=null,S=null,W=1920,H=1080,P=[],st=document.getElementById('st'),busy=null;
const $=q=>st.querySelector(q);

function truck(logo,name){ /* the road at night; 1920 x 1080, the road starts at y=800 */
 let r=7;const rnd=()=>(r=(r*16807)%2147483647)/2147483647;
 const stars=Array.from({length:90},()=>`<circle cx="${rnd()*1920}" cy="${rnd()*520}" r="${.8+rnd()*1.8}" fill="#C9D8FF" opacity="${.3+rnd()*.6}"/>`).join('');
 const hill=(y,amp,col,n)=>{let p='M-960 820';for(let x=-960;x<=4800;x+=24){const u=x/1920*Math.PI*2;p+=` L${x} ${y-amp*(.5+.5*Math.sin(u*n)*.6+.4*Math.sin(u*(n*2+1)+1.3)*.5)}`}return`<path d="${p} L4800 820Z" fill="${col}"/>`};
 const trees=Array.from({length:26},()=>[rnd()*1920,26+rnd()*44]);
 const dark=[5,6,8],B=S.B;
 const side=logo?`<image href="${logo}" x="190" y="58" width="440" height="99" preserveAspectRatio="xMidYMid meet"/>`:`<text x="410" y="128" text-anchor="middle" font-size="${Math.min(66,760/Math.max(6,name.length))}" font-weight="800" fill="#101725">${esc(name)}</text>`;
 return `<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050608"/><stop offset=".7" stop-color="${rgb(mix(dark,B,.16))}"/><stop offset="1" stop-color="${rgb(mix(dark,B,.5))}"/></linearGradient>
<linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="#FFF1C9" stop-opacity=".55"/><stop offset="1" stop-color="#FFF1C9" stop-opacity="0"/></linearGradient><clipPath id="tc"><rect width="830" height="262" rx="10"/></clipPath></defs>
<rect x="-960" y="-1200" width="4800" height="1210" fill="#050608"/><rect x="-960" width="4800" height="800" fill="url(#sky)"/>${stars}
<g id="h1">${hill(760,230,rgb(mix(dark,B,.26)),2)}</g><g id="h2">${hill(790,150,rgb(mix(dark,B,.17)),3)}</g><g id="h3">${hill(806,70,rgb(mix(dark,B,.1)),5)}${[-1920,0,1920,3840].map(o=>trees.map(([x,h])=>`<path d="M${x+o} ${800-h-20} l${h*.32} ${h+22} h-${h*.64}z" fill="#060A12"/>`).join('')).join('')}</g>
<rect x="-960" y="800" width="4800" height="2600" fill="#11151D"/><rect x="-960" y="800" width="4800" height="7" fill="#33415E"/><rect x="-960" y="1052" width="4800" height="6" fill="#33415E"/>
<g id="dash">${Array.from({length:22},(_,i)=>`<rect x="${i*240-960}" y="936" width="130" height="10" rx="4" fill="#E9C46A"/>`).join('')}</g><g id="posts">${Array.from({length:12},(_,i)=>`<rect x="${i*480-960}" y="764" width="8" height="44" fill="#7F8EAD"/><rect x="${i*480-960}" y="766" width="8" height="10" fill="#FFB020"/>`).join('')}</g>
<g id="signs"></g><g id="truck"><path d="M1262 238 L2300 120 L2300 420 L1262 300 Z" fill="url(#beam)"/><ellipse cx="640" cy="392" rx="660" ry="20" fill="#000" opacity=".5"/>
<g id="tb"><g clip-path="url(#tc)"><rect width="830" height="262" fill="#EEF2FA"/><rect y="226" width="830" height="36" fill="${rgb(B)}"/><rect width="8" height="262" fill="#C5CEE0"/>${logo&&S.dark===false?'<rect x="160" y="44" width="500" height="128" rx="14" fill="#0A0D14"/>':''}${side}</g>
<rect x="30" y="262" width="800" height="22" fill="#39455E"/><rect x="560" y="284" width="16" height="70" fill="#39455E"/><rect x="800" y="284" width="480" height="30" fill="#2B3447"/>
<path d="M868 30 Q868 12 888 10 L1030 10 Q1058 12 1068 34 L1098 128 L1232 146 Q1262 152 1264 182 L1266 300 L868 300 Z" fill="${rgb(B)}"/><path d="M868 210 L1265 210 L1266 236 L868 236 Z" fill="#000" opacity=".25"/>
<path d="M1002 40 L1040 40 Q1050 42 1054 54 L1076 124 L1002 124 Z" fill="#CFE0FF"/><rect x="900" y="48" width="66" height="60" rx="8" fill="#CFE0FF" opacity=".55"/><path d="M984 30 V296 M1090 140 V296" stroke="#0004" stroke-width="4"/><rect x="996" y="160" width="26" height="8" rx="4" fill="#DCE8FF"/>
<rect x="1110" y="166" width="96" height="8" rx="4" fill="#0004"/><rect x="1110" y="184" width="96" height="8" rx="4" fill="#0004"/><rect x="1238" y="222" width="30" height="46" rx="8" fill="#FFF1C9"/><rect x="1180" y="292" width="100" height="34" rx="8" fill="#C5CEE0"/><rect x="846" y="-34" width="18" height="300" rx="8" fill="#C5CEE0"/><rect x="1064" y="62" width="14" height="52" rx="6" fill="#0E1524"/><rect x="900" y="262" width="120" height="52" rx="20" fill="#C5CEE0"/><circle cx="4" cy="246" r="9" fill="#FF4D4D"/></g>
${[110,212,930,1032,1196].map(x=>`<g transform="translate(${x} 336)"><circle r="56" fill="#0B0E14"/><circle r="56" fill="none" stroke="#2B3447" stroke-width="5"/><g class="spin"><circle r="33" fill="#C5CEE0"/><circle r="13" fill="#39455E"/>${[0,60,120,180,240,300].map(a=>`<circle cx="${23*Math.cos(a*Math.PI/180)}" cy="${23*Math.sin(a*Math.PI/180)}" r="5" fill="#39455E"/>`).join('')}</g></g>`).join('')}</g>`;
}
function shop(name){ const B=S.B,dark=[5,6,8]; /* a small shop at night: the lights go on */
 return `<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050608"/><stop offset="1" stop-color="${rgb(mix(dark,B,.35))}"/></linearGradient><linearGradient id="win" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE9B8"/><stop offset="1" stop-color="#E9A94B"/></linearGradient></defs>
<rect x="-960" y="-1200" width="4800" height="1210" fill="#050608"/><rect x="-960" width="4800" height="840" fill="url(#sky)"/>${[[0,420,260],[250,330,220],[1460,360,240],[1690,450,260]].map(([x,y,w])=>`<rect x="${x}" y="${y}" width="${w}" height="${840-y}" fill="${rgb(mix(dark,B,.12))}"/>`+[0,1,2,3,4,5].map(i=>`<rect x="${x+34+(i%3)*66}" y="${y+50+Math.floor(i/3)*110}" width="30" height="46" fill="#FFD98A" opacity="${i%4?.16:.55}"/>`).join('')).join('')}
<rect x="-960" y="840" width="4800" height="2600" fill="#11151D"/><rect x="-960" y="840" width="4800" height="8" fill="#33415E"/>
<g id="sh"><rect x="500" y="300" width="920" height="540" fill="#1A2130"/><rect x="500" y="300" width="920" height="118" fill="#0D121C"/><text x="960" y="380" text-anchor="middle" font-weight="800" font-size="${Math.min(66,1180/Math.max(7,name.length))}" fill="#F2F4F8">${esc(name)}</text>
<g id="lit"><rect x="540" y="520" width="520" height="270" rx="8" fill="url(#win)"/><rect x="1130" y="520" width="220" height="320" rx="8" fill="url(#win)"/><path d="M500 848 L380 1010 H1540 L1420 848Z" fill="#FFD98A" opacity=".16"/></g>
${[0,1,2].map(i=>`<rect x="${570+i*165}" y="690" width="${120}" height="100" rx="10" fill="#1A2130" opacity=".75"/><circle cx="${630+i*165}" cy="668" r="34" fill="${rgb(mix(B,[255,255,255],i*.22))}"/>`).join('')}<rect x="1312" y="680" width="12" height="50" rx="6" fill="#1A2130"/><path d="M800 520V790M540 655H1060" stroke="#1A2130" stroke-width="8"/>
<g>${Array.from({length:10},(_,i)=>`<path d="M${480+i*96} 418 h96 l0 92 a48 34 0 0 1 -96 0z" fill="${i%2?'#F2F4F8':rgb(B)}"/>`).join('')}</g></g>`;
}
function cup(){ const B=S.B,dark=[5,6,8]; /* something warm to eat or drink */
 return `<defs><radialGradient id="sky" cx=".5" cy=".72" r=".75"><stop offset="0" stop-color="${rgb(mix(dark,B,.55))}"/><stop offset="1" stop-color="#050608"/></radialGradient></defs><rect x="-960" y="-1200" width="4800" height="3400" fill="#050608"/><rect x="-960" width="3840" height="1080" fill="url(#sky)"/>
<rect x="-960" y="900" width="4800" height="2600" fill="#17110D"/><rect x="-960" y="900" width="4800" height="8" fill="#5A4332"/><g id="sh"><ellipse cx="960" cy="905" rx="330" ry="34" fill="#000" opacity=".5"/><ellipse cx="960" cy="890" rx="300" ry="36" fill="#E8E2D6"/><path d="M740 640 H1180 Q1176 850 1060 880 H860 Q744 850 740 640Z" fill="#F7F3EA"/><path d="M1172 690 q110 -10 96 78 q-14 78 -128 70" fill="none" stroke="#F7F3EA" stroke-width="30"/><ellipse cx="960" cy="640" rx="220" ry="40" fill="#EDE6D8"/><ellipse cx="960" cy="644" rx="196" ry="31" fill="#4A2A16"/><path d="M744 700 H1177" stroke="${rgb(B)}" stroke-width="16"/></g><g id="steam"></g>`;
}
function plain(){return `<div class="a" id="g1" style="width:1300px;height:1300px;border-radius:50%;background:radial-gradient(circle,${rgb(S.B)} 0,transparent 68%);opacity:.34"></div><div class="a" id="g2" style="width:1000px;height:1000px;border-radius:50%;background:radial-gradient(circle,${rgb(mix(S.B,[255,255,255],.3))} 0,transparent 66%);opacity:.14"></div>
<svg class="a" width="${W}" height="${H}" style="left:0;top:0;opacity:.16"><g id="grid">${Array.from({length:44},(_,i)=>`<path d="M${-800+i*90} -100 l${-H*.5} ${H+300}" stroke="${rgb(S.M)}" stroke-width="2"/>`).join('')}</g></svg>`}

const CK='<svg viewBox="0 0 40 40"><circle cx="20" cy="20" r="20" fill="var(--b)"/><path d="M11 21l6 6 12-13" fill="none" stroke="var(--bt)" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1"/></svg>';
/* 🥇 metal markers: gold, silver or crystal; a number, an arrow that points to the text, a pin or a big dot */
const METAL={gold:['#FFF8D6','#F7D264','#C98A1E','#7A4A0A','#FFE9A0','#5A3400'],silver:['#FFFFFF','#DDE3EC','#98A3B4','#4B5566','#F6F9FC','#1E2633'],crystal:['#FFFFFF','#CDEBFF','#6FB9F0','#1E5FA8','#EAF7FF','#0B2C55']};let mid=0;
function metal(kind,shape,n){const c=METAL[kind]||METAL.gold,k='m'+(++mid),gl=kind==='crystal';
 const def=`<defs><linearGradient id="${k}a" x1=".1" y1="0" x2=".9" y2="1"><stop offset="0" stop-color="${c[0]}"/><stop offset=".3" stop-color="${c[1]}"/><stop offset=".52" stop-color="${c[2]}"/><stop offset=".62" stop-color="${c[4]}"/><stop offset=".8" stop-color="${c[2]}"/><stop offset="1" stop-color="${c[3]}"/></linearGradient><linearGradient id="${k}b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c[3]}"/><stop offset=".5" stop-color="${c[1]}"/><stop offset="1" stop-color="${c[0]}"/></linearGradient><radialGradient id="${k}c" cx=".34" cy=".26" r=".85"><stop offset="0" stop-color="#fff"/><stop offset=".16" stop-color="${c[0]}"/><stop offset=".45" stop-color="${c[1]}"/><stop offset=".78" stop-color="${c[2]}"/><stop offset="1" stop-color="${c[3]}"/></radialGradient><filter id="${k}s" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="5" stdDeviation="5" flood-opacity=".55"/></filter><clipPath id="${k}p">SHAPE</clipPath></defs>`;
 const body={number:'<circle cx="60" cy="60" r="50"/>',dot:'<circle cx="60" cy="60" r="44"/>',arrow:'<path d="M8 42 H62 V18 Q62 10 69 15 L114 54 Q119 60 114 66 L69 105 Q62 110 62 102 V78 H8 Q2 78 2 72 V48 Q2 42 8 42Z"/>',pin:'<path d="M60 6 C33 6 16 25 16 49 C16 79 48 98 60 116 C72 98 104 79 104 49 C104 25 87 6 60 6Z"/>'}[shape]||'<circle cx="60" cy="60" r="50"/>';
 const inner={number:`<circle cx="60" cy="60" r="38" fill="url(#${k}b)"/><circle cx="60" cy="60" r="33" fill="url(#${k}a)"/>`,dot:'',arrow:`<path d="M12 50 H70 V28 L105 60 L70 92 V70 H12Z" fill="url(#${k}b)" opacity=".55"/><path d="M14 53 H73 V36 L99 60 L73 62 H14Z" fill="#fff" opacity=".35"/>`,pin:`<circle cx="60" cy="49" r="26" fill="url(#${k}b)"/><circle cx="60" cy="49" r="21" fill="url(#${k}a)"/>`}[shape]||'';
 const num=(shape==='number'||shape==='pin')&&n?`<text x="60" y="${shape==='pin'?59:78}" text-anchor="middle" font-weight="800" font-size="${shape==='pin'?30:50}" fill="${c[5]}" stroke="${c[0]}" stroke-width="1.6" paint-order="stroke">${n}</text>`:'';
 return `<svg class="mk" viewBox="0 0 120 122" overflow="visible">${def.replace('SHAPE',body)}<g filter="url(#${k}s)" opacity="${gl?.94:1}">${body.replace('/>',` fill="url(#${k}${shape==='dot'?'c':'a'})" stroke="${c[3]}" stroke-width="2"/>`)}</g>${inner}<ellipse cx="${shape==='arrow'?40:46}" cy="${shape==='arrow'?49:30}" rx="${shape==='arrow'?34:24}" ry="${shape==='arrow'?4:9}" fill="#fff" opacity="${gl?.8:.5}" transform="rotate(${shape==='arrow'?0:-24} 46 30)"/>${num}<g clip-path="url(#${k}p)"><rect class="sh" x="-60" y="-10" width="26" height="150" fill="#fff" opacity=".65" transform="skewX(-20)"/></g></svg>`}
/* 🗺️ a real map: Natural Earth borders, the places, a line that travels while the distance counts */
const NAMES={ti:{ER:'ኤርትራ',ET:'ኢትዮጵያ',SD:'ሱዳን',SS:'ደቡብ ሱዳን',DJ:'ጅቡቲ',SO:'ሶማልያ',KE:'ኬንያ',UG:'ኡጋንዳ',EG:'ግብጺ',LY:'ሊብያ',TD:'ቻድ',SA:'ስዑዲ ዓረብ',YE:'የመን',CF:'ማእከላይ ኣፍሪቃ'},am:{ER:'ኤርትራ',ET:'ኢትዮጵያ',SD:'ሱዳን',SS:'ደቡብ ሱዳን',DJ:'ጂቡቲ',SO:'ሶማሊያ',KE:'ኬንያ',UG:'ኡጋንዳ',EG:'ግብፅ',LY:'ሊቢያ',TD:'ቻድ',SA:'ሳዑዲ አረቢያ',YE:'የመን',CF:'ማዕከላዊ አፍሪካ'}};let WD=null;const loadWorld=async()=>{if(WD)return WD;let w=window.WORLD;if(!w){try{w=await(await fetch('/ad/world.json')).json()}catch(e){return null}}const A=w.arcs.map(a=>{let x=0,y=0;return a.map(q=>{x+=q[0];y+=q[1];return[x*w.s[0]+w.o[0],y*w.s[1]+w.o[1]]})});
 const ring=r=>{let o=[];r.forEach((i,k)=>{const a=i<0?A[~i].slice().reverse():A[i];o=o.concat(k?a.slice(1):a)});return o};WD=w.geo.map(g=>({i:g.i,polys:(g.t==='P'?[g.a]:g.a).map(p=>p.map(ring))}));return WD};
const merc=(la,lo)=>[lo*Math.PI/180,-Math.log(Math.tan(Math.PI/4+cl(la,-80,80)*Math.PI/360))];
const kmOf=(a,b)=>{const r=Math.PI/180,h=Math.sin((b.lat-a.lat)*r/2)**2+Math.cos(a.lat*r)*Math.cos(b.lat*r)*Math.sin((b.lon-a.lon)*r/2)**2;return 12742*Math.asin(Math.sqrt(h))};
const inPoly=(x,y,r)=>{let c=0;for(let i=0,j=r.length-1;i<r.length;j=i++)if((r[i][1]>y)!==(r[j][1]>y)&&x<(r[j][0]-r[i][0])*(y-r[i][1])/(r[j][1]-r[i][1])+r[i][0])c=!c;return c};
function mapHtml(p,w,h){const pl=(p.places||[]).filter(q=>isFinite(q.lat)&&isFinite(q.lon)).slice(0,5);if(!WD||!pl.length)return'';
 const pts=pl.map(q=>merc(q.lat,q.lon)),xs=pts.map(q=>q[0]),ys=pts.map(q=>q[1]),span=Math.max((Math.max(...xs)-Math.min(...xs))/(w*.52),(Math.max(...ys)-Math.min(...ys))/(h*.46),.11/w),cx=(Math.max(...xs)+Math.min(...xs))/2,cy=(Math.max(...ys)+Math.min(...ys))/2,z=1/span;
 const X=q=>[(q[0]-cx)*z+w/2,(q[1]-cy)*z+h/2],vis=[-w*.6,-h*.6,w*1.6,h*1.6];let land='',names='';let dn=null;try{dn=new Intl.DisplayNames([S.lang||'en'],{type:'region'})}catch(e){}
 for(const c of WD){let d='',big=null,ba=0;const on=pl.some(q=>c.polys.some(po=>inPoly(q.lon,q.lat,po[0])));for(const po of c.polys){for(let k=0;k<po.length;k++){const r=po[k].map(q=>X(merc(q[1],q[0])));let a=1e9,b=1e9,e=-1e9,f=-1e9;for(const q of r){a=Math.min(a,q[0]);b=Math.min(b,q[1]);e=Math.max(e,q[0]);f=Math.max(f,q[1])}if(e<vis[0]||a>vis[2]||f<vis[1]||b>vis[3])continue;d+='M'+r.map(q=>q[0].toFixed(1)+' '+q[1].toFixed(1)).join('L')+'Z';const ar=(e-a)*(f-b);if(!k&&ar>ba){ba=ar;big=r}}}
  if(!d)continue;land+=`<path d="${d}" fill="${on?rgb(mix([34,46,68],S.B,.42)):'#223047'}" stroke="${on?'#fff':'#5A6B88'}" stroke-width="${on?3:1.6}" stroke-opacity="${on?.8:.7}"/>`;
  if(dn&&c.i&&big){const inb=big.filter(q=>q[0]>60&&q[0]<w-60&&q[1]>60&&q[1]<h-150);if(inb.length<3)continue;/* the point of the country, inside the frame, farthest from its border and from the places */
   let best=null,bs=0;for(let gx=140;gx<w-140;gx+=w/22)for(let gy=140;gy<h-200;gy+=h/14)if(inPoly(gx,gy,big)){let m=1e9;for(let i=0;i<big.length;i+=3)m=Math.min(m,Math.hypot(big[i][0]-gx,(big[i][1]-gy)*1.6));for(const q of pts){const u=X(q);m=Math.min(m,Math.hypot((u[0]-gx)*.8,(u[1]-gy)*1.8))}if(m>bs){bs=m;best=[gx,gy]}}
   let nm=(NAMES[S.lang]||{})[c.i]||'';if(!nm&&S.lang!=='ti'&&S.lang!=='am')try{nm=dn.of(c.i)}catch(e){}if(best&&bs>50&&nm&&nm!==c.i)names+=`<text x="${best[0]}" y="${best[1]}" text-anchor="middle" font-size="${Math.min(40,Math.max(26,bs*.36))}" font-weight="700" letter-spacing="${S.eth?0:3}" fill="#fff" opacity="${on?.62:.34}">${esc(nm)}</text>`}}
 const U=pts.map(X);let route='';let len=0;const seg=[];for(let i=1;i<U.length;i++){const a=U[i-1],b=U[i],m=[(a[0]+b[0])/2,(a[1]+b[1])/2],L=Math.hypot(b[0]-a[0],b[1]-a[1]),o=[m[0]+(b[1]-a[1])*.14,m[1]-(b[0]-a[0])*.14*Math.sign(b[0]-a[0]||1)*(b[0]>a[0]?1:-1)];if(o[1]>m[1])o[1]=2*m[1]-o[1];seg.push({a,b,o,L});len+=L;route+=`${i>1?'':`M${a[0]} ${a[1]}`} Q${o[0]} ${o[1]} ${b[0]} ${b[1]}`}
 const fs=Math.min(60,w*.05),lb=U.map((q,i)=>{const up=U.some((o,j)=>j!==i&&Math.abs(o[0]-q[0])<w*.24&&o[1]>q[1]&&o[1]-q[1]<fs*3.2)||U.every((o,j)=>j===i||o[1]>=q[1]);const wd=pl[i].name.length*fs*.33;const x=cl(q[0],wd+30,w-wd-30);return`<g class="lb" transform="translate(${x} ${q[1]+(up?-92:58+fs*.4)})"><text text-anchor="middle" font-size="${fs}" font-weight="800" fill="#fff" stroke="#050608" stroke-width="12" stroke-linejoin="round" paint-order="stroke">${esc(pl[i].name)}</text></g>`}).join('');
 const pins=U.map((q,i)=>`<g class="pn" data-x="${q[0]}" data-y="${q[1]}"><circle class="pu" cx="${q[0]}" cy="${q[1]}" r="16" fill="none" stroke="var(--m)" stroke-width="5"/><ellipse cx="${q[0]}" cy="${q[1]}" rx="13" ry="6" fill="#000" opacity=".5"/><g class="pm"><svg x="${q[0]-37}" y="${q[1]-72}" width="74" height="75" viewBox="0 0 120 122" overflow="visible">${metal(p.metal||'gold','pin','')}</svg></g></g>`).join('');
 const km=pl.slice(1).reduce((a,q,i)=>a+kmOf(pl[i],q),0),miles=p.unit==='miles',own=parseFloat(p.distance)>0?parseFloat(p.distance):0;p.total=own||(miles?km*.621371:km);p.own=!!own;p.seg=seg;p.len=len;
 return`<svg class="mp" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="position:absolute;left:0;top:0"><rect width="${w}" height="${h}" fill="#0B1626"/><g class="cam">${land}${names}<path class="ro2" d="${route}" fill="none" stroke="#050608" stroke-opacity=".7" stroke-width="17" stroke-linecap="round"/><path class="ro" d="${route}" fill="none" stroke="var(--m)" stroke-width="9" stroke-linecap="round" pathLength="1000" stroke-dasharray="0 1001"/><g class="tip"><circle r="17" fill="#fff"/><circle r="10" fill="var(--b)"/></g>${pins}${lb}</g>${pl.length>1?`<g class="di"><rect rx="30" height="112" fill="#050608" fill-opacity=".86" stroke="var(--m)" stroke-width="4"/><text y="78" text-anchor="middle" font-size="66" font-weight="800" fill="#fff"></text></g>`:''}<text x="${w-18}" y="${h-14}" text-anchor="end" font-size="17" fill="#fff" opacity=".45">Map: Natural Earth</text></svg>`}
function mapTick(p,e,u,d,w,h){const n=(p.places||[]).length,cam=e.querySelector('.cam');if(!cam)return;const q=out(u/1.6),z=.72+.28*q;cam.setAttribute('transform',`translate(${w/2*(1-z)} ${h/2*(1-z)}) scale(${z})`);
 const go=.9,T=n>1?Math.max(1.4,Math.min(d-go-1.4,3.6)):0,f=io((u-go)/Math.max(.1,T)),ats=[go-.5];let a=0;(p.seg||[]).forEach(s=>{a+=s.L;ats.push(go+T*(a/p.len)*.92)});
 e.querySelectorAll('.pn').forEach((g,i)=>{const at=ats[i]??.4,b=back((u-at)/.45),pm=g.querySelector('.pm');g.style.opacity=cl((u-at)/.1);pm.setAttribute('transform',`translate(0 ${-(1-b)*190})`);const c=g.querySelector('.pu'),v=((u-at)/1.5)%1;c.setAttribute('r',16+60*Math.max(0,v));c.setAttribute('opacity',u>at?1-v:0)});
 e.querySelectorAll('.lb').forEach((g,i)=>{g.style.opacity=out((u-(ats[i]??.4)-.25)/.35)});
 const ro=e.querySelector('.ro'),tip=e.querySelector('.tip');if(n>1){ro.setAttribute('stroke-dasharray',`${1000*f} 1001`);e.querySelector('.ro2').style.opacity=f>.98?.7:0;const L=ro.getTotalLength(),pt=ro.getPointAtLength(L*f);tip.setAttribute('transform',`translate(${pt.x} ${pt.y})`);tip.style.opacity=f>0&&f<1?1:0;
  const di=e.querySelector('.di'),tx=di.querySelector('text'),v=p.total*f,word=`${p.own||f<1?'':'≈ '}${Math.round(f>=1&&!p.own&&v>=100?Math.round(v/10)*10:v).toString().replace(/\B(?=(\d{3})+(?!\d))/g,',')} ${p.unit==='miles'?'miles':'km'}`;if(tx.textContent!==word)tx.textContent=word;const bw=Math.max(300,word.length*37+70),r0=di.querySelector('rect');r0.setAttribute('width',bw);r0.setAttribute('x',-bw/2);di.setAttribute('transform',`translate(${w/2} ${W>H?46:40})`);di.style.opacity=cl((u-go)/.2)}else tip.style.opacity=0}

const pic=(p,b)=>{const src=(S.pics||{})[p.pic];if(!src)return'';const R=(S.sizes||{})[p.pic]||1.4;
 if(p.type==='screen'){const ph=p.frame!=='laptop';const h=ph?Math.min(b.h*.92,1000):0,w=ph?h*.5:Math.min(b.w*.95,b.h*1.25);return`<div class="pic fr" data-r="${R}" style="width:${w}px;height:${ph?h:w*.6}px;${ph?'border-radius:calc(56px*var(--k))':''}"><div style="${ph?'border-radius:42px':''}"><img src="${esc(src)}"></div></div>`}
 const w=Math.min(b.w,b.h*(b.side?.9:.62)*R),hh=Math.min(w/R,b.h*(b.side?.9:.62));return`<div class="pic" style="width:${b.side?Math.min(w,b.w*.48):w}px;height:${hh}px"><img src="${esc(src)}"></div>`};

function part(p,i){
 const face=S.face&&p.face,wide=W>H,e=document.createElement('div');let x,y,w,h;
 if(wide){w=face?1060:1700;x=face?(S.side==='left'?760:100):110;y=130;h=S.caps?770:850}else{x=70;w=940;y=230;h=face?700:S.caps?1190:1400}
 if(S.over&&p.type==='steps'){w=1010;x=S.side==='left'?96:W-w-96;y=225;h=600}
 const map=(S.motif==='truck'||S.motif==='shop'||S.motif==='cup')&&(p.type==='hook'||(p.type==='count'&&S.motif==='truck')||(p.type==='close'&&S.motif==='truck'))&&!(p.type==='hook'&&p.pic);
 if(map&&p.type!=='close')h=p.type==='count'?(wide?285:face?290:880):S.motif==='truck'?(wide?450:face?470:1080):(wide?(S.motif==='cup'?430:165):face?300:900);
 const src=(S.pics||{})[p.pic],inside=src&&p.type!=='close'&&!(p.type==='hook'&&p===(S.parts||[]).find(q=>q.type==='hook'&&S.pics&&S.pics[q.pic]));
 const top=map,side0=inside&&wide&&(!face||p.type==='screen'),mid=!wide&&!top||p.type==='close'||p.type==='quote'||(!top&&!side0&&wide&&(!face||inside)&&p.type!=='hook');
 e.className='p'+(top?' top':'')+(mid?' mid':'')+(S.eth?' eth':'');
 const big=wide?(face?1:1.25):1;
 e.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;--ts:${(p.type==='hook'?128:p.type==='close'?126:92)*big*(wide?1:.86)}px;--bs:${(wide?230:210)*(face?.86:1)}px;--ls:${wide?46:48}px;--rs:${wide?46:50}px`;
 const side=inside&&wide&&!face||(inside&&p.type==='screen'&&wide);const box={w:side?w:w,h:side?h:h*.72,side};
 let v='';const rows=(p.rows||[]).filter(r=>r&&(r.name||r.value));
 const T=p.title?`<div class="t">${words(p.title)}</div>`:'',L=p.label?`<div class="lab">${esc(p.label)}</div>`:'';
 if(p.type==='hook')v=T+(p.big?`<div class="big">${esc(p.big)}</div>`:'')+L;
 else if(p.type==='count')v=T+`<div><div class="big">${esc(p.big)}</div>${L}</div>`+(rows.length&&S.motif!=='truck'?`<div class="rows">${rows.map(r=>`<div class="r"><span>${esc(r.name)}</span><b>${esc(r.value)}</b></div>`).join('')}</div>`:'');
 else if(p.type==='list')v=T+`<div class="rows">${rows.map(r=>`<div class="r"><span>${esc(r.name)}</span><b>${esc(r.value)}</b></div>`).join('')}</div>`+L;
 else if(p.type==='steps')v=T+`<div class="rows st">${rows.map((r,i)=>`<div class="r">${metal(p.metal||'gold',p.mark||'number',i+1)}<span>${esc(r.name)}</span></div>`).join('')}</div>`+L;
 else if(p.type==='map')v='';
 else if(p.type==='checks')v=T+`<div class="rows">${rows.map(r=>`<div class="r ck">${CK}<span>${esc(r.name)}</span></div>`).join('')}</div>`+L;
 else if(p.type==='price')v=T+`<div>${p.old?`<div class="old">${esc(p.old)}<i></i></div>`:''}<div class="big">${esc(p.big)}</div>${L}</div>`;
 else if(p.type==='bars'){const mx=Math.max(1,...rows.map(r=>(num(r.value)||{v:0}).v));v=T+`<div class="bars">${rows.map(r=>`<div class="bar"><div><span>${esc(r.name)}</span><b>${esc(r.value)}</b></div><i data-w="${((num(r.value)||{v:0}).v/mx)}"></i></div>`).join('')}</div>`+L}
 else if(p.type==='ring'){const z=Math.min(h*.6,wide?480:560);v=T+`<div class="a-c" style="position:relative;width:calc(${z}px*var(--k));height:calc(${z}px*var(--k));${mid?'':'align-self:flex-start'}"><svg viewBox="0 0 200 200" style="width:100%;height:100%"><circle cx="100" cy="100" r="86" fill="none" stroke="var(--line)" stroke-width="18"/><circle class="arc" cx="100" cy="100" r="86" fill="none" stroke="var(--m)" stroke-width="18" stroke-linecap="round" pathLength="100" stroke-dasharray="0 100" transform="rotate(-90 100 100)"/></svg><div class="big" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;--bs:${z*.26}px">${esc(p.big)}</div></div>`+L}
 else if(p.type==='line'){const vs=rows.map(r=>(num(r.value)||{v:0}).v),step=(m=>{const q=Math.pow(10,Math.floor(Math.log10(m)));return[1,2,2.5,5,10].map(z=>z*q).find(z=>z*4>=m)||m/4})(Math.max(1,...vs)),mx=step*4,n=Math.max(1,rows.length-1);
  const px=k=>170+k*(700/n),py=z=>440-z/mx*380,fmt=z=>z>=1e6?+(z/1e6).toFixed(1)+'M':z>=1e4?+(z/1e3).toFixed(1)+'K':z.toLocaleString('en-US');
  v=T+`<svg class="ln" viewBox="0 0 1000 520" style="width:100%;height:calc(${Math.min(h*.62,w*.55)}px*var(--k))"><g font-size="28" fill="#B9C4D8" font-weight="600">${[0,1,2,3,4].map(k=>`<path d="M130 ${py(step*k)}H970" stroke="#33415E" stroke-width="${k?1.5:4}"/><text x="116" y="${py(step*k)+9}" text-anchor="end">${fmt(step*k)}</text>`).join('')}${rows.map((r,k)=>`<text x="${px(k)}" y="488" text-anchor="middle">${esc(r.name)}</text>`).join('')}</g><path d="M130 40V440" stroke="#33415E" stroke-width="4"/>
  <path class="arc" d="M${rows.map((r,k)=>`${px(k)} ${py(vs[k])}`).join(' L')}" fill="none" stroke="var(--m)" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" pathLength="100" stroke-dasharray="0 101"/>${rows.map((r,k)=>`<g class="pt"><circle cx="${px(k)}" cy="${py(vs[k])}" r="12" fill="#fff"/><text x="${px(k)}" y="${py(vs[k])-26}" text-anchor="middle" font-size="34" font-weight="800" fill="#fff" stroke="#050608" stroke-width="8" paint-order="stroke">${esc(r.value)}</text></g>`).join('')}</svg>`+L}
 else if(p.type==='quote')v=`<div class="t" style="--ts:${wide?78:72}px">“${words(p.title)}”</div>`+(p.who?`<div class="lab">${esc(p.who)}</div>`:'');
 else if(p.type==='close')v=(S.logo?`<img class="lg ${S.dark?'chip':''}" style="max-width:min(100%,560px);height:calc(${wide?130:170}px*var(--k))" src="${esc(S.logo)}">`:`<div class="t" style="--ts:70px">${esc(S.name)}</div>`)+T+L+(p.button?`<div><span class="btn">${esc(p.button)}</span></div>`:'');
 else v=T+(p.big?`<div class="big">${esc(p.big)}</div>`:'')+L;
 if(inside)v=side?`<div class="two">${pic(p,box)}<div>${v}</div></div>`:pic(p,{...box,h:h*(p.type==='photo'||p.type==='screen'?.95:.5)})+v;
 if(p.type==='map'){const full=!face,bx=full?[0,0,W,H]:wide?[S.side==='left'?710:0,0,1210,H]:[0,0,W,960];e.style.cssText+=`;left:${bx[0]}px;top:${bx[1]}px;width:${bx[2]}px;height:${bx[3]}px;display:block;overflow:hidden`;p.box=bx;v=mapHtml(p,bx[2],bx[3])+(p.title?`<div class="t mt" style="--ts:${wide?70:74}px">${words(p.title)}</div>`:'')}
 e.innerHTML=v;st.appendChild(e);if(p.type==='map')return{...p,el:e,rows,face,map:false,top,box:p.box};
 let k=1;const fits=()=>e.scrollHeight<=h+2&&e.scrollWidth<=w+2;while(k>.4&&!fits()){k-=.04;e.style.setProperty('--k',k);if(inside&&!side){const q=e.querySelector('.pic');if(q&&k<.9){q.style.height=q.offsetHeight*.95+'px';if(!q.classList.contains('fr'))q.style.width=q.offsetWidth*.97+'px';else q.style.width=q.offsetWidth*.95+'px'}}}
 return{...p,el:e,rows,face,map,top,box:{x,y,w,h}};
}
function sayIn(p){ /* the spoken words in short pieces, timed by their length */
 const ws=String(p.say||'').split(/\s+/).filter(Boolean),o=[];let c=[];
 for(const w of ws){c.push(w);if(c.length>=6||c.join(' ').length>30||/[.!?።፧]$/.test(w)){o.push(c.join(' '));c=[]}}
 if(c.length)o.push(c.join(' '));const all=o.reduce((a,x)=>a+x.length+3,0)||1;let t=p.v0??.15;const d=p.voice||Math.max(.5,p.to-p.from-.45);
 return o.map(x=>{const q={x,a:t,b:t+d*(x.length+3)/all};t=q.b;return q});
}
async function setup(spec,shape){
 S={...spec};W=shape==='tall'?1080:1920;H=shape==='tall'?1920:1080;st.style.width=W+'px';st.style.height=H+'px';st.innerHTML='';
 S.B=hex(S.color);const l=lum(S.B);S.M=l<.22?mix(S.B,[255,255,255],l<.05?.55:.4):S.B;S.eth=/[\u1200-\u137f]/.test((S.parts||[]).map(p=>p.title).join(''));
 st.style.setProperty('--m',rgb(S.M));st.style.setProperty('--b',rgb(S.B));st.style.setProperty('--bt',l>.42?'#0A0D14':'#fff');
 st.style.setProperty('--line',rgb(mix([24,30,44],S.B,.28)));st.style.setProperty('--card',rgb(mix([12,15,22],S.B,.07)));
 S.sizes={};S.dark=null;
 await Promise.all(Object.entries(S.pics||{}).map(([k,u])=>new Promise(z=>{const m=new Image();m.onload=()=>{S.sizes[k]=m.naturalWidth/m.naturalHeight;z()};m.onerror=()=>{delete S.pics[k];z()};m.src=u})));
 if(S.logo)await new Promise(z=>{const m=new Image();if(/^https?:/.test(S.logo))m.crossOrigin='anonymous';const bad=()=>{S.dark=true;z()};m.onerror=()=>{if(m.crossOrigin){S.dark=true;z()}else{S.logo=null;z()}};m.onload=()=>{try{const c=document.createElement('canvas');c.width=80;c.height=40;const g=c.getContext('2d');g.drawImage(m,0,0,80,40);const d=g.getImageData(0,0,80,40).data;let n=0,s=0,solid=0,li=0;for(let i=0;i<d.length;i+=4){if(d[i+3]>120){n++;const y=lum([d[i],d[i+1],d[i+2]]);s+=y;if(y>.6)li++}if(d[i+3]>250)solid++}S.dark=solid>3100?null:s/Math.max(1,n)<.3&&li/Math.max(1,n)<.08;z()}catch(e){bad()}};m.src=S.logo});
 if((S.parts||[]).some(p=>p.type==='map'))await loadWorld();st.classList.toggle('over',!!S.over);if(S.over){st.style.background='transparent';document.documentElement.style.background=document.body.style.background='transparent'}
 const bg=document.createElement('div');bg.id='bg';bg.className='a';bg.style.inset='0';bg.innerHTML=plain();if(S.over)bg.style.display='none';st.appendChild(bg);
 const world=document.createElement('div');world.id='world';world.className='a';const kind=S.motif,ws=W>H?1:.72;
 world.innerHTML=kind==='truck'||kind==='shop'||kind==='cup'?`<svg width="1920" height="1080" viewBox="0 0 1920 1080" overflow="visible" style="position:absolute;transform-origin:0 0">${kind==='truck'?truck(S.logo,S.name||''):kind==='shop'?shop(S.name||''):cup()}</svg>`:'';S.ws=ws;st.appendChild(world);
 const hp=(S.parts||[]).find(p=>p.type==='hook'&&S.pics&&S.pics[p.pic]);heroOf=null;if(hp){const d=document.createElement('div');d.id='hero';d.className='a';d.style.cssText='inset:0;overflow:hidden';d.innerHTML=`<img src="${esc(S.pics[hp.pic])}" style="width:100%;height:100%;object-fit:cover"><div class="a" style="inset:0;background:linear-gradient(${W>H?90:0}deg,#050608f2,#0506088c 60%,#05060833)"></div>`;st.appendChild(d)}
 P=(S.parts||[]).map(part);P.forEach(p=>p.caps=sayIn(p));if(hp)heroOf=P[S.parts.indexOf(hp)];
 if(kind==='truck'){let n=0;$('#signs').innerHTML=P.map((p,i)=>p.map&&p.type==='count'?p.rows.slice(0,4).map((r,j)=>`<g class="sg" data-p="${i}" data-j="${j}"><rect x="60" y="150" width="14" height="230" fill="#7F8EAD"/><rect x="306" y="150" width="14" height="230" fill="#7F8EAD"/><rect width="380" height="172" rx="14" fill="#0E7A4B" stroke="#EAF6F0" stroke-width="6"/><text x="190" y="66" text-anchor="middle" fill="#EAF6F0" font-weight="700" font-size="${Math.min(46,520/Math.max(8,r.name.length))}">${esc(r.name)}</text><text x="190" y="138" text-anchor="middle" fill="#EAF6F0" font-weight="700" font-size="${Math.min(58,470/Math.max(6,String(r.value).length))}">${esc(r.value)}</text></g>`).join(''):'').join('')}
 const add=(id,h,css)=>{const d=document.createElement('div');d.id=id;d.className='a';d.innerHTML=h;d.style.cssText=css||'';st.appendChild(d);return d};
 if(S.face){const wide=W>H;add('av',`<img id="avi" src="${esc(S.face)}"><div class="a" id="pill">${esc(S.pill||'AI presenter')}</div>`,wide?`left:${S.side==='left'?100:1250}px;top:70px;width:570px;height:${S.caps?860:940}px`:`left:70px;top:985px;width:940px;height:${S.caps?700:760}px`)}
 if(!S.over)add('brand',S.logo?`<img class="lg ${S.dark?'chip':''}" style="height:${W>H?(S.dark?76:58):88}px;max-width:360px" src="${esc(S.logo)}">`:`<b style="font-size:${W>H?36:44}px">${esc(S.name)}</b>`,`left:${W>H?100:70}px;top:${W>H?40:90}px`);
 if(S.caps)add('cap','<span></span>',`top:${W>H?950:1712}px;font-size:${W>H?44:52}px`);
 if(S.note)add('small',esc(S.note),`bottom:${W>H?14:40}px`);
 if(document.fonts&&document.fonts.ready)await document.fonts.ready;
 S.total=P.length?P[P.length-1].to:1;return{seconds:S.total};
}
const rise=(e,u,at,off)=>e&&e.querySelectorAll('.w>i').forEach((w,k)=>{w.style.transform=`translateY(${(1-out((u-at-k*.07)/.45))*125-(off?out((u-off)/.28)*125:0)}%)`});
function render(t){
 if(!P.length)return;t=cl(t,0,S.total-.001);let k=P.length-1;for(let i=0;i<P.length;i++)if(t>=P[i].from&&t<P[i].to){k=i;break}
 const p=P[k],u=t-p.from,d=p.to-p.from,wide=W>H;P.forEach((q,i)=>{q.el.style.visibility=i===k?'visible':'hidden'});
 const hero=$('#hero'),wd=$('#world'),road=p.map&&wd.firstChild;wd.style.display=road?'block':'none';$('#bg').style.visibility=road||p===heroOf?'hidden':'visible';
 if(hero){hero.style.visibility=p===heroOf?'visible':'hidden';hero.firstChild.style.transform=`scale(${1.04+.05*u/Math.max(3,d)})`}
 $('#g1').style.transform=`translate(${W*.55+Math.sin(t*.5)*120}px,${-300+Math.cos(t*.4)*90}px)`;$('#g2').style.transform=`translate(${-300+Math.cos(t*.45)*110}px,${H*.4+Math.sin(t*.6)*90}px)`;$('#grid').setAttribute('transform',`translate(${(t*60)%90} 0)`);
 if(road){const svg=wd.firstChild,z=S.ws*(wide?1:1),hh=wide?0:(p.face?1000:(S.caps?1620:1800))-1080*z;svg.style.transform=`translate(${wide?(p.face?(S.side==='left'?330:-330):0):-960*z+540}px,${hh}px) scale(${z})`;
  if(S.motif==='truck'){const x0=t*1150,mv=(id,v,m)=>$('#'+id).setAttribute('transform',`translate(${-((x0*v)%m)} 0)`);mv('h1',.03,1920);mv('h2',.08,1920);mv('h3',.25,1920);mv('dash',1,240);mv('posts',.8,480);
   const s=wide?(p.face?.74:.92):.7,rest=960-640*s,x=p.type==='close'?-1500+4200*Math.pow(cl((u-.1)/Math.max(3.4,d*.9)),1.2):(k===0?-1500+(1500+rest)*out(u/1.4):rest)+18*Math.sin(t);
   $('#truck').setAttribute('transform',`translate(${x} ${1000-392*s}) scale(${s})`);$('#tb').setAttribute('transform',`translate(0 ${2.2*Math.sin(t*17)+1.6*Math.sin(t*29)})`);st.querySelectorAll('.spin').forEach(e=>e.setAttribute('transform',`rotate(${x0%360})`));
   st.querySelectorAll('.sg').forEach(g=>{const mine=+g.dataset.p===k,n=p.rows.length,at=.5+(d-1.6)*(+g.dataset.j)/Math.max(1,n),X=1980-(u-at)*900;g.setAttribute('transform',`translate(${X} 428)`);g.style.visibility=mine&&X>-420&&X<2000?'visible':'hidden'})}
  else{const L=$('#lit');if(L)L.style.opacity=k===0?cl((u-.35)/.08)*(u<.62&&u>.5?.35:1):1;const q=$('#sh'),zz=1+.03*u/Math.max(2,d);if(q)q.setAttribute('transform',`translate(${960*(1-zz)} ${840*(1-zz)}) scale(${zz})`);
   const m=$('#steam');if(m)m.innerHTML=[0,1,2].map(i=>{const f=(t*.35+i/3)%1;return`<path d="M${890+i*70} ${610-f*190} q${26*Math.sin(t*2+i)} -46 0 -92 t0 -92" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" opacity="${.3*Math.sin(f*3.14)}"/>`}).join('')}}
 const e=p.el,gone=k<P.length-1?out((u-(d-.22))/.22):0;e.style.opacity=1-gone;e.style.transform=`translateX(${-60*gone}px)`;
 rise(e.querySelector('.t'),u,.08);
 if(p.type==='map')mapTick(p,e,u,d,p.box[2],p.box[3]);
 e.querySelectorAll('.mk .sh').forEach((x,i)=>x.setAttribute('x',-70+230*(((u-.8-i*.18)/2.4)%1)));
 const g=(x,at,dur=.45)=>out((u-at)/dur),span=Math.max(.8,Math.min(d*.62,3.2));
 const bg=e.querySelector('.big'),lab=e.querySelector('.lab');if(bg){const a=p.type==='price'?.75:.3,q=io((u-a)/Math.min(span,2.6)),b=p.type==='price'?back((u-a)/.45):g(0,a,.35);bg.style.opacity=cl((u-a)/.12);bg.style.transform=p.type==='ring'?'':`scale(${p.type==='price'?.6+.4*b:1})`;bg.style.transformOrigin=getComputedStyle(e).textAlign==='center'?'50% 50%':'0 60%';bg.textContent=p.type==='price'?p.big:show(p.big,q)}
 if(lab){const a=p.type==='close'?.55:bg?.6:Math.min(.9,d*.3);lab.style.opacity=g(0,a);lab.style.transform=`translateY(${(1-g(0,a))*24}px)`}
 const o=e.querySelector('.old');if(o){o.style.opacity=g(0,.15);o.lastChild.style.transform=`scaleX(${io((u-.55)/.35)})`}
 e.querySelectorAll('.r').forEach((r,i)=>{const n=p.rows.length,at=p.rows[i].at??(p.type==='steps'?.45+i*Math.max(.5,(d-1.6)/Math.max(1,n)*.8):(bg?.9:.45)+i*Math.min(.6,span/Math.max(1,n))),a=back((u-at)/.45);r.style.opacity=cl((u-at)/.12);r.style.transform=`translateX(${(1-a)*(S.side==='left'&&p.face?1:-1)*120}px) scale(${.9+.1*a})`;const b=r.querySelector('b');if(b)b.textContent=show(p.rows[i].value,io((u-at)/.7));const mk=r.querySelector('.mk');if(mk){mk.style.transform=`scale(${.3+.7*back((u-at-.1)/.5)})`;return}const c=r.querySelector('svg path');if(c)c.style.strokeDashoffset=1-io((u-at-.15)/.35)});
 e.querySelectorAll('.bar').forEach((r,i)=>{const at=.4+i*.22,q=io((u-at)/1.1);r.style.opacity=cl((u-at)/.15);r.lastChild.style.transform=`scaleX(${r.lastChild.dataset.w*q})`;r.querySelector('b').textContent=show(p.rows[i].value,q)});
 const arc=e.querySelector('.arc');if(arc){const q=io((u-.35)/Math.min(span,2.6));arc.setAttribute('stroke-dasharray',p.type==='ring'?`${cl((num(p.big)||{v:0}).v,0,100)*q} 100`:`${100*q} 101`);if(p.type==='ring')arc.style.opacity=q>0?1:0;e.querySelectorAll('.pt').forEach((x,i)=>{x.style.opacity=cl((q-i/Math.max(1,p.rows.length-1)*.98)/.04+(i?0:1)*(u>.3))})}
 const pc=e.querySelector('.pic');if(pc){const a=out((u-.05)/.55);pc.style.opacity=cl(u/.1);pc.style.transform=`translateY(${(1-a)*160}px) rotate(${(1-a)*2}deg)`;const m=pc.querySelector('img');if(p.type==='screen'){const over=Math.max(0,m.offsetHeight-m.parentNode.offsetHeight);m.style.transform=`translateY(${-over*io((u-.9)/Math.max(1.2,d-1.6))}px)`}else m.style.transform=`scale(${1.02+.07*u/Math.max(2,d)})`}
 const b=e.querySelector('.btn');if(b){const a=back((u-.8)/.45);b.style.opacity=cl((u-.8)/.1);b.style.transform=`scale(${a*(1+.03*Math.max(0,Math.sin((u-1.4)*6.283))*(u>1.4))})`}
 const lg=p.type==='close'&&e.querySelector('.lg');if(lg){lg.style.opacity=out(u/.25);lg.style.transform=`scale(${.85+.15*back(u/.5)})`}
 if($('#brand')){$('#brand').style.left=(wide?(S.side==='left'&&p.face&&S.face?760:100):70)+'px';$('#brand').style.opacity=p.type==='close'?0:out((t-.2)/.4)}
 const av=$('#av');let wait=null;if(av){const was=k>0&&P[k-1].face,next=k<P.length-1&&P[k+1].face,a=!p.face?0:Math.min(was?1:out(u/.5),next||k===P.length-1?1:1-out((u-(d-.25))/.25));av.style.visibility=a>0?'visible':'hidden';av.style.opacity=cl(a*3);av.style.transform=wide?`translateX(${(1-a)*(S.side==='left'?-700:700)}px)`:`translateY(${(1-a)*900}px)`;
  const im=$('#avi'),c=(S.clips||[]).find(c=>t>=c.from&&t<c.to);if(c){const n=cl(Math.floor((t-c.from)*c.fps),0,c.n-1)+1,src=`${c.dir}/${String(n).padStart(5,'0')}.jpg`;if(im.dataset.s!==src){im.dataset.s=src;im.src=src;wait=im.decode().catch(()=>{})}}else if(!S.clips)im.style.transform=`scale(${1.02+.012*Math.sin(t*1.7)})`}
 const cp=$('#cap');if(cp){const c=p.caps.find(c=>u>=c.a&&u<c.b),s=cp.firstChild;s.style.visibility=c?'visible':'hidden';if(c&&s.textContent!==c.x)s.textContent=c.x}
 return wait;
}
/* the live preview inside our own page: the parent sends {ad: spec, shape}, it plays by itself */
let t0=0,play=0,at=0;const fit=()=>{const k=Math.min(innerWidth/W,innerHeight/H);st.style.transform=`translate(${(innerWidth-W*k)/2}px,${(innerHeight-H*k)/2}px) scale(${k})`};
if(window.parent!==window){addEventListener('resize',fit);const tick=n=>{if(play&&S){at=((n-t0)/1000)%(S.total+.6);render(at)}requestAnimationFrame(tick)};requestAnimationFrame(tick);
 addEventListener('message',async m=>{if(m.origin!==location.origin||!m.data)return;if(m.data.ad){play=0;const run=busy=Symbol();await setup(m.data.ad,m.data.shape);if(busy!==run)return;fit();if(m.data.at!=null){render(m.data.at);return}t0=performance.now();play=1}});
 parent.postMessage({adReady:1},location.origin)}
</script></body></html>
'''
