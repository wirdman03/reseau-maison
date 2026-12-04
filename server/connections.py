"""Guided, explicitly approved read-only connections. No network-control API."""
from pathlib import Path
from urllib.parse import urlsplit
from http.cookiejar import Cookie,CookieJar
from threading import RLock
import base64,copy,hashlib,ipaddress,json,os,platform,re,secrets,shutil,subprocess,time,urllib.request
import urllib.error
from adapters import Sources,read_url,stamp,NoRedirect
from network_contract import document,declarations
from universal import endpoint,options,imported,rows_document,http_document,source_headers,neighbors_document,neighbor_rows,manual_entity,REFERENCE_TYPES
from runtime import atomic,Monitor
from zyxel import Zyxel

KINDS={'router-zyxel','router-basic','http','plex','home-assistant','tailscale','service-inventory','network-json','network-import','network-http-json','local-neighbors','service-probe'}
UNIVERSAL_CATALOG=[
 {'id':'router-basic','name':'Box · disponibilité HTTP(S), toute marque','scope':'Vérifie seulement l’adresse donnée. Pour ses appareils : cache local, export ou API compatible.','category':'Universels'},
 {'id':'http','name':'Service HTTP(S) · toute application','scope':'Disponibilité de l’adresse choisie ; aucun compte ni débit déduit.','category':'Universels'},
 {'id':'service-probe','name':'Service TCP ou DNS · tout fournisseur','scope':'Contrôle un seul hôte et port approuvés. Aucun balayage du réseau.','category':'Universels'},
 {'id':'local-neighbors','name':'Appareils repérés par cet ordinateur','scope':'Lit le cache de voisins local sans scanner le réseau. Liste partielle ; présence actuelle, propriétaire et type de connexion restent inconnus.','category':'Universels'},
 {'id':'network-import','name':'Importer un export CSV ou JSON','scope':'Choix des colonnes et du rattachement. Import ponctuel, aucune commande exécutée.','category':'Universels'},
 {'id':'network-http-json','name':'API JSON · box, VPN, relais ou service','scope':'GET sur une adresse précise avec les champs choisis ou le contrat v2. Actualisation en lecture seule, aucun script exécuté.','category':'Universels'},
 {'id':'network-json','name':'Importer le contrat réseau v2','scope':'Métadonnées validées : sites, box, réseaux, VPN, relais, hôtes, services et appareils. Import ponctuel.','category':'Universels'},
 {'id':'router-zyxel','name':'Zyxel NR · lecteur spécialisé','scope':'Session et tables Wi-Fi/clients ; aucune modification de la box.','category':'Lecteurs spécialisés'},
 {'id':'home-assistant','name':'Home Assistant','scope':'Entités choisies et états ; aucune commande.','category':'Lecteurs spécialisés'},
 {'id':'plex','name':'Plex','scope':'Sessions de lecture, sans titres de médias par défaut.','category':'Lecteurs spécialisés'},
 {'id':'tailscale','name':'Tailscale local','scope':'Pairs et trajets communiqués par Tailscale ; aucune route ou ACL changée.','category':'Lecteurs spécialisés'},
 {'id':'service-inventory','name':'Services Docker / macOS','scope':'Métadonnées locales de noms, ports et état ; aucun contenu ni redémarrage.','category':'Lecteurs spécialisés'}]
def identifier(prefix):return prefix+'-'+secrets.token_hex(8)
def response_status(address):
 try:return read_url(address)[0]
 except urllib.error.HTTPError as error:
  if error.code in [301,302,303,307,308,401,403]:return error.code
  raise
