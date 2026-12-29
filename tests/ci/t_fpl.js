/* 노선별 기본 항로: 읽기·저장·노선 저장과 분리·충돌·비우기·실패·로그아웃. 항로는 가짜 값(실제 항로를 이 파일에 넣지 말 것) */
const open=require('./live.js');
const T="2026-01-01T00:00:00Z",seed={entries:[{id:"n1",type:"notice",created_at:T,updated_at:T,data:{title:"공지",apts:["RKPK"],date:"2026-01-01"}}],comments:[],settings:[{owner:"u-test",routes:[{name:"PUS/KIX",dep:"RKPK",arr:"RJBB",firs:["RKRR","RJJJ"],altns:[]},{name:"PUS/TPE",dep:"RKPK",arr:"RCTP",firs:["RKRR"],altns:[],off:true}]}]};
let bad=0;const ok=(c,m)=>{if(!c){bad++;console.log(" ✗",m)}};
(async()=>{const {b,p,errs}=await open({seed});const K="RKPK-RJBB";
 const box=k=>`details[data-fplk="${k}"]`,ta=(d,k=K)=>`${box(k)} textarea[data-dir="${d}"]`;
 const save=async(k=K)=>{await p.click(`${box(k)} [data-fplsave]`);await p.waitForTimeout(150);return p.textContent(`${box(k)} [data-fplm]`)};
 const db=()=>p.evaluate(()=>JSON.parse(localStorage.getItem("fake-supa-db")));
 const fpl=async()=>(await db()).entries.filter(e=>e.data.owner==="__fpl__");
 const other=(o)=>p.evaluate(o=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));const r=d.entries.find(e=>e.data.owner==="__fpl__");r.data.body=JSON.stringify(o);r.updated_at=new Date().toISOString();localStorage.setItem("fake-supa-db",JSON.stringify(d))},o);
 await p.evaluate(()=>go("settings"));await p.waitForTimeout(200);
 ok(await p.$$eval("details.fpl",x=>x.length)===2,"노선 수");await p.click(box(K)+" summary");
 await p.fill(ta("out"),"pusKIX1 AAAAA  A1 BBBBB\n B2 CCCCC\n\nPUSKIX2: DDDDD DCT EEEEE");
 ok(/항로 2개로 읽음: PUSKIX1, PUSKIX2$/.test(await p.textContent(box(K)+' [data-fplh="out"]')),"읽기 안내");
 await p.fill(ta("in"),"PUSKIX3 AAAAA");ok(/KIXPUS로 시작하지 않는/.test(await p.textContent(box(K)+' [data-fplh="in"]')),"방향 안내");
 await p.fill(ta("in"),"KIXPUS1 EEEEE DDDDD");
 /* J01 꼴 이름과 # 비고 */
 ok(await p.evaluate(()=>JSON.stringify(fplParse("J01 AAAAA Y1\n BBBBB\n# NDB PUSKIXJ01\nJ02 CCCCC\n# NDB 미등재\n# 우회\nJ01R: DDDDD")))===JSON.stringify([{name:"J01",rt:"AAAAA Y1 BBBBB",note:"NDB PUSKIXJ01"},{name:"J02",rt:"CCCCC",note:"NDB 미등재 · 우회"},{name:"J01R",rt:"DDDDD"}]),"J01 꼴 항로 읽기");
 ok(await p.evaluate(()=>fplHint("RKPK-RJBB","in","J01 AAAAA\nJ02 BBBBB\n# NDB 미등재"))==="항로 2개로 읽음: J01, J02(NDB 미등재)","J01 꼴 읽기 안내");
 /* 저장 전 메뉴를 옮기거나 동기화해도 입력이 남음 */
 await p.evaluate(()=>go("home"));await p.waitForTimeout(100);await p.evaluate(()=>go("settings"));await p.evaluate(()=>supaLoad());await p.waitForTimeout(150);
 ok((await p.inputValue(ta("in")))==="KIXPUS1 EEEEE DDDDD","메뉴 이동 뒤 입력이 사라짐");
 ok((await save()).startsWith("저장했습니다."),"저장");ok((await fpl()).length===1,"행 수");
 const l=await p.evaluate(()=>fplList("PUS","KIX"));ok(JSON.stringify(l)===JSON.stringify({out:[{name:"PUSKIX1",rt:"AAAAA A1 BBBBB B2 CCCCC"},{name:"PUSKIX2",rt:"DDDDD DCT EEEEE"}],in:[{name:"KIXPUS1",rt:"EEEEE DDDDD"}]}),"fplList "+JSON.stringify(l));
 ok(await p.evaluate(()=>ENTRIES.length===1&&entries("notice").length===1),"항로가 일반 항목에 섞임");
 /* 노선 저장과 분리: 노선 저장은 항로를 안 건드리고, 항로 저장은 노선을 안 건드림 */
 const r0=JSON.stringify((await db()).settings),f0=JSON.stringify(await fpl());
 await p.click('[data-fplk="RKPK-RCTP"] summary');await p.fill(ta("out","RKPK-RCTP"),"PUSTPE1 FFFFF");
 await p.fill("#rtbl .r-firs >> nth=0","RKRR RJJJ RCAA");await p.click("#rsave");await p.waitForTimeout(200);
 ok(JSON.stringify(await fpl())===f0,"노선 저장이 항로를 바꿈");ok(JSON.stringify((await db()).settings)!==r0,"노선 저장 안 됨");
 ok(await p.inputValue(ta("out","RKPK-RCTP"))==="PUSTPE1 FFFFF","노선 저장 뒤 항로 입력이 사라짐");
 const r1=JSON.stringify((await db()).settings);ok((await save("RKPK-RCTP")).startsWith("저장했습니다."),"두 번째 노선 저장");ok(JSON.stringify((await db()).settings)===r1,"항로 저장이 노선을 바꿈");
 /* 다른 화면이 먼저 바꾼 경우: 한 번은 막고, 두 번째에 저장 */
 await p.fill(ta("out"),"PUSKIX9 GGGGG");await other({out:"PUSKIX5 HHHHH",in:"KIXPUS1 EEEEE DDDDD"});
 ok(/다른 화면에서.*PUSKIX5 HHHHH/.test(await save()),"충돌을 알리지 않음");ok(/PUSKIX5/.test((await fpl())[0].data.body),"충돌인데 덮어씀");
 ok((await save()).startsWith("저장했습니다.")&&/PUSKIX9/.test((await fpl())[0].data.body),"두 번째 누름에 저장 안 됨");
 /* 비우기는 한 번 더 확인 */
 await p.fill(ta("in"),"");ok(/올 때 항로가 지워집니다/.test(await save()),"비우기 확인 없음");ok(/KIXPUS1/.test((await fpl())[0].data.body),"확인 전에 지워짐");
 /* 저장 실패: 입력 유지 */
 await p.evaluate(()=>{window.__f=sb.from;sb.from=t=>{const q=window.__f(t);q.run=()=>({data:null,error:{message:"x"}});return q}});
 ok(/저장하지 못했습니다/.test(await save())&&await p.inputValue(ta("out"))==="PUSKIX9 GGGGG","저장 실패 처리");
 await p.evaluate(()=>{sb.from=window.__f});ok((await save()).startsWith("저장했습니다."),"실패 뒤 다시 저장");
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
 /* 교체공항 항로: 노선에 설정된 교체공항만큼 칸, 저장, 다른 화면과 합치기, 충돌, 비우기, 기본 항로와 분리 */
 {const A="ALT-RJBB",at=c=>`${box(A)} textarea[data-alt="${c}"]`,sv=async()=>{await p.click(`${box(A)} [data-altsave]`);await p.waitForTimeout(150);return p.textContent(`${box(A)} [data-fplm]`)};
 const row=async()=>(await db()).entries.filter(e=>e.data.no===A),oth=alt=>p.evaluate(([A,alt])=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));const r=d.entries.find(e=>e.data.no===A);r.data.body=JSON.stringify({alt});localStorage.setItem("fake-supa-db",JSON.stringify(d))},[A,alt]);
 await p.evaluate(()=>{ROUTES=ROUTES.map(r=>r.arr==="RJBB"?Object.assign({},r,{altns:["RJOT","RJGG"]}):r).concat({name:"ICN/KIX",dep:"RKSI",arr:"RJBB",firs:[],altns:["RJGG","RJFF"]});renderFpl(true)});
 const main=JSON.stringify((await fpl()).filter(e=>!e.data.no.startsWith("ALT-")));
 await p.click(box(A)+" summary");ok((await p.$$eval(box(A)+" textarea",x=>x.map(t=>t.dataset.alt).join()))==="RJOT,RJGG,RJFF","교체공항 칸");ok(/0 \/ 3 구간/.test(await p.textContent("#fplbox")),"교체 입력 수");
 await p.fill(at("RJOT"),"A01 AAAAA A1\n BBBBB\n# 91NM");ok((await sv())==="저장했습니다."&&(await row()).length===1,"교체 저장");
 ok(await p.evaluate(()=>JSON.stringify(altList("KIX")))===JSON.stringify({RJOT:{name:"A01",rt:"AAAAA A1 BBBBB",note:"91NM"}}),"altList");
 await p.fill(at("RJGG"),"A01 CCCCC");await oth({RJOT:"A01 ZZZZZ"});ok((await sv())==="저장했습니다."&&(await row())[0].data.body===JSON.stringify({alt:{RJOT:"A01 ZZZZZ",RJGG:"A01 CCCCC"}}),"다른 구간을 덮음");
 await p.fill(at("RJGG"),"A01 DDDDD");await oth({RJOT:"A01 ZZZZZ",RJGG:"A01 EEEEE"});ok(/먼저 바뀌어.*EEEEE/.test(await sv())&&/EEEEE/.test((await row())[0].data.body),"교체 충돌");ok((await sv())==="저장했습니다."&&/DDDDD/.test((await row())[0].data.body),"교체 충돌 두 번째");
 await p.fill(at("RJOT"),"");ok(/지워집니다/.test(await sv())&&/ZZZZZ/.test((await row())[0].data.body),"교체 비우기 확인");ok((await sv())==="저장했습니다."&&!/RJOT/.test((await row())[0].data.body),"교체 비우기");
 ok(JSON.stringify((await fpl()).filter(e=>!e.data.no.startsWith("ALT-")))===main,"교체 저장이 기본 항로를 바꿈");ok(!/ALT-/.test(await p.textContent("#fplbox")),"내부 이름이 보임");
 await p.evaluate(()=>{ROUTES=ROUTES.map(r=>Object.assign({},r,{altns:[]}));renderFpl(true)});ok(/KIX → NGO 노선 설정에 없음/.test(await p.textContent(box(A))),"빠진 교체공항 항로가 안 보임")}
 /* 노선이 목록에서 빠져도 항로는 남음 */
 await p.evaluate(()=>{ROUTES=ROUTES.filter(r=>r.arr!=="RJBB");renderSettings()});ok(/노선 목록에 없음/.test(await p.textContent(box(K))),"빠진 노선의 항로가 안 보임");
 await p.evaluate(()=>supaLogout("local"));ok(await p.evaluate(()=>FPL===null&&!document.body.textContent.includes("PUSKIX9")&&!document.body.textContent.includes("DDDDD")),"로그아웃 뒤 항로가 남음");
 ok(!errs.length,"오류 "+errs);await b.close();console.log("기본 항로 점검 실패",bad);process.exit(bad?1:0)})();
