// Rates are bits/second, averaged over the server's observed interval, never link speed.
export function traffic(samples=[],stale=false){
  if(stale)return {status:'stale'};
  const valid=samples.filter(rate=>rate?.status==='measured'&&Number.isFinite(rate.downBps)&&rate.downBps>=0&&Number.isFinite(rate.upBps)&&rate.upBps>=0);
  if(!valid.length)return {status:samples.some(rate=>['warming','reset'].includes(rate?.status))?'warming':'unavailable'};
  return {status:valid.length===samples.length?'measured':'partial',downBps:valid.reduce((n,r)=>n+r.downBps,0),upBps:valid.reduce((n,r)=>n+r.upBps,0),windowSeconds:Math.max(...valid.map(r=>r.windowSeconds||0))};
}
export const measured=rate=>['measured','partial'].includes(rate?.status);
export function formatBps(value){
  if(!Number.isFinite(value)||value<0)return 'Non fourni';
  if(value>0&&value<1000)return '<0,001 Mbps';
  return new Intl.NumberFormat('fr-CH',{maximumFractionDigits:3}).format(value/1e6)+' Mbps';
}
export function rateText(rate){
  if(measured(rate))return `↓ ${formatBps(rate.downBps)} · ↑ ${formatBps(rate.upBps)}${rate.status==='partial'?' *':''}`;
  return rate?.status==='warming'?'Calcul…':rate?.status==='stale'?'Ancien relevé':'Débit non fourni';
}
export function routeTraffic(routes=[],stale=false){
  const unique=new Map(routes.map(route=>[(route.observerId||route.observer)+'|'+route.id,route]));
  return traffic([...unique.values()].map(r=>r.traffic),stale);
}
export const intervalText=rate=>measured(rate)?`Moyenne sur ${Math.round(rate.windowSeconds||15)} s${rate.status==='partial'?' · mesure partielle':''}`:'↓ vers l’appareil · ↑ vers l’hôte';

export const observedTraffic=row=>row.active||(row.traffic?.status==='measured'&&(row.traffic.downBps+row.traffic.upBps)>0);
