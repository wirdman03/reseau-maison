"""Provider-independent v2 boundary: identities, routes, usage and provenance.
A connector cannot execute code through this contract or submit display geometry.
"""
from datetime import datetime,timezone
import copy,ipaddress,math,re
ID=re.compile(r'[A-Za-z0-9_:-]{1,100}')
TYPES={'device','host','service','network','access','site','router','reference'}
CAPS={'identity','presence','routes','traffic','usage','accounts','power','switches','ipv4','ipv6','guestNetworks'}
def stamp():return datetime.now(timezone.utc).isoformat()
def identifier(v):
 if not isinstance(v,str) or not ID.fullmatch(v) or v in {'__proto__','constructor','prototype'}:raise ValueError('invalid_entity_id')
 return v

def text(v,n=160):return ''.join(c for c in str(v or '') if c.isprintable())[:n]
def timestamp(v):
 d=datetime.fromisoformat(str(v).replace('Z','+00:00'))
 if d.tzinfo is None:raise ValueError('timezone_required')
 return d.isoformat()
def fresh(v,now=None,ttl=45):
 try:age=(now or datetime.now(timezone.utc)).timestamp()-datetime.fromisoformat(timestamp(v)).timestamp();return -5<=age<=ttl
 except (ValueError,TypeError):return False

def metric(v):
 if not isinstance(v,dict):return {'status':'unavailable','scope':'connection'}
 state=v.get('status','unavailable')
 if state not in {'measured','estimated','partial','warming','reset','unavailable'}:raise ValueError('invalid_metric_status')
 result={'status':state}
 if state in {'measured','estimated','partial'}:
  for key in ['downBps','upBps']:
   n=v.get(key)
   if n is not None:
    if type(n) not in (int,float) or not math.isfinite(n) or n<0:raise ValueError('invalid_metric')
    result[key]=n
  if not any(k in result for k in ['downBps','upBps']):raise ValueError('measurement_without_value')
 for key in ['windowSeconds']:
  n=v.get(key)
  if type(n) in (int,float) and math.isfinite(n) and 0<n<=86400:result[key]=n
 result['scope']=text(v.get('scope','connection'),60)
 return result

def entity(v):
 ident=identifier(v.get('id'));kind=v.get('type')
 if kind not in TYPES:raise ValueError('invalid_entity_type')
 r={'id':ident,'type':kind,'name':text(v.get('name') or 'Équipement à identifier'),'kind':text(v.get('kind','device'),40),'ips':[]}
 for address in v.get('ips',[])[:32]:r['ips'].append(str(ipaddress.ip_address(address)))
 for key in ['provider','providerRole','accessKind','hardwareId','owner','personId','siteId','networkId','hostId','parentId','connectionType','room','model','purpose','location','description']:
  if v.get(key) is not None:r[key]=text(v[key])
 for key in ['systems','bands']:r[key]=[text(x,60) for x in v.get(key,[])[:20]]
 for key in ['powerMeter','protectedAlwaysOn','declared']:
  if type(v.get(key)) is bool:r[key]=v[key]
 r['presence']=v.get('presence','unknown')
 if r['presence'] not in {'online','offline','unknown','configured'}:raise ValueError('invalid_presence')
 if v.get('checkedAt'):r['checkedAt']=timestamp(v['checkedAt'])
 if isinstance(v.get('endpoint'),dict):r['endpoint']={'ip':str(ipaddress.ip_address(v['endpoint']['ip'])),'port':int(v['endpoint']['port'])}
 if r.get('endpoint') and not 1<=r['endpoint']['port']<=65535:raise ValueError('invalid_endpoint_port')
 if v.get('traffic'):r['traffic']=metric(v['traffic'])
 if isinstance(v.get('health'),dict):
  h=v['health']
  if kind!='service' or h.get('reachable') is not None and type(h['reachable']) is not bool:raise ValueError('invalid_health')
  r['health']={'reachable':h.get('reachable'),'method':text(h.get('method',''),20),'detail':text(h.get('detail',''),300),'discovered':h.get('discovered') is True}
 if isinstance(v.get('hostNetwork'),dict):r['hostNetwork']={k:metric(v['hostNetwork'].get(k)) for k in ['total','internet','local']}
 return r

