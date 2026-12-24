// Check 탭: 묶음·검수 결과·확인 표시, 크로스체크 캡처 올리기(파일·붙여넣기)·원본 해상도 유지·일반 목록에서 제외·원본 보기·삭제 점검
const open=require('./live.js');(async()=>{
const seed={entries:[{id:"n1",type:"notam",data:{title:"TEST NOTAM",apts:["RKPK"],from:"2026-12-01",to:"2027-01-31"},created_at:"2026-12-01T00:00:00Z",updated_at:"2026-12-01T00:00:00Z"}],comments:[],settings:[]};
const o=await open({w:1300,seed});const b=o.b,p=o.p,er=o.errs;p.setDefaultTimeout(5000);const fails=[];const ok=(c,m)=>{if(!c)fails.push(m)};
await p.evaluate(()=>go("home"));await p.waitForTimeout(200);
ok(await p.evaluate(()=>document.querySelectorAll("#view .kpis .kpi").length===4&&!/CHK|크로스체크 캡처/.test(document.querySelector("#view .kpis").textContent)),"대시보드에 CHK가 남아 있음");
ok(await p.evaluate(()=>{const m=[...document.querySelectorAll("#side [data-menu]")].map(x=>x.dataset.menu);return m.indexOf("check")===m.indexOf("todo")+1}),"Check 메뉴가 Do list 바로 아래가 아님");
await p.click('#side [data-menu="check"]');await p.waitForTimeout(200);ok(await p.$("#xchk #xchk-file"),"Check 탭에 올리기 없음");
ok(await p.$("#xauto")&&!(await p.$("#xauto-late")),"자동 검수 안내 이상");
// 원본 크기 PNG 만들기(글자 있는 2400x1300)
const png=await p.evaluate(()=>{const c=document.createElement("canvas");c.width=2400;c.height=1300;const g=c.getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,2400,1300);g.fillStyle="#000";g.font="14px sans-serif";for(let y=20;y<1300;y+=18)g.fillText("BX 9836 ICN-HKG RTE ICNHKG1 ALTN VMMC EXTRA 2300 EP "+y,10,y);return c.toDataURL("image/png").split(",")[1]});
const buf=Buffer.from(png,"base64");
await p.setInputFiles("#xchk-file",[{name:"ifocs1.png",mimeType:"image/png",buffer:buf},{name:"note.txt",mimeType:"text/plain",buffer:Buffer.from("x")}]);
await p.waitForTimeout(1500);
let st=await p.evaluate(()=>({n:XCHK.length,msg:XCHK_MSG,ent:ENTRIES.filter(e=>e.owner==="__xchk__").length,notam:ENTRIES.filter(e=>e.type==="notam").length,items:document.querySelectorAll("#xchk [data-xopen]").length}));
ok(st.n===1&&st.items===1,"업로드 1장이 목록에 안 보임 "+JSON.stringify(st));
ok(/1장 올렸습니다/.test(st.msg)&&/이미지가 아닙니다/.test(st.msg),"결과 문구 이상: "+st.msg);
ok(st.ent===0,"캡처가 일반 항목(ENTRIES)에 섞임");ok(st.notam===1,"일반 NOTAM이 사라짐");
const raw=await p.evaluate(()=>JSON.parse(localStorage.getItem("fake-supa-db")).entries.find(r=>r.data.owner==="__xchk__").data);
ok(raw.img==="data:image/png;base64,"+png,"원본 PNG가 그대로 저장되지 않음");ok(raw.w===2400&&raw.h===1300,"해상도 기록 틀림");
ok(await p.evaluate(()=>/대기 1/.test(document.querySelector("#body .ckrow").textContent)&&!document.getElementById("xauto-late")),"대기 표시 이상");
// 10분 넘게 시작하지 않으면 안내, 검수 중이거나 방금 다른 건이 끝났으면 안내하지 않음
ok(await p.evaluate(()=>{const at=XCHK[0].at,L=()=>{renderCheckBody();return !!document.getElementById("xauto-late")};XCHK[0].at=Date.now()-11*60e3;const a=L();
  const R={id:"r",batch:"other",state:"done",shots:1,upAt:1,startAt:1,doneAt:Date.now(),msg:"",ack:{},n:1,wx:[],first:[],notam:[],check:[],ok:"",miss:"",skip:"",unsure:[]};XRES=[R];const b=L();XRES=[{...R,state:"run",doneAt:0}];const c=L();XRES=[];XCHK[0].at=at;renderCheckBody();return a&&!b&&!c}),"늦음 안내 이상");
// 붙여넣기: 대시보드에서는 안 올라가고 Check 탭에서만
const paste=()=>p.evaluate(b64=>{const bin=atob(b64),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);const dt=new DataTransfer();dt.items.add(new File([u],"image.png",{type:"image/png"}));document.activeElement&&document.activeElement.blur();document.dispatchEvent(new ClipboardEvent("paste",{clipboardData:dt,bubbles:true}))},png);
await p.evaluate(()=>go("home"));await paste();await p.waitForTimeout(500);ok(await p.evaluate(()=>XCHK.length)===1,"대시보드에서 붙여넣기가 됨");
await p.evaluate(()=>go("check"));await p.waitForTimeout(100);await paste();
await p.waitForTimeout(1500);
st=await p.evaluate(()=>({n:XCHK.length,t:XCHK.map(x=>x.title)}));ok(st.n===2&&st.t.includes("붙여넣은 캡처"),"붙여넣기 업로드 안 됨 "+JSON.stringify(st));
// 너무 작거나 거의 빈 이미지는 올리지 않고 이유를 알림
for(const [w,h,re] of [[4,4,/너무 작아서\(4×4\)/],[1600,900,/거의 빈 화면/]]){await p.evaluate(async([w,h])=>{const c=document.createElement("canvas");c.width=w;c.height=h;const g=c.getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,w,h);const f=await new Promise(r=>c.toBlob(r,"image/png"));await xchkUpload([new File([f],"image.png",{type:"image/png"})])},[w,h]);
  ok(await p.evaluate(()=>XCHK.length)===2&&re.test(await p.evaluate(()=>(document.querySelector("#xchk-msg.red")||{}).textContent||"")),"빈 이미지 안내 이상 "+w)}
