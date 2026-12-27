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
