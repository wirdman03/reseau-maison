import {profile} from './portable-profile.js';
const defaultSystems=[{id:'diy',name:'DIY · Raspberry Pi',color:'#7041C4'},{id:'google',name:'Google Cast',color:'#E55757'},{id:'homeassistant',name:'Home Assistant',color:'#268FE2'},{id:'alexa',name:'Amazon Alexa',color:'#00A6C7'},{id:'smartthings',name:'Samsung SmartThings',color:'#148C91'},{id:'tapo',name:'Tapo · TP-Link',color:'#3F9560'},{id:'unclassified',name:'Système à préciser',color:'#87948E'},{id:'ikea',name:'IKEA DIRIGERA',color:'#F4C542'}];
export const automationSystems=[...(profile.systems?.length?profile.systems.filter(s=>s.id!=='unclassified'):defaultSystems.filter(s=>s.id!=='unclassified')),{id:'unclassified',name:'Système à préciser',color:'#87948E',order:90}].sort((a,b)=>(a.order??0)-(b.order??0));
export function systemInfo(id){
 const known=automationSystems.find(s=>s.id===id);if(known)return known;
 const label=String(id||'Système à préciser');let hash=0;for(const c of label)hash=(hash*31+c.codePointAt(0))>>>0;
 return {id,name:label,color:['#527DAB','#9067A8','#B27F50','#508C7C','#AF6880'][hash%5]};
}
