from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import base64,json,math,subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'server'));sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
import test_guided as guided_harness
Fixture=guided_harness.Fixture;SECRET=guided_harness.SECRET
from desktop import make_app
from kit import blank_profile
from vault import MemoryVault
from universal import pointer,options,rows_document,imported,source_headers,neighbors_document,neighbor_rows,endpoint

class Equipment(Fixture):
 calls=[]
 def do_GET(self):
  self.calls.append((self.path,self.headers.get('Authorization'),self.headers.get('X-Read-Key')))
  if self.path=='/vendor/devices':
   if self.headers.get('Authorization')!='Bearer '+SECRET:self.send_response(401);self.end_headers();return
   raw=json.dumps({'data':{'clients':[{'uid':'référence fournie/42','label':'Appareil fournisseur libre','address':'192.0.2.91','active':True,'unselected_secret':'UNSELECTED_SECRET_CANARY'}]}}).encode()
   self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
  elif self.path=='/redirect':self.send_response(302);self.send_header('Location','/must-not-follow');self.end_headers()
  else:super().do_GET()

class UniversalConnections(unittest.TestCase):
 setUp=guided_harness.Guided.setUp;tearDown=guided_harness.Guided.tearDown;req=guided_harness.Guided.req;login=guided_harness.Guided.login
 @classmethod
 def setUpClass(cls):
  cls.fixture=ThreadingHTTPServer(('127.0.0.1',0),Equipment);Thread(target=cls.fixture.serve_forever,daemon=True).start();cls.address='http://127.0.0.1:'+str(cls.fixture.server_port)
 @classmethod
 def tearDownClass(cls):cls.fixture.shutdown();cls.fixture.server_close()
 def add(self,kind,name,**fields):
  old={e['id'] for e in self.server.guided.status()['elements']};r=self.req('/api/v1/setup/upsert',{'entity':{'type':kind,'name':name,**fields}});self.assertEqual(r[0],200,r[2]);return next(e for e in r[2]['elements'] if e['id'] not in old and e['type']==kind)
 def test_all_roles_work_without_brand_or_network_access(self):
  self.login()
  with patch('connections.read_url',side_effect=AssertionError('No remote call')),patch('universal.subprocess.run',side_effect=AssertionError('No discovery command')):
   site=self.add('site','Site libre');router=self.add('router','Box sans API',siteId=site['id'],provider='Fabricant libre');network=self.add('network','Segment personnel',parentId=router['id'],siteId=site['id']);access=self.add('access','Mon accès',accessKind='relay',provider='Mon fournisseur',siteId=site['id']);host=self.add('host','Serveur au choix',networkId=network['id'],siteId=site['id']);service=self.add('service','Application au choix',hostId=host['id']);device=self.add('device','Objet au choix',networkId=network['id'])
  net=self.server.monitor.snapshot()['network'];self.assertEqual({e['type'] for e in net['entities']},{'site','router','network','access','host','service','device'});self.assertTrue(all(e['presence']=='configured' for e in net['entities']));self.assertEqual(next(e for e in net['entities'] if e['id']==service['id'])['hostId'],host['id'])
 def test_references_cycles_and_source_owned_ids_are_protected(self):
  self.login();a=self.add('network','A');b=self.add('network','B',parentId=a['id'])
  self.assertEqual(self.req('/api/v1/setup/upsert',{'entity':{**a,'parentId':b['id']}})[0],400)
  self.assertEqual(self.req('/api/v1/setup/upsert',{'entity':{'type':'service','name':'Wrong host','hostId':a['id']}})[0],400)
  self.assertEqual(self.req('/api/v1/setup/upsert',{'entity':{'type':'device','name':'Foreign','id':'source:controlled'}})[0],400)
  self.assertEqual(self.req('/api/v1/setup/remove',{'id':a['id']})[0],400)
 def test_manual_remove_does_not_reappear_from_discovery_on_restart(self):
  self.login();item=self.add('device','Temporaire');self.assertIn(item['id'],self.server.monitor.history);self.assertEqual(self.req('/api/v1/setup/remove',{'id':item['id']})[0],200)
  new=make_app(self.path,ROOT/'dist',MemoryVault(),True)
  try:self.assertNotIn(item['id'],{e['id'] for e in new.monitor.cycle()['network']['entities']})
  finally:new.server_close()
 def test_csv_import_maps_chosen_fields_without_secrets_or_presence_claims(self):
  self.login();data='Identifiant;Nom;Adresse/IP;actif;secret\n42;Appareil exporté;192.0.2.42;online;UNSELECTED_SECRET_CANARY\n'
  r=self.req('/api/v1/setup/test',{'kind':'network-import','name':'Export quelconque','namespace':'vendorcsv','fileFormat':'csv','fileText':data,'mapping':{'fields':{'id':'/Identifiant','name':'/Nom','ips':'/Adresse~1IP','presence':'/actif'}},'approved':True});self.assertEqual(r[0],200,r[2]);self.assertEqual(r[2]['capabilities']['preview'][0]['presence'],'unknown');self.assertNotIn('UNSELECTED_SECRET_CANARY',json.dumps(r[2]));self.assertEqual(self.req('/api/v1/setup/enable',{'testId':r[2]['testId']})[0],200)
  for path in self.path.rglob('*.json'):self.assertNotIn('UNSELECTED_SECRET_CANARY',path.read_text())
  self.assertEqual(self.server.monitor.snapshot()['devices'][0]['name'],'Appareil exporté')
 def test_generic_live_api_auth_scoping_reconnect_and_stop(self):
  self.login();mapping={'rowsPath':'/data/clients','fields':{'id':'/uid','name':'/label','ips':'/address','presence':'/active'},'provider':'Choix utilisateur'}
  payload={'kind':'network-http-json','name':'API libre','address':self.address+'/vendor/devices','namespace':'myapi','authMode':'bearer','secret':SECRET,'remember':True,'mapping':mapping,'approved':True}
  r=self.req('/api/v1/setup/test',payload);self.assertEqual(r[0],200,r[2]);self.assertEqual(r[2]['capabilities']['preview'][0]['presence'],'online');first=r[2]['capabilities']['preview'][0]['id'];self.assertEqual(self.req('/api/v1/setup/enable',{'testId':r[2]['testId']})[0],200)
  self.assertNotIn(SECRET,(self.path/'config.json').read_text());self.assertNotIn('UNSELECTED_SECRET_CANARY',json.dumps(self.server.monitor.snapshot()));self.assertEqual(self.server.monitor.snapshot()['devices'][0]['id'],first)
  new=make_app(self.path,ROOT/'dist',self.vault,True)
  try:self.assertEqual(new.monitor.cycle()['devices'][0]['id'],first)
  finally:new.server_close()
  r=self.req('/api/v1/setup/test',{**payload,'reconnectId':'myapi'});self.assertEqual(r[0],200);self.assertEqual(self.req('/api/v1/setup/enable',{'testId':r[2]['testId']})[0],200);self.assertEqual(self.req('/api/v1/setup/disconnect',{'id':'myapi'})[0],200);self.assertEqual(self.vault.values,{})
  with patch('universal.read_url',side_effect=AssertionError('Stopped reader')):self.server.monitor.cycle()
 def test_api_requires_approval_and_never_follows_redirects(self):
  self.login();payload={'kind':'network-http-json','name':'Test','address':self.address+'/redirect','namespace':'redirect','format':'v2'}
  with patch('connections.http_document',side_effect=AssertionError('Not approved')):self.assertEqual(self.req('/api/v1/setup/test',payload)[0],400)
  Equipment.calls.clear();self.assertEqual(self.req('/api/v1/setup/test',{**payload,'approved':True})[0],400);self.assertEqual([c[0] for c in Equipment.calls],['/redirect']);self.assertEqual(self.server.config['collectors'],[])
 def test_tcp_probe_has_a_real_host_and_does_not_claim_application_health(self):
  self.login();r=self.req('/api/v1/setup/test',{'kind':'service-probe','name':'Port fictif','protocol':'tcp','probeHost':'127.0.0.1','probePort':self.fixture.server_port,'hostName':'Hôte fictif','hostScope':'outside','approved':True});self.assertEqual(r[0],200,r[2]);self.assertIn('non qualifié',r[2]['summary']);self.assertEqual(self.req('/api/v1/setup/enable',{'testId':r[2]['testId']})[0],200);snapshot=self.server.monitor.snapshot();self.assertTrue(snapshot['services'][0]['reachable']);self.assertEqual(self.server.config['profile']['hosts'][0]['siteId'],'outside')
 def test_assistant_export_is_explicit_and_contains_no_access_configuration(self):
  self.login();self.add('host','Un hôte',ips=['192.0.2.8']);self.assertEqual(self.req('/api/v1/setup/assistant-export',{})[0],400);r=self.req('/api/v1/setup/assistant-export',{'approved':True});self.assertEqual(r[0],200);self.assertFalse(r[2]['containsSecrets']);self.assertEqual(r[2]['format'],'reseau-maison-assistant-context');raw=json.dumps(r[2]);self.assertNotIn('vault:',raw);self.assertNotIn('config.json',raw);self.assertNotIn('tokenFile',raw);self.assertIn('192.0.2.8',raw)
 def test_new_mutations_require_owner_cookie_and_origin(self):
  for action in ['upsert','remove','assistant-export']:
   self.assertEqual(self.req('/api/v1/setup/'+action,{},auth=False)[0],401)
   self.login();self.assertEqual(self.req('/api/v1/setup/'+action,{},origin_ok=False)[0],403)

