/* 테스트용 가짜 Supabase(메모리 + localStorage). 실제 사이트의 supa 모드 코드 경로를 그대로 타게 함 */
(function(){
const KEY="fake-supa-db";
function load(){try{return JSON.parse(localStorage.getItem(KEY))||{entries:[],comments:[],settings:[]}}catch(e){return {entries:[],comments:[],settings:[]}}}
function save(db){localStorage.setItem(KEY,JSON.stringify(db))}
let seq=Date.now();
/* JSON 경로(data->>owner, data->img)와 별칭 select(title:data->>title)를 실제 PostgREST처럼 처리 */
function getp(r,k){const m=/^(\w+)(->>?)(\w+)$/.exec(k);if(!m)return r[k];const o=r[m[1]];const v=o&&typeof o==="object"?o[m[3]]:undefined;if(v===undefined||v===null)return null;return m[2]==="->>"?(typeof v==="object"?JSON.stringify(v):String(v)):v}
function proj(r,cols){if(!cols||cols==="*")return r;const o={};cols.split(",").forEach(c=>{c=c.trim();const i=c.indexOf(":");const name=i>0&&!/^[\w]+->/.test(c.slice(0,i))?c.slice(0,i):null;const path=name?c.slice(i+1):c;const key=name||(/->>?(\w+)$/.exec(path)||[])[1]||path;o[key]=getp(r,path)});return o}
function Q(table){this.t=table;this.op="select";this.f=[];this.vals=null;this.one=false;this.maybe=false;this.sel=false}
Q.prototype.select=function(c){if(this.op==="select")this.cols=c;else this.sel=true;return this};
Q.prototype.is=function(k,v){this.f.push([k,v,"is"]);return this};
Q.prototype.order=function(){return this};
Q.prototype.range=function(a,b){this.rg=[a,b];return this};
Q.prototype.eq=function(k,v){this.f.push([k,v]);return this};
Q.prototype.maybeSingle=function(){this.maybe=true;return this};
Q.prototype.single=function(){this.one=true;return this};
Q.prototype.insert=function(v){this.op="insert";this.vals=Array.isArray(v)?v:[v];return this};
Q.prototype.update=function(v){this.op="update";this.vals=v;return this};
Q.prototype.upsert=function(v){this.op="upsert";this.vals=v;return this};
Q.prototype.delete=function(){this.op="delete";return this};
Q.prototype.then=function(res,rej){try{res(this.run())}catch(e){rej&&rej(e)}};
Q.prototype.run=function(){const db=load();const rows=db[this.t]=db[this.t]||[];const m=r=>this.f.every(([k,v,op])=>{const x=getp(r,k);return op==="is"?(v===null?x==null:x===v):x===v});const now=new Date().toISOString();
  if(this.op==="select"){let d=rows.filter(m).map(r=>proj(JSON.parse(JSON.stringify(r)),this.cols));if(this.rg)d=d.slice(this.rg[0],this.rg[1]+1);if(this.maybe)return {data:d[0]||null,error:null};return {data:d,error:null}}
  if(this.op==="insert"){const out=this.vals.map(v=>{const r=Object.assign({id:"r"+(seq++),created_at:now,updated_at:now},JSON.parse(JSON.stringify(v)));rows.push(r);return r});save(db);return {data:this.one?out[0]:out,error:null}}
  if(this.op==="update"){rows.filter(m).forEach(r=>Object.assign(r,JSON.parse(JSON.stringify(this.vals)),this.vals.updated_at?{}:{updated_at:now}));save(db);return {data:null,error:null}}
  if(this.op==="upsert"){const v=this.vals;const i=rows.findIndex(r=>r.owner===v.owner);if(i>=0)rows[i]=Object.assign(rows[i],v);else rows.push(v);save(db);return {data:null,error:null}}
  if(this.op==="delete"){db[this.t]=rows.filter(r=>!m(r));save(db);return {data:null,error:null}}};
/* 팀 공용 계정(__TEAM=true로 열기): supabase/team-account.sql과 같은 규칙으로 읽기를 거르고, 쓰기는 거절하면서 __writes에 남김 */
const team=!!window.__TEAM,run=Q.prototype.run;window.__writes=[];
const see={entries:r=>{const o=String((r.data||{}).owner||"");return ["notam","notice","altn"].includes(r.type)&&!o.startsWith("__")&&!(r.data||{}).hidden||["__fpl__","__firhit__","__firmap__","__xchk__","__xres__"].includes(o)},comments:r=>!/^chk:/.test(r.rec),settings:()=>true};
if(team)Q.prototype.run=function(){if(this.op!=="select"){window.__writes.push(this.op+" "+this.t);return {data:null,error:{message:"row-level security"}}}
  const db=load(),keep=db[this.t]||[];db[this.t]=keep.filter(see[this.t]);localStorage.setItem(KEY,JSON.stringify(db));try{return run.call(this)}finally{db[this.t]=keep;localStorage.setItem(KEY,JSON.stringify(db))}};
const rpc=async(n,a)=>{if(!team||n!=="mod_team_upload")return {data:null,error:{message:"없는 함수"}};const db=load(),now=new Date().toISOString();
  db.entries.push({id:"r"+(seq++),type:"notice",created_at:now,updated_at:now,data:{owner:"__xchk__",by:"team",batch:a.p_batch,title:a.p_title,w:a.p_w,h:a.p_h,thumb:a.p_thumb,img:a.p_img}});save(db);return {data:null,error:null}};
const user={id:team?"u-team":"u-test",email:team?"team@example.com":"test@example.com",app_metadata:team?{mod_role:"team"}:{}};
window.supabase={createClient:function(){return {rpc,from:t=>new Q(t),auth:{getSession:async()=>({data:{session:{user}}}),getUser:async()=>({data:{user}}),signInWithPassword:async()=>({data:{session:{user}},error:null}),signOut:async(o)=>{window.__signOutScope=(o&&o.scope)||"default";return {error:null}}}}}};
})();
