import style from './placement-style.json' with {type:'json'};
import {normaliseInfrastructureLayout} from './infrastructure-model.js';
import {validateLiveLayout} from './live-layout.js';
import {learnedGrid,freePosition,learnedRow} from './placement-patterns.js';
const geometry=n=>({id:n.id,x:n.x,y:n.y,width:n.width,height:n.height});
// Allocate from the complete diagram, never from a search or live-only filter.
// Existing shared preferences are immutable; only unseen identities get a slot.
export function assignInfrastructurePositions(diagram,value){
 const clean=normaliseInfrastructureLayout(value,diagram),nodes=clean.nodes.map(n=>({...n})),saved=new Map(nodes.map(n=>[n.id,n])),all=[...diagram.roots,...diagram.groups,...diagram.nodes];
 const occupied=all.filter(n=>saved.has(n.id)).map(n=>({...n,...saved.get(n.id)}));let capacityReached=false;
 const put=n=>{if(nodes.length>=500){capacityReached=true;return;}const p=geometry(n);nodes.push(p);saved.set(p.id,p);occupied.push(p);};
 for(const n of diagram.roots)if(!saved.has(n.id))put(n);
 for(const n of diagram.groups)if(!saved.has(n.id)){
  const parentId=diagram.edges.find(e=>e.to===n.id)?.from;
  const peers=diagram.groups.filter(g=>saved.has(g.id)&&diagram.edges.some(e=>e.to===g.id&&e.from===parentId)).map(g=>({...g,...saved.get(g.id)}));
  if(peers.length){const row=learnedRow(peers,{x:n.x,y:n.y,step:330});const right=Math.max(...peers.map(p=>p.x));const p=freePosition(i=>({x:right+(i+1)*row.step,y:row.y}),n,occupied);if(p)put(p);else capacityReached=true;}else put(n);
 }
 for(const group of diagram.groups){
  const parent={...group,...saved.get(group.id)},children=diagram.nodes.filter(n=>n.group===group.groupId),samples=children.filter(n=>saved.has(n.id)).map(n=>saved.get(n.id));
  const pattern=learnedGrid(samples,parent,style.infrastructure[group.groupId]||style.infrastructure.default);
  for(const n of children)if(!saved.has(n.id)){
   const p=freePosition(i=>({x:pattern.columns[i%pattern.columns.length],y:pattern.firstY+Math.floor(i/pattern.columns.length)*pattern.stepY}),n,occupied);
   if(p)put(p);else capacityReached=true;
  }
 }
 return {layout:validateLiveLayout({...clean,nodes},500),capacityReached};
}

// Moving a branch carries its registered children, including manually placed
// ones, by the same delta. No cumulative movement during pointer events.
export function moveInfrastructureCard(layout,node,x,y,diagram){
 const current=[...diagram.roots,...diagram.groups,...diagram.nodes].find(n=>n.id===node.id)||node,dx=x-current.x,dy=y-current.y;
 let nodes=layout.nodes.filter(n=>n.id!==node.id);nodes.push({...geometry(current),x,y});
 if(current.role==='group')for(const child of diagram.nodes.filter(n=>n.group===current.groupId)){
  nodes=nodes.filter(n=>n.id!==child.id);nodes.push({...geometry(child),x:child.x+dx,y:child.y+dy});
 }
 return validateLiveLayout({...layout,nodes},500);
}
