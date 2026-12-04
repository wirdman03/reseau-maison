import {validateLiveLayout} from './live-layout.js';
export function validateSharedLayout(value,scope='network'){
  if(!value||value.version!==1||!Number.isSafeInteger(value.revision)||value.revision<0||!(value.updatedAt===null||typeof value.updatedAt==='string'))throw Error('Réponse de synchronisation invalide.');
  return {version:1,revision:value.revision,updatedAt:value.updatedAt,layout:validateLiveLayout(value.layout,scope==='network'?150:500)};
}
const endpoint=scope=>{if(!['network','infrastructure','automation'].includes(scope))throw Error('Plan inconnu.');return '/api/v1/layout'+(scope==='network'?'':'/'+scope);};
export async function fetchSharedLayout(scope='network'){
  const response=await fetch(endpoint(scope),{cache:'no-store',signal:AbortSignal.timeout(9000)});
  if(!response.ok)throw Error('La disposition partagée est momentanément indisponible.');
  return validateSharedLayout(await response.json(),scope);
}
export async function postSharedLayout(layout,baseRevision,scope='network'){
  const url=endpoint(scope),body=JSON.stringify({layout:validateLiveLayout(layout,scope==='network'?150:500),baseRevision});
  let response;try{response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body,signal:AbortSignal.timeout(10000)});}catch{throw Error('Enregistrement non confirmé par le serveur. Tes changements restent en cours.');}
  if(response.status===409){const value=await response.json(),e=Error('Une autre disposition a été enregistrée depuis. Annule pour la reprendre ; ton brouillon reste disponible.');e.current=validateSharedLayout(value.current,scope);throw e;}
  if(!response.ok)throw Error('Enregistrement non confirmé par le serveur. Tes changements restent en cours.');
  return validateSharedLayout(await response.json(),scope);
}
