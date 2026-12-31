/* 전체 검색(2026-12-31) 검사: 메뉴별 결과, SUP·NOTAM 번호 맞추기, 누르면 그 항목으로 이동, 자동수집 원문, 모두 보기, 공역 자료 실패, 뒤로 가기, 팀 계정 차단, 폰 폭. 저장 자료는 모두 가짜.
   실행: node tests/ci/t_find.js  (SHOT=폴더 를 주면 화면 저장) */
const open=require('./live.js'),fs=require('fs'),path=require('path');const ROOT=process.env.ROOT||path.resolve(__dirname,'../..');
const T="2026-12-01T00:00:00Z",e=(id,type,data)=>({id,type,created_at:T,updated_at:T,data});
const seed={entries:[e("n1","notam",{title:"예시 노탐",no:"A9001/26",body:"본문 zqword 예시\n<img src=x onerror=window.__x=1>",apts:["RJBB"],from:"2026-01-01",to:"2099-01-01"}),e("n2","notam",{title:"끝난 노탐 zqword",no:"A9168/26",body:"REF AIP SUP 977/26",apts:["RJBB"],from:"2026-01-01",to:"2026-01-02"}),
 e("c1","notice",{title:"예시 공지 zqword",body:"AIP SUP 077/2026 참고",apts:["RJBB"],date:"2026-12-01"}),e("a1","altn",{title:"예시 교체 zqword",body:"",apts:["RJGG"]}),e("s1","notice",{owner:"__sys__",no:"JPP",title:"예시 시스템 zqword",body:"내용"}),
 e("g1","guide",{title:"예시 절차",body:"1. 확인\n2. zqword 통보"}),e("t1","todo",{title:"예시 업무 zqword"}),e("i1","notice",{owner:"__irr__",no:"x",title:"비밀 보고서 zqword",body:"비밀"}),e("m1","todo",{owner:"__memo__",title:"메모장",body:"비밀 zqword"})],
 comments:[{id:"k1",rec:"a1",text:"코멘트에만 있는 zqcmt",created_at:T}],settings:[]};
