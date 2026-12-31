/* 특이 NOTAM(2026-12-25) 검사: 6종 분류, 같은 내용 합치기, 메일 NOTAM과 중복, 지역 탭 전환과 건수, 신규 지역 이름 색, 숙지·신규, 검색, 자료를 못 읽었을 때 알림.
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
 ["LRAS","REDL FOR RWY 16L U/S LIGHTING SYSTEM CAT-2,3 FOR RWY 34R DOWNGRADED TO CAT-1","정밀접근"],["LRAS","REDL FOR RWY 16L/34R PARTLY U/S","최저치 영향"],["PMXX","RWY18L HUD SPECIAL CAT-II U/S.",""],["PIAU","PAR APCH RWY 36L NOT AVBL",""],["ICAK","ILS RWY 36R RESUMED",""],
 /* 진입등(2026-12-25): 일부 고장 포함, 연쇄섬광등·활주로등·예비 전원·최저치 표 조건은 제외 */
 ["LRAS","PALS FOR RWY 16L PARTLY U/S RMK: (1)REF AIP SUP 229/26","정밀접근"],["LAAS","APCH LGT RWY 36L U/S","정밀접근"],["LAXX","RWY 18R ALS NOT AVBL DUE TO MAINT","정밀접근"],["XXXX","APPROACH LIGHTING SYSTEM RWY 27 OUT OF SERVICE","정밀접근"],["XXXX","RWY 07 MALSR OUT OF SERVICE","정밀접근"],["XXXX","RWY 07 RAI LGT U/S","정밀접근"],
 ["LRAS","SEQUENCED-FLG-LGT FOR RWY 34L U/S PALS FOR RWY 34L U/S","정밀접근"],["LRAS","SEQUENCED-FLG-LGT FOR RWY 16L U/S",""],["LFAS","SEQUENCED FLASHING LGT OF ALS RWY 18 U/S",""],["LAAS","APCH LGT RWY 36L SEQUENCED FLASHING LGT U/S",""],["LRAS","APCH-GUIDANCE-LGT FOR RWY 16R U/S",""],
 ["LAAK","PALS RWY 36L RESUMED NORMAL OPERATION",""],["LAXX","APCH LGT RWY 21 ON ALTN",""],["PICH","OCA(H) 460FT VISIBILITY ALS CHANGED TO 1600M VISIBILITY NO ALS CHANGED TO 2500M","최저치 영향"],["LCAS","RCLL FOR RWY 06L/24R U/S","최저치 영향"],
 /* 최저치 영향(2026-12-25) */
 ["LZAS","RTZL FOR RWY 06L/24R U/S RMK: (1)REF AIP SUP 296/26","최저치 영향"],["LEAS","RWY 18L EDGE LGT U/S","최저치 영향"],["LTAS","THR LGT RWY 36 U/S","최저치 영향"],["LEXX","RWY EDGE LIGHTS SYSTEM 'A' ON ALTN",""],["LTXX","THRESHOLD RWY 21 ON ALTN",""],
 ["LRAS","RWY-THR-ID-LGT FOR RWY 16L U/S",""],["LRAS","STOP-BAR-LGT FOR B1 THRU B14 U/S",""],["LRAS","RWY-ENTRANCE-LGT FOR E2 U/S",""],["LRAS","TAXIING-GUIDANCE-SIGN FOR TWY E9 U/S",""],["LYAS","TWY-EDGE-LGT FOR WEST APN U/S",""],["LXAS","TWY CL LGT BTN RWY 18L AND TWY C U/S",""],["LPAS","PAPI RWY 36 U/S",""],["MMAS","RWY 24 DIRECTION SIGN FOR TWY C EXIT LGT U/S",""],
 ["PMCH","RWY 18L/R AND RWY 36L/R TKOF WX MINIMA CHANGED AS FLW: CEILLING 200FT / RVR 550M","최저치 영향"],["PMCH","CIRCLING: A B MDA(H) 280(214)M VIS 2700M","최저치 영향"],["PICH","IAC CHANGED ALT OCA/H LNAV: READ 660(653) INSTEAD OF 590(583)","최저치 영향"],
 ["PMXX","RWY05L ILS HUD SPECIAL CAT II OPERATION MINIMA AS FLW",""],["PICH","INTERMEDIATE APPROACH MOCA CHANGED FM 530M(QNH) TO 550M(QNH)",""],["PMCH","PAR RWY 36L MINIMA CHANGED",""],["FTAS","RWY06/24 RVR EQPT B U/S",""],
 ["PICH","ILS LOC RWY 27 OCA(H) CHANGED TO 460FT","최저치 영향"],["PIAU","VOR RWY 36 NOT AVBL",""],
 ["FALC","AD CLSD DUE TO SN","공항 폐쇄·운영시간"],["FAAH","AP HR OF OPS CHANGED TO: 2200-1900.","공항 폐쇄·운영시간"],["XXXX","NIGHT CURFEW 1400-2100 DLY","공항 폐쇄·운영시간"],["FAHX","BIRD CONCENTRATION DRG 2100-1100",""],
 ["FFCG","AD CAT FOR FIRE FIGHTING AND RESCUE SERVICES DOWNGRADED FM 9 TO 7",""],["FFCG","AD CAT FOR FIRE FIGHTING AND RESCUE SERVICES DOWNGRADED FM 9 TO 6","소방·급유"],["FFCH","RFFS CHANGED TO: AD CAT FOR FIRE FIGHTING: CAT 9 RESCUE EQPT: FOUR (4) FIRE TRUCKS",""],["FFCG","RFF CAT REDUCED TO CAT 5","소방·급유"],
 ["FUAU","JET A-1 FUEL NOT AVBL","소방·급유"],["FUAU","AVGAS NOT AVBL",""],["OBCE","CRANES ERECTED DUE TO WIP",""],
 /* 다른 종류 NOTAM 안에 적힌 ILS 접근 불가(2026-12-31, 가오슝 A4542/26) */
 ["WZLW","FIREWORKS WILL TAKE PLACE: 1.DOCUMENT NR: 1155031966 3.AIRSPACE BLOCKED. 4.IAP ILS RWY27, RNP RWY27, RNP RWY09 AND NDB RWY09 NOT AVBL. 5.COOR TEL: 0912","정밀접근"],["WZLW","FIREWORKS WILL TAKE PLACE: 3.AIRSPACE BLOCKED. 4.IAP RNP RWY09 AND NDB RWY09 NOT AVBL.",""],["WULW","UNMANNED ACFT WILL BE RELEASED NEAR ILS RWY 27 FINAL. TWY A NOT AVBL",""],["MXLC","TWY A CLSD. ILS CRITICAL AREA NOT AVBL FOR HOLDING",""]];
