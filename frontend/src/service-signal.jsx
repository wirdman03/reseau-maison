import React,{useEffect,useState} from 'react';
import {serviceFailures} from './service-health.js';
import './service-signal.css';
export function ServiceSignal({health}){
 if(!health||health.state==='up')return null;
 return <small className={'service-signal is-'+health.state} title={health.state==='down'?'Le dernier contrôle n’a pas reçu de réponse attendue. Le voyant s’éteint au prochain contrôle réussi.':'Le tableau ne dispose pas d’un contrôle actuel ; cela ne confirme pas une panne.'}><i aria-hidden="true"/>{health.label}</small>;
}
export function ServiceAlarmSummary({data}){
 const [now,setNow]=useState(Date.now);useEffect(()=>{const t=setInterval(()=>setNow(Date.now()),5000);return()=>clearInterval(t);},[]);
 const failed=serviceFailures(data,now);if(!failed.length)return null;
 return <aside className="service-alarm-summary" role="status"><i className="service-alarm-led" aria-hidden="true"/><span><strong>{failed.length>1?'Services sans réponse':'Service sans réponse'} : {failed.map(s=>s.name).join(', ')}</strong><small>Dernier contrôle sans réponse attendue · vérification automatique toutes les 30 s</small></span><a href="#services">Voir l’état des services</a></aside>;
}
