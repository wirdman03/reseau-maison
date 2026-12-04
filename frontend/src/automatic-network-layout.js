import {applyLiveLayout,emptyLiveLayout} from './live-layout.js';

// This is a view preference, never the shared, editable placement document.
export const NETWORK_VIEW_KEY='reseau-network-view-v1';
export const readNetworkView=(storage=globalThis.localStorage)=>{
  try{return storage?.getItem(NETWORK_VIEW_KEY)==='automatic'?'automatic':'personal';}catch{return 'personal';}
};
export function saveNetworkView(mode,storage=globalThis.localStorage){
  if(!['personal','automatic'].includes(mode))throw Error('Vue du réseau inconnue.');
  try{storage?.setItem(NETWORK_VIEW_KEY,mode);}catch{/* The view still works without browser storage. */}
}

// A layout parent is only a way of ordering existing links. It does not add a
// cable, identify an unknown transport, or turn configured access into traffic.
function relation(edge){
  if(edge.hidden)return null;
  if(['wifi-uplink','cloudflare-uplink','external-access'].includes(edge.kind))return [edge.to,edge.from];
  if(['organisation','hebergement','wifi','tailscale-uplink','peer-relay-uplink','tailscale','plex'].includes(edge.kind))return [edge.from,edge.to];
  return null;
}
const order=(a,b)=>Number(a.topologyPlane!=='wan')-Number(b.topologyPlane!=='wan')||
  Number(!!a.externalHost)-Number(!!b.externalHost)||
  String(a.role).localeCompare(String(b.role))||String(a.name||a.id).localeCompare(String(b.name||b.id),'fr')||a.id.localeCompare(b.id);

export function automaticNetworkGraph(original){
  if(!original.nodes.length)return original;
  const byId=new Map(original.nodes.map(n=>[n.id,n])),parent=new Map(),children=new Map(original.nodes.map(n=>[n.id,[]]));
  const explicit=new Set(original.nodes.filter(n=>Object.hasOwn(n,'layoutParentId')).map(n=>n.id));
  for(const n of original.nodes)if(explicit.has(n.id)&&n.layoutParentId&&byId.has(n.layoutParentId)&&n.layoutParentId!==n.id)parent.set(n.id,n.layoutParentId);
  const candidates=original.edges.filter(e=>relation(e)).sort((a,b)=>Number(!!a.lastKnown)-Number(!!b.lastKnown)||a.id.localeCompare(b.id));
  for(const edge of candidates){
    const [from,to]=relation(edge);
    if(from===to||!byId.has(from)||!byId.has(to)||parent.has(to)||explicit.has(to))continue;
    let ancestor=from;
    while(ancestor!==undefined&&ancestor!==to)ancestor=parent.get(ancestor);
    if(ancestor===to)continue;
    parent.set(to,from);
  }
  // Defensive cycle handling also covers explicit configured hosting parents.
  for(const n of original.nodes){const seen=new Set([n.id]);let id=parent.get(n.id);while(id!==undefined){if(seen.has(id)){parent.delete(n.id);break;}seen.add(id);id=parent.get(id);}}
  for(const [child,id] of parent)children.get(id).push(byId.get(child));
  for(const list of children.values())list.sort(order);
  const gap=75,verticalGap=original.conventionalTopology?65:150,levels=new Map(),heights=new Map();
  function level(node,minimum=0){
    const rank=Math.max(minimum,Number.isInteger(node.topologyLevel)?node.topologyLevel:0);
    levels.set(node.id,rank);heights.set(rank,Math.max(heights.get(rank)||0,node.height));
    for(const child of children.get(node.id))level(child,rank+1);
  }
  function measure(node){
    const items=children.get(node.id).map(measure),width=items.reduce((sum,b)=>sum+b.width,0)+gap*Math.max(0,items.length-1);
    const box={node,items,width:Math.max(node.width,width)};
    return box;
  }
  const roots=original.nodes.filter(n=>!parent.has(n.id)).sort(order),forest=roots.map(measure),layout=emptyLiveLayout();
  roots.forEach(n=>level(n));
  const tops=new Map();let y=0;
  // Missing equipment layers do not reserve empty rows in the overview.
  for(const rank of [...heights.keys()].sort((a,b)=>a-b)){tops.set(rank,y);y+=heights.get(rank)+verticalGap;}
  function place(box,left){
    const n=box.node;
    const rank=levels.get(n.id);
    layout.nodes.push({id:n.layoutId||n.id,x:Math.round(left+box.width/2),y:Math.round(tops.get(rank)+(heights.get(rank)||n.height)/2),width:n.width,height:n.height});
    const width=box.items.reduce((sum,b)=>sum+b.width,0)+gap*Math.max(0,box.items.length-1);
    let x=left+(box.width-width)/2;
    for(const child of box.items){place(child,x);x+=child.width+gap;}
  }
  let x=0;
  for(const box of forest){place(box,x);x+=box.width+gap*3;}
  // Never silently replace a hierarchy with a grid or clip its connections.
  if(layout.nodes.some(n=>Math.abs(n.x)>9500||Math.abs(n.y)>9500)){
    return {...original,automaticLayoutUnavailable:true};
  }
  const graph=applyLiveLayout(original,layout,Math.max(150,layout.nodes.length));
  if(original.conventionalTopology){
    const titles={lan:'Maison · réseau local (LAN)',external:'Hébergement extérieur',remote:'Accès distants · VPN et tunnels'};
    graph.topologyRegions=Object.entries(titles).flatMap(([plane,title])=>{
      const list=graph.nodes.filter(n=>n.topologyPlane===plane);if(!list.length)return [];
      const left=Math.min(...list.map(n=>n.x-n.width/2))-28,right=Math.max(...list.map(n=>n.x+n.width/2))+28,top=Math.min(...list.map(n=>n.y-n.height/2))-52,bottom=Math.max(...list.map(n=>n.y+n.height/2))+28;
      return [{id:plane,title,left,top,width:right-left,height:bottom-top}];
    });
    graph.boundsLeft=Math.min(graph.boundsLeft,...graph.topologyRegions.map(r=>r.left-12));graph.boundsRight=Math.max(graph.boundsRight,...graph.topologyRegions.map(r=>r.left+r.width+12));
    graph.boundsTop=Math.min(graph.boundsTop,...graph.topologyRegions.map(r=>r.top-12));
  }
  return graph;
}
