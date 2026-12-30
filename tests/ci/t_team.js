/* 팀 공용 계정: 허용한 메뉴만 열리고, 모든 단추를 눌러도 쓰기가 한 번도 나가지 않고, Check 캡처 올리기만 되는지. 실행: node tests/ci/t_team.js */
const open=require('./live.js');const now=new Date().toISOString(),iso=h=>new Date(Date.now()+h*3600e3).toISOString().slice(0,10);
const px="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==";
const e=(id,type,data)=>({id,type,data,created_at:now,updated_at:now}),it=(flt,text,o)=>Object.assign({flt:[flt],rt:"PUS → KIX",text},o);
const T=Math.floor(Date.now()/1000),D={src:now.slice(0,16)+"Z",nav:true,at:T-600,locs:["RKRR","RJJJ"],apts:["RKPK","RJBB","RJGG"],stale:[],unread:["RJJJ P9/26"],routes:[{d:"RKPK",a:"RJBB",n:"J01",main:true,pts:[["RKPK",35.2,128.9],["RJBB",34.4,135.2]],lack:[],old:[]}],
 areas:[{l:"RJJJ",n:"P0001/26",k:"stop",lv:[0,999],to:"2099-01-01T00:00",est:false,win:[[T-3600,T+36000]],hit:[0],near:{},s:[["c",[35,132],20]]}]};
const seed={entries:[e("n1","notam",{title:"메일 노탐 제목",no:"A9001/26",body:"메일 노탐 본문",apts:["RJBB"],from:iso(-48),to:iso(240)}),e("c1","notice",{title:"메일 공지 제목",body:"공지 본문",apts:["RJBB"],date:iso(-48)}),e("a1","altn",{title:"교체 정보",body:"운영시간",apts:["RJGG"]}),
  e("t1","todo",{title:"비밀 업무"}),e("g1","guide",{title:"비밀 절차",body:"비밀"}),e("s1","notice",{owner:"__sys__",no:"JPP",title:"비밀 시스템"}),e("i1","notice",{owner:"__irr__",no:"x",title:"비밀 보고서",body:"비밀"}),e("m1","todo",{owner:"__memo__",title:"메모장",body:"비밀 메모"}),e("k1","notice",{owner:"__xrule__",img:"-",body:"{}"}),
  e("f1","notice",{owner:"__firmap__",img:"-",body:JSON.stringify(D)}),e("p1","notice",{owner:"__fpl__",img:"",no:"RKPK-RJBB",body:JSON.stringify({out:"J01 AAAAA BBBBB",in:""})}),e("x1","notice",{owner:"__xchk__",batch:"b1",title:"내 캡처",w:900,h:500,thumb:px,img:px}),
  e("r1","notice",{owner:"__xres__",img:"-",batch:"b1",state:"done",shots:1,upAt:now,startAt:now,doneAt:now,ack:{"notam:0":true},res:{flights:2,list:[{flt:"101",rt:"PUS → KIX"},{flt:"103",rt:"PUS → KIX"}],wx:[],first:[it("101","교체공항 빈칸")],notam:[it("103","활주로 폐쇄",{apt:"RJBB",no:"A9001/26",eid:"n1",src:"메일 정리"})],check:[]}})],
 comments:[{id:"c9",rec:"n1",text:"담당 코멘트",created_at:now},{id:"c8",rec:"chk:zz",text:"확인함",created_at:now}],settings:[{owner:"u-test",routes:[{name:"PUS/KIX",dep:"RKPK",arr:"RJBB",firs:["RKRR","RJJJ"],altns:["RJGG"]}]}]};
