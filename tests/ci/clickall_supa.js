// 대시보드의 클릭 가능한 모든 항목을 눌러서 이동·강조가 되는지 전수 점검
const open=require('./live.js');(async()=>{const file='website(supa)';const o=await open({w:1300});const b=o.b,p=o.p,er=o.errs;
const home=async()=>{await p.evaluate(()=>{state.q.home="";go("home");document.querySelectorAll("#view details").forEach(d=>d.open=true)});await p.waitForTimeout(60)};
await home();
const targets=await p.evaluate(()=>[...document.querySelectorAll("#view [data-goapt],#view [data-aipq],#view [data-eopen],#view [data-nzoom]")].map(el=>({k:el.dataset.nzoom?"nzoom":el.dataset.aipq?"aipq":el.dataset.eopen?"eopen":"goapt",v:el.dataset.nzoom||el.dataset.aipq||el.dataset.eopen||el.dataset.goapt,txt:el.textContent.trim().slice(0,40)})));
const fails=[];let n=0;
for(const t of targets){await home();const sel='#view [data-'+t.k+'="'+t.v.replace(/"/g,'\\"')+'"]';await p.evaluate(s=>{const e=document.querySelector(s),r=e&&e.closest("div.region");if(r&&r.hidden)document.querySelector('[data-rtab="'+r.dataset.region+'"]').click()},sel);const el=await p.$(sel);if(!el){fails.push([t,"버튼 없음"]);continue}
  await el.click();await p.waitForTimeout(t.k==="goapt"?60:120);n++;
  const res=await p.evaluate(t=>{const v=document.getElementById("view");
    if(t.k==="nzoom"){const z=document.getElementById("zoom");if(!z)return "원문 창 안 열림";const ok=z.textContent.includes(t.v.split(":")[2]);z.remove();return ok?"":"다른 NOTAM 원문"}
    if(t.k==="aipq"){const r=document.getElementById("r-"+t.v);if(!r)return "AIP 건 안 보임 (메뉴 "+state.menu+", 검색 "+state.q.aip+")";const b=r.getBoundingClientRect();return (b.bottom>0&&b.top<innerHeight)?"":"화면 밖"}
    if(t.k==="eopen"){const tr=document.querySelector('tr[data-open="'+CSS.escape(t.v)+'"]');if(!tr)return "항목 행 없음 (메뉴 "+state.menu+"/"+state.planView+")";const b=tr.getBoundingClientRect();return (b.bottom>0&&b.top<innerHeight)?"":"화면 밖"}
    const shown=v.querySelectorAll("article.rec, .tbl tbody tr[data-open]").length;return shown?"":"결과 0건 (메뉴 "+state.menu+", 검색 "+(state.menu==="aip"?state.q.aip:state.q.plan)+")"},t);
  if(res)fails.push([t,res])}
console.log(file,"클릭",n,"개, 실패",fails.length);fails.forEach(f=>console.log(" ✗",f[0].k,f[0].v,f[0].txt,"→",f[1]));console.log("errors",er);await b.close();process.exit(fails.length||er.length?1:0)})();
