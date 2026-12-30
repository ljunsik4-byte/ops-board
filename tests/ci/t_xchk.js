// Check 탭: 묶음·검수 결과·확인 표시, 크로스체크 캡처 올리기(파일·붙여넣기)·원본 해상도 유지·일반 목록에서 제외·원본 보기·삭제 점검
const open=require('./live.js');(async()=>{
const seed={entries:[{id:"n1",type:"notam",data:{title:"TEST NOTAM",apts:["RKPK"],from:"2026-12-01",to:"2027-01-31"},created_at:"2026-12-01T00:00:00Z",updated_at:"2026-12-01T00:00:00Z"}],comments:[],settings:[]};
const o=await open({w:1300,seed});const b=o.b,p=o.p,er=o.errs;p.setDefaultTimeout(5000);const fails=[];const ok=(c,m)=>{if(!c)fails.push(m)};
await p.evaluate(()=>go("home"));await p.waitForTimeout(200);
ok(await p.evaluate(()=>state.menu==="home"&&!!document.querySelector("#view .rtabs")&&!document.querySelector("#view .kpis")&&!/CHK|크로스체크 캡처|가장 임박한 마감|주의할 것|Flight planning에서 보기/.test(document.querySelector("#view").textContent)),"대시보드에 요약 카드, 제목 줄이나 CHK가 남아 있음");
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
  const R={id:"r",batch:"other",state:"done",shots:1,upAt:1,startAt:1,doneAt:Date.now(),msg:"",ack:{},n:1,list:[],wx:[],first:[],notam:[],check:[],ok:"",miss:"",skip:"",unsure:[]};XRES=[R];const b=L();XRES=[{...R,state:"run",doneAt:0}];const c=L();XRES=[];XCHK[0].at=at;renderCheckBody();return a&&!b&&!c}),"늦음 안내 이상");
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
let h=await p.evaluate(()=>({t:document.getElementById("body").textContent,first:document.querySelectorAll('.xf [data-xk="first"]').length,x:window.__x,wait:document.querySelectorAll("#body [data-xgrp]").length,ent:ENTRIES.filter(e=>e.owner==="__xres__").length,res:XRES.length}));
ok(h.first===2&&await p.evaluate(()=>[...document.querySelectorAll(".xf")].map(x=>x.dataset.xflt).join())==="901,903,905"&&/판독 확인 1칸/.test(h.t)&&/15편/.test(h.t)&&/<img src=x/.test(h.t)&&!h.x,"결과 표시 이상");ok(h.wait===2&&h.res===1,"결과가 다른 묶음에 붙음 "+JSON.stringify([h.wait,h.res]));
await p.evaluate(()=>syncAll());await p.waitForTimeout(400);ok(await p.evaluate(()=>ENTRIES.every(e=>e.owner!=="__xres__")),"검수 결과가 일반 항목에 섞임");
// NOTAM 원문: 번호로 수집 자료·메일 항목에서 찾아 붙임, 못 찾으면 표시, 기상 칸은 기상을 본 결과에만
ok(await p.evaluate(()=>!!document.querySelector("#xnowx")&&/확인한 범위에서 이상 없는 편 12/.test(document.querySelector("#xclean").textContent)),"기상을 못 봤는데 이상 없음으로 표시");
ok(await p.evaluate(()=>xNone("wx",{hasWx:true,miss:""})==="이상 없음"&&xNone("wx",{hasWx:true,miss:"기상 자료 RJFF TAF 없음"})!=="이상 없음"&&xNone("wx",{hasWx:true,miss:"공지 기상 양호할 경우"})==="이상 없음"&&xNone("notam",{miss:"NOTAM 자료 없는 공항 ZZZZ"})!=="이상 없음"),"못 본 자료가 있는데 이상 없음으로 표시");
await p.evaluate(()=>{const f=window.fetch;window.__f=f;window.fetch=(u,o)=>/night-notams/.test(u)?Promise.resolve(new Response(JSON.stringify({entries:[{loc:"RKPK",no:"A1111/26",full:"(A1111/26 <b>RWY 36L</b> CLSD)"},{loc:"RKSI",no:"A2222/26",full:"(다른 공항)"},{loc:"RJFF",no:"0262/26",full:"(0262/26 RWY 16L SFL U/S)"},{loc:"RJFF",no:"A0262/26",full:"(영문자 붙은 다른 번호)"}]}))):/day-notams/.test(u)?Promise.resolve(new Response('{"entries":[]}')):f(u,o);
  ENTRIES.push({id:"m9",type:"notam",title:"메일 노탐",no:"A3333/26",apts:["RKSS"],body:"ILS 32L U/S",owner:"",from:"",to:""})});
