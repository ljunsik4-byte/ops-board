/* 노선 저장이 다른 화면의 변경을 덮지 않는지: 합치기, 확인 한 번, 양쪽 수정, 삭제, 저장 실패, 노선을 못 읽은 화면, 빈 줄 */
const open=require('./live.js');
const R=(name,dep,arr,firs,x={})=>({name,dep,arr,firs,altns:[],...x}),T="2026-01-01T00:00:00Z";
const seed={entries:[{id:"n1",type:"notice",created_at:T,updated_at:T,data:{title:"공지",apts:["RKPK"],date:"2026-01-01"}}],comments:[],settings:[{owner:"u-test",routes:[R("PUS/KIX","RKPK","RJBB",["RKRR","RJJJ"],{night:true}),R("PUS/TPE","RKPK","RCTP",["RKRR"]),R("PUS/HAN","RKPK","VVNB",["RKRR","VVHN"])]}]};
let bad=0;const ok=(c,m)=>{if(!c){bad++;console.log(" ✗",m)}};
(async()=>{const {b,p,errs}=await open({seed});
 const row=n=>`#rtbl tbody tr:has(.r-name[value="${n}"])`,db=()=>p.evaluate(()=>JSON.parse(localStorage.getItem("fake-supa-db")));
 const get=async n=>(await db()).settings[0].routes.find(r=>r.name===n),names=async()=>(await db()).settings[0].routes.map(r=>r.name).sort().join();
 const baks=async()=>(await db()).entries.filter(e=>e.data.owner==="__routes__");
 /* 다른 기기의 저장: 이 화면은 모르게 서버 값만 바꿈 */
 const other=f=>p.evaluate(f=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));d.settings[0].routes=(new Function("l","return "+f))(d.settings[0].routes);localStorage.setItem("fake-supa-db",JSON.stringify(d))},f);
 const save=async()=>{await p.click("#rsave");await p.waitForTimeout(200);return p.textContent("#rmsg")};
 const fresh=async()=>{await p.evaluate(()=>supaLoad());await p.evaluate(()=>go("home"));await p.evaluate(()=>go("settings"));await p.waitForTimeout(150)};
 await fresh();
 /* 충돌이 없으면 한 번에 저장 */
 await p.fill(row("PUS/KIX")+" .r-altn","NGO");ok(await save()==="저장했습니다.","바로 저장");ok((await get("PUS/KIX")).altns.join()==="RJGG","저장 값");ok((await baks()).length===1,"백업 한 번");
 /* 다른 기기가 TPE를 고치고 CEB를 추가한 뒤, 오래된 화면에서 HAN만 고쳐 저장 */
 await other(`l.map(r=>r.name==="PUS/TPE"?Object.assign(r,{altns:["RCSS"]}):r).concat({name:"PUS/CEB",dep:"RKPK",arr:"RPVM",firs:["RKRR"],altns:["RPSP"]})`);
 await p.fill(row("PUS/HAN")+" .r-altn","HPH");let m=await save();
 ok(/아직 저장하지 않았습니다/.test(m)&&/PUS\/TPE/.test(m)&&/PUS\/CEB/.test(m)&&!/PUS\/HAN|PUS\/KIX|양쪽/.test(m),"충돌 안내: "+m);
 ok((await get("PUS/HAN")).altns.length===0&&await p.inputValue(row("PUS/HAN")+" .r-altn")==="HPH","첫 누름에 저장됐거나 입력이 사라짐");
 ok(await save()==="저장했습니다.","두 번째 누름");
 ok((await get("PUS/TPE")).altns.join()==="RCSS"&&(await get("PUS/CEB")).altns.join()==="RPSP"&&(await get("PUS/HAN")).altns.join()==="VVCI","합친 값");
 ok(await p.inputValue(row("PUS/TPE")+" .r-altn")==="TSA"&&await p.$(row("PUS/CEB")),"표에 합친 값이 안 보임");
 ok(JSON.parse((await baks()).pop().data.body).some(r=>r.name==="PUS/CEB"),"백업이 서버의 저장 직전 값이 아님");
 /* 양쪽에서 같은 노선을 다르게 고침. 확인 뒤 서버가 또 바뀌면 다시 확인 */
 await other(`l.map(r=>r.name==="PUS/TPE"?Object.assign(r,{off:true}):r)`);await p.fill(row("PUS/TPE")+" .r-altn","KHH");
 m=await save();ok(/양쪽에서 다르게 고친 노선: PUS\/TPE/.test(m)&&!/먼저 바뀐 노선/.test(m),"양쪽 수정 안내: "+m);
 await other(`l.map(r=>r.name==="PUS/KIX"?Object.assign(r,{off:true}):r)`);m=await save();ok(/먼저 바뀐 노선: PUS\/KIX/.test(m)&&(await get("PUS/TPE")).off===true,"또 바뀌었는데 저장함: "+m);
 ok(await save()==="저장했습니다."&&(await get("PUS/TPE")).altns.join()==="RCKH"&&(await get("PUS/KIX")).off===true,"양쪽 수정 저장");
 /* 다른 기기에서 지운 노선은 되살아나지 않고, 여기서 지운 노선은 확인 뒤 빠짐 */
 await other(`l.filter(r=>r.name!=="PUS/CEB")`);await p.click(row("PUS/HAN")+" .r-del");m=await save();ok(/PUS\/CEB/.test(m)&&/아직/.test(m),"다른 기기 삭제 안내: "+m);
 m=await save();ok(/1개가 빠집니다: PUS\/HAN/.test(m),"여기 삭제 확인: "+m);ok(await save()==="저장했습니다."&&await names()==="PUS/KIX,PUS/TPE","삭제 결과 "+await names());
 /* 같은 내용으로 바뀐 것은 묻지 않음 */
 await other(`l.map(r=>r.name==="PUS/KIX"?Object.assign(r,{altns:[]}):r)`);await p.fill(row("PUS/KIX")+" .r-altn","");ok(await save()==="저장했습니다.","같은 변경인데 막음");
 /* 빈 줄은 저장하지 않음 */
 await p.click("#radd");ok(await save()==="저장했습니다."&&await names()==="PUS/KIX,PUS/TPE","빈 줄이 노선으로 저장됨 "+await names());
 /* 최신값을 못 읽거나 저장에 실패하면 덮지 않고 입력을 남김 */
 const fail=op=>p.evaluate(op=>{window.__f=window.__f||sb.from;sb.from=t=>{const q=window.__f(t);if(t==="settings"){const r=q.run;q.run=function(){return this.op===op?{data:null,error:{message:"x"}}:r.call(this)}}return q}},op);
 for(const op of ["select","upsert"]){await fail(op);await p.fill(row("PUS/KIX")+" .r-altn","NGO");m=await save();
  ok(/저장하지 못했습니다/.test(m)&&await p.inputValue(row("PUS/KIX")+" .r-altn")==="NGO"&&(await get("PUS/KIX")).altns.length===0,op+" 실패 처리: "+m);
  ok(await p.evaluate(()=>!ROUTES.find(r=>r.name==="PUS/KIX").altns.length&&!document.querySelector("#rtbl").inert),op+" 실패 뒤 화면 상태");await p.evaluate(()=>{sb.from=window.__f})}
 ok(await save()==="저장했습니다.","실패 뒤 다시 저장");
 /* 노선을 못 읽어 예시가 보이는 화면에서 저장해도 서버 노선이 남음 */
 await p.evaluate(()=>{ROUTES=DEFAULT_ROUTES;go("home");go("settings")});await p.waitForTimeout(100);m=await save();ok(/아직 저장하지/.test(m),"예시 화면 저장을 막지 않음");
 await save();ok(await names()==="PUS/KIX,PUS/TPE","예시 노선이 덮음 "+await names());
 /* 두 번 연달아 눌러도 한 번만 저장 */
 const n=(await baks()).length;await p.fill(row("PUS/TPE")+" .r-altn","TSA");await p.evaluate(()=>{document.querySelector("#rsave").click();document.querySelector("#rsave").click()});await p.waitForTimeout(300);ok((await baks()).length===n+1,"백업 중복");
 ok(!errs.length,"오류 "+errs);await b.close();console.log("노선 저장 점검 실패",bad);process.exit(bad?1:0)})();
