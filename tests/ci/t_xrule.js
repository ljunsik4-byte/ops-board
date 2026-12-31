// Check 탭 검수 기준: 기본값이 미니PC 코드와 같은지, 고치기·추가·저장·되돌리기·겹쳐 저장 막기, 다시 그려도 입력이 남는지
const open=require('./live.js'),{execFileSync}=require('child_process'),path=require('path');(async()=>{
const o=await open({w:1300,seed:{entries:[],comments:[],settings:[]}});const b=o.b,p=o.p,er=o.errs;p.setDefaultTimeout(5000);const fails=[];const ok=(c,m)=>{if(!c)fails.push(m)};
const py=(code,arg)=>JSON.parse(execFileSync("python3",["-B","-c","import sys,json;sys.path.insert(0,sys.argv[1]);import chk_rule as R;"+code,path.join(__dirname,"../../nuc/ops_check"),arg||""],{encoding:"utf8"}));
const site=await p.evaluate(()=>({num:Object.fromEntries(XR_NUM.map(x=>[x[1],x.slice(4)])),sw:XR_SW.map(x=>x[1]).sort(),cur:XR_CUR,add:[XR_ADD,XR_LEN]}));
const nuc=py("print(json.dumps({'num':{k:v[:3] for k,v in R.NUM.items()},'sw':sorted(R.SWITCH),'cur':R.CURFEW,'add':[R.MAX_ADD,R.MAX_LEN]}))");
const sort=x=>JSON.stringify({...x,num:Object.entries(x.num).sort()});ok(sort(site)===sort({num:nuc.num,sw:nuc.sw,cur:nuc.cur,add:nuc.add}),"사이트와 미니PC의 기본값이 다름 "+sort(site)+" / "+sort(nuc));
const db=()=>p.evaluate(()=>(JSON.parse(localStorage.getItem("fake-supa-db")).entries||[]).filter(r=>r.data.owner==="__xrule__"));
const msg=()=>p.evaluate(()=>document.querySelector("#xr-msg").textContent),val=k=>p.inputValue('[data-xrn="'+k+'"]');
await p.click('#side [data-menu="check"]');await p.waitForTimeout(300);
ok(await p.evaluate(()=>{const x=document.querySelector("#xr-box");return x&&!x.open&&/기본값/.test(x.querySelector("summary").textContent)}),"기준 상자가 접혀 있지 않거나 기본값 표시 없음");
await p.click("#xr-box>summary");ok(await p.evaluate(()=>document.querySelectorAll("#xrule .xrs").length===4&&document.querySelectorAll("#xrule .xrf li").length>10),"기준 네 묶음이 안 보임");
// 잘못된 값은 저장하지 않음
await p.fill('[data-xrn="VIS_M"]',"abc");await p.click("#xr-save");ok(/숫자로/.test(await msg())&&(await db()).length===0,"잘못된 숫자를 저장함");
await p.fill('[data-xrn="VIS_M"]',"1,500");await p.fill("[data-xrcur]","PUS 1400-2100\nRKSS 25");await p.click("#xr-save");ok(/커퓨/.test(await msg())&&(await db()).length===0,"잘못된 커퓨를 저장함");
await p.fill("[data-xrcur]","PUS 1400-2100\nVTCC 1900-2300 교체가능\nBKI 1845-2115z  화수  폐쇄");await p.uncheck('[data-xrs="altdiff"]');
await p.click('[data-xradd="check"]');ok(await p.evaluate(()=>document.activeElement.dataset.xra==="0"),"추가한 칸에 커서가 없음");await p.keyboard.type("CTS 편은 EXTRA");
// 입력하는 중에 화면이 다시 그려져도 커서와 글자가 남음
await p.evaluate(()=>{XCHK_SIG="x";return xchkLoad()});await p.evaluate(()=>render());await p.keyboard.type(" 4000 미만이면 알려줘");
ok(await p.inputValue('[data-xra="0"]')==="CTS 편은 EXTRA 4000 미만이면 알려줘"&&await val("VIS_M")==="1,500"&&await p.evaluate(()=>document.querySelector("#xr-box").open&&/저장 안 됨/.test(document.querySelector("#xr-dirty").textContent)),"다시 그릴 때 입력이 사라짐");
await p.click('[data-xradd="first"]');await p.keyboard.type("<b>첫째</b>");await p.click('[data-xradd="notam"]');
await p.click("#xr-save");await p.waitForTimeout(300);let d=await db();
ok(d.length===1&&d[0].type==="notice"&&d[0].data.img==="-"&&d[0].data.body===JSON.stringify({num:{VIS_M:1500},off:["altdiff"],curfew:"RKPK 1400-2100\nVTCC 1900-2300 교체가능\nWBKK 1845-2115 화수 폐쇄",add:[{k:"first",t:"<b>첫째</b>"},{k:"check",t:"CTS 편은 EXTRA 4000 미만이면 알려줘"}]}),"저장 내용 이상 "+JSON.stringify(d));
ok(/저장했습니다/.test(await msg())&&await p.evaluate(()=>/저장 · 내가 추가한 기준 2개/.test(document.querySelector("#xr-box summary").textContent)&&!document.querySelector("#xrule .xrs b b")&&[...document.querySelectorAll(".xra>b")].map(x=>x.textContent).join()==="내 기준 1번,내 기준 2번"),"저장 뒤 표시 이상");
if(d[0]){const r=py("r=R.read(sys.argv[2]);print(json.dumps({'v':r['num']['VIS_M'],'off':sorted(r['off']),'c':r['curfew'],'alt':sorted(r['curfew_alt']),'day':sorted(r['curfew_days']['WBKK']),'shut':sorted(r['curfew_shut']),'add':r['add'],'note':r['note']}))",d[0].data.body);
  ok(r.v===1500&&r.off[0]==="altdiff"&&r.c.VTCC[0]===1900&&r.alt[0]==="VTCC"&&r.alt.length===1&&r.day.join()==="1,2"&&r.shut.join()==="WBKK"&&r.add.length===2&&!r.note.length,"미니PC가 저장한 기준을 다르게 읽음 "+JSON.stringify(r))}
ok(await p.evaluate(()=>!ENTRIES.some(e=>e.owner==="__xrule__")),"기준이 일반 항목에 섞임");
await p.click("#xr-save");ok(/바뀐 내용이 없/.test(await msg())&&(await db()).length===1,"바뀐 것 없이 또 저장함");
// 새로고침 뒤에도 남고, 고친 것 취소·기본값·이전 기준
await p.evaluate(()=>{XR_D=null;XRULE=null;return xchkLoad()});ok(await val("VIS_M")==="1500","저장한 값이 다시 안 보임");
await p.fill('[data-xrn="VIS_M"]',"900");await p.click("#xr-undo");ok(await val("VIS_M")==="1500"&&!(await p.isVisible("#xr-undo")),"고친 것 취소 안 됨");
await p.click("#xr-def");ok(await val("VIS_M")==="3200"&&(await p.$$("[data-xra]")).length===2,"기본값으로 바꿀 때 추가한 기준이 지워지거나 값이 안 바뀜");
// 쉬는 EPLD: 화면에 안 보이고, 저장해 둔 값은 기본값으로 되돌려도 그대로
ok(await p.evaluate(()=>{const h=document.querySelector("#xrule").textContent;if(/EPLD|성인|EXTRA 부족/.test(h)||!/DISC 부족/.test(h))return false;const s=XR_D;XR_D=xrDraft('{"num":{"EPLD_LOW":4000,"VIS_M":900},"off":["epld","visdrop"]}');document.querySelector("#xr-def").click();const r=xrBody(XR_D).body;XR_D=s;xrDraw();return r==='{"num":{"EPLD_LOW":4000},"off":["epld"]}'}),"쉬는 EPLD가 보이거나 저장한 값이 사라짐");
// 다른 화면에서 먼저 저장했으면 한 번 막음
await p.evaluate(()=>new Promise(r=>setTimeout(r,5)).then(()=>sb.from("entries").insert({type:"notice",data:{owner:"__xrule__",img:"-",body:'{"num":{"VIS_M":2000}}'}})));
await p.click("#xr-save");await p.waitForTimeout(200);ok(/다른 화면/.test(await msg())&&(await db()).length===2,"다른 화면의 저장을 덮음");
await p.click("#xr-save");await p.waitForTimeout(300);d=await db();ok(d.length===3&&/첫째/.test(d[2].data.body)&&!/VIS_M/.test(d[2].data.body),"두 번째 누름에 저장 안 됨");
ok(await p.evaluate(()=>document.querySelectorAll("#xr-old option").length)===3,"이전 기준 목록 이상");await p.selectOption("#xr-old",{index:1});ok(await val("VIS_M")==="2000"&&(await db()).length===3,"이전 기준 불러오기 이상");
// 추가한 기준 삭제, 20개까지만 보관
await p.click("#xr-undo");await p.click('[data-xrdel="0"]');await p.click("#xr-save");await p.waitForTimeout(300);ok(!/첫째/.test((await db()).pop().data.body),"추가한 기준 삭제 안 됨");
for(let i=0;i<19;i++){await p.evaluate(v=>{XR_D.num.VIS_M=String(v);return xrSave()},100+i);await p.waitForTimeout(4)}d=await db();ok(d.length===20&&/118/.test(d[19].data.body),"이전 기준 정리 이상 "+d.length);
// 저장 실패: 고친 내용이 남음
await p.fill('[data-xrn="CEIL_FT"]',"700");await p.evaluate(()=>{window.__f=sb.from;sb.from=()=>{throw new Error("x")}});await p.click("#xr-save");ok(/저장하지 못했/.test(await msg())&&await val("CEIL_FT")==="700","저장 실패 처리 이상");await p.evaluate(()=>{sb.from=window.__f});
// 대시보드의 커퓨 표시: 저장된 기준을 다시 읽어 공항 칸과 그 칸의 교체공항에, 저장한 적이 없으면 기본값, 못 읽으면 알림, 팀 계정은 표시 안 함
{const cell=()=>p.evaluate(()=>{const o={};document.querySelectorAll("#body .wrow .rn").forEach(e=>{const m=/\b([A-Z]{4})\b/.exec(e.textContent);if(m)o[m[1]]=[...e.querySelectorAll(".rdef")].map(x=>x.textContent).join("|")+"/"+[...e.querySelectorAll("small")].map(x=>x.textContent).join("|")});return o});
 const put=body=>p.evaluate(async b=>{const d=JSON.parse(localStorage.getItem("fake-supa-db"));d.entries=d.entries.filter(r=>r.data.owner!=="__xrule__");if(b)d.entries.push({id:"cur1",type:"notice",data:{owner:"__xrule__",img:"-",body:b},created_at:new Date().toISOString()});
   ["RJBB","WBKK","RKPK"].forEach((c,i)=>{if(!d.entries.some(r=>r.id==="cc"+i))d.entries.push({id:"cc"+i,type:"notice",data:{title:"커퓨 시험 "+c,apts:[c],date:"2026-01-01"},created_at:new Date().toISOString()})});
   d.settings=[{owner:"u-test",routes:[{name:"PUS/KIX",dep:"RKPK",arr:"RJBB",firs:["RKRR"],altns:["RJOT","RJFF","RJGG"],altnsIn:["RKSS"]},{name:"PUS/BKI",dep:"RKPK",arr:"WBKK",firs:["RKRR"],altns:[]}]}];localStorage.setItem("fake-supa-db",JSON.stringify(d));await supaLoad();go("home")},body);
 await put(JSON.stringify({curfew:"RJBB 0100-0200\nRJOT 1301-2159\nRJFF 1300-2200 교체가능\nWBKK 1845-2115 화수 폐쇄"}));await p.waitForTimeout(200);let c=await cell();
 ok(/커퓨 0100~0200Z/.test(c.RJBB)&&/TAK 커퓨 1301~2159Z/.test(c.RJBB)&&!/FUK 커퓨|NGO 커퓨/.test(c.RJBB),"공항·교체공항 커퓨 "+c.RJBB);ok(/활주로 폐쇄 화·수 1845~2115Z/.test(c.WBKK),"정기 폐쇄 "+c.WBKK);ok(c.RKPK===undefined||!/커퓨/.test(c.RKPK),"저장값에 없는 공항 "+c.RKPK);
 await p.evaluate(()=>{window.__f=sb.from;sb.from=t=>{const q=window.__f(t),e=q.eq;q.eq=function(k,v){if(v==="__xrule__")throw new Error("x");return e.call(this,k,v)};return q};return supaLoad()});ok(/커퓨 시간을 새로 불러오지 못했습니다/.test(await p.textContent("#body"))&&/0100~0200Z/.test((await cell()).RJBB),"조회 실패 처리");await p.evaluate(()=>{sb.from=window.__f});
 await put("");await p.waitForTimeout(200);c=await cell();ok(!/커퓨/.test(c.RJBB)&&/활주로 폐쇄 화·수/.test(c.WBKK)&&!/불러오지 못/.test(await p.textContent("#body")),"기본값 "+JSON.stringify(c));
 ok(await p.evaluate(()=>{TEAM=true;const r=curOf("WBKK")===""&&!curAlts("교체 GMP").length;TEAM=false;return r}),"팀 계정에 표시됨");
 if(process.argv[2]){await p.setViewportSize({width:1300,height:900});await p.screenshot({path:process.argv[2]+"-home.png"})}}
// 결과에 쓴 기준과 내 기준 항목 표시
ok(await p.evaluate(()=>{const h=xResHTML({shots:[],at:Date.now(),r:xresNorm({id:"r",data:{batch:"b",state:"done",res:{flights:1,rule:"12.24 10:30 KST에 저장한 기준",check:[{flt:["101"],text:"내 기준 1번: EXTRA 1500"},{flt:["102"],text:"EPLD 1000로 승객 무게보다 큽니다"},{flt:["103"],text:"EXTRA 1200, 2000 미만(CD EP 기본)"}],wx:[{flt:["104"],rt:"목적공항 RJFF",src:"TAF·METAR",text:"예보 27일 0100Z~27일 0300Z 눈. DISC 부족: EXTRA 1500"}]}}})});return /12\.24 10:30 KST에 저장한 기준/.test(h)&&/내 기준 1번/.test(h)&&!/EPLD/.test(h)&&!/EXTRA 1200/.test(h)&&/DISC 부족/.test(h)}),"결과에 기준 표시 이상");
await p.setViewportSize({width:390,height:800});ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),"좁은 화면에서 옆으로 넘침");
console.log("t_xrule 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));console.log("errors",er);
if(process.argv[2]){await p.evaluate(()=>go("check"));await p.click("#xr-undo");await p.click("[data-xradd=check]");await p.evaluate(()=>scrollTo(0,0));await p.screenshot({path:process.argv[2]+"-m.png",fullPage:true});await p.setViewportSize({width:1300,height:900});await p.screenshot({path:process.argv[2]+".png",fullPage:true})}
await b.close();process.exit(fails.length||er.length?1:0)})();
