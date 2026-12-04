"""Provider-neutral readers. Data mappings are JSON pointers, never code.

Local discovery reads the OS neighbour cache; it does not scan the LAN, claim
exhaustive coverage, or infer current presence from a cached address.
"""
import base64,csv,hashlib,io,ipaddress,json,platform,re,subprocess
from urllib.parse import urlsplit,parse_qsl
from network_contract import TYPES,entity,document,declarations,stamp
from adapters import read_url,MAX

FIELDS=('id','name','ips','presence','model','room','checkedAt','downBps','upBps')
REFERENCE_TYPES={'siteId':{'site'},'networkId':{'network'},'hostId':{'host'},'parentId':TYPES}

def endpoint(value):
 if not isinstance(value,str) or len(value)>1200:raise ValueError('Indique une adresse HTTP(S) valide.')
 u=urlsplit(value)
 if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.fragment:raise ValueError('Indique une adresse HTTP(S) sans identifiant.')
 try:a=ipaddress.ip_address(u.hostname)
 except ValueError:a=None
 if a and (a.is_multicast or a.is_unspecified or a.is_link_local):raise ValueError('Cette adresse ne convient pas à une lecture.')
 if u.port is not None and not 1<=u.port<=65535:raise ValueError('Port invalide.')
 if u.scheme=='http' and not (a and (a.is_private or a.is_loopback) or u.hostname=='localhost'):raise ValueError('Utilise HTTPS pour un service distant.')
 if any(re.search(r'token|secret|password|api.?key|authorization',k,re.I) for k,_ in parse_qsl(u.query)):raise ValueError('Les clés doivent rester dans le champ secret, pas dans l’adresse.')
 return value

def pointer(value,path):
 if path=='':return value
 if not isinstance(path,str) or len(path)>500 or not path.startswith('/') or re.search(r'~(?![01])',path):raise ValueError('Préfixe JSON Pointer invalide.')
 for part in path[1:].split('/'):
  part=part.replace('~1','/').replace('~0','~')
  if isinstance(value,dict):value=value.get(part)
  elif isinstance(value,list) and part.isdigit():value=value[int(part)] if int(part)<len(value) else None
  else:return None
 return value

def options(value,profile):
 if not isinstance(value,dict):raise ValueError('Choisis les champs de la source.')
 kind=value.get('entityType','device')
 if kind not in TYPES-{'reference'}:raise ValueError('Choisis un type d’élément.')
 fields=value.get('fields',{'id':'/id','name':'/name','ips':'/ips'})
 if not isinstance(fields,dict) or set(fields)-set(FIELDS):raise ValueError('Liste de champs invalide.')
 for path in [value.get('rowsPath',''),*fields.values()]:pointer({},path)
 if not fields.get('id'):raise ValueError('Choisis un champ identifiant stable.')
 result={'entityType':kind,'rowsPath':value.get('rowsPath',''),'fields':fields,'provider':str(value.get('provider',''))[:100]}
 known={e['id']:e for e in declarations(profile)}
 for field,types in REFERENCE_TYPES.items():
  ref=value.get(field)
  if ref:
   if ref not in known or known[ref]['type'] not in types:raise ValueError('Choisis un rattachement existant compatible.')
   result[field]=ref
 return result

def imported(value,format):
 if not isinstance(value,str) or len(value.encode('utf-8'))>1000000:raise ValueError('Choisis un fichier de moins de 1 Mo.')
 value=value.lstrip('\ufeff')
 if format=='json':return json.loads(value)
 if format!='csv':raise ValueError('Choisis JSON ou CSV.')
 try:dialect=csv.Sniffer().sniff(value[:8192],delimiters=',;\t')
 except csv.Error:dialect=csv.excel
 reader=csv.DictReader(io.StringIO(value),dialect=dialect);rows=[]
 if not reader.fieldnames or len(reader.fieldnames)>80 or len(set(reader.fieldnames))!=len(reader.fieldnames):raise ValueError('Liste de colonnes CSV invalide.')
 for row in reader:
  if len(rows)>=1000 or None in row:raise ValueError('Trop de lignes ou colonnes CSV invalides.')
  rows.append(row)
 return rows