(async()=>{const {b,p,errs}=await open({seed});await p.waitForTimeout(1500);const fails=[];const ok=(c,m)=>{if(!c)fails.push(m)};
 const got=await p.evaluate(l=>l.map(x=>specialCat(x)),CAT.map(([q,e],i)=>N("RKPK","A"+(1000+i)+"/26",q,e)));
 CAT.forEach((c,i)=>ok(got[i]===c[2],"분류: "+c[1].slice(0,60)+" → "+(got[i]||"없음")+" (정답 "+(c[2]||"없음")+")"));
 const night=[N("RKPK","A0001/26","MRLC","RWY 18L/36R CLSD DUE TO WIP",{D:"1400-2100"}),N("RKPK","A0002/26","LPAS","PAPI RWY 36L U/S"),N("ZGGG","G0009/26","MRLC","RWY01L/19R CLSD MAIL"),N("ZGGG","G0010/26","MRLC","RWY02L/20R CLSD"),
   N("VMMC","A0388/26","ICAS","ILS RWY34 U/S"),N("VTBS","A5087/26","MRLC","RWY 01/19 CLSD",{seen:now}),N("VTBS","C7404/26","MRLC","RWY 01/19 CLSD",{seen:now}),N("PGUM","A0100/26","MRLC","RWY 06L CLSD"),N("VTBD","A6000/26","MRLC","RWY 03L CLSD FUTURE",{from:T(100),to:T(200)}),N("VTBD","A6001/26","MRLC","RWY 03L CLSD PAST",{to:T(-1)})];
 const day=[N("RJBB","3507/26","MRLC","RWY 06L/24R CLSD"),N("RJBB","B3520/26","MRLC","RWY 06L/24R CLSD"),N("ZLXY","L1000/26","MRLC","RWY 06 CLSD OFF ROUTE")];
 const set=()=>p.evaluate(([n,d])=>{NIGHT={updated:new Date().toISOString(),locations:[],entries:n};DAY={updated:new Date().toISOString(),locations:[],entries:d};AUTO_FAIL.clear();state.ref=todayISO();go("home")},[night,day]);await set();
 /* 비상공항(2026-12-30 사용자 결정): 노선에 있고 NOTAM이 수집돼도 대시보드(노선 공항·노선 외 공항), 수집 확인, Map 대상에 나오지 않음 */
 ok(await p.evaluate(x=>{const keep=ROUTES,N0=NIGHT,h0=$("#view").textContent;ROUTES=ROUTES.map(r=>r.name==="PUS/KIX"?normRoute(Object.assign({},r,{emgs:["ROAH"],emgsIn:["ZSPD"]})):r);NIGHT=Object.assign({},NIGHT,{entries:NIGHT.entries.concat(x)});renderHome();
  const t=$("#view").textContent,r=ROUTES.find(r=>r.name==="PUS/KIX"),out=r.emgs[0]==="ROAH"&&r.emgsIn[0]==="ZSPD"&&t===h0&&!t.includes("ZZEMG")&&!autoItems().some(i=>["ROAH","ZSPD"].includes(i.e.apts[0]))&&!collectMiss().some(c=>["ROAH","ZSPD"].includes(c))&&!mapHome().has("ROAH")&&!mapHome().has("ZSPD");ROUTES=keep;NIGHT=N0;renderHome();return out},[N("ROAH","Z0001/26","FALC","AD CLSD ZZEMG"),N("ZSPD","Z0002/26","MRLC","RWY 16/34 CLSD ZZEMG")]),"비상공항이 대시보드·Map에 섞임");
 const view=()=>p.evaluate(()=>Object.fromEntries([...document.querySelectorAll(".region")].map(d=>{const t=document.querySelector('[data-rtab="'+d.dataset.region+'"]');return [d.dataset.region,{open:d.tagName==="DETAILS"?d.open:!d.hidden&&d.offsetHeight>0,on:!!t&&t.getAttribute("aria-pressed")==="true",hot:!!t&&getComputedStyle(t).color===getComputedStyle(Object.assign(document.body.appendChild(document.createElement("i")),{style:"color:var(--red)"})).color,tab:t?t.textContent:"",vis:!!t&&t.getAttribute("aria-pressed")==="true",tip:t?t.title:"",cnt:t?"":d.querySelector(".rcnt").textContent,rows:[...d.querySelectorAll(".witem")].filter(x=>x.querySelector("[data-nzoom]")).map(x=>x.textContent)}]})));
 let v=await view();
 ok(v.KR&&v.KR.open&&v.KR.on&&v.KR.vis&&v.KR.tab==="국내","처음은 국내 탭");ok(await p.evaluate(()=>!document.querySelector("[data-rsum]")&&!/공항 \d+곳|그 외 \d+건|특이 NOTAM \d+건/.test(document.querySelector(".rtabs").textContent)),"탭 오른쪽 건수 글자는 삭제(2026-12-31 사용자 요청)");["JP","CN","SEA","ETC"].forEach(k=>ok(v[k]&&!v[k].open&&!v[k].on&&!v[k].vis&&!/[0-9]/.test(v[k].tab),"다른 지역은 이름만 "+k));
 ok(await p.evaluate(()=>{const y=[...document.querySelectorAll("[data-rtab]")].map(x=>x.getBoundingClientRect().top);return y.length>=5&&y.every(t=>t===y[0])}),"탭이 가로 한 줄");
 ok(v.SEA.hot&&!v.KR.hot&&!v.JP.hot&&!v.CN.hot,"신규 있는 지역만 이름 색 변경");
 ok(v.KR.rows.length===1&&v.KR.rows[0].includes("18L/36R")&&v.KR.rows[0].includes("매일 1400~2100Z"),"국내 내용과 D) 시간대: "+JSON.stringify(v.KR.rows));
 ok(v.JP.rows.length===1&&v.JP.rows[0].includes("B3520/26"),"같은 내용 합치기: "+JSON.stringify(v.JP));
 ok(v.CN.rows.filter(x=>x.includes("A0388")).length===2,"교체공항은 도착 칸마다, 건수는 한 번: "+JSON.stringify(v.CN));
 ok(!v.CN.rows.some(x=>x.includes("G0009")),"메일에 있는 번호는 메일 쪽만");ok(!v.CN.rows.some(x=>x.includes("L1000")),"꺼진 노선 공항이 나옴");
 ok(v.SEA.rows.length===1&&v.SEA.tip.includes("NOTAM 1건"),"기간 밖 제외와 신규: "+JSON.stringify(v.SEA));ok(v.ETC.rows.length===1,"기타(괌)");
 /* 펼치면 내용이 보이고, 다시 그려도 펼친 상태 유지 */
 await p.click('[data-rtab="SEA"]');await p.waitForTimeout(80);await p.evaluate(()=>keep(render));v=await view();ok(v.SEA.open&&v.SEA.on&&v.SEA.vis&&!v.KR.open&&!v.KR.vis,"고른 탭 유지, 한 지역만 보임");
 ok(!(await p.$('.region[data-region="ETC"] [data-goapt]')),"특이 NOTAM만 있는 공항은 이름을 눌러 옮겨 가지 않음");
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
 /* 2026-12-30: 안내 줄은 짧게, NMS 자료가 없거나 6시간을 넘으면 알림 */
 ok(await p.evaluate(()=>{go("home");const f=h=>{NIGHT.faa_updated=DAY.faa_updated=h==null?undefined:new Date(Date.now()-h*36e5).toISOString().slice(0,16)+"Z";renderHome();return $("#view .nnote").textContent};const a=f(5),b=f(7),c=f(null);f(0);return /^자동수집 NMS API 3분마다 확인/.test(a)&&!/NMS 자료/.test(a)&&/6시간 넘게/.test(b)&&/NMS 자료를 받지 못해/.test(c)}),"NMS 안내와 알림");
 ok(await p.evaluate(()=>{AUTO_FAIL.add("day-notams.json");go("home");const a=$("#view .nnote").textContent.includes("읽지 못해");AUTO_FAIL.clear();DAY.updated=new Date(Date.now()-15*36e5).toISOString();renderHome();const n=$("#view .nnote").textContent.includes("16시간 넘게");DAY.updated=new Date(Date.now()-17*36e5).toISOString();renderHome();return a&&!n&&$("#view .nnote").textContent.includes("16시간 넘게")}),"자료 문제 알림");
 ok(!errs.length,"페이지 오류 "+errs.join(" | "));
 console.log("특이 NOTAM 검사: 분류",CAT.length,"건, 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));await b.close();process.exit(fails.length?1:0)})();
