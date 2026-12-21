const V='matzav-hayam-v3';
const SHELL=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))));self.clients.claim()});
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);if(e.request.method!=='GET')return;
  // forecasts: network first, last good answer when offline
  if(u.hostname.endsWith('open-meteo.com')||u.pathname.endsWith('buoy.json')){e.respondWith(fetch(e.request).then(r=>{const c=r.clone();caches.open(V+'-data').then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request)));return}
  // app files, libraries, fonts, map tiles: cache first
  if(u.origin===location.origin||/cdnjs|fonts\.g|arcgisonline/.test(u.hostname)){e.respondWith(caches.match(e.request).then(h=>h||fetch(e.request).then(r=>{if(r.ok||r.type==='opaque'){const c=r.clone();caches.open(u.origin===location.origin?V:V+'-lib').then(x=>x.put(e.request,c))}return r})))}
});
