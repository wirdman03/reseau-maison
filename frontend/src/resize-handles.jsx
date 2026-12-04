import React,{useEffect,useRef,useState} from 'react';
import {resizedCard} from './card-resize.js';
import './resize-handles.css';
const handles=[['nw','coin haut gauche'],['n','hauteur en haut'],['ne','coin haut droit'],['e','largeur à droite'],['se','coin bas droit'],['s','hauteur en bas'],['sw','coin bas gauche'],['w','largeur à gauche']];
export default function ResizeHandles({node,zoom,selector,onChange,onStart,disabled=false}){
 const drag=useRef(null),[size,setSize]=useState(null);
 useEffect(()=>{if(!node)return;const el=document.querySelector(selector);if(!el)return;const measure=()=>{const r=el.getBoundingClientRect();const next={width:Math.round(r.width/zoom),height:Math.round(r.height/zoom)};setSize(old=>old?.width===next.width&&old?.height===next.height?old:next);};measure();const observer=new ResizeObserver(measure);observer.observe(el);return()=>observer.disconnect();},[node?.id,node?.width,node?.height,zoom,selector]);
 if(!node)return null;const frame=node.resized?node:{...node,...size},scale=1/zoom;
 const down=(event,direction)=>{if(event.button!==0||disabled)return;event.preventDefault();event.stopPropagation();event.currentTarget.setPointerCapture(event.pointerId);event.currentTarget.focus({preventScroll:true});drag.current={id:event.pointerId,x:event.clientX,y:event.clientY,node:frame,direction,zoom};onStart?.();};
 const move=event=>{const g=drag.current;if(!g||g.id!==event.pointerId)return;event.preventDefault();event.stopPropagation();onChange(resizedCard(g.node,g.direction,(event.clientX-g.x)/g.zoom,(event.clientY-g.y)/g.zoom));};
 const end=event=>{event.stopPropagation();drag.current=null;};
 const key=(event,direction)=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Escape'].includes(event.key))return;event.preventDefault();event.stopPropagation();if(event.key==='Escape'){if(drag.current)onChange(drag.current.node);drag.current=null;return;}const step=event.shiftKey?1:10;onStart?.();onChange(resizedCard(frame,direction,event.key==='ArrowLeft'?-step:event.key==='ArrowRight'?step:0,event.key==='ArrowUp'?-step:event.key==='ArrowDown'?step:0));};
 return <div className="card-resize-frame" data-resize-for={node.id} style={{left:frame.x-frame.width/2,top:frame.y-frame.height/2,width:frame.width,height:frame.height,'--resize-scale':scale,'--resize-border':scale+'px'}} aria-label={'Taille de '+node.name}>
 {handles.map(([direction,label])=><button key={direction} type="button" className={'card-resize-handle resize-'+direction} data-resize-direction={direction} disabled={disabled} aria-label={'Redimensionner '+node.name+' : '+label} title={label+' · flèches pour ajuster, Maj pour 1 px'} onPointerDown={e=>down(e,direction)} onPointerMove={move} onPointerUp={end} onPointerCancel={e=>{if(drag.current)onChange(drag.current.node);end(e);}} onClick={e=>{e.preventDefault();e.stopPropagation();}} onKeyDown={e=>key(e,direction)}/>)}
 <span className="card-resize-size" style={{transform:`translateX(-50%) scale(${scale})`}}>{frame.width} × {frame.height} px</span></div>;
}
