/* 보고서·문자 초안: 양식은 로그인 저장소에서만 온다. 여기 양식은 가짜(실제 양식 내용을 이 파일에 넣지 말 것) */
const open=require('./live.js'),fs=require('fs'),path=require('path');
const S={};"title end add day smsrtn sig0 sig annc annt anna annd vv prepax onpax smspax adt chd inf sky apt etbd ealt edly ov date time dom intl grp skc rsv skdiv sktbd skalt skd tetd trtn tetd1 teta k4 altl mark band nxh pxh pxoff pxaft pxand pxsub mxh smsnx smsall rgrp hnx hadd hsig hmxt hmed".split(" ").forEach(k=>S[k]="<"+k+">");
S.title="T {fl} {rt} {t}";S.ov="{ld}+{end}";S.adt="A{n}";S.chd="C{n}";S.inf="I{n}";S.crew="{n}={a}+{b}";S.edly="D{d}";
const tpl={v:1,kinds:{rr:{l:"K1",t:"t1",ph:"p2",o:"dly",ld:"L {c}",de:"",ce:"",mx:""},nr:{l:"K2",nr:1,t:"t2",ph:"p1",o:"cnl",ld:"N {c}",de:"",ce:"C",mx:""}},ph:["p1","p2"],pre:["p1"],out:{dly:"O1",cnl:"O2",tbd:"O3"},px:[["pxa","A"]],pxt:{},mxs:[["none","-",""]],band:["b0","b1","b2","b3","b4","결항"],wxs:["w0"],rep:[["L ","M "]],cph:{def:"x"},rpt:["R {ov}","C[{cr}]","P[{pn}]"],med:[],sms:["S {tx}"],s:S,doc:"DOC"};
const entry=body=>({entries:[{id:"t1",type:"notice",created_at:"2026-01-01T00:00:00Z",updated_at:"2026-01-01T00:00:00Z",data:{owner:"__irr__",no:"__tpl__",title:"양식",body}}],comments:[],settings:[]});
let bad=0;const ok=(c,m)=>{if(!c){bad++;console.log(" ✗",m)}};
(async()=>{
 for(const [name,seed] of [["없음",{entries:[],comments:[],settings:[]}],["깨짐",entry("{")],["정상",entry(JSON.stringify(tpl))]]){const {b,p,errs}=await open({seed});
  await p.evaluate(()=>go("irreg"));await p.waitForTimeout(200);const up=await p.$("#irr-file");
  if(name!=="정상"){ok(!up,name+": 양식 없이 화면이 열림");ok(/양식/.test(await p.evaluate(()=>$("#body").textContent)),name+": 안내 없음")}
  else{ok(up,"양식이 있는데 화면이 안 열림");
   await p.evaluate(()=>{IRR.rows=[{FLT:"1",DEP:"PUS",ARR:"CJU",AC_NO:"1",ICAO_CD:"A321",STD:"010100",STA:"010200",ATD:"",RSV:"10"}];IRR.sel=0;IRR.f={kind:"rr",cause:"{x}Z",delay:"9"};renderIrrDraft()});
   const g=()=>p.evaluate(()=>({t:($("#irr-title")||{}).value,r:($("#irr-rep")||{}).value,s:$("#irr-smsta").value}));let o=await g();
   ok(o.t==="T BX1 PUS/CJU t1","제목 "+o.t);ok(o.r.startsWith("R L {x}Z+D9"),"보고서 "+o.r);ok(o.s.startsWith("S M {x}Z+D9"),"문자 "+o.s);
   for(const [a,c,w] of [["","","C[]"],["2","4","C[6=2+4]"],["2","","C[___=2+___]"],["2","0","C[2=2+0]"]]){await p.fill('[data-irrf="crf"]',a);await p.fill('[data-irrf="crc"]',c);o=await g();ok(o.r.split("\n")[1].startsWith(w),"승무원 "+a+"/"+c+" "+o.r)}
   for(const [k,x,w] of [["adt","",""],["adt","165","(A165)"],["inf","6","(A165, I6)"],["chd","-","(A165, I6)"],["chd","22","(A165, C22, I6)"],["adt","-","(C22, I6)"],["chd","0","(I6)"],["inf"," - ",""]]){await p.fill('[data-irrf="'+k+'"]',x);o=await g();ok(o.r.includes("P[10명"+w+"]"),"승객 "+k+"="+x+" "+o.r)}
   /* 후속편: 해당 편 줄 → 대체편 → 묶음 제목 → 묶음 줄(결항 먼저, 국내선 먼저). 편별 줄·인원 합계 없음. 편명과 구간 */
   await p.evaluate(()=>{Object.assign(IRT.s,{rgrp:"G{k}|{a}|{h}|{n}|{l}",vv:"{a}+{b} {r} W",dom:"d",intl:"i"});IRT.out.dly="지연";IRT.band[1]="2시간 지연"});
   const nx=(rows,st)=>p.evaluate(([rows,st])=>{const mk=(FLT,DEP,ARR,h)=>({FLT,DEP,ARR,AC_NO:"1",ICAO_CD:"A321",STD:"01"+h+"00",STA:"01"+h+"50",ATD:"",RSV:"20"});
     IRR.rows=[mk("1","PUS","GMP","01")].concat(rows.map((r,i)=>mk(...r,"0"+(i+3))),[Object.assign(mk("99","PUS","CJU","02"),{AC_NO:"2"})]);IRR.sel=0;IRR.f={kind:"rr",cause:"Z",delay:"9",alt:"HL2",altflt:"9F"};
     st.forEach((v,i)=>{if(v)IRR.f["nx:"+irrKey(IRR.rows[i+1])]=v});renderIrrDraft();return $("#irr-rep").value.split("\n").map(l=>/^G/.test(l)?l:l.replace(/ .*/,"")).filter(l=>/^(G|<(altl|mark|nxh|link|grp|nxp)>)/.test(l)).join("")},[rows,st]);
   const D=[["2","GMP","PUS"],["3","PUS","GMP"],["4","GMP","PUS"],["5","PUS","CJU"]],I=[["2","GMP","PUS"],["3","PUS","KIX"],["4","KIX","PUS"]],H="<mark><altl><nxh>",X="결항";
   for(const [rows,st,w] of [[D,[],"<mark><altl>"],[D,[X],H+"Gd|O2||1|BX2 GMP/PUS"],[D,[X,X],H+"Gd|O2||2|2+3 GMP/PUS W"],[D,[X,X,X,X],H+"Gd|O2||4|2/3+4 GMP/PUS W, BX5 PUS/CJU"],[[["2","GMP","PUS"],["4","GMP","PUS"]],[X,X],H+"Gd|O2||2|BX2/4 GMP/PUS"],[D,["2시간 지연","지연"],H+"Gd|지연|2시간 |1|BX2 GMP/PUSGd|지연||1|BX3 PUS/GMP"],[I,["지연",X,X],H+"Gi|O2||2|3+4 PUS/KIX WGd|지연||1|BX2 GMP/PUS"]]){const t=await nx(rows,st);ok(t===w,"후속편 "+st+" "+t)}
   /* 비행단계는 개요에 영향 없음(직접 입력) */
   {const t=await p.evaluate(()=>["p1","p2"].map(ph=>{IRR.f={kind:"rr",cause:"Z",delay:"9",ph};renderIrrDraft();return $("#irr-rep").value.split("\n")[0]}));ok(t[0]==="R L Z+D9"&&t[0]===t[1],"비행단계와 개요 "+t)}
   /* 결항이면 남아 있는 ETD·ETA를 넣지 않고 칸도 숨김 */
   for(const [out,w] of [["dly",true],["cnl",false]]){const t=await p.evaluate(out=>{IRR.f={kind:"rr",cause:"Z",delay:"9",out,etd:"1030",eta:"1230"};renderIrrDraft();return [/<tetd>/.test($("#irr-rep").value),/<teta>/.test($("#irr-rep").value),!!$('[data-irrf="etd"]'),!!$('[data-irrf="eta"]')]},out);ok(t.every(x=>x===w),"ETD·ETA "+out+" "+t)}
   /* 제목은 결과를 따라감: 결항 tc, 지연 td, 없으면 t */
   for(const [ex,out,w] of [[{},"cnl","t1"],[{tc:"c",td:"d"},"cnl","c"],[{tc:"c",td:"d"},"dly","d"],[{tc:"c",td:"d"},"tbd","t1"]]){const t=await p.evaluate(([ex,out])=>{const K=IRR_KINDS.rr;delete K.tc;delete K.td;Object.assign(K,ex);IRR.f={kind:"rr",out};const t=irrBuild().title.split(" ").pop();delete K.tc;delete K.td;return t},[ex,out]);ok(t===w,"제목 "+out+" "+t)}
   /* 종류 대분류: 양식의 kg 순서, 없는 키는 무시, 빠진 종류는 맨 뒤. 모든 종류가 한 번씩 나옴 */
   for(const [kg,w] of [[null,":rr,nr"],[[["g1",["nr","zz"]],["g2",["zz"]]],"g1:nr|:rr"],[[["g1",["nr"]],["g2",["rr","nr"]]],"g1:nr|g2:rr"]]){const t=await p.evaluate(kg=>{IRT.kg=kg;renderIrrDraft();return [...document.querySelectorAll(".irr-kg .seg")].map(s=>(s.previousElementSibling&&s.previousElementSibling.tagName==="B"?s.previousElementSibling.textContent:"")+":"+[...s.querySelectorAll("[data-irrkind]")].map(b=>b.dataset.irrkind).join()).join("|")},kg);ok(t===w,"대분류 "+t)}
   ok(await p.evaluate(()=>{const x=()=>$("[data-irrkind=nr]").textContent;IRR_KINDS.nr.b="B2";IRT.kg=[["g1",["nr"]]];renderIrrDraft();const a=x();IRT.kg=null;renderIrrDraft();return a==="B2"&&x()==="K2"}),"짧은 이름");
   /* 양식에서 뺀 종류가 이 브라우저에 저장돼 있어도 기본 종류로 열림 */
   ok(await p.evaluate(()=>{IRR.f={kind:"gone",cause:"Z"};renderIrrDraft();return $("[data-irrkind=rr]").getAttribute("aria-pressed")==="true"&&$("#irr-rep").value.length>0}),"없는 종류");
   ok(await p.evaluate(()=>{IRR.rows[0]=Object.assign({},IRR.rows[0],{ADT:"9",CHD:"3",INF:"2"});IRR.f={kind:"rr"};renderIrrDraft();return !/\(A|\(C|\(I/.test(irrBuild().report)&&["adt","chd","inf"].every(k=>{const i=$('[data-irrf="'+k+'"]');return i.value===""&&i.placeholder==="-"})}),"엑셀 승객 내역을 씀");
   await p.evaluate(()=>{const m=F=>({FLT:F,DEP:"PUS",ARR:"CJU",AC_NO:"1",ICAO_CD:"A321",STD:"010100",STA:"010200",ATD:"",RSV:"10"});IRR.rows=[m("1"),m("2")];IRR.sel=null;IRR.f={kind:"rr",cause:"Q"};renderIrrDraft()});
   const adt=async i=>{await p.click('[data-irrsel="'+i+'"]');return p.inputValue('[data-irrf="adt"]')};
   await adt(0);await p.fill('[data-irrf="adt"]',"7");ok(await adt(0)==="7","같은 편 ADT 유지");ok(await adt(1)==="","다른 편에 ADT가 남음");ok(await p.inputValue('[data-irrf="cause"]')==="Q","원인이 지워짐");
   await p.click('[data-irrkind="nr"]');o=await g();ok(o.r===undefined&&o.s.startsWith("S N "),"문자만 종류");
   ok(await p.evaluate(()=>entries("notice").length===0),"양식이 공지로 보임");
   await p.evaluate(()=>supaLogout("local"));ok(await p.evaluate(()=>IRT===null),"로그아웃 뒤 양식이 남음")}
  ok(!errs.length,name+" 오류 "+errs);await b.close()}
 const src=fs.readFileSync(path.join(process.env.ROOT||path.resolve(__dirname,'../..'),'index.html'),'utf8');
 ok(!/const IRR_KINDS|IRT=\{/.test(src),"코드에 양식 상수가 있음");
 console.log("양식 불러오기 점검 실패",bad);process.exit(bad?1:0)})();
