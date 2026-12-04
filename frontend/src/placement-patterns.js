// Display geometry only. Samples never establish device identity or connectivity.
export const median=values=>{const s=values.filter(Number.isFinite).sort((a,b)=>a-b);return s.length?(s[Math.floor((s.length-1)/2)]+s[Math.floor(s.length/2)])/2:null;};
export function clusters(values,tolerance=35){
 const out=[];for(const v of values.filter(Number.isFinite).sort((a,b)=>a-b)){const last=out.at(-1);if(last&&v-median(last)<=tolerance)last.push(v);else out.push([v]);}
 return out.map(values=>({value:median(values),count:values.length}));
}
export function inferredStep(values,fallback,min=200){
 const xs=clusters(values).map(c=>c.value),steps=xs.slice(1).map((v,i)=>v-xs[i]).filter(v=>v>=min&&v<=fallback*2);
 return median(steps)||fallback;
}
export const overlaps=(a,b,pad=16)=>Math.abs(a.x-b.x)<(a.width+b.width)/2+pad&&Math.abs(a.y-b.y)<(a.height+b.height)/2+pad;
export function learnedRow(samples,{x,y,step=250,direction=1}){
 const ys=clusters(samples.map(n=>n.y)).sort((a,b)=>b.count-a.count),line=ys[0]?.value??y;
 const peers=samples.filter(n=>Math.abs(n.y-line)<=35);
 return {x:peers.length?(direction<0?Math.max(...peers.map(n=>n.x)):Math.min(...peers.map(n=>n.x))):x,y:line,step:inferredStep(peers.map(n=>n.x),step),direction};
}
export function learnedGrid(samples,parent,style){
 const xs=clusters(samples.map(n=>n.x));
 const columns=style.columns.map(offset=>{const target=parent.x+offset,nearest=[...xs].sort((a,b)=>Math.abs(a.value-target)-Math.abs(b.value-target))[0];return nearest&&Math.abs(nearest.value-target)<120?nearest.value:target;});
 const columnSamples=samples.filter(n=>columns.some(x=>Math.abs(n.x-x)<=40));
 return {columns,firstY:columnSamples.length?Math.min(...columnSamples.map(n=>n.y)):parent.y+style.firstY,stepY:inferredStep(columnSamples.map(n=>n.y),style.stepY,208)};
}
export function freePosition(position,node,occupied,max=500){
 for(let i=0;i<max;i++){const p={...node,...position(i)};if(Math.abs(p.x)>10000||Math.abs(p.y)>10000)continue;if(!occupied.some(n=>overlaps(p,n)))return p;}
 return null;
}
