"""Provider-neutral fictitious topology. No external requests, no native VPN/media adapter."""
from network_contract import stamp
from datetime import datetime,timezone,timedelta

def profile():
 return {'timezone':'UTC','houseName':'Maison de démonstration','people':[{'id':'alex','name':'Alex','aliases':['compte-a'],'color':'#7651B7'},{'id':'camille','name':'Camille','aliases':['compte-c'],'color':'#E8669C'}],
 'entities':[
 {'id':'home','type':'site','name':'Ma maison','kind':'house'},
 {'id':'box','type':'router','name':'Routeur Horizon','siteId':'home','kind':'router','ips':['192.0.2.1'],'parentId':'home'},
 {'id':'lan','type':'network','name':'Réseau maison','siteId':'home','parentId':'box','kind':'network'},
 {'id':'atelier','type':'host','name':'Serveur Atelier','siteId':'home','parentId':'box','kind':'server','ips':['192.0.2.10']},
 {'id':'coffre','type':'host','name':'Serveur Coffre','siteId':'home','parentId':'box','kind':'server','ips':['192.0.2.20']},
 {'id':'nuage','type':'host','name':'Hôte distant','siteId':'datacenter','provider':'Hébergeur Boréal','providerRole':'hosting','kind':'server','ips':['198.51.100.20']},
 {'id':'mesh','type':'access','name':'AsterMesh','accessKind':'vpn','provider':'AsterMesh','kind':'network'},
 {'id':'relay','type':'access','name':'Relais Transit','accessKind':'relay','provider':'Hébergeur Boréal','kind':'server','endpoint':{'ip':'198.51.100.10','port':44444},'ips':['198.51.100.10']},
 {'id':'passage','type':'access','name':'Passage public','accessKind':'tunnel','provider':'Tunnel Passage','kind':'cloud'},
 {'id':'direct','type':'access','name':'Accès direct HTTPS','accessKind':'direct','kind':'network'}],
 'services':[{'id':'cinema','name':'Médiathèque','hostId':'atelier','sessions':True},{'id':'docs','name':'Documents','hostId':'coffre'},{'id':'forge','name':'Forge distante','hostId':'nuage'}],
 'hosts':[],'inventory':{'hardware':{},'declared':{}},'automationInventory':{'devices':[{'id':'lamp-a','name':'Lampe cuisine','room':'Cuisine','kind':'light','systems':['ikea']},{'id':'lamp-b','name':'Éclairage table','room':'Cuisine','kind':'light','systems':['ikea']},{'id':'meter','name':'Prise atelier','room':'Bureau','kind':'outlet','systems':['homeassistant'],'powerMeter':True,'protectedAlwaysOn':True}], 'sources':['Démonstration fictive']},'systems':[], 'links':{},'nodeLinks':{}}

def network(p):
 at=stamp();future=(datetime.now(timezone.utc)+timedelta(seconds=45)).isoformat()
 ents=[{'id':'demo:phone','type':'device','name':'Téléphone Alex','kind':'phone','owner':'Alex','siteId':'remote','presence':'online','ips':['203.0.113.40']},{'id':'demo:laptop','type':'device','name':'Portable Camille','kind':'computer','owner':'Camille','siteId':'remote','presence':'online','ips':['203.0.113.50']},{'id':'demo:local','type':'device','name':'Tablette Alex','kind':'tablet','owner':'Alex','hardwareId':'demo-hardware','siteId':'home','networkId':'lan','connectionType':'wifi','bands':['5 GHz'],'presence':'online','ips':['192.0.2.101']},{'id':'demo:direct','type':'device','name':'Ordinateur inconnu','kind':'computer','siteId':'remote','presence':'online','ips':['203.0.113.60']}]
 ents.append({'id':'demo:service-detected','type':'service','name':'Atelier partagé','kind':'server','hostId':'nuage','siteId':'datacenter','presence':'online','description':'Exemple de découverte automatique fictive sur un hôte extérieur.','health':{'reachable':True,'method':'TCP','detail':'Port TCP répond ; fonctionnement applicatif non qualifié','discovered':True}})
 rate=lambda down,up:{'status':'measured','downBps':down,'upBps':up,'windowSeconds':15,'scope':'session'}
 obs=[{'id':'one','deviceId':'demo:phone','serviceId':'docs','kind':'transfer','usageEvidence':'observed','state':'active','path':['demo:phone','relay','mesh','box','coffre','docs'],'evidence':'observed','traffic':rate(1200000,40000)},
 {'id':'two','deviceId':'demo:laptop','serviceId':'cinema','kind':'playback','usageEvidence':'observed','state':'paused','path':['demo:laptop','passage','box','atelier','cinema'],'evidence':'configured','traffic':{'status':'estimated','downBps':2800000,'scope':'playback'},'quality':'1080p','mediaTitle':'Film fictif'},
 {'id':'three','deviceId':'demo:direct','serviceId':'forge','kind':'transfer','usageEvidence':'observed','path':['demo:direct','direct','nuage','forge'],'evidence':'observed','traffic':rate(550000,7000)},
 {'id':'local','deviceId':'demo:local','serviceId':'docs','kind':'foreground','usageEvidence':'observed','path':['demo:local','lan','box','coffre','docs'],'evidence':'observed','expiresAt':future,'traffic':{'status':'unavailable'}}]
 return {'version':2,'checkedAt':at,'completeSnapshot':True,'entities':[{**e,'checkedAt':at} for e in ents],'links':[], 'observations':[{**o,'checkedAt':at} for o in obs],'accounts':[{'id':'account-a','serviceId':'cinema','name':'Camille','username':'compte-c','expirations':[(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()]}], 'capabilities':{k:{'state':'available' if k in ['identity','presence','routes','usage'] else 'partial','reason':'Source de démonstration fictive.'} for k in ['identity','presence','routes','traffic','usage','accounts','power']}}

def feeds(p):
 at=stamp();return {'services':{'status':'ok','checkedAt':at,'data':{'rows':[{'id':s['id'],'name':s['name'],'reachable':True,'checkedAt':at,'latencyMs':3} for s in p['services']]}},'electricity':{'status':'ok','checkedAt':at,'data':{'devices':p['automationInventory']['devices'],'rows':[{'id':'meter','reachable':True,'powerW':80,'powerObservedAt':at,'source':'Démonstration'}],'states':[{'id':'lamp-a','kind':'light','state':'on'},{'id':'lamp-b','kind':'light','state':'off'},{'id':'meter','kind':'outlet','state':'on'}]}}}
