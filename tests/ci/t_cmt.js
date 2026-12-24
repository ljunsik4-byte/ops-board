/* 자동 수집 NOTAM 코멘트(2026-12-25) 검사: 등록·삭제·다시 열기, 숙지·신규와 섞이지 않는지, 합쳐진 번호, NOTAMR 이어짐(두 번 교체 포함), 메일 NOTAM으로 바뀐 경우, 공역 NOTAM.
   실행: node tests/ci/t_cmt.js */
const open=require('./live.js');
const T=h=>new Date(Date.now()+h*36e5).toISOString().slice(0,16),now=new Date().toISOString();
const N=(loc,no,e,o={})=>({loc,no,e,from:T(-48),to:T(720),est:false,d:"",seen:"",full:"("+no+(o.r?" NOTAMR "+o.r:" NOTAMN")+"\nQ) XXXX/QMRLC/IV/NBO/A/000/999/\nA) "+loc+" B) 1 C) 2\nE) "+e+")"});
const seed={entries:[],comments:[{id:"o1",rec:"auto:RKPK:A0001/26",text:"처음 번호 코멘트",created_at:"2026-01-01T00:00:00Z"}],settings:[{owner:"u-test",routes:[{name:"PUS/KIX",dep:"RKPK",arr:"RJBB",firs:["RKRR"],altns:[],off:false}]}]};
(async()=>{const {b,p,errs}=await open({seed});await p.waitForTimeout(1200);const fails=[],ok=(c,m)=>{if(!c)fails.push(m)};
 const set=n=>p.evaluate(n=>{NIGHT={updated:new Date().toISOString(),locations:[],entries:n};DAY={updated:new Date().toISOString(),locations:[],entries:[]};state.ref=todayISO();go("home");render()},n);
 const K2=N("RKPK","A0002/26","RWY 18L CLSD",{r:"A0001/26"}),J=[N("RJBB","3507/26","RWY 06L/24R CLSD"),N("RJBB","B3520/26","RWY 06L/24R CLSD")];
 const row=id=>p.evaluate(i=>{const x=document.querySelector('[data-nzoom="'+i+'"]');return x?x.closest(".witem").textContent:null},id);
 const recs=()=>p.evaluate(()=>JSON.parse(localStorage.getItem("fake-supa-db")).comments.map(c=>c.rec+"="+c.text));
 const zoom=()=>p.evaluate(()=>$("#zoom")?$("#zoom .zcm").textContent:"");
 await set([K2,...J]);await p.waitForTimeout(200);
 /* 교체 한 번: 이전 번호 코멘트가 보이고, 연결이 한 번만 저장 */
 ok((await row("auto:RKPK:A0002/26")||"").includes("💬1"),"NOTAMR 이어짐 "+await row("auto:RKPK:A0002/26"));
 await p.evaluate(()=>supaLoad());await p.evaluate(()=>supaLoad());ok((await recs()).filter(x=>x==="link:auto:RKPK:A0002/26=A0001/26").length===1,"연결 저장 "+await recs());
 await p.click('[data-ncmt="auto:RKPK:A0002/26"]');ok((await zoom()).includes("이전 번호 A0001/26")&&(await zoom()).includes("처음 번호 코멘트"),"이전 번호 표시 "+await zoom());
 ok(await p.evaluate(()=>document.activeElement.tagName==="TEXTAREA"),"입력칸 초점");
 /* 닫았다 열어도 쓰던 글 유지, 등록, HTML은 글자로 */
 await p.keyboard.type("<img src=x onerror=window.__x=1> 정비 확인");await p.keyboard.press("Escape");ok(!await p.$("#zoom"),"Esc 닫기");
 await p.click('[data-nzoom="auto:RKPK:A0002/26"]');ok(await p.evaluate(()=>$("#zoom textarea").value.includes("정비 확인")),"쓰던 글 유지");
 await p.click('#zoom .cform button');await p.waitForTimeout(300);ok((await zoom()).includes("정비 확인")&&await p.evaluate(()=>$("#zoom textarea").value===""),"등록 뒤 창 갱신 "+await zoom());ok(!await p.evaluate(()=>window.__x),"코멘트가 HTML로 실행됨");
 ok((await recs()).some(x=>x.startsWith("auto:RKPK:A0002/26=")),"저장 키");await p.click("#zclose");ok((await row("auto:RKPK:A0002/26")||"").includes("💬2"),"줄의 코멘트 수, 숙지로 빠지지 않음");
 /* 두 번 교체 */
 await set([N("RKPK","A0003/26","RWY 18L CLSD EXTENDED",{r:"A0002/26"}),...J]);await p.waitForTimeout(200);ok((await row("auto:RKPK:A0003/26")||"").includes("💬2"),"두 번 교체돼도 이어짐 "+await row("auto:RKPK:A0003/26"));
 /* 삭제 */
 await p.click('[data-nzoom="auto:RKPK:A0003/26"]');await p.click('#zoom [data-cdel="o1"]');await p.waitForTimeout(300);ok(!(await zoom()).includes("처음 번호")&&(await zoom()).includes("정비 확인"),"삭제 뒤 창 갱신 "+await zoom());await p.click("#zclose");ok((await row("auto:RKPK:A0003/26")||"").includes("💬1"),"삭제 뒤 줄");
 /* 합쳐진 번호: 한쪽 번호가 사라져도 보임. 다른 공항 같은 번호에는 안 보임 */
 await p.evaluate(()=>supaComment("auto:RJBB:3507/26","짝 번호"));const jp=async()=>p.evaluate(()=>autoItems().filter(x=>x.box==="RJBB").map(x=>wcmHTML(x.e)).join(""));ok((await jp()).includes("짝 번호"),"합쳐진 번호");
 await set([N("RJBB","A0002/26","RWY 06L/24R CLSD")]);ok(!(await jp()).includes("💬"),"다른 공항의 같은 번호");
 /* 신규·숙지 기록은 코멘트로 세지 않음 */
 ok(await p.evaluate(()=>{COMMENTS["new:auto:RJBB:A0002/26"]=[{id:"n",text:"신규 확인"}];const r=!autoItems().some(x=>wcmHTML(x.e));delete COMMENTS["new:auto:RJBB:A0002/26"];return r}),"신규 확인이 코멘트로 보임");
 /* 같은 번호가 메일로 들어오면 메일 쪽 */
 ok(await p.evaluate(()=>wcmHTML({type:"notam",id:"m1",no:"A0002/26",apts:["PUS"]}).includes("정비 확인")),"메일 NOTAM으로 바뀐 뒤");
 /* 공역 NOTAM */
 ok(await p.evaluate(()=>{const s=Date.now()/1e3;FIRHIT=firTake([{body:JSON.stringify({src:"",hits:[{loc:"RJJJ",no:"P0002/26",cat:"고도 제한",text:"설명",routes:["RKPK-RJBB"],win:[[s-60,s+3600]],from:"",to:"",full:"(P0002/26 NOTAMR P0001/26\nE) X)"}]})}]);COMMENTS["auto:RJJJ:P0001/26"]=[{id:"q",text:"공역 코멘트",at:1}];renderHome();return document.querySelector('[data-ncmt="auto:RJJJ:P0002/26"]').closest(".witem").textContent.includes("💬1")}),"공역 NOTAM");
 /* 저장 실패하면 글이 남음 */
 await p.evaluate(()=>{zoomAuto("auto:RJBB:A0002/26",true);supaComment=async()=>{throw new Error("x")}});await p.keyboard.type("실패 시험");await p.click("#zoom .cform button");await p.waitForTimeout(100);ok((await zoom()).includes("저장하지 못했습니다")&&await p.evaluate(()=>$("#zoom textarea").value==="실패 시험"),"저장 실패 안내");
 ok(!errs.length,"페이지 오류 "+errs.join(" | "));
 console.log("자동 NOTAM 코멘트 검사: 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));await b.close();process.exit(fails.length?1:0)})();