// 원본 100% 보기
await p.click("#xchk [data-xopen]");await p.waitForTimeout(400);await p.click('#zoom [data-xsc="1"]');await p.waitForTimeout(400);
const v=await p.evaluate(()=>{const i=document.getElementById("xchk-img");return i?{nw:i.naturalWidth,w:Math.round(i.getBoundingClientRect().width)}:null});
ok(v&&v.nw===2400&&v.w===2400,"원본 100% 보기 크기 틀림 "+JSON.stringify(v));
ok(await p.evaluate(()=>document.querySelector('#zoom [data-xnav="1"]').disabled),"한 장짜리 묶음인데 다음이 눌림");
await p.keyboard.press("Escape");await p.waitForTimeout(100);ok(!(await p.$("#zoom"))&&await p.$("#xchk"),"Esc로 원본 보기 안 닫힘");
// 동기화 후에도 일반 목록에 안 섞임
await p.evaluate(()=>syncAll());await p.waitForTimeout(400);ok(await p.evaluate(()=>ENTRIES.every(e=>e.owner!=="__xchk__")),"동기화 후 섞임");
// 묶음: 한 번에 올린 2장은 1건, 올린 순서대로
await p.setInputFiles("#xchk-file",[{name:"a.png",mimeType:"image/png",buffer:buf},{name:"b.png",mimeType:"image/png",buffer:buf}]);await p.waitForTimeout(1500);
let g=await p.evaluate(()=>({n:xGroups().map(x=>x.shots.length),rows:[...document.querySelectorAll("#body [data-xgrp]")].map(x=>x.dataset.xgrp),ids:xGroups().map(x=>x.id)}));
ok(g.n.length===3&&g.n[0]===2,"묶음 이상 "+JSON.stringify(g.n));ok(g.rows.join()===[...g.ids].reverse().join(),"진행 순서가 올린 순서가 아님");
await p.evaluate(()=>xchkOpen(xGroups()[0].shots[0].id));await p.waitForTimeout(300);await p.click('#zoom [data-xnav="1"]');await p.waitForTimeout(300);ok(await p.$("#zoom #xchk-img"),"다음 캡처 안 열림");await p.keyboard.press("Escape");
// 검수 중 → 완료, 다른 묶음과 섞이지 않음, 글자는 태그로 해석되지 않음
await p.evaluate(()=>xresSave("","","run"));ok(await p.evaluate(()=>document.querySelectorAll("#body [data-xgrp] .pill.soon").length)===1,"검수 중 표시 없음");
await p.evaluate(()=>xresSave("",{flights:15,first:[{flt:["901","903"],rt:"PUS 도착",text:"<img src=x onerror=window.__x=1>확인"}],notam:[{flt:"905",text:"활주로 폐쇄"}],check:[],ok:"RTE",unsure:["907 EXTRA"]}));await p.waitForTimeout(200);
let h=await p.evaluate(()=>({t:document.getElementById("body").textContent,first:document.querySelectorAll('[data-xsec="first"] .ckit').length,x:window.__x,wait:document.querySelectorAll("#body [data-xgrp]").length,ent:ENTRIES.filter(e=>e.owner==="__xres__").length,res:XRES.length}));
ok(h.first===1&&/901 · 903/.test(h.t)&&/판독 확인 1칸/.test(h.t)&&/15편/.test(h.t)&&/<img src=x/.test(h.t)&&!h.x,"결과 표시 이상");ok(h.wait===2&&h.res===1,"결과가 다른 묶음에 붙음 "+JSON.stringify([h.wait,h.res]));
await p.evaluate(()=>syncAll());await p.waitForTimeout(400);ok(await p.evaluate(()=>ENTRIES.every(e=>e.owner!=="__xres__")),"검수 결과가 일반 항목에 섞임");
// NOTAM 원문: 번호로 수집 자료·메일 항목에서 찾아 붙임, 못 찾으면 표시, 기상 칸은 기상을 본 결과에만
ok(await p.evaluate(()=>/확인하지 못했습니다/.test(document.querySelector('[data-xsec="wx"]').textContent)&&/이상 없음/.test(document.querySelector('[data-xsec="check"]').textContent)),"빈 칸 문구 이상");
ok(await p.evaluate(()=>xNone("wx",{hasWx:true,miss:""})==="이상 없음"&&xNone("wx",{hasWx:true,miss:"기상 자료 RJFF TAF 없음"})!=="이상 없음"&&xNone("wx",{hasWx:true,miss:"공지 기상 양호할 경우"})==="이상 없음"&&xNone("notam",{miss:"NOTAM 자료 없는 공항 ZZZZ"})!=="이상 없음"),"못 본 자료가 있는데 이상 없음으로 표시");
await p.evaluate(()=>{const f=window.fetch;window.__f=f;window.fetch=(u,o)=>/night-notams/.test(u)?Promise.resolve(new Response(JSON.stringify({entries:[{loc:"RKPK",no:"A1111/26",full:"(A1111/26 <b>RWY 36L</b> CLSD)"},{loc:"RKSI",no:"A2222/26",full:"(다른 공항)"},{loc:"RJFF",no:"0262/26",full:"(0262/26 RWY 16L SFL U/S)"},{loc:"RJFF",no:"A0262/26",full:"(영문자 붙은 다른 번호)"}]}))):/day-notams/.test(u)?Promise.resolve(new Response('{"entries":[]}')):f(u,o);
  ENTRIES.push({id:"m9",type:"notam",title:"메일 노탐",no:"A3333/26",apts:["RKSS"],body:"ILS 32L U/S",owner:"",from:"",to:""})});
