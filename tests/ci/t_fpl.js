/* 노선별 기본 항로: 읽기·저장·노선 저장과 분리·충돌·비우기·실패·로그아웃. 항로는 가짜 값(실제 항로를 이 파일에 넣지 말 것) */
const open=require('./live.js');
const T="2026-01-01T00:00:00Z",seed={entries:[{id:"n1",type:"notice",created_at:T,updated_at:T,data:{title:"공지",apts:["RKPK"],date:"2026-01-01"}}],comments:[],settings:[{owner:"u-test",routes:[{name:"PUS/KIX",dep:"RKPK",arr:"RJBB",firs:["RKRR","RJJJ"],altns:[]},{name:"PUS/TPE",dep:"RKPK",arr:"RCTP",firs:["RKRR"],altns:[],off:true}]}]};
let bad=0;const ok=(c,m)=>{if(!c){bad++;console.log(" ✗",m)}};
(async()=>{const {b,p,errs}=await open({seed});const K="RKPK-RJBB",w=(t=200)=>p.waitForTimeout(t);
 const shut=async()=>{for(let i=0;i<2&&await p.$("#stdlg[open]");i++){await p.keyboard.press("Escape");const q=await p.$('[data-st="drop"]');if(q)await q.click()}};
 const act=async(a,n)=>{if(["on","add","reg"].includes(a))await shut();await p.click(`#stbox [data-st="${a}"]`+(n?`[data-id="${n}#1"]`:""))},sel=async n=>{await shut();await p.dblclick(`#stbox [data-st="sel"][data-id="${n}#1"]`)},edit=async n=>{await sel(n);if(await p.$('#stbox [data-st="edit"]'))await act("edit",n)};
 const F=(d,i,k)=>`.st-det [data-dir="${d}"][data-i="${i}"][data-p="${k}"]`,AF=(c,k,l="out")=>`.st-det [data-leg="${l}"][data-alt="${c}"][data-p="${k}"]`;
 const save=async()=>{await act("save");await w();return p.evaluate(()=>{const d=document.querySelector("#st-dm");return d&&d.textContent||document.querySelector("#st-msg").textContent})};
 const db=()=>p.evaluate(()=>JSON.parse(localStorage.getItem("fake-supa-db"))),fpl=async()=>(await db()).entries.filter(e=>e.data.owner==="__fpl__"),frow=async k=>(await fpl()).filter(e=>e.data.no===k),body=async k=>JSON.parse((await frow(k))[0].data.body);
 const other=(k,o)=>p.evaluate(([k,o])=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));const r=d.entries.find(e=>e.data.no===k);r.data.body=JSON.stringify(o);r.updated_at=new Date().toISOString();localStorage.setItem("fake-supa-db",JSON.stringify(d))},[k,o]);
 await p.evaluate(()=>go("settings"));await w();await p.click('[data-st="tab"][data-v="p"]');ok(/PUS\/KIX미입력: 기본 항로/.test(await p.textContent("#st-list")),"빠진 항로 표시");
 /* J01 꼴 이름과 # 비고 */
 ok(await p.evaluate(()=>JSON.stringify(fplParse("J01 AAAAA Y1\n BBBBB\n# NDB PUSKIXJ01\nJ02 CCCCC\n# NDB 미등재\n# 우회\nJ01R: DDDDD")))===JSON.stringify([{name:"J01",rt:"AAAAA Y1 BBBBB",note:"NDB PUSKIXJ01"},{name:"J02",rt:"CCCCC",note:"NDB 미등재 · 우회"},{name:"J01R",rt:"DDDDD"}]),"J01 꼴 항로 읽기");
 /* 여러 줄을 한 칸에 붙여 넣으면 항로마다 나뉨. 비고 칸, 항로명 중복 */
 await edit("PUS/KIX");const r0=JSON.stringify((await db()).settings);
 await act("dadd");await p.fill(F("out",0,"p"),"pusKIX1 AAAAA  A1 BBBBB\n B2 CCCCC\n\nPUSKIX2: DDDDD DCT EEEEE");await p.click('[data-st="dadd"][data-dir="in"]');await p.fill(F("in",0,"n"),"j01");await p.fill(F("in",0,"p"),"J01 EEEEE DDDDD");await p.fill(F("in",0,"m"),"NDB 미등재");
 /* 저장 전 메뉴를 옮기거나 동기화해도 입력이 남음 */
 await p.evaluate(()=>go("home"));await w(100);await p.evaluate(()=>go("settings"));await p.evaluate(()=>supaLoad());await w(150);ok(/수정 중/.test(await p.textContent("#st-list"))&&!await p.$("#stdlg[open]"),"수정 중 표시");await p.dblclick('[data-st="sel"][data-id="PUS/KIX#1"]');ok(await p.inputValue(F("in",0,"p"))==="J01 EEEEE DDDDD","메뉴 이동 뒤 입력이 사라짐");
 ok(/저장했습니다.*1~2분/.test(await save()),"저장");ok((await fpl()).length===1,"행 수");ok(JSON.stringify(await body(K))===JSON.stringify({out:"PUSKIX1 AAAAA A1 BBBBB B2 CCCCC\nPUSKIX2 DDDDD DCT EEEEE",in:"J01 EEEEE DDDDD\n# NDB 미등재"}),"저장 원문 "+JSON.stringify(await body(K)));
 const l=await p.evaluate(()=>fplList("PUS","KIX"));ok(JSON.stringify(l)===JSON.stringify({out:[{name:"PUSKIX1",rt:"AAAAA A1 BBBBB B2 CCCCC"},{name:"PUSKIX2",rt:"DDDDD DCT EEEEE"}],in:[{name:"J01",rt:"EEEEE DDDDD",note:"NDB 미등재"}]}),"fplList "+JSON.stringify(l));
 ok(await p.evaluate(()=>ENTRIES.length===1&&entries("notice").length===1),"항로가 일반 항목에 섞임");ok(JSON.stringify((await db()).settings)===r0,"항로 저장이 노선을 바꿈");ok(!/PUS\/KIX미입력/.test(await p.textContent("#st-list"))&&/EEEEE DDDDD/.test(await p.textContent(".st-det")),"저장 뒤 보기");
 /* 노선 정보만 고치면 항로는 그대로 */
 const f0=JSON.stringify(await fpl());await edit("PUS/KIX");await open.tab(p,"r");await p.fill('[data-sf="firs"]',"RKRR RJJJ RCAA");await save();await open.tab(p,"p");ok(JSON.stringify(await fpl())===f0&&JSON.stringify((await db()).settings)!==r0,"노선만 저장");
 /* 고치지 않은 항로는 원문(줄바꿈 포함)을 다시 쓰지 않음 */
 await other(K,{out:"J01 AAAAA\n  BBBBB\nJ02 CCCCC",in:"J01 EEEEE"});await p.evaluate(()=>supaLoad());await edit("PUS/KIX");await p.fill(F("in",0,"p"),"FFFFF");await save();ok((await body(K)).out==="J01 AAAAA\n  BBBBB\nJ02 CCCCC"&&(await body(K)).in==="J01 FFFFF","안 고친 방향이 바뀜 "+JSON.stringify(await body(K)));
 /* 기본으로·삭제 */
 await edit("PUS/KIX");await p.click('[data-st="dtop"][data-dir="out"][data-i="1"]');ok(await p.inputValue(F("out",0,"n"))==="J02","기본으로");await p.click('[data-st="ddel"][data-dir="out"][data-i="1"]');await save();ok((await body(K)).out==="J02 CCCCC","항로 삭제");
 /* 입력 확인 */
 await edit("PUS/KIX");await p.fill(F("out",0,"n"),"");ok(/항로명을 넣어/.test(await save()),"항로명 없음");await p.fill(F("out",0,"n"),"FOO");ok(/J01, J01R처럼/.test(await save()),"이상한 항로명");await p.fill(F("out",0,"n"),"J02");await p.fill(F("out",0,"p"),"");ok(/경로가 비어/.test(await save()),"빈 경로");ok((await body(K)).out==="J02 CCCCC","확인 전에 저장됨");
 /* 다른 화면이 먼저 바꾼 경우: 한 번은 막고, 두 번째에 저장. 다른 방향은 서버 값을 지킴 */
 await p.fill(F("out",0,"p"),"GGGGG");await other(K,{out:"J05 HHHHH",in:"J01 IIIII"});let m=await save();ok(/다른 화면에서 PUS\/KIX.*J05 HHHHH/.test(m)&&!/KIX\/PUS/.test(m)&&(await body(K)).out==="J05 HHHHH","충돌: "+m);
 ok(/저장했습니다/.test(await save())&&JSON.stringify(await body(K))===JSON.stringify({out:"J02 GGGGG",in:"J01 IIIII"}),"두 번째 누름 "+JSON.stringify(await body(K)));
 /* 비우기는 한 번 더 확인 */
 await edit("PUS/KIX");await p.click('[data-st="ddel"][data-dir="in"]');ok(/KIX\/PUS 항로가 지워집니다/.test(await save())&&(await body(K)).in==="J01 IIIII","비우기 확인 없음");
 /* 저장 실패: 입력 유지 */
 await p.evaluate(()=>{window.__f=sb.from;sb.from=t=>{const q=window.__f(t);q.run=()=>({data:null,error:{message:"x"}});return q}});await p.fill(F("out",0,"p"),"KKKKK");ok(/저장하지 못했습니다/.test(await save())&&await p.inputValue(F("out",0,"p"))==="KKKKK","저장 실패 처리");
 await p.evaluate(()=>{sb.from=window.__f});ok(/지워집니다/.test(await save())&&/저장했습니다/.test(await save())&&JSON.stringify(await body(K))===JSON.stringify({out:"J02 KKKKK",in:""}),"실패 뒤 다시 저장");
 /* 노선 저장만 실패해도 다시 누르면 둘 다 저장 */
 await edit("PUS/TPE");await act("dadd");await p.fill(F("out",0,"p"),"J01 LLLLL");await open.alts(p,"altns","KHH");await p.evaluate(()=>{sb.from=t=>{const q=window.__f(t);if(t==="settings"){const r=q.run;q.run=function(){return this.op==="upsert"?{data:null,error:{message:"x"}}:r.call(this)}}return q}});ok(/저장하지 못했습니다/.test(await save())&&await p.inputValue(F("out",0,"p"))==="J01 LLLLL","일부 실패");await p.evaluate(()=>{sb.from=window.__f});ok(/저장했습니다/.test(await save())&&(await frow("RKPK-RCTP")).length===1&&(await db()).settings[0].routes.find(r=>r.name==="PUS/TPE").altns.join()==="RCKH","일부 실패 뒤 저장");
 /* 구간을 바꾸면 그 구간의 저장 항로를 불러오고 이전 구간 항로는 남음 */
 await edit("PUS/TPE");await open.tab(p,"r");await p.fill('[data-sf="arr"]',"KIX");await open.tab(p,"p");ok(await p.inputValue(F("out",0,"p"))==="KKKKK"&&/구간이 바뀌었습니다/.test(await p.textContent("#st-dm")),"구간 변경");await open.tab(p,"r");await p.fill('[data-sf="arr"]',"FUK");await open.tab(p,"p");ok(!await p.$(F("out",0,"p")),"빈 구간");await save();ok((await frow("RKPK-RCTP")).length===1&&!(await frow("RKPK-RJFF")).length&&/PUS\/TPE.*노선 목록에 없음/.test(await p.textContent("#st-list")),"이전 구간 항로");
 await shut();await p.dblclick('[data-st="sel"][data-id="orp:RKPK-RCTP"]');ok(/J01LLLLL/.test((await p.textContent(".st-det")).replace(/\s/g,"")),"목록에 없는 구간 보기");
 /* 대시보드 공항 이름 아래: 기본 항로(맨 앞)가 J01이 아닌 방향만. 노선이 여럿이고 서로 다르면 출발공항을 붙임. 꺼진 노선은 뺌 */
 const def=(rows,routes)=>p.evaluate(([rows,routes])=>{const F=FPL,R=ROUTES;FPL=rows;ROUTES=routes;const o=fplDef("VVCR");FPL=F;ROUTES=R;return o.join("|")},[rows,routes]);
 const rt=(dep,off)=>({name:dep,dep,arr:"VVCR",off}),row=(dep,out,inn)=>({k:dep+"-VVCR",out,in:inn});
 const A=row("RKPK","J01 AAAAA\nJ09X BBBBB","J09Y CCCCC\n# 비고\nJ02 DDDDD"),B=row("RKSI","J01 AAAAA","J01 BBBBB");
 ok(await def([A],[rt("RKPK")])==="올 때 J09Y","기본 항로 표시");ok(await def([A,B],[rt("RKPK"),rt("RKSI")])==="올 때 J09Y (PUS)","출발공항 붙임");
 ok(await def([A,B],[rt("RKPK"),rt("RKSI",true)])==="올 때 J09Y","꺼진 노선이 섞임");ok(await def([A,B],[rt("RKPK",true),rt("RKSI")])==="","J01인데 표시됨");
 ok(await def([row("RKPK","J09X A","J09Y B"),row("RKSI","J09X A","J09Y B")],[rt("RKPK"),rt("RKSI")])==="갈 때 J09X|올 때 J09Y","두 방향");ok(await def(null,[rt("RKPK")])==="","항로를 못 읽었을 때");
 await p.evaluate(()=>{FPL=[{k:"RKPK-VVCR",out:"J01 AAAAA",in:"J09Y ZZZZZ"}];ROUTES=ROUTES.concat({name:"PUS/CXR",dep:"RKPK",arr:"VVCR",firs:[],codes:["RKPK","VVCR"],altns:[]});ENTRIES.push({id:"cx",type:"notice",title:"시험",apts:["VVCR"],date:"2026-01-01"});go("home")});await p.waitForTimeout(150);
 const cx=await p.$$eval(".wrow .rn",x=>x.map(e=>[e.textContent,[...e.querySelectorAll(".rdef")].map(s=>s.textContent).join("|")]).filter(e=>/VVCR/.test(e[0])));
 ok(cx.length===1&&cx[0][1]==="올 때 J09Y","대시보드 표시 "+JSON.stringify(cx));ok(!(await p.textContent("#body")).includes("ZZZZZ"),"대시보드에 경로가 나옴");
 await p.evaluate(()=>supaLoad());await p.waitForTimeout(200);await p.evaluate(()=>go("settings"));await p.waitForTimeout(100);
 /* 교체공항 항로: 노선의 교체공항만큼 칸, 같은 도착 노선과 공유, 다른 화면과 합치기, 충돌, 비우기, 기본 항로와 분리 */
 {const X="ALT-RJBB",main=async()=>JSON.stringify((await fpl()).filter(e=>!e.data.no.startsWith("ALT-"))),m0=await main();
 await p.evaluate(()=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));d.settings[0].routes=[{name:"PUS/KIX",dep:"RKPK",arr:"RJBB",firs:["RKRR"],altns:["RJOT","RJGG"]},{name:"ICN/KIX",dep:"RKSI",arr:"RJBB",firs:["RKRR"],altns:["RJGG","RJFF"]}];localStorage.setItem("fake-supa-db",JSON.stringify(d));return supaLoad()});await w();
 ok(/PUS\/KIX미입력: 기본 항로 KIX\/PUS, 교체공항 KIX\/TAK·NGO/.test(await p.textContent("#st-list")),"빠진 교체공항 표시");await edit("PUS/KIX");ok(await p.$$eval('.st-det textarea[data-alt]',x=>x.map(t=>t.dataset.alt).join())==="RJOT,RJGG","교체공항 칸");ok(/ICN\/KIX에도 반영/.test(await p.textContent(".st-al[data-leg=out]")),"공유 안내");
 await open.alts(p,"altns","TAK NGO UKB");ok(await p.$(AF("RJBE","p")),"교체공항을 넣어도 칸이 안 생김");await open.alts(p,"altns","TAK NGO");
 await p.fill(AF("RJOT","n"),"A01");await p.fill(AF("RJOT","p"),"AAAAA A1\n BBBBB");await p.fill(AF("RJOT","m"),"91NM");ok(/저장했습니다/.test(await save())&&(await frow(X)).length===1&&(await body(X)).alt.RJOT==="A01 AAAAA A1 BBBBB\n# 91NM","교체 저장");
 ok(await p.evaluate(()=>JSON.stringify(altList("KIX")))===JSON.stringify({RJOT:{name:"A01",rt:"AAAAA A1 BBBBB",note:"91NM"}}),"altList");
 await edit("PUS/KIX");await p.fill(AF("RJGG","p"),"A01 CCCCC");await other(X,{alt:{RJOT:"A01 ZZZZZ"}});ok(/저장했습니다/.test(await save())&&JSON.stringify(await body(X))===JSON.stringify({alt:{RJOT:"A01 ZZZZZ",RJGG:"A01 CCCCC"}}),"다른 구간을 덮음");
 await sel("ICN/KIX");ok(/NGO\s*CCCCC\s*A01/.test(await p.textContent(".st-al[data-leg=out]")),"같은 도착 노선에 안 보임");
 await edit("PUS/KIX");await p.fill(AF("RJGG","p"),"DDDDD");await other(X,{alt:{RJOT:"A01 ZZZZZ",RJGG:"A01 EEEEE"}});let m=await save();ok(/다른 화면에서 KIX → NGO.*EEEEE/.test(m)&&(await body(X)).alt.RJGG==="A01 EEEEE","교체 충돌 "+m);ok(/저장했습니다/.test(await save())&&(await body(X)).alt.RJGG==="A01 DDDDD","교체 충돌 두 번째");
 await edit("PUS/KIX");await p.fill(AF("RJOT","n"),"");await p.fill(AF("RJOT","p"),"");ok(/TAK 항로가 지워집니다/.test(await save())&&(await body(X)).alt.RJOT,"교체 비우기 확인");ok(/저장했습니다/.test(await save())&&!(await body(X)).alt.RJOT,"교체 비우기");
 /* 올 때 교체공항: 따로 저장, 돌아와 내리는 공항의 항로를 같은 공항에 내리는 노선이 함께 씀 */
 await sel("PUS/KIX");ok(/교체공항이 없습니다/.test(await p.textContent('.st-al[data-leg="in"]')),"올 때 미입력 표시");
 await edit("PUS/KIX");await open.tab(p,"r");await p.type('[data-sa="in"]',"tae");await p.keyboard.press("Enter");ok(await p.evaluate(()=>document.activeElement.dataset.sa==="in"&&!document.activeElement.value),"추가 뒤 초점");await p.type('[data-sa="in"]',"GMP");await p.click('[data-st="aadd"][data-leg="in"]');ok(await open.altsNow(p,"altnsIn")==="TAE GMP"&&(await open.tab(p,"p"),1)&&await p.$$eval('.st-det textarea[data-leg="in"]',x=>x.map(t=>t.dataset.alt).join())==="RKTN,RKSS","올 때 교체공항 칸");
 await p.fill(AF("RKSS","p","in"),"A02 PPPPP");await p.fill(AF("RJOT","p"),"A01 QQQQQ");ok(/저장했습니다/.test(await save()),"올 때 저장");
 {const r=(await db()).settings[0].routes.find(r=>r.name==="PUS/KIX");ok(r.altns.join()==="RJOT,RJGG"&&r.altnsIn.join()==="RKTN,RKSS","올 때 저장 값 "+JSON.stringify(r))}
 ok((await body("ALT-RKPK")).alt.RKSS==="A02 PPPPP"&&!(await body("ALT-RKPK")).alt.RJOT&&(await body(X)).alt.RJOT==="A01 QQQQQ"&&await p.evaluate(()=>altList("PUS").RKSS.rt==="PPPPP"),"올 때 교체공항 항로 저장");
 ok(await p.$$eval("#stdlg .st-band",x=>x.map(e=>e.firstChild.textContent).join())==="PUS/KIX,교체공항 항로,KIX/PUS,교체공항 항로"&&!/갈 때|올 때/.test(await p.textContent("#stbox")),"구간 제목");ok(/PUS\/KIX미입력: 기본 항로 KIX\/PUS, 교체공항 PUS\/TAE/.test(await p.textContent("#st-list"))&&/GMP\s*PPPPP/.test(await p.textContent('.st-al[data-leg="in"]')),"올 때 보기 "+await p.textContent("#st-list"));
 /* 교체공항 추가 칸: 이미 있음, 내리는 공항, 모르는 코드, 삭제, 추가를 누르지 않고 저장 */
 {const M=()=>p.textContent('.st-am[data-leg="in"]'),add=async v=>{await p.fill('[data-sa="in"]',v);await p.click('[data-st="aadd"][data-leg="in"]')},now=()=>open.altsNow(p,"altnsIn");await edit("PUS/KIX");await open.tab(p,"r");
 await add("GMP");ok(/이미 있는/.test(await M())&&await now()==="TAE GMP","이미 있는 교체공항");await add("PUS");ok(/내리는 공항/.test(await M())&&await now()==="TAE GMP","내리는 공항 추가");await add("ICN QQQ");ok(/모르는 공항 코드.*QQQ/.test(await M())&&await now()==="TAE GMP"&&await p.inputValue('[data-sa="in"]')==="ICN QQQ","모르는 코드 추가");await add("");ok(/적어 주세요/.test(await M()),"빈 칸 추가");
 await p.click('[data-st="adel"][data-leg="in"][data-alt="RKTN"]');ok(await now()==="GMP","교체공항 삭제");await p.fill('[data-sa="in"]',"ICN");await p.keyboard.press("Escape");ok(await p.$('[data-st="stay"]'),"적어 둔 코드가 있는데 닫힘");await p.click('[data-st="stay"]');ok(/저장했습니다/.test(await save())&&(await db()).settings[0].routes.find(r=>r.name==="PUS/KIX").altnsIn.join()==="RKSS,RKSI","추가를 누르지 않고 저장");await open.tab(p,"p");
 await edit("PUS/KIX");await open.alts(p,"altnsIn","TAE GMP");await save()}
 await edit("PUS/KIX");await open.alts(p,"altnsIn","QQQ");ok(/모르는 공항 코드.*QQQ/.test(await save()),"올 때 모르는 코드");await act("cancel","PUS/KIX");
 ok(await p.evaluate(()=>{const a=autoAirports();return a.RKTN[0].box==="RKPK"&&a.RKTN[0].via==="RKTN"&&a.RJOT[0].box==="RJBB"}),"대시보드의 올 때 교체공항 칸");
 ok(await main()===m0,"교체 저장이 기본 항로를 바꿈");ok(!/ALT-/.test(await p.textContent("#stbox")),"내부 이름이 보임");
 await p.evaluate(()=>{ROUTES=ROUTES.map(r=>Object.assign({},r,{altns:[]}));stDraw()});ok(/NGO\s*DDDDD.*노선 설정에 없음/.test(await p.textContent(".st-al[data-leg=out]")),"빠진 교체공항 항로가 안 보임")}
 /* 노선이 목록에서 빠져도 항로는 남음 */
 await p.evaluate(()=>{ROUTES=ROUTES.filter(r=>r.arr!=="RJBB");stDraw()});ok(/PUS\/KIX\s*노선 목록에 없음/.test(await p.textContent("#st-list"))&&/KIX 교체공항\s*노선 목록에 없음/.test(await p.textContent("#st-list")),"빠진 노선의 항로가 안 보임");
 await p.evaluate(()=>supaLogout("local"));ok(await p.evaluate(()=>FPL===null&&!Object.keys(RS.drafts).length&&!/KKKKK|DDDDD/.test(document.body.innerHTML.replace(/<script[\s\S]*?<\/script>/g,""))),"로그아웃 뒤 항로가 남음");
 ok(!errs.length,"오류 "+errs);await b.close();console.log("기본 항로 점검 실패",bad);process.exit(bad?1:0)})().catch(e=>{console.log(e);process.exit(1)});
