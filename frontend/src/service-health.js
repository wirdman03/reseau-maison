// Availability is independent of sessions, traffic, owners and power state.
const current=(at,now)=>Number.isFinite(Date.parse(at))&&now-Date.parse(at)>=-5000&&now-Date.parse(at)<90000;
export function serviceHealth(data,def,now=Date.now()){
 const rows=data?.services||data?.feeds?.services?.data?.rows||[];
 const row=rows.find(r=>r.id===def.id)||rows.find(r=>r.name===def.name);
 const feed=data?.feeds?.[row?.feed||'services'];
 const fresh=!!row&&!row.stale&&feed?.status==='ok'&&current(feed.checkedAt,now)&&current(row.checkedAt,now);
 const state=!row?'unmonitored':!fresh||typeof row.reachable!=='boolean'?'unknown':row.reachable?'up':'down';
 return {row,state,label:({unmonitored:'Non surveillé',unknown:'État à actualiser',up:row?.discovered?'Port TCP répond':row?.httpStatus===401||row?.httpStatus===403?'Répond · accès protégé':'Répond',down:row?.discoveryState==='not-observed'?'Service non observé':'Ne répond pas'})[state]};
}
export function serviceFailures(data,now=Date.now()){
 return (data?.services||data?.feeds?.services?.data?.rows||[]).filter(r=>serviceHealth(data,r,now).state==='down');
}
