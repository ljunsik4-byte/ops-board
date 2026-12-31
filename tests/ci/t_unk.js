/* 분류 못 한 NOTAM(2026-12-31) 검사: 고르기, 이미 보이는 것 빼기, 예전 자료의 TRIGGER 안내 무시, 확인·되돌리기·모두 확인, Check와 함께 쓰는 확인 기록, 1분 확인, 검색, 팀 계정, 휴대폰 폭. 내용은 모두 가짜.
   실행: node tests/ci/t_unk.js  (SHOT=파일 을 주면 화면 저장) */
const open=require('./live.js');const now=new Date().toISOString(),d=h=>new Date(Date.now()+h*36e5).toISOString().slice(0,16);
const full=(no,loc,e,q)=>"("+no+" NOTAMN\nQ) RKRR/Q"+(q||"XXXX")+"/IV/NBO/A/000/999/3511N12856E005\nA) "+loc+" B) 2612200000 C) PERM\nE) "+e+")";
/* 기간은 원문 B), C)가 기준(2026-12-31, ntmFix)이라 원문의 기간을 칸과 같게 적음 */
const ym=t=>t.slice(2,4)+t.slice(5,7)+t.slice(8,10)+t.slice(11,13)+t.slice(14,16);
const it=(key,loc,no,e,o,q)=>{const x=Object.assign({key,loc,no,e,full:full(no,loc,e,q),from:"2026-12-20T00:00",to:"",est:false,seen:"",fir:false},o);x.full=x.full.replace("B) 2612200000 C) PERM","B) "+ym(x.from)+" C) "+(x.to?ym(x.to):"PERM"));return x},doc=(loc,no,ref)=>Object.assign(it("",loc,no,"TRIGGER NOTAM - AIRAC AIP "+ref+" WEF 24 DEC 2026"),{refs:[ref]});
const I=[it("RKPK:1","RKPK","A9001/26","ODD <b>THING</b>",{seen:now}),it("RKPK:1","RKPK","A9002/26","ODD <b>THING</b>"),it("RKPK:rwy","RKPK","A9003/26","RWY 18L/36R CLSD",{},"MRLC"),it("RKPK:mail","RKPK","A9004/26","MAILED"),
 it("RKPK:late","RKPK","A9005/26","LATER",{from:d(24*5)}),it("RKPK:end","RKPK","A9006/26","ENDED",{to:d(-1)}),it("KJFK:1","KJFK","A9007/26","ELSEWHERE"),it("FIR:1","RKRR","Z9001/26","ODD AIRSPACE",{fir:true}),it("FIR:hit","RKRR","Z9002/26","SHOWN ALREADY",{fir:true}),it("FIR:far","KZNY","Z9003/26","FAR AIRSPACE",{fir:true})];
