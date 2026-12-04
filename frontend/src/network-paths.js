// Offset a rectangular SVG path to keep simultaneous owner colours distinct.
export function parallelPath(path,offset){
 if(!offset)return path;
 let x=0,y=0;const points=[];
 for(const [,kind,raw] of path.matchAll(/([MLHV])([^MLHV]+)/g)){const n=raw.trim().split(/[ ,]+/).map(Number);if(kind==='M'||kind==='L')[x,y]=n;else if(kind==='H')x=n[0];else y=n[0];points.push({x:x+offset,y:y+offset});}
 return points.map((p,i)=>`${i?'L':'M'}${p.x} ${p.y}`).join(' ');
}
