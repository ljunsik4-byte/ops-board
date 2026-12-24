// 열어 둔 화면이 새 버전을 받는지 점검: Check 탭은 저절로 새로 열리고(버전마다 한 번), 다른 화면이나 할 일이 있으면 단추만
const fs=require('fs'),path=require('path'),os=require('os');const SRC=path.resolve(__dirname,'../..'),T=fs.mkdtempSync(os.tmpdir()+'/ver-');
const put=v=>{fs.writeFileSync(T+'/index.html',fs.readFileSync(SRC+'/index.html','utf8').replace('<meta name="app-ver" content="dev">','<meta name="app-ver" content="'+v+'">'));fs.writeFileSync(T+'/version.txt',v+'\n')};
fs.symlinkSync(SRC+'/data',T+'/data');const A='a'.repeat(12),B='b'.repeat(12),C='c'.repeat(12);put(A);process.env.ROOT=T;
const open=require('./live.js');(async()=>{const {b,p,errs}=await open({w:1300});const bad=[],ok=(c,m)=>{if(!c)bad.push(m)};
const ver=()=>p.evaluate(()=>APP_VER),chk=async()=>{await p.evaluate(()=>{verCheck()});await p.waitForTimeout(1500)},bar=async()=>!!(await p.$('#newver'));
await p.evaluate(()=>go('check'));await chk();ok(await ver()===A&&!(await bar()),'같은 버전인데 반응함');
put(B);await chk();await p.waitForTimeout(1500);ok(await ver()===B&&await p.evaluate(()=>state.menu)==='check'&&!(await bar()),'Check 탭이 새 버전으로 안 열림');
fs.writeFileSync(T+'/version.txt',C);await chk();await p.waitForTimeout(1500);await chk();ok(await ver()===B&&await bar(),'새 화면이 아직 안 왔을 때 되풀이하거나 단추가 없음');
await p.evaluate(()=>{document.getElementById('newver').remove();go('todo')});await chk();ok(await bar()&&await p.evaluate(()=>state.menu)==='todo','다른 화면에 단추가 없음');
put(C);await p.click('#newver button');await p.waitForTimeout(2500);ok(await ver()===C&&!(await bar()),'새로고침 단추가 안 됨');
fs.writeFileSync(T+'/version.txt','<html>');await chk();ok(!(await bar()),'이상한 값에 반응함');fs.unlinkSync(T+'/version.txt');await chk();ok(!(await bar()),'파일이 없는데 반응함');
put('d'.repeat(12));await p.evaluate(()=>{go('check');XR_D.num.VIS_M='900'});await chk();ok(await ver()===C&&await bar(),'검수 기준을 고치는 중에 저절로 새로 열림');
await b.close();console.log('새 버전 점검 실패',bad.length,errs);bad.forEach(x=>console.log(' ✗',x));fs.rmSync(T,{recursive:true,force:true});process.exit(bad.length||errs.length?1:0)})();
