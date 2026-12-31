/* 항로에 걸리는 공역 NOTAM(2026-12-25) 검사: 미니PC 결과 읽기, 사용 중 노선·3일·숙지·메일 중복, 적용 시간 표시, 안내 줄.
   항로와 NOTAM은 가짜(실제 회사 항로를 넣지 말 것). 실행: node tests/ci/t_fir.js */
const open=require('./live.js');
const now=new Date().toISOString(),H=36e5,D=864e5,t0=Date.now(),s=ms=>Math.floor((t0+ms)/1000),day=Math.floor(t0/D)*D;
const R=(name,dep,arr,off)=>({name,dep,arr,firs:["RKRR"],altns:[],off:!!off});
const routes=[R("PUS/KIX","RKPK","RJBB"),R("PUS/CAN","RKPK","ZGGG"),R("PUS/TAO","RKPK","ZSQD"),R("PUS/XIY","RKPK","ZLXY",true)];
const h=(loc,no,cat,rts,win,o={})=>Object.assign({loc,no,cat,text:"설명 "+no,routes:rts,win,from:"2026-01-01T00:00",to:"2099-01-01T00:00",est:false,seen:"",full:"("+no+" 원문)"},o);
const daily=[...Array(8)].map((_,i)=>[(day+i*D+19*H)/1000,(day+i*D+22*H)/1000]);
const hits=[h("RJJJ","P0001/26","위험·제한구역",["RJBB-RKPK","RKPK-RJBB"],[[s(5*H),s(6*H)]]),h("RJJJ","P0002/26","위험·제한구역",["RKPK-RJBB"],[[s(4*D),s(4*D+H)]]),h("RJJJ","P0003/26","위험·제한구역",["RKPK-RJBB"],[[s(-3*H),s(-2*H)]]),
 h("RKRR","Z0001/26","고도 제한",["ZGGG-RKPK","ZLXY-RKPK"],daily,{seen:now}),h("RKRR","Z0002/26","우회·폐쇄",["RKPK-ZLXY"],[[s(-H),s(H)]]),h("ZSHA","A0009/26","위험·제한구역",["RKPK-ZSQD"],[[s(-H),s(H)]]),
 h("RKRR","Z0003/26","우회·폐쇄",["RKPK-ZGGG"],[[s(-H),s(8*D)]],{to:""}),h("RPHI","B0007/26","관제 장애",["RKPK-RJBB","RKPK-ZLXY"],[[s(-H),s(H)]],{text:"관제 레이더·관제 통신 중단 또는 장애"}),h("RKRR","Z0004/26","이상한 분류",["RKPK-ZGGG"],[[s(-H),s(H)]]),h("RCAA","A0005/26","고도 제한",["RKPK-ZGGG"],[[s(-H),s(H)]],{text:"<img src=x onerror=window.__x=1>"}),h("RKRR","Z0006/26","조건부 항로",["ZGGG-RKPK"],[[s(-H),s(5*H)]],{text:"CDR AAAAA-BBBBB (FL110~FL600) 사용 가능"}),h("RKRR","Z0007/26","조건부 항로",["ZLXY-RKPK"],[[s(-H),s(5*H)]])];
const body=o=>JSON.stringify(Object.assign({src:now.slice(0,16)+"Z",hits,judged:{},pending:[],unread:[],stale:[],nav:true},o));
const seed={entries:[{id:"f1",type:"notice",data:{owner:"__firhit__",title:"공역 NOTAM 대조 결과",img:"-",body:body()},created_at:now,updated_at:now},
 {id:"m1",type:"notam",data:{title:"MAIL",no:"A0009/26",apts:["TAO"],from:"2026-01-01",to:"2099-01-01"},created_at:now,updated_at:now}],comments:[],settings:[{owner:"u-test",routes}]};
