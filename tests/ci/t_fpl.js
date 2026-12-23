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
 ok(await save()==="저장했습니다.","저장");ok((await fpl()).length===1,"행 수");
 const l=await p.evaluate(()=>fplList("PUS","KIX"));ok(JSON.stringify(l)===JSON.stringify({out:[{name:"PUSKIX1",rt:"AAAAA A1 BBBBB B2 CCCCC"},{name:"PUSKIX2",rt:"DDDDD DCT EEEEE"}],in:[{name:"KIXPUS1",rt:"EEEEE DDDDD"}]}),"fplList "+JSON.stringify(l));
 ok(await p.evaluate(()=>ENTRIES.length===1&&entries("notice").length===1),"항로가 일반 항목에 섞임");
 /* 노선 저장과 분리: 노선 저장은 항로를 안 건드리고, 항로 저장은 노선을 안 건드림 */
 const r0=JSON.stringify((await db()).settings),f0=JSON.stringify(await fpl());
 await p.click('[data-fplk="RKPK-RCTP"] summary');await p.fill(ta("out","RKPK-RCTP"),"PUSTPE1 FFFFF");
 await p.fill("#rtbl .r-firs >> nth=0","RKRR RJJJ RCAA");await p.click("#rsave");await p.waitForTimeout(200);
 ok(JSON.stringify(await fpl())===f0,"노선 저장이 항로를 바꿈");ok(JSON.stringify((await db()).settings)!==r0,"노선 저장 안 됨");
 ok(await p.inputValue(ta("out","RKPK-RCTP"))==="PUSTPE1 FFFFF","노선 저장 뒤 항로 입력이 사라짐");
 const r1=JSON.stringify((await db()).settings);ok(await save("RKPK-RCTP")==="저장했습니다.","두 번째 노선 저장");ok(JSON.stringify((await db()).settings)===r1,"항로 저장이 노선을 바꿈");
 /* 다른 화면이 먼저 바꾼 경우: 한 번은 막고, 두 번째에 저장 */
 await p.fill(ta("out"),"PUSKIX9 GGGGG");await other({out:"PUSKIX5 HHHHH",in:"KIXPUS1 EEEEE DDDDD"});
 ok(/다른 화면에서.*PUSKIX5 HHHHH/.test(await save()),"충돌을 알리지 않음");ok(/PUSKIX5/.test((await fpl())[0].data.body),"충돌인데 덮어씀");
 ok(await save()==="저장했습니다."&&/PUSKIX9/.test((await fpl())[0].data.body),"두 번째 누름에 저장 안 됨");
 /* 비우기는 한 번 더 확인 */
 await p.fill(ta("in"),"");ok(/올 때 항로가 지워집니다/.test(await save()),"비우기 확인 없음");ok(/KIXPUS1/.test((await fpl())[0].data.body),"확인 전에 지워짐");
 /* 저장 실패: 입력 유지 */
 await p.evaluate(()=>{window.__f=sb.from;sb.from=t=>{const q=window.__f(t);q.run=()=>({data:null,error:{message:"x"}});return q}});
 ok(/저장하지 못했습니다/.test(await save())&&await p.inputValue(ta("out"))==="PUSKIX9 GGGGG","저장 실패 처리");
 await p.evaluate(()=>{sb.from=window.__f});ok(await save()==="저장했습니다.","실패 뒤 다시 저장");
 /* 노선이 목록에서 빠져도 항로는 남음 */
 await p.evaluate(()=>{ROUTES=ROUTES.filter(r=>r.arr!=="RJBB");renderSettings()});ok(/노선 목록에 없음/.test(await p.textContent(box(K))),"빠진 노선의 항로가 안 보임");
 await p.evaluate(()=>supaLogout("local"));ok(await p.evaluate(()=>FPL===null&&!document.body.textContent.includes("PUSKIX9")),"로그아웃 뒤 항로가 남음");
 ok(!errs.length,"오류 "+errs);await b.close();console.log("기본 항로 점검 실패",bad);process.exit(bad?1:0)})();
