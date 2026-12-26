/* Abnormal 대응 절차 화면(2026-12-26) 검사: 처음엔 상황만, 누르면 펼침, 검색, 수정·삭제·크게 보기, 다시 그려도 펼친 상태 유지, 휴대폰 폭. 내용은 모두 가짜.
   실행: node tests/ci/t_guide.js  (SHOT=폴더 를 주면 화면 저장) */
const open=require('./live.js');
const row=(id,title,body,apts=[])=>({id,type:"guide",created_at:"2026-12-01T00:00:00Z",updated_at:"2026-12-01T00:00:00Z",data:{title,body,apts}});
const seed={entries:[row("g1","가) 예시 상황 하나","자료함의 '예시 문서' 참고\n <img src=x onerror=window.__x=1>"),
 row("g2","나) 예시 공항 야간 제한","[출처] 예시 문서 (시행: 예시)\n\n1. 목적\n 가. 예시 목적을 적은 줄\n\n2. 역할\n 가. 부문별\n  1) 담당 가\n   ● 상황 확인 후 공유\n\n[시간대별 조치]\n■ 주의 (~20:00L)\n ● 영향 여부 검토\n\n■ 결정 (20:30L)\n ① 운항 가능\n  ● 의견 취합 후 통보",["RKPK"]),
 row("g3","다) 예시 순서 목록","1. 먼저 확인\n2. 다음 통보\n3. 기록"),row("g4","라) 내용 없는 상황","")],comments:[],settings:[]};
(async()=>{const fails=[],ok=(c,m)=>{if(!c)fails.push(m)};
 for(const w of [1300,390]){const {b,p,errs}=await open({seed,w});
  await p.evaluate(()=>{state.irregView="guide";go("irreg")});await p.waitForTimeout(150);
  const vis=()=>p.evaluate(()=>[...document.querySelectorAll(".gb")].filter(x=>x.checkVisibility?x.checkVisibility():x.offsetHeight).length);
  const shot=n=>process.env.SHOT&&p.screenshot({path:process.env.SHOT+"/"+n+"-"+w+".png"});
  ok(await p.evaluate(()=>document.querySelectorAll(".gd").length)===4,w+" 상황 수");ok(await vis()===0,w+" 처음에 절차가 보임");await shot("closed");
  await p.click('[data-gid="g2"]>summary');await p.waitForTimeout(80);ok(await vis()===1,w+" 누르면 펼침");await shot("open");
  ok(await p.evaluate(()=>[...document.querySelectorAll('[data-gid="g2"] .gx .h')].map(x=>x.textContent).join("|"))==="1. 목적|2. 역할|[시간대별 조치]|■ 주의 (~20:00L)|■ 결정 (20:30L)",w+" 제목 줄");
  ok(await p.evaluate(()=>document.querySelectorAll('[data-gid="g3"] .gx .h').length)===0,w+" 단순 번호 목록이 제목으로 보임");
  ok(await p.evaluate(()=>{const n=s=>s.replace(/\s/g,"");return ENTRIES.filter(e=>e.body).every(e=>n(document.querySelector('[data-gid="'+e.id+'"] .gx').textContent)===n(e.body))}),w+" 내용이 빠지거나 바뀜");
  ok(!await p.evaluate(()=>window.__x||document.querySelector(".gx img")),w+" 본문이 HTML로 실행됨");
  await p.evaluate(()=>render());await p.waitForTimeout(80);ok(await vis()===1,w+" 다시 그리면 접힘");
  await p.click('[data-gid="g2"] [data-zoom]');ok(await p.evaluate(()=>!!document.querySelector("#zoom")&&document.querySelector("#zoom").textContent.includes("의견 취합")),w+" 크게 보기");await p.keyboard.press("Escape");
  await p.click('[data-gid="g2"]>summary');await p.waitForTimeout(80);ok(await vis()===0,w+" 다시 누르면 접힘");
  await p.fill("#q","취합");await p.waitForTimeout(150);ok(await p.evaluate(()=>document.querySelectorAll(".gd").length===1&&document.querySelector(".gs mark")?.textContent==="취합"),w+" 절차 안 검색");
  await p.fill("#q","RKPK");await p.waitForTimeout(150);ok(await p.evaluate(()=>document.querySelectorAll(".gd").length)===1,w+" 공항 검색");
  await p.fill("#q","없는말");await p.waitForTimeout(150);ok((await p.textContent("#body")).includes("검색 결과가 없습니다"),w+" 검색 없음");await p.fill("#q","");await p.waitForTimeout(150);
  ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),w+" 가로로 넘침");
  await p.click('[data-gid="g4"]>summary');await p.click('[data-gid="g4"] [data-edit]');await p.waitForTimeout(100);ok(await p.evaluate(()=>state.form&&state.form.id==="g4"&&!!document.querySelector("#eform")),w+" 수정");await p.click("#fcancel");await p.waitForTimeout(100);
  await p.click('[data-gid="g4"] [data-del]');await p.click('[data-gid="g4"] [data-del]');await p.waitForTimeout(400);ok(await p.evaluate(()=>!document.querySelector('[data-gid="g4"]')),w+" 삭제");
  ok(!errs.length,w+" 페이지 오류 "+errs.join(" | "));await b.close()}
 console.log("대응 절차 화면 검사: 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));process.exit(fails.length?1:0)})();
