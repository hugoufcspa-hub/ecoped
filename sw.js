const C='ecoped-ee7594edcc',F=["./", "index.html", "manifest.webmanifest", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "icon-maskable.png"];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('ecoped-')&&n!==C).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||!e.request.url.startsWith(self.registration.scope))return;
  const guardado=()=>caches.open(C).then(c=>c.match(e.request,{ignoreSearch:true}));
  if(e.request.mode==='navigate'){
    const rede=fetch(e.request.url,{cache:'no-cache'}).then(r=>r.ok?r:Promise.reject());
    const espera=new Promise(ok=>setTimeout(ok,3000)).then(guardado).then(r=>r||rede);
    e.respondWith(Promise.race([rede,espera]).catch(guardado).then(r=>r||Response.error()));return}
  e.respondWith(guardado().then(r=>r||fetch(e.request)))});