(async()=>{const fails=[],ok=(c,m)=>{if(!c)fails.push(m)};
 for(const w of [1300,390]){const {b,p,errs}=await open({seed,w});p.setDefaultTimeout(5000);const wait=ms=>p.waitForTimeout(ms||150);
  const find=async q=>{await p.fill("#gq",q);await p.press("#gq","Enter");await wait(500)};
  const secs=()=>p.evaluate(()=>[...document.querySelectorAll(".fsec")].map(s=>s.id.slice(2)).join()),ids=s=>p.evaluate(s=>[...document.querySelectorAll("#f-"+s+" .wt")].map(x=>x.dataset.eopen||x.dataset.aipq||x.dataset.nzoom),s);
  const shot=n=>process.env.SHOT&&p.screenshot({path:process.env.SHOT+"/"+n+"-"+w+".png"});
  await find("zqword");ok(await p.evaluate(()=>state.menu==="find"&&$("#q").value==="zqword"&&$("#gq").value==="zqword"),w+" 화면");
  ok(await secs()==="notam,notice,altn,sys,guide,todo",w+" 칸 "+await secs());ok((await ids("notam")).join()==="n1,n2",w+" 유효한 것 먼저");
  ok(await p.evaluate(()=>!/비밀/.test($("#body").textContent)&&!window.__x&&!document.querySelector("#body img")&&[...document.querySelectorAll("#body mark")].length>=7),w+" 내부 자료·HTML·강조");
  await shot("word");
  /* 누르면 그 항목으로, 뒤로 가면 같은 검색 */
  for(const [id,menu,sel] of [["n1","plan",'tr[data-open="n1"]'],["n2","plan",'tr[data-open="n2"]'],["c1","plan",'tr[data-open="c1"]'],["a1","plan",'tr[data-open="a1"]'],["s1","sys",'tr[data-open="s1"]'],["g1","irreg",'[data-gid="g1"][open]'],["t1","todo",'tr[data-open="t1"]']]){
   await p.click('[data-eopen="'+id+'"]');await wait();ok(await p.evaluate(([m,s])=>{const x=document.querySelector(s);if(state.menu!==m||!x)return false;const r=x.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight},[menu,sel]),w+" 이동 "+id);
   await p.goBack();await wait();ok(await p.evaluate(()=>state.menu==="find"&&$("#q").value==="zqword"&&document.querySelectorAll(".fsec").length===6),w+" 뒤로 "+id)}
  await find("zqcmt");ok((await ids("altn")).join()==="a1"&&/코멘트에만/.test(await p.textContent("#body")),w+" 코멘트");
  /* SUP 번호: 0·연도 네 자리는 같은 것, 더 긴 번호와 NOTAM 번호는 아님 */
  await find("SUP 77/26");ok((await ids("notice")).join()==="c1"&&!(await ids("notam")).length,w+" SUP 번호 "+await secs());
  ok(await p.evaluate(()=>{const h=(q,t)=>findTerms(q).every(x=>x.hit(t.toLowerCase()));return h("SUP68/26","ref aip sup 068/26")&&h("aip sup 68/2026","AIP SUPPLEMENT NR 68/26")&&!h("sup 68/26","A0068/26 ref sup 12/26")&&!h("sup 68/26","sup 168/26")&&!h("sup 68/26","amdt 68/26")&&h("sup 68/26","AIP SUP C68/26")&&h("a572/26","(A0572/26 NOTAMN")&&!h("572/26","A1572/26")&&h("a1572","a1572/26")&&h("kix ils","rjbb ils u/s")}),w+" 번호 규칙");
  /* 실제 AIP: 모든 SUP·AMDT를 번호로 찾으면 그 건이 나오고, 누르면 열림 */
  const lost=await p.evaluate(()=>RECORDS.filter(r=>/^(SUP|AMDT)$/.test(r.kind)&&/^[A-Z]?\d+\/\d+$/.test(r.no)).filter(r=>!findAll(r.kind+" "+r.no)[0].L.some(x=>x.id===r.id)).map(r=>r.id));ok(!lost.length,w+" 번호로 안 나오는 AIP "+lost.slice(0,5));
  const rec=await p.evaluate(()=>{const r=RECORDS.find(r=>r.kind==="SUP");return {id:r.id,q:"SUP "+r.no}});await find(rec.q);await shot("sup");await p.click('[data-aipq="'+rec.id+'"]');await wait();ok(await p.evaluate(id=>state.menu==="aip"&&!!document.getElementById("r-"+id),rec.id),w+" AIP 열기");
  ok(await p.evaluate(()=>{const L=findAll("SUP").find(s=>s.id==="auto").L.map(x=>/^CHECKLIST\b/.test(x.x.trim())||x.st[1]==="유효 목록"),i=L.indexOf(true);return i<0||L.slice(i).every(Boolean)}),w+" 유효 목록 NOTAM이 맨 뒤가 아님");
  /* 자동수집: 공항·공역 파일의 모든 NOTAM이 자기 번호로 나오고, 원문 창이 열림 */
  const J=f=>JSON.parse(fs.readFileSync(path.join(ROOT,"data",f))).entries,A=["night-notams.json","day-notams.json","fir-notams.json"].flatMap(J),step=Math.ceil(A.length/150);
  const miss=await p.evaluate(L=>L.filter(([l,n])=>!findAll(l+" "+n).find(s=>s.id==="auto").L.some(x=>x.id==="auto:"+l+":"+n)),A.filter((_,i)=>i%step===0).map(x=>[x.loc,x.no]));ok(!miss.length,w+" 번호로 안 나오는 자동수집 "+miss.slice(0,5).join(" "));
  for(const x of [J("day-notams.json")[0],J("fir-notams.json")[0]]){await find(x.loc+" "+x.no);const k="auto:"+x.loc+":"+x.no;await p.click('[data-nzoom="'+k+'"]');await wait(80);ok(await p.evaluate(t=>!!$("#zoom")&&$("#zoom .zb").textContent.startsWith(t),x.full.slice(0,40)),w+" 원문 "+k);await p.keyboard.press("Escape")}
  await find("RWY");const c=await p.evaluate(()=>[document.querySelectorAll("#f-auto .witem").length,+$("#f-auto small").textContent]);ok(c[0]===10&&c[1]>10,w+" 10건까지 "+c);await shot("many");await p.click('[data-fmore="auto"]');await wait();ok(await p.evaluate(()=>document.querySelectorAll("#f-auto .witem").length)===c[1],w+" 모두 보기");await p.click('[data-fmore="auto"]');await wait();
  await p.click('[data-fgo="auto"]');await wait();ok(await p.evaluate(()=>{const t=$("#f-auto").getBoundingClientRect().top;return t>=0&&t<innerHeight}),w+" 칸으로 이동");
  ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),w+" 가로로 넘침");
  /* 검색 화면의 칸에서 이어 고치기 */
  await p.fill("#q","zqword");await wait();ok(await secs()==="notam,notice,altn,sys,guide,todo"&&await p.evaluate(()=>document.activeElement.id==="q"&&$("#gq").value==="zqword"),w+" 이어 고치기");
  await p.fill("#q","없는말zz");await wait();ok(/검색 결과가 없습니다/.test(await p.textContent("#body")),w+" 결과 없음");await p.fill("#q","");await wait();ok(/두 글자 이상/.test(await p.textContent("#body")),w+" 빈칸");
  /* 공역 자료를 못 읽으면 알림 */
  await p.context().route("**/fir-notams.json*",r=>r.fulfill({status:500,body:"x"}));await p.evaluate(()=>{FIND.fir=null;FIND.at=0});await find("zqword");ok(/공역 NOTAM을 불러오지 못해/.test(await p.textContent("#body")),w+" 공역 실패 알림");
  await p.evaluate(()=>go("plan"));ok(await p.evaluate(()=>!document.querySelector("#view [data-nzoom]")),w+" Flight planning에 자동수집이 보임");
  ok(!errs.length,w+" 오류 "+errs.join(" | "));await b.close()}
 const t=await open({seed,team:true});await t.p.evaluate(()=>{state.q.find="zqword";go("find")});ok(await t.p.evaluate(()=>state.menu==="home"&&!$("#gq")&&!$(".fsec")),"팀 계정에서 전체 검색이 열림");await t.p.evaluate(()=>{location.hash="#find"});await t.p.waitForTimeout(150);ok(await t.p.evaluate(()=>state.menu==="home"&&!$(".fsec")),"팀 계정 주소로 열림");await t.b.close();
 console.log("전체 검색 검사: 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));process.exit(fails.length?1:0)})();
