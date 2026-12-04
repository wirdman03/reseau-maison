import React,{useEffect,useRef,useState} from 'react';
import {Maximize2,Minimize2} from 'lucide-react';
import './map-fullscreen.css';
const fullElement=()=>document.fullscreenElement||document.webkitFullscreenElement;
const exitNative=()=>{const exit=document.exitFullscreen||document.webkitExitFullscreen;return exit?.call(document);};

export default function MapFullscreen(){
 const button=useRef(null),surface=useRef(null),modeRef=useRef('none'),alive=useRef(true),busy=useRef(false),background=useRef([]);
 const [mode,setMode]=useState('none');
 const restoreBackground=()=>{for(const node of background.current)node.inert=false;background.current=[];};
 const update=next=>{
  if(next==='none'){restoreBackground();surface.current?.removeAttribute('data-map-fullscreen');}
  else if(!background.current.length){
   for(let branch=surface.current;branch?.parentElement;branch=branch.parentElement){
    for(const sibling of branch.parentElement.children)if(sibling!==branch&&sibling instanceof HTMLElement&&!sibling.inert){sibling.inert=true;background.current.push(sibling);}
    if(branch.parentElement===document.body)break;
   }
  }
  if(next!=='none'&&surface.current)surface.current.dataset.mapFullscreen=next;
  modeRef.current=next;if(alive.current)setMode(next);
 };
 const finish=()=>{update('none');if(alive.current&&button.current?.isConnected)button.current.focus({preventScroll:true});};
 const leave=async()=>{
  const target=surface.current;
  if(fullElement()===target){try{await exitNative();}catch{}if(fullElement()===target)return;}
  finish();
 };
 useEffect(()=>{
  alive.current=true;
  const change=()=>{
   const target=surface.current;if(!target)return;
   if(fullElement()===target){update('native');}
   else if(modeRef.current==='native')finish();
  };
  const key=e=>{if(e.key==='Escape'&&modeRef.current!=='none'&&!document.querySelector('dialog[open]')){if(modeRef.current==='expanded')e.preventDefault();void leave();}};
  document.addEventListener('fullscreenchange',change);document.addEventListener('webkitfullscreenchange',change);document.addEventListener('keydown',key);
  return()=>{
   alive.current=false;document.removeEventListener('fullscreenchange',change);document.removeEventListener('webkitfullscreenchange',change);document.removeEventListener('keydown',key);
   restoreBackground();
   const target=surface.current;target?.removeAttribute('data-map-fullscreen');
   if(target&&fullElement()===target)try{Promise.resolve(exitNative()).catch(()=>{});}catch{}
  };
 },[]);
 const toggle=async()=>{
  if(busy.current)return;
  if(modeRef.current!=='none'){await leave();return;}
  const target=button.current.closest('.network-map,.domo-map,.infra-map');if(!target)return;surface.current=target;busy.current=true;
  try{
   const request=target.requestFullscreen||target.webkitRequestFullscreen;
   if(request){await request.call(target);if(fullElement()===target){update('native');return;}}
   if(alive.current&&target.isConnected){update('expanded');}
  }catch{
   if(alive.current&&target.isConnected){update('expanded');}
  }finally{busy.current=false;}
 };
 const active=mode!=='none',Icon=active?Minimize2:Maximize2;
 return <span className="map-fullscreen-control"><button ref={button} type="button" onClick={toggle} className="map-fullscreen-button" aria-pressed={active} aria-label={active?'Quitter le plein écran du plan':'Mettre le plan en plein écran'} title={active?'Quitter le plein écran du plan (Échap)':'Afficher uniquement le plan'}><Icon size={16}/><span>{active?'Quitter':'Plein écran'}</span></button><span className="sr-only" role="status">{mode==='native'?'Plan en plein écran. Échap pour revenir.':mode==='expanded'?'Plan agrandi dans la fenêtre. Échap pour revenir.':''}</span>{mode==='expanded'&&<small className="map-fullscreen-hint">Vue agrandie · Échap</small>}</span>;
}
