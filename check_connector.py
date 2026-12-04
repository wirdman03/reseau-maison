#!/usr/bin/env python3
"""Offline conformance check. Does not run an adapter or contact its provider."""
from pathlib import Path
import argparse,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'server'))
from network_contract import document
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile',required=True);p.add_argument('--connector',required=True);p.add_argument('--input',required=True);p.add_argument('--references',help='Fixture JSON des entités publiées par les dépendances');args=p.parse_args()
try:
 profile=json.loads(Path(args.profile).read_text());connector=json.loads(Path(args.connector).read_text());value=json.loads(Path(args.input).read_text());refs=json.loads(Path(args.references).read_text()).get('entities',[]) if args.references else [];result=document(value,connector,profile,refs)
 print(json.dumps({'valid':True,'version':2,'entities':len(result['entities']),'observations':len(result['observations']),'links':len(result['links']),'mediaTitlesEnabled':connector.get('includeMediaTitles') is True}))
except (OSError,ValueError,KeyError,TypeError) as e:print(json.dumps({'valid':False,'error':str(e)}));raise SystemExit(1)
