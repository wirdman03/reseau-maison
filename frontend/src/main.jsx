import GuidedApplication from './guided-setup.jsx';
import {profile} from './portable-profile.js';
import {ServiceAlarmSummary} from './service-signal.jsx';
import React, {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Home, CircleHelp, Computer, Globe, Layers, LayoutDashboard, Monitor, Network, Radio, RefreshCw, Router, Server, ShieldCheck, Smartphone, Tablet, Tv, Users, Wifi, X} from 'lucide-react';
import './style.css';
import {ConnectionsPage,ServiceHealthPage} from './service-pages.jsx';
import ApplicationSessions from './sessions.jsx';
import NetworkMap from './network-map.jsx';
import LayoutEditor from './layout-editor.jsx';
import HomeAutomationMap from './home-automation-map.jsx';
import InfrastructureMap from './infrastructure-map.jsx';
import DevicePage from './device-page.jsx';
import OverviewPage from './overview-page.jsx';
import {buildDeviceCatalog} from './device-catalog.js';
import {SharedLayoutProvider} from './shared-layout.jsx';
import './network-map.css';
import './map-page.css';
import InstallApp from './install-app.jsx';
import ThemeControl from './theme-control.jsx';
import './pwa-registration.js';
import './theme.css';
import './visual-colors.css';

const allowedViews=['overview','map','automation','infrastructure','devices','connections','users','services','layout'].filter(id=>!profile.pages||profile.pages.includes(id));
const viewFromHash=()=>{const id=({'#infrastructure':'infrastructure','#domotique':'automation','#carte':'map','#disposition':'layout','#appareils':'devices','#connexions':'connections','#services':'services','#sessions':'users'}[location.hash.split('?')[0]]||'overview');return allowedViews.includes(id)?id:allowedViews[0]||'overview';};
const names = {infrastructure:'Infrastructure réseau',layout:'Organiser le plan', automation:'Carte domotique', map:'Carte du réseau', overview:'Vue d’ensemble', devices:'Appareils', connections:'Connexions', services:'État des services', users:'Sessions'};
const sourceNames={network:'Sources réseau',services:'Sondes des services',electricity:'Télémétrie électrique',homeDevices:'Références domotiques'};
const time = new Intl.DateTimeFormat('fr-CH', {timeZone:profile.timezone,hour:'2-digit',minute:'2-digit',second:'2-digit'});
const fullDate = new Intl.DateTimeFormat('fr-CH', {timeZone:profile.timezone,dateStyle:'medium',timeStyle:'medium'});
const validDate = s => s && !Number.isNaN(Date.parse(s));
const clock = s => validDate(s) ? time.format(new Date(s)) : '—';

function DeviceIcon({kind, ...props}) {
  const Icon = ({phone:Smartphone, tablet:Tablet, tv:Tv, server:Server, router:Router, computer:Computer,device:CircleHelp})[kind] || Monitor;
  return <Icon {...props}/>;
}

function Presence({row}) {
  const labels = {online:row.source === 'tailscale' ? 'En ligne Tailscale' : row.source==='wifi'?'Associé au Wi-Fi':'Répond',observed:'Observé',offline:'Hors ligne Tailscale',unconfirmed:'Non confirmé',configured:'Configuré · état non mesuré',playing:'Lecture Plex',paused:'Pause Plex',connected:'Session Plex'};
  return <span className={'presence ' + (row.stale ? 'stale' : row.online ? 'online' : row.state === 'unconfirmed' ? 'uncertain' : 'offline')}><i/>{row.stale ? 'Observation ancienne' : labels[row.state] || 'Non déterminé'}</span>;
}

function Scope({scope}) {
  const Icon = scope === 'home' ? Wifi : scope === 'outside' ? Globe : CircleHelp;
  return <span className={'scope ' + scope}><Icon size={13}/>{scope === 'home' ? 'À la maison' : scope === 'outside' ? 'Distant observé' : 'Lieu non déterminé'}</span>;
}

