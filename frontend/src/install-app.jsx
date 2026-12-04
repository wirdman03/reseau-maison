import React,{useEffect,useRef,useState} from 'react';
import {Download,X} from 'lucide-react';

export default function InstallApp(){
 const prompt=useRef(null),dialog=useRef(null);
 const [open,setOpen]=useState(false),[installed,setInstalled]=useState(()=>matchMedia('(display-mode: standalone)').matches||navigator.standalone===true),[message,setMessage]=useState('');
 useEffect(()=>{
  const before=event=>{event.preventDefault();prompt.current=event;};
  const done=()=>{setInstalled(true);setOpen(false);};
  const mode=matchMedia('(display-mode: standalone)'),change=()=>setInstalled(mode.matches||navigator.standalone===true);
  window.addEventListener('beforeinstallprompt',before);window.addEventListener('appinstalled',done);mode.addEventListener('change',change);
  return()=>{window.removeEventListener('beforeinstallprompt',before);window.removeEventListener('appinstalled',done);mode.removeEventListener('change',change);};
 },[]);
 useEffect(()=>{if(open)dialog.current?.showModal();},[open]);
 async function install(){
  const event=prompt.current;
  if(!event){setMessage('');setOpen(true);return;}
  prompt.current=null;
  try{await event.prompt();const choice=await event.userChoice;if(choice.outcome==='accepted')setMessage('Installation demandée. Termine la confirmation du navigateur.');}
  catch{setOpen(true);}
 }
 const ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1),android=/Android/.test(navigator.userAgent);
 if(installed||window.reseauDesktop)return null;
 return <><button className="install-app" onClick={install}><Download size={16}/><span>Installer<span className="install-long"> l’application</span></span></button>{message&&<span className="sr-only" role="status">{message}</span>}{open&&<dialog ref={dialog} className="install-dialog" onCancel={()=>setOpen(false)} onClick={e=>{if(e.target===dialog.current)setOpen(false);}}><button className="install-close" aria-label="Fermer l’aide d’installation" onClick={()=>setOpen(false)}><X size={20}/></button><img src="/icons/app-192.png" width="64" height="64" alt=""/><h2>Installer Réseau maison</h2><p>Une icône pour retrouver ton tableau dans une fenêtre d’application, avec les mêmes cartes et réglages.</p>{ios?<p>Ouvre <strong>Partager</strong>, puis <strong>Ajouter à l’écran d’accueil</strong>. Si cette option n’est pas proposée dans Chrome, ouvre cette même adresse dans Safari.</p>:android?<p>Dans le menu <strong>⋮</strong> de Chrome, choisis <strong>Installer l’application</strong> ou <strong>Ajouter à l’écran d’accueil</strong>, selon l’option proposée.</p>:<><p>Dans Chrome ou Edge, utilise l’icône d’installation à droite de la barre d’adresse, ou l’option d’installation dans le menu du navigateur.</p><p>Sur Mac avec Safari : <strong>Fichier → Ajouter au Dock</strong>.</p></>}<p className="install-note">Le serveur et ton accès privé doivent rester joignables. Installer l’application n’ouvre aucun accès extérieur. Les données en direct ne sont pas enregistrées pour une consultation hors connexion.</p><button className="install-done" onClick={()=>setOpen(false)}>Compris</button></dialog>}</>;
}
