import {profile} from './portable-profile.js';
import {automationSystems,systemInfo} from './system-palette.js';
export {automationSystems} from './system-palette.js';
import {automationInventory as inventory} from './portable-profile.js';
import {actuatorStates,actuatorSummary} from './home-actuator-state.js';
import {homeElectricity,roomElectricity} from './home-electricity.js';
import {clientCardSize} from './client-card.js';
import {buildDeviceCatalog} from './device-catalog.js';


export const normaliseHome=v=>String(v||'').normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase();
export function automationDeviceOrder(a,b){
 const rank=d=>d.systems.includes('ikea')?99:Math.min(...d.systems.map(id=>{const n=automationSystems.findIndex(s=>s.id===id);return n<0?90:n;}));
 return rank(a)-rank(b)||a.name.localeCompare(b.name,'fr',{numeric:true});
}
export function discoveredAutomationDevices(data,includeReferences=false){
 const memberships=d=>Array.isArray(d.systems)&&d.systems.length?[...new Set(d.systems)]:['unclassified'];
 const result=inventory.devices.map(d=>({...d,systems:memberships(d)})),feeds=data?.feeds||{};
 for(const e of data?.network?.entities||[]){
  if(e.type!=='device'||!['light','outlet','sensor','camera','appliance','switch','fan','cover','climate'].includes(e.kind)&&!e.systems?.length)continue;
  const existing=result.find(d=>d.id===e.id||e.hardwareId&&d.hardwareId===e.hardwareId);
  if(existing){Object.assign(existing,{...e,systems:memberships(e),room:e.room||existing.room});continue;}
  result.push({...e,systems:memberships(e),source:e.connectorId||'Déclaration manuelle',note:'Déclaration ou métadonnées du lecteur ; les états absents restent inconnus.'});
 }
 for(const source of ['electricity','homeDevices'])for(const r of feeds[source]?.data?.devices||[]){
  if(!r?.id||!Array.isArray(r.systems))continue;
  const existing=result.find(d=>d.id===r.id||r.hardwareId&&d.hardwareId===r.hardwareId||(r.relatedIds||[]).includes(d.id));
  if(existing){existing.discoverySources=[...new Set([...(existing.discoverySources||[]),source])];continue;}
  // An unresolved HA registry reference may describe a device already shown by
  // another integration. Keep it in the infrastructure registry branch rather
  // than counting a second physical object in a room.
  if(source==='homeDevices'&&!r.hardwareId&&!includeReferences)continue;
  const room=profile.roomAliases?.[r.room]||r.room||'Pièce à préciser';
  result.push({...r,room,systems:memberships(r),kind:r.kind==='controller'?'device':r.kind,discovered:true,discoverySources:[source],note:source==='homeDevices'?'Référence du registre ; la présence réseau n’est pas mesurée.':'Métadonnées du lecteur électrique.'});
 }
 return result;
}
export function automationModel(data,{includeReferences=false}={}){
 const catalog=buildDeviceCatalog(data),fresh=r=>r&&!r.stale&&Number.isFinite(Date.parse(r.checkedAt))&&Date.now()-Date.parse(r.checkedAt)<120000;
 const devices=actuatorStates(homeElectricity(discoveredAutomationDevices(data,includeReferences).map(d=>{
  const match=catalog.find(r=>r.id===d.id||d.hardwareId&&(r.hardwareId===d.hardwareId||r.id==='wifi-'+d.hardwareId.slice(4)));
  const current=fresh(match),seen=current&&!!match.online;
  return {...d,room:d.room||'Pièce à préciser',roomKey:normaliseHome(d.room||'Pièce à préciser'),ips:match?.ips||d.ips||[],legacyNames:match?.legacyNames||[],networkSeen:seen,networkCheckedAt:current?match.checkedAt:null,networkLabel:seen?'Détecté sur le réseau':current?'Présence réseau non confirmée':'Pas de relevé réseau actuel',stateLabel:d.hardwareId?seen?'Détecté sur le réseau':'Présence non confirmée':'État non mesuré'};
 }),data?.feeds),data?.feeds?.electricity);
 const roomNames=[...new Set(devices.map(d=>d.room))].sort((a,b)=>a==='Pièce à préciser'?1:b==='Pièce à préciser'?-1:a.localeCompare(b,'fr'));
 const rooms=roomNames.map(name=>{const members=devices.filter(d=>d.room===name).sort(automationDeviceOrder);return {id:normaliseHome(name),name,devices:members,electricity:roomElectricity(members)};});
 const systems=[...new Set([...automationSystems.map(s=>s.id),...devices.flatMap(d=>d.systems)])].map(systemInfo).map(s=>{
  const gateway=s.id==='homeassistant'?catalog.find(r=>r.nodeId==='ha'):s.id==='ikea'&&profile.ikeaGatewayHardwareId?catalog.find(r=>r.hardwareId===profile.ikeaGatewayHardwareId):null;
  return {...s,count:devices.filter(d=>d.systems.includes(s.id)).length,gatewaySeen:!!gateway&&fresh(gateway)&&!!gateway.online};
 });
 const networkKnown=data?.network?.sources?.some(s=>s.status==='ok')||['wifi','lan'].some(key=>data?.feeds?.[key]?.status==='ok'&&Date.now()-Date.parse(data.feeds[key].checkedAt)<120000);
 return {devices,rooms,electricity:roomElectricity(devices),systems:systems.filter(s=>s.count>0),networkKnown,sources:inventory.sources};
}
// One permanent tree: rooms share a row; each room owns a vertical device column.
export function systemBand(systems){
 const colors=systems.map(id=>systemInfo(id).color).filter(Boolean);
 return colors.length>1?`linear-gradient(to right,${colors.map((c,i)=>`${c} ${i/colors.length*100}% ${(i+1)/colors.length*100}%`).join(',')})`:colors[0]||'#c9dbd0';
}
export function automationDiagram(model,{room=null,system='all',query='',expandedGroups=[],collapsedGroups=[]}={}){
 const q=normaliseHome(query),matches=d=>(system==='all'||d.systems.includes(system))&&(!q||normaliseHome([d.name,d.model,d.room,...d.systems.map(id=>systemInfo(id).name),...d.ips,...d.legacyNames].join(' ')).includes(q));
 const rooms=model.rooms.map(r=>({...r,devices:r.devices.filter(matches)})).filter(r=>r.devices.length);
 const nodes=[],paths=[],pitch=250,roomY=280,firstY=550,devicePitch=230;
 const root={id:'home-root',name:profile.houseName||'Ma maison',x:120+Math.max(0,rooms.length-1)*pitch/2,y:80,width:200,height:164,role:'home'};
 for(const [i,r] of rooms.entries()){
  const x=120+i*pitch;
  nodes.push({id:'room-'+r.id,name:r.name,subtitle:r.devices.length+' équipement'+(r.devices.length>1?'s':''),kind:'room',room:r,role:'room',x,y:roomY,width:176,height:164});
  paths.push({id:'room-'+r.id,d:`M${root.x} 162 V180 H${x} V198`});
  // A side trunk keeps the links out of the cards, including tall columns.
  const ordered=[...r.devices].sort(automationDeviceOrder);
  const cards=[],seenGroups=new Set();
  for(const device of ordered){
   // A device belongs to a single group, even when several integrations overlap.
   // In a system-filtered view, use that system. Otherwise use the primary
   // category in display order; secondary integrations stay on child cards.
   const memberships=d=>[system!=='all'?system:d.systems.includes('ikea')?'ikea':automationSystems.find(s=>d.systems.includes(s.id))?.id||d.systems[0]];
   const key=memberships(device).join('+');
   const members=device.systems.includes('unclassified')?[]:ordered.filter(d=>memberships(d).join('+')===key);
   if(members.length<2){cards.push({device});continue;}
   const id=key+'-group-'+r.id;
   if(seenGroups.has(id))continue;
   seenGroups.add(id);
   const expanded=expandedGroups.includes(id)||!!q&&!collapsedGroups.includes(id);
   const commonSystems=device.systems.filter(id=>members.every(d=>d.systems.includes(id)));
   const groupSystem=memberships(device)[0];
   cards.push({group:true,id,system:groupSystem,systems:commonSystems,expanded,members});
   if(expanded)cards.push(...members.map(device=>({device})));
  }
  for(const [j,card] of cards.entries()){
   const y=firstY+j*devicePitch;
   if(card.group){
    const {id,system:groupSystem,systems,expanded,members}=card;
    const shortNames={ikea:'IKEA',tapo:'TP-Link',diy:'DIY',google:'Google Cast',homeassistant:'Home Assistant',alexa:'Amazon Alexa',smartthings:'Samsung SmartThings'};
    const secondary=systems.filter(id=>id!==groupSystem).map(id=>shortNames[id]||id).join(' · ');
    const count=members.length+(members.every(d=>d.kind==='camera')?' caméras':' équipements');
    nodes.push({id,name:(shortNames[groupSystem]||systemInfo(groupSystem).name)+' · '+r.name,subtitle:count+(secondary?' · '+secondary:''),kind:'group',role:'group',roomId:r.id,systems,expanded,actuators:actuatorSummary(members),x,y,width:clientCardSize.width,height:176});
    paths.push({id,d:`M${x} 362 V406 H${x-112} V${y} H${x-88}`,color:systemInfo(groupSystem).color});
   }else{
    const d=card.device;
    nodes.push({id:d.id,name:d.name,subtitle:d.systemLabel||d.systems.map(id=>systemInfo(id).name).filter(Boolean).join(' · '),kind:d.kind,device:d,role:'device',roomId:r.id,x,y,...clientCardSize});
    paths.push({id:d.id,d:`M${x} 362 V406 H${x-112} V${y} H${x-88}`,color:automationSystems.find(s=>s.id===d.systems[0])?.color});
   }
  }
 }
 return {root,nodes,paths,current:rooms.find(r=>r.id===room)||null,rooms,bounds:{left:-15,right:Math.max(255,120+Math.max(0,rooms.length-1)*pitch+130),top:-15,bottom:Math.max(650,...nodes.map(n=>n.y+n.height/2+35))}};
}
