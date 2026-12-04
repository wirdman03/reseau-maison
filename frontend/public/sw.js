// Network-only for the dashboard and API. Only this generic offline screen and
// its public-design assets enter CacheStorage, never observations or layouts.
const CACHE='reseau-maison-offline-v1';
const OFFLINE=['/offline.html','/offline.css','/icons/app-192.png','/icons/app-512.png','/icons/apple-touch-icon.png'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(OFFLINE)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(names=>Promise.all(names.filter(name=>name.startsWith('reseau-maison-offline-')&&name!==CACHE).map(name=>caches.delete(name)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url);
 if(event.request.method!=='GET'||url.origin!==self.location.origin)return;
 if(OFFLINE.includes(url.pathname)&&!url.search){event.respondWith(caches.open(CACHE).then(async cache=>(await cache.match(url.pathname))||fetch(event.request,{cache:'no-store'})));return;}
 if(event.request.mode==='navigate')event.respondWith(fetch(event.request,{cache:'no-store'}).catch(()=>caches.open(CACHE).then(cache=>cache.match('/offline.html'))));
});
