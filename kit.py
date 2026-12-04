#!/usr/bin/env python3
"""Portable entrypoint. No installation, scan, persistent agent or network change by default."""
from pathlib import Path
import argparse,getpass,json,os,sys,threading
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'server'))
from runtime import atomic,password_hash,make_server,public_profile
from adapters import private_json
import demo

def blank_profile():
 return {'timezone':'UTC','houseName':'Ma maison','people':[],'entities':[],'systems':[],'router':{'name':'Modem à configurer','ips':[]},'hosts':[],'services':[],'inventory':{'version':1,'hardware':{},'declared':{}},'automationInventory':{'devices':[],'sources':[]},'peerLabels':{},'wifiLabels':{},'plexLabels':{},'relays':[],'links':{},'nodeLinks':{}}

def initialize(directory,password,demo_mode=False):
 if not isinstance(password,str) or not 12<=len(password)<=512:raise ValueError('Utilise un mot de passe de 12 à 512 caractères.')
 path=Path(directory).resolve()
 if (path/'config.json').exists():raise ValueError('Configuration existante : aucun écrasement.')
 path.mkdir(mode=0o700,parents=True,exist_ok=True)
 if os.name!='nt':path.chmod(0o700)
 cfg={'version':2,'demo':demo_mode,'auth':password_hash(password),'profile':demo.profile() if demo_mode else blank_profile(),'collectors':[],'notifications':{'enabled':False,'approved':False}}
 atomic(path/'config.json',cfg);return cfg

def load(directory):
 path=Path(directory).resolve();cfg=private_json(path/'config.json')
 if cfg.get('version')!=2 or type(cfg.get('demo')) is not bool:raise ValueError('Configuration invalide.')
 if cfg['demo'] and any(s.get('enabled') for s in cfg.get('collectors',[])):raise ValueError('La démonstration ne doit pas mélanger des collecteurs réels.')
 from zoneinfo import ZoneInfo
 if cfg['profile']['timezone']!='UTC':ZoneInfo(cfg['profile']['timezone'])
 import re
 for collection in ['hosts','services','people','entities']:
  seen=set()
  for row in cfg['profile'].get(collection,[]):
   if not re.fullmatch(r'[a-zA-Z0-9_:-]{1,100}',row.get('id','')) or row['id'] in seen:raise ValueError('Identifiants uniques ASCII requis.')
   seen.add(row['id'])
 for source in cfg.get('collectors',[]):
  for key in ['path','tokenFile']:
   if source.get(key) and not source[key].startswith('vault:'):source[key]=str((path/source[key]).resolve())
 if cfg.get('notifications',{}).get('tokenFile'):cfg['notifications']['tokenFile']=str((path/cfg['notifications']['tokenFile']).resolve())
 return cfg

def main():
 parser=argparse.ArgumentParser(description='Tableau réseau privé · kit portable')
 sub=parser.add_subparsers(dest='command',required=True)
 init=sub.add_parser('init',help='Créer une configuration vierge protégée, sans collecte');init.add_argument('--directory',required=True);init.add_argument('--demo',action='store_true',help='Données fictives hors ligne uniquement')
 serve=sub.add_parser('serve',help='Écouter uniquement sur 127.0.0.1');serve.add_argument('--directory',required=True);serve.add_argument('--port',type=int,default=8333)
 validate=sub.add_parser('validate',help='Vérifier la configuration sans collecter');validate.add_argument('--directory',required=True)
 args=parser.parse_args()
 if args.command=='init':
  if not sys.stdin.isatty():parser.error('Saisie masquée dans un terminal requise. Aucun mot de passe dans les arguments.')
  password=getpass.getpass('Nouveau mot de passe local (12 caractères minimum) : ')
  if password!=getpass.getpass('Confirme le mot de passe : '):parser.error('Les mots de passe diffèrent.')
  initialize(args.directory,password,args.demo);print('Configuration créée. Aucun réseau réel contacté.');return
 cfg=load(args.directory)
 if args.command=='validate':print('Configuration valide ; aucun collecteur exécuté.');return
 if not 0<=args.port<=65535:parser.error('Port invalide')
 if not (ROOT/'dist/index.html').is_file():parser.error('Build absent : exécuter python3 build.py, ou utiliser l’archive complète.')
 server=make_server(cfg,args.directory,ROOT/'dist',args.port)
 server.monitor.cycle();worker=threading.Thread(target=server.monitor.run,daemon=True);worker.start()
 print('Démonstration fictive' if cfg['demo'] else 'Tableau privé · collecteurs autorisés uniquement')
 print('Ouvre http://127.0.0.1:'+str(server.server_port)+' · arrêt avec Ctrl+C',flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.monitor.stop.set();server.server_close()
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,KeyError) as e:print('Démarrage refusé : '+str(e),file=sys.stderr);raise SystemExit(1)
