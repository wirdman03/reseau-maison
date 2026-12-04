import {wifiGroup} from './wifi-band.js';
export const mainWifiRadios=[
 {id:'radio-24',group:'wifi24',name:'Wi-Fi 2,4 GHz',offset:-300,direction:-1},
 {id:'radio-5',group:'wifi5',name:'Wi-Fi 5 GHz',offset:300,direction:1},
 {id:'radio-unknown',group:'wifi',name:'Wi-Fi à préciser',offset:900,direction:1}
];
export const mainWifiRadio=row=>mainWifiRadios.find(r=>r.group===wifiGroup(row));
export const wifiRadioPosition=(radio,home)=>({x:home.x+radio.offset,y:home.y-home.height/2-60-37});
export function routeMainWifi(graph){
 const byId=new Map(graph.nodes.map(n=>[n.id,n]));
 const edges=graph.edges.map(e=>{
  if(!['wifi','wifi-uplink'].includes(e.kind))return e;
  const a=byId.get(e.from),b=byId.get(e.to);if(!a||!b)return e;
  const from=e.kind==='wifi'?b:a,to=e.kind==='wifi'?a:b;
  const bottom=from.y+from.height/2,top=to.y-to.height/2,middle=(bottom+top)/2;
  return {...e,d:`M${from.x} ${bottom} V${middle} H${to.x} V${top}`,label:null,caption:null};
 });
 return {...graph,edges};
}
