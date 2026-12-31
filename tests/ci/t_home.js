/* 대시보드 첫 화면·시간·폰 메뉴 점검(2026-12-31): 자료가 오기 전에는 "불러오는 중"만, 못 받으면 알림, 새로 고침 실패 때 기존 목록 유지, 시간은 모두 UTC, 폰 메뉴는 한 줄. 실행: node tests/ci/t_home.js */
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');const ROOT=path.resolve(__dirname,'../..'),FAKE=fs.readFileSync(__dirname+'/fake-supabase.js','utf8');
const H=36e5,D=864e5,now=Date.now(),iso=ms=>new Date(now+ms).toISOString().slice(0,16),day=Math.floor(now/D)*D,s=ms=>Math.floor(ms/1000),nw=new Date().toISOString();
const N=(no,d)=>({loc:"RKPK",no,cat:"",from:iso(-D),to:iso(2*D),est:false,d,e:"RWY 18L/36R CLSD "+no,seen:iso(-5*D),full:"("+no+" NOTAMN\nQ) RKRR/QMRLC/IV/NBO/A/000/999/\nA) RKPK E) RWY 18L/36R CLSD)"});
const file=e=>JSON.stringify({updated:iso(0)+"Z",faa_updated:iso(0)+"Z",locations:["RKPK","RJBB"],entries:e});
const h=(no,win)=>({loc:"RJJJ",no,cat:"위험·제한구역",text:"구역 "+no,routes:["RKPK-RJBB"],win,from:iso(-D),to:iso(9*D),seen:iso(-5*D),full:"원문"});
const daily=[0,1,2,3,4].map(i=>[s(day+i*D+19*H),s(day+i*D+22*H)]);
const seed={entries:[{id:"m1",type:"notam",data:{title:"메일 노탐",no:"A9001/26",apts:["RKPK"],from:iso(-D),to:iso(3*D)},created_at:nw,updated_at:nw},
  {id:"f1",type:"notice",data:{owner:"__firhit__",body:JSON.stringify({at:s(now),src:iso(0)+"Z",nav:true,hits:[h("P0001/26",daily),h("P0002/26",[[s(now+H),s(now+2*H)]])]})},created_at:nw,updated_at:nw}],
  comments:[],settings:[{owner:"u-test",routes:[{name:"PUS/KIX",dep:"RKPK",arr:"RJBB",firs:["RKRR","RJJJ"],altns:[]}]}]};
/* hold = 저장소 응답을 늦춤, fail = 그 표를 못 읽음 */
const GATE=`(()=>{const c=window.supabase.createClient;window.supabase.createClient=function(){const x=c(),f=x.from;x.from=t=>{const q=f(t),then=q.then;q.then=function(a,b){const go=()=>window.__fail===t&&this.op==="select"?a({data:null,error:{message:"연결 끊김"}}):then.call(this,a,b);
  return window.__hold?new Promise(r=>{const i=setInterval(()=>{if(!window.__hold){clearInterval(i);r()}},20)}).then(go):go()};return q};return x}})();`;
