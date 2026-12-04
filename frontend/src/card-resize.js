const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
// Opposite edge/corner stays fixed. dx/dy are in world units, after zoom.
export function resizedCard(node,direction,dx,dy){
 let {x,y,width,height}=node;
 if(direction.includes('e')){const next=clamp(width+dx,80,600);x+=(next-width)/2;width=next;}
 if(direction.includes('w')){const next=clamp(width-dx,80,600);x-=(next-width)/2;width=next;}
 if(direction.includes('s')){const next=clamp(height+dy,60,700);y+=(next-height)/2;height=next;}
 if(direction.includes('n')){const next=clamp(height-dy,60,700);y-=(next-height)/2;height=next;}
 return {...node,x:Math.round(clamp(x,-10000,10000)),y:Math.round(clamp(y,-10000,10000)),width:Math.round(width),height:Math.round(height)};
}
