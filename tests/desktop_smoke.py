"""Native app + embedded backend + OS vault, synthetic equipment only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer
from http.client import HTTPConnection
import argparse,json,os,signal,subprocess,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_guided import Fixture,SECRET
def main():
 p=argparse.ArgumentParser();p.add_argument('application');p.add_argument('--evidence');p.add_argument('--arch',choices=['arm64','x86_64']);p.add_argument('--direct',action='store_true',help='CI diagnostic: launch the packaged bundle executable directly');args=p.parse_args();application=Path(args.application).resolve()
 class Equipment(Fixture):
  reads=[]
  def do_GET(self):
   if self.path=='/api/states':self.reads.append(self.headers.get('Authorization')=='Bearer '+SECRET)
   super().do_GET()
 fixture=ThreadingHTTPServer(('127.0.0.1',0),Equipment);Thread(target=fixture.serve_forever,daemon=True).start();address='http://127.0.0.1:'+str(fixture.server_port)
 with TemporaryDirectory(prefix='reseau-native-smoke-') as directory:
  state=Path(directory);running=None;ready=None
  def stop():
   nonlocal running
   if ready:
    if os.name=='nt':subprocess.run(['taskkill','/PID',str(ready['pid']),'/T','/F'],capture_output=True)
    else:
     try:os.kill(ready['pid'],signal.SIGTERM)
     except ProcessLookupError:pass
   elif sys.platform=='darwin':
    for line in subprocess.check_output(['ps','-axo','pid=,command='],text=True).splitlines():
     parts=line.strip().split(None,1)
     if len(parts)==2 and parts[1].startswith(str(application)+'/Contents/MacOS/') and '--qa-state '+str(state) in parts[1]:
      try:os.kill(int(parts[0]),signal.SIGTERM)
      except ProcessLookupError:pass
   if running:
    try:running.wait(timeout=10)
    except subprocess.TimeoutExpired:running.terminate()
   time.sleep(1)
  def launch():
   nonlocal running,ready
   for name in ['ready.json','ui.json']:(state/name).unlink(missing_ok=True)
   if sys.platform=='darwin' and args.direct:running=subprocess.Popen([str(application/'Contents/MacOS/Reseau maison Local'),'--qa-state',str(state)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   elif sys.platform=='darwin':subprocess.run(['/usr/bin/open',*(['--arch',args.arch] if args.arch else []),'-n',str(application),'--args','--qa-state',str(state)],check=True)
   else:running=subprocess.Popen([str(application),'--qa-state',str(state)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   for _ in range(450):
    if (state/'ready.json').exists() and (state/'ui.json').exists():break
    time.sleep(.2)
   ready=json.loads((state/'ready.json').read_text());ui=json.loads((state/'ui.json').read_text());assert ui['nodeIntegration'] is False and ui['desktopBridge'] is True
   cookies=json.loads((state/'browser-state.json').read_text())['cookies'];cookie='; '.join(c['name']+'='+c['value'] for c in cookies)
   return ready['origin'],cookie,ui
  def request(path='/api/v1/setup',data=None,authenticated=True):
   port=int(origin.rsplit(':',1)[1]);c=HTTPConnection('127.0.0.1',port,timeout=55);headers={'Cookie':cookie} if authenticated else {}
   if data is not None:headers.update({'Origin':origin,'Content-Type':'application/json'})
   c.request('POST' if data is not None else 'GET',path,json.dumps(data) if data is not None else None,headers);r=c.getresponse();body=r.read();status=r.status;c.close();value=json.loads(body) if body else {};return status,value
  try:
   origin,cookie,ui=launch();assert 'Votre réseau' in ui['heading'];assert request(authenticated=False)[0]==401;assert request('/desktop-start')[0]==401
   status,initial=request();assert status==200 and initial['connections']==[] and not initial['completed']
   status,test=request('/api/v1/setup/test',{'kind':'home-assistant','name':'Maison fictive','address':address,'secret':SECRET,'remember':True,'approved':True,'hostName':'Serveur fictif','hostScope':'home'});assert status==200,test
   status,enabled=request('/api/v1/setup/enable',{'testId':test['testId'],'entityIds':['light.fixture']});assert status==200,enabled
   assert enabled['connections'][0]['status']=='ok'
   status,custom=request('/api/v1/setup/test',{'kind':'network-http-json','namespace':'nativeapi','name':'Source générique fictive','address':address+'/api/states','authMode':'bearer','secret':SECRET,'remember':True,'approved':True,'mapping':{'fields':{'id':'/entity_id','name':'/attributes/friendly_name'}}});assert status==200,custom
   assert request('/api/v1/setup/enable',{'testId':custom['testId']})[0]==200
   status,declared=request('/api/v1/setup/upsert',{'entity':{'type':'access','accessKind':'tunnel','name':'Accès de fournisseur libre'}});assert status==200,declared
   assert request('/api/v1/setup/finish',{})[0]==200
   assert SECRET not in (state/'state/config.json').read_text();ciphers=list((state/'credentials').glob('*.bin'));assert len(ciphers)==2 and all(SECRET.encode() not in file.read_bytes() for file in ciphers)
   old_origin=origin;stop();origin,cookie,ui=launch();assert origin==old_origin;status,reopened=request();assert status==200,(status,reopened);assert reopened['completed'] and len(reopened['connections'])==2
   for _ in range(30):
    if all(c['status']=='ok' for c in request()[1]['connections']):break
    time.sleep(.3)
   assert all(c['status']=='ok' for c in request()[1]['connections']),'Encrypted access did not survive restart'
   assert any(e['name']=='Accès de fournisseur libre' and e['type']=='access' for e in request()[1]['elements'])
   report={'nativeLaunch':True,'freshState':True,'noDefaultSources':True,'nodeIntegration':False,'authenticationRequired':True,'encryptedVault':True,'persistentAccessAfterRestart':True,'genericApiAfterRestart':True,'manualTopologyPreserved':True,'onboardingNotRepeated':True,'stableOrigin':True,'syntheticEquipmentOnly':True,'platform':sys.platform,'requestedArchitecture':args.arch,'launchMode':'direct-bundle' if args.direct else 'launch-services' if sys.platform=='darwin' else 'windows-executable'}
   if args.evidence:
    evidence=Path(args.evidence);evidence.mkdir(parents=True,exist_ok=True);(evidence/'native-smoke.json').write_text(json.dumps(report,indent=2)+'\n')
   print(json.dumps(report))
  except Exception as problem:
   diagnostic={'platform':sys.platform,'errorType':type(problem).__name__,'launchTrace':(state/'launch.log').read_text()[-2000:] if (state/'launch.log').exists() else None,'readyPresent':(state/'ready.json').exists(),'uiPresent':(state/'ui.json').exists(),'fixtureAuthorizedReads':sum(Equipment.reads),'fixtureDeniedReads':len(Equipment.reads)-sum(Equipment.reads),'credentialFiles':len(list((state/'credentials').glob('*.bin')))}
   if args.evidence:
    evidence=Path(args.evidence);evidence.mkdir(parents=True,exist_ok=True);(evidence/'failure-summary.json').write_text(json.dumps(diagnostic,indent=2)+'\n')
   print(json.dumps(diagnostic),flush=True);raise
  finally:stop();fixture.shutdown();fixture.server_close()
if __name__=='__main__':main()
