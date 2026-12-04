import {test} from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
const f=JSON.parse(fs.readFileSync(new URL('./fixtures/generic.json',import.meta.url)));Date.now=()=>Date.parse(f.document.checkedAt);globalThis.RESEAU_PROFILE=f.profile;
const root='../frontend/src/';
const {networkGraph}=await import(root+'generic-network.js');
const {networkTopologyView}=await import(root+'network-topology-view.js');
const {automaticNetworkGraph,readNetworkView,saveNetworkView}=await import(root+'automatic-network-layout.js');
const {assignClientPositions}=await import(root+'client-placement.js');
const {serviceHealth}=await import(root+'service-health.js');
const auto=data=>automaticNetworkGraph(networkTopologyView(networkGraph(data,'all',{canonical:true})));
test('canonical topology has conventional layers and independent remote access',()=>{
 const g=auto(f.data),by=new Map(g.nodes.map(n=>[n.id,n]));assert.equal(by.get('box').layoutParentId,'diagram:internet');assert.equal(by.get('lan').layoutParentId,'box');
 assert.equal(by.get('docs').layoutParentId,'coffre');assert.equal(by.get('forge').layoutParentId,'nuage');assert.equal(by.get('nuage').topologyPlane,'external');
 assert.equal(by.get('mesh').layoutParentId,null);assert.equal(by.get('passage').layoutParentId,null);assert.equal(by.get('relay').topologyPlane,'remote');
 assert.equal(new Set(g.nodes.filter(n=>n.type==='service').map(n=>n.y)).size,1);assert.equal(by.get('diagram:internet').traffic,undefined);
 for(let i=0;i<g.nodes.length;i++)for(let j=0;j<i;j++){const a=g.nodes[i],b=g.nodes[j];assert(Math.abs(a.x-b.x)>=(a.width+b.width)/2||Math.abs(a.y-b.y)>=(a.height+b.height)/2);}
});
test('personal source, identities, observations and live metrics are preserved',()=>{
 const original=JSON.stringify(f.data),personal=networkGraph(f.data),saved=assignClientPositions(personal,{type:'reseau-live-layout',version:1,nodes:[]}).layout;
 const g=auto(f.data);assert.equal(JSON.stringify(f.data),original);assert.deepEqual(assignClientPositions(networkGraph(f.data),saved).layout,saved);assert(g.deviceRoutes['demo:phone'].serviceIds.includes('docs'));assert(!g.deviceRoutes['demo:direct'].nodeIds.includes('box'));
});
test('any host or service IDs work and new services do not move existing cards',()=>{
 const d=structuredClone(f.data),g=networkGraph(d),saved=assignClientPositions(g,{type:'reseau-live-layout',version:1,nodes:[]}).layout;
 d.network.entities.push({id:'source:new-app',type:'service',name:'Une autre application',hostId:'nuage',siteId:'datacenter',presence:'online',health:{reachable:true,method:'TCP'}});
 const next=assignClientPositions(networkGraph(d),saved).layout;for(const n of saved.nodes)assert.deepEqual(next.nodes.find(p=>p.id===n.id),n);
 const a=auto(d).nodes.find(n=>n.id==='source:new-app');assert.equal(a.layoutParentId,'nuage');assert.equal(a.topologyPlane,'external');assert(!a.cardActive);
});
test('view preference is separate from shared geometry and missing storage is tolerated',()=>{
 const values=new Map(),storage={setItem:(k,v)=>values.set(k,v),getItem:k=>values.get(k)};saveNetworkView('automatic',storage);assert.equal(readNetworkView(storage),'automatic');assert.equal(readNetworkView({getItem(){throw Error()}}),'personal');
});
test('same-named service health uses ID first and unknowns are not outages',()=>{
 const at=f.document.checkedAt,data={services:[{id:'a',name:'Notes',reachable:true,checkedAt:at},{id:'b',name:'Notes',reachable:null,checkedAt:at}],feeds:{services:{status:'ok',checkedAt:at}}};
 assert.equal(serviceHealth(data,{id:'b',name:'Notes'}).state,'unknown');
});
