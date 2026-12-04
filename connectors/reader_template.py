#!/usr/bin/env python3
"""Reusable reader: offline fixture first, explicitly approved live GET second.
Adapt normalise() only after checking the provider's official API documentation.
No plugin is loaded/executed automatically by the dashboard.
"""
from pathlib import Path
import argparse,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'server'))
from adapters import read_url,secret,private_json
from network_contract import document,fresh

def normalise(payload):
 # This working identity transform accepts the common contract. Replace only
 # this function when a provider returns another protocol/schema.
 if not isinstance(payload,dict) or payload.get('version')!=2:raise ValueError('Adapter normalise() au format natif, à partir d’une fixture fictive et de la documentation officielle.')
 return payload

def run(config,fixture=None,live=False):
 if fixture is not None:payload=json.loads(Path(fixture).read_text())
 elif live and config.get('enabled') is True and config.get('approved') is True:
  headers={}
  if config.get('tokenFile'):headers['Authorization']='Bearer '+secret(config['tokenFile'])
  _,raw=read_url(config['readUrl'],headers);payload=json.loads(raw)
 else:raise ValueError('Fixture hors ligne requise, ou --live avec accord explicite dans la configuration.')
 refs=json.loads(Path(config['referenceFixture']).read_text()).get('entities',[]) if fixture and config.get('referenceFixture') else []
 if live and config.get('referenceFile'):
  upstream=private_json(config['referenceFile'])
  if not fresh(upstream.get('checkedAt')):raise ValueError('Dépendance périmée : attribution non confirmée.')
  refs=upstream.get('entities',[])
 result=document(normalise(payload),config,config['profile'],refs)
 # Write only validated public metadata. Never print credentials, cookies or raw payloads.
 output=Path(config['outputFile']);output.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 from runtime import atomic
 atomic(output,result)
 return {'valid':True,'entities':len(result['entities']),'observations':len(result['observations'])}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True);p.add_argument('--fixture');p.add_argument('--live',action='store_true');a=p.parse_args()
 print(json.dumps(run(private_json(a.config),a.fixture,a.live)))