def rows_document(value,source,profile,static=False):
 mapping=source['mapping'];rows=pointer(value,mapping['rowsPath'])
 if not isinstance(rows,list) or len(rows)>1000:raise ValueError('La liste choisie doit contenir au plus 1000 éléments.')
 result=[];seen=set();now=stamp()
 for row in rows:
  if not isinstance(row,dict):raise ValueError('Chaque ligne doit être un objet.')
  fields={k:pointer(row,path) for k,path in mapping['fields'].items() if path}
  rawid=fields.get('id')
  if type(rawid) not in (str,int) or not str(rawid).strip() or len(str(rawid))>400:raise ValueError('Chaque élément doit avoir un identifiant stable.')
  ident=source['id']+':'+hashlib.sha256(str(rawid).encode()).hexdigest()[:24]
  if ident in seen:raise ValueError('Les identifiants de la source doivent être uniques.')
  seen.add(ident);ips=fields.get('ips') or []
  if isinstance(ips,str):ips=[p for p in re.split(r'[\s,;]+',ips.strip()) if p]
  if not isinstance(ips,list) or len(ips)>32:raise ValueError('Liste d’adresses IP invalide.')
  item={'id':ident,'type':mapping['entityType'],'name':fields.get('name') or 'Équipement à identifier','ips':ips,'presence':'unknown','provider':mapping['provider'],**{k:mapping[k] for k in REFERENCE_TYPES if k in mapping}}
  for field in ['model','room']:
   if fields.get(field):item[field]=fields[field]
  if not static:
   presence=fields.get('presence')
   item['presence']='online' if presence is True else 'offline' if presence is False else presence if presence in ('online','offline','unknown','configured') else 'unknown'
   if fields.get('checkedAt'):item['checkedAt']=fields['checkedAt']
   traffic={k:fields[k] for k in ('downBps','upBps') if fields.get(k) is not None}
   if traffic:item['traffic']={'status':'measured','scope':'source-report',**traffic}
  result.append(entity(item))
 doc={'version':2,'checkedAt':now,'entities':result,'links':[],'observations':[],'completeSnapshot':False,'capabilities':{'identity':{'state':'partial','reason':'Champs choisis par l’utilisateur.'},'presence':{'state':'unavailable' if static or not mapping['fields'].get('presence') else 'partial','reason':'Import ponctuel, pas une mesure en direct.' if static else 'État communiqué par la source ; absent = inconnu.'}}}
 return document(doc,{**source,'serviceIds':[e['id'] for e in result if e['type']=='service']},profile)

def source_headers(source,secret):
 mode=source.get('authMode','none')
 if mode=='none':return {}
 if not isinstance(secret,str) or not secret or len(secret)>16000 or '\r' in secret or '\n' in secret:raise ValueError('Renseigne une clé de lecture valide.')
 if mode=='bearer':return {'Authorization':'Bearer '+secret}
 if mode=='basic':
  if ':' not in secret:raise ValueError('Renseigne identifiant:mot de passe pour HTTP Basic.')
  return {'Authorization':'Basic '+base64.b64encode(secret.encode()).decode()}
 if mode=='header':
  key=source.get('headerName','')
  if not re.fullmatch(r'[A-Za-z0-9-]{1,64}',key) or key.lower() in {'host','cookie','set-cookie','connection','proxy-authorization','proxy-connection','origin','referer','content-length','transfer-encoding','accept-encoding','upgrade'}:raise ValueError('Choisis un en-tête d’authentification valide.')
  return {key:secret}
 raise ValueError('Choisis une méthode d’authentification.')

def http_document(source,profile,secret=None):
 _,raw=read_url(endpoint(source['url']),{'Accept':'application/json',**source_headers(source,secret)});value=json.loads(raw)
 if source.get('format')=='v2':
  service_ids=[e['id'] for e in value.get('entities',[]) if isinstance(e,dict) and e.get('type')=='service'] if isinstance(value,dict) else []
  return document(value,{**source,'serviceIds':service_ids},profile)
 return rows_document(value,source,profile)