await p.evaluate(()=>xresSave(XRES[0].batch,{flights:15,wx:[{flt:"901",text:"예보 시정 800m",raw:"TAF RKTU"}],first:[{flt:["901","903"],rt:"PUS 도착",text:"확인"}],notam:[{flt:"905",apt:"PUS",no:"A1111/26",text:"폐쇄"},{flt:"1",apt:"RKPK",no:"A2222/26",text:"번호는 있으나 공항 다름"},{flt:"2",apt:"RKSS",no:"A3333/26",text:"메일"},{flt:"3",apt:"FUK",no:"0262/26",text:"영문자 없는 번호"}],check:[],ok:"RTE",unsure:["907 EXTRA"]}));await p.waitForTimeout(200);
await p.click("[data-xfall]");await p.waitForTimeout(100);h=await p.evaluate(()=>({raw:["905","1","2","3"].map(f=>document.querySelector('[data-xflt="'+f+'"] [data-xk="notam"]')).map(x=>[x.querySelector("pre")?x.querySelector("pre").textContent:"",!!x.querySelector(".xnoraw")]),b:!!document.querySelector(".xraw b"),open:document.querySelectorAll("details.xraw[open]").length,row:XRES[0].notam[2]}));
ok(/RWY 36L/.test(h.raw[0][0])&&!h.raw[0][1]&&!h.b,"수집 원문 안 붙음 "+JSON.stringify(h.raw[0]));ok(!h.raw[1][0]&&h.raw[1][1],"다른 공항 원문이 붙음");
ok(/ILS 32L U\/S/.test(h.raw[2][0])&&h.row.eid==="m9"&&!h.row.raw,"메일 항목 연결 안 됨 "+JSON.stringify(h.raw[2]));ok(h.raw[3][0]==="(0262/26 RWY 16L SFL U/S)","영문자 없는 번호의 원문이 안 붙음 "+JSON.stringify(h.raw[3]));ok(h.open===0,"원문이 펼쳐진 채 나옴");
await p.click('[data-xflt="905"] .xraw summary');ok(await p.$("details.xraw[open]"),"원문이 안 펼쳐짐");await p.evaluate(()=>{window.fetch=window.__f});
// 편명별 결과: 순서, 공통 묶기, 편마다 해당하는 기상만, 빠지는 항목 없음, 펼친 상태 유지, 한 편 모두 확인
await p.evaluate(()=>xresSave(XRES[0].batch,{flights:9,list:[{flt:"911",rt:"AAA → BBB"},{flt:"912",rt:"BBB → AAA"},{flt:"913",rt:"AAA → CCC"},{flt:"914",rt:"CCC → AAA"},{flt:"915",rt:"AAA → DDD"},{flt:"916",rt:"DDD → AAA"},{flt:"917",rt:"AAA → EEE"},{flt:"918",rt:"EEE → AAA"},{flt:"901",rt:"AAA → FFF"}],
  first:[{flt:["901"],rt:"AAA → FFF",text:"RTE 확인"}],wx:[{flt:["911","912","913"],rt:"교체공항 RKSS",apt:"RKSS",src:"TAF·METAR",raw:"TAF",text:"예보 24일 1900Z~25일 0300Z TEMPO 운고 400ft(911) / 예보 25일 0300Z~25일 0500Z 운고 300ft, 돌풍 35kt(912·913) / 최근 관측 24일 2030Z 시정 2800m. DISC 확인: EXTRA 911 1900(CD EP 기본), 912 1800(CD EC 기장 요청), 913 1700"}],
  notam:[{flt:["914","915"],apt:"RKSI",no:"A1/26",text:"두 편 NOTAM"},{flt:["911","914","915","916"],apt:"RKTU",no:"A2/26",text:"네 편 NOTAM"}],check:[{flt:["917"],text:"공지 확인"},{flt:[],text:"편 없는 확인"}],miss:"목록이 이어짐",skip:"미계획 777",ok:"NOTAM 기준"}));await p.waitForTimeout(200);
