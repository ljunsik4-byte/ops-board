/* Settings 노선 저장: 다른 화면의 변경을 덮지 않는지, 켜고 끄기, 추가, 삭제, 되돌리기, 저장 실패, 연달아 누르기, 입력 확인 */
const open=require('./live.js');
const R=(name,dep,arr,firs,x={})=>({name,dep,arr,firs,altns:[],...x}),T="2026-01-01T00:00:00Z";
const seed={entries:[{id:"n1",type:"notice",created_at:T,updated_at:T,data:{title:"공지",apts:["RKPK"],date:"2026-01-01"}}],comments:[],settings:[{owner:"u-test",routes:[R("PUS/KIX","RKPK","RJBB",["RKRR","RJJJ"],{night:true}),R("PUS/TPE","RKPK","RCTP",["RKRR"]),R("PUS/HAN","RKPK","VVNB",["RKRR","VVHN"])]}]};
let bad=0,n0=0;const ok=(c,m)=>{if(!c){bad++;console.log(" ✗",m)}};
(async()=>{const {b,p,errs}=await open({seed});const w=(t=200)=>p.waitForTimeout(t);
 const shut=async()=>{for(let i=0;i<2&&await p.$("#stdlg[open]");i++){await p.keyboard.press("Escape");const q=await p.$('[data-st="drop"]');if(q)await q.click()}};
 const act=async(a,n)=>{if(["on","add","reg"].includes(a))await shut();if(a==="edit"&&!await p.$("#stdlg[open]"))await p.dblclick(`#stbox [data-st="sel"][data-id="${n}#1"]`);await p.click(`#stbox [data-st="${a}"]`+(n?`[data-id="${n}#1"]`:""))},sel=async n=>{await shut();await p.dblclick(`#stbox [data-st="sel"][data-id="${n}#1"]`)};
 const db=()=>p.evaluate(()=>JSON.parse(localStorage.getItem("fake-supa-db"))),get=async n=>(await db()).settings[0].routes.find(r=>r.name===n),names=async()=>(await db()).settings[0].routes.map(r=>r.name).sort().join();
 const baks=async()=>(await db()).entries.filter(e=>e.data.owner==="__routes__");
 const other=f=>p.evaluate(f=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));d.settings[0].routes=(new Function("l","return "+f))(d.settings[0].routes);localStorage.setItem("fake-supa-db",JSON.stringify(d))},f);
 const edit=async n=>{await sel(n);await act("edit",n)},f=(k,v)=>p.fill(`[data-sf="${k}"]`,v);
 const save=async()=>{await act("save");await w();return p.evaluate(()=>{const d=document.querySelector("#st-dm");return d&&d.textContent||document.querySelector("#st-msg").textContent})},sw=n=>p.getAttribute(`[data-st="on"][data-id="${n}#1"]`,"aria-checked");
 await p.evaluate(()=>go("settings"));await w();
 ok(await p.$$eval(".st-b b",x=>x.map(e=>e.textContent).join())==="PUS/KIX,PUS/TPE,PUS/HAN","목록 순서");
 /* 두 메뉴: 노선 목록은 이름과 빠진 자료만, 모두 있으면 이름만. 미입력 칩은 빠진 것이 있을 때만 */
 {const L=()=>p.$$eval("#st-list .st-b",x=>x.map(e=>e.textContent)),set=(n,x)=>other(`l.map(r=>r.name==="${n}"?Object.assign(r,${x}):r)`).then(()=>p.evaluate(()=>supaLoad())).then(()=>w(80)),keep=JSON.stringify((await db()).settings);
  ok((await L()).join("|")==="PUS/KIX미입력: 교체공항, 비상공항|PUS/TPE미입력: 교체공항, 비상공항|PUS/HAN미입력: 교체공항, 비상공항","노선 목록 "+await L());
  await set("PUS/KIX",'{altns:["RJOT"],altnsIn:["RKSS"],emgs:["RJFF"],emgsIn:["RKPC"]}');await set("PUS/TPE",'{altns:["RCKH"],emgsIn:["RKPC"]}');ok((await L()).slice(0,2).join("|")==="PUS/KIX|PUS/TPE미입력: 교체공항 TPE/PUS, 비상공항 PUS/TPE","한쪽 미입력 "+await L());
  ok(/^미입력 2$/.test(await p.textContent('[data-st="miss"]')),"미입력 수");await p.click('[data-st="miss"]');ok((await L()).length===2,"미입력만");await p.click('[data-st="tab"][data-v="p"]');
  ok((await L()).join("|")==="PUS/KIX미입력: 기본 항로, 교체공항 KIX/TAK, 교체공항 PUS/GMP|PUS/TPE미입력: 기본 항로, 교체공항 TPE/KHH|PUS/HAN미입력: 기본 항로","항로 목록 "+await L());ok(!await p.$("#stbox .st-sw,[data-st=add],#st-back"),"항로 메뉴에 노선 단추");
  await p.dblclick('[data-st="sel"][data-id="PUS/KIX#1"]');ok(!await p.$("#stdlg [data-ntm],#stdlg [data-emg],#stdlg dt"),"항로 창에 노선 자료");await p.click('[data-st="cross"]');ok(await p.$$eval("#stdlg [data-ntm]",x=>x.length)===2&&/노선/.test(await p.textContent(".st-det h3"))&&/TAK\s*항로 없음/.test(await p.textContent('.st-al[data-leg="out"]'))&&!await p.$("#stdlg .st-rt"),"노선 보기");await p.click('[data-st="cross"]');ok(await p.$("#stdlg .st-rt"),"항로 보기");await shut();
  await p.click('[data-st="tab"][data-v="r"]');await p.evaluate(()=>{ROUTES=[ROUTES[0]];stDraw()});ok((await L()).join()==="PUS/KIX"&&!await p.$('[data-st="miss"]'),"모두 입력했는데 표시가 남음");
  await p.evaluate(k=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));d.settings=JSON.parse(k);localStorage.setItem("fake-supa-db",JSON.stringify(d));return supaLoad()},keep);await w();ok((await db()).entries.length===1,"보기만 했는데 저장함")}
 /* 창: 한 번 누르면 고르기만, 두 번 누르면 열림. ESC·✕·바깥 누르기로 닫힘. 저장 안 한 수정은 묻고, 백스페이스로는 닫히지 않음 */
 {const O=()=>p.$("#stdlg[open]"),B='#stbox [data-st="sel"][data-id="PUS/KIX#1"]';await p.click(B);await w(400);ok(!await O()&&await p.$(".st-ul li.on"),"한 번에 열림");await p.dblclick(B);ok(await O()&&!await p.$(".st-det input"),"두 번 눌러도 안 열림");
  await p.keyboard.press("Backspace");ok(await O(),"백스페이스로 닫힘");await p.keyboard.press("Escape");ok(!await O()&&await p.evaluate(()=>document.activeElement.dataset.id==="PUS/KIX#1"),"ESC로 안 닫힘");await p.keyboard.press("Enter");ok(await O(),"Enter로 안 열림");await p.click('[data-st="close"]');ok(!await O(),"✕로 안 닫힘");
  await p.dblclick(B);await p.mouse.click(4,4);ok(!await O(),"바깥 누르기로 안 닫힘");await p.dblclick(B);await act("edit","PUS/KIX");await p.keyboard.press("Escape");ok(!await O()&&!await p.evaluate(()=>Object.keys(RS.drafts).length),"안 고쳤는데 물음");
  await p.dblclick(B);await act("edit","PUS/KIX");await p.click('[data-st="adel"][data-leg="out"]').catch(()=>{});await p.fill('[data-sa="out"]',"NGOX");await p.keyboard.press("Backspace");ok(await O()&&await p.inputValue('[data-sa="out"]')==="NGO","입력 중 백스페이스");await p.keyboard.press("Enter");await p.keyboard.press("Escape");ok(await O()&&/저장하지 않은 수정/.test(await p.textContent("#stdlg")),"닫기 확인 없음");
  await p.keyboard.press("Escape");await p.keyboard.press("Escape");await p.keyboard.press("Escape");ok(await O()&&await open.altsNow(p,"altns")==="NGO","ESC를 여러 번 누르면 수정이 사라짐");await p.keyboard.press("Escape");await p.click('[data-st="drop"]');ok(!await O()&&(await get("PUS/KIX")).altns.length===0&&!await p.evaluate(()=>Object.keys(RS.drafts).length),"저장하지 않고 닫기")}
 /* 바로 저장, 바뀐 것 없음 */
 await edit("PUS/KIX");await open.alts(p,"altns","NGO");ok(/^PUS\/KIX 저장했습니다/.test(await save()),"바로 저장");let k=await get("PUS/KIX");ok(k.altns.join()==="RJGG"&&k.night===true&&k.firs.join()==="RKRR,RJJJ","저장 값");ok((await baks()).length===1,"백업 한 번");
 await act("edit","PUS/KIX");await open.alts(p,"altnsIn","TAE");await save();k=await get("PUS/KIX");ok(k.altnsIn.join()==="RKTN"&&k.altns.join()==="RJGG","올 때 교체공항");await act("on","PUS/KIX");await w();await act("on","PUS/KIX");await w();ok((await get("PUS/KIX")).altnsIn.join()==="RKTN","켜고 끈 뒤 올 때 교체공항이 사라짐");n0=(await baks()).length;
 await act("edit","PUS/KIX");ok(/바뀐 내용이 없어/.test(await save())&&(await baks()).length===n0,"안 바뀌었는데 저장함");
 /* 다른 기기가 TPE를 고치고 CEB를 추가한 뒤 이 화면은 HAN만 저장: 묻지 않고 합침 */
 await edit("PUS/HAN");await other(`l.map(r=>r.name==="PUS/TPE"?Object.assign(r,{altns:["RCSS"]}):r).concat({name:"PUS/CEB",dep:"RKPK",arr:"RPVM",firs:["RKRR"],altns:["RPSP"]})`);
 await open.alts(p,"altns","HPH");ok(/저장했습니다/.test(await save()),"다른 노선 변경인데 막음");
 ok((await get("PUS/TPE")).altns.join()==="RCSS"&&(await get("PUS/CEB")).altns.join()==="RPSP"&&(await get("PUS/HAN")).altns.join()==="VVCI","합친 값");ok(await p.evaluate(()=>ROUTES.find(r=>r.name==="PUS/TPE").altns[0]==="RCSS"&&/PUS\/CEB/.test($("#st-list").textContent)),"합친 값이 화면에 안 보임");
 ok(JSON.parse((await baks()).pop().data.body).some(r=>r.name==="PUS/CEB"),"백업이 서버의 저장 직전 값이 아님");
 /* 같은 노선을 양쪽에서 고침: 한 번 묻고, 그 사이 또 바뀌면 다시 물음. 끈 상태는 서버 값을 지킴 */
 await edit("PUS/TPE");await open.alts(p,"altns","KHH");await other(`l.map(r=>r.name==="PUS/TPE"?Object.assign(r,{altns:["RCMQ"],off:true}):r)`);
 let m=await save();ok(/먼저 바뀌었습니다.*RMQ|먼저 바뀌었습니다.*RCMQ/.test(m)&&/한 번 더/.test(m)&&(await get("PUS/TPE")).altns.join()==="RCMQ","양쪽 수정 안내: "+m);ok(await open.altsNow(p,"altns")==="KHH","입력이 사라짐");
 await other(`l.map(r=>r.name==="PUS/TPE"?Object.assign(r,{altns:["RCNN"]}):r)`);m=await save();ok(/먼저 바뀌었습니다/.test(m)&&(await get("PUS/TPE")).altns.join()==="RCNN","또 바뀌었는데 저장함: "+m);
 ok(/저장했습니다/.test(await save())&&(await get("PUS/TPE")).altns.join()==="RCKH"&&(await get("PUS/TPE")).off===true,"양쪽 수정 저장");
 /* 켜고 끄기: 서버의 다른 변경을 지키고 백업은 만들지 않음 */
 let n=(await baks()).length;await other(`l.map(r=>r.name==="PUS/KIX"?Object.assign(r,{altns:[]}):r)`);await act("on","PUS/TPE");await w();ok((await get("PUS/TPE")).off===false&&(await get("PUS/KIX")).altns.length===0&&await sw("PUS/TPE")==="true"&&(await baks()).length===n,"켜기");
 await act("on","PUS/TPE");await w();ok((await get("PUS/TPE")).off===true&&await sw("PUS/TPE")==="false","끄기");
 /* 삭제: 한 번 더 눌러야 하고, 다른 기기에서 지운 노선은 되살아나지 않음 */
 await other(`l.filter(r=>r.name!=="PUS/CEB")`);await edit("PUS/HAN");await act("del","PUS/HAN");await w(80);ok(/한 번 더/.test(await p.textContent('[data-st="del"]'))&&/HAN/.test(await names()),"삭제 확인");await act("del","PUS/HAN");await w();ok(await names()==="PUS/KIX,PUS/TPE","삭제 결과 "+await names());
 /* 고치는 사이 다른 기기에서 삭제: 입력이 남고 한 번 묻고 다시 추가 */
 await edit("PUS/KIX");await open.alts(p,"altns","NGO");await other(`l.filter(r=>r.name!=="PUS/KIX")`);await p.evaluate(()=>{document.activeElement.blur();return supaLoad()});ok(await open.altsNow(p,"altns")==="NGO","삭제된 노선의 입력이 사라짐");m=await save();ok(/먼저 삭제/.test(m),"삭제 안내: "+m);ok(/저장했습니다/.test(await save())&&(await get("PUS/KIX")).altns.join()==="RJGG","다시 추가");
 /* 추가: 필요한 값, 모르는 코드, FIR, 같은 노선 */
 await act("add");ok(/도착 공항을 넣어/.test(await save()),"빈 노선이 저장됨");await f("arr","QQQ");ok(/모르는 공항 코드.*QQQ/.test(await save()),"모르는 코드");
 await f("arr","kix");ok(/이미 있습니다/.test(await save()),"같은 노선");await f("arr","CTS");await f("firs","RJJ");ok(/4레터.*RJJ/.test(await save()),"FIR 확인");await f("firs","RKRR RJJJ");await open.alts(p,"altns","ngo aoj hkd sdj hnd nrt kix");ok(/6개/.test(await save()),"교체공항 7개");await open.alts(p,"altns","AOJ");
 ok(/PUS\/CTS 저장/.test(await save())&&(await get("PUS/CTS")).arr==="RJCC"&&await names()==="PUS/CTS,PUS/KIX,PUS/TPE","추가 "+await names());ok(await p.textContent(".st-det h3")==="PUS/CTS 노선","추가한 노선이 열리지 않음");
 /* 최신값을 못 읽거나 저장에 실패하면 덮지 않고 입력을 남김 */
 const fail=op=>p.evaluate(op=>{window.__f=window.__f||sb.from;sb.from=t=>{const q=window.__f(t);if(t==="settings"){const r=q.run;q.run=function(){return this.op===op?{data:null,error:{message:"x"}}:r.call(this)}}return q}},op),unfail=()=>p.evaluate(()=>{sb.from=window.__f});
 for(const op of ["select","upsert"]){await edit("PUS/KIX");await fail(op);await open.alts(p,"altns","NGO FUK");m=await save();ok(/저장하지 못했습니다/.test(m)&&await open.altsNow(p,"altns")==="NGO FUK"&&(await get("PUS/KIX")).altns.length===1&&await p.evaluate(()=>ROUTES.find(r=>r.name==="PUS/KIX").altns.length===1&&!document.querySelector(".st-det").inert),op+" 실패 처리: "+m);
  await act("on","PUS/TPE");await w();ok(/저장하지 못했습니다/.test(await p.textContent("#st-msg"))&&(await get("PUS/TPE")).off===true&&await sw("PUS/TPE")==="false",op+" 켜기 실패");await unfail()}
 await edit("PUS/KIX");await open.alts(p,"altns","NGO FUK");await fail("upsert");await save();await unfail();ok(/저장했습니다/.test(await save()),"실패 뒤 다시 저장");
 /* 두 번 연달아 눌러도 한 번만 저장 */
 await p.evaluate(()=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));let k=0;d.entries=d.entries.filter(e=>e.data.owner!=="__routes__"||k++<5);localStorage.setItem("fake-supa-db",JSON.stringify(d))});/* 10개 제한에 걸리지 않게 줄임 */ n=(await baks()).length;await edit("PUS/TPE");await open.alts(p,"altns","TSA");await p.evaluate(()=>{const q=()=>document.querySelector('[data-st="save"]');q().click();q()&&q().click()});await w(300);ok((await baks()).length===n+1&&(await get("PUS/TPE")).altns.join()==="RCSS","연달아 누르기");
 /* 노선을 못 읽어 예시가 보이는 화면에서 켜고 꺼도 서버 노선이 남음 */
 const keep0=await names();await shut();await p.evaluate(()=>{ROUTES=DEFAULT_ROUTES;stDraw()});await p.click('#stbox [data-st="on"] >> nth=0');await w();ok(await names()===keep0&&await p.evaluate(()=>ROUTES.length===3),"예시 노선이 서버를 덮음 "+await names());
 /* 되돌리기: 달라지는 노선을 보여 주고, 그 사이 서버가 바뀌면 다시 물음 */
 await p.click('[data-st="bak"]');ok(/저장 직전 노선, 1\/\d+/.test(await p.textContent("#st-back"))&&/내용이 바뀌는 노선: PUS\/TPE/.test(await p.textContent("#st-back")),"되돌리기 미리보기 "+await p.textContent("#st-back"));
 await other(`l.map(r=>r.name==="PUS/CTS"?Object.assign(r,{altns:[]}):r)`);await p.click('[data-st="back"]');await w();ok(/먼저 바뀌었/.test(await p.textContent("#st-bm"))&&(await get("PUS/TPE")).altns.join()==="RCSS","바뀐 뒤 되돌림");await p.click('[data-st="back"]');await w();ok((await get("PUS/TPE")).altns.join()==="RCKH"&&(await get("PUS/CTS")).altns.join()==="RJSA","되돌리기 결과");
 /* 백업은 최근 10개만 */
 for(let i=0;i<11;i++){await edit("PUS/KIX");await open.alts(p,"altns",i%2?"NGO":"FUK");await save()}ok((await baks()).length===10,"백업 수 "+(await baks()).length);
 /* 메뉴를 옮기거나 동기화해도 입력이 남고, 취소하면 버림 */
 await edit("PUS/KIX");await f("firs","RKRR RCAA");await p.evaluate(()=>go("home"));await p.evaluate(()=>go("settings"));await p.evaluate(()=>supaLoad());await w(100);await sel("PUS/KIX");ok(await p.inputValue('[data-sf="firs"]')==="RKRR RCAA","메뉴 이동 뒤 입력이 사라짐");await act("cancel","PUS/KIX");ok(!await p.$(".st-det input"),"취소");
 /* 검색·지역, 폰 화면 */
 await shut();await p.fill("#st-q","삿포로");ok(await p.$$eval(".st-b",x=>x.length)===1&&await p.textContent(".st-b b")==="PUS/CTS"&&await p.evaluate(()=>document.activeElement.id==="st-q"),"공항 이름 검색");await p.fill("#st-q","zzz");ok(/조건에 맞는/.test(await p.textContent("#st-list")),"검색 결과 없음");await p.fill("#st-q","");await p.click('[data-st="reg"][data-v="CN"]');ok(await p.$$eval(".st-b b",x=>x.map(e=>e.textContent).join())==="PUS/TPE","지역");await p.click('[data-st="reg"][data-v=""]');
 await p.setViewportSize({width:390,height:800});await w();await p.evaluate(()=>document.querySelector('[data-st="sel"][data-id="PUS/KIX#1"]').dispatchEvent(new PointerEvent("click",{bubbles:true,detail:1,pointerType:"touch"})));ok(await p.evaluate(()=>{const r=document.querySelector("#stdlg[open]").getBoundingClientRect();return r.width===390&&r.height===800}),"폰은 한 번 눌러 화면 가득 열려야 함");await act("edit","PUS/KIX");ok(await p.evaluate(()=>document.documentElement.scrollWidth<=390),"폰 화면이 옆으로 넘침");await act("cancel","PUS/KIX");await p.click('[data-st="close"]');ok(!await p.$(".st-det"),"폰 닫기");
 /* 비상공항: 구간마다 따로, 추가·삭제·Enter, 적어 둔 코드 함께 저장, 잘못된 코드, 최대 개수, 다른 화면의 변경, 대시보드·검색에는 섞이지 않음 */
 await p.setViewportSize({width:1440,height:900});await shut();{const E=k=>p.$$eval(`[data-emg="${k}"] li b`,x=>x.map(e=>e.textContent).join()),M=k=>p.textContent(`[data-emg="${k}"] .st-am`),add=async(k,v)=>{await p.fill(`[data-se="${k}"]`,v);await p.click(`[data-st="eadd"][data-leg="${k}"]`)};
  await edit("PUS/KIX");await add("out","icn NRT");ok(await E("out")==="ICN,NRT"&&await E("in")==="","비상공항 추가 "+await E("out"));await add("out","ICN");ok(/이미 있는/.test(await M("out")),"중복 안내");await add("out","KIX");ok(/출발·도착/.test(await M("out")),"도착공항 안내");await add("out","QQQ");ok(/모르는 공항 코드.*QQQ/.test(await M("out")),"모르는 코드");
  ok(/모르는 공항 코드.*QQQ/.test(await save()),"모르는 코드 저장 막기");await p.fill('[data-se="out"]',"");await p.type('[data-se="in"]',"cju");await p.keyboard.press("Enter");ok(await E("in")==="CJU"&&await p.evaluate(()=>document.activeElement.dataset.se==="in"),"Enter로 추가");await p.fill('[data-se="in"]',"FUK");await save();
  let k=await get("PUS/KIX");ok(k.emgs.join()==="RKSI,RJAA"&&k.emgsIn.join()==="RKPC,RJFF","비상공항 저장 "+JSON.stringify([k.emgs,k.emgsIn]));ok(await E("in")==="CJU,FUK","저장 뒤 보기");
  ok(await p.evaluate(()=>{const r=ROUTES.find(r=>r.name==="PUS/KIX");return r.emgsIn.includes("RKPC")&&!r.codes.includes("RKPC")&&!altAll(r).includes("RKPC")}),"검색·교체공항에 섞임");
  await act("edit","PUS/KIX");await p.click('[data-st="edel"][data-leg="out"][data-emc="RJAA"]');await p.keyboard.press("Escape");ok(await p.$('[data-st="stay"]'),"저장 안 한 비상공항 확인");await p.click('[data-st="stay"]');await save();ok((await get("PUS/KIX")).emgs.join()==="RKSI","비상공항 삭제");
  await sw("PUS/KIX");await act("on","PUS/KIX");await w();ok((await get("PUS/KIX")).emgsIn.join()==="RKPC,RJFF","켜고 끄기에 비상공항이 사라짐");await act("on","PUS/KIX");await w();
  await edit("PUS/KIX");await add("in","CJJ");await other(`l.map(r=>r.name==="PUS/KIX"?Object.assign(r,{emgsIn:["RKSS"]}):r)`);ok(/먼저 바뀌었습니다.*비상공항 ICN \/ GMP/.test(await save()),"다른 화면의 비상공항 변경");await act("cancel","PUS/KIX");await p.evaluate(()=>supaLoad());
  await edit("PUS/KIX");await add("out","CJU CJJ GMP USN FUK NRT HND NGO CTS TPE HKG MFM");ok(/12개까지/.test(await M("out")),"최대 개수");await act("cancel","PUS/KIX");
  ok((await baks()).some(e=>/emgsIn/.test(e.data.body)),"백업에 비상공항 없음")}
 ok(!errs.length,"오류 "+errs);await b.close();console.log("노선 저장 점검 실패",bad);process.exit(bad?1:0)})().catch(e=>{console.log(e);process.exit(1)});