(async()=>{const b=await chromium.launch(),bad=[],errs=[],ok=(c,m)=>{if(!c)bad.push(m)};
const open=async(o={})=>{const ctx=await b.newContext({viewport:{width:o.w||1300,height:o.h||900}}),st={files:o.files!==false};
  await ctx.route('**/*',async r=>{const u=new URL(r.request().url());if(u.hostname!=='ops.test')return r.abort();const p=decodeURIComponent(u.pathname.replace(/^\/ops-board\/?/,''))||'index.html';
    if(p==='supabase.js')return r.fulfill({body:FAKE+GATE,contentType:'application/javascript'});
    if(/^data\/(night|day)-notams/.test(p)){for(let i=0;i<300&&!st.files;i++)await new Promise(z=>setTimeout(z,50));return r.fulfill({body:file(/night/.test(p)?[N("A0001/26","1400-2000"),N("A0002/26","MON WED 1500/2130"),N("A0003/26","SR-SS")]:[]),contentType:'application/json'}).catch(()=>{})}
    const f=path.join(ROOT,p);return fs.existsSync(f)?r.fulfill({body:fs.readFileSync(f),contentType:p.endsWith('.json')?'application/json':'text/html'}):r.fulfill({status:404,body:'nf'})});
  const p=await ctx.newPage();p.on('pageerror',e=>errs.push(e.message));if(o.clock)await p.clock.install();
  await p.addInitScript(([d,hold,fail])=>{localStorage.setItem('fake-supa-db',d);window.__hold=hold;window.__fail=fail},[JSON.stringify(o.seed||seed),!!o.hold,o.fail||""]);
  await p.goto('http://ops.test/ops-board/');await p.waitForTimeout(500);return {p,st,body:()=>p.evaluate(()=>$("#body").innerText)}};
const wait=t=>/^불러오는 중…$/.test(t.trim());
/* 1. 저장소가 늦음 → 파일이 늦음 → 다 오면 목록 */
{const {p,st,body}=await open({hold:true,files:false});ok(wait(await body()),"저장소·파일 전: "+(await body()).slice(0,80));ok(!(await p.$("#chkbtn,.chkbtn")),"받기 전에 자체 점검이 나옴");
 st.files=true;await p.waitForTimeout(400);ok(wait(await body()),"파일만 왔는데 목록이 나옴");
 st.files=false;await p.reload();await p.evaluate(()=>{window.__hold=false});await p.waitForTimeout(400);ok(wait(await body()),"저장소만 왔는데 목록이 나옴");
 st.files=true;await p.waitForTimeout(500);const t=await body();ok(/A0001\/26/.test(t)&&/메일 노탐/.test(t)&&/P0001\/26/.test(t)&&!/불러오는 중/.test(t),"다 왔는데 목록이 안 나옴");
 /* 시간: 화면 전체에 KST가 없고 형식은 하나 */
 ok(!/KST|\(UTC\)|\d\d:\d\d/.test(t.replace("D) SR-SS (UTC)","")),"대시보드에 다른 시간 형식이 남음: "+(t.match(/.*(KST|\(UTC\)|\d\d:\d\d).*/)||[])[0]);
 ok(t.includes("매일 1400~2000Z")&&t.includes("D) MON WED 1500~2130Z")&&t.includes("D) SR-SS (UTC)"),"D) 시간대");ok(t.includes("매일 1900~2200Z"),"공역 매일 시간");
 const u=x=>new Date(x).toISOString(),d8=x=>u(x).slice(2,10).replace(/-/g,"."),hm=x=>u(x).slice(11,16).replace(":",""),a=s(now+H)*1e3,z=s(now+2*H)*1e3;ok(t.includes(d8(a)+" "+hm(a)+"~"+(d8(z)===d8(a)?"":d8(z)+" ")+hm(z)+"Z"),"공역 시간 "+(t.match(/P0002.*/)||[])[0]);
 for(const id of ["auto:RKPK:A0001/26","auto:RJJJ:P0001/26"]){await p.evaluate(i=>zoomAuto(i),id);ok(!/KST/.test(await p.textContent("#zoom .zm"))&&/Z/.test(await p.textContent("#zoom .zm")),"원문 창 시간 "+id);await p.keyboard.press("Escape")}
 ok(await p.evaluate(()=>/ KST$/.test(firWhen(FIRHIT.hits[0],Date.now()))&&/KST\)$/.test(fmtD("2026-12-31T04:00"))),"Map·다른 화면의 KST가 바뀜");
 /* 2. 받은 뒤 새로 고침 실패: 숙지 기록을 못 받아도 목록 유지 */
 await p.evaluate(async()=>{await supaComment("ack:auto:RKPK:A0001/26","숙지함")});ok(!/A0001\/26/.test(await body()),"숙지 처리");
 for(const f of ["comments","entries"]){await p.evaluate(async f=>{window.__fail=f;await supaLoad()},f);const t=await body();ok(!/A0001\/26/.test(t)&&/A0002\/26/.test(t)&&/메일 노탐/.test(t)&&/새로 불러오지 못해 \d{4}Z에/.test(t),"새로 고침 실패("+f+") 때 목록이 바뀌거나 안내 없음")}
 await p.evaluate(async()=>{window.__fail="";await supaLoad()});ok(!/새로 불러오지 못해/.test(await body()),"다시 받았는데 안내가 남음");
 /* 로그아웃 */
 await p.evaluate(()=>supaLogout("local"));await p.waitForTimeout(100);ok(/로그인하면 표시됩니다/.test(await body())&&!/A0002/.test(await body()),"로그아웃 화면 "+(await body()).slice(0,60));
 await p.fill("#lg-email","a@b.c");await p.fill("#lg-pw","x");await p.click("#loginform button[type=submit]");await p.waitForTimeout(400);ok(/A0002\/26/.test(await body()),"다시 로그인");await p.context().close()}
/* 3. 처음부터 실패, 응답 없음, 파일만 응답 없음 */
for(const f of ["entries","comments","settings"]){const {p,body}=await open({fail:f});ok(/불러오지 못했습니다/.test(await body())&&!!(await p.$("#boot-re")),"처음부터 실패("+f+") "+(await body()).slice(0,80));
 if(f==="entries"){await p.addInitScript(()=>{window.__fail=""});await p.click("#boot-re");await p.waitForTimeout(700);ok(/A0001\/26/.test(await body()),"다시 불러오기 단추")}await p.context().close()}
{const {p,body}=await open({hold:true,clock:true});ok(wait(await body()),"응답 없음 처음");await p.clock.fastForward(16e3);ok(/응답이 너무 늦습니다/.test(await body())&&!!(await p.$("#boot-re")),"응답이 없는데 계속 불러오는 중");
 await p.evaluate(()=>{window.__hold=false});await p.clock.runFor(200);await p.waitForTimeout(200);ok(/A0001\/26/.test(await body()),"늦게라도 오면 목록");await p.context().close()}
{const {p,body}=await open({files:false,clock:true});ok(wait(await body()),"파일 대기");await p.clock.fastForward(16e3);const t=await body();ok(/메일 노탐/.test(t)&&/수집 자료 2개를 읽지 못해/.test(t),"파일이 안 올 때 나머지와 안내 "+t.slice(0,100));await p.context().close()}
/* 4. 폰 메뉴: 접으면 한 줄, 펼치면 모두 보이고 고르면 접힘. PC에는 단추 없음 */
for(const w of [320,375,414,760]){const {p}=await open({w,h:740});const box=()=>p.evaluate(()=>({h:$("#side").offsetHeight,n:[...document.querySelectorAll("#side .nav[data-menu]")].filter(x=>x.offsetParent).length,x:document.documentElement.scrollWidth-innerWidth,ex:$("#navbtn").getAttribute("aria-expanded")}));
 let v=await box();ok(v.h<=70&&v.n===0&&v.x<=0&&v.ex==="false","접힌 메뉴 "+w+" "+JSON.stringify(v));await p.click("#navbtn");v=await box();ok(v.n===11&&v.x<=0&&v.ex==="true","펼친 메뉴 "+w+" "+JSON.stringify(v));
 await p.evaluate(()=>keep(render));ok((await box()).n===11,"다시 그리면 접힘 "+w);await p.click('#side [data-menu="aip"]');v=await box();ok(v.n===0&&await p.evaluate(()=>state.menu)==="aip","고른 뒤 안 접힘 "+w);
 await p.click("#navbtn");await p.keyboard.press("Escape");ok((await box()).n===0,"Esc로 안 접힘 "+w);await p.context().close()}
{const {p}=await open({w:1300});ok(await p.evaluate(()=>!$("#navbtn").offsetParent&&[...document.querySelectorAll("#side .nav[data-menu]")].every(x=>x.offsetParent)),"PC 메뉴가 바뀜");await p.context().close()}
await b.close();console.log("첫 화면·시간·폰 메뉴 점검 실패",bad.length,errs);bad.forEach(x=>console.log(" ✗",x));process.exit(bad.length||errs.length?1:0)})();
