/* 사이트 자체 점검(2026-12-21) 검사: 가상 데이터로 4가지 점검이 잡히는지, 오탐(숙지함·꺼진 노선 전용 공항)이 없는지,
   "해당 화면으로"·"확인함"이 동작하는지, 표시 로직이 항목을 빠뜨리면 "대시보드에 안 뜨는 항목"으로 잡히는지.
   실행: node tests/ci/t_selfcheck.js → 실패 0이어야 배포 */
const open=require('./live.js');
const D=d=>new Date(Date.now()+d*864e5).toISOString().slice(0,10),now=new Date().toISOString();let i=0;
const rows=[
 ["notam",{title:"OK CAN",no:"Z1001/26",apts:["ZGGG"],from:D(-1),to:D(5)}],
 ["notice",{title:"NO APT",apts:[],date:D(-1)}],
 ["notam",{title:"UNKNOWN CODE",no:"Z1002/26",apts:["QQQQ"],from:D(-1),to:D(5)}],
 ["notam",{title:"FIR ONLY",no:"Z1003/26",apts:["RJJJ"],body:"RJBB 영향",from:D(-1),to:D(5)}],
 ["notam",{title:"ENDED",no:"Z1004/26",apts:["VTBS"],from:D(-9),to:D(-2)}],
 ["notam",{title:"DUP A",no:"Z1005/26",apts:["VVDN"],from:D(-1),to:D(5)}],
 ["notam",{title:"DUP B",no:"Z1005/26",apts:["VVDN"],from:D(-1),to:D(5)}],
 ["notam",{title:"ACKED NO APT",no:"Z1006/26",apts:[],from:D(-1),to:D(5),ack:true}],
 ["notam",{title:"OFF ROUTE ONLY",no:"Z1007/26",apts:["ZLXY"],from:D(-1),to:D(5)}],
].map(([type,d])=>({id:"s"+(i++),type,data:d,created_at:now,updated_at:now}));
const routes=[{name:"PUS/CAN",dep:"RKPK",arr:"ZGGG",firs:["RKRR"],altns:["ZGSZ"]},{name:"PUS/DAD",dep:"RKPK",arr:"VVDN",firs:["RKRR"],altns:[]},
 {name:"PUS/BKK",dep:"RKPK",arr:"VTBS",firs:["RKRR"],altns:["VTBD"]},{name:"PUS/XIY",dep:"RKPK",arr:"ZLXY",firs:["RKRR"],altns:[],off:true}];