(async()=>{const {b,p,errs}=await open({seed});await p.waitForTimeout(1200);const fails=[],ok=(c,m)=>{if(!c)fails.push(m)};
 await p.evaluate(()=>{NIGHT.entries=[];DAY.entries=[];go("home")});
 const rows=()=>p.evaluate(()=>[...document.querySelectorAll('details.region[data-region="FIR"] .wrow')].map(w=>({g:w.querySelector(".rn").textContent,btn:w.querySelector(".rn").tagName==="BUTTON",r:[...w.querySelectorAll(".witem")].filter(x=>x.querySelector(".pill.auto")).map(x=>x.textContent)})));
 const all=async()=>(await rows()).flatMap(x=>x.r).join("\n");let v=await rows(),t=await all();
 ok(["P0001","Z0001","Z0003","A0005"].every(n=>t.includes(n)),"나와야 할 것이 빠짐: "+t);ok(!/P0002|P0003|Z0002|Z0004|Z0007|A0009/.test(t),"3일 밖·끝난 것·꺼진 노선·모르는 분류·메일 중복이 나옴: "+t);
 const kr=v.find(x=>x.g.includes("인천"));ok(kr&&kr.r.length===3&&kr.r[2].includes("CDR AAAAA-BBBBB (FL110~FL600) 사용 가능")&&kr.r[2].includes("CAN → PUS")&&kr.r[0].includes("신규")&&kr.r[0].includes("Z0001"),"신규가 먼저 "+JSON.stringify(kr));
 ok(kr&&kr.r[0].includes("매일 1900~2200Z")&&kr.r[0].includes("CAN → PUS")&&!kr.r[0].includes("XIY"),"매일 시간·노선 표시 "+(kr&&kr.r[0]));ok(kr&&kr.r[1].includes("PERM"),"계속 유효한 것 "+(kr&&kr.r[1]));
 const ph=v.find(x=>x.g.includes("RPHI")||x.g.includes("마닐라"));ok(ph&&ph.r.length===1&&ph.r[0].includes("관제 장애")&&ph.r[0].includes("PUS → KIX")&&!ph.r[0].includes("XIY"),"관제 장애 "+JSON.stringify(ph));
 ok(await p.evaluate(()=>["GPS 교란","화산재","계획 경로 지정"].every(c=>FIR_CATS.includes(c)&&firTake([{body:JSON.stringify({hits:[{loc:"RKRR",no:"Z1/26",cat:c,win:[[1,2]]}]})}]).hits.length===1)),"새 분류(GPS 교란, 화산재, 계획 경로 지정)를 화면이 받지 않음");
 const jp=v.find(x=>x.g.includes("RJJJ"));ok(jp&&/\d\d\.\d\d\.\d\d \d{4}~/.test(jp.r[0])&&jp.r[0].includes("KIX → PUS")&&jp.r[0].includes("PUS → KIX"),"한 번짜리 시간·왕복 "+JSON.stringify(jp));ok(!await p.evaluate(()=>window.__x),"본문이 HTML로 실행됨");
 ok(await p.evaluate(()=>!entries("notice").length&&!ENTRIES.some(e=>e.owner==="__firhit__")),"결과 행이 공지로 나옴");
 await p.click('[data-nzoom="auto:RKRR:Z0001/26"]');ok(await p.evaluate(()=>$("#zoom").textContent.includes("(Z0001/26 원문)")),"원문 창");await p.click("#zclose");
 await p.click('[data-anew="auto:RKRR:Z0001/26"]');await p.waitForTimeout(300);ok(!(await all()).includes("신규"),"신규 확인");
 await p.click('[data-aack="auto:RKRR:Z0001/26"]');await p.waitForTimeout(300);ok(!(await all()).includes("Z0001"),"숙지하면 빠짐");
 await p.evaluate(()=>{state.q.home="kix";renderHome()});t=await all();ok(t.includes("P0001")&&!t.includes("Z0003"),"노선 이름 검색 "+t);await p.evaluate(()=>{state.q.home="";renderHome()});
 const note=o=>p.evaluate(x=>{FIRHIT=x===null?null:firTake([{body:x}]);renderHome();return $('details.region[data-region="FIR"] .nnote').textContent},o);
 ok(!/못|않/.test(await note(body())),"정상인데 경고");ok(/^자동수집 NMS API 3분마다 확인 · 지도에서 보기$/.test((await note(body({src:"2026-01-01T20:13Z"}))).replace(" · 16시간 넘게 새로 대조되지 않았습니다","")),"안내 형식 "+await note(body({src:"2026-01-01T20:13Z"})));ok((await note(body({pending:["RKRR Z9/26"],src:"2026-01-01T00:00Z",nav:false}))).match(/16시간.*좌표 자료.*1건/),"경고 문구");
 ok((await note(null)).includes("아직 없습니다"),"결과 없음 안내");ok((await note("{깨짐")).includes("아직 없습니다"),"깨진 결과");
 ok(await p.evaluate(()=>{go("help");const t=$("#view .help").textContent;return ["Dashboard","Check","Map","AIP","05·16시","NOTAM Management Service","JPP(JetPlanner Pro) Stored route","교체공항 항로는 이 칸이 아니라 Map과 Check에서 대조","브루나이","앤더슨(UAM, PGUA)","10,000ft"].every(x=>t.includes(x))&&!["다음 AIRAC 차수 추가","저장 위치","단축키","SODO"].some(x=>t.includes(x))&&/로직 규칙 문서 열기\s*$/.test(t)&&!/undefined|\[object/.test(t)}),"도움말 기준 설명");
 {const one=()=>p.evaluate(()=>[...document.querySelectorAll("#view [data-hsec]")].filter(x=>!x.hidden).map(x=>x.dataset.hsec).join()),num=()=>p.evaluate(()=>[...document.querySelectorAll("#view [data-hsec]")].map(x=>[...x.querySelectorAll(".hn")].map(n=>n.textContent).join("")).join());
  ok(await one()==="Dashboard","도움말 첫 탭");for(const x of ["Check","Map","AIP"]){await p.click('[data-htab="'+x+'"]');ok(await one()===x,"도움말 탭 "+x)}
  ok(await num()==="12345678910,123456789101112,123456789101112,1234","도움말 번호 "+await num());ok(!/\d\. (주의|기상|NOTAM|확인)/.test(await p.textContent('[data-hsec="Check"]')),"Check 결과 칸 번호가 도움말 번호와 섞임");}
 {await p.evaluate(()=>go("help"));await p.click('[data-htab="Dashboard"]');const D=p.locator('[data-hsec="Dashboard"] details[data-spg]');ok(await D.count()===2,"특이 NOTAM 기준 칸 수");for(let i=0;i<2;i++)await D.nth(i).locator("summary").click();
  ok(await p.evaluate(()=>{const [a,f]=[...document.querySelectorAll('[data-hsec="Dashboard"] details[data-spg]')].map(d=>d.open&&d.offsetHeight>200?d.textContent:"");return SPECIAL.slice(0,6).concat("AMDT").every(x=>a.includes(x))&&FIR_CATS.every(x=>f.includes(x))}),"도움말에 특이 NOTAM 분류가 빠짐")}
 ok(await p.evaluate(()=>{go("plan");return !document.querySelector("#view [data-nzoom]")}),"Flight planning에 나옴");ok(!errs.length,"페이지 오류 "+errs.join(" | "));
 console.log("항로 공역 NOTAM 검사: 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));await b.close();process.exit(fails.length?1:0)})();
