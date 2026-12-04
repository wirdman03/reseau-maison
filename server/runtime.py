"""Local authenticated server; UI writes are geometry only. No router-control route."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from threading import RLock,Thread,Event
from urllib.parse import urlsplit,parse_qs
import copy,hashlib,hmac,json,mimetypes,os,secrets,time,urllib.request,urllib.error
from adapters import Sources,stamp,private_json,secret
from layout_store import LayoutStore,LayoutConflict
import demo
from network_contract import document,combine,fresh,CAPS
from native_bridge import translate
from service_inventory import inventory_document

PROFILE_FIELDS={'pages','timezone','houseName','showAllWifi','people','router','hosts','services','inventory','automationInventory','peerLabels','wifiLabels','plexLabels','relays','publicAccess','links','nodeLinks','roomAliases','sharedPower','ikeaGatewayHardwareId','entities','networks','systems','localSiteIds','mapDisplay'}
def atomic(path,value):
 path=Path(path);tmp=path.with_name('.'+path.name+'.'+secrets.token_hex(6))
 with tmp.open('x') as f:os.chmod(tmp,0o600);json.dump(value,f,ensure_ascii=False,allow_nan=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,path)
def public_profile(c):
 p={k:copy.deepcopy(v) for k,v in c['profile'].items() if k in PROFILE_FIELDS}
 p['services']=[{k:v for k,v in s.items() if k in {'id','name','hostId','description','url','sessions','kind','capabilities','color'}} for s in p.get('services',[])]
 def scrub(v):
  if isinstance(v,dict):return {k:scrub(x) for k,x in v.items() if not any(w in k.lower() for w in ['password','secret','token','credential','privatekey','healthurl'])}
  if isinstance(v,list):return [scrub(x) for x in v]
  return v
 return scrub(p)
def password_hash(password,salt=None):
 salt=salt or secrets.token_hex(16);return {'salt':salt,'hash':hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex(),'iterations':600000}
def check_password(password,auth):return hmac.compare_digest(password_hash(password,auth['salt'])['hash'],auth['hash'])
class Notifications:
 def __init__(self,c):self.c=c;self.failures={};self.sent=set()
 def update(self,rows):
  for r in rows:
   if type(r.get('reachable')) is not bool or r.get('stale'):continue
   key=r['id'];n=self.failures.get(key,0)+1 if r['reachable'] is False else 0;self.failures[key]=n
   event='Service sans réponse' if n>=2 and key not in self.sent else 'Service rétabli' if n==0 and key in self.sent else None
   if not event:continue
   cfg=self.c
   if cfg.get('enabled') is not True or cfg.get('approved') is not True:continue
   try:
    priority=cfg.get('priority',3)
    headers={'Title':event,'Content-Type':'text/plain; charset=utf-8','Priority':str(priority if type(priority) is int and 1<=priority<=5 else 3)}
    if cfg.get('tokenFile'):headers['Authorization']='Bearer '+secret(cfg['tokenFile'])
    req=urllib.request.Request(cfg['url'],data=(event+' : '+r['name']).encode(),headers=headers,method='POST')
    # No redirects: credentials must never follow another destination.
    from adapters import NoRedirect
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=4) as response:response.read(4096)
    if n>=2:self.sent.add(key)
    else:self.sent.discard(key)
   except Exception:pass
class Monitor:
 def __init__(self,c,state):
  self.c=c;self.state=Path(state);self.sources=Sources(c);self.lock=RLock();self.feeds={};self.blocks={};self.stop=Event();self.notifications=Notifications(c.get('notifications',{}));self.events=[];self.history={}
  try:
   journal=private_json(self.state/'discovery.json');self.history=journal.get('history',{});self.events=journal.get('events',[])[:100]
  except (OSError,ValueError):pass
 def cycle(self):
  if self.c.get('demo') is True:
   self.feeds=demo.feeds(self.c['profile']);source={'id':'demo','name':'Source fictive générique','provider':'Aucun protocole natif','serviceIds':[s['id'] for s in self.c['profile']['services']],'includeMediaTitles':True}
   self.blocks={'demo':{**source,'status':'ok','document':document(demo.network(self.c['profile']),source,self.c['profile'])}}
  else:
   result={};enabled=[v for v in self.c.get('collectors',[]) if v.get('enabled') is True and v.get('approved') is True]
   def one(source,references):
    try:
     if source.get('type')=='network-json':return source,{},document(private_json(source['path']),source,self.c['profile'],references),None
     if source.get('type') in ['network-http-json','local-neighbors']:
      from universal import http_document,neighbors_document
      doc=http_document(source,self.c['profile'],self.sources.credential(source) if source.get('tokenFile') else None) if source['type']=='network-http-json' else neighbors_document(source,self.c['profile'])
      return {**source,'serviceIds':[e['id'] for e in doc['entities'] if e['type']=='service']},{},doc,None
     if source.get('type')=='service-inventory':return source,{},document(inventory_document(source,self.state,self.c['profile'],references),source,self.c['profile'],references),None
     if source.get('type') not in ['json-file','tailscale','plex','home-assistant','host-interface','router-zyxel']:return source,{},None,'missing_connector'
     values=self.sources.collect(source)
     doc=translate(values,source,self.c['profile'],references) if any(k in values for k in ['tailscale','plex','wifi','routerClients','lan','hostTraffic','homeDevices']) else None
     return source,values,doc,None
    except Exception:return source,{},None,'invalid_or_unavailable_source'
   newblocks={};pending={v['id']:v for v in enabled}
   def record(source,values,doc,error):
    cid=source['id'];previous=self.blocks.get(cid,{}).get('document',{})
    if doc and previous:
     seen={v['id'] for v in doc['entities']}
     for old in previous.get('entities',[]):
      if old['id'] not in seen:doc['entities'].append({**old,'presence':'offline' if doc['completeSnapshot'] and fresh(doc['checkedAt']) else 'unknown','checkedAt':doc['checkedAt']})
    newblocks[cid]={'id':cid,'name':source.get('name',cid),'provider':source.get('provider',source.get('type','')),'status':'unsupported' if error=='missing_connector' else 'error' if error else 'ok','error':error,'document':doc or previous,'ttlSeconds':source.get('ttlSeconds',45),'serviceIds':source.get('serviceIds',[])}
    result.update({k:v for k,v in values.items() if k in ['electricity','homeDevices','washerPower'] or k in [v['id'] for v in self.c['profile'].get('services',[]) if v.get('sessions')]})
   with ThreadPoolExecutor(max_workers=4) as pool:
    while pending:
     ready=[v for v in pending.values() if all(dep not in pending for dep in v.get('dependsOn',[]))]
     if not ready:
      for source in pending.values():record(source,{},None,'dependency_cycle')
      break
     jobs=[]
     for source in ready:
      deps=source.get('dependsOn',[])
      if any(dep not in newblocks or newblocks[dep]['status']!='ok' or not fresh(newblocks[dep]['document'].get('checkedAt')) for dep in deps):record(source,{},None,'dependency_unavailable')
      else:
       refs=[e for dep in deps for e in newblocks[dep]['document'].get('entities',[])]
       jobs.append(pool.submit(one,source,refs))
     for job in jobs:record(*job.result())
     for source in ready:pending.pop(source['id'])
    rows=[r for r in pool.map(self.sources.health,self.c['profile'].get('services',[])) if r]
   self.blocks=newblocks
   for service in self.c['profile'].get('services',[]):
    source=newblocks.get(service.get('guidedHealthSource'))
    if source:rows.append({'id':service['id'],'name':service['name'],'checkedAt':stamp(),'reachable':source['status']=='ok','method':'API authentifiée','detail':'Lecture autorisée réussie' if source['status']=='ok' else 'Lecture indisponible ; vérifier le service ou son accès'})
   if rows:result['services']={'status':'ok','checkedAt':stamp(),'data':{'rows':rows}};self.notifications.update(rows)
   self.feeds=result
  with self.lock:
   net=combine(self.c['profile'],list(self.blocks.values()))
   for e in net['entities']:
    previous=self.history.get(e['id']);self.history[e['id']]=e
    if not previous:self.events.insert(0,{'id':secrets.token_hex(8),'kind':'first_seen','name':e['name'],'at':stamp(),'source':e.get('connectorId','profile')})
   self.events=self.events[:100];atomic(self.state/'discovery.json',{'history':self.history,'events':self.events});return self.snapshot()
 def snapshot(self):
  with self.lock:
   net=combine(self.c['profile'],list(self.blocks.values()));known={v['id'] for v in net['entities']}
   net['entities'].extend({**v,'presence':'configured','stale':True} for k,v in self.history.items() if k not in known)
   feeds=copy.deepcopy(self.feeds);feeds['network']={'status':'ok' if any(s['status']=='ok' for s in net['sources']) else 'unknown','checkedAt':net['checkedAt'],'data':{}}
   rows=feeds.get('services',{}).get('data',{}).get('rows',[]);known_services={r['id'] for r in rows}
   for e in net['entities']:
    if e['type']=='service' and e.get('health') and e['id'] not in known_services:
     h=e['health'];rows.append({'id':e['id'],'name':e['name'],'hostId':e.get('hostId'),'checkedAt':e.get('checkedAt'),'stale':e.get('stale',False),'reachable':h['reachable'] if not e.get('stale') else None,'method':h['method'],'detail':h['detail'],'discovered':h.get('discovered',False)})
   if rows:feeds['services']={'status':'ok','checkedAt':stamp(),'data':{'rows':rows}}
   return {'network':net,'feeds':feeds,'devices':[v for v in net['entities'] if v['type']=='device'],'connections':net['observations'],'services':rows,'demo':self.c.get('demo') is True,'expectedFeeds':len(feeds),'networkDiscovery':{'devices':list(self.history.values()),'events':self.events,'notifications':'disabled'}}
 def run(self):
  while not self.stop.is_set():
   try:self.cycle()
   except Exception:pass
   self.stop.wait(10)
class Server(ThreadingHTTPServer):daemon_threads=True
class Handler(BaseHTTPRequestHandler):
 server_version='ReseauMaison/2.2'
 def log_message(self,*args):pass
 def send(self,status,body=b'',kind='application/json',headers=None):
  if isinstance(body,(dict,list)):body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
  if isinstance(body,str):body=body.encode()
  self.send_response(status)
  for k,v in {'Content-Type':kind,'Content-Length':str(len(body)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'same-origin','X-Frame-Options':'DENY',**(headers or {})}.items():self.send_header(k,v)
  self.end_headers()
  if self.command!='HEAD':self.wfile.write(body)
 def host_ok(self):return self.headers.get('Host') in self.server.allowed_hosts
 def authorized(self):
  from http.cookies import SimpleCookie
  cookie=SimpleCookie()
  try:cookie.load(self.headers.get('Cookie',''));key=cookie['reseau_owner'].value
  except (KeyError,ValueError):return False
  with self.server.auth_lock:
   expiry=self.server.sessions.get(key,0)
   if expiry<time.time():self.server.sessions.pop(key,None);return False
  return True
 def require_auth(self):
  if not self.host_ok():self.send(403,{'error':'host_refused'});return False
  if self.authorized():return True
  if self.path.startswith('/api/'):self.send(401,{'error':'authentication_required'})
  else:self.send(303,b'',headers={'Location':'/login'})
  return False
 def body(self,limit=262144):
  n=int(self.headers.get('Content-Length','0'))
  if not 0<n<=limit:raise ValueError('invalid_size')
  return self.rfile.read(n)
 def do_GET(self):
  if not self.host_ok():return self.send(403,{'error':'host_refused'})
  path=urlsplit(self.path).path
  if path=='/health':return self.send(200,{'status':'ok'})
  if path=='/login':return self.send(200,LOGIN,'text/html; charset=utf-8')
  if not self.require_auth():return
  if path=='/api/v1/overview':return self.send(200,self.server.monitor.snapshot())
  if path=='/profile.js':
   profile=public_profile(self.server.config);script='globalThis.RESEAU_PROFILE='+json.dumps(profile,ensure_ascii=True).replace('<','\\u003c')+';'
   return self.send(200,script,'text/javascript; charset=utf-8')
  if path in self.server.layouts:return self.send(200,self.server.layouts[path].read())
  if path.startswith('/api/'):return self.send(404,{'error':'not_found'})
  target=self.server.dist/('index.html' if path=='/' else path.lstrip('/'))
  if target.is_symlink() or not target.resolve().is_relative_to(self.server.dist.resolve()) or not target.is_file():return self.send(404,{'error':'not_found'})
  kind='application/manifest+json' if path=='/manifest.webmanifest' else mimetypes.guess_type(str(target))[0] or 'application/octet-stream'
  self.send(200,target.read_bytes(),kind,headers={'Service-Worker-Allowed':'/'} if path=='/sw.js' else None)
 def do_HEAD(self):self.do_GET()
 def do_POST(self):
  if not self.host_ok():return self.send(403,{'error':'host_refused'})
  if self.headers.get('Origin') not in self.server.allowed_origins:return self.send(403,{'error':'origin_refused'})
  path=urlsplit(self.path).path
  if path=='/login':
   key=self.client_address[0]
   with self.server.auth_lock:
    attempts=[t for t in self.server.attempts.get(key,[]) if time.time()-t<300]
    if len(attempts)>=8:return self.send(429,{'error':'login_rate_limit'})
    attempts.append(time.time());self.server.attempts[key]=attempts
   try:password=parse_qs(self.body(4096).decode()).get('password',[''])[0]
   except Exception:return self.send(400,{'error':'invalid_login'})
   if not check_password(password,self.server.config['auth']):return self.send(403,'Mot de passe incorrect.','text/plain; charset=utf-8')
   token=secrets.token_urlsafe(32)
   with self.server.auth_lock:self.server.sessions[token]=time.time()+8*3600;self.server.attempts[key]=[]
   cookie='reseau_owner='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'+('; Secure' if self.server.config.get('httpsOrigin') else '')
   return self.send(303,b'',headers={'Location':'/','Set-Cookie':cookie})
  if not self.require_auth():return
  if path=='/logout':
   from http.cookies import SimpleCookie
   cookie=SimpleCookie();cookie.load(self.headers.get('Cookie',''))
   with self.server.auth_lock:self.server.sessions.pop(cookie.get('reseau_owner').value,None)
   return self.send(303,b'',headers={'Location':'/login','Set-Cookie':'reseau_owner=; Max-Age=0; HttpOnly; SameSite=Strict; Path=/'})
  if path not in self.server.layouts:return self.send(404,{'error':'not_found'})
  if self.headers.get('Content-Type')!='application/json':return self.send(415,{'error':'json_required'})
  try:
   value=json.loads(self.body());result=self.server.layouts[path].save(value['layout'],value['baseRevision']);return self.send(200,result)
  except LayoutConflict as e:return self.send(409,{'current':e.current})
  except (ValueError,KeyError,TypeError,json.JSONDecodeError):return self.send(400,{'error':'invalid_layout'})

def make_server(config,state,dist,port=0):
 state=Path(state);server=Server(('127.0.0.1',port),Handler);server.config=config;server.dist=Path(dist);server.sessions={};server.attempts={};server.auth_lock=RLock()
 port=server.server_port;server.allowed_hosts={f'127.0.0.1:{port}',f'localhost:{port}'};server.allowed_origins={'http://'+h for h in server.allowed_hosts}
 if config.get('httpsOrigin'):
  u=urlsplit(config['httpsOrigin'])
  if u.scheme!='https' or not u.netloc or u.path or u.query or u.username:raise ValueError('https_origin_required')
  server.allowed_hosts.add(u.netloc);server.allowed_origins.add(config['httpsOrigin'])
 server.monitor=Monitor(config,state);server.layouts={('/api/v1/layout'+suffix):LayoutStore(state/('layout-'+name+'.json'),150 if name=='network' else 500) for name,suffix in [('network',''),('infrastructure','/infrastructure'),('automation','/automation')]}
 return server
LOGIN='''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Réseau maison · connexion</title><style>body{margin:0;background:#f4f6f8;color:#315343;font:16px system-ui;display:grid;place-items:center;min-height:100vh}form{max-width:360px;padding:32px;background:#fff;border:1px solid #dce6df;border-radius:10px}h1{font-size:24px}label,input{display:block}input{box-sizing:border-box;width:100%;padding:12px;margin:10px 0 20px;border:1px solid #bacdc0;border-radius:5px}button{background:#187a65;color:white;border:0;padding:12px;border-radius:5px;width:100%}p{font-size:13px;line-height:1.6;color:#728b7d}</style><form action="/login" method="post"><h1>Réseau maison</h1><p>Accès privé au tableau. Utilise le mot de passe défini localement à l’initialisation.</p><label>Mot de passe<input name="password" type="password" autocomplete="current-password" required maxlength="512"></label><button>Se connecter</button></form></html>'''