const seed={entries:rows,comments:[],settings:[{owner:"u-test",routes}]};
(async()=>{const {b,p,errs}=await open({seed});await p.waitForTimeout(1500);const fails=[];const ok=(c,m)=>{if(!c)fails.push(m)};
 const L=await p.evaluate(()=>{state.ref=todayISO();go("home");return selfCheck().map(x=>({cat:x.cat,key:x.key,title:x.title,done:x.done}))});
 const has=(cat,t)=>L.some(x=>x.cat===cat&&x.title.includes(t));
 ok(has("cls","NO APT"),"공항 없음 미검출");ok(has("cls","UNKNOWN CODE"),"모르는 코드 미검출");ok(has("cls","FIR ONLY"),"FIR만 미검출");
 ok(has("tidy","ENDED"),"종료 미검출");ok(L.some(x=>x.cat==="tidy"&&x.key.startsWith("dup:")),"중복 미검출");
 ok(L.some(x=>x.cat==="route"&&x.key==="alt0:PUS/DAD"),"교체공항 빈칸 미검출(꺼진 노선 제외 확인)");
 ok(!L.some(x=>x.title.includes("ACKED")),"숙지한 항목 오탐");ok(!L.some(x=>x.cat==="miss"),"정상 상태에서 누락 오탐: "+JSON.stringify(L.filter(x=>x.cat==="miss")));
 ok(!L.some(x=>x.title.includes("OFF ROUTE")),"꺼진 노선 전용 공항 오탐");ok(!L.some(x=>x.title.includes("OK CAN")),"정상 항목 오탐");
 /* 배지·목록·이동 */
 const badge=await p.textContent("#chkbtn");ok(/점검 \d+건/.test(badge)&&+badge.match(/\d+/)[0]===L.length,"배지 숫자 "+badge+" / "+L.length);
 await p.click("#chkbtn");await p.waitForTimeout(100);ok(await p.$(".chk-pop"),"목록 안 열림");
 const k=L.find(x=>x.title.includes("UNKNOWN")).key;await p.click('[data-chkgo="'+k+'"]');await p.waitForTimeout(250);
 ok(await p.evaluate(()=>state.menu==="plan"&&!!document.querySelector("tr.flash")),"해당 화면 이동 실패");ok(!(await p.$(".chk-pop")),"이동 후 목록 안 닫힘");
 await p.click("#chkbtn");await p.click('[data-chkgo="alt0:PUS/DAD"]');await p.waitForTimeout(150);ok(await p.evaluate(()=>state.menu==="settings"),"Settings 이동 실패");
 /* 확인함 → 숨김, 되돌리기 */
 await p.click("#chkbtn");await p.click('[data-chkok="alt0:PUS/DAD"]');await p.waitForTimeout(400);
 const b2=await p.textContent("#chkbtn");ok(+b2.match(/\d+/)[0]===L.length-1,"확인함 후 숫자 "+b2);
 ok(await p.evaluate(()=>(COMMENTS["chk:alt0:PUS/DAD"]||[]).length===1),"확인함 저장 안 됨");
 if(!(await p.$(".chk-pop")))await p.click("#chkbtn");await p.click("#chkdone");await p.click('[data-chkok="alt0:PUS/DAD"]');await p.waitForTimeout(400);
 ok(+(await p.textContent("#chkbtn")).match(/\d+/)[0]===L.length,"되돌리기 실패");
 /* 표시 로직이 항목을 빠뜨리면 잡히는지 (일부러 고장) */
 const miss=await p.evaluate(()=>{const orig=watchGroups;window.watchGroups=function(){const W=orig();W.apts.forEach(g=>{g.items=g.items.filter(e=>e.title!=="OK CAN")});return W};
   const r=selfCheck().filter(x=>x.cat==="miss").map(x=>x.title);window.watchGroups=orig;return r});
 ok(miss.length===1&&miss[0].includes("OK CAN"),"고장 낸 누락 미검출: "+JSON.stringify(miss));
 /* 2026-12-22: 교체공항이 출발공항과 같아도(PUS/FUK의 PUS) 저장되고, 다른 노선은 그대로이며, 도착 공항 칸 머리글에 나오는지 */
 const before=await p.evaluate(()=>{go("settings");return JSON.stringify(ROUTES.filter(r=>r.name!=="PUS/DAD").sort((a,b)=>a.name.localeCompare(b.name)))});
 await p.dblclick('[data-st="sel"][data-id="PUS/DAD#1"]');await p.click('#stbox [data-st="edit"]');await open.alts(p,"altns","PUS HUI");
 await p.click('#stbox [data-st="save"]');await p.waitForTimeout(500);await p.reload();await p.waitForTimeout(2000);
 const dep=await p.evaluate(()=>({alt:ROUTES.find(r=>r.name==="PUS/DAD").altns.join(" "),rest:JSON.stringify(ROUTES.filter(r=>r.name!=="PUS/DAD").sort((a,b)=>a.name.localeCompare(b.name))),sub:(watchGroups().apts.find(g=>g.code==="VVDN")||{}).sub||""}));
 ok(dep.alt==="RKPK VVPB","출발공항과 같은 교체공항 저장 안 됨: "+dep.alt);ok(dep.rest===before,"다른 노선이 바뀜");ok(dep.sub.includes("교체 PUS HUI"),"도착 공항 칸 교체공항 표시: "+dep.sub);
 /* 2026-12-30: 공항 코드 아래에는 교체공항만(공항 이름·건수·기점 없음), 교체공항이 없으면 빈칸. 이름 검색은 그대로 */
 const hd=await p.evaluate(()=>{go("home");const W=watchGroups().apts;return [...document.querySelectorAll('.region:not([data-region="FIR"]) .wrow .rn')].map(e=>{const t=[...e.childNodes].find(n=>n.nodeType===3).textContent,g=W.find(g=>g.label===t);return [t,(e.querySelector("small")||{}).textContent||"",g?g.alt:"?"]})});
 ok(hd.length>1&&hd.every(x=>x[1]===x[2]&&/^(교체( [A-Z]{3,4})+)?$/.test(x[1]))&&hd.some(x=>/VVDN/.test(x[0])&&x[1]==="교체 PUS HUI")&&hd.some(x=>!x[1]),"공항 코드 아래 글자 "+JSON.stringify(hd));
 ok(await p.evaluate(()=>{const a=[...document.querySelectorAll('.region[data-region="FIR"] .wrow .rn')];return a.length>0&&a.every(e=>!e.querySelector("small"))}),"FIR 이름 아래 글자");
 ok(await p.evaluate(()=>{state.q.home="다낭";render();const r=[...document.querySelectorAll(".wrow .rn")].some(e=>/VVDN/.test(e.textContent));state.q.home="";render();return r}),"공항 이름 검색");
 ok(!errs.length,"페이지 오류 "+errs.join(" | "));
 console.log("자동 점검 검사: 항목",L.length,"건, 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));await b.close();process.exit(fails.length?1:0)})();
