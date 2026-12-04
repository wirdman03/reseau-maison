import {validateLiveLayout} from './live-layout.js';
import {median,inferredStep,learnedRow,freePosition} from './placement-patterns.js';
const geometry=n=>({id:n.id,x:n.x,y:n.y,width:n.width,height:n.height});
const overlap=(a,b)=>Math.abs(a.x-b.x)<(a.width+b.width)/2+16&&Math.abs(a.y-b.y)<(a.height+b.height)/2+16;
export function assignClientPositions(graph,value){
 const clean=validateLiveLayout(value),nodes=clean.nodes.map(n=>({...n})),saved=new Map(nodes.map(n=>[n.id,n]));let capacityReached=false;
 const occupied=graph.nodes.filter(n=>saved.has(n.id)).map(n=>({...n,...saved.get(n.id)}));
 const add=n=>{if(nodes.length>=150){capacityReached=true;return;}const v=geometry(n);nodes.push(v);saved.set(v.id,v);occupied.push(v);};
 for(const n of graph.nodes.filter(n=>n.role!=='client'&&!saved.has(n.id))){
  const peers=graph.nodes.filter(p=>p.role===n.role&&saved.has(p.id)).map(p=>({...p,...saved.get(p.id)}));
  if(!peers.length){add(n);continue;}
  const row=learnedRow(peers,{x:n.x,y:n.y,step:250}),right=Math.max(...peers.map(p=>p.x));
  const candidate=freePosition(i=>({x:right+(i+1)*row.step,y:row.y}),{...n,width:median(peers.map(p=>p.width))||n.width,height:median(peers.map(p=>p.height))||n.height},occupied);
  if(candidate)add(candidate);else capacityReached=true;
 }
 for(const n of graph.nodes.filter(n=>n.role==='client'&&!saved.has(n.id))){
  const peers=graph.nodes.filter(p=>p.role==='client'&&p.accessColumnId===n.accessColumnId&&saved.has(p.id)).map(p=>saved.get(p.id));
  const frame={width:median(peers.map(p=>p.width))||n.width,height:median(peers.map(p=>p.height))||n.height},x=peers.length?Math.min(...peers.map(p=>p.x)):n.x,y=peers.length?(n.clientGroup==='wifi'?median(peers.map(p=>p.y)):Math.max(...peers.map(p=>p.y))):n.y;
  const sx=inferredStep(peers.map(p=>p.x),250),sy=inferredStep(peers.map(p=>p.y),230);let candidate;
  for(let i=0;i<200;i++){const p={...n,...frame,x:x+(n.clientGroup==='wifi'?i:Math.floor(i/2))*sx,y:y+(n.clientGroup==='wifi'?0:i<4?-(i%2)*sy:Math.floor((i-4)/2+1)*sy)};if(!occupied.some(v=>overlap(p,v))){candidate=p;break;}}
  if(candidate)add(candidate);else capacityReached=true;
 }
 return {layout:validateLiveLayout({...clean,nodes}),capacityReached};
}
