"""Opt-in, bounded read-only sources. Configuration, never a browser request, selects targets."""
from datetime import datetime, timezone
from pathlib import Path
from hashlib import sha256
import ipaddress, json, math, os, shutil, ssl, subprocess, time, socket,struct,secrets,urllib.request, urllib.error, xml.etree.ElementTree as ET
MAX=4*1024*1024

def stamp():return datetime.now(timezone.utc).isoformat()
def ident(v):return sha256(str(v).encode()).hexdigest()[:20]
def private_json(path):
 p=Path(path)
 if p.is_symlink() or not p.is_file() or os.name!='nt' and p.stat().st_mode&0o077 or p.stat().st_size>MAX:raise ValueError('private_file_required')
 return json.loads(p.read_text())
def secret(path):
 p=Path(path)
 if p.is_symlink() or not p.is_file() or os.name!='nt' and p.stat().st_mode&0o077 or p.stat().st_size>16384:raise ValueError('private_secret_required')
 v=p.read_text().strip()
 if not v or '\r' in v or '\n' in v:raise ValueError('invalid_secret')
 return v
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None

def read_url(url,headers=None):
 if not isinstance(url,str) or not url.startswith(('http://','https://')):raise ValueError('http_target_required')
 from urllib.parse import urlsplit
 u=urlsplit(url)
 if u.username or u.password or u.fragment:raise ValueError('credentials_in_url_refused')
 req=urllib.request.Request(url,headers=headers or {},method='GET')
 opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 with opener.open(req,timeout=4) as r:
  raw=r.read(MAX+1)
  if len(raw)>MAX:raise ValueError('source_too_large')
  return r.status,raw

def clean_text(v,limit=160):return ''.join(c for c in str(v or '') if c.isprintable())[:limit]
def ip(v):
 try:return str(ipaddress.ip_address(v))
 except ValueError:return None
ROW_KEYS={'id','name','username','accountName','ownerName','kind','source','sources','scope','path','state','online','stale','ips','hardwareId','checkedAt','lastSeen','lastSeenAt','expiresAt','expirations','sessionCount','validSessions','os','active','observer','observerId','isObserver','virtual','localEndpoint','routeType','peerRelayEndpoint','traffic','bands','connectionType','presenceMeasured','networkSegment','services','systems','room','model','manufacturer','relatedIds','powerMeter','electricitySource','protectedAlwaysOn','reachable','powerW','energyKWh','energyUpdatedAt','powerObservedAt','powerFresh','lastPowerW','interface','boot','sampledEpoch','rxBytes','txBytes','split','service','peer','openRequests','deviceName','accessType','playback','nowPlaying','secure','evidence'}
NESTED_KEYS=ROW_KEYS|{'status','downBps','upBps','windowSeconds','source','internet','local','total','ip','port','estimatedBandwidthBps','mediaBitrateBps','resolution','mode','type','title','show','season','episode','rxBytes','txBytes'}
def safe(value,keys=NESTED_KEYS):
 if isinstance(value,dict):return {k:safe(v) for k,v in value.items() if k in keys}
 if isinstance(value,list):return [safe(x) for x in value[:1000]]
 if isinstance(value,str):return clean_text(value,600)
 if value is None or type(value) is bool:return value
 if type(value) in (int,float) and math.isfinite(value):return value
 return None

def sanitize_feed(name,feed,service_ids=()):
 if not isinstance(feed,dict) or not isinstance(feed.get('data'),dict):raise ValueError('invalid_feed')
 d=feed['data'];body={}
 for key in ['rows','devices','states','radios']:
  if key in d:
   if not isinstance(d[key],list) or len(d[key])>1000:raise ValueError('source_limit')
   body[key]=[safe(r,ROW_KEYS) for r in d[key] if isinstance(r,dict)]
 if name=='applicationUsage':
  for key in ['traffic','foreground']:
   v=d.get(key,{})
   body[key]={'status':v.get('status','unknown'),'services':{s:val for s,val in v.get('services',{}).items() if s in service_ids and val in ['known','unknown']},'rows':[safe(r,ROW_KEYS) for r in v.get('rows',[])[:1000]]}
 body.update({k:d[k] for k in ['completeSnapshot','associationSnapshot','ipv6NeighborsAvailable','truncated'] if type(d.get(k)) is bool})
 if name=='tailscale':body['unavailableViews']=[clean_text(s) for s in d.get('unavailableViews',[])[:20]]
 at=feed.get('checkedAt');age=time.time()-datetime.fromisoformat(str(at).replace('Z','+00:00')).timestamp()
 return {'status':feed.get('status','error') if -30<=age<=120 else 'stale','checkedAt':at,'data':body}

