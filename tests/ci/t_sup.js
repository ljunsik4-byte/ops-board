/* AIP SUP·AMDT 번호만 적힌 NOTAM(2026-12-29) 검사: 분류, MOD 항목 연결, 종료일 변경, 화면, 미니PC 코드(chk_check.py)와 같은 판단인지.
   실행: node tests/ci/t_sup.js → 실패 0이어야 배포 */
const open=require('./live.js'),fs=require('fs'),path=require('path'),{execFileSync}=require('child_process');
const T=h=>new Date(Date.now()+h*36e5).toISOString().slice(0,16),now=new Date().toISOString(),old=new Date(Date.now()-5*864e5).toISOString();
const N=(loc,no,q,e)=>({loc,no,cat:"",from:T(-48),to:T(240),est:false,d:"",e,seen:old,full:"("+no+" NOTAMN\nQ) XXXX/Q"+q+"/IV/NBO/A/000/999/\nA) "+loc+" B) 1 C) 2\nE) "+e+")"});
const S="SUP 원문 확인",A="AMDT 원문 확인";
const CAT=[ /* [Q코드, 본문, 분류, 바뀐 종료일] */
 ["MRXX","REF AIP SUP 68/26 WEF 03 DEC 2026, ADJUSTMENT OF THE EFFECTIVE PERIOD (ITEM 2.1): CONT UNTIL TO 2359 ON 14 JAN 2027.",S,"2027-01-14T23:59"],
 ["MRXX","AIRAC AIP SUP 068/2026 EXTENDED UNTIL 14 JAN 2027",S,"2027-01-14"],["MRXX","AIP SUP 12/26 RWY 17L/35R AND TWY E2 WIP PERIOD EXTENDED TILL 2701142359",S,"2027-01-14T23:59"],
 ["OATT","TRIGGER NOTAM - AIRAC AIP SUP A02/26 EFFECTIVE DATE 24 DEC 2026.","",null],["OATT","TRIGGER NOTAM - AIRAC AIP SUP 9/26 PERIOD EXTENDED UNTIL 14 JAN 2027",S,"2027-01-14"],["OAXX","REF AIRAC AIP SUP A02/26 EFFECTIVE DATE 24 DEC 2026.",S,""],["FATT","TRIGGER NOTAM - PERM AIRAC AIP AMDT 05/26 WEF 24 DEC 2026","",null],["FAXX","REF AIRAC AIP AMDT 05/26 WEF 24 DEC 2026",A,""],
 ["PIXX","REF AIP SUP 7/26 VOR RWY 10 EXTENDED UNTIL 3 FEB 2027",S,"2027-02-03"],["XXXX","REF AIP SUP 12/26 ITEM RWY:1 (CHANGE TO READ) END OF VALIDITY CHANGE TO READ JAN 2027",S,"2027-01"],
 ["XXXX","REF AIP SUP 12/26 ITEM RWY:1 (CHANGE TO READ) RWY 16L/34R CLSD END OF VALIDITY CHANGE TO READ JAN 2027","활주로 폐쇄",null],["XXXX","REF AIP SUP 12/26 ITEM RWY:2 (CHANGE TO READ) RTZL FOR RWY 06L U/S START OF VALIDITY CHANGE TO READ JAN 2027","최저치 영향",null],
 ["XXXX","REF AIP SUP 147/26 ITEM TWY:2 (CHANGE TO READ) TWY-CL-LGT FOR E10 U/S END OF VALIDITY CHANGE TO READ JUL 2027","",null],["XXXX","REF AIP SUP 244/26 ITEM RWY:6(CHANGE TO READ) SEQUENCED-FLG-LGT FOR RWY 36 U/S CHANGE TO READ START OF VALIDITY JAN 2027","",null],
 ["MXXX","REF AIP SUP 68/26 EXTENDED UNTIL 14 JAN 2027","",null],["OBXX","AIP SUP 5/26 CRANES EXTENDED UNTIL 14 JAN 2027","",null],["XXXX","AIP SUP 5/26 CRANES NEAR RWY 10 EXTENDED UNTIL 14 JAN 2027","",null],["MPXX","AIP SUP 5/26 EXTENDED","",null],
 ["FATT","TRIGGER NOTAM - PERM AIRAC AMDT 05/26 WEF 24 DEC 2026. UPDATE THE BIRDS AND WILDLIFE ACTIVITIES","",null],["MATT","TRIGGER NOTAM - AIRAC AIP SUP 069/26 WEF 24 DEC 2026. WIP (LOADING AND UNLOADING OF EQPT) AT NINOY AQUINO INTL AP (RPLL).","",null],
 ["KKKK","CHECKLIST YEAR=2026 LATEST AIP AMDT 1/26 AIP SUP 10/26","",null],["LRAS","SEQUENCED-FLG-LGT FOR RWY 16L U/S\nRMK: (1)REF AIP SUP 229/26 ITEM RWY:2","",null],["ICAK","REF AIP SUP 9/26 ILS RWY 36R RESUMED","",null]];