(async()=>{const {b,p,errs}=await open({seed,team:true,w:1300});p.setDefaultTimeout(5000);const fails=[],ok=(c,m)=>{if(!c)fails.push(m)},w=ms=>p.waitForTimeout(ms||150);
 const M=["home","check","map","aip","snow","settings","help"];
 ok(await p.evaluate(()=>TEAM&&!canWrite),"팀 계정으로 알아보지 못함");
 ok(await p.evaluate(()=>[...document.querySelectorAll("#side [data-menu]")].map(x=>x.dataset.menu).join())===M.join(),"사이드바 메뉴 "+await p.evaluate(()=>$("#side").textContent));
 ok(await p.evaluate(()=>!$("#gq")&&!$("#logoutall")&&!!$("#logout")&&!$("#side a[href^=tracker]")&&!$("#chkbtn")),"전체 검색·모든 기기 로그아웃·트래커·점검이 남아 있음");
 for(const m of ["todo","plan","sys","irreg"]){await p.evaluate(x=>go(x),m);await w(50);ok(await p.evaluate(()=>state.menu==="home"&&/^Dashboard/.test($("#crumb").textContent)),"막힌 메뉴가 열림 "+m)}
 await p.evaluate(()=>{go("settings")});await p.dblclick("#st-list .st-b");ok(await p.evaluate(()=>/PUS\/KIX/.test($("#st-list").textContent)&&/NGO/.test($(".st-det").textContent)&&($("[data-st=cross]").click(),/J01\s*AAAAA BBBBB/.test($(".st-det").textContent))&&!/노선 추가|수정(?!은 담당자)|저장해야|가져오기/.test($("#body").textContent)),"Settings 보기 "+await p.evaluate(()=>$("#body").textContent.slice(0,300)));await p.evaluate(()=>go("home"));
 await p.evaluate(()=>{location.hash="#irreg"});await w();ok(await p.evaluate(()=>state.menu)==="home","주소로 Abnormal이 열림");
 ok(await p.evaluate(()=>/메일 노탐 제목/.test($("#body").textContent)&&/담당 코멘트/.test($("#body").textContent)),"대시보드에 항목이나 코멘트가 없음");
 await p.evaluate(()=>{HOMETAB="JP";render()});await p.click('[data-eopen="n1"]');await w();ok(/메일 노탐 본문/.test(await p.textContent("#zoom")),"메일 노탐 내용이 안 열림");await p.keyboard.press("Escape");
 /* 메뉴마다 보이는 단추를 모두 한 번씩 눌러 봄 */
 let n=0;for(const m of M){const done=new Set();await p.evaluate(m=>go(m),m);await w(800);for(let i=0;i<400;i++){await p.evaluate(m=>{const z=$("#zoom");if(z)z.remove();if(state.menu!==m)go(m)},m);
   const k=await p.evaluate(done=>{for(const t of document.querySelectorAll("#view button,#view summary")){if(!t.offsetParent||t.disabled)continue;const a=[...t.attributes].filter(x=>/^data-|^id$/.test(x.name)).map(x=>x.name+"="+x.value).join("|")||t.textContent.slice(0,40);if(done.includes(a))continue;t.click();return a}return null},[...done]);
   if(k==null)break;done.add(k);n++;await w(15);
   const bad=await p.evaluate(()=>{const t=document.body.innerText;return (!TEAM_MENUS.includes(state.menu)?"메뉴 "+state.menu:"")+(/비밀/.test(t)?" 막힌 자료":"")+([...document.querySelectorAll("#view [data-aack],#view [data-aedit],#view [data-ncmt],#view [data-anew],#view [data-xack],#view [data-xall],#view [data-xdel],#zoom [data-xzdel],#xchk-delall,.cform,#eform,.aform,#impfile,.st-det input,.st-det textarea,.st-det button:not([data-st=close]):not([data-st=cross]),.st-sw,[data-st=add],#st-back")].length?" 수정 단추":"")});if(bad)fails.push(m+" "+k+": "+bad)}
   ok(done.size>0,"누를 것이 없음 "+m)}
 await p.evaluate(()=>{go("check");XRES.forEach(r=>xByFlight(r).forEach(o=>xOpenSet(r).add(o.f)));render()});await w();ok(await p.evaluate(()=>/✓ 확인함/.test($("#body").textContent)&&XR_NODE.hidden),"확인 표시가 안 보이거나 검수 기준이 보임");
 ok(await p.evaluate(()=>{go("help");return !/숙지하기|검수 기준/.test($("#body").textContent)}),"도움말에 쓸 수 없는 기능이 있음");
 await p.click('#side [data-menu="snow"]');await p.fill("#snow-in","(0000/26 NOTAMN\nQ)RJJJ/QMRXX/IV/NBO/A/000/999/4247N14142E005\nA)RJCC B)2612160535 C)2612161335\nE)SNOWTAM\n12160530 01L 5/3/3 100/100/100 NR/03/03 WET/SLUSH/SLUSH)");await w();
 ok(await p.evaluate(()=>/^SNOWTAM/.test($("#crumb").textContent)&&document.querySelectorAll("#body .snow-card").length===1&&/RJCC/.test($("#body").textContent)&&/RWY 01L/.test($("#body").textContent)&&!$("#segslot")),"SNOWTAM 풀이 "+await p.evaluate(()=>$("#body").textContent.slice(0,200)));
 await p.evaluate(()=>go("check"));
 const png=await p.evaluate(()=>{const c=document.createElement("canvas");c.width=900;c.height=500;const g=c.getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,900,500);g.fillStyle="#000";g.font="14px sans-serif";for(let y=20;y<500;y+=18)g.fillText("BX 9836 ICN-HKG RTE ICNHKG1 ALTN VMMC EXTRA 2300 EP BX 9836 ICN-HKG RTE",10,y);return c.toDataURL("image/png").split(",")[1]});
 await p.setInputFiles("#xchk-file",[{name:"team.png",mimeType:"image/png",buffer:Buffer.from(png,"base64")}]);await w(1000);
 ok(await p.evaluate(()=>/1장 올렸습니다/.test(XCHK_MSG)&&XCHK.length===2&&!!document.querySelector("[data-xgrp]")),"팀 계정 캡처 올리기 "+await p.evaluate(()=>XCHK_MSG));
 const wr=await p.evaluate(()=>window.__writes);ok(!wr.length,"쓰기를 보냄 "+wr.join());
 await p.click("#logout");await w();ok(await p.evaluate(()=>!TEAM&&!!$("#loginform")&&!ENTRIES.length&&localStorage.getItem("snow-last")===null&&state.snowText===null),"로그아웃 뒤 상태");
 ok(!errs.length,"오류 "+errs.join(" / "));await b.close();console.log(fails.length?"실패 "+fails.length+"\n"+fails.join("\n"):"팀 계정 검사 통과 (단추 "+n+"개)");process.exit(fails.length?1:0)})();