const D=[doc("RJJJ","Q9001/26","SUP 901/26"),doc("RJBB","Q9002/26","SUP 901/26"),doc("RKRR","Z9004/26","SUP 902/26"),doc("RJJJ","Q9003/26","SUP 903/26"),doc("KZNY","A9008/26","SUP 904/26")];
const ent=(id,type,data)=>({id,type,created_at:now,updated_at:now,data:Object.assign({apts:[],title:"",body:"",no:""},data)}),row=(at,items,docs)=>ent("U","notice",{owner:"__firhit__",kind:"unk",title:"t",img:"-",at:String(at),body:JSON.stringify({at,items,docs})});
const T=Math.floor(Date.now()/1000),hit=ent("H","notice",{owner:"__firhit__",title:"t",img:"-",at:"1",body:JSON.stringify({at:1,src:now.slice(0,16),hits:[{loc:"RKRR",no:"Z9002/26",cat:"우회·폐쇄",text:"x",routes:["RKPK-RJBB"],win:[[T-60,T+9e4]],full:full("Z9002/26","RKRR","SHOWN ALREADY")}],pending:[],unread:[],stale:[]})});
const seed={entries:[row(T,I,D),hit,ent("M","notam",{title:"mail",no:"A9004/26",apts:["PUS"]}),ent("N","notice",{title:"SUP 903/26 공지",apts:["KIX"]})],comments:[],settings:[]};
(async()=>{const fails=[],ok=(c,m)=>{if(!c)fails.push(m)};
 for(const [team,w] of [[false,1300],[false,390],[true,1300]]){const {b,p,errs}=await open({seed,team,w}),t=(team?"팀 ":"")+w+" ";
  const S=()=>p.evaluate(()=>({u:[...document.querySelectorAll('[data-region="UNK"] [data-unk]')].map(x=>x.dataset.unk).join(),n:[...document.querySelectorAll('[data-region="NODOC"] [data-unk]')].map(x=>x.dataset.unk).join(),tx:[...document.querySelectorAll('[data-region="UNK"],[data-region="NODOC"]')].map(x=>x.textContent).join(" "),open:document.querySelectorAll('[data-region="UNK"][open],[data-region="NODOC"][open]').length,acks:JSON.parse(localStorage.getItem("fake-supa-db")).entries.filter(e=>e.data.owner==="__xunk__").map(e=>e.data.key).join()}));
  const put=(at,body)=>p.evaluate(([at,body])=>{const k="fake-supa-db",db=JSON.parse(localStorage.getItem(k)),r=db.entries.find(e=>e.id==="U");r.data.at=String(at);r.data.body=body;localStorage.setItem(k,JSON.stringify(db));return fastCheck()},[at,typeof body==="string"?body:JSON.stringify({at,items:body})]);
  let v=await S();
  if(team){ok(!v.u&&!v.n&&!/분류 못 한 NOTAM/.test(await p.textContent("#view")),t+"팀 계정에 보임");ok(await p.evaluate(()=>window.__writes.length===0),t+"쓰기 시도");await b.close();continue}
  ok(v.u==="RKPK:1,FIR:1"&&!v.n&&!/자료 없음/.test(await p.textContent("#view")),t+"고른 것이 다름 "+JSON.stringify([v.u,v.n]));
  ok(/RKPK A9001\/26 · RKPK A9002\/26/.test(v.tx)&&/ODD <B>THING<\/B>/i.test(v.tx)&&/신규/.test(v.tx)&&!v.open,t+"내용이나 처음 상태 이상");
  ok(await p.evaluate(()=>{const u=document.querySelector('#body [data-region="UNK"]'),o=[...document.querySelectorAll("#body .rtabs,#body .region")].filter(x=>x!==u);return o.length>0&&o.every(x=>u.compareDocumentPosition(x)&4)}),t+"지역 탭 위에 있지 않음");
  await p.click('[data-region="UNK"]>summary');await p.waitForTimeout(50);
  ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),t+"가로로 넘침");
  if(process.env.SHOT)await p.screenshot({path:process.env.SHOT+"-"+w+".png"});
  await p.click('[data-uack="RKPK:1"]');await p.waitForTimeout(150);v=await S();ok(v.u==="FIR:1"&&v.open===1&&v.acks==="RKPK:1",t+"확인이 안 됨 "+JSON.stringify(v));
  await p.click("[data-uundo]");await p.waitForTimeout(150);v=await S();ok(v.u==="RKPK:1,FIR:1"&&!v.acks&&!await p.$("#unklast"),t+"되돌리기가 안 됨");
  await p.click('[data-uackall="UNK"]');await p.waitForTimeout(150);v=await S();ok(!v.u&&v.acks.split(",").length===2&&/2건을 확인/.test(await p.textContent("#unklast")),t+"모두 확인 이상 "+JSON.stringify(v));
  await p.click("[data-uundo]");await p.waitForTimeout(150);v=await S();ok(v.u==="RKPK:1,FIR:1"&&!v.acks,t+"모두 되돌리기 이상");
  /* 저장 실패: 목록에 그대로 남고 알림 */
  await p.evaluate(()=>{const f=sb.from;sb.from=n=>{const q=f.call(sb,n);q.insert=()=>Promise.resolve({error:{message:"끊김"}});return q};window.__un=()=>{sb.from=f}});await p.click('[data-uack="RKPK:1"]');await p.waitForTimeout(150);v=await S();ok(v.u==="RKPK:1,FIR:1"&&/저장하지 못했습니다: 끊김/.test(await p.textContent("#unklast")),t+"실패를 알리지 않음");await p.evaluate(()=>window.__un());
  /* Check에서 확인한 것도 빠짐, 1000줄이 넘어도 */
  await p.evaluate(async()=>{const k="fake-supa-db",db=JSON.parse(localStorage.getItem(k));for(let i=0;i<1005;i++)db.entries.push({id:"x"+i,type:"notice",created_at:"",data:{owner:"__xunk__",img:"-",key:i===1004?"RKPK:1":"k"+i}});localStorage.setItem(k,JSON.stringify(db));await supaLoad()});v=await S();ok(v.u==="FIR:1",t+"다른 화면에서 확인한 것이 나옴 "+v.u);
  await put(T+1,[I[7],it("RKPK:2","RKPK","A9010/26","NEWER THING")]);v=await S();ok(v.u==="RKPK:2,FIR:1"&&!v.n,t+"1분 확인이 안 됨 "+v.u);
  await put(T+2,"{깨짐");v=await S();ok(v.u==="RKPK:2,FIR:1",t+"깨진 자료로 바뀜");
  await p.evaluate(()=>{state.q.home="newer";render()});v=await S();ok(v.u==="RKPK:2"&&v.open===1&&!await p.$("[data-uackall]"),t+"검색 이상 "+v.u);
  await p.evaluate(()=>supaLogout());ok(await p.evaluate(()=>UNK===null&&!XUNK.size),t+"로그아웃 뒤 남음");ok(!errs.length,t+"오류 "+errs.join("|"));await b.close()}
 console.log("분류 못 한 NOTAM 검사: 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));process.exit(fails.length?1:0)})();