const routes=[{name:"PUS/DAD",dep:"RKPK",arr:"VVDN",firs:["RKRR"],altns:["VVPB"]},{name:"PUS/CEB",dep:"RKPK",arr:"RPVM",firs:["RKRR"],altns:[]},{name:"PUS/VTE",dep:"RKPK",arr:"VLVT",firs:["RKRR"],altns:[]}];
const M=(id,o)=>({id,type:"notam",data:Object.assign({from:"2026-12-03"},o),created_at:now,updated_at:now});
const seed={entries:[M("m1",{title:"17L/35R 폐쇄",no:"SUP 68/26 · A5108/26",apts:["DAD"],to:"2099-12-31"})],comments:[],settings:[{owner:"u-test",routes}]};
(async()=>{const {b,p,errs}=await open({seed});await p.waitForTimeout(1500);const fails=[],ok=(c,m)=>{if(!c)fails.push(m)};
 const X=CAT.map(([q,e],i)=>N("VVDN","A"+(1000+i)+"/26",q,e)),got=await p.evaluate(l=>l.map(x=>[specialCat(x),supOnly(x.full)]),X);
 CAT.forEach((c,i)=>{ok(got[i][0]===c[2],"분류: "+c[1].slice(0,70)+" → "+(got[i][0]||"없음")+" (정답 "+(c[2]||"없음")+")");if(c[3]!==null)ok(got[i][1]&&got[i][1].end===c[3],"종료일: "+c[1].slice(0,70)+" → "+(got[i][1]&&got[i][1].end))});
 ok(got[0][1].refs.join()==="SUP 68/26"&&got[1][1].refs.join()==="SUP 68/26"&&got[5][1].refs.join()==="SUP A02/26","번호 읽기 "+got[0][1].refs+got[1][1].refs+got[5][1].refs);
 /* 미니PC 코드와 같은 판단 */
 const root=path.resolve(__dirname,'../..'),all=["night","day"].flatMap(f=>JSON.parse(fs.readFileSync(root+"/data/"+f+"-notams.json")).entries).map(x=>x.full||"").concat(X.map(x=>x.full));
 const js=await p.evaluate(l=>l.map(f=>supOnly(f)),all),py=JSON.parse(execFileSync("python3",["-c","import sys,json;sys.path.insert(0,sys.argv[1]);import chk_check as C;print(json.dumps([C.sup_only(f) for f in json.load(sys.stdin)]))",root+"/nuc/ops_check"],{input:JSON.stringify(all),maxBuffer:1e8}));
 const df=all.filter((f,i)=>JSON.stringify(js[i])!==JSON.stringify(py[i]&&{refs:py[i].refs,end:py[i].end,item:py[i].item}));ok(!df.length,"미니PC 코드와 다름 "+df.length+"건: "+(df[0]||"").slice(0,200));
 /* MOD 항목 연결 */
 const E=X[0],rel=(loc,e)=>p.evaluate(([l,f])=>supRel(l,supOnly(f)),[loc,e.full]);
 let r=await rel("VVDN",E);ok(r.length===1&&r[0].title==="17L/35R 폐쇄"&&r[0].chg,"메일 항목 연결 "+JSON.stringify(r));
 r=await rel("RPVM",E);ok(r.length&&r.every(x=>x.src==="AIP"),"공항이 다르면 다른 항목이어야 함 "+JSON.stringify(r));ok(!(await rel("RKPC",E)).length,"공항이 다른데 연결함");
 const to=v=>p.evaluate(v=>{ENTRIES.find(e=>e.title==="17L/35R 폐쇄").to=v},v);
 for(const [v,c] of [["2027-01-14",false],["2027-01-15",false],["2026-12-31",true],["",true]]){await to(v);r=await rel("VVDN",E);ok(r[0].chg===c,"종료일 비교 "+v)}
 ok(!(await rel("VVDN",N("VVDN","A1/26","XXXX","REF AIP SUP 68/26 ITEM RWY:1 (CHANGE TO READ) END OF VALIDITY CHANGE TO READ JAN 2030")))[0].chg,"일부 항목의 종료일을 전체와 비교함");
 /* 화면 */
 const show=async(n,v)=>{await to(v);await p.evaluate(n=>{NIGHT={updated:new Date().toISOString(),locations:[],entries:n};DAY={updated:new Date().toISOString(),locations:[],entries:[]};AUTO_FAIL.clear();state.ref=todayISO();go("home")},n);return p.evaluate(()=>[...document.querySelectorAll('.region[data-region="SEA"] .witem')].map(x=>x.textContent).filter(x=>x.includes("원문 확인")))};
 const a=Object.assign({},E,{no:"A5108/26"}),c=Object.assign({},E,{no:"A5200/26"}),v=N("VLVT","A0319/26","OAXX",CAT[5][1]);
 let w=await show([a],"2099-12-31");ok(w.length===1&&w[0].includes("17L/35R 폐쇄")&&w[0].includes("종료일 변경"),"메일에 있는 번호라도 종료일이 다르면 보임 "+JSON.stringify(w));
 w=await show([a],"2027-01-14");ok(!w.length,"종료일이 반영된 번호는 메일 쪽만 "+JSON.stringify(w));
 w=await show([c,v],"2027-01-14");ok(w.length===2&&w.some(x=>x.includes("17L/35R")&&!x.includes("종료일 변경"))&&w.some(x=>x.includes("SUP A02/26 내용 없음")),"다른 번호, MOD에 없는 번호 "+JSON.stringify(w));
 await p.evaluate(()=>{HOMETAB="SEA";renderHome()});await p.click('[data-nzoom="auto:VVDN:A5200/26"]');ok(await p.evaluate(()=>$("#zoom .supl").textContent.includes("17L/35R")),"원문 창");
 if(process.env.SHOT){await p.click("#zclose");await to("2026-12-31");await p.evaluate(()=>renderHome());await p.screenshot({path:process.env.SHOT})}
 ok(!errs.length,"페이지 오류 "+errs.join(" | "));
 console.log("AIP SUP 언급 NOTAM 검사: 분류",CAT.length,"건, 미니PC 비교",all.length,"건, 실패",fails.length);fails.forEach(f=>console.log(" ✗",f));await b.close();process.exit(fails.length?1:0)})();
