import React,{useEffect,useState} from 'react';
import {Moon} from 'lucide-react';
const key='reseau-maison.theme',valid=v=>['system','light','dark','dark-gray'].includes(v);
function preference(){try{const v=localStorage.getItem(key);return valid(v)?v:'system';}catch{return 'system';}}
export default function ThemeControl(){
 const [theme,setTheme]=useState(preference);
 useEffect(()=>{
  const media=matchMedia('(prefers-color-scheme: dark)');
  function apply(){const resolved=theme==='system'?(media.matches?'dark':'light'):theme==='dark-gray'?'dark':theme;document.documentElement.dataset.theme=resolved;document.documentElement.dataset.darkPalette=theme==='dark-gray'?'gray':'original';document.documentElement.style.colorScheme=resolved;document.querySelector('meta[name="theme-color"]')?.setAttribute('content',theme==='dark-gray'?'#1e1e1e':resolved==='dark'?'#111b21':'#17242c');}
  const storage=e=>{if(e.key===key)setTheme(preference());};apply();media.addEventListener('change',apply);window.addEventListener('storage',storage);
  return()=>{media.removeEventListener('change',apply);window.removeEventListener('storage',storage);};
 },[theme]);
 function choose(value){try{localStorage.setItem(key,value);}catch{}setTheme(value);}
 return <label className="appearance-control"><Moon size={16}/><select aria-label="Apparence" value={theme} onChange={e=>choose(e.target.value)}><option value="system">Système</option><option value="light">Clair</option><option value="dark">Sombre</option><option value="dark-gray">Sombre gris</option></select></label>;
}