class MappingAndDiscovery(unittest.TestCase):
 def test_json_pointer_escapes_and_arbitrary_provider_names(self):
  self.assertEqual(pointer({'a/b':{'~key':[4]}},'/a~1b/~0key/0'),4)
  for provider in ['Un VPN','Un autre tunnel','Mon relais','Hébergeur indépendant']:
   mapping=options({'entityType':'access','fields':{'id':'/clé','name':'/label'},'provider':provider},blank_profile());source={'id':'arbitrary','mapping':mapping};a=rows_document([{'clé':'valeur/è','label':'Mon accès'}],source,blank_profile());b=rows_document([{'clé':'valeur/è','label':'Renommé'}],source,blank_profile());self.assertEqual(a['entities'][0]['id'],b['entities'][0]['id']);self.assertEqual(a['entities'][0]['provider'],provider)
 def test_invalid_mapping_duplicate_ids_ips_and_metrics_fail_closed(self):
  for path in ['__import__(os)','/a~2b',3]:
   with self.assertRaises(ValueError):options({'fields':{'id':path}},blank_profile())
  for rows in [[{'id':'same'},{'id':'same'}],[{'name':'No id'}],[{'id':'one','ips':['invalid']}],[{'id':'one','bps':math.inf}],[{'id':'one','bps':'123'}]]:
   mapping=options({'fields':{'id':'/id','ips':'/ips','downBps':'/bps'}},blank_profile())
   with self.assertRaises(ValueError):rows_document(rows,{'id':'custom','mapping':mapping},blank_profile())
  with self.assertRaises(ValueError):imported('a,a\n1,2\n','csv')
 def test_auth_header_modes_are_bounded_and_secrets_cannot_enter_url(self):
  self.assertEqual(source_headers({'authMode':'basic'},'user:pass')['Authorization'],'Basic '+base64.b64encode(b'user:pass').decode());self.assertEqual(source_headers({'authMode':'header','headerName':'X-Read-Key'},SECRET),{'X-Read-Key':SECRET})
  for target in ['https://service.example/api?token=private','https://user:pass@service.example/api','file:///etc/passwd']:
   with self.assertRaises(ValueError):endpoint(target)
  for key in ['Host','Cookie','X-Read\r\nHost']:
   with self.assertRaises(ValueError):source_headers({'authMode':'header','headerName':key},SECRET)
 def test_mac_and_windows_neighbor_cache_is_partial_and_not_presence(self):
  mac='? (192.0.2.2) at a:b:c:d:e:f on en0 ifscope [ethernet]\n? (192.0.2.3) at a:b:c:d:e:f on en0 ifscope [ethernet]\n? (224.0.0.1) at 1:0:5e:0:0:1 on en0\n'
  with patch('universal.subprocess.run',return_value=subprocess.CompletedProcess([],0,mac.encode())) as run:
   rows=neighbor_rows('Darwin');self.assertEqual(run.call_args.args[0],['/usr/sbin/arp','-an'])
  win=[{'IPAddress':'192.0.2.2','LinkLayerAddress':'0a-0b-0c-0d-0e-0f','InterfaceIndex':4},{'IPAddress':'fe80::1','LinkLayerAddress':'0a-0b-0c-0d-0e-0f','InterfaceIndex':4}]
  with patch('universal.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(win).encode())) as run:
   windows=neighbor_rows('Windows');self.assertIn('Get-NetNeighbor',run.call_args.args[0][-1]);self.assertNotIn('Set-Net',run.call_args.args[0][-1])
  for values in [rows,windows]:
   with patch('universal.neighbor_rows',return_value=values):doc=neighbors_document({'id':'neighbors'},blank_profile())
   self.assertEqual(len(doc['entities']),1);self.assertEqual(doc['entities'][0]['presence'],'unknown');self.assertFalse(doc['completeSnapshot']);self.assertNotIn('connectionType',doc['entities'][0])
  self.assertEqual(len(rows),3)

if __name__=='__main__':unittest.main()
