// Conventional hierarchy derived from explicit roles/parents, independent of
// provider names. The personal graph and canonical observation data stay intact.
export function networkTopologyView(original){
 if(!original.nodes.length)return original;
 const nodes=original.nodes.map(n=>({...n})),edges=original.edges.map(e=>({...e})),by=new Map(nodes.map(n=>[n.id,n]));
 const aliases=new Map(),sites=nodes.filter(n=>n.type==='site');
 for(const site of sites){const routers=nodes.filter(n=>n.type==='router'&&(n.siteId===site.id||n.parentId===site.id));if(routers.length===1)aliases.set(site.id,routers[0].id);}
 const resolve=id=>aliases.get(id)||id,localSite=site=>nodes.some(n=>n.siteId===site&&n.scope==='home');
 const internet={id:'diagram:internet',name:'Internet',role:'access',type:'access',kind:'cloud',width:206,height:90,x:0,y:0,ips:[],facts:[],activityDevices:[],highlightDevices:[],diagramGroup:true,topologyPlane:'wan',topologyLevel:0,layoutParentId:null,description:'Repère WAN du schéma ; aucun équipement ni compteur ajouté.'};
 const addLink=(from,to)=>edges.push({id:'diagram:wan:'+to,from,to,kind:'wan',d:'',evidence:'configured',highlightLanes:[],diagramOnly:true});
 const networkFor=n=>{const match=nodes.filter(v=>v.type==='network'&&v.siteId===n.siteId);return match.length===1?match[0].id:null;};
 for(const n of nodes){
  const parent=by.get(n.parentId),isLocal=n.scope==='home'||localSite(n.siteId),configured=resolve(n.parentId);
  if(n.type==='router'){n.layoutParentId=parent?.type==='router'||parent?.type==='network'?parent.id:internet.id;n.topologyLevel=1;n.topologyPlane='lan';if(n.layoutParentId===internet.id)addLink(internet.id,n.id);}
  else if(n.type==='site'){n.layoutParentId=null;n.topologyLevel=1;n.topologyPlane=isLocal?'lan':'external';}
  else if(n.type==='network'){n.layoutParentId=by.has(configured)?configured:null;n.topologyLevel=2;n.topologyPlane=isLocal?'lan':'external';}
  else if(n.wifiAccess){n.layoutParentId=by.has(configured)?configured:null;n.topologyLevel=3;n.topologyPlane='lan';}
  else if(n.type==='access'){
   n.layoutParentId=parent?.type==='access'?parent.id:null;n.topologyLevel=n.accessKind==='relay'?2:1;n.topologyPlane='remote';
   if(n.accessKind==='relay'&&!n.layoutParentId){const linked=edges.find(e=>e.from===n.id&&by.get(e.to)?.accessKind==='vpn'||e.to===n.id&&by.get(e.from)?.accessKind==='vpn');if(linked)n.layoutParentId=linked.from===n.id?linked.to:linked.from;}
  }
  else if(n.type==='host'){
   n.topologyPlane=isLocal?'lan':'external';
   n.layoutParentId=parent?.type==='host'?parent.id:n.networkId&&by.has(n.networkId)?n.networkId:by.has(configured)?configured:isLocal?networkFor(n):internet.id;
   n.topologyLevel=parent?.type==='host'?5:isLocal?4:1;
   if(n.layoutParentId===internet.id)addLink(internet.id,n.id);
  }
  else if(n.type==='service'){n.layoutParentId=by.get(n.hostId)?.type==='host'?n.hostId:null;n.topologyLevel=6;n.topologyPlane=by.get(n.hostId)?.scope==='home'?'lan':'external';}
  else if(n.type==='device'){
   n.layoutParentId=n.clientGroup==='wifi'?n.accessColumnId:isLocal?n.networkId&&by.has(n.networkId)?n.networkId:networkFor(n):by.get(n.accessColumnId)?.type==='access'?n.accessColumnId:null;
   n.topologyLevel=isLocal?4:3;n.topologyPlane=isLocal?'lan':'remote';
  }
 }
 // The site becomes its LAN frame when it has exactly one router. Do not
 // collapse multiple routers/VLANs or alter their canonical IDs/relationships.
 const resultNodes=[internet,...nodes.filter(n=>!aliases.has(n.id))];
 const resultEdges=edges.map(e=>({...e,from:resolve(e.from),to:resolve(e.to)})).filter(e=>e.from!==e.to);
 const routes=Object.fromEntries(Object.entries(original.deviceRoutes||{}).map(([id,r])=>[id,{...r,nodeIds:[...new Set(r.nodeIds.map(resolve))],edgeIds:r.edgeIds.filter(key=>resultEdges.some(e=>e.id===key))}]));
 return {...original,nodes:resultNodes,edges:resultEdges,deviceRoutes:routes,conventionalTopology:true};
}
