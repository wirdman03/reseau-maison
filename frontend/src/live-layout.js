// Geometry only: a proposal must never create a live device, change an observed
// edge, rename an identity, or replace its activity/traffic with saved values.
export const LIVE_LAYOUT_KEY='reseau-live-layout-v1';
export const emptyLiveLayout=()=>({type:'reseau-live-layout',version:1,nodes:[]});
const finite=(v,min,max)=>typeof v==='number'&&Number.isFinite(v)&&v>=min&&v<=max;
export function validateLiveLayout(value,maxNodes=150){
  if(value?.type!=='reseau-live-layout'||value.version!==1||!Array.isArray(value.nodes)||value.nodes.length>maxNodes)throw Error('Disposition enregistrée invalide.');
  const ids=new Set();
  const nodes=value.nodes.map(n=>{
    if(!n||typeof n.id!=='string'||!/^[a-zA-Z0-9_|:-]{1,160}$/.test(n.id)||['__proto__','constructor','prototype'].includes(n.id)||ids.has(n.id)||!finite(n.x,-10000,10000)||!finite(n.y,-10000,10000)||!finite(n.width,80,600)||!finite(n.height,60,700))throw Error('Une position de carte est invalide.');
    ids.add(n.id);return {id:n.id,x:n.x,y:n.y,width:n.width,height:n.height};
  });
  return {type:'reseau-live-layout',version:1,nodes};
}
export function readLiveLayout(storage){
  try{const text=(storage??globalThis.localStorage)?.getItem(LIVE_LAYOUT_KEY);return text?validateLiveLayout(JSON.parse(text)):emptyLiveLayout();}catch{return emptyLiveLayout();}
}
export function saveLiveLayout(value,storage=globalThis.localStorage){
  const clean=validateLiveLayout(value);storage.setItem(LIVE_LAYOUT_KEY,JSON.stringify(clean));
  globalThis.window?.dispatchEvent(new Event('reseau-layout-applied'));return clean;
}
export function geometryFromTemplate(nodes){return validateLiveLayout({type:'reseau-live-layout',version:1,nodes});}
export function setNodeGeometry(layout,node,x,y){
  const next={id:node.layoutId||node.id,x:Math.max(-10000,Math.min(10000,Math.round(x))),y:Math.max(-10000,Math.min(10000,Math.round(y))),width:node.width,height:node.height};
  return {type:'reseau-live-layout',version:1,nodes:[...layout.nodes.filter(n=>n.id!==(node.layoutId||node.id)),next]};
}
const rect=(n,pad=0)=>({left:n.x-n.width/2-pad,right:n.x+n.width/2+pad,top:n.y-n.height/2-pad,bottom:n.y+n.height/2+pad});
const crosses=(a,b,r)=>a.x===b.x?a.x>r.left+.1&&a.x<r.right-.1&&Math.max(a.y,b.y)>r.top+.1&&Math.min(a.y,b.y)<r.bottom-.1:a.y>r.top+.1&&a.y<r.bottom-.1&&Math.max(a.x,b.x)>r.left+.1&&Math.min(a.x,b.x)<r.right-.1;
const pointsToPath=p=>p.map((v,i)=>`${i?'L':'M'}${v.x} ${v.y}`).join(' ');
const compact=p=>p.filter((v,i)=>!i||v.x!==p[i-1].x||v.y!==p[i-1].y);
const ports=n=>[{x:n.x+n.width/2,y:n.y,dx:1,dy:0},{x:n.x-n.width/2,y:n.y,dx:-1,dy:0},{x:n.x,y:n.y+n.height/2,dx:0,dy:1},{x:n.x,y:n.y-n.height/2,dx:0,dy:-1}];
function routeBetween(a,b,nodes,hosting=false){
  const obstacles=nodes.map(n=>rect(n,n.id===a.id||n.id===b.id?0:8));
  const xs=[(a.x+b.x)/2,Math.min(...obstacles.map(r=>r.left))-20,Math.max(...obstacles.map(r=>r.right))+20];
  const ys=[(a.y+b.y)/2,Math.min(...obstacles.map(r=>r.top))-20,Math.max(...obstacles.map(r=>r.bottom))+20];
  let best=null,cost=Infinity;
  const starts=hosting?ports(a).filter(p=>p.dy===1):ports(a),ends=hosting?ports(b).filter(p=>p.dy===-1):ports(b);
  for(const p of starts)for(const q of ends){
    const s={x:p.x+p.dx*18,y:p.y+p.dy*18},t={x:q.x+q.dx*18,y:q.y+q.dy*18};
    const candidates=[[p,s,{x:t.x,y:s.y},t,q],[p,s,{x:s.x,y:t.y},t,q],...xs.map(x=>[p,s,{x,y:s.y},{x,y:t.y},t,q]),...ys.map(y=>[p,s,{x:s.x,y},{x:t.x,y},t,q])];
    for(let points of candidates){points=compact(points);const length=points.slice(1).reduce((v,p,i)=>v+Math.abs(p.x-points[i].x)+Math.abs(p.y-points[i].y),0)+(points.length-2)*12;if(length>=cost)continue;if(points.slice(1).some((p,i)=>obstacles.some(r=>crosses(points[i],p,r))))continue;best=points;cost=length;}
  }
  return best||[{x:a.x,y:a.y+a.height/2},{x:a.x,y:(a.y+b.y)/2},{x:b.x,y:(a.y+b.y)/2},{x:b.x,y:b.y-b.height/2}];
}
function pathPoints(d){let x=0,y=0;const p=[];for(const [,c,raw] of d.matchAll(/([MLHV])([^MLHV]+)/g)){const n=raw.trim().split(/[ ,]+/).map(Number);if(c==='M'||c==='L')[x,y]=n;else if(c==='H')x=n[0];else y=n[0];p.push({x,y});}return p;}
function labelPosition(points,nodes,width,height){
  const segments=points.slice(1).map((p,i)=>({a:points[i],b:p,length:Math.abs(p.x-points[i].x)+Math.abs(p.y-points[i].y)})).sort((a,b)=>b.length-a.length);
  for(const {a,b} of segments)for(const fraction of [.5,.25,.75])for(const offset of [0,height/2+18,-height/2-18,width/2+18,-width/2-18]){
    const x=a.x+(b.x-a.x)*fraction+(a.y===b.y?0:offset),y=a.y+(b.y-a.y)*fraction+(a.y===b.y?offset:0),r={left:x-width/2,right:x+width/2,top:y-height/2,bottom:y+height/2};
    if(nodes.every(n=>{const q=rect(n,10);return r.right<=q.left||r.left>=q.right||r.bottom<=q.top||r.top>=q.bottom;}))return {x,y};
  }
  return {x:(points[0].x+points.at(-1).x)/2,y:Math.min(...nodes.map(n=>n.y-n.height/2))-height/2-30};
}
const routeCache=new Map();
export function applyLiveLayout(original,value,maxNodes=150){
  const layout=validateLiveLayout(value,maxNodes);
  if(!layout.nodes.length)return original;
  const positions=new Map(layout.nodes.map(n=>[n.id,n])),changed=new Set();
  const nodes=original.nodes.map(n=>{const p=positions.get(n.layoutId||n.id);if(!p)return {...n};const next={...n,x:p.x,y:p.y,width:p.width,height:p.height,resized:p.width!==n.width||p.height!==n.height};if(['x','y','width','height'].some(k=>next[k]!==n[k]))changed.add(n.id);return next;});
  if(!changed.size)return original;
  const byId=new Map(nodes.map(n=>[n.id,n])),signature=JSON.stringify(nodes.map(n=>[n.id,n.x,n.y,n.width,n.height]));
  const edges=original.edges.map(e=>{
    if(e.hidden)return {...e};
    const points=pathPoints(e.d||''),blocked=points.slice(1).some((p,i)=>nodes.some(n=>changed.has(n.id)&&n.id!==e.from&&n.id!==e.to&&crosses(points[i],p,rect(n,6))));
    if(!changed.has(e.from)&&!changed.has(e.to)&&!blocked)return {...e};
    const key=signature+'|'+JSON.stringify([e.from,e.to,e.kind]);let route=routeCache.get(key);
    if(!route){route=routeBetween(byId.get(e.from),byId.get(e.to),nodes,e.kind==='hebergement');if(routeCache.size>400)routeCache.clear();routeCache.set(key,route);}
    const next={...e,d:pointsToPath(route)};
    if(e.label&&e.kind!=='plex'){const p=labelPosition(route,nodes,240,e.kind==='plex'?150:70);next.labelX=p.x;next.labelY=p.y;}
    if(e.caption){const p=labelPosition(route,nodes,190,26);next.captionX=p.x;next.captionY=p.y;}
    return next;
  });
  const xs=nodes.flatMap(n=>[n.x-n.width/2,n.x+n.width/2]),ys=nodes.map(n=>n.y+n.height/2),tops=nodes.map(n=>n.y-n.height/2);
  for(const e of edges){if(e.label&&e.kind!=='plex'){xs.push(e.labelX-125,e.labelX+125);ys.push(e.labelY+85);tops.push(e.labelY-85);}if(e.caption){xs.push(e.captionX-100,e.captionX+100);ys.push(e.captionY+15);tops.push(e.captionY-15);}for(const p of pathPoints(e.d||'')){xs.push(p.x);ys.push(p.y);tops.push(p.y);}}
  return {...original,nodes,edges,boundsLeft:Math.min(...xs)-30,boundsRight:Math.max(...xs)+30,boundsTop:Math.min(...tops)-30,boundsBottom:Math.max(...ys)+30};
}
