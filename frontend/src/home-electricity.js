import {profile} from './portable-profile.js';
const scalar=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
export const powerText=v=>scalar(v)?(v>0&&v<.1?'<0,1':new Intl.NumberFormat('fr-CH',{maximumFractionDigits:1}).format(v))+' W':'Indisponible';
export const kilowattText=v=>scalar(v)?(v>0&&v<1?'<0,001':new Intl.NumberFormat('fr-CH',{maximumFractionDigits:3}).format(v/1000))+' kW':'Indisponible';
export const energyText=v=>scalar(v)?new Intl.NumberFormat('fr-CH',{maximumFractionDigits:3}).format(v)+' kWh':'Indisponible';
export function electricityFor(devices,feed,now=Date.now()){
 const age=now-Date.parse(feed?.checkedAt),fresh=feed?.status==='ok'&&age>=-5000&&age<=60000;
 const rows=new Map((feed?.data?.rows||[]).map(r=>[r.id,r]));
 return devices.map(d=>{
  const row=rows.get(d.id),meter=!!d.powerMeter||!!row;
  if(!meter)return {...d,electricity:null};
  const valid=fresh&&row?.reachable===true,sourceAge=now-Date.parse(row?.powerObservedAt),powerFresh=valid&&row?.powerFresh!==false&&(!row?.powerObservedAt||sourceAge>=-5000&&sourceAge<=120000);
  return {...d,electricity:{powerW:powerFresh&&scalar(row.powerW)?row.powerW:null,energyKWh:valid&&scalar(row.energyKWh)?row.energyKWh:null,energyUpdatedAt:valid?row.energyUpdatedAt:null,lastPowerW:valid&&scalar(row.lastPowerW)?row.lastPowerW:null,powerObservedAt:valid?row.powerObservedAt:null,source:row?.source||'IKEA DIRIGERA',checkedAt:valid?feed.checkedAt:null}};
 });
}
export function roomElectricity(devices){
 const meters=[...new Map(devices.filter(d=>d.electricity).map(d=>[d.id,d])).values()],valid=meters.filter(d=>scalar(d.electricity.powerW));
 return {meters:meters.length,measured:valid.length,powerW:valid.length?valid.reduce((n,d)=>n+d.electricity.powerW,0):null,partial:valid.length>0&&valid.length<meters.length};
}

// This one physical outlet supplies both Macs. Never apportion or sum it twice.
export function sharedServerElectricity(feed,now=Date.now()){
 if(!feed)return null;
 if(!profile.sharedPower?.meterId)return null;
 const id=profile.sharedPower.meterId,meter=electricityFor([{id,powerMeter:true}],feed,now)[0].electricity;
 return {...meter,meterId:id,label:profile.sharedPower?.label||'Alimentation partagée',outlet:profile.sharedPower?.outlet||'Prise mesurée',shared:true};
}

export function homeElectricity(devices,feeds,now=Date.now()){
 const results=new Map();
 for(const source of new Set(devices.map(d=>d.electricitySource||'electricity'))){
  for(const d of electricityFor(devices.filter(d=>(d.electricitySource||'electricity')===source),feeds?.[source],now))results.set(d.id,d);
 }
 return devices.map(d=>results.get(d.id));
}