def text(value,limit=100):return ''.join(c for c in str(value or '') if c.isprintable())[:limit]
def origin(value,router=False,testing=False):
 if not isinstance(value,str) or len(value)>400:raise ValueError('Adresse invalide.')
 u=urlsplit(value.strip().rstrip('/'))
 if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ('','/'):raise ValueError('Indique une adresse HTTP(S) sans identifiant, chemin ou paramètre.')
 try:a=ipaddress.ip_address(u.hostname)
 except ValueError:a=None
 if a and (a.is_multicast or a.is_unspecified or a.is_link_local):raise ValueError('Cette adresse ne convient pas à un service.')
 if router and (not a or not a.is_private or a.is_loopback and not testing):raise ValueError('Indique l’adresse IP privée de la box.')
 if u.scheme=='http' and not (a and (a.is_private or a.is_loopback) or u.hostname=='localhost'):raise ValueError('Utilise HTTPS pour un service distant.')
 if u.port is not None and not 1<=u.port<=65535:raise ValueError('Port invalide.')
 return value.strip().rstrip('/')

def encode_session(client):
 return json.dumps({'key':base64.b64encode(client.key).decode(),'createdAt':client.connected_at,'cookies':[{k:getattr(c,k) for k in ['name','value','domain','path','secure','expires','discard']} for c in client.jar]},separators=(',',':'))
def restore_session(client,value):
 v=json.loads(value);key=base64.b64decode(v['key'],validate=True)
 if len(key)!=32 or len(v['cookies'])>30:raise ValueError('invalid_session')
 jar=CookieJar();host=urlsplit(client.origin).hostname
 for c in v['cookies']:
  if c['domain'].lstrip('.')!=host or not c['path'].startswith('/'):raise ValueError('invalid_session_origin')
  jar.set_cookie(Cookie(0,c['name'],c['value'],None,False,c['domain'],c['domain'].startswith('.'),c['domain'].startswith('.'),c['path'],True,c['secure'],c['expires'],c['discard'],None,None,{},False))
 client.key=key;client.jar=jar;client.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPCookieProcessor(jar))
def router_values(config,source):
 clients=config['_boxClients'];client=clients.get(source['id'])
 if client is None:
  client=Zyxel(source['baseUrl']);restore_session(client,config['_secretStore'].get(source['tokenFile']));clients[source['id']]=client
 data=client.read();at=stamp()
 # Wi-Fi identities are keyed by the hashed hardware identity. Do not emit the
 # DHCP table as a second copy of the same currently associated station.
 wifi=data.get('rows',[]);associated={r['id'].removeprefix('wifi-') for r in wifi}
 lan=[r for r in data.get('hosts',[]) if str(r.get('hardwareId','')).removeprefix('mac-') not in associated]
 return {'wifi':{'status':'ok','checkedAt':at,'data':{'rows':wifi}},'routerClients':{'status':'ok','checkedAt':at,'data':{'rows':lan}}}

def machine_metadata():
 result={'name':text(platform.node()) or 'Mon ordinateur','ips':[],'gateway':None}
 if platform.system()=='Darwin':
  r=subprocess.run(['/sbin/route','-n','get','default'],capture_output=True,text=True,timeout=3)
  gateway=re.search(r'gateway:\s+(\S+)',r.stdout);interface=re.search(r'interface:\s+(en\d+)',r.stdout)
  if gateway:
   try:result['gateway']=str(ipaddress.ip_address(gateway[1]))
   except ValueError:pass
  if interface:
   r=subprocess.run(['/usr/sbin/ipconfig','getifaddr',interface[1]],capture_output=True,text=True,timeout=3)
   try:result['ips']=[str(ipaddress.ip_address(r.stdout.strip()))]
   except ValueError:pass
 elif platform.system()=='Windows':
  r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command','Get-NetIPConfiguration | Where-Object {$_.IPv4DefaultGateway -ne $null} | Select-Object -First 1 @{n="ip";e={$_.IPv4Address.IPAddress}},@{n="gateway";e={$_.IPv4DefaultGateway.NextHop}} | ConvertTo-Json -Compress'],capture_output=True,text=True,timeout=5)
  v=json.loads(r.stdout)
  for key in ['ip','gateway']:
   try:
    raw=v.get(key);raw=raw[0] if isinstance(raw,list) else raw;address=str(ipaddress.ip_address(raw))
    if key=='ip':result['ips']=[address]
    else:result['gateway']=address
   except ValueError:pass
 return result

