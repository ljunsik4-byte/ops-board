/* 특이 NOTAM(2026-12-25) 검사: 5종 분류, 같은 내용 합치기, 메일 NOTAM과 중복, 지역 접기·펼치기, 접힌 지역 건수, 숙지·신규, 검색, 자료를 못 읽었을 때 알림.
   실행: node tests/ci/t_special.js → 실패 0이어야 배포 */
const open=require('./live.js');
const T=h=>new Date(Date.now()+h*36e5).toISOString().slice(0,16),now=new Date().toISOString(),old=new Date(Date.now()-5*864e5).toISOString();
const R=(name,dep,arr,altns,off)=>({name,dep,arr,firs:["RKRR"],altns:altns||[],off:!!off});
const routes=[R("PUS/KIX","RKPK","RJBB",["RKTU"]),R("PUS/CAN","RKPK","ZGGG",["VMMC"]),R("PUS/HKG","RKPK","VHHH",["VMMC"]),R("PUS/BKK","RKPK","VTBS",["VTBD"]),R("PUS/GUM","RKPK","PGUM"),R("PUS/XIY","RKPK","ZLXY",[],true)];
const seed={entries:[{id:"m1",type:"notam",data:{title:"MAIL RWY",no:"G0009/26",apts:["CAN"],from:T(-48).slice(0,10),to:T(96).slice(0,10)},created_at:now,updated_at:now},
  {id:"m2",type:"notam",data:{title:"MAIL OTHER APT",no:"A0001/26",apts:["HKG"],from:T(-48).slice(0,10),to:T(96).slice(0,10)},created_at:now,updated_at:now}],comments:[],settings:[{owner:"u-test",routes}]};
const N=(loc,no,q,e,o={})=>Object.assign({loc,no,cat:"",from:T(-48),to:T(96),est:false,d:"",e,seen:old,full:"("+no+" NOTAMN\nQ) XXXX/Q"+q+"/IV/NBO/A/000/999/\nA) "+loc+" B) 1 C) 2\n"+(o.D?"D) "+o.D+"\n":"")+"E) "+e+")"},o);
const CAT=[ /* [Q코드, 본문, 기대 분류("" = 표시 안 함)] */
 ["MRLC","RWY 18L/36R CLSD DUE TO WIP","활주로 폐쇄"],["MRLT","RWY24R NOT AVBL FOR LANDING DUE TO WIP.","활주로 폐쇄"],["MRXX","FLW RWY CLSD DUE TO MAINT: 1. RWY05L/23R.","활주로 폐쇄"],
 ["MRLH","RWY 06R/24L NOT AVBL FOR ACFT ICAO CODE LETTER E AND ABOVE",""],["MRXX","SNOWTAM 12241251 01R 5/5/5",""],["MRXX","CNL NOTAM",""],["MRXX","RWY 07/25 OPEN FOR LDG AND TKOF",""],
 ["MXLC","TWY A1,A10(BTN RWY 06R/24L AND P) CLSD DUE TO MAINT",""],["MXLC","PORTION OF TWY F5 (BTN TWY G AND RWY 02/20) CLSD DUE WIP",""],
 ["MTCM","RWY 36L THR DISPLACED 300M","활주로 거리 단축"],["MDCH","DECLARED DISTANCES CHANGED RWY 18R TORA 2400M LDA 2400M","활주로 거리 단축"],["FATT","TRIGGER NOTAM-PERM AIRAC AIP AMDT NR14/2026 UPDATES OF LDA",""],
 ["MRXX","EXER EXTREME CTN DRG LDG RWY 02/20 TDZ BARRETTES DISPLACED SHORT BY 50M",""],
 ["ICAS","ILS RWY 36R U/S DUE TO REPLACEMENT","정밀접근"],["ITCG","ILS CAT II RWY 36L DOWNGRADED TO CAT I DUE TO WIP","정밀접근"],["ICCT","ILS-LOC,GP,DME FOR RWY 16L ON TEST, DO NOT USE","정밀접근"],["PIAU","IAP ILS OR LOC RWY 22L SUSPENDED","정밀접근"],
 ["LRAS","REDL FOR RWY 16L U/S LIGHTING SYSTEM CAT-2,3 FOR RWY 34R DOWNGRADED TO CAT-1","정밀접근"],["LRAS","REDL FOR RWY 16L/34R PARTLY U/S",""],["PMXX","RWY18L HUD SPECIAL CAT-II U/S.",""],["PIAU","PAR APCH RWY 36L NOT AVBL",""],["ICAK","ILS RWY 36R RESUMED",""],
 ["PICH","ILS LOC RWY 27 OCA(H) CHANGED TO 460FT",""],["PIAU","VOR RWY 36 NOT AVBL",""],
 ["FALC","AD CLSD DUE TO SN","공항 폐쇄·운영시간"],["FAAH","AP HR OF OPS CHANGED TO: 2200-1900.","공항 폐쇄·운영시간"],["XXXX","NIGHT CURFEW 1400-2100 DLY","공항 폐쇄·운영시간"],["FAHX","BIRD CONCENTRATION DRG 2100-1100",""],
 ["FFCG","AD CAT FOR FIRE FIGHTING AND RESCUE SERVICES DOWNGRADED FM 9 TO 7",""],["FFCG","AD CAT FOR FIRE FIGHTING AND RESCUE SERVICES DOWNGRADED FM 9 TO 6","소방·급유"],["FFCH","RFFS CHANGED TO: AD CAT FOR FIRE FIGHTING: CAT 9 RESCUE EQPT: FOUR (4) FIRE TRUCKS",""],["FFCG","RFF CAT REDUCED TO CAT 5","소방·급유"],
 ["FUAU","JET A-1 FUEL NOT AVBL","소방·급유"],["FUAU","AVGAS NOT AVBL",""],["OBCE","CRANES ERECTED DUE TO WIP",""]];
