/* 대시보드 전수 검사 (2026-12-19): 저장소 실제 항목 전체 × 노선 조합 수백 가지.
   규칙(LOGIC_RULES)을 코드와 따로 계산한 "정답"과 watchGroups()·화면을 비교.
   실행: node t_invariant.js [조합 수, 기본 400]  → 위반 0이어야 배포 */
const open=require('./live.js');const fs=require('fs');
const N=+process.argv[2]||400;
const ROOT=process.env.ROOT||require('path').resolve(__dirname,'../..');
const mail=JSON.parse(fs.readFileSync(ROOT+'/data/entries.json')).entries;let i=0;const now=new Date().toISOString();
const rows=mail.map(o=>{const {type,...d}=o;return {id:"x"+(i++),type,data:d,created_at:now,updated_at:now}});
/* 가상 경계 사례(저장소에 없는 모양도 검사): 같은 제목 다른 공항, 3레터, FIR만, 공항 없음, 국내+해외, 해외 여러 곳, 내일 발효, 어제 종료 */
const D=d=>new Date(Date.now()+d*864e5).toISOString().slice(0,10);
[["notam",{title:"RWY CLSD TEST",no:"Z0001/26",apts:["MFM"],from:D(-1),to:D(5)}],["notam",{title:"RWY CLSD TEST",no:"Z0001/26",apts:["HKG"],from:D(-1),to:D(5)}],
 ["notam",{title:"FIR ONLY",no:"Z0002/26",apts:["RJJJ"],from:D(-1),to:D(5)}],["notice",{title:"NO APT NOTICE",apts:[],date:D(-1)}],
 ["notam",{title:"BASE+FOREIGN",no:"Z0003/26",apts:["PUS","CAN"],from:D(-1),to:D(5)}],["notice",{title:"MULTI FOREIGN",apts:["GUM","CEB","DAD"],date:D(-1)}],
 ["notam",{title:"SOON 2D",no:"Z0004/26",apts:["TPE"],from:D(2),to:D(9)}],["notam",{title:"SOON 6D",no:"Z0005/26",apts:["TPE"],from:D(6),to:D(9)}],
 ["notam",{title:"ENDED",no:"Z0006/26",apts:["BKK"],from:D(-9),to:D(-1)}],["altn",{title:"ALT TAB",apts:["TAG"]}],["notam",{title:"DOMESTIC ONLY",no:"Z0007/26",apts:["GMP"],from:D(-1),to:D(5)}]
].forEach(([type,d])=>rows.push({id:"x"+(i++),type,data:d,created_at:now,updated_at:now}));
const seed={entries:rows,comments:[],settings:[{owner:"u-test",routes:[]}]};
/* 세 버전(웹사이트·회사 파일·아티팩트)의 대시보드 계산 코드가 같은지 */
const FP=process.env.FP||"";/* 회사 파일·아티팩트 사본 폴더(Claude 작업 환경에서만). 없으면 동기화 검사는 건너뜀 */
const FNS=["watchGroups","nightAirports","nightItems","activeItems","aipItems","aipWatch","statusOf","normRoute","isFir","validStatus","noticeEnded"];
const grab=(src,f)=>{const i=src.indexOf("function "+f+"(");if(i<0)return null;const ends=["\nfunction ","\nasync function ","\nlet ","\nconst ","\nvar ","\n/*"].map(x=>src.indexOf(x,i+10)).filter(x=>x>0);return src.slice(i,Math.min(...ends))};
const srcs={site:fs.readFileSync(ROOT+'/index.html','utf8')};if(FP)try{srcs.co=fs.readFileSync(FP+'/co.html','utf8');srcs.art=fs.readFileSync(FP+'/art.html','utf8')}catch(e){console.log("회사 파일·아티팩트 사본 없음: 동기화 검사 건너뜀")}
const syncBad=[];FNS.forEach(f=>{const a=grab(srcs.site,f);Object.keys(srcs).forEach(k=>{if(k!=="site"&&grab(srcs[k],f)!==a)syncBad.push(f+" ("+k+")")})});
if(syncBad.length)console.log("세 버전 코드 다름:",syncBad.join(", "));
(async()=>{const {b,p,errs}=await open({seed});await p.waitForTimeout(4000);
const res=await p.evaluate((N)=>{
  let s=12345;const rnd=()=>(s=(s*1103515245+12345)%2147483648)/2147483648,pick=a=>a[Math.floor(rnd()*a.length)];
  const T=c=>toICAO(c),BS=new Set(BASES);
  const isAirport=c=>!!(ICAO2IATA[c]||(APT[c]&&APT[c].iata));
  const firOf=(c,routes)=>!isAirport(c)&&(FIR_SET.has(c)||routes.some(r=>r.firs.includes(c)));
  /* 노선 후보: 기본 예시 + 실제로 쓰는 노선들 */
  const POOL=DEFAULT_ROUTES.map(r=>({name:r.name,dep:r.dep,arr:r.arr,firs:r.firs.slice()})).concat([
    ["ICN/HKG","RKSI","VHHH",["RKRR","ZSHA","RCAA","VHHK"]],["PUS/CAN","RKPK","ZGGG",["RKRR","ZSHA","ZGZU"]],["PUS/CXR","RKPK","VVCR",["RKRR","VVHM"]],
    ["PUS/BKI","RKPK","WBKK",["RKRR","RPHI"]],["PUS/TAO","RKPK","ZSQD",["RKRR","ZSHA"]],["GMP/PUS","RKSS","RKPK",["RKRR"]],["CJU/KIX","RKPC","RJBB",["RKRR","RJJJ"]],
    ["ICN/NRT","RKSI","RJAA",["RKRR","RJJJ"]],["USN/CJU","RKPU","RKPC",["RKRR"]]].map(([name,dep,arr,firs])=>({name,dep,arr,firs})));
  const codesIn=new Set();ENTRIES.forEach(e=>(e.apts||[]).forEach(c=>codesIn.add(T(c))));RECORDS.forEach(r=>codesIn.add(r.apt));(NIGHT.locations||[]).forEach(c=>codesIn.add(c));
  const ALTPOOL=[...codesIn].filter(isAirport).concat(POOL.map(r=>r.arr));
  const saveE=ENTRIES.map(e=>e.ack),saveC=COMMENTS,saveR=ROUTES;const viol=[],seenV=new Set();let checks=0;
  const V=(k,msg)=>{const key=k+"|"+msg.replace(/조합 \d+/,"");if(seenV.has(key))return;seenV.add(key);viol.push(msg)};
  for(let n=0;n<N;n++){
    /* 노선: 무작위 부분집합, 사용 on/off, 야간, 교체공항(겹침 포함), 3레터/4레터 입력 */
    const cfg=POOL.filter(()=>rnd()<0.6).map(r=>{const three=rnd()<0.5,al=[];const k=Math.floor(rnd()*4);for(let j=0;j<k;j++)al.push(pick(ALTPOOL));
      return {name:r.name,dep:three?(ICAO2IATA[r.dep]||r.dep):r.dep,arr:three?(ICAO2IATA[r.arr]||r.arr):r.arr,firs:r.firs,altns:al.map(c=>rnd()<0.5?(ICAO2IATA[c]||c):c),off:rnd()<0.25,night:rnd()<0.5}});
    ROUTES=normRoutes(cfg);
    /* 숙지 무작위 */
    ENTRIES.forEach(e=>{e.ack=rnd()<0.15});const C=Object.assign({},saveC);RECORDS.forEach(r=>{if(rnd()<0.15)C["ack:"+r.id]=[{text:"숙지함"}]});
    (NIGHT.entries||[]).forEach(x=>{if(rnd()<0.15)C["ack:auto:"+x.loc+":"+x.no]=[{text:"숙지함"}]});COMMENTS=C;
    const on=ROUTES.filter(r=>!r.off),off=ROUTES.filter(r=>r.off);
    const onA=new Set(on.flatMap(r=>[r.dep,r.arr])),offA=new Set(off.flatMap(r=>[r.dep,r.arr]));
    const ALT={};on.forEach(r=>r.altns.forEach(x=>{if(!onA.has(x))(ALT[x]=ALT[x]||new Set()).add(r.arr)}));
    /* 정답: 유효·숙지 안 함 후보 */
    const t=nowMs(),ref=dayMs(state.ref),cand=[];
    entries("notam").forEach(e=>{if(e.ack)return;const f=e.from?tMs(e.from):-Infinity,to=e.to?tMs(e.to,true):Infinity;if(to<t||f-t>3*864e5)return;cand.push(e)});
    entries("notice").forEach(e=>{if(e.ack)return;if(e.to&&t>tMs(e.to,true))return;if(e.date&&ref<dayMs(e.date))return;cand.push(e)});
    entries("altn").forEach(e=>{if(e.ack)return;if(e.to&&dayMs(e.to)+864e5<=ref)return;cand.push(e)});
    RECORDS.forEach(r=>{const st=statusOf(r);if(st==="ended"||st==="replaced"||C["ack:"+r.id])return;cand.push({id:"aip:"+r.id,apts:[r.apt],type:"aip",title:r.title})});
    const W=watchGroups(),where={};
    W.apts.forEach(g=>g.items.forEach(e=>{(where[e.id]=where[e.id]||[]).push(g.code)}));W.firs.forEach(g=>g.items.forEach(e=>{(where[e.id]=where[e.id]||[]).push("FIR:"+g.code)}));
    const candIds=new Set(cand.map(e=>e.id));
    const tag=(e)=>(e.type+" "+(e.no||"")+" "+String(e.title||"").slice(0,30)+" ["+(e.apts||[]).join(",")+"]");
    const rs=()=>"노선: "+ROUTES.map(r=>r.name+(r.off?"(끔)":"")+(r.altns.length?"{교체 "+r.altns.map(x=>ICAO2IATA[x]||x).join(" ")+"}":"")).join(", ");
    cand.forEach(e=>{checks++;const ap=[...new Set((e.apts||[]).map(T).filter(Boolean))];const fir=ap.filter(c=>firOf(c,ROUTES)),air=ap.filter(c=>!firOf(c,ROUTES));
      const got=where[e.id]||[];
      const offOnly=c=>!onA.has(c)&&!ALT[c]&&offA.has(c);
      const live=air.filter(c=>!offOnly(c)),foreign=live.filter(c=>!BS.has(c));
      /* 반드시 들어가야 할 칸 */
      const must=new Set();
      foreign.forEach(c=>{if(onA.has(c))must.add(c);else if(ALT[c])ALT[c].forEach(a=>must.add(a));else must.add(c)});
      if(!foreign.length&&live.length&&!(air.some(offOnly)&&!fir.length))live.forEach(c=>{must.add(c);if(ALT[c])ALT[c].forEach(a=>must.add(a))});
      const hidden=!must.size&&air.some(offOnly)&&!fir.length;
      must.forEach(bx=>{if(!got.includes(bx))V(e.id+bx,"누락: "+tag(e)+" → "+(ICAO2IATA[bx]||bx)+" 칸에 없음 (현재 "+(got.join(" ")||"어디에도 없음")+") · "+rs())});
      if(!must.size&&!hidden&&!got.length)V(e.id,"누락: "+tag(e)+" → 대시보드 어디에도 없음 · "+rs());
      if(hidden&&got.length)V(e.id+"h","잘못 표시: "+tag(e)+" → 꺼진 노선 공항인데 "+got.join(" ")+"에 나옴 · "+rs());
      got.forEach(bx=>{if(!bx.startsWith("FIR:")&&offOnly(bx))V(e.id+bx+"o","잘못 표시: "+tag(e)+" → 꺼진 노선 공항 칸 "+bx+" · "+rs())})});
    Object.keys(where).forEach(id=>{if(id.startsWith("auto:"))return;if(!candIds.has(id)){const e=ENTRIES.find(x=>x.id===id)||{id};V(id+"x","잘못 표시: 숙지했거나 기간이 지난 항목이 나옴 "+tag(e))}});
    /* 자동 NOTAM: 사용·야간 노선의 출발·도착·교체공항만, 교체공항은 그 노선 도착 칸마다 */
    const NA={};on.filter(r=>r.night).forEach(r=>{[r.dep,r.arr].forEach(c=>{NA[c]=new Set([c])})});on.filter(r=>r.night).forEach(r=>r.altns.forEach(c=>{if(NA[c]&&NA[c].has(c))return;(NA[c]=NA[c]||new Set()).add(r.arr)}));
    const mailNos=new Set(entries("notam").flatMap(e=>String(e.no||"").match(/[A-Z]\d{3,4}\/\d{2}/g)||[]));const dup=new Set();
    (NIGHT.entries||[]).forEach(x=>{if(!x.no)return;const id="auto:"+x.loc+":"+x.no,got=where[id]||[];const dk=x.loc+"|"+(x.e||"")+"|"+(x.from||"")+"|"+(x.to||"");
      const skip=!NA[x.loc]||dup.has(dk)||mailNos.has(x.no)||C["ack:auto:"+x.loc+":"+x.no]||(x.to&&tMs(x.to)<=t)||(x.from&&tMs(x.from)-t>3*864e5);if(NA[x.loc])dup.add(dk);checks++;
      if(skip){if(got.length&&!(dup.has(dk)&&!NA[x.loc]))if(!NA[x.loc]||C["ack:auto:"+x.loc+":"+x.no])V(id+"s","잘못 표시: 자동 "+x.no+" "+x.loc+" → "+got.join(" ")+" · "+rs());return}
      NA[x.loc].forEach(bx=>{if(!got.includes(bx))V(id+bx,"누락: 자동 "+x.no+" ("+(ICAO2IATA[x.loc]||x.loc)+") → "+(ICAO2IATA[bx]||bx)+" 칸에 없음 (현재 "+(got.join(" ")||"없음")+") · "+rs())})});
    /* 화면: 계산된 항목 수 = 그려진 항목 수 */
    if(n%40===0){state.menu="home";state.q.home="";render();const dom=document.querySelectorAll(".watch .witem").length,calc=W.apts.concat(W.firs).reduce((k,g)=>k+g.items.length,0);if(dom!==calc)V("dom"+n,"화면 불일치: 계산 "+calc+"건, 화면 "+dom+"건 · "+rs())}
  }
  ENTRIES.forEach((e,i)=>e.ack=saveE[i]);COMMENTS=saveC;ROUTES=saveR;
  return {checks,viol:viol.slice(0,60),nv:viol.length,data:{entries:ENTRIES.length,aip:RECORDS.length,auto:(NIGHT.entries||[]).length}};
},N);
console.log(JSON.stringify(res.data),"검사",res.checks,"위반",res.nv);res.viol.forEach(v=>console.log(" -",v));console.log("errs",errs);await b.close();process.exit(res.nv||errs.length||syncBad.length?1:0)})()
