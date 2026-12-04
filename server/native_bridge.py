"""Translate native protocol results at the boundary, never in the drawing engine."""
from network_contract import document,stamp,declarations

def translate(values,source,profile,reference_entities=None):
 cid=source['id'];entities=[];observations=[];accounts=[];links=[];at=stamp();known=declarations(profile);lookup={v['id']:v for v in known}
 scoped={**source,'entityIds':list(source.get('entityIds',[]))}
 def emit(v):entities.append(v)
 if 'tailscale' in values:
  feed=values['tailscale'];at=feed['checkedAt'];access=source.get('accessId')
  if access not in lookup or lookup[access]['type']!='access':raise ValueError('native_vpn_accessId_required')
  for row in feed['data']['rows']:
   if row.get('isObserver'):continue
   if any(row.get('ips') and set(row['ips'])&set(v.get('ips',[])) for v in known):continue
   key=cid+':'+row['id'];emit({'id':key,'type':'device','name':row['name'],'kind':row.get('kind'),'owner':row.get('ownerName'),'ips':row.get('ips',[]),'presence':'online' if row['online'] else 'offline','connectionType':'vpn','checkedAt':at,'traffic':row.get('traffic'),'siteId':source.get('siteId','home') if row.get('scope')=='home' else 'remote'})
   path=[key];proof='unknown'
   if row.get('active'):
    endpoint=row.get('peerRelayEndpoint');relay=next((v for v in known if v.get('endpoint')==endpoint and endpoint),None)
    if relay:path.append(relay['id']);proof='observed'
    if row.get('routeType')=='direct':proof='observed'
    if proof=='observed':path.append(access)
   observations.append({'id':row['id'],'deviceId':key,'kind':'connection','state':'active' if row.get('active') else 'idle','path':path if proof!='unknown' else [],'evidence':proof,'traffic':row.get('traffic'),'checkedAt':at})
 if 'plex' in values:
  at=values['plex']['checkedAt'];service=source.get('serviceId')
  if service not in lookup or lookup[service]['type']!='service':raise ValueError('native_media_serviceId_required')
  for row in values['plex']['data']['rows']:
   key=cid+':'+row['id'];emit({'id':key,'type':'device','name':row['name'],'kind':row.get('kind','device'),'owner':row.get('accountName'),'ips':row.get('ips',[]),'siteId':'home' if row.get('scope')=='home' else 'remote','presence':'online','checkedAt':at})
   path=[key,*source.get('pathToService',[])]
   if path[-1]!=service:path.append(service)
   playback=row.get('playback',{});rate={'status':'estimated','downBps':playback['estimatedBandwidthBps'],'scope':'playback'} if playback.get('estimatedBandwidthBps') is not None else {'status':'unavailable'}
   observations.append({'id':row['id'],'deviceId':key,'serviceId':service,'kind':'playback','state':row.get('state','connected'),'usageEvidence':'observed','path':path,'evidence':'configured','traffic':rate,'quality':playback.get('resolution'),'mediaTitle':row.get('nowPlaying',{}).get('title'),'checkedAt':at})
 if 'hostTraffic' in values:
  for row in values['hostTraffic']['data']['rows']:
   key=source.get('hostId',row['id'])
   if key not in lookup:raise ValueError('native_hostId_required')
   emit({**lookup[key],'presence':'online','checkedAt':row['checkedAt'],'hostNetwork':{'total':row.get('traffic'),**row.get('split',{})}})
 # Legacy, brand-specific feeds are an input adapter only. Freshness is kept.
 for kind in ['wifi','routerClients','lan']:
  if kind not in values:continue
  at=values[kind]['checkedAt']
  for row in values[kind]['data'].get('rows',[]):
   key=cid+':'+row['id'];emit({'id':key,'type':'device','name':row.get('name'),'kind':row.get('kind','device'),'hardwareId':row.get('hardwareId'),'owner':row.get('ownerName'),'ips':row.get('ips',[]),'presence':'online' if kind=='wifi' or row.get('online') is True else 'offline' if row.get('presenceMeasured') else 'unknown','checkedAt':row.get('checkedAt',at),'connectionType':'wifi' if kind=='wifi' else row.get('connectionType','unknown'),'bands':row.get('bands',[]),'siteId':source.get('siteId','home'),'networkId':source.get('networkId')})
 for row in values.get('homeDevices',{}).get('data',{}).get('devices',[]):
  emit({'id':cid+':'+row['id'],'type':'reference','name':row.get('name'),'kind':row.get('kind','device'),'hardwareId':row.get('hardwareId'),'room':row.get('room'),'systems':row.get('systems',[]),'presence':'unknown','checkedAt':at})
 caps={'identity':{'state':'available'},'presence':{'state':'partial','reason':'Portée du protocole et du point d’observation.'},'routes':{'state':'partial','reason':'Un trajet configuré reste distinct d’un transit attesté.'},'traffic':{'state':'partial','reason':'Les compteurs dépendent du protocole.'}}
 result={'version':2,'checkedAt':at,'entities':entities,'links':links,'observations':observations,'accounts':accounts,'capabilities':caps,'completeSnapshot':True}
 return document(result,scoped,profile,reference_entities)
