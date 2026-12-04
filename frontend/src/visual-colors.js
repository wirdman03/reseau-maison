import {profile,automationInventory} from './portable-profile.js';
import {automationSystems} from './system-palette.js';
// These accents describe presentation, never identity, activity or permissions.
const categories={home:'#287FAD',wifi:'#287FAD',ethernet:'#16848B',domotique:'#328974',network:'#397F63',servers:'#6874CF',access:'#8060BF',remote:'#387AC3',sessions:'#B78315',services:'#328974',unknown:'#927439'};
const palette=['#8060BF','#D35C88','#168D9C','#387AC3','#B78315','#378964'];
const valid=c=>typeof c==='string'&&/^#[\da-f]{6}$/i.test(c);
const stable=id=>{let n=2166136261;for(const c of String(id))n=Math.imul(n^c.charCodeAt(0),16777619);return palette[(n>>>0)%palette.length];};
export const accentStyle=color=>({'--visual-accent':valid(color)?color:'#72888A'});
export const categoryStyle=id=>accentStyle(categories[id]);
export const serviceStyle=id=>{const service=(profile.services||[]).find(s=>s.id===id);return accentStyle(valid(service?.color)?service.color:stable(id));};
export const personStyle=person=>accentStyle(person?.color?.ink);
export function deviceStyle(row){
 const known=(automationInventory.devices||[]).find(d=>d.hardwareId&&d.hardwareId===row.hardwareId||d.id===row.id);
 const system=(row.systems||known?.systems||[]).map(id=>automationSystems.find(s=>s.id===id)).find(Boolean);
 return accentStyle(row.person?.color?.ink||system?.color||categories[row.category||row.group]||categories[row.connectionType]||categories.unknown);
}
