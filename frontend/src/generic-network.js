import {profile} from './portable-profile.js';
import {personIdentity,deviceColor,colorGroups,primaryIP} from './network-colors.js';
import {formatBps} from './network-traffic.js';
export const current=(at,ttl=45000)=>Number.isFinite(Date.parse(at))&&Date.now()-Date.parse(at)>=-5000&&Date.now()-Date.parse(at)<ttl;
export const metricValue=(m,key)=>['measured','estimated','partial'].includes(m?.status)?(m.status==='estimated'?'≈ ':'')+formatBps(m[key]):m?.status==='warming'?'Calcul…':'Non fourni';
export const genericStatus=e=>e.stale?'À actualiser':({online:'Connecté',offline:'Déconnecté',configured:'Configuré · présence non mesurée',unknown:'Présence inconnue'})[e.presence]||'Présence inconnue';
export const local=e=>e.scope==='home'||(profile.localSiteIds||['home']).includes(e.siteId);
export function entries(data){
 const inventory=profile.inventory?.hardware||{};
 return (data?.network?.entities||[]).map(raw=>{
  const known=raw.hardwareId&&inventory[raw.hardwareId]||{},p=raw.personId&&(profile.people||[]).find(p=>p.id===raw.personId),person=personIdentity(p?.name||known.owner||raw.owner,known.name||raw.name),type=raw.type;
  const stale=!!raw.stale||!!raw.checkedAt&&!current(raw.checkedAt,45000),presence=stale?'unknown':raw.presence;
  const name=known.name||raw.name,ips=raw.ips||[],connectionType=known.transport||raw.connectionType||'unknown';
  const category=type==='host'?'servers':['site','router','network'].includes(type)?'network':type==='access'?'access':type==='service'?'services':type==='reference'||known.purpose==='domotique'||raw.systems?.length||['light','outlet','sensor','camera','appliance','switch','fan','cover','climate'].includes(raw.kind)?'domotique':!local(raw)?'remote':connectionType==='wifi'?'wifi':connectionType==='ethernet'?'ethernet':'unknown';
  return {...raw,name,kind:known.kind||raw.kind||'device',type,ips,person,owner:person?.name||raw.owner,systems:raw.systems||[],bands:raw.bands||[],category,connectionType,source:'network',key:raw.id,catalogEntry:true,stale,presence,online:presence==='online',state:presence,scope:local(raw)?'home':raw.siteId?'outside':'unknown',checkedAt:raw.checkedAt,path:raw.description||raw.provider||connectionType,classificationEvidence:known.evidence||'Identifiant fourni par '+(raw.connectorId||'la configuration')+'.',evidence:'Une identité, un trajet et une mesure restent des informations distinctes.',primaryIP:primaryIP(ips),color:person?.color||deviceColor(raw.id),legacyNames:[],status:genericStatus({...raw,stale,presence})};
 });
}
export function activeObservation(o){return !o.stale&&current(o.checkedAt)&&(!o.expiresAt||Date.parse(o.expiresAt)>Date.now())&&!['ended','offline','stopped','idle'].includes(o.state);}
export function usages(data,serviceId){return (data?.network?.observations||[]).filter(o=>o.serviceId===serviceId&&o.usageEvidence==='observed'&&activeObservation(o));}
// Presentation only: canonical equipment and evidence remain intact in Infrastructure.
export function mainPlanGrouping(all,options={}){
 const aliases=new Map(all.map(e=>[e.id,e.id]));
 if(options.combineSiteRouter!==false)for(const site of all.filter(e=>e.type==='site')){
  const routers=all.filter(e=>e.type==='router'&&(e.siteId===site.id||e.parentId===site.id));
  if(routers.length!==1)continue;const router=routers[0];aliases.set(router.id,site.id);
  const lans=all.filter(e=>e.type==='network'&&e.parentId===router.id);
  if(options.hideSingleLan!==false&&lans.length===1)aliases.set(lans[0].id,site.id);
 }
 return {aliases,resolve:id=>aliases.get(id)||id};
}
export function networkGraph(data,focus='all',options={}){
 const all=entries(data),nodes=[],edges=[],by=new Map(),deviceRoutes={},grouping=mainPlanGrouping(all,options.canonical?{combineSiteRouter:false,hideSingleLan:false}:profile.mapDisplay),resolve=grouping.resolve;
 const add=n=>{const v={width:206,height:150,ips:[],role:'access',facts:[],activityDevices:[],highlightDevices:[],...n};nodes.push(v);by.set(v.id,v);return v;};
 const edge=(a,b,kind='connection',extra={})=>{
  a=resolve(a);b=resolve(b);if(!by.has(a)||!by.has(b)||a===b)return null;
  const key=kind+'|'+a+'|'+b,old=edges.find(e=>e.id===key);if(old)return old;
  const v={id:key,from:a,to:b,kind,evidence:'configured',highlightLanes:[],...extra,from:a,to:b};edges.push(v);return v;
 };
 const sites=all.filter(e=>e.type==='site'),access=all.filter(e=>e.type==='access'),hosts=all.filter(e=>e.type==='host'),services=all.filter(e=>e.type==='service'),networks=all.filter(e=>['network','router'].includes(e.type)&&resolve(e.id)===e.id);
 for(const [i,e] of sites.entries()){const members=all.filter(v=>resolve(v.id)===e.id),router=members.find(v=>v.type==='router');add({...e,ips:[...new Set(members.flatMap(v=>v.ips||[]))],memberEntityIds:members.map(v=>v.id),includedEquipment:router?.name,role:'home',x:500+i*700,y:400});}
 for(const [i,e] of networks.entries())add({...e,role:e.type==='router'?'server':'access',x:500+i*260,y:610,width:176,height:110});
 for(const [i,e] of access.entries())add({...e,role:'access',x:900+i*270,y:400,height:190,accessSummary:true});
 for(const [i,e] of hosts.entries())add({...e,role:'server',x:250+i*280,y:820,height:210});
 for(const [i,e] of services.entries())add({...e,role:'service',x:100+i*250,y:1460,height:320,usages:usages(data,e.id)});
 const devices=all.filter(e=>e.type==='device'&&(e.presence!=='offline'||e.stale));
 const groups=new Map();
 for(const e of devices){
  const uses=(data?.network?.observations||[]).filter(o=>o.deviceId===e.id&&activeObservation(o));
  const first=uses.flatMap(o=>o.path||[]).find(id=>by.get(id)?.type==='access'),wifi=e.connectionType==='wifi'&&local(e),group=wifi?'radio:'+(e.networkId||e.siteId||'local')+':'+(e.bands[0]||'unknown').replace(/[^A-Za-z0-9]/g,'-'):first||'unclassified';
  if(wifi&&!by.has(group)){const parent=by.get(resolve(e.networkId))||sites.find(s=>s.id===e.siteId),i=nodes.filter(n=>n.wifiAccess).length;add({id:group,name:'Wi-Fi '+(e.bands[0]||'bande à préciser'),type:'access',kind:'wifi',role:'access',wifiAccess:true,x:200+i*400,y:240,width:144,height:74,siteId:e.siteId,parentId:parent?.id,presence:e.presence});edge(group,parent?.id,'membership',{evidence:'configured'});}
  const peers=groups.get(group)||[],index=peers.length;peers.push(e);groups.set(group,peers);
  const parent=by.get(group),x=wifi?(parent?.x||200)+index*220:parent?.x||-250,y=wifi?80:1160-index%2*230;
  const n=add({...e,role:'client',width:176,height:192,x:x+(wifi?0:Math.floor(index/2)*250),y,clientGroup:wifi?'wifi':'remote',accessColumnId:group,declared:false,ipLabel:primaryIP(e.ips)});
  if(wifi)edge(e.id,group,'membership',{evidence:e.declared?'configured':e.stale||e.presence!=='online'?'unknown':'observed',transport:'Wi-Fi '+e.bands.join(' / ')});
 }
 for(const e of all){if(e.type==='service'&&e.hostId)edge(e.hostId,e.id,'hebergement');else if(e.parentId||e.networkId||e.siteId)edge(e.id,e.parentId||e.networkId||e.siteId,'membership');}
 for(const n of nodes){const parent=n.clientGroup==='wifi'?n.accessColumnId:resolve(n.hostId||n.parentId||n.networkId||n.siteId);if(parent&&parent!==n.id&&by.has(parent))n.layoutParentId=parent;}
 for(const l of data?.network?.links||[])edge(l.from,l.to,l.kind,{...l,id:l.id});
 const device=n=>({key:n.id,deviceId:n.id,name:n.name,person:n.person,color:n.color,kind:n.kind,ips:n.ips,traffic:n.traffic});
 const light=(id,d)=>{const n=by.get(resolve(id));if(n&&!n.activityDevices.some(v=>v.key===d.key))n.activityDevices.push(d);};
 function contribute(path,d,proof,observation=null){path=path.map(resolve).filter((id,i,a)=>id!==a[i-1]);const ids=[],links=[];for(let i=0;i<path.length;i++){if(!by.has(path[i]))continue;ids.push(path[i]);light(path[i],d);if(i){const e=edge(path[i-1],path[i],by.get(path[i-1])?.type==='host'&&by.get(path[i])?.type==='service'?'hebergement':'connection',{evidence:proof});if(e){if(!e.highlightLanes.some(v=>v.key===d.key))e.highlightLanes.push(d);if(observation){e.metrics??=[];if(!e.metrics.some(v=>v.id===observation.id))e.metrics.push(observation);}links.push(e.id);}}}return {nodeIds:ids,edgeIds:links};}
 for(const n of nodes.filter(n=>n.role==='client')){
  const d=device(n),selection={nodeIds:[n.id],edgeIds:[],serviceIds:[]};
  if(n.presence==='online'&&!n.stale&&n.clientGroup==='wifi'){
   light(n.id,d);let parent=n.accessColumnId,path=[n.id],seen=new Set(path);while(parent&&by.has(parent)&&!seen.has(parent)){path.push(parent);seen.add(parent);parent=by.get(parent).parentId;}
   const r=contribute(path,d,'configured');selection.nodeIds.push(...r.nodeIds);selection.edgeIds.push(...r.edgeIds);
  }
  for(const o of (data?.network?.observations||[]).filter(o=>o.deviceId===n.id&&activeObservation(o))){
   const actualUsage=o.serviceId&&o.usageEvidence==='observed',actualConnection=o.kind==='connection'&&o.evidence==='observed';
   if(!actualUsage&&!actualConnection)continue;
   if(actualUsage){selection.serviceIds.push(o.serviceId);light(o.serviceId,d);const h=by.get(o.serviceId)?.hostId;if(h)light(h,d);}
   if(o.evidence!=='unknown'&&o.path?.length){const r=contribute(o.path,d,o.evidence,o);selection.nodeIds.push(...r.nodeIds);selection.edgeIds.push(...r.edgeIds);}
   if(actualUsage)light(n.id,d);
  }
  deviceRoutes[n.id]={nodeIds:[...new Set(selection.nodeIds)],edgeIds:[...new Set(selection.edgeIds)],serviceIds:[...new Set(selection.serviceIds)]};
 }
 // A foreground account without a device may light its service, never invent a path.
 for(const o of data?.network?.observations||[])if(!o.deviceId&&o.serviceId&&o.usageEvidence==='observed'&&activeObservation(o)){const p=personIdentity(o.accountName);light(o.serviceId,{key:o.id,name:o.accountName||'Présence',person:p,color:p?.color||deviceColor(o.id),ips:[]});}
 for(const n of nodes){n.highlightDevices=n.activityDevices;n.cardActive=n.activityDevices.length>0;n.highlightColor=colorGroups(n.activityDevices).length===1?n.activityDevices[0].color:null;n.ipLabel=primaryIP(n.ips);n.metrics=(data?.network?.observations||[]).filter(o=>activeObservation(o)&&(o.deviceId===n.id||o.serviceId===n.id||o.path?.some(id=>resolve(id)===n.id))&&o.traffic?.status!=='unavailable');}
 for(const e of edges){const a=by.get(e.from),b=by.get(e.to),hosting=e.kind==='hebergement';e.d=hosting?`M${a.x} ${a.y+a.height/2} V${(a.y+b.y)/2} H${b.x} V${b.y-b.height/2}`:`M${a.x} ${a.y+a.height/2} V${(a.y+b.y)/2} H${b.x} V${b.y-b.height/2}`;e.caption=e.transport||({'observed':'Trajet observé','configured':'Trajet configuré','unknown':'Trajet inconnu'})[e.evidence];e.captionX=b.x;e.captionY=b.y-b.height/2-14;}
 const palette=[...new Map(nodes.flatMap(n=>n.activityDevices).map(d=>[d.person?.key||d.key,{key:d.person?.key||d.key,name:d.person?.name||d.name,color:d.color}])).values()];
 return {nodes,edges,deviceRoutes,palette,trafficRanking:[],wifiVisible:nodes.filter(n=>n.clientGroup==='wifi').length};
}