function Sidebar({view, setView}) {
  return <aside className="sidebar"><a className="brand" aria-label="Réseau maison" href="#" onClick={e=>{e.preventDefault();setView('overview');}}><Network size={25}/><span>Réseau<span className="brand-small">maison</span></span></a><nav aria-label="Navigation principale">{[[Network,'map'],[Home,'automation'],[Router,'infrastructure'],[LayoutDashboard,'overview'],[Computer,'devices'],[Radio,'connections'],[Users,'users'],[Layers,'services']].filter(([,id])=>allowedViews.includes(id)).map(([Icon,id])=><button key={id} className={view === id ? 'selected' : ''} aria-current={view === id ? 'page' : undefined} onClick={()=>setView(id)}><Icon size={18}/><span>{id==='infrastructure'?'Infrastructure':names[id]}</span>{view === id && <i/>}</button>)}</nav><button className="sidebar-config" onClick={()=>window.dispatchEvent(new Event('reseau-open-setup'))}>Connexions et réglages</button><div className="private-note"><ShieldCheck size={18}/><div>Accès propriétaire<small>Lecture seule</small></div></div></aside>;
}

function Details({row, close}) {
  const ref = useRef();
  useEffect(()=>{ref.current?.showModal();},[]);
  return <dialog ref={ref} onCancel={close} onClick={e=>{if(e.target===ref.current)close();}} className="details"><div className="detail-head"><span className="device-icon"><DeviceIcon kind={row.kind} size={24}/></span><button aria-label="Fermer les détails" onClick={close}><X size={21}/></button></div><h2>{row.name}</h2><p className="detail-subtitle">{sourceNames[row.source]}{row.virtual?' · Nœud virtuel':''}</p><Presence row={row}/><dl><dt>Lieu ou trajet</dt><dd><Scope scope={row.scope}/></dd><dt>Chemin observé</dt><dd>{row.path}</dd><dt>Adresses rapportées</dt><dd>{row.ips.length ? row.ips.map(ip=><code key={ip}>{ip}</code>) : 'Non disponibles'}</dd>{row.classificationEvidence&&<><dt>Identification</dt><dd>{row.classificationEvidence}</dd></>}<dt>Observation</dt><dd>{validDate(row.checkedAt) ? fullDate.format(new Date(row.checkedAt)) : 'Non disponible'}</dd>{row.secure !== undefined && <><dt>Transport déclaré par Plex</dt><dd>{row.secure === true ? 'Chiffré' : row.secure === false ? 'Non chiffré déclaré' : 'Non précisé'}</dd></>}</dl><div className="evidence"><ShieldCheck size={17}/><p>{row.evidence}</p></div>{row.observations?.length>0 && <div className="observers"><h3>Points d’observation</h3>{row.observations.map((o,i)=><div key={i}><strong>{o.observer}</strong><span>{o.path}</span></div>)}</div>}<button className="detail-close" onClick={close}>Fermer</button></dialog>;
}