class Rates:
 def __init__(self):self.previous={}
 def read(self,key,rx,tx):
  now=time.monotonic();old=self.previous.get(key)
  if type(rx) not in (int,float) or type(tx) not in (int,float) or min(rx,tx)<0:return {'status':'unavailable'}
  self.previous[key]=(now,rx,tx)
  if not old:return {'status':'warming'}
  elapsed=now-old[0]
  if min(rx-old[1],tx-old[2])<0 or elapsed<=0:return {'status':'reset'}
  return {'status':'measured','downBps':(rx-old[1])*8/elapsed,'upBps':(tx-old[2])*8/elapsed,'windowSeconds':elapsed}

class Sources:
 def __init__(self,config):self.config=config;self.rates=Rates()
 def credential(self,c):
  value=c['tokenFile']
  return self.config['_secretStore'].get(value) if value.startswith('vault:') else secret(value)
 def collect(self,c):
  if c.get('enabled') is not True or c.get('approved') is not True:return {}
  kind=c['type'];at=stamp()
  if kind=='router-zyxel':
   from connections import router_values
   return router_values(self.config,c)
  if kind=='json-file':
   obj=private_json(c['path']);allowed={'wifi','routerClients','lan','hostTraffic','homeDevices','electricity','applicationUsage','plex','tailscale'}|{s['id'] for s in self.config['profile']['services'] if s.get('sessions')}
   return {k:sanitize_feed(k,v,[s['id'] for s in self.config['profile']['services']]) for k,v in obj['feeds'].items() if k in allowed and k in c.get('feeds',[])}
  if kind=='tailscale':
   binary=c.get('binary') or shutil.which('tailscale')
   if not binary:raise ValueError('tailscale_not_found')
   r=subprocess.run([binary,'status','--json'],capture_output=True,check=True,timeout=5)
   if len(r.stdout)>MAX:raise ValueError('source_too_large')
   obj=json.loads(r.stdout);rows=[];nets=[ipaddress.ip_network(n) for n in c.get('localNetworks',[])];observer=c.get('observerId','primary')
   for p in [obj.get('Self',{})]+list(obj.get('Peer',{}).values()):
    ips=[ip(v) for v in p.get('TailscaleIPs',[]) if ip(v)]
    if not ips:continue
    self_peer=p is obj.get('Self');online=obj.get('BackendState')=='Running' if self_peer else p.get('Online') is True;active=online and not self_peer and p.get('Active') is True
    endpoint=p.get('CurAddr') if active else None;endpoint_ip=None
    if endpoint:
     try:endpoint_ip=ip(endpoint.rsplit(':',1)[0].strip('[]'))
     except (ValueError,AttributeError):pass
    relay=p.get('PeerRelay') if active else None;peer_relay=None
    if isinstance(relay,str):
     try:
      h,port=relay.split(':vni:',1)[0].rsplit(':',1);peer_relay={'ip':ip(h.strip('[]')),'port':int(port)}
     except (ValueError,TypeError):pass
    direct=bool(endpoint_ip);scope='home' if self_peer or endpoint_ip and any(ipaddress.ip_address(endpoint_ip) in n for n in nets) else 'outside' if endpoint_ip and ipaddress.ip_address(endpoint_ip).is_global else 'unknown'
    path='Direct local' if direct and scope=='home' else 'Direct distant' if direct else 'Relais pair Tailscale' if peer_relay else 'Relais Tailscale · '+clean_text(p.get('Relay'),16) if active and p.get('Relay') else 'Trajet non communiqué'
    user=obj.get('User',{}).get(str(p.get('UserID')),{});key='ts-'+ident(ips[0]);rate=self.rates.read(key,p.get('TxBytes'),p.get('RxBytes')) if not self_peer else {'status':'unavailable'}
    rows.append({'id':key,'name':clean_text(p.get('HostName') or 'Client Tailscale'),'ownerName':clean_text(user.get('DisplayName')),'kind':'phone' if p.get('OS') in ['iOS','android'] else 'computer','ips':ips,'source':'tailscale','online':online,'state':'online' if online else 'offline','active':active,'scope':scope,'routeType':'direct' if direct else 'relay' if active and (peer_relay or p.get('Relay')) else 'unknown','peerRelayEndpoint':peer_relay,'observerId':observer,'observer':c.get('observerName','Observateur VPN'),'isObserver':self_peer,'localEndpoint':endpoint_ip if scope=='home' else None,'path':path,'traffic':rate,'checkedAt':at})
   return {'tailscale':{'status':'ok','checkedAt':at,'data':{'rows':rows}}}
  if kind=='host-interface':
   import platform,re
   interface=c['interface'];system=platform.system();rx=tx=None
   if system=='Linux':
    base=Path('/sys/class/net')/interface
    if not re.fullmatch(r'[a-zA-Z0-9_.:-]{1,40}',interface):raise ValueError('interface_required')
    rx=int((base/'statistics/rx_bytes').read_text());tx=int((base/'statistics/tx_bytes').read_text())
   elif system=='Darwin':
    raw=subprocess.run(['netstat','-ibn'],capture_output=True,text=True,check=True,timeout=4).stdout.splitlines();headers=raw[0].split()
    for line in raw[1:]:
     v=line.split()
     if len(v)>max(headers.index('Ibytes'),headers.index('Obytes')) and v[0]==interface and v[2].startswith('<Link#'):
      rx=int(v[headers.index('Ibytes')]);tx=int(v[headers.index('Obytes')]);break
   elif system=='Windows':
    raw=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command','Get-NetAdapterStatistics | Select-Object Name,ReceivedBytes,SentBytes | ConvertTo-Json -Compress'],capture_output=True,text=True,check=True,timeout=5).stdout
    values=json.loads(raw);values=values if isinstance(values,list) else [values]
    match=next((v for v in values if v['Name']==interface),None)
    if match:rx=match['ReceivedBytes'];tx=match['SentBytes']
   if rx is None:raise ValueError('interface_counter_unavailable')
   row={'id':c['hostId'],'interface':interface,'checkedAt':at,'traffic':self.rates.read('host:'+c['hostId'],rx,tx),'split':{'internet':{'status':'unavailable'},'local':{'status':'unavailable'}}}
   return {'hostTraffic':{'status':'ok','checkedAt':at,'data':{'rows':[row]}}}
  if kind=='plex':
   _,raw=read_url(c['baseUrl'].rstrip('/')+'/status/sessions',{'X-Plex-Token':self.credential(c)});tree=ET.fromstring(raw);rows=[]
   for n in list(tree)[:200]:
    player=n.find('Player');user=n.find('User');media=n.find('Media');session=n.find('Session')
    if player is None:continue
    addr=ip(player.get('address',''));local=player.get('local')=='1';key='plex-'+ident(session.get('id') if session is not None else n.get('sessionKey',''))
    row={'id':key,'source':'plex','name':clean_text(player.get('title') or 'Lecteur Plex'),'accountName':clean_text(user.get('title')) if user is not None else '', 'kind':'device','ips':[addr] if addr else [],'online':True,'state':player.get('state','connected'),'scope':'home' if local else 'outside','accessType':'lan' if local else 'plex','routeType':'relay' if player.get('relayed')=='true' else 'direct','checkedAt':at,'playback':{'estimatedBandwidthBps':float(session.get('bandwidth','0'))*1000 if session is not None and session.get('bandwidth') else None,'resolution':media.get('videoResolution') if media is not None else None,'mode':'Non fourni'},'path':'Plex · local' if local else 'Plex distant'}
    if c.get('includeMediaTitles') is True:row['nowPlaying']={'type':n.get('type'),'title':clean_text(n.get('title'))}
    rows.append(row)
   return {'plex':{'status':'ok','checkedAt':at,'data':{'rows':rows}}}
  if kind=='home-assistant':
   _,raw=read_url(c['baseUrl'].rstrip('/')+'/api/states',{'Authorization':'Bearer '+self.credential(c)});states={r['entity_id']:r for r in json.loads(raw)};devices=[];power=[];switches=[]
   for item in c.get('entities',[]):
    r=states.get(item['entityId']);online=r and r.get('state') not in ['unavailable','unknown'];key=item['id']
    devices.append({'id':key,'name':item['name'],'hardwareId':item.get('hardwareId'),'room':item.get('room'),'systems':item.get('systems',['homeassistant']),'kind':item.get('kind','device'),'presenceMeasured':False})
    if item.get('kind') in ['light','outlet']:switches.append({'id':key,'kind':item['kind'],'state':'on' if online and r['state']=='on' else 'off' if online and r['state']=='off' else 'unknown'})
    if item.get('powerEntity'):
     sensor=states.get(item['powerEntity'],{});watts=None
     try:
      watts=float(sensor.get('state'));unit=sensor.get('attributes',{}).get('unit_of_measurement');watts=watts*1000 if unit=='kW' else watts if unit=='W' else None
     except (ValueError,TypeError):pass
     if watts is not None and (not math.isfinite(watts) or watts<0):watts=None
     power.append({'id':key,'reachable':watts is not None,'powerW':watts,'source':'Home Assistant','powerObservedAt':sensor.get('last_updated')})
   return {'homeDevices':{'status':'ok','checkedAt':at,'data':{'devices':devices}},'electricity':{'status':'ok','checkedAt':at,'data':{'rows':power,'states':switches,'devices':devices}}}
  raise ValueError('unsupported_adapter')

 def health(self,s):
  if s.get('healthApproved') is not True:return None
  if s.get('healthProtocol') in ['tcp','dns']:
   r={'id':s['id'],'name':s['name'],'checkedAt':stamp(),'reachable':False,'method':s['healthProtocol'].upper()}
   try:
    host=str(ipaddress.ip_address(s['healthHost']));port=int(s['healthPort'])
    if not 1<=port<=65535:raise ValueError('invalid_probe')
    with socket.create_connection((host,port),timeout=1):pass
    if s['healthProtocol']=='dns':
     ident=secrets.randbelow(65536);query=struct.pack('!HHHHHH',ident,0x100,1,0,0,0)+b'\x07example\x03org\x00\x00\x01\x00\x01'
     with socket.socket(socket.AF_INET6 if ':' in host else socket.AF_INET,socket.SOCK_DGRAM) as dns:
      dns.settimeout(2);dns.connect((host,port));dns.send(query);answer=dns.recv(4096)
     if len(answer)<12:raise OSError('short_dns_response')
     got,flags,questions,answers,_,_=struct.unpack('!HHHHHH',answer[:12])
     if got!=ident or not flags&0x8000 or flags&0xf or questions!=1 or answers<1:raise OSError('invalid_dns_response')
    r.update(reachable=True,detail='Réponse DNS UDP valide et port TCP disponible' if s['healthProtocol']=='dns' else 'Port TCP répond ; fonctionnement applicatif non qualifié')
   except (OSError,ValueError,KeyError):r['detail']='Pas de réponse attendue'
   return r
  if not s.get('healthUrl'):return None
  r={'id':s['id'],'name':s['name'],'checkedAt':stamp(),'reachable':False,'latencyMs':None}
  start=time.monotonic()
  try:
   status,_=read_url(s['healthUrl']);r.update(reachable=200<=status<400,httpStatus=status)
  except urllib.error.HTTPError as e:r.update(reachable=e.code in [401,403],httpStatus=e.code)
  except Exception:r['detail']='Pas de réponse attendue'
  r['latencyMs']=round((time.monotonic()-start)*1000);return r
