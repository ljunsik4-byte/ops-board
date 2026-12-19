/* 테스트용 가짜 Supabase(메모리 + localStorage). 실제 사이트의 supa 모드 코드 경로를 그대로 타게 함 */
(function(){
const KEY="fake-supa-db";
function load(){try{return JSON.parse(localStorage.getItem(KEY))||{entries:[],comments:[],settings:[]}}catch(e){return {entries:[],comments:[],settings:[]}}}
function save(db){localStorage.setItem(KEY,JSON.stringify(db))}
let seq=Date.now();
function Q(table){this.t=table;this.op="select";this.f=[];this.vals=null;this.single=false;this.maybe=false;this.sel=false}
Q.prototype.select=function(){if(this.op==="select")this.op="select";else this.sel=true;return this};
Q.prototype.order=function(){return this};
Q.prototype.eq=function(k,v){this.f.push([k,v]);return this};
Q.prototype.maybeSingle=function(){this.maybe=true;return this};
Q.prototype.single=function(){this.single=true;return this};
Q.prototype.insert=function(v){this.op="insert";this.vals=Array.isArray(v)?v:[v];return this};
Q.prototype.update=function(v){this.op="update";this.vals=v;return this};
Q.prototype.upsert=function(v){this.op="upsert";this.vals=v;return this};
Q.prototype.delete=function(){this.op="delete";return this};
Q.prototype.then=function(res,rej){try{res(this.run())}catch(e){rej&&rej(e)}};
Q.prototype.run=function(){const db=load();const rows=db[this.t]=db[this.t]||[];const m=r=>this.f.every(([k,v])=>r[k]===v);const now=new Date().toISOString();
  if(this.op==="select"){let d=rows.filter(m).map(r=>JSON.parse(JSON.stringify(r)));if(this.maybe)return {data:d[0]||null,error:null};return {data:d,error:null}}
  if(this.op==="insert"){const out=this.vals.map(v=>{const r=Object.assign({id:"r"+(seq++),created_at:now,updated_at:now},JSON.parse(JSON.stringify(v)));rows.push(r);return r});save(db);return {data:this.single?out[0]:out,error:null}}
  if(this.op==="update"){rows.filter(m).forEach(r=>Object.assign(r,JSON.parse(JSON.stringify(this.vals)),this.vals.updated_at?{}:{updated_at:now}));save(db);return {data:null,error:null}}
  if(this.op==="upsert"){const v=this.vals;const i=rows.findIndex(r=>r.owner===v.owner);if(i>=0)rows[i]=Object.assign(rows[i],v);else rows.push(v);save(db);return {data:null,error:null}}
  if(this.op==="delete"){db[this.t]=rows.filter(r=>!m(r));save(db);return {data:null,error:null}}};
const user={id:"u-test",email:"test@example.com"};
window.supabase={createClient:function(){return {from:t=>new Q(t),auth:{getSession:async()=>({data:{session:{user}}}),getUser:async()=>({data:{user}}),signInWithPassword:async()=>({data:{session:{user}},error:null}),signOut:async(o)=>{window.__signOutScope=(o&&o.scope)||"default";return {error:null}}}}}};
})();