(async()=>{const {b,p,errs}=await open({seed});await p.waitForTimeout(1500);const fails=[];const ok=(c,m)=>{if(!c)fails.push(m)};
 const got=await p.evaluate(l=>l.map(x=>specialCat(x)),CAT.map(([q,e],i)=>N("RKPK","A"+(1000+i)+"/26",q,e)));
 CAT.forEach((c,i)=>ok(got[i]===c[2],"분류: "+c[1].slice(0,60)+" → "+(got[i]||"없음")+" (정답 "+(c[2]||"없음")+")"));
 const night=[N("RKPK","A0001/26","MRLC","RWY 18L/36R CLSD DUE TO WIP",{D:"1400-2100"}),N("RKPK","A0002/26","LRAS","REDL U/S"),N("ZGGG","G0009/26","MRLC","RWY01L/19R CLSD MAIL"),N("ZGGG","G0010/26","MRLC","RWY02L/20R CLSD"),
   N("VMMC","A0388/26","ICAS","ILS RWY34 U/S"),N("VTBS","A5087/26","MRLC","RWY 01/19 CLSD",{seen:now}),N("VTBS","C7404/26","MRLC","RWY 01/19 CLSD",{seen:now}),N("PGUM","A0100/26","MRLC","RWY 06L CLSD"),N("VTBD","A6000/26","MRLC","RWY 03L CLSD FUTURE",{from:T(100),to:T(200)}),N("VTBD","A6001/26","MRLC","RWY 03L CLSD PAST",{to:T(-1)})];
 const day=[N("RJBB","3507/26","MRLC","RWY 06L/24R CLSD"),N("RJBB","B3520/26","MRLC","RWY 06L/24R CLSD"),N("ZLXY","L1000/26","MRLC","RWY 06 CLSD OFF ROUTE")];
 const set=()=>p.evaluate(([n,d])=>{NIGHT={updated:new Date().toISOString(),locations:[],entries:n};DAY={updated:new Date().toISOString(),locations:[],entries:d};AUTO_FAIL.clear();state.ref=todayISO();go("home")},[night,day]);await set();
 const view=()=>p.evaluate(()=>Object.fromEntries([...document.querySelectorAll("details.region")].map(d=>[d.dataset.region,{open:d.open,cnt:d.querySelector(".rcnt").textContent,vis:getComputedStyle(d.querySelector(".rcnt")).display!=="none",rows:[...d.querySelectorAll(".witem")].filter(x=>x.querySelector("[data-nzoom]")).map(x=>x.textContent)}])));
 let v=await view();
 ok(v.KR&&v.KR.open&&!v.KR.vis,"국내 기본 펼침");["JP","CN","SEA","ETC"].forEach(k=>ok(v[k]&&!v[k].open&&v[k].vis,"기본 접힘과 건수 표시 "+k));
 ok(v.KR.rows.length===1&&v.KR.rows[0].includes("18L/36R")&&v.KR.rows[0].includes("1400-2100"),"국내 내용과 D) 시간대: "+JSON.stringify(v.KR.rows));
 ok(v.JP.rows.length===1&&v.JP.rows[0].includes("B3520/26")&&v.JP.cnt.includes("특이 NOTAM 1건"),"같은 내용 합치기: "+JSON.stringify(v.JP));
 ok(v.CN.rows.filter(x=>x.includes("A0388")).length===2&&v.CN.cnt.includes("특이 NOTAM 2건"),"교체공항은 도착 칸마다, 건수는 한 번: "+JSON.stringify(v.CN));
 ok(!v.CN.rows.some(x=>x.includes("G0009")),"메일에 있는 번호는 메일 쪽만");ok(!v.CN.rows.some(x=>x.includes("L1000")),"꺼진 노선 공항이 나옴");
 ok(v.SEA.rows.length===1&&v.SEA.cnt.includes("신규 1"),"기간 밖 제외와 신규: "+JSON.stringify(v.SEA));ok(v.ETC.rows.length===1,"기타(괌)");
 /* 펼치면 내용이 보이고, 다시 그려도 펼친 상태 유지 */
 await p.click('details.region[data-region="SEA"]>summary');await p.waitForTimeout(80);await p.evaluate(()=>keep(render));v=await view();ok(v.SEA.open&&!v.SEA.vis,"펼침 유지");
 ok(!(await p.$('details.region[data-region="ETC"] [data-goapt]')),"특이 NOTAM만 있는 공항은 이름을 눌러 옮겨 가지 않음");
 /* 원문 창, 신규 확인, 숙지 */
 await p.click('[data-nzoom="auto:VTBS:A5087/26"]');ok(await p.evaluate(()=>!!$("#zoom")&&$("#zoom").textContent.includes("C7404/26")),"원문 창의 같은 내용 번호");await p.click("#zclose");
 await p.click('[data-anew="auto:VTBS:A5087/26"]');await p.waitForTimeout(300);ok(!(await p.$("[data-anew]")),"신규 확인");
 await p.click('[data-aack="auto:VTBS:A5087/26"]');await p.waitForTimeout(300);v=await view();ok(!v.SEA||!v.SEA.rows.length,"숙지하면 빠짐");
 /* 국제용 번호가 먼저 사라져도 숙지 유지 */
 ok(await p.evaluate(()=>{COMMENTS["ack:auto:RJBB:3507/26"]=[{id:"z",text:"숙지함"}];const n=autoItems().filter(x=>x.box==="RJBB").length;delete COMMENTS["ack:auto:RJBB:3507/26"];return n===0}),"짝 번호로 숙지한 것");
 /* 검색하면 접힌 지역도 펼침, 지우면 원래대로 */
 await p.evaluate(()=>{state.q.home="RJBB";renderHome()});v=await view();ok(v.JP&&v.JP.open&&!v.KR,"검색 중 펼침");await p.evaluate(()=>{state.q.home="";renderHome()});v=await view();ok(!v.JP.open,"검색 뒤 접힘");
 /* Flight planning에는 안 나옴 */
 ok(await p.evaluate(()=>{state.q.plan="";go("plan");return !document.querySelector("#view [data-nzoom]")&&!entries("notam").some(e=>e.auto)}),"Flight planning에 특이 NOTAM이 나옴");
 /* 자료를 못 읽거나 오래되면 알림 */
 ok(await p.evaluate(()=>{AUTO_FAIL.add("day-notams.json");go("home");const a=$("#view .nnote").textContent.includes("읽지 못해");AUTO_FAIL.clear();DAY.updated=new Date(Date.now()-12*36e5).toISOString();renderHome();return a&&$("#view .nnote").textContent.includes("9시간 넘게")}),"자료 문제 알림");
 ok(!errs.length,"페이지 오류 "+errs.join(" | "));
 console.log("특이 NOTAM 검사: 분류",CAT.length,"건, 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));await b.close();process.exit(fails.length?1:0)})();
