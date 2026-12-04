"""Bundled desktop entrypoint. Loopback only, native pipe authentication."""
from pathlib import Path
import os,sys
if '--testing' in sys.argv:
 import faulthandler
 faulthandler.dump_traceback_later(15,repeat=True)
 sys.stdout.write('{"type":"startup","step":"python-entrypoint"}\n');sys.stdout.flush()
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import argparse,json,secrets,threading,time,copy,hmac
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
from runtime import Handler,make_server,atomic
from kit import initialize
from connections import Connections
from vault import PipeVault
if '--testing' in sys.argv:
 sys.stdout.write('{"type":"startup","step":"python-imports-ready"}\n');sys.stdout.flush()

class GuidedHandler(Handler):
 def send(self,status,body=b'',kind='application/json',headers=None):
  policy="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; manifest-src 'self'; worker-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
  return super().send(status,body,kind,{'Content-Security-Policy':policy,**(headers or {})})
 def do_GET(self):
  path=urlsplit(self.path).path
  if not self.host_ok():return self.send(403,{'error':'host_refused'})
  if path=='/desktop-start':
   if not hmac.compare_digest(self.headers.get('X-Desktop-Access',''),self.server.native_key):return self.send(401,{'error':'native_access_required'})
   token=secrets.token_urlsafe(32)
   with self.server.auth_lock:self.server.sessions[token]=time.time()+8*3600
   return self.send(303,b'',headers={'Location':'/','Set-Cookie':'reseau_owner='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'})
  if path=='/api/v1/setup':
   if not self.require_auth():return
   return self.send(200,self.server.guided.status())
  return super().do_GET()
 def do_POST(self):
  path=urlsplit(self.path).path
  if not path.startswith('/api/v1/setup/'):return super().do_POST()
  if not self.host_ok():return self.send(403,{'error':'host_refused'})
  if self.headers.get('Origin') not in self.server.allowed_origins:return self.send(403,{'error':'origin_refused'})
  if not self.require_auth():return
  if self.headers.get('Content-Type')!='application/json':return self.send(415,{'error':'json_required'})
  actions={name:name.replace('-','_') for name in ['choices','detect','test','enable','disconnect','finish','upsert','remove','assistant-export']}
  name=actions.get(path.rsplit('/',1)[-1])
  if not name:return self.send(404,{'error':'not_found'})
  try:
   value=json.loads(self.body(1500000))
   if not isinstance(value,dict):raise ValueError('Requête invalide.')
   with self.server.guided.lock:
    result=getattr(self.server.guided,name)(value) if name!='finish' else self.server.guided.finish()
   return self.send(200,result)
  except ValueError as e:
   # Known local validation messages only; never echo a provider exception.
   message=str(e) if str(e).startswith(('Choisis','Choix','Chaque','Cet ','Indique','Autorise','Renseigne','Utilise','Cette','Cette','Ce ','Le ','La ','Les ','L’','L’inventaire','Liste','Préfixe','Connexion','Trop ','Tailscale','Port ','Adresse','Réponse')) else 'La connexion n’a pas pu être validée. Vérifie l’adresse, les droits et les identifiants.'
   return self.send(400,{'error':'connection_failed','message':message})
  except Exception:return self.send(400,{'error':'connection_failed','message':'La connexion n’a pas pu être validée. Vérifie l’adresse, les droits et les identifiants. Aucune modification réseau effectuée.'})

def make_app(state,dist,vault,testing=False):
 state=Path(state);state.mkdir(parents=True,exist_ok=True,mode=0o700)
 if not (state/'config.json').exists():
  c=initialize(state,secrets.token_urlsafe(40));c['onboarding']={'completed':False,'stage':0};c['connections']=[];atomic(state/'config.json',c)
 else:
  from kit import load
  c=load(state)
 if c.get('demo'):raise ValueError('Desktop requires its own non-demo state')
 port=c.get('desktopPort',0)
 try:server=make_server(c,state,dist,port)
 except OSError:server=make_server(c,state,dist,0)
 server.RequestHandlerClass=GuidedHandler;server.native_key=secrets.token_urlsafe(48);server.guided=Connections(server,state,vault,testing)
 c['desktopPort']=server.server_port;server.guided.save(c)
 return server

def main():
 p=argparse.ArgumentParser();p.add_argument('--state',required=True);p.add_argument('--testing',action='store_true');args=p.parse_args()
 vault=PipeVault();secret_store=vault
 if sys.platform=='win32':
  from windows_vault import WindowsVault
  secret_store=WindowsVault(Path(args.state).parent/'credentials')
 root=Path(__file__).resolve().parent.parent;server=make_app(args.state,root/'dist',secret_store,args.testing)
 if args.testing:faulthandler.cancel_dump_traceback_later()
 vault.emit({'type':'ready','origin':'http://127.0.0.1:'+str(server.server_port),'nativeKey':server.native_key})
 stop=threading.Event()
 def monitor():
  while not stop.is_set():
   try:
    with server.guided.lock:server.monitor.cycle()
   except Exception:pass
   stop.wait(10)
 threading.Thread(target=monitor,daemon=True).start()
 def parent_exit():
  vault.closed.wait();stop.set();server.shutdown()
 threading.Thread(target=parent_exit,daemon=True).start()
 try:server.serve_forever()
 finally:stop.set();server.server_close()
if __name__=='__main__':
 try:main()
 except Exception:sys.stderr.write('Le moteur local ne peut pas démarrer. Aucun autre service n’a été modifié.\n');raise SystemExit(1)
