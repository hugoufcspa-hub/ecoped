# Gera o site instalável (na raiz do repositório) a partir de fonte/app.html. Uso: python3 -I fonte/pwa.py  (precisa do Pillow)
import re, base64, datetime, hashlib, json, os, urllib.request
from PIL import Image, ImageFilter
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
t = open('fonte/app.html', encoding='utf-8').read()

# fontes embutidas, para funcionar sem internet
link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com[^"]+)">\n?', t)
def baixa(u):
    q = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'})
    return urllib.request.urlopen(q, timeout=60).read()
css = baixa(link.group(1)).decode()
blocos = [b for nome, b in re.findall(r'/\* (\S+) \*/\s*(@font-face \{.*?\})', css, re.S) if nome == 'latin']
assert blocos
fontes = {}
def embute(m):
    u = m.group(1)
    fontes.setdefault(u, 'data:font/woff2;base64,' + base64.b64encode(baixa(u)).decode())
    return f'url({fontes[u]})'
css = ''.join(re.sub(r'url\((https://[^)]+)\)', embute, b) for b in blocos)
t = t.replace(link.group(0), f'<style>{css}</style>\n')

t = re.sub(r'<meta name="claude:search"[^>]*>\n?', '', t)
t = re.sub(r'<script type="module">.*?</script>\n?', '', t, flags=re.S)
cabeca = '''<title>EcoPed</title>
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" href="icon-192.png">
<meta name="theme-color" content="#0c7f7b">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="EcoPed">
<meta name="robots" content="noindex">'''
t, n = re.subn(r'<title>.*?</title>', lambda m: cabeca, t, count=1)
assert n == 1
# versão nova: recarrega sozinho, mas só se nada estiver preenchido
t = t.replace('</body>', """<script>
if('serviceWorker' in navigator){
  const s=navigator.serviceWorker,tinha=!!s.controller;
  s.register('sw.js').then(r=>document.addEventListener('visibilitychange',()=>{if(!document.hidden)r.update().catch(()=>{})}));
  s.addEventListener('controllerchange',()=>{if(tinha&&![...document.querySelectorAll('input,select')].some(e=>e.value))location.reload()});
}
</script>
</body>""")
hoje = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime('%d/%m/%Y')
rodape = 'Os dados digitados não são enviados a nenhum servidor pela página.'
assert t.count(rodape) == 1
t = t.replace(rodape, rodape + ' Versão de ' + hoje + '.')
# quadro de instalação: só no site, some quando o app já está instalado
quadro = """<div class="card" id="instalar" hidden>
<h2>Instalar no celular</h2>
<button type="button" id="b-instalar">Clique aqui para instalar</button>
<ol id="passos" hidden></ol>
<p class="mut" id="nota" hidden></p>
</div>
"""
estilo = """<style>
#instalar{border:2px solid var(--ac)}#instalar[hidden]{display:none}
#b-instalar{display:block;width:100%;min-height:54px;margin-top:10px;border:0;border-radius:14px;background:linear-gradient(135deg,#0c7f7b,#3652c9);color:#fff;font:800 1.1rem var(--titulo);cursor:pointer}
#passos{margin:14px 0 0;padding-left:22px}#passos li{margin-top:8px}#passos svg{width:20px;height:20px;vertical-align:-4px}
</style>
"""
roteiro = """<script>
(()=>{
  const q=document.getElementById('instalar'),b=document.getElementById('b-instalar'),p=document.getElementById('passos'),n=document.getElementById('nota');
  if(matchMedia('(display-mode: standalone)').matches||navigator.standalone)return;
  q.hidden=false;
  const ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||(/Mac/.test(navigator.userAgent)&&navigator.maxTouchPoints>1);
  const and=/Android/.test(navigator.userAgent);
  const seta='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-label="quadrado com seta para cima"><path d="M12 3v12M8 7l4-4 4 4M7 11H5v10h14V11h-2"/></svg>';
  const mostra=(itens,obs)=>{p.innerHTML=itens.map(i=>'<li>'+i+'</li>').join('');p.hidden=false;n.textContent=obs;n.hidden=false};
  b.addEventListener('click',async()=>{
    const pedido=window.pedidoInstalar;
    if(pedido){window.pedidoInstalar=null;pedido.prompt();await pedido.userChoice;return}
    if(ios)mostra(['Toque em <strong>Compartilhar</strong> '+seta+' (na barra do navegador; às vezes dentro do menu <strong>⋯</strong>).','Role e toque em <strong>Adicionar à Tela de Início</strong>.','Toque em <strong>Adicionar</strong>. Pronto, o ícone aparece na tela.'],'A Apple não deixa um botão instalar sozinho. Se a opção não aparecer, abra este link no Safari.');
    else if(and)mostra(['Toque no menu <strong>⋮</strong> do navegador.','Toque em <strong>Instalar app</strong> ou <strong>Adicionar à tela inicial</strong>.','Confirme. O ícone aparece na tela.'],'Se a opção não aparecer, abra este link no Chrome.');
    else mostra(['Abra este mesmo link no seu celular.','Toque em <strong>Clique aqui para instalar</strong>.'],location.href);
  });
  addEventListener('appinstalled',()=>{b.hidden=true;p.hidden=true;n.textContent='Instalado. Abra pelo ícone EcoPed na tela do celular.';n.hidden=false});
})();
</script>
"""
antes = "<script>addEventListener('beforeinstallprompt',e=>{e.preventDefault();window.pedidoInstalar=e});</script>\n"
assert t.count('</header>') == 1 and t.count('</head>') == 1
t = t.replace('</head>', estilo + antes + '</head>').replace('</header>', '</header>\n' + quadro).replace('</body>', roteiro + '</body>')
open('index.html', 'w', encoding='utf-8').write(t)

# ícones: fundo com a própria logo desfocada, para não sobrar canto transparente
logo = Image.open('fonte/logo.png').convert('RGBA')
fundo = logo.resize((1400, 1400)).crop((188, 188, 1212, 1212)).filter(ImageFilter.GaussianBlur(40)).convert('RGB').convert('RGBA')
def icone(nome, lado, escala):
    im = fundo.copy()
    s = round(1024 * escala)
    im.alpha_composite(logo.resize((s, s), Image.LANCZOS), ((1024 - s) // 2,) * 2) if s <= 1024 else im.alpha_composite(logo.resize((s, s), Image.LANCZOS).crop(((s - 1024) // 2,) * 2 + ((s + 1024) // 2,) * 2))
    im.convert('RGB').resize((lado, lado), Image.LANCZOS).save(nome)
icone('apple-touch-icon.png', 180, 1.04)
icone('icon-192.png', 192, 1.04)
icone('icon-512.png', 512, 1.04)
icone('icon-maskable.png', 512, 0.82)

json.dump({'name': 'EcoPed', 'short_name': 'EcoPed', 'description': 'Ecografia pediátrica: valores de referência', 'lang': 'pt-BR',
    'start_url': './', 'scope': './', 'display': 'standalone', 'background_color': '#eef5f8', 'theme_color': '#0c7f7b',
    'icons': [{'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png'}, {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
              {'src': 'icon-maskable.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}]},
    open('manifest.webmanifest', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

arquivos = ['index.html', 'manifest.webmanifest', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'icon-maskable.png']
versao = hashlib.sha256(b''.join(open(a, 'rb').read() for a in arquivos)).hexdigest()[:10]
# a página vem da internet (versão mais nova); sem internet, ou se demorar 3 s, vem do cache
open('sw.js', 'w').write("""const C='ecoped-%s',F=%s;
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('ecoped-')&&n!==C).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||!e.request.url.startsWith(self.registration.scope))return;
  const guardado=()=>caches.open(C).then(c=>c.match(e.request,{ignoreSearch:true}));
  if(e.request.mode==='navigate'){
    const rede=fetch(e.request.url,{cache:'no-cache'}).then(r=>r.ok?r:Promise.reject());
    const espera=new Promise(ok=>setTimeout(ok,3000)).then(guardado).then(r=>r||rede);
    e.respondWith(Promise.race([rede,espera]).catch(guardado).then(r=>r||Response.error()));return}
  e.respondWith(guardado().then(r=>r||fetch(e.request)))});
""" % (versao, json.dumps(['./'] + arquivos)))
print('ok', versao, 'fontes:', len(fontes))
