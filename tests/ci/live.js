/* supa 모드 실제 코드 경로 점검: index.html을 로컬 http로 열고, supabase.js만 가짜로 바꿔 끼움. 데이터는 저장소 data/ 그대로 */
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const ROOT=process.env.ROOT||path.resolve(__dirname,'../..');const FAKE=fs.readFileSync(__dirname+'/fake-supabase.js','utf8');
module.exports=async function open(opts={}){const b=await chromium.launch();const ctx=await b.newContext({viewport:{width:opts.w||1440,height:900}});
  await ctx.route('**/*',async r=>{const u=new URL(r.request().url());if(u.hostname!=='ops.test')return r.abort();
    let p=decodeURIComponent(u.pathname.replace(/^\/ops-board\/?/,''))||'index.html';
    if(p==='supabase.js')return r.fulfill({body:FAKE,contentType:'application/javascript'});
    const f=path.join(ROOT,p);if(!fs.existsSync(f))return r.fulfill({status:404,body:'nf'});
    r.fulfill({body:fs.readFileSync(f),contentType:p.endsWith('.json')?'application/json':p.endsWith('.js')?'application/javascript':'text/html'})});
  const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  if(opts.team)await p.addInitScript(()=>{window.__TEAM=true});
  if(opts.seed)await p.addInitScript(s=>{if(!localStorage.getItem('fake-supa-db'))localStorage.setItem('fake-supa-db',s)},JSON.stringify(opts.seed));
  await p.goto('http://ops.test/ops-board/');await p.waitForTimeout(2500);
  return {b,p,errs}};
/* 노선 창의 교체공항을 v(띄어쓰기로 구분)로 맞춤: 모두 삭제한 뒤 추가 칸에 넣음. altsNow는 지금 보이는 교체공항(3레터) */
const leg=f=>f==="altns"?"out":"in";
/* 창을 연 채로 노선("r")·항로("p") 메뉴를 바꿈(입력은 그대로) */
const tab=module.exports.tab=(p,v)=>p.evaluate(v=>{const o=RS.tab;if(o!==v){RS.tab=v;stDraw()}return o},v);
module.exports.alts=async(p,f,v)=>{const k=leg(f),was=await tab(p,"r");for(let b;b=await p.$(`[data-st="adel"][data-leg="${k}"]`);)await b.click();await p.fill(`[data-sa="${k}"]`,v);if(v)await p.click(`[data-st="aadd"][data-leg="${k}"]`);await tab(p,was)};
module.exports.altsNow=(p,f)=>p.evaluate(f=>codesOf(RS.drafts[RS.open][f]).join(" "),f);
