import {networkTree} from './network-tree.js';
const roles=new Set(['home','server','service','client','overlay','relay','access','group']);
const kinds=new Set(['house','server','phone','computer','laptop','tablet','console','tv','device','network','cloud','play']);
const finite=(n,min,max)=>typeof n==='number'&&Number.isFinite(n)&&n>=min&&n<=max;
const identifier=s=>typeof s==='string'&&/^[a-zA-Z0-9_|:-]{1,160}$/.test(s)&&!['__proto__','constructor','prototype'].includes(s);
export const cloneLayout=value=>JSON.parse(JSON.stringify(value));
export function validateLayout(value){
  if(value?.type!=='reseau-layout'||value.version!==1||!Array.isArray(value.nodes)||!value.nodes.length||value.nodes.length>150||!Array.isArray(value.edges)||value.edges.length>450)throw Error('Ce fichier n’est pas une disposition réseau compatible.');
  const ids=new Set(),nodes=value.nodes.map(n=>{
    if(!n||!identifier(n.id)||ids.has(n.id)||typeof n.label!=='string'||!n.label.trim()||n.label.length>120||!roles.has(n.role)||!kinds.has(n.kind)||!finite(n.x,-10000,10000)||!finite(n.y,-10000,10000)||!finite(n.width,80,600)||!finite(n.height,60,700))throw Error('Une carte contient une valeur invalide ou un identifiant en double.');
    ids.add(n.id);return {id:n.id,label:n.label.trim(),role:n.role,kind:n.kind,x:n.x,y:n.y,width:n.width,height:n.height,color:/^#[a-f0-9]{6}$/i.test(n.color||'')?n.color:'#527263'};
  });
  const edges=[],pairs=new Set();
  for(const e of value.edges){
    if(!e||!ids.has(e.from)||!ids.has(e.to)||e.from===e.to)throw Error('Une liaison désigne une carte absente.');
    const key=JSON.stringify([e.from,e.to]);if(!pairs.has(key)){pairs.add(key);edges.push({from:e.from,to:e.to});}
  }
  return {type:'reseau-layout',version:1,nodes,edges};
}
export function templateFromSnapshot(data){
  const graph=networkTree(data);
  const nodes=graph.nodes.map(n=>({id:n.id,label:[n.name,n.role==='client'?n.subtitle:null].filter(Boolean).join(' · ').slice(0,120),role:n.role,kind:kinds.has(n.kind)?n.kind:'device',x:n.x,y:n.y,width:n.width,height:n.height,color:n.color?.ink||n.highlightColor?.ink||'#527263'}));
  const edges=graph.edges.filter(e=>!e.hidden).map(e=>({from:e.from,to:e.to}));
  return validateLayout({type:'reseau-layout',version:1,nodes,edges});
}
export function layoutBounds(nodes){
  return {left:Math.min(...nodes.map(n=>n.x-n.width/2))-50,right:Math.max(...nodes.map(n=>n.x+n.width/2))+50,top:Math.min(...nodes.map(n=>n.y-n.height/2))-50,bottom:Math.max(...nodes.map(n=>n.y+n.height/2))+50};
}
export function layoutEdge(a,b){
  const dx=b.x-a.x,dy=b.y-a.y;
  if(Math.abs(dx)>Math.abs(dy))return `M${a.x+Math.sign(dx)*a.width/2} ${a.y} H${(a.x+b.x)/2} V${b.y} H${b.x-Math.sign(dx)*b.width/2}`;
  return `M${a.x} ${a.y+Math.sign(dy)*a.height/2} V${(a.y+b.y)/2} H${b.x} V${b.y-Math.sign(dy)*b.height/2}`;
}
