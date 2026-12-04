const {test}=require('node:test');const assert=require('node:assert/strict');const {spawnSync}=require('node:child_process');const path=require('node:path');const fs=require('node:fs');
test('fresh installation scenarios run using the shipped Python, without system Python',()=>{
 const root=path.resolve(__dirname,'..');const python=process.platform==='win32'?path.join(root,'runtime/win/python.exe'):path.join(root,'runtime/mac/Python.framework/Versions/3.15/bin/python3.15');
 assert.ok(fs.existsSync(python),'Prepare the official embedded runtime first');
 const result=spawnSync(python,['-I','-B','-m','unittest','discover','-s',path.join(root,'tests'),'-v'],{encoding:'utf8',timeout:90000,cwd:root,env:{...process.env,SSL_CERT_FILE:process.platform==='darwin'?'/etc/ssl/cert.pem':process.env.SSL_CERT_FILE||''}});
 assert.equal(result.status,0,result.stdout+'\n'+result.stderr);
});
