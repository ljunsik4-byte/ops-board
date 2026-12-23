// 크로스체크 캡처: 올리기(파일·붙여넣기)·원본 해상도 유지·일반 목록에서 제외·원본 보기·삭제 점검
const open=require('./live.js');(async()=>{
const seed={entries:[{id:"n1",type:"notam",data:{title:"TEST NOTAM",apts:["RKPK"],from:"2026-12-01",to:"2027-01-31"},created_at:"2026-12-01T00:00:00Z",updated_at:"2026-12-01T00:00:00Z"}],comments:[],settings:[]};
const o=await open({w:1300,seed});const b=o.b,p=o.p,er=o.errs;const fails=[];const ok=(c,m)=>{if(!c)fails.push(m)};
await p.evaluate(()=>go("home"));await p.waitForTimeout(200);
ok(await p.evaluate(()=>{const k=[...document.querySelectorAll("#view .kpis .kpi")];return k.length===5&&k[4].dataset.xchk==="1"&&/CHK/.test(k[4].textContent)}),"KPI 맨 오른쪽에 CHK 카드 없음");
await p.click('#view [data-xchk]');await p.waitForTimeout(200);ok(await p.$("#xpanel #xchk"),"CHK 눌러도 캡처 창이 안 열림");
// 원본 크기 PNG 만들기(글자 있는 2400x1300)
const png=await p.evaluate(()=>{const c=document.createElement("canvas");c.width=2400;c.height=1300;const g=c.getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,2400,1300);g.fillStyle="#000";g.font="14px sans-serif";for(let y=20;y<1300;y+=18)g.fillText("BX 9836 ICN-HKG RTE ICNHKG1 ALTN VMMC EXTRA 2300 EP "+y,10,y);return c.toDataURL("image/png").split(",")[1]});
const buf=Buffer.from(png,"base64");
await p.setInputFiles("#xchk-file",[{name:"ifocs1.png",mimeType:"image/png",buffer:buf},{name:"note.txt",mimeType:"text/plain",buffer:Buffer.from("x")}]);
await p.waitForTimeout(1500);
let st=await p.evaluate(()=>({n:XCHK.length,msg:XCHK_MSG,ent:ENTRIES.filter(e=>e.owner==="__xchk__").length,notam:ENTRIES.filter(e=>e.type==="notam").length,items:document.querySelectorAll("#xchk [data-xopen]").length}));
ok(st.n===1&&st.items===1,"업로드 1장이 목록에 안 보임 "+JSON.stringify(st));
ok(/1장 올렸습니다/.test(st.msg)&&/이미지가 아닙니다/.test(st.msg),"결과 문구 이상: "+st.msg);
ok(st.ent===0,"캡처가 일반 항목(ENTRIES)에 섞임");ok(st.notam===1,"일반 NOTAM이 사라짐");
const raw=await p.evaluate(()=>JSON.parse(localStorage.getItem("fake-supa-db")).entries.find(r=>r.data.owner==="__xchk__").data);
ok(raw.img==="data:image/png;base64,"+png,"원본 PNG가 그대로 저장되지 않음");ok(raw.w===2400&&raw.h===1300,"해상도 기록 틀림");
ok(await p.evaluate(()=>/1장/.test(document.querySelector("#view [data-xchk]").textContent)),"CHK 카드 장수 표시 안 바뀜");
await p.keyboard.press("Escape");await p.waitForTimeout(100);ok(!(await p.$("#xpanel")),"Esc로 캡처 창 안 닫힘");
// 붙여넣기(대시보드에서 바로 → 창이 열리며 올라감)
await p.evaluate(b64=>{const bin=atob(b64),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);const dt=new DataTransfer();dt.items.add(new File([u],"image.png",{type:"image/png"}));document.activeElement&&document.activeElement.blur();document.dispatchEvent(new ClipboardEvent("paste",{clipboardData:dt,bubbles:true}))},png);
await p.waitForTimeout(1500);
st=await p.evaluate(()=>({n:XCHK.length,t:XCHK.map(x=>x.title)}));ok(st.n===2&&st.t.includes("붙여넣은 캡처"),"붙여넣기 업로드 안 됨 "+JSON.stringify(st));
ok(await p.$("#xpanel"),"붙여넣기 때 캡처 창 안 열림");
// 원본 100% 보기
await p.click("#xchk [data-xopen]");await p.waitForTimeout(400);await p.click('#zoom [data-xsc="1"]');await p.waitForTimeout(400);
const v=await p.evaluate(()=>{const i=document.getElementById("xchk-img");return i?{nw:i.naturalWidth,w:Math.round(i.getBoundingClientRect().width)}:null});
ok(v&&v.nw===2400&&v.w===2400,"원본 100% 보기 크기 틀림 "+JSON.stringify(v));
await p.click('#zoom [data-xnav="1"]');await p.waitForTimeout(300);ok(await p.$("#zoom #xchk-img"),"다음 캡처 안 열림");
await p.keyboard.press("Escape");await p.waitForTimeout(100);ok(!(await p.$("#zoom"))&&await p.$("#xpanel"),"Esc: 원본 보기만 닫혀야 함");
// 동기화 후에도 일반 목록에 안 섞임
await p.evaluate(()=>syncAll());await p.waitForTimeout(400);ok(await p.evaluate(()=>ENTRIES.every(e=>e.owner!=="__xchk__")),"동기화 후 섞임");
// 삭제(두 번 눌러야), 모두 삭제
await p.click("#xchk [data-xdel]");await p.waitForTimeout(100);ok(await p.evaluate(()=>XCHK.length)===2,"한 번 눌렀는데 삭제됨");
await p.click("#xchk [data-xdel]");await p.waitForTimeout(500);ok(await p.evaluate(()=>XCHK.length)===1,"삭제 안 됨");
await p.click("#xchk-delall");await p.click("#xchk-delall");await p.waitForTimeout(500);
st=await p.evaluate(()=>({n:XCHK.length,db:JSON.parse(localStorage.getItem("fake-supa-db")).entries.length}));ok(st.n===0&&st.db===1,"모두 삭제 이상 "+JSON.stringify(st));
console.log("t_xchk 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));console.log("errors",er);await b.close();process.exit(fails.length||er.length?1:0)})();
