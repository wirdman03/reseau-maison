import {entries,local} from './generic-network.js';
import {applyLiveLayout,validateLiveLayout,emptyLiveLayout} from './live-layout.js';
export const infrastructureGroups=[];
export function infrastructureModel(data){
 const catalog=entries(data);const siteFor=e=>e.type==='site'?e.id:e.siteId||catalog.find(h=>h.id===e.hostId)?.siteId||'unassigned';
 const list=catalog.map(e=>({...e,color:e.person?.color.ink||null,siteGroup:siteFor(e),group:siteFor(e)+'|'+(e.type==='service'?'host:'+e.hostId:e.type==='device'?(local(e)?e.connectionType==='wifi'?'wifi:'+e.bands.join('-').replace(/[^A-Za-z0-9_-]/g,'-'):e.connectionType==='ethernet'?'ethernet':'local-unknown':'remote'):e.type==='access'?'access':e.type==='reference'?'references':e.type==='host'?'hosts':'networks'),sourceLabel:e.connectorId||'Configuration',relation:e.description||e.accessKind||e.type,current:e.online&&!e.stale,old:e.stale,liveVisible:e.online||e.presence==='unknown'&&e.stale,legacyKeys:[]}));
 const label=full=>{const id=full.split('|').at(-1);return id.startsWith('wifi:')?'Wi-Fi '+(id.slice(5)||'bande à préciser'):id.startsWith('host:')?'Hébergés sur '+(list.find(e=>e.id===id.slice(5))?.name||id.slice(5)):({ethernet:'Ethernet confirmé','local-unknown':'Raccordement à préciser',remote:'Appareils extérieurs',access:'VPN, tunnels, relais et accès',references:'Références domotiques',hosts:'Serveurs',networks:'Réseaux et routeurs'})[id]||id;};
 const groups=[...new Set(list.map(e=>e.group))].map(id=>({id,name:label(id),siteId:id.split('|')[0],kind:id.includes('|wifi')?'wifi':id.endsWith('|hosts')?'server':'network',count:list.filter(e=>e.group===id).length}));
 return {observationsReady:!!data,entries:list,groups,rootEntry:list.find(e=>e.type==='site'),sources:(data?.network?.sources||[]).map(s=>({...s,rows:null})),onlineCount:list.filter(e=>e.online).length,uncertainCount:list.filter(e=>e.liveVisible&&!e.online).length};
}
export function infrastructureDiagram(model,{query='',state='all'}={}){
 const q=query.toLowerCase(),matches=e=>(state==='all'||(state==='live'?e.liveVisible:state==='current'?e.current:!e.current))&&(!q||[e.name,...e.ips,e.person?.name].join(' ').toLowerCase().includes(q)),visible=model.entries.filter(matches),nodes=[],edges=[];
 const sites=[...new Set(model.entries.map(e=>e.siteGroup))],roots=[],groups=[];let offset=0;
 for(const siteId of sites){
  const own=model.groups.filter(g=>g.siteId===siteId).map(g=>({...g,entries:visible.filter(e=>e.group===g.id)})).filter(g=>g.entries.length),span=Math.max(420,own.length*420);
  roots.push({id:roots.length?'infra-site:'+siteId:'infra-home',siteId,name:model.entries.find(e=>e.type==='site'&&e.id===siteId)?.name||'Site '+siteId,kind:'house',role:'home',x:offset+span/2,y:80,width:210,height:110});
  own.forEach((g,i)=>groups.push({...g,id:'infra-group:'+g.id,groupId:g.id,role:'group',x:offset+210+i*420,y:300,width:250,height:120}));offset+=span+180;
 }
 if(!roots.length)roots.push({id:'infra-home',name:'Infrastructure',kind:'house',role:'home',x:210,y:80,width:210,height:110});const root=roots[0];
 for(const g of groups){edges.push({id:'root:'+g.id,from:roots.find(r=>r.siteId===g.siteId)?.id||root.id,to:g.id});g.entries.forEach((e,i)=>{const n={...e,id:e.key,role:'client',x:g.x+(i%2?105:-105),y:530+Math.floor(i/2)*230,width:176,height:192};nodes.push(n);edges.push({id:'entry:'+e.key,from:g.id,to:n.id});});}
 const all=[...roots,...groups,...nodes],by=new Map(all.map(n=>[n.id,n]));for(const e of edges){const a=by.get(e.from),b=by.get(e.to);e.d=`M${a.x} ${a.y+a.height/2} V${(a.y+b.y)/2} H${b.x} V${b.y-b.height/2}`;}
 return {root,roots,groups,nodes,edges,paths:edges,bounds:{left:Math.min(...all.map(n=>n.x-n.width/2))-30,right:Math.max(...all.map(n=>n.x+n.width/2))+30,top:-15,bottom:Math.max(...all.map(n=>n.y+n.height/2))+40}};
}
// Geometry never persists identities, observations or topology. Only real live
// cards are applied; absent IDs remain harmless placement preferences.
export function applyInfrastructureLayout(diagram,value=emptyLiveLayout()){
 const layout=normaliseInfrastructureLayout(value,diagram),positions=new Map(layout.nodes.map(n=>[n.id,n]));
 const nodes=[...diagram.roots,...diagram.groups,...diagram.nodes].map(n=>({...n}));
 for(const n of nodes){const p=positions.get(n.id),parent=n.role==='client'&&diagram.groups.find(g=>g.groupId===n.group),gp=parent&&positions.get(parent.id);if(p){n.x=p.x;n.y=p.y;n.width=p.width;n.height=p.height;}else if(gp){n.x+=gp.x-parent.x;n.y+=gp.y-parent.y;}}
 const original={nodes:[...diagram.roots,...diagram.groups,...diagram.nodes],edges:diagram.edges};
 const applied=applyLiveLayout(original,{type:'reseau-live-layout',version:1,nodes:nodes.map(n=>({id:n.id,x:n.x,y:n.y,width:n.width,height:n.height}))},500),byId=new Map(applied.nodes.map(n=>[n.id,n]));
 return {...diagram,root:byId.get(diagram.root.id),roots:diagram.roots.map(n=>byId.get(n.id)),groups:diagram.groups.map(n=>byId.get(n.id)),nodes:diagram.nodes.map(n=>byId.get(n.id)),paths:applied.edges,bounds:{left:Math.min(...applied.nodes.map(n=>n.x-n.width/2))-30,right:Math.max(...applied.nodes.map(n=>n.x+n.width/2))+30,top:Math.min(...applied.nodes.map(n=>n.y-n.height/2))-30,bottom:Math.max(...applied.nodes.map(n=>n.y+n.height/2))+40}};
}
export function normaliseInfrastructureLayout(value,diagram){
 const layout=validateLiveLayout(value,500),aliases=new Map(diagram.nodes.flatMap(n=>(n.legacyKeys||[]).map(key=>[key,n.id]))),canonical=new Set(layout.nodes.filter(n=>!aliases.has(n.id)||aliases.get(n.id)===n.id).map(n=>n.id)),seen=new Set(),nodes=[];
 for(const n of layout.nodes){const id=aliases.get(n.id)||n.id;if(seen.has(id)||id!==n.id&&canonical.has(id))continue;seen.add(id);nodes.push({...n,id});}
 return {...layout,nodes};
}
