/* 기간은 원문이 기준(2026-12-31 사용자 지적: 12/01에 끝난 VTBB H1721/26이 종료 칸이 비어 Map에 계속 나옴) 검사.
   수집된 NOTAM 전체(data/night·day·fir)에 대해 ① 화면(ntmFix)과 미니PC(chk_src.period)가 같은 기간을 내는지
   ② 그 기간이 여기서 따로 읽은 원문 B), C)와 같은지 ③ 원문상 끝난 것이 대시보드 목록에 남지 않는지.
   실행: node tests/ci/t_period.js → 실패 0이어야 배포 */
const open=require('./live.js'),fs=require('fs'),path=require('path'),{execFileSync}=require('child_process');
const root=path.join(__dirname,"..",".."),F=["night","day","fir"],now=new Date().toISOString();
const all=F.flatMap(f=>JSON.parse(fs.readFileSync(path.join(root,"data",f+"-notams.json"),"utf8")).entries);
const D=s=>"20"+s.slice(0,2)+"-"+s.slice(2,4)+"-"+s.slice(4,6)+"T"+s.slice(6,8)+":"+s.slice(8,10);
/* 따로 읽기: 줄 머리의 B), C)를 글자 그대로 */
const want=e=>{const t=String(e.full||"").toUpperCase(),b=t.match(/\bB\)\s*(\d{10})\b/),c=t.match(/\bC\)\s*(\d{10})\b/),perm=/\bC\)\s*PERM/.test(t),est=/\bC\)\s*\d{10}\s*EST/.test(t);
  return [b?D(b[1]):String(e.from||"").slice(0,16),c?D(c[1]):perm?"":String(e.to||"").slice(0,16),c?est:perm?false:!!e.est]};
const T=(h)=>{const d=new Date(Date.now()+h*36e5).toISOString();return [d.slice(0,16),d.slice(2,4)+d.slice(5,7)+d.slice(8,10)+d.slice(11,13)+d.slice(14,16)]};
const mk=(no,from,to,cTxt,toField,est)=>({loc:"VVDN",no,cat:"",from:from[0],to:toField,est:!!est,d:"",e:"RWY 17L/35R CLSD",seen:now,full:"("+no+" NOTAMN\nQ) VVHM/QMRLC/IV/NBO/A/000/999/\nA) VVDN B) "+from[1]+" C) "+cTxt+"\nE) RWY 17L/35R CLSD)"});
const fake=[mk("A9001/26",T(-240),T(-24),T(-24)[1],""),mk("A9002/26",T(-240),T(-24),T(-24)[1]+" EST",T(-24)[0],false),mk("A9003/26",T(-240),T(48),T(48)[1],T(-48)[0]),mk("A9004/26",T(-240),T(48),"PERM","")];
const routes=[{name:"PUS/DAD",dep:"RKPK",arr:"VVDN",firs:["RKRR"],altns:[]}];
(async()=>{const {b,p,errs}=await open({seed:{entries:[],comments:[],settings:[{owner:"u-test",routes}]}});await p.waitForTimeout(1500);const fails=[],ok=(c,m)=>{if(!c)fails.push(m)};
 const web=await p.evaluate(L=>L.map(e=>{const x=ntmFix(e);return [String(x.from||"").slice(0,16),String(x.to||"").slice(0,16),!!x.est]}),all);
 const py=JSON.parse(execFileSync("python3",["-c","import sys,json\nsys.path.insert(0,sys.argv[1])\nimport chk_src as N\nL=json.load(sys.stdin)\nprint(json.dumps([(lambda x:[str(x.get('from') or '')[:16],str(x.get('to') or '')[:16],bool(x.get('est'))])(N.period(e)[0]) for e in L]))",path.join(root,"nuc","ops_check")],{input:JSON.stringify(all),maxBuffer:1<<28}).toString());
 let bad=0;all.forEach((e,i)=>{const w=JSON.stringify(want(e));if(JSON.stringify(web[i])!==w||JSON.stringify(py[i])!==w){if(bad++<5)ok(false,e.loc+" "+e.no+" 원문 "+w+" 화면 "+JSON.stringify(web[i])+" 미니PC "+JSON.stringify(py[i]))}});
 ok(all.length>500,"수집 자료가 너무 적음 "+all.length);
 /* 화면: 종료 칸이 비었어도 원문상 끝난 것은 안 나오고, EST는 예정 시각이 지나도 남고, 종료 칸이 틀려도 원문상 유효하면 나옴 */
 const shown=await p.evaluate(L=>{NIGHT=ntmFixAll({updated:new Date().toISOString().slice(0,16)+"Z",locations:["VVDN"],entries:L});DAY={entries:[],locations:[]};state.ref=todayISO();go("home");return autoItems().map(x=>x.e.no)},fake);
 ok(!shown.includes("A9001/26"),"원문상 끝난 NOTAM이 대시보드에 남음");ok(shown.includes("A9002/26"),"EST인데 예정 시각이 지났다고 사라짐");ok(shown.includes("A9003/26"),"종료 칸이 틀려 유효한 NOTAM이 사라짐");ok(shown.includes("A9004/26"),"PERM이 사라짐");
 console.log("기간 원문 대조 검사: "+all.length+" 건, 실패 "+fails.length);fails.forEach(f=>console.log(" - "+f));if(errs.length)console.log("errs",errs);await b.close();process.exit(fails.length||errs.length?1:0)})();
