import {sharedServerElectricity} from './home-electricity.js';
import {traffic,routeTraffic,measured,observedTraffic} from './network-traffic.js';
const normalize=value=>String(value||'').normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase();
const palette=[{ink:'#267e79',soft:'#e5f3ef',fill:'#a9d6cf'},{ink:'#a66122',soft:'#fbefe0',fill:'#ecc8a3'},{ink:'#386db0',soft:'#e8f0fa',fill:'#b0c9eb'},{ink:'#a04455',soft:'#fae9ec',fill:'#e9b3bd'},{ink:'#557c2b',soft:'#eef5e3',fill:'#c2d99f'}];
import {profile} from './portable-profile.js';
export function personIdentity(owner,...names){
 const label=String(owner||'').trim(),norm=v=>normalize(v).replace(/[^a-z0-9]+/g,' ').trim();
 const find=value=>{const n=' '+norm(value)+' ';return (profile.people||[]).filter(p=>[p.name,...p.aliases||[]].some(a=>norm(a)&&n.includes(' '+norm(a)+' ')));};
 const matches=label?find(label):names.flatMap(find),unique=[...new Map(matches.map(p=>[p.id,p])).values()];
 if(unique.length===1){const p=unique[0];return {key:'person:'+p.id,name:p.name,color:{ink:p.color,fill:p.color,soft:'#fff'}};}
 if(!label)return null;
 let hash=2166136261;for(const c of normalize(label))hash=Math.imul(hash^c.charCodeAt(0),16777619);
 return {key:'person:'+normalize(label),name:label,color:palette[(hash>>>0)%palette.length]};
}
export function deviceColor(key,...names){
  const person=personIdentity('',...names);if(person)return person.color;
  let hash=2166136261;for(const c of String(key))hash=Math.imul(hash^c.charCodeAt(0),16777619);
  return palette[(hash>>>0)%palette.length];
}
export function primaryIP(ips=[]){return ips.find(ip=>!ip.includes(':'))||ips[0]||null;}
export function colorGroups(devices=[]){
  const groups=new Map();
  for(const device of devices){
    const key=device.person?.key||device.key;
    if(!groups.has(key))groups.set(key,{key,name:device.person?.name||device.name,color:device.color,devices:[]});
    if(!groups.get(key).devices.some(d=>d.key===device.key))groups.get(key).devices.push(device);
  }
  return [...groups.values()];
}
export function splitBackground(devices=[]){
  devices=colorGroups(devices);
  if(!devices.length)return undefined;
  const separators=devices.slice(1).map((_,i)=>{
    const boundary=(i+1)/devices.length*100;
    return `linear-gradient(90deg, transparent 0 calc(${boundary}% - 1.5px), #fff calc(${boundary}% - 1.5px) calc(${boundary}% + 1.5px), transparent calc(${boundary}% + 1.5px) 100%)`;
  });
  const colors='linear-gradient(90deg, '+devices.map((device,i)=>`${device.color.ink||device.color.fill} ${i/devices.length*100}% ${(i+1)/devices.length*100}%`).join(', ')+')';
  return [...separators,colors].join(', ');
}

