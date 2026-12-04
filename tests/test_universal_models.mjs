import {test} from 'node:test';import assert from 'node:assert/strict';
globalThis.RESEAU_PROFILE={houseName:'Lieu générique',people:[],entities:[],services:[],hosts:[],inventory:{hardware:{}},automationInventory:{devices:[],sources:[]},systems:[],localSiteIds:['site']};
const {networkGraph}=await import('../frontend/src/generic-network.js');
const {automaticNetworkGraph}=await import('../frontend/src/automatic-network-layout.js');
const {automationModel,automationDiagram}=await import('../frontend/src/home-automation-model.js');
test('manual and provider-neutral network attachments produce configured links without inventing Wi-Fi',()=>{
 const entities=[{id:'site',type:'site',name:'Lieu'},{id:'router',type:'router',name:'Box libre',siteId:'site'},{id:'net',type:'network',name:'Segment',parentId:'router'},{id:'object',type:'device',name:'Objet',networkId:'net',presence:'unknown'}];
 const graph=networkGraph({network:{entities,observations:[],links:[]} },'all',{canonical:true});assert.ok(graph.edges.some(e=>e.from==='object'&&e.to==='net'&&e.evidence==='configured'));assert.ok(!graph.nodes.some(n=>n.wifiAccess));const automatic=automaticNetworkGraph(graph);assert.equal(automatic.nodes.find(n=>n.id==='object').layoutParentId,'net');assert.equal(entities[3].presence,'unknown');
});
test('arbitrary automation systems and generic declared lights appear without a vendor inventory',()=>{
 const data={feeds:{},network:{entities:[{id:'one',type:'device',name:'Lumière libre',kind:'light',room:'Atelier',systems:['Mon écosystème'],presence:'configured',ips:[]},{id:'two',type:'device',name:'Autre lumière',kind:'light',room:'Atelier',systems:['Mon écosystème'],presence:'unknown',ips:[]}],sources:[]}};
 const model=automationModel(data);assert.equal(model.devices.length,2);assert.equal(model.systems.find(s=>s.id==='Mon écosystème').count,2);assert.equal(model.devices[0].switchState.state,'unknown');const diagram=automationDiagram(model);assert.equal(diagram.root.name,'Lieu générique');assert.ok(diagram.nodes.some(n=>n.role==='group'&&n.name.includes('Mon écosystème')));assert.doesNotThrow(()=>automationDiagram(model,{system:'Mon écosystème'}));
});