def neighbor_rows(system=None):
 system=system or platform.system()
 if system=='Windows':
  args=['powershell','-NoProfile','-NonInteractive','-Command','@(Get-NetNeighbor | Select-Object IPAddress,LinkLayerAddress,InterfaceIndex) | ConvertTo-Json -Compress']
 elif system=='Darwin':args=['/usr/sbin/arp','-an']
 else:raise ValueError('La lecture locale des voisins est proposée sur Mac et Windows.')
 r=subprocess.run(args,capture_output=True,check=True,timeout=5)
 if len(r.stdout)>MAX:raise ValueError('Trop de voisins dans le cache local.')
 raw=r.stdout.decode('utf-8-sig',errors='replace') if isinstance(r.stdout,bytes) else r.stdout
 if system=='Windows':
  values=json.loads(raw) if raw.strip() else [];values=[values] if isinstance(values,dict) else values
  return [(v.get('IPAddress'),v.get('LinkLayerAddress'),str(v.get('InterfaceIndex',''))) for v in values]
 return re.findall(r'\(([^)]+)\) at ([0-9a-f:]+) on (\S+)',raw,re.I)

def neighbors_document(source,profile,cache=None):
 if source.get('networkId') and not source.get('interface'):raise ValueError('Choisis une interface avant de rattacher les voisins à un réseau.')
 mapping=options({'entityType':'device','fields':{'id':'/id','name':'/name','ips':'/ips'},**{k:source[k] for k in REFERENCE_TYPES if source.get(k)}},profile)
 rows={}
 for address,mac,interface in neighbor_rows() if cache is None else cache:
  if source.get('interface') and source['interface']!=interface:continue
  try:a=ipaddress.ip_address(address)
  except ValueError:continue
  mac=str(mac or '').replace('-',':').lower()
  if not re.fullmatch(r'(?:[a-f0-9]{1,2}:){5}[a-f0-9]{1,2}',mac):continue
  octets=bytes(int(p,16) for p in mac.split(':'))
  if not any(octets) or octets[0]&1 or a.is_multicast or a.is_unspecified or a.is_loopback or a.is_link_local:continue
  key=mac+'@'+interface
  row=rows.setdefault(key,{'id':key,'name':'Appareil à identifier · '+str(a),'ips':[]})
  if str(a) not in row['ips']:row['ips'].append(str(a))
  if len(rows)>1000:raise ValueError('Trop de voisins dans le cache local.')
 return rows_document(list(rows.values()),{**source,'mapping':mapping},profile)

def manual_entity(value,profile,existing=None):
 if not isinstance(value,dict):raise ValueError('Indique un élément valide.')
 kind=value.get('type');name=value.get('name')
 if kind not in TYPES-{'reference'} or not isinstance(name,str) or not name.strip():raise ValueError('Choisis un type et un nom.')
 raw={k:value[k] for k in ['id','type','name','kind','ips','systems','provider','accessKind','model','room','description',*REFERENCE_TYPES] if value.get(k) is not None}
 raw.setdefault('kind',{'host':'server','access':'network','site':'site'}.get(kind,kind))
 raw['presence']='configured';raw['declared']=True;r=entity(raw)
 known={e['id']:e for e in declarations(profile)};known[r['id']]=r
 for field,types in REFERENCE_TYPES.items():
  ref=r.get(field)
  if ref and (ref not in known or ref==r['id'] or known[ref]['type'] not in types):raise ValueError('Choisis un rattachement existant compatible.')
 # Check the full containment graph, including site/network/host references.
 def visit(key,trail):
  if key in trail:raise ValueError('Cette imbrication crée une boucle.')
  for field in REFERENCE_TYPES:
   if known.get(key,{}).get(field):visit(known[key][field],trail|{key})
 visit(r['id'],set());r['manual']=True
 return r
