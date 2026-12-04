import React,{useEffect,useRef} from 'react';
import {X} from 'lucide-react';
export default function MapHelp({title,onClose,children}){
 const ref=useRef();
 useEffect(()=>{const dialog=ref.current;dialog.showModal();return()=>{if(dialog.open)dialog.close();};},[]);
 return <dialog ref={ref} className="map-guide" aria-labelledby="map-help-title" onCancel={onClose} onClick={e=>{if(e.target===e.currentTarget)onClose();}}>
  <header className="map-guide-header"><div><h2 id="map-help-title">{title}</h2><p>Légendes, inventaire et détails du plan.</p></div><button aria-label="Fermer l’aide du plan" onClick={onClose}><X size={20}/></button></header>
  {children}
 </dialog>;
}
