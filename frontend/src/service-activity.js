import {profile} from './portable-profile.js';
import {serviceHealth} from './service-health.js';
import {entries,usages,activeObservation} from './generic-network.js';
export {serviceHealth};
export const serviceDefinitions=profile.services||[];
export const freshFeed=(f,age=120000,now=Date.now())=>f?.status==='ok'&&Number.isFinite(Date.parse(f.checkedAt))&&now-Date.parse(f.checkedAt)>=-5000&&now-Date.parse(f.checkedAt)<age;
export const availableServices=data=>{const map=new Map();for(const s of [...(profile.services||[]),...(data?.network?.entities||[]).filter(e=>e.type==='service'),...(data?.services||[])])map.set(s.id,{...map.get(s.id),...s});return [...map.values()];};
export function buildServiceActivity(data,now=Date.now()){
 const catalog=entries(data);
 return availableServices(data).map(def=>{const observations=usages(data,def.id),host=catalog.find(h=>h.id===def.hostId),capabilities=(data?.network?.capabilities||[]).filter(c=>c.current&&c.serviceIds?.includes(def.id)),known=capabilities.some(c=>['available','partial'].includes(c.items?.usage?.state));return {...def,host:host?.name||'Hôte non précisé',health:serviceHealth(data,def,now),observations,active:observations.length>0,activityKnown:known,transfers:observations.filter(o=>o.kind==='transfer'),foreground:observations.filter(o=>o.kind==='foreground'),foregroundKnown:known,trafficKnown:known,players:observations.filter(o=>o.kind==='playback')};});
}