function App() {
  const [view,setView] = useState(viewFromHash);
  const [activityService,setActivityService]=useState(()=>new URLSearchParams(location.hash.split('?')[1]||'').get('service')||'');
  const [data,setData] = useState(null);
  const [error,setError] = useState('');
  const [loading,setLoading] = useState(false);
  const [selected,setSelected] = useState(null);
  const inflight = useRef(false);
  useEffect(()=>{
    const fromHash=()=>{setView(viewFromHash());setActivityService(new URLSearchParams(location.hash.split('?')[1]||'').get('service')||'');};
    window.addEventListener('hashchange',fromHash);
    return()=>window.removeEventListener('hashchange',fromHash);
  },[]);
  useEffect(()=>setSelected(previous=>previous ? (previous.catalogEntry?buildDeviceCatalog(data):[...(data?.devices||[]),...(data?.connections||[])]).find(r=>r.id===previous.id)||{...previous,stale:true} : previous),[data]);
  async function refresh() {
    if(inflight.current)return;
    inflight.current=true;setLoading(true);
    try {
      const response=await fetch('/api/v1/overview',{cache:'no-store',signal:AbortSignal.timeout(9000)});
      if(response.status===401){setData(null);location.assign('/login');return;}
      if(!response.ok)throw Error(response.status===403?'Cet accès est réservé au propriétaire.':'Le tableau ne répond pas. Les anciennes observations ne sont pas actuelles.');
      const value=await response.json();setData(value);setError('');
    } catch(e){setData(previous=>previous?{...previous,feeds:Object.fromEntries(Object.entries(previous.feeds).map(([k,v])=>[k,{...v,status:'stale'}])),devices:previous.devices.map(r=>({...r,stale:true})),connections:previous.connections.map(r=>({...r,stale:true})),services:previous.services.map(r=>({...r,stale:true}))}:previous);setError(e.name==='TimeoutError'?'Le serveur met trop de temps à répondre. Les observations affichées peuvent être anciennes.':e instanceof TypeError || e instanceof SyntaxError ? 'Le tableau n’est pas joignable. Les observations affichées peuvent être anciennes.' : e.message);}
    finally{inflight.current=false;setLoading(false);}
  }
  useEffect(()=>{void refresh();const timer=setInterval(()=>{if(!document.hidden)void refresh();},['overview','map','automation','infrastructure','devices','connections'].includes(view)?10000:30000);const focus=()=>void refresh();window.addEventListener('focus',focus);return()=>{clearInterval(timer);window.removeEventListener('focus',focus);};},[view]);
  useEffect(()=>{if(data && Object.keys(data.feeds || {}).length<(data.expectedFeeds||8)){const t=setTimeout(()=>void refresh(),2000);return()=>clearTimeout(t);}},[data]);
  const navigate=value=>{if(!allowedViews.includes(value))return;setView(value);history.replaceState(null,'',value==='infrastructure'?'#infrastructure':value==='automation'?'#domotique':value==='map'?'#carte':value==='layout'?'#disposition':value==='devices'?'#appareils':value==='connections'?'#connexions':value==='services'?'#services':value==='users'?'#sessions':location.pathname);};
  const selectActivity=id=>{setActivityService(id);setView('connections');history.replaceState(null,'','#connexions?service='+encodeURIComponent(id));};
  const failed=Object.entries(data?.feeds || {}).filter(([k,v])=>!['ok','unknown'].includes(v.status)&&!(k==='routerClients'&&data?.feeds?.wifi?.status!=='ok'));
  const last=Object.values(data?.feeds || {}).map(f=>f.checkedAt).filter(validDate).sort().at(-1);
  return <div className={'app'+(['map','automation','infrastructure'].includes(view)?' is-map-page':'')}><Sidebar view={view} setView={navigate}/><main className={'view-'+view}><header className="page-head"><div><h1>{names[view]}</h1><p>{last ? <>Observations actualisées à <time>{clock(last)}</time></> : 'Première collecte en cours'}<span className="auto">{view==='map'?'Actualisation carte 10 s':['overview','automation','infrastructure','devices','connections'].includes(view)?'Actualisation 10 s':'Actualisation 30 s'}</span></p></div><div className="page-actions"><ThemeControl/><InstallApp/><button className="refresh" aria-label="Actualiser les observations" aria-busy={loading} onClick={refresh} disabled={loading}><RefreshCw className={loading?'spin':''} size={16}/><span>{loading?'Actualisation…':'Actualiser'}</span></button></div></header>{error && <div className="notice error" role="alert"><CircleHelp size={18}/>{error}</div>}{failed.length>0 && <div className="notice" role="status"><CircleHelp size={17}/><span>Source à vérifier : {failed.map(([k])=>(sourceNames[k]||k)).join(', ')}. Les observations conservées sont signalées comme anciennes.</span></div>}<ServiceAlarmSummary data={data}/><div className="content">{view==='overview'&&<OverviewPage data={data} onDetail={setSelected} onNavigate={navigate} onActivity={selectActivity}/>} {view==='infrastructure'&&<SharedLayoutProvider scope="infrastructure"><InfrastructureMap data={data} onDevices={()=>navigate('devices')}/></SharedLayoutProvider>}{view==='automation'&&<SharedLayoutProvider scope="automation"><HomeAutomationMap data={data} onDevices={()=>{navigate('devices');history.replaceState(null,'','#appareils?categorie=domotique');}}/></SharedLayoutProvider>} {view==='map' && <NetworkMap data={data} connectionError={error} refresh={refresh} onOrganize={()=>navigate('layout')} onDevices={()=>navigate('devices')}/>} {view==='layout'&&<LayoutEditor data={data} onClose={()=>navigate('map')}/>} {view==='devices'&&<DevicePage data={data} onDetail={setSelected} onMap={()=>navigate('map')}/>} {view==='connections'&&<ConnectionsPage data={data} serviceId={activityService} onSelect={selectActivity} onSessions={()=>navigate('users')}/>} {view==='services'&&<ServiceHealthPage data={data} onActivity={selectActivity}/>} {view==='users'&&<ApplicationSessions data={data}/>} </div><footer><span><ShieldCheck size={14}/> Lecture seule · Accès propriétaire</span><span>Heure du tableau · Données des collecteurs autorisés</span></footer></main>{selected && <Details row={selected} close={()=>setSelected(null)}/>}</div>;
}

createRoot(document.getElementById('root')).render(<GuidedApplication><SharedLayoutProvider><App/></SharedLayoutProvider></GuidedApplication>);