class Connections:
 def __init__(self,server,state,vault,testing=False):
  self.server=server;self.state=Path(state);self.vault=vault;self.testing=testing;self.pending={};self.lock=RLock();self.boxes={}
  for row in server.config['profile'].get('entities',[]):
   if row.get('id')=='home' and row.get('type')=='site':row.setdefault('manual',True)
  self.attach()
 def attach(self):
  self.server.config['_secretStore']=self.vault;self.server.config['_boxClients']=self.boxes
  self.server.monitor.c=self.server.config;self.server.monitor.sources=Sources(self.server.config)
 def save(self,c):
  clean={k:v for k,v in c.items() if not k.startswith('_')};atomic(self.state/'config.json',clean)
  self.server.config.clear();self.server.config.update(clean);self.server.monitor=Monitor(self.server.config,self.state);self.attach()
 def status(self):
  c=self.server.config;profile=c['profile'];rows=[];snapshot=self.server.monitor.snapshot()
  for row in c.get('connections',[]):
   source=next((s for s in snapshot['network']['sources'] if s['id']==row['id']),{});health=next((r for r in snapshot['services'] if r['id']==row.get('serviceId')),None)
   state='disabled' if not row.get('enabled') else 'identified' if row['kind']=='router-basic' else 'stale' if source.get('status')=='stale' else 'ok' if source.get('status')=='ok' or health and health.get('reachable') else 'error' if source.get('status') in ['error','unsupported'] or health and health.get('reachable') is False else 'checking'
   rows.append({k:row[k] for k in ['id','kind','name','address','hostId','remember','enabled','authMode','headerName','format','mapping','networkId','siteId','interface','probeHost','probePort','protocol'] if k in row}|{'status':state})
  return {'version':'1.1.0-beta.1','completed':c.get('onboarding',{}).get('completed',False),'stage':c.get('onboarding',{}).get('stage',0),'pages':profile.get('pages',[]),'connections':rows,
   'hosts':[{'id':h['id'],'name':h['name']} for h in declarations(profile) if h['type']=='host'],'gateway':c.get('onboarding',{}).get('gateway'),
   'supported':UNIVERSAL_CATALOG,'elements':[{**e,'manual':any(r.get('manual') and r['id']==e['id'] for group in ['entities','hosts','services'] for r in profile.get(group,[]))} for e in declarations(profile)]}
 def choices(self,v):
  pages=v.get('pages',[]);allowed={'overview','map','automation','infrastructure','devices','connections','users','services'}
  if not isinstance(pages,list) or not pages or any(p not in allowed for p in pages):raise ValueError('Choisis au moins une vue.')
  c=copy.deepcopy({k:v for k,v in self.server.config.items() if not k.startswith('_')});self.home(c);c['profile']['pages']=list(dict.fromkeys(['overview',*pages]));c.setdefault('onboarding',{}).update(stage=2,completed=False);self.save(c)
  return self.status()
 def detect(self,v):
  if v.get('approved') is not True:raise ValueError('Autorise cette lecture locale avant de continuer.')
  data=machine_metadata();c=copy.deepcopy({k:v for k,v in self.server.config.items() if not k.startswith('_')})
  self.home(c);hosts=c['profile']['hosts'];hosts[:]=[h for h in hosts if h['id']!='local-machine'];hosts.append({'id':'local-machine','name':data['name'],'siteId':'home','ips':data['ips'],'kind':'computer'})
  c.setdefault('onboarding',{}).update(gateway=data['gateway']);self.save(c);return {'detected':True,'name':data['name'],'gateway':data['gateway']}
 def home(self,c):
  p=c['profile'];p.setdefault('entities',[]);p['localSiteIds']=['home']
  if not any(e['id']=='home' for e in p['entities']):p['entities'].append({'id':'home','type':'site','name':p.get('houseName') or 'Ma maison','kind':'house','manual':True})
 def test(self,v):
  if v.get('approved') is not True:raise ValueError('Autorise les lectures décrites pour tester cette connexion.')
  kind=v.get('kind');name=text(v.get('name'))
  if kind not in KINDS or not name:raise ValueError('Choisis un connecteur et son nom.')
  cid=v.get('reconnectId') or identifier('reader');existing=next((r for r in self.server.config.get('connections',[]) if r['id']==cid),None)
  if v.get('reconnectId') and (not existing or existing['kind']!=kind):raise ValueError('Connexion à reprendre introuvable.')
  item={'id':cid,'kind':kind,'name':name,'approved':True};summary='Lecture réussie.';extra={};source=None;password=None;router=None;limited=kind=='router-basic'
  if kind.startswith('router-'):
   item['address']=origin(v.get('address'),True,self.testing)
   if kind=='router-zyxel':
    router=Zyxel(item['address']);router.connect(v.get('username'),v.get('password'));data=router.read();summary=f"{len(data.get('rows',[]))} associations Wi-Fi et {len(data.get('hosts',[]))} références du modem lues."
   else:
    status=response_status(item['address']);summary='La box répond. Appareils et Wi-Fi non lus : connecteur spécifique nécessaire.'
  elif kind in ['http','home-assistant','plex']:
   item['address']=endpoint(v.get('address')) if kind=='http' else origin(v.get('address'));password=v.get('secret')
   if kind!='http' and (not isinstance(password,str) or not 1<=len(password)<=4096):raise ValueError('Renseigne la clé dédiée du service.')
   if kind=='home-assistant':
    _,raw=read_url(item['address']+'/api/states',{'Authorization':'Bearer '+password});states=json.loads(raw)
    if not isinstance(states,list) or len(states)>10000:raise ValueError('Réponse Home Assistant invalide.')
    extra['entities']=[{'id':r['entity_id'],'name':text(r.get('attributes',{}).get('friendly_name') or r['entity_id'])} for r in states if isinstance(r,dict) and re.fullmatch(r'(?:light|switch|sensor|binary_sensor|climate|cover|fan)\.[a-z0-9_]+',str(r.get('entity_id','')))][:300]
    summary=f"Connexion Home Assistant valide · {len(extra['entities'])} entités disponibles."
   elif kind=='plex':
    _,raw=read_url(item['address']+'/status/sessions',{'X-Plex-Token':password})
    import xml.etree.ElementTree as ET
    if ET.fromstring(raw).tag!='MediaContainer':raise ValueError('Réponse Plex invalide.')
    summary='Accès aux sessions Plex validé. Les titres ne seront pas collectés.'
   else:
    status=response_status(item['address']);summary='Le service répond avec un accès protégé.' if status in [401,403] else 'Le service HTTP répond.'
  elif kind=='tailscale':
   binary=shutil.which('tailscale')
   if not binary and platform.system()=='Darwin':
    binary=next((str(p) for p in [Path('/usr/local/bin/tailscale'),Path('/Applications/Tailscale.app/Contents/MacOS/Tailscale')] if p.is_file()),None)
   if not binary and platform.system()=='Windows':
    candidate=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Tailscale/tailscale.exe';binary=str(candidate) if candidate.is_file() else None
   if not binary:raise ValueError('Tailscale est absent. Ce connecteur est facultatif ; installe-le seulement si tu souhaites l’utiliser.')
   response=subprocess.run([binary,'status','--json'],capture_output=True,check=True,timeout=5);payload=json.loads(response.stdout)
   if payload.get('BackendState')!='Running':raise ValueError('Connecte d’abord ton application Tailscale.')
   item['binary']=binary;summary='Lecture Tailscale validée. Aucun réglage réseau modifié.'
  elif kind=='service-inventory':
   if v.get('engine') not in ['docker','launchd']:raise ValueError('Choisis Docker ou les services macOS.')
   if v['engine']=='launchd' and platform.system()!='Darwin':raise ValueError('launchd est spécifique à macOS ; utilise Docker sur Windows.')
   if v['engine']=='docker':
    binary=shutil.which('docker')
    if not binary and platform.system()=='Darwin':
     binary=next((str(p) for p in [Path.home()/'.docker/bin/docker',Path('/Applications/Docker.app/Contents/Resources/bin/docker')] if p.is_file()),None)
    if not binary and platform.system()=='Windows':
     candidate=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Docker/Docker/resources/bin/docker.exe';binary=str(candidate) if candidate.is_file() else None
    if not binary:raise ValueError('Le CLI Docker est absent ou indisponible. Ouvre Docker puis réessaie.')
    from service_inventory import DOCKER_FORMAT
    subprocess.run([binary,'ps','--format',DOCKER_FORMAT],capture_output=True,check=True,timeout=5);item['binary']=binary
   else:subprocess.run(['/bin/launchctl','list'],capture_output=True,check=True,timeout=5)
   item['engine']=v['engine'];summary='Lecture de l’inventaire local validée. Aucun conteneur ni service n’a été modifié.'
  elif kind in ['network-json','network-import','network-http-json','local-neighbors']:
   namespace=v.get('namespace','import')
   if not re.fullmatch(r'[a-z][a-z0-9_-]{0,40}',namespace):raise ValueError('Préfixe de connecteur invalide.')
   if any(s['id']==namespace for s in self.server.config.get('collectors',[])) and not existing:raise ValueError('Ce préfixe est déjà utilisé.')
   if existing:namespace=existing['id']
   if any(r['id']==namespace for r in self.server.config.get('connections',[])) and not existing:raise ValueError('Ce préfixe est déjà utilisé.')
   item['id']=namespace;source={'id':namespace,'serviceIds':[]};profile=self.server.config['profile']
   if kind=='network-json':
    doc=v.get('document');source['serviceIds']=[e.get('id') for e in doc.get('entities',[]) if isinstance(e,dict) and e.get('type')=='service'] if isinstance(doc,dict) else [];doc=document(doc,source,profile)
   elif kind=='network-import':
    item['mapping']=options(v.get('mapping'),profile);doc=rows_document(imported(v.get('fileText'),v.get('fileFormat')),{'id':namespace,'mapping':item['mapping']},profile,True)
   elif kind=='local-neighbors':
    mapping=options({'fields':{'id':'/id'},'networkId':v.get('networkId') or None},profile);item.update({k:mapping[k] for k in REFERENCE_TYPES if k in mapping});item['interface']=text(v.get('interface'),80);cache=neighbor_rows();extra['interfaces']=sorted({row[2] for row in cache});doc=neighbors_document(item,profile,cache)
   else:
    item['address']=endpoint(v.get('address'));item['format']=v.get('format','rows')
    if item['format'] not in ['rows','v2']:raise ValueError('Choisis le format de lecture JSON.')
    if item['format']=='rows':item['mapping']=options(v.get('mapping'),profile)
    item['authMode']=v.get('authMode','none');item['headerName']=v.get('headerName','');password=v.get('secret') if item['authMode']!='none' else None
    source_headers(item,password);doc=http_document({**item,'url':item['address']},profile,password)
   item['document']=doc;extra['preview']=[{k:e[k] for k in ['id','type','name','ips','presence','hostId','networkId'] if k in e} for e in doc['entities'][:5]];extra['count']=len(doc['entities'])
   summary=f"{len(doc['entities'])} éléments validés. "+('Import ponctuel : aucune présence actuelle déduite.' if kind=='network-import' else 'Cache partiel, pas un inventaire complet de la box.' if kind=='local-neighbors' else 'Actualisation par GET uniquement.' if kind=='network-http-json' else 'Les mesures conserveront leur date d’origine.')
  elif kind=='service-probe':
   protocol=v.get('protocol');host=v.get('probeHost');port=v.get('probePort')
   if protocol not in ['tcp','dns'] or not isinstance(host,str):raise ValueError('Choisis TCP ou DNS et un hôte.')
   try:host=str(ipaddress.ip_address(host));a=ipaddress.ip_address(host)
   except ValueError:raise ValueError('Indique une adresse IP précise pour ce contrôle.')
   if a.is_multicast or a.is_unspecified or a.is_link_local or type(port) is not int or not 1<=port<=65535:raise ValueError('Adresse ou port invalide.')
   item.update(protocol=protocol,probeHost=host,probePort=port);result=Sources(self.server.config).health({'id':cid,'name':name,'healthProtocol':protocol,'healthHost':host,'healthPort':port,'healthApproved':True});limited=not result['reachable'];summary=result['detail']
  if kind in ['http','home-assistant','plex','service-inventory','service-probe']:
   item['hostId']=v.get('hostId');item['hostName']=text(v.get('hostName'));item['hostScope']=v.get('hostScope','unknown')
  item['remember']=v.get('remember') is True
  testid=secrets.token_hex(24)
  self.pending={k:x for k,x in self.pending.items() if time.monotonic()-x['at']<600}
  if len(self.pending)>=12:raise ValueError('Trop de tests en attente ; termine une connexion avant de continuer.')
  self.pending[testid]={'at':time.monotonic(),'item':item,'password':password,'router':router,'extra':extra}
  return {'testId':testid,'summary':summary,'capabilities':extra,'limited':limited}
 def enable(self,v):
  entry=self.pending.get(v.get('testId'))
  if not entry or time.monotonic()-entry['at']>600:raise ValueError('Ce test a expiré. Teste à nouveau la connexion.')
  item=entry['item'];kind=item['kind'];cid=item['id'];c=copy.deepcopy({k:v for k,v in self.server.config.items() if not k.startswith('_')});self.home(c);p=c['profile']
  if kind=='home-assistant':
   chosen=v.get('entityIds',[]);allowed={e['id']:e for e in entry['extra']['entities']}
   if not isinstance(chosen,list) or len(chosen)>300 or any(not isinstance(e,str) or e not in allowed for e in chosen):raise ValueError('Liste d’entités Home Assistant invalide.')
  old=next((r for r in c.get('connections',[]) if r['id']==cid),None)
  # Reconnection preserves entity IDs, geometry and the declared hosting choice.
  if old and old.get('serviceId'):item['serviceId']=old['serviceId']
  source={'id':cid,'name':item['name'],'enabled':True,'approved':True,'siteId':'home','entityIds':[],'serviceIds':[]}
  if kind in ['http','home-assistant','plex','service-inventory','service-probe']:
   hosts=[h for h in declarations(p) if h['type']=='host'];host=next((h for h in hosts if h['id']==item.get('hostId')),None)
   if kind=='service-inventory' and item.get('hostId')!='local-machine':raise ValueError('L’inventaire local doit être rattaché à cet ordinateur identifié.')
   if not host:
    if not item['hostName']:raise ValueError('Choisis l’hôte réel du service ou donne son nom.')
    host={'id':identifier('host'),'name':item['hostName'],'kind':'server','siteId':'home' if item.get('hostScope')=='home' else 'outside' if item.get('hostScope')=='outside' else 'unclassified'};p['hosts'].append(host)
   item['hostId']=host['id'];source['hostId']=host['id']
  if kind in ['router-basic','router-zyxel']:
   rid=old.get('routerId') if old else identifier('router');item['routerId']=rid
   p['entities']=[e for e in p['entities'] if e['id'] not in [rid,rid+'-lan']]
   p['entities'] +=[{'id':rid,'type':'router','name':item['name'],'siteId':'home','parentId':'home','kind':'router','ips':[urlsplit(item['address']).hostname]},{'id':rid+'-lan','type':'network','name':'Réseau local','siteId':'home','parentId':rid,'kind':'network'}]
   p['router']={'name':item['name'],'ips':[urlsplit(item['address']).hostname]}
   if kind=='router-zyxel':
    ref=self.vault.put(encode_session(entry['router']),item['remember']);item['secretRef']=ref;self.boxes[cid]=entry['router'];source.update(type='router-zyxel',baseUrl=item['address'],tokenFile=ref,networkId=rid+'-lan')
  elif kind in ['http','plex','home-assistant','service-probe']:
   sid=item.setdefault('serviceId',identifier('service'));p['services']=[s for s in p['services'] if s['id']!=sid]
   service={'id':sid,'name':item['name'],'hostId':item['hostId'],**({'url':item['address']} if item.get('address') else {})}
   if kind=='service-probe':service.update(healthProtocol=item['protocol'],healthHost=item['probeHost'],healthPort=item['probePort'],healthApproved=True)
   elif kind=='http':service.update(healthUrl=item['address'],healthApproved=True)
   else:
    ref=self.vault.put(entry['password'],item['remember']);item['secretRef']=ref;source.update(type=kind,baseUrl=item['address'],tokenFile=ref,serviceId=sid,serviceIds=[sid]);service['guidedHealthSource']=cid
    if kind=='plex':service['sessions']=True;source['includeMediaTitles']=False
    else:
     source['entities']=[]
     for key in chosen:
      eid='ha-'+hashlib.sha256(key.encode()).hexdigest()[:16];domain=key.split('.')[0];nkind='light' if domain=='light' else 'outlet' if domain=='switch' else 'sensor'
      source['entities'].append({'id':eid,'name':allowed[key]['name'],'entityId':key,'kind':nkind,'systems':['homeassistant']})
     p.setdefault('automationInventory',{'devices':[],'sources':[]})['devices']=[d for d in p['automationInventory']['devices'] if not d.get('guidedSource')==cid]+[{**d,'guidedSource':cid,'room':'Pièce à préciser'} for d in source['entities']]
   p['services'].append(service)
  elif kind=='tailscale':
   aid=old.get('accessId') if old else identifier('access');item['accessId']=aid;p['entities']=[e for e in p['entities'] if e['id']!=aid];p['entities'].append({'id':aid,'type':'access','name':item['name'],'accessKind':'vpn','provider':'Tailscale','kind':'network'})
   source.update(type='tailscale',accessId=aid,binary=item['binary'],localNetworks=[])
  elif kind=='service-inventory':source.update(type=kind,engines=[item['engine']],**({'binary':item['binary']} if item.get('binary') else {}))
  elif kind in ['network-json','network-import']:
   doc=item.pop('document');path=self.state/('reader-'+cid+'.json');atomic(path,doc);source.update(type='network-json',path=str(path),serviceIds=[e['id'] for e in doc['entities'] if e['type']=='service'])
  elif kind in ['network-http-json','local-neighbors']:
   item.pop('document',None);source.update(type=kind,**{k:item[k] for k in ['mapping','format','authMode','headerName','networkId','siteId','interface'] if k in item})
   if kind=='network-http-json':
    source['url']=item['address']
    if item['authMode']!='none':
     ref=self.vault.put(entry['password'],item['remember']);item['secretRef']=ref;source['tokenFile']=ref
  item.pop('hostName',None);c['connections']=[r for r in c.get('connections',[]) if r['id']!=cid]+[{**item,'enabled':True}]
  c['collectors']=[r for r in c['collectors'] if r['id']!=cid]
  if 'type' in source:c['collectors'].append(source)
  c.setdefault('onboarding',{})['stage']=3;self.save(c)
  if old and old.get('secretRef') and old['secretRef']!=item.get('secretRef'):self.vault.delete(old['secretRef'],old.get('remember',False))
  self.pending.pop(v.get('testId'),None);self.server.monitor.cycle();return self.status()
 def disconnect(self,v):
  cid=v.get('id');c=copy.deepcopy({k:v for k,v in self.server.config.items() if not k.startswith('_')});row=next((r for r in c.get('connections',[]) if r['id']==cid),None)
  if not row:raise ValueError('Connexion introuvable.')
  row['enabled']=False;c['collectors']=[s for s in c['collectors'] if s['id']!=cid]
  if row.get('serviceId'):
   for s in c['profile']['services']:
    if s['id']==row['serviceId']:s['healthApproved']=False
  if row.get('secretRef'):self.vault.delete(row['secretRef'],row.get('remember',False));row.pop('secretRef',None)
  self.boxes.pop(cid,None);self.save(c);self.server.monitor.cycle();return self.status()
 def finish(self):
  c=copy.deepcopy({k:v for k,v in self.server.config.items() if not k.startswith('_')});c.setdefault('onboarding',{}).update(completed=True,stage=4);self.save(c);return self.status()

 def upsert(self,v):
  c=copy.deepcopy({k:x for k,x in self.server.config.items() if not k.startswith('_')});self.home(c);p=c['profile'];value=v.get('entity',{}).copy();key=value.get('id');old=next((r for group in ['entities','hosts','services'] for r in p.get(group,[]) if r['id']==key),None)
  if key and (not old or not old.get('manual')):raise ValueError('Ce lecteur gère cet élément. Modifie plutôt sa connexion.')
  if old and old.get('type', 'host' if old in p['hosts'] else 'service')!=value.get('type'):raise ValueError('Le type d’un élément existant ne peut pas changer.')
  value['id']=key or identifier('manual');row=manual_entity(value,p);group='hosts' if row['type']=='host' else 'services' if row['type']=='service' else 'entities'
  p[group]=[r for r in p.get(group,[]) if r['id']!=row['id']]+[row]
  if row['id']=='home':p['houseName']=row['name']
  if not old and row['type']=='router' and v.get('createNetwork') is True:
   p['entities'].append({'id':identifier('manual'),'type':'network','name':'Réseau local · '+row['name'],'parentId':row['id'],'siteId':row.get('siteId'),'manual':True,'declared':True})
  self.save(c);self.server.monitor.cycle();return self.status()

 def remove(self,v):
  key=v.get('id');c=copy.deepcopy({k:x for k,x in self.server.config.items() if not k.startswith('_')});p=c['profile'];raw=[r for group in ['entities','hosts','services'] for r in p.get(group,[])];row=next((r for r in raw if r['id']==key and r.get('manual')),None)
  if not row:raise ValueError('Choisis un élément créé manuellement.')
  references=[*raw,*c.get('connections',[]),*c.get('collectors',[]),*(s.get('mapping',{}) for s in c.get('collectors',[]))]
  if any(r.get('id')!=key and any(r.get(f)==key for f in REFERENCE_TYPES) for r in references):raise ValueError('Cet élément est encore utilisé. Modifie d’abord les éléments ou sources rattachés.')
  for group in ['entities','hosts','services']:p[group]=[r for r in p.get(group,[]) if r['id']!=key]
  history={k:x for k,x in self.server.monitor.history.items() if k!=key};events=[e for e in self.server.monitor.events if e.get('id')!=key];atomic(self.state/'discovery.json',{'history':history,'events':events});self.save(c);self.server.monitor.cycle();return self.status()

 def assistant_export(self,v):
  if v.get('approved') is not True:raise ValueError('Autorise l’export des noms et adresses de ton plan.')
  return {'format':'reseau-maison-assistant-context','version':1,'entities':declarations(self.server.config['profile']),'connectors':[{'id':r['id'],'kind':r['kind'],'enabled':r.get('enabled',False)} for r in self.server.config.get('connections',[])],'containsSecrets':False,'instructions':'Contexte de déclaration, pas une sauvegarde des accès. Demander l’accord avant toute nouvelle lecture. Importer les sources avec leur propre préfixe et conserver les champs inconnus comme inconnus.'}