const S=()=>p.evaluate(()=>{const q=s=>document.querySelector(s),tx=e=>e?e.innerText:"";return {ord:[...document.querySelectorAll(".xf")].map(x=>x.dataset.xflt).join(),open:[...document.querySelectorAll(".xf.open")].map(x=>x.dataset.xflt).join(),fin:[...document.querySelectorAll(".xf.fin")].map(x=>x.dataset.xflt).join(),sum:tx(q("#xsum")),com:document.querySelectorAll("#xcom .ckit").length,only:tx(q("#xonly")),clean:tx(q("#xclean")),a911:tx(q('[data-xflt="911"]')),a912:tx(q('[data-xflt="912"]')),foot:tx(q("#xfoot"))+tx(q("#xinfo")),n:XRES[0].ack}});
let v1=await S();ok(v1.ord==="901,911,912,913,914,915,917"&&v1.open==="901","편 순서나 처음 펼침 이상 "+v1.ord+" / "+v1.open);
ok(v1.com===2&&/공통 항목만 있는 편 1 916/.test(v1.only)&&/^이상 없는 편 1 918/.test(v1.clean)&&/주의 1편/.test(v1.sum)&&/기상 3편/.test(v1.sum)&&/NOTAM 2편/.test(v1.sum)&&/확인 1편/.test(v1.sum)&&/목록이 이어짐/.test(v1.foot)&&/미계획 777/.test(v1.foot),"공통·이상 없는 편·요약 이상 "+JSON.stringify(v1));
ok(/운고 400ft/.test(v1.a911)&&!/300ft|돌풍/.test(v1.a911)&&/AAA → BBB/.test(v1.a911)&&/공통 1/.test(v1.a911)&&/운고 300ft/.test(v1.a912)&&/돌풍 35kt/.test(v1.a912)&&/시정 2800m/.test(v1.a912)&&/DISC 확인/.test(v1.a912),"접은 줄의 기상이 다른 편 것 "+v1.a911+" / "+v1.a912);
await p.click('[data-xfo="912"]');await p.waitForTimeout(100);v1=await S();ok(v1.open==="901,912"&&/EXTRA 1800\(CD EC 기장 요청\)/.test(v1.a912)&&!/1900\(|1700|400ft/.test(v1.a912),"펼친 편 내용 이상 "+v1.a912);
await p.click("[data-xfall]");await p.waitForTimeout(100);ok(await p.evaluate(()=>{const seen=new Set([...document.querySelectorAll("#ck-b [data-xack]")].map(x=>x.dataset.xack));return xItems(XRES[0]).every(x=>seen.has(x.id))&&[...document.querySelectorAll(".xf")].every(e=>e.querySelectorAll("[data-xack]").length===xItems(XRES[0]).filter(x=>x.fl.includes(e.dataset.xflt)).length)}),"펼쳐도 안 보이는 항목이 있음");
await p.click('[data-xflt="914"] [data-xall]');await p.waitForTimeout(400);v1=await S();ok(v1.fin==="914,915"&&!/914/.test(v1.open)&&v1.n["notam:0"]&&v1.n["notam:1"]&&!v1.n["wx:0"]&&/911/.test(v1.open),"한 편 모두 확인 이상 "+JSON.stringify([v1.fin,v1.open,v1.n]));
ok(await p.evaluate(()=>document.querySelector('[data-xflt="915"] [data-xack="notam:0"]').getAttribute("aria-pressed"))==="true","같은 항목이 다른 편에서 확인 안 됨");
await p.click('[data-xflt="914"] .xfb');await p.click('[data-xflt="914"] [data-xall]');await p.waitForTimeout(400);v1=await S();ok(!v1.fin&&!Object.keys(v1.n).length,"모두 확인 되돌리기 안 됨");
await p.setViewportSize({width:384,height:800});await p.waitForTimeout(100);ok(await p.evaluate(()=>document.documentElement.scrollWidth<=384),"폰 폭에서 옆으로 넘침");await p.setViewportSize({width:1300,height:900});
// 편 목록이 없고 편이 적히지 않은 예전 결과도 빠짐없이 보임. 편명이 많아도 잘리지 않음
ok(await p.evaluate(()=>{const n=xresNorm({id:"z",data:{state:"done",res:{flights:50,wx:[{text:"전체 기상",src:"TAF·METAR"}],check:[{flt:Array.from({length:45},(_,i)=>"1"+String(i).padStart(3,"0")),text:"많은 편"},{flt:"1 · 2",text:"글자 편명"}]}}}),h=xFlights(n);return /id="xgen"/.test(h)&&/전체 기상/.test(h)&&xByFlight(n).length===47&&/이상 없는 편 3<\/b>/.test(h)}),"예전 형식 결과 이상");
// 확인 표시: 저장되고 되돌릴 수 있음
await p.click('[data-xack="first:0"]');await p.waitForTimeout(300);await p.evaluate(()=>{XCHK_SIG="";return xchkLoad()});ok(await p.evaluate(()=>document.querySelector('[data-xack="first:0"]').getAttribute("aria-pressed"))==="true","확인 표시 저장 안 됨");
await p.click('[data-xack="first:0"]');await p.waitForTimeout(300);ok(await p.evaluate(()=>document.querySelector('[data-xack="first:0"]').getAttribute("aria-pressed"))==="false","확인 표시 되돌리기 안 됨");
// 판단 못 한 NOTAM: 편별 결과와 섞이지 않고, 확인하면 다음 결과에서도 확인된 것으로 보이고, 되돌릴 수 있음
await p.evaluate(()=>{const u=(k,no)=>({flt:["901"],apt:"RKPK",no,key:"RKPK:"+k,raw:"(원문 "+k+")",text:"<b>GROOVING</b> "+k});return xresSave(XRES[0].batch,{flights:2,list:[{flt:"901",rt:"PUS → KIX"},{flt:"902",rt:"KIX → PUS"}],wx:[],unk:[u("a","A1/26"),u("b","A2/26"),{flt:["901"],text:"key 없음"}]})});await p.waitForTimeout(200);
const uk=()=>p.evaluate(()=>[...document.querySelectorAll("#xunk [data-xunk]")].map(x=>x.dataset.xunk+x.getAttribute("aria-pressed")).join());
ok(await uk()==="RKPK:afalse,RKPK:bfalse"&&await p.evaluate(()=>!document.querySelector("#xunk b b,#xunk .ckit b")&&/처음 보는 내용 2건/.test(document.querySelector("#xunk").textContent)&&/이상 없는 편 2/.test(document.querySelector("#xclean").textContent)),"판단 못 한 NOTAM 표시 이상 "+await uk());
await p.click('[data-xunk="RKPK:a"]');await p.waitForTimeout(300);ok(await uk()==="RKPK:atrue,RKPK:bfalse","판단 못 한 NOTAM 확인 안 됨");
await p.evaluate(()=>syncAll());await p.waitForTimeout(400);ok(await p.evaluate(()=>ENTRIES.every(e=>e.owner!=="__xunk__")),"확인 기록이 일반 항목에 섞임");
await p.click('[data-xunk="RKPK:a"]');await p.waitForTimeout(300);ok(await uk()==="RKPK:afalse,RKPK:bfalse","판단 못 한 NOTAM 되돌리기 안 됨");
await p.click("[data-xunkall]");await p.waitForTimeout(300);ok(await uk()==="RKPK:atrue,RKPK:btrue"&&!(await p.$("[data-xunkall]")),"모두 확인 안 됨");
await p.screenshot({path:process.env.SHOT||"/tmp/xunk.png",fullPage:true});
await p.evaluate(()=>xunkAck([{key:"RKPK:a"},{key:"RKPK:b"}],false));await p.waitForTimeout(200);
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
