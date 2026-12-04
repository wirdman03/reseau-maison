from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from http.client import HTTPConnection
from unittest.mock import patch
import json,sys,unittest
import urllib.error
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'server'));sys.path.insert(0,str(ROOT))
from desktop import make_app
from vault import MemoryVault
from connections import origin

SECRET='SYNTHETIC_ONLY_CREDENTIAL_CANARY_1947'
class Fixture(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path=='/api/states':
   if self.headers.get('Authorization')!='Bearer '+SECRET:self.send_response(401);self.end_headers();return
   raw=json.dumps([{'entity_id':'light.fixture','state':'on','attributes':{'friendly_name':'Lampe de démonstration'}},{'entity_id':'switch.fixture','state':'off','attributes':{'friendly_name':'Prise de démonstration'}}]).encode()
  elif self.path=='/status/sessions':
   if self.headers.get('X-Plex-Token')!=SECRET:self.send_response(401);self.end_headers();return
   raw=b'<MediaContainer size="0"></MediaContainer>'
  else:raw=b'<html>Fictitious equipment only</html>'
  self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)

class Guided(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.fixture=ThreadingHTTPServer(('127.0.0.1',0),Fixture);Thread(target=cls.fixture.serve_forever,daemon=True).start();cls.address='http://127.0.0.1:'+str(cls.fixture.server_port)
 @classmethod
 def tearDownClass(cls):cls.fixture.shutdown();cls.fixture.server_close()
 def setUp(self):
  self.tmp=TemporaryDirectory();self.path=Path(self.tmp.name);self.vault=MemoryVault();self.server=make_app(self.path,ROOT/'dist',self.vault,True);Thread(target=self.server.serve_forever,daemon=True).start();self.cookie=''
 def tearDown(self):self.server.shutdown();self.server.server_close();self.tmp.cleanup()
 def req(self,path='/api/v1/setup',data=None,auth=True,origin_ok=True,native=False):
  c=HTTPConnection('127.0.0.1',self.server.server_port);headers={}
  if auth:headers['Cookie']=self.cookie
  if native:headers['X-Desktop-Access']=self.server.native_key
  if data is not None:headers.update({'Content-Type':'application/json','Origin':'http://127.0.0.1:'+str(self.server.server_port) if origin_ok else 'https://foreign.invalid'})
  c.request('POST' if data is not None else 'GET',path,body=json.dumps(data) if data is not None else None,headers=headers);r=c.getresponse();payload=r.read();result=(r.status,dict(r.getheaders()),json.loads(payload) if payload and 'application/json' in r.getheader('Content-Type','') else payload);c.close();return result
 def login(self):
  r=self.req('/desktop-start',native=True);self.assertEqual(r[0],303);self.cookie=r[1]['Set-Cookie'].split(';')[0]
 def test_empty_install_requires_native_auth_and_never_collects(self):
  self.assertEqual(self.req(auth=False)[0],401);self.assertEqual(self.req('/desktop-start')[0],401);self.login()
  with patch('subprocess.run',side_effect=AssertionError('No consent, no command')):data=self.server.monitor.cycle()
  self.assertEqual(data['network']['entities'],[]);self.assertEqual(data['services'],[]);self.assertFalse(self.req()[2]['completed'])
 def test_csrf_consent_and_unknown_actions(self):
  self.login();self.assertEqual(self.req('/api/v1/setup/detect',{},origin_ok=False)[0],403)
  with patch('connections.machine_metadata',side_effect=AssertionError('No consent')):self.assertEqual(self.req('/api/v1/setup/detect',{})[0],400)
  self.assertEqual(self.req('/api/v1/setup/execute',{'command':'anything'})[0],404)
  with patch('connections.read_url',side_effect=AssertionError('No consent')):self.assertEqual(self.req('/api/v1/setup/test',{'kind':'http','name':'Test','address':self.address})[0],400)
 def test_guided_http_router_and_relaunch_preserve_choices(self):
  self.login();self.assertEqual(self.req('/api/v1/setup/choices',{'pages':['map','services']})[0],200)
  with patch('connections.machine_metadata',return_value={'name':'Ordinateur fictif','ips':['192.0.2.50'],'gateway':'192.0.2.1'}):self.assertEqual(self.req('/api/v1/setup/detect',{'approved':True})[0],200)
  test=self.req('/api/v1/setup/test',{'kind':'http','name':'Application fictive','address':self.address,'approved':True,'hostId':'local-machine'})
  self.assertEqual(test[0],200);self.assertEqual(self.req('/api/v1/setup/enable',{'testId':test[2]['testId']})[0],200)
  self.assertTrue(self.server.monitor.snapshot()['services'][0]['reachable'])
  self.req('/api/v1/setup/finish',{});new=make_app(self.path,ROOT/'dist',MemoryVault(),True)
  try:self.assertTrue(new.guided.status()['completed']);self.assertEqual(len(new.guided.status()['connections']),1)
  finally:new.server_close()
 def test_ha_secret_not_in_config_and_entities_require_selection(self):
  self.login();test=self.req('/api/v1/setup/test',{'kind':'home-assistant','name':'Maison fictive','address':self.address,'secret':SECRET,'approved':True,'hostName':'Serveur fictif','hostScope':'home'})
  self.assertEqual(test[0],200);self.assertNotIn(SECRET,json.dumps(test[2]));nonce=test[2]['testId']
  enabled=self.req('/api/v1/setup/enable',{'testId':nonce,'entityIds':['light.fixture']});self.assertEqual(enabled[0],200)
  config=(self.path/'config.json').read_text();self.assertNotIn(SECRET,config);self.assertEqual(len(self.server.config['profile']['automationInventory']['devices']),1)
  from kit import load
  restored=load(self.path);self.assertTrue(restored['collectors'][0]['tokenFile'].startswith('vault:'))
  self.assertEqual(len(self.server.monitor.snapshot()['network']['entities']),4)
  cid=enabled[2]['connections'][0]['id'];self.assertEqual(self.req('/api/v1/setup/disconnect',{'id':cid})[0],200);self.assertEqual(self.vault.values,{})
 def test_service_host_is_explicit_and_outside_is_not_home(self):
  self.login();r=self.req('/api/v1/setup/test',{'kind':'http','name':'Extérieur fictif','address':self.address,'approved':True,'hostName':'Hôte distant','hostScope':'outside'})
  self.assertEqual(self.req('/api/v1/setup/enable',{'testId':r[2]['testId']})[0],200)
  h=self.server.config['profile']['hosts'][0];self.assertEqual(h['siteId'],'outside')
 def test_bad_url_and_secret_provider_error_never_echo_credentials(self):
  self.login()
  for address in ['file:///tmp/private','http://169.254.169.254','http://user:password@192.0.2.1','http://service.example.invalid']:
   self.assertEqual(self.req('/api/v1/setup/test',{'kind':'http','name':'Test','address':address,'approved':True})[0],400)
  r=self.req('/api/v1/setup/test',{'kind':'home-assistant','name':'Test','address':self.address,'secret':'invalid-'+SECRET,'approved':True})
  self.assertEqual(r[0],400);self.assertNotIn(SECRET,json.dumps(r[2]));self.assertEqual(self.server.config['collectors'],[])
 def test_import_contract_is_validated_without_commands(self):
  self.login();doc={'version':2,'checkedAt':'2026-12-04T12:00:00+00:00','entities':[{'id':'import:device','type':'device','name':'Objet fictif'}],'observations':[],'links':[]}
  r=self.req('/api/v1/setup/test',{'kind':'network-json','name':'Lecture fictive','namespace':'import','document':doc,'approved':True});self.assertEqual(r[0],200)
  with patch('subprocess.run',side_effect=AssertionError('JSON cannot execute commands')):enabled=self.req('/api/v1/setup/enable',{'testId':r[2]['testId']})
  self.assertEqual(enabled[0],200);self.assertTrue(any(e['id']=='import:device' for e in self.server.monitor.snapshot()['network']['entities']))
 def test_basic_router_is_limited_not_universal_discovery(self):
  self.login();r=self.req('/api/v1/setup/test',{'kind':'router-basic','name':'Box fictive','address':self.address,'approved':True})
  self.assertTrue(r[2]['limited']);self.assertEqual(self.req('/api/v1/setup/enable',{'testId':r[2]['testId']})[0],200)
  self.assertEqual(self.server.monitor.snapshot()['devices'],[])
 def test_protected_http_is_available_and_invalid_entity_never_stores_secret(self):
  self.login()
  with patch('connections.read_url',side_effect=urllib.error.HTTPError(self.address,401,'Protected',{},None)):
   result=self.req('/api/v1/setup/test',{'kind':'http','name':'Protégé fictif','address':self.address,'approved':True,'hostName':'Serveur fictif'})
  self.assertEqual(result[0],200);self.assertIn('protégé',result[2]['summary'])
  result=self.req('/api/v1/setup/test',{'kind':'home-assistant','name':'Maison fictive','address':self.address,'secret':SECRET,'remember':True,'approved':True,'hostName':'Serveur fictif'})
  self.assertEqual(self.req('/api/v1/setup/enable',{'testId':result[2]['testId'],'entityIds':['light.not_allowed']})[0],400);self.assertEqual(self.vault.values,{})
if __name__=='__main__':unittest.main()
