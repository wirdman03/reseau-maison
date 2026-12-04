// An actuator's on/off state comes only from fresh explicit hub telemetry.
// Power consumption, network presence and always-on rules are never substitutes.
export function actuatorStates(devices,feed,now=Date.now()){
 const age=now-Date.parse(feed?.checkedAt),fresh=feed?.status==='ok'&&age>=-5000&&age<=60000;
 const rows=new Map((feed?.data?.states||[]).map(row=>[row.id,row]));
 return devices.map(device=>{
  if(!['light','outlet'].includes(device.kind))return {...device,switchState:null};
  const row=rows.get(device.id),state=fresh&&row?.kind===device.kind&&['on','off'].includes(row.state)?row.state:'unknown';
  const label=state==='unknown'?(device.kind==='light'?'Éteint ou indisponible':'Coupée ou indisponible'):device.kind==='light'?(state==='on'?'Allumée':'Éteinte'):(state==='on'?'Sous tension':'Coupée');
  return {...device,switchState:{state,label,checkedAt:state==='unknown'?null:feed.checkedAt},stateLabel:label};
 });
}
export function actuatorSummary(devices){
 const states=devices.filter(d=>d.switchState).map(d=>d.switchState.state);
 return {total:states.length,on:states.filter(s=>s==='on').length,off:states.filter(s=>s==='off').length,unknown:states.filter(s=>s==='unknown').length};
}
