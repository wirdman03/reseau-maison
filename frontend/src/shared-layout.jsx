import React,{createContext,useContext,useEffect,useRef,useState} from 'react';
import {readLiveLayout,saveLiveLayout,emptyLiveLayout,validateLiveLayout} from './live-layout.js';
import {fetchSharedLayout,postSharedLayout} from './shared-layout.js';
const Context=createContext(null);
export function SharedLayoutProvider({children,scope='network'}){
  const readCache=()=>{if(scope==='network')return readLiveLayout();try{return validateLiveLayout(JSON.parse(localStorage.getItem('reseau-'+scope+'-layout-v1')),500);}catch{return emptyLiveLayout();}};
  const initial=useRef(readCache()),inflight=useRef(false);
  const [state,setState]=useState(()=>({layout:initial.current,revision:null,ready:false,saving:false,needsMigration:false,error:''})),ref=useRef(state);
  const update=next=>{ref.current=next;setState(next);};
  const adopt=remote=>{
    if(ref.current.revision!==null&&remote.revision<ref.current.revision)return;
    const needsMigration=scope==='network'&&remote.revision===0&&initial.current.nodes.length>0,layout=needsMigration?initial.current:remote.layout;
    update({...ref.current,layout,revision:remote.revision,ready:true,needsMigration,error:''});
    if(!needsMigration)try{if(scope==='network')saveLiveLayout(layout);else localStorage.setItem('reseau-'+scope+'-layout-v1',JSON.stringify(layout));}catch{}
  };
  const reload=async()=>{if(inflight.current||ref.current.saving)return;inflight.current=true;try{adopt(await fetchSharedLayout(scope));}catch{update({...ref.current,error:'Synchronisation indisponible. La dernière disposition reste affichée.'});}finally{inflight.current=false;}};
  const save=async(layout,baseRevision)=>{
    if(ref.current.saving)throw Error('Un enregistrement est déjà en cours.');
    if(!Number.isSafeInteger(baseRevision))throw Error('Attends le chargement de la disposition partagée.');
    update({...ref.current,saving:true,error:''});
    try{const remote=await postSharedLayout(layout,baseRevision,scope);adopt(remote);return remote.layout;}
    catch(e){if(e.current)adopt(e.current);else update({...ref.current,error:e.message||'Enregistrement non confirmé.'});throw e;}
    finally{update({...ref.current,saving:false});}
  };
  const reloadRef=useRef(reload);reloadRef.current=reload;
  useEffect(()=>{void reloadRef.current();const timer=setInterval(()=>{if(!document.hidden)void reloadRef.current();},10000),focus=()=>void reloadRef.current();window.addEventListener('focus',focus);return()=>{clearInterval(timer);window.removeEventListener('focus',focus);};},[]);
  return <Context.Provider value={{...state,reload,save}}>{children}</Context.Provider>;
}
export function useSharedLayout(){const value=useContext(Context);if(!value)throw Error('Shared layout context missing');return value;}

// Registration is independent of visible filters. Optimistic revision handling
// prevents background discovery from overwriting a concurrent manual edit.
export function useLayoutRegistration(layout,enabled){
 const shared=useSharedLayout(),pending=useRef(false),retry=useRef(0);
 useEffect(()=>{
  if(!enabled||!shared.ready||shared.saving||pending.current||Date.now()<retry.current||JSON.stringify(layout)===JSON.stringify(shared.layout))return;
  pending.current=true;void shared.save(layout,shared.revision).catch(()=>{retry.current=Date.now()+30000;}).finally(()=>{pending.current=false;});
 },[layout,enabled,shared.ready,shared.saving,shared.revision,shared.layout]);
}
