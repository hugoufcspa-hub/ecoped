# Gera o site instalável (na raiz do repositório) a partir de fonte/app.html. Uso: python3 -I fonte/pwa.py  (precisa do Pillow)
import re, base64, hashlib, json, os, urllib.request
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
t = t.replace('</body>', "<script>if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js');</script>\n</body>")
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
# abre do cache (funciona sem internet) e busca a versão nova em segundo plano
open('sw.js', 'w').write("""const C='ecoped-%s',F=%s;
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('ecoped-')&&n!==C).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||!e.request.url.startsWith(self.registration.scope))return;
  e.respondWith(caches.open(C).then(c=>c.match(e.request,{ignoreSearch:true}).then(r=>r||fetch(e.request))))});
""" % (versao, json.dumps(['./'] + arquivos)))
print('ok', versao, 'fontes:', len(fontes))