await p.evaluate(()=>xresSave(XRES[0].batch,{flights:15,wx:[{flt:"901",text:"예보 시정 800m",raw:"TAF RKTU"}],first:[{flt:["901","903"],rt:"PUS 도착",text:"확인"}],notam:[{flt:"905",apt:"PUS",no:"A1111/26",text:"폐쇄"},{flt:"1",apt:"RKPK",no:"A2222/26",text:"번호는 있으나 공항 다름"},{flt:"2",apt:"RKSS",no:"A3333/26",text:"메일"},{flt:"3",apt:"FUK",no:"0262/26",text:"영문자 없는 번호"}],check:[],ok:"RTE",unsure:["907 EXTRA"]}));await p.waitForTimeout(200);
h=await p.evaluate(()=>({sec:[...document.querySelectorAll("[data-xsec]")].map(x=>x.dataset.xsec),raw:[...document.querySelectorAll('[data-xsec="notam"] .ckit')].map(x=>[x.querySelector("pre")?x.querySelector("pre").textContent:"",!!x.querySelector(".xnoraw")]),b:!!document.querySelector(".xraw b"),open:document.querySelectorAll("details.xraw[open]").length,row:XRES[0].notam[2]}));
ok(h.sec.join()==="first,wx,notam,check","결과 칸 순서 이상 "+h.sec);ok(/RWY 36L/.test(h.raw[0][0])&&!h.raw[0][1]&&!h.b,"수집 원문 안 붙음 "+JSON.stringify(h.raw[0]));ok(!h.raw[1][0]&&h.raw[1][1],"다른 공항 원문이 붙음");
ok(/ILS 32L U\/S/.test(h.raw[2][0])&&h.row.eid==="m9"&&!h.row.raw,"메일 항목 연결 안 됨 "+JSON.stringify(h.raw[2]));ok(h.raw[3][0]==="(0262/26 RWY 16L SFL U/S)","영문자 없는 번호의 원문이 안 붙음 "+JSON.stringify(h.raw[3]));ok(h.open===0,"원문이 펼쳐진 채 나옴");
await p.click('[data-xsec="notam"] .xraw summary');ok(await p.$("details.xraw[open]"),"원문이 안 펼쳐짐");await p.evaluate(()=>{window.fetch=window.__f});
// 4. 확인은 접혀 있고 기상·커퓨 항목과 확인하지 못한 것은 바로 보임. 펼친 상태와 확인 표시는 다시 그려도 유지
await p.evaluate(()=>{return xresSave(XRES[0].batch,{flights:15,wx:[],first:[{flt:"901",text:"확인"}],notam:[],check:[{flt:"1",text:"교체공항이 다릅니다"},{flt:"2",text:"시정이 낮아지는 중",raw:"METAR",src:"TAF·METAR"},{flt:"3",text:"PUS 커퓨와 30분 안"},{flt:"4",text:"EPLD 확인"},{flt:"5",text:"승무원 좌표 입력: 가짜 VOR 중단"},{flt:"6",text:"누락 확인: 활주로 폐쇄"},{flt:"7",text:"EPLD 1이 승객 무게 2보다 1 작습니다."},{flt:"8",text:"항로가 위험·제한구역을 지납니다: 가 구간"},{flt:"9",text:"항로가 활동 구역을 지납니다: 가 구간"}],miss:"기상 자료 RJFF TAF 없음",skip:"미계획 777",ok:"NOTAM 기준"})});await p.waitForTimeout(200);
const fold=()=>p.evaluate(()=>{const c=document.querySelector('[data-xsec="check"]'),d=c.querySelector(".xfold");return {open:d.open,sum:d.querySelector("summary").textContent,out:[...c.querySelectorAll(".ckit")].filter(x=>!d.contains(x)).map(x=>x.querySelector("b").textContent).join(),inn:d.querySelectorAll(".ckit").length,foot:c.querySelector("#xfoot").checkVisibility()&&!d.contains(c.querySelector("#xfoot")),skip:/미계획 777/.test(d.textContent),head:/9건/.test(c.querySelector("header").textContent),ack:c.querySelector('[data-xack="check:3"]').getAttribute("aria-pressed")}});
let fo=await fold();ok(!fo.open&&/참고 2건/.test(fo.sum)&&fo.out==="1,2,3,5,6,7,8"&&fo.inn===2&&fo.foot&&fo.skip&&fo.head,"확인 접기 이상 "+JSON.stringify(fo));
await p.click(".xfold>summary");await p.click('[data-xack="check:3"]');await p.waitForTimeout(300);fo=await fold();ok(fo.open&&fo.ack==="true","펼친 상태나 확인 표시가 유지되지 않음 "+JSON.stringify(fo));
// 확인 표시: 저장되고 되돌릴 수 있음
await p.click('[data-xack="first:0"]');await p.waitForTimeout(300);await p.evaluate(()=>{XCHK_SIG="";return xchkLoad()});ok(await p.evaluate(()=>document.querySelector('[data-xack="first:0"]').getAttribute("aria-pressed"))==="true","확인 표시 저장 안 됨");
await p.click('[data-xack="first:0"]');await p.waitForTimeout(300);ok(await p.evaluate(()=>document.querySelector('[data-xack="first:0"]').getAttribute("aria-pressed"))==="false","확인 표시 되돌리기 안 됨");
// 실패 기록, 지난 검수에서 골라 보기
await p.evaluate(()=>xresSave(xGroups()[1].id,null,"fail","읽지 못함"));await p.waitForTimeout(200);ok(await p.evaluate(()=>document.querySelectorAll("#body .tbl tbody tr").length)===2,"지난 검수 줄 수 이상");
await p.click("#body [data-xsel]");await p.waitForTimeout(200);ok(await p.evaluate(()=>/선택한 결과/.test(document.getElementById("body").textContent)&&/읽지 못함/.test(document.getElementById("body").textContent)),"지난 검수 보기 안 됨");
await p.click('#body [data-xsel=""]');await p.waitForTimeout(100);
// 삭제(두 번 눌러야), 모두 삭제. 검수 결과는 남음
await p.click("#xchk [data-xdel]");await p.waitForTimeout(100);ok(await p.evaluate(()=>XCHK.length)===4,"한 번 눌렀는데 삭제됨");
await p.click("#xchk [data-xdel]");await p.waitForTimeout(500);ok(await p.evaluate(()=>XCHK.length)===3,"삭제 안 됨");
await p.click("#xchk-delall");await p.click("#xchk-delall");await p.waitForTimeout(500);
st=await p.evaluate(()=>({n:XCHK.length,db:JSON.parse(localStorage.getItem("fake-supa-db")).entries.length,txt:document.getElementById("body").textContent}));ok(st.n===0&&st.db===3&&/캡처를 삭제했습니다/.test(st.txt),"모두 삭제 이상 "+JSON.stringify(st));
console.log("t_xchk 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));console.log("errors",er);await b.close();process.exit(fails.length||er.length?1:0)})();
