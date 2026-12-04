import {emptyLiveLayout,validateLiveLayout,setNodeGeometry} from './live-layout.js';
import {inferredStep,freePosition} from './placement-patterns.js';
import style from './placement-style.json' with {type:'json'};
export const roomPositionId=id=>'domo-'+id.replace(/[^a-zA-Z0-9_|:-]/g,'-');
const geometry=n=>({id:roomPositionId(n.id),x:n.x,y:n.y,width:n.width,height:n.height});
export function assignAutomationPositions(diagram,value=emptyLiveLayout()){
 const clean=validateLiveLayout(value,500),nodes=clean.nodes.map(n=>({...n})),saved=new Map(nodes.map(n=>[n.id,n])),rooms=diagram.nodes.filter(n=>n.role==='room'),known=rooms.filter(n=>saved.has(roomPositionId(n.id))).map(n=>saved.get(roomPositionId(n.id)));
 const root=geometry(diagram.root);if(!saved.has(root.id)){nodes.push(root);saved.set(root.id,root);}
 const occupied=[...saved.values()],step=inferredStep(known.map(n=>n.x),style.automation.roomStep);let capacityReached=false;
 for(const room of rooms)if(!saved.has(roomPositionId(room.id))){
  const p=known.length?freePosition(i=>({x:Math.max(...known.map(n=>n.x))+(i+1)*step,y:known[0].y}),geometry(room),occupied):geometry(room);
  if(p&&nodes.length<500){nodes.push(p);saved.set(p.id,p);occupied.push(p);}else capacityReached=true;
 }
 return {layout:validateLiveLayout({...clean,nodes},500),capacityReached};
}
export const automationAdjustmentId=id=>'domo-adjust-'+id.replace(/[^a-zA-Z0-9_|:-]/g,'-');
export function setAutomationGeometry(layout,node,x,y){
 const relative=['device','group'].includes(node.role),base=relative?node.layoutBase||{x:0,y:0}:{x:0,y:0};
 return setNodeGeometry(layout,{...node,layoutId:relative?automationAdjustmentId(node.id):roomPositionId(node.id)},x-base.x,y-base.y);
}
export function applyAutomationPositions(diagram,value){
 const positions=new Map(validateLiveLayout(value,500).nodes.map(n=>[n.id,n])),rp=positions.get(roomPositionId(diagram.root.id)),root={...diagram.root,...(rp?{x:rp.x,y:rp.y,width:rp.width,height:rp.height,resized:rp.width!==diagram.root.width||rp.height!==diagram.root.height}:{}),layoutId:roomPositionId(diagram.root.id)},parents=new Map(diagram.nodes.filter(n=>n.role==='room').map(n=>[n.room.id,n]));
 const nodes=diagram.nodes.map(n=>{
  const parent=n.role==='room'?n:parents.get(n.roomId),p=parent&&positions.get(roomPositionId(parent.id)),base={x:n.x+(p?p.x-parent.x:0),y:n.y+(p?p.y-parent.y:0)};
  if(n.role==='room')return {...n,...base,...(p?{width:p.width,height:p.height,resized:p.width!==n.width||p.height!==n.height}:{}),layoutId:roomPositionId(n.id)};
  const adjust=positions.get(automationAdjustmentId(n.id));
  return {...n,x:base.x+(adjust?.x||0),y:base.y+(adjust?.y||0),width:adjust?.width??n.width,height:adjust?.height??n.height,resized:!!adjust,layoutBase:base,layoutId:automationAdjustmentId(n.id)};
 });
 const rooms=new Map(nodes.filter(n=>n.role==='room').map(n=>[n.room.id,n])),byId=new Map(nodes.map(n=>[n.id,n]));
 const paths=diagram.paths.map(p=>{const n=byId.get(p.id);if(!n)return p;const parent=rooms.get(n.roomId);return {...p,d:n.role==='room'?`M${root.x} ${root.y+root.height/2} V${root.y+root.height/2+18} H${n.x} V${n.y-n.height/2}`:`M${parent.x} ${parent.y+parent.height/2} V${parent.y+parent.height/2+44} H${parent.x-112} V${n.y} H${n.x-n.width/2}`};});
 const all=[root,...nodes];return {...diagram,root,nodes,paths,bounds:{left:Math.min(...all.map(n=>n.x-n.width/2))-35,right:Math.max(...all.map(n=>n.x+n.width/2))+35,top:Math.min(...all.map(n=>n.y-n.height/2))-15,bottom:Math.max(650,...all.map(n=>n.y+n.height/2+35))}};
}
