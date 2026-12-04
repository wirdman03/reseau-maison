export const deviceStyles={
  computer:{name:'Ordinateur',dash:'none'},laptop:{name:'Ordinateur',dash:'none'},
  phone:{name:'Téléphone',dash:'7 5'},tablet:{name:'Tablette',dash:'9 4 2 4'},
  console:{name:'Console',dash:'1 5'},tv:{name:'Téléviseur',dash:'13 5'},
  device:{name:'Autre appareil',dash:'3 3'}
};
export const deviceStyle=node=>deviceStyles[node.kind]||deviceStyles.device;

export function selectedDevicePath(graph,id){
  const route=graph.deviceRoutes[id];
  if(route)return {...route,nodeIds:new Set(route.nodeIds),edgeIds:new Set(route.edgeIds),deviceId:id};
  const edges=graph.edges.filter(e=>!e.hidden&&(e.from===id||e.to===id));
  return {nodeIds:new Set([id,...edges.flatMap(e=>[e.from,e.to])]),edgeIds:new Set(edges.map(e=>e.id)),serviceIds:[]};
}
