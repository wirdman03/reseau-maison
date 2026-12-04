"""Private, disposable browser fixture. No production source is contacted."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer
from http.client import HTTPConnection
import argparse,json,os,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'server'));sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from desktop import make_app
from vault import MemoryVault
from test_universal import Equipment
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=True,mode=0o700)
 fixture=ThreadingHTTPServer(('127.0.0.1',0),Equipment);Thread(target=fixture.serve_forever,daemon=True).start()
 with TemporaryDirectory(prefix='reseau-universal-ui-') as state:
  server=make_app(state,ROOT/'dist',MemoryVault(),True);Thread(target=server.serve_forever,daemon=True).start();origin='http://127.0.0.1:'+str(server.server_port);c=HTTPConnection('127.0.0.1',server.server_port);c.request('GET','/desktop-start',headers={'X-Desktop-Access':server.native_key});r=c.getresponse();cookie=r.getheader('Set-Cookie').split(';')[0].split('=',1)[1];r.read();c.close()
  values={'cookies':[{'name':'reseau_owner','value':cookie,'domain':'127.0.0.1','path':'/','expires':-1,'httpOnly':True,'secure':False,'sameSite':'Strict'}],'origins':[]};file=out/'storage.private.json';file.write_text(json.dumps(values));file.chmod(0o600);(out/'targets.json').write_text(json.dumps({'origin':origin,'equipment':'http://127.0.0.1:'+str(fixture.server_port)}));print(json.dumps({'origin':origin,'equipment':'http://127.0.0.1:'+str(fixture.server_port)}),flush=True)
  try:
   while True:__import__('time').sleep(1)
  except KeyboardInterrupt:pass
  finally:server.shutdown();server.server_close();fixture.shutdown();fixture.server_close();file.unlink(missing_ok=True)
if __name__=='__main__':main()