def declarations(profile):
 values=[entity({**v,'declared':True}) for v in profile.get('entities',[])]
 # v1 configuration can be imported without treating brand names as roles.
 seen={e['id'] for e in values}
 for h in profile.get('hosts',[]):
  if h['id'] not in seen:values.append(entity({**h,'type':'host','siteId':h.get('siteId','home'),'declared':True}))
 for s in profile.get('services',[]):
  if s['id'] not in {e['id'] for e in values}:values.append(entity({**s,'type':'service','declared':True}))
 return values

def document(value,source,profile,reference_entities=None):
 if not isinstance(value,dict) or value.get('version')!=2:raise ValueError('network_contract_v2_required')
 for k,limit in [('entities',1000),('observations',1000),('accounts',1000),('links',2000)]:
  if not isinstance(value.get(k,[]),list) or len(value.get(k,[]))>limit:raise ValueError('invalid_or_oversized_collection')
 if not isinstance(value.get('capabilities',{}),dict):raise ValueError('invalid_capabilities')
 at=timestamp(value.get('checkedAt'));source_id=identifier(source['id']);known={e['id']:e for e in [*declarations(profile),*(reference_entities or [])]}
 rows=value.get('entities',[])
 if not isinstance(rows,list) or len(rows)>1000:raise ValueError('entity_limit')
 result=[];ids=set();allowed=set(source.get('entityIds',[]))
 for raw in rows:
  r=entity(raw)
  if r['id'] in ids:raise ValueError('duplicate_entity')
  if r['id'] not in allowed and not r['id'].startswith(source_id+':'):raise ValueError('connector_namespace_required')
  ids.add(r['id']);r.update(connectorId=source_id,checkedAt=r.get('checkedAt',at));result.append(r)
 known.update({e['id']:e for e in result})
 for e in result:
  if e['type']=='service' and e.get('hostId') and (e['hostId'] not in known or known[e['hostId']]['type']!='host'):raise ValueError('service_host_reference_required')
 def ref(v):
  identifier(v)
  if v not in known:raise ValueError('unknown_reference')
  return v
 links=[]
 for v in value.get('links',[]):
  if len(links)>=2000:raise ValueError('link_limit')
  a,b=ref(v.get('from')),ref(v.get('to'))
  if a==b:raise ValueError('self_link')
  evidence=v.get('evidence','unknown')
  if evidence not in ['observed','configured','unknown']:raise ValueError('invalid_evidence')
  links.append({'id':(identifier(v['id']) if v['id'].startswith(source_id+':') else source_id+':'+v['id']),'from':a,'to':b,'kind':text(v.get('kind','connection'),40),'transport':text(v.get('transport','unknown'),60),'evidence':evidence,'checkedAt':timestamp(v.get('checkedAt',at)),'traffic':metric(v.get('traffic')),'connectorId':source_id})
 observations=[];services=set(source.get('serviceIds',[]))
 for v in value.get('observations',[]):
  if len(observations)>=1000:raise ValueError('observation_limit')
  device=ref(v.get('deviceId')) if v.get('deviceId') else None;service=ref(v.get('serviceId')) if v.get('serviceId') else None
  if service and (service not in services or known[service]['type']!='service'):raise ValueError('service_scope_refused')
  if device and known[device]['type']!='device':raise ValueError('device_reference_required')
  kind=v.get('kind','connection')
  if kind not in ['connection','transfer','foreground','playback']:raise ValueError('invalid_observation_kind')
  proof=v.get('evidence','unknown')
  if proof not in ['observed','configured','unknown']:raise ValueError('invalid_evidence')
  path=[ref(x) for x in v.get('path',[])[:32]]
  if len(set(path))!=len(path) or path and (not device or path[0]!=device or service and path[-1]!=service):raise ValueError('invalid_ordered_path')
  observations.append({'id':(identifier(v['id']) if v['id'].startswith(source_id+':') else source_id+':'+v['id']),'deviceId':device,'serviceId':service,'kind':kind,'usageEvidence':'observed' if v.get('usageEvidence')=='observed' else 'unknown','state':text(v.get('state','active'),40),'personId':text(v.get('personId'),100) or None,'accountName':text(v.get('accountName')),'deviceName':text(v.get('deviceName')),'path':path,'evidence':proof,'checkedAt':timestamp(v.get('checkedAt',at)),'expiresAt':timestamp(v['expiresAt']) if v.get('expiresAt') else None,'traffic':metric(v.get('traffic')),'mediaTitle':text(v.get('mediaTitle'),200) if source.get('includeMediaTitles') is True else None,'quality':text(v.get('quality'),60),'connectorId':source_id})
 accounts=[]
 for v in value.get('accounts',[]):
  service=ref(v.get('serviceId'))
  if service not in services:raise ValueError('service_scope_refused')
  accounts.append({'id':(identifier(v['id']) if v['id'].startswith(source_id+':') else source_id+':'+v['id']),'serviceId':service,'name':text(v.get('name')),'username':text(v.get('username')),'expirations':[timestamp(x) for x in v.get('expirations',[])[:100]],'checkedAt':at,'connectorId':source_id})
 capabilities={k:({'state':v.get('state','unknown'),'reason':text(v.get('reason'),300)} if isinstance(v,dict) else {'state':'unknown','reason':''}) for k,v in value.get('capabilities',{}).items() if k in CAPS}
 if any(v['state'] not in ['available','partial','unavailable','unknown'] for v in capabilities.values()):raise ValueError('invalid_capability')
 complete=value.get('completeSnapshot') is True
 return {'version':2,'checkedAt':at,'entities':result,'links':links,'observations':observations,'accounts':accounts,'capabilities':capabilities,'completeSnapshot':complete,'connectorId':source_id}

