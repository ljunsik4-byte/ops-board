/* 검수 뒤에 나온 NOTAM(2026-12-31) 검사: Check 맨 위에 보이기, 메뉴 숫자, 확인·되돌리기, 출발한 편, 1분 확인, 깨진 자료, 팀 계정, 휴대폰 폭. 내용은 모두 가짜.
   실행: node tests/ci/t_late.js  (SHOT=파일 을 주면 화면 저장) */
const open=require('./live.js');const now=new Date().toISOString(),sec=h=>Math.floor(Date.now()/1000+h*3600);
const it=(k,key,flt,h,o)=>Object.assign({k,key:"late:"+key,flt,t0:Object.fromEntries(flt.map((f,i)=>[f,sec(h[i])])),rt:"PUS → KIX",apt:"RJBB",no:"A9001/26",text:"RWY 06R 폐쇄 <b>x</b>",raw:"(A9001/26 원문)",src:"자동 수집",found:sec(-1)},o);
const A=[it("notam","a",["901","902"],[2,-1]),it("first","b",["903"],[5],{apt:"RKRR",no:"Z9001/26",text:"항로: AAAAA 폐쇄"}),it("notam","c",["904"],[-2],{no:"A9002/26"}),it("notam","d",["905"],[-13],{no:"A9003/26"})];
const row=(at,items)=>({id:"L",type:"notice",created_at:now,updated_at:now,data:{owner:"__firhit__",kind:"late",title:"t",img:"-",at:String(at),body:JSON.stringify({at,runs:[],items})}});
const seed={entries:[row(5,A)],comments:[],settings:[]};
(async()=>{const fails=[],ok=(c,m)=>{if(!c)fails.push(m)};
 for(const [team,w] of [[false,1300],[false,390],[true,1300]]){const {b,p,errs}=await open({seed,team,w}),t=(team?"팀 ":"")+w+" ";
  const S=()=>p.evaluate(()=>({nos:[...document.querySelectorAll("#xlate [data-xlate]")].map(x=>x.dataset.xlate.slice(5)+(x.classList.contains("done")?"-":"")).join(),tx:(document.querySelector("#xlate")||{}).innerText||"",cnt:(document.querySelector('#side [data-menu="check"] .cnt')||{}).textContent||"",btn:document.querySelectorAll("#xlate [data-xunk]").length}));
  const put=(at,body)=>p.evaluate(([at,body])=>{const k="fake-supa-db",db=JSON.parse(localStorage.getItem(k)),r=db.entries.find(e=>e.id==="L");r.data.at=String(at);r.data.body=body;localStorage.setItem(k,JSON.stringify(db));return fastCheck()},[at,typeof body==="string"?body:JSON.stringify({at,items:body})]);
  await p.waitForTimeout(200);ok((await S()).cnt===(team?"":"2"),t+"메뉴 숫자 "+(await S()).cnt);ok(!(await p.textContent("#view")).includes("A9001/26"),t+"대시보드에 나옴");
  await p.evaluate(()=>go("check"));await p.waitForTimeout(250);let v=await S();
  ok(v.nos==="a,b,c-"&&/2건 · 아직 출발 전/.test(v.tx)&&/901편 · 902편\(출발함\)/.test(v.tx)&&/<b>x<\/b>/.test(v.tx)&&v.btn===(team?0:3),t+"목록 이상 "+JSON.stringify(v));
  ok(await p.evaluate(()=>{const a=document.querySelector("#ck-b").firstElementChild;return a&&a.id==="xlate"&&document.documentElement.scrollWidth<=innerWidth}),t+"자리나 폭 이상");
  if(process.env.SHOT)await p.screenshot({path:process.env.SHOT+"-"+(team?"team":w)+".png"});
  if(!team){await p.click('[data-xunk="late:a"]');await p.waitForTimeout(350);v=await S();ok(v.nos==="b,a-,c-"&&v.cnt==="1",t+"확인 안 됨 "+JSON.stringify([v.nos,v.cnt]));
   await p.click('[data-xunk="late:a"]');await p.waitForTimeout(350);v=await S();ok(v.nos==="a,b,c-"&&v.cnt==="2",t+"되돌리기 안 됨 "+v.nos)}
  await put(6,A.slice(1,2));v=await S();ok(v.nos==="b"&&v.cnt===(team?"":"1"),t+"바뀐 것이 안 보임 "+v.nos);
  await put(7,"{깨짐");v=await S();ok(v.nos===""&&!v.tx&&!v.cnt,t+"깨진 자료");await put(8,A);ok((await S()).nos==="a,b,c-",t+"다시 보임");
  ok(await p.evaluate(()=>!ENTRIES.some(e=>e.owner==="__firhit__")),t+"일반 항목에 섞임");await p.evaluate(()=>supaLogout("local"));ok(await p.evaluate(()=>!XLATEN.length),t+"로그아웃해도 남음");
  ok(!errs.length,t+"페이지 오류 "+errs.join(" | "));await b.close()}
 console.log("검수 뒤 NOTAM 검사: 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));process.exit(fails.length?1:0)})();
