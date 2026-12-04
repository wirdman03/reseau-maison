const {app,BrowserWindow,ipcMain,Menu,shell,dialog,safeStorage}=require('electron');
const {spawn}=require('node:child_process');
const fs=require('node:fs');const fsp=fs.promises;const path=require('node:path');const readline=require('node:readline');
const args=process.argv.slice(1),value=flag=>{const i=args.indexOf(flag);return i>=0?args[i+1]:null};
const qa=value('--qa-state');
if(qa&&!path.isAbsolute(qa))throw Error('Absolute QA state required');
const trace=step=>{if(qa){fs.mkdirSync(qa,{recursive:true,mode:0o700});fs.appendFileSync(path.join(qa,'launch.log'),step+'\n',{mode:0o600})}};
trace('entrypoint');
if(qa)app.disableHardwareAcceleration();
app.setName(qa?'ReseauMaisonTest-'+require('node:crypto').createHash('sha256').update(qa).digest('hex').slice(0,12):'Réseau maison Local');app.setPath('userData',qa||path.join(app.getPath('appData'),'ReseauMaisonLocal'));
trace('user-data-set');
const locked=app.requestSingleInstanceLock();if(!locked){app.quit();}else{
trace('instance-locked');
let win,child,origin,nativeKey,closing=false,ready=false;
const root=app.isPackaged?process.resourcesPath:app.getAppPath(),engine=path.join(root,'engine');
const safeExternal=url=>{try{const u=new URL(url);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password}catch{return false}};
const openLocal=async()=>{if(win&&!win.isDestroyed()&&origin){await win.webContents.session.clearStorageData({origin,storages:['serviceworkers','cachestorage']});await win.loadURL(origin+'/desktop-start')}};
async function vault(request){
 if(!/^[a-f0-9]{32}$/.test(request.id)||!/^vault:[a-f0-9]{32}$/.test(request.key)||!['get','set','delete'].includes(request.op))throw Error('Invalid vault operation');
 if(process.platform!=='darwin')throw Error('The embedded engine owns the Windows DPAPI vault');
 const dir=path.join(app.getPath('userData'),'credentials');await fsp.mkdir(dir,{recursive:true,mode:0o700});const file=path.join(dir,request.key.slice(6)+'.bin');
 if(request.op==='delete'){await fsp.rm(file,{force:true});return null}
 if(!await safeStorage.isAsyncEncryptionAvailable())throw Error('OS credential store unavailable');
 if(request.op==='set'){
  if(typeof request.value!=='string'||request.value.length>50000)throw Error('Credential too large');
  const cipher=await safeStorage.encryptStringAsync(request.value),tmp=file+'.prepared';await fsp.writeFile(tmp,cipher,{mode:0o600});await fsp.rename(tmp,file);return null;
 }
 const info=await fsp.lstat(file);if(!info.isFile()||info.isSymbolicLink()||info.size>100000)throw Error('Invalid credential file');
 const decrypted=await safeStorage.decryptStringAsync(await fsp.readFile(file));
 if(decrypted.shouldReEncrypt){const cipher=await safeStorage.encryptStringAsync(decrypted.result);await fsp.writeFile(file,cipher,{mode:0o600})}
 return decrypted.result;
}
async function start(){
 trace('app-ready');
 const state=path.join(app.getPath('userData'),'state');await fsp.mkdir(state,{recursive:true,mode:0o700});
 const python=process.platform==='win32'?path.join(root,'runtime','win','python.exe'):path.join(root,'runtime','mac','Python.framework','Versions','3.15','bin','python3.15');
 const env={...process.env};for(const key of Object.keys(env))if(key.startsWith('PYTHON')||key.startsWith('DYLD_'))delete env[key];
 env.PYTHONNOUSERSITE='1';if(process.platform==='darwin')env.SSL_CERT_FILE='/etc/ssl/cert.pem';
 const command=['-I','-B',path.join(engine,'server','desktop.py'),'--state',state,...(qa?['--testing']:[])];
 child=spawn(python,command,{cwd:engine,env,stdio:['pipe','pipe','pipe'],windowsHide:true});
 let stderr='';child.stderr.on('data',d=>{stderr=(stderr+d.toString()).slice(-1000)});
 const lines=readline.createInterface({input:child.stdout});
 lines.on('line',line=>{if(line.length>100000)return;let message;try{message=JSON.parse(line)}catch{return}
  if(qa&&message.type==='startup'&&['python-entrypoint','python-imports-ready'].includes(message.step)){trace(message.step)}
  else if(message.type==='vault'){
   vault(message).then(result=>{if(!child.killed)child.stdin.write(JSON.stringify({type:'vault-result',id:message.id,ok:true,value:result})+'\n')}).catch(()=>{if(!child.killed)child.stdin.write(JSON.stringify({type:'vault-result',id:message.id,ok:false})+'\n')});
  }else if(message.type==='ready'&&!ready){
   try{const u=new URL(message.origin);if(u.protocol!=='http:'||u.hostname!=='127.0.0.1'||!u.port||typeof message.nativeKey!=='string'||message.nativeKey.length<40)throw Error();origin=message.origin;nativeKey=message.nativeKey;ready=true;trace('engine-ready');createWindow(state)}catch{fail()}
  }
 });
 child.on('error',error=>{trace('backend-spawn-error:'+error.code);fail()});child.on('exit',(code,signal)=>{trace('backend-exit:'+code+':'+signal);if(!closing)fail()});
 setTimeout(()=>{if(!ready&&!closing){if(qa)trace('startup-diagnostic:'+stderr);fail()}},20000).unref();
}
function fail(){if(closing)return;closing=true;if(qa)trace('backend-start-failed');else dialog.showErrorBox('Réseau maison Local','Le moteur local ne peut pas démarrer. Réouvre l’application. Tes données restent conservées ; aucun autre service n’a été modifié.');app.quit()}
function createWindow(state){
 win=new BrowserWindow({width:1320,height:880,minWidth:420,minHeight:600,title:'Réseau maison Local',backgroundColor:'#f4f6f5',show:false,webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true,webSecurity:true,webviewTag:false,devTools:!!qa}});
 trace('window-created');
 win.webContents.session.webRequest.onBeforeSendHeaders({urls:[origin+'/desktop-start']},(details,callback)=>{const headers={...details.requestHeaders};if(details.webContentsId===win.webContents.id)headers['X-Desktop-Access']=nativeKey;callback({requestHeaders:headers})});
 win.webContents.session.setPermissionRequestHandler((_web,_permission,callback)=>callback(false));
 win.webContents.setWindowOpenHandler(({url})=>{if(safeExternal(url))void shell.openExternal(url);return{action:'deny'}});
 win.webContents.on('will-navigate',(event,url)=>{if(!url.startsWith(origin+'/')){event.preventDefault();if(safeExternal(url))void shell.openExternal(url)}});
 win.webContents.on('will-attach-webview',e=>e.preventDefault());
 win.once('ready-to-show',()=>win.show());win.on('closed',()=>{win=null;app.quit()});
 win.webContents.on('did-finish-load',async()=>{
  if(!qa||!win?.webContents.getURL().startsWith(origin+'/'))return;
  trace('document-loaded');
  const cookies=await win.webContents.session.cookies.get({url:origin});
  const storage={cookies:cookies.map(c=>({name:c.name,value:c.value,domain:c.domain,path:c.path,expires:c.expirationDate||-1,httpOnly:c.httpOnly,secure:c.secure,sameSite:'Strict'})),origins:[]};
  await fsp.writeFile(path.join(qa,'browser-state.json'),JSON.stringify(storage),{mode:0o600});await fsp.writeFile(path.join(qa,'ready.json'),JSON.stringify({origin,pid:process.pid,backendPid:child.pid,state}),{mode:0o600});
 });
 ipcMain.handle('local-renew',event=>{if(event.sender===win?.webContents&&event.senderFrame?.url.startsWith(origin+'/'))openLocal()});
 Menu.setApplicationMenu(Menu.buildFromTemplate([{label:'Réseau maison',submenu:[{label:'Connexions et réglages',click:()=>win?.webContents.executeJavaScript("window.dispatchEvent(new Event('reseau-open-setup'))")},{label:'Recharger la connexion locale',accelerator:'CmdOrCtrl+R',click:openLocal},{role:'quit'}]},{role:'editMenu'},{label:'Affichage',submenu:[{role:'togglefullscreen'},{role:'resetZoom'},{role:'zoomIn'},{role:'zoomOut'}]}]));
 openLocal();
 if(qa)setTimeout(async()=>{try{const status=await win.webContents.executeJavaScript("({heading:document.querySelector('h1')?.innerText,nodeIntegration:typeof require!=='undefined',desktopBridge:typeof window.reseauDesktop?.renew==='function'})");await fsp.writeFile(path.join(qa,'ui.json'),JSON.stringify(status),{mode:0o600});const image=await win.webContents.capturePage();await fsp.writeFile(path.join(qa,'window.png'),image.toPNG())}catch{}},1800);
}
app.on('second-instance',()=>{win?.show();win?.focus()});
app.on('before-quit',()=>{closing=true;if(child&&!child.killed)child.kill()});app.on('window-all-closed',()=>app.quit());
app.whenReady().then(start).catch(fail);
}