def combine(profile,blocks):
 nodes={e['id']:{**e,'presence':'configured','stale':False} for e in declarations(profile)};links=[];observations=[];accounts=[];sources=[];capabilities=[]
 for item in blocks:
  block=item.get('document',{});current=item['status']=='ok' and fresh(block.get('checkedAt'),ttl=item.get('ttlSeconds',45));cid=item['id']
  sources.append({'id':cid,'name':item.get('name',cid),'provider':item.get('provider',''),'status':'ok' if current else item['status'] if item['status']!='ok' else 'stale','checkedAt':block.get('checkedAt'),'error':item.get('error'),'completeSnapshot':block.get('completeSnapshot',False)})
  capabilities.append({'connectorId':cid,'provider':item.get('provider',''),'items':{k:block.get('capabilities',{}).get(k,{'state':'unavailable' if item['status']=='unsupported' else 'unknown','reason':'Connecteur manquant.' if item['status']=='unsupported' else 'Non fourni par la source.'}) for k in CAPS},'current':current,'serviceIds':item.get('serviceIds',[])})
  for e in block.get('entities',[]):
   candidate={**e,'stale':not current,'presence':e['presence'] if current else 'unknown'}
   old=nodes.get(e['id'])
   if old and old.get('connectorId') and old.get('connectorId')!=cid:
    # Conflicting publishers do not overwrite a current observation silently.
    old.update(presence='unknown',stale=True,conflict=True);continue
   nodes[e['id']]={**(old or {}),**candidate}
  links.extend({**v,'stale':not current} for v in block.get('links',[]))
  observations.extend({**v,'stale':not current or not fresh(v.get('checkedAt'),ttl=45) or bool(v.get('expiresAt') and datetime.fromisoformat(v['expiresAt']).timestamp()<=datetime.now(timezone.utc).timestamp())} for v in block.get('observations',[]))
  accounts.extend({**v,'stale':not current} for v in block.get('accounts',[]))
 return {'version':2,'checkedAt':max((v.get('document',{}).get('checkedAt') for v in blocks if v.get('document',{}).get('checkedAt')),default=None),'entities':list(nodes.values()),'links':links,'observations':observations,'accounts':accounts,'sources':sources,'capabilities':capabilities}
