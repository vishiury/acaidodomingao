"""Verificações estáticas do pacote. Rode na raiz do projeto: python3 tests/check_static.py"""
import json,os,re,sys,xml.etree.ElementTree as ET
from html.parser import HTMLParser
B='https://acaidodomingao.vercel.app';fails=[]
def ok(c,m):
    print(('OK   ' if c else 'FALHA'),m)
    if not c:fails.append(m)
class P(HTMLParser):
    def __init__(s):super().__init__();s.txt=[];s.main=[];s.inmain=0;s.skip=0;s.h=[];s.cur=None;s.ld=[];s.inld=False;s.meta={};s.link={};s.lang=None;s.hrefs=[]
    def handle_starttag(s,t,a):
        a=dict(a)
        if t=='html':s.lang=a.get('lang')
        if t=='main':s.inmain=1
        if t=='a' and a.get('href'):s.hrefs.append(a['href'])
        if t in('script','style'):s.skip+=1;s.inld=(t=='script' and a.get('type')=='application/ld+json')
        if t in('h1','h2','h3'):s.cur=[t,'']
        if t=='meta':s.meta[a.get('property') or a.get('name')]=a.get('content')
        if t=='link':s.link[a.get('rel')]=a.get('href')
    def handle_endtag(s,t):
        if t=='main':s.inmain=0
        if t in('script','style'):s.skip-=1;s.inld=False
        if t in('h1','h2','h3') and s.cur:s.h.append(tuple(s.cur));s.cur=None
    def handle_data(s,d):
        if s.inld:s.ld.append(d)
        elif not s.skip:
            s.txt.append(d)
            if s.inmain:s.main.append(d)
            if s.cur:s.cur[1]+=d
def parse(f):
    p=P();p.feed(open(f,encoding='utf-8').read())
    n=lambda l:re.sub(r'\s+',' ',' '.join(l)).strip()
    return p,n(p.txt),n(p.main)
PAGES={'index.html':'/','about/index.html':'/about/','contact/index.html':'/contact/','privacy/index.html':'/privacy/','404.html':None}
def target(u):
    u=u.split('#')[0].split('?')[0]
    if not u.startswith('/'):return True
    if u=='/':return os.path.exists('index.html')
    return os.path.exists(u.lstrip('/')) or os.path.exists(u.strip('/')+'/index.html') if u.endswith('/') else os.path.exists(u.lstrip('/'))
p,txt,_=parse('index.html')
ok(len(txt)>=500,f'index.html: {len(txt)} caracteres de texto sem JavaScript (mín. 500)')
hs=[h[0] for h in p.h];ok(hs.count('h1')==1 and hs[0]=='h1','index.html: um único H1, primeiro título')
lv=[int(h[1]) for h in hs];ok(all(b-a<=1 for a,b in zip(lv,lv[1:])),'index.html: níveis de título sequenciais')
ok(p.meta.get('og:image')==B+'/og.png' and p.meta.get('og:type')=='website','index.html: og:image e og:type')
ld=json.loads(''.join(p.ld));ok(ld['@type']=='FoodEstablishment' and ld.get('telephone') and ld.get('url')==B+'/','index.html: JSON-LD válido com telefone e url')
ok(len(ld['hasMenu']['hasMenuSection'])==4,'index.html: JSON-LD com 4 seções de cardápio')
ok('claude:search' not in open('index.html',encoding='utf-8').read(),'index.html: sem tag exclusiva do Claude')
ok('<noscript>' in open('index.html',encoding='utf-8').read(),'index.html: aviso com WhatsApp para quem está sem JavaScript')
for f,url in PAGES.items():
    p,txt,main=parse(f)
    ok(p.lang=='pt-BR',f+': <html lang>')
    if url:ok(p.link.get('canonical')==B+url,f+': canonical '+B+url)
    ok('icon' in p.link and os.path.exists('favicon.svg'),f+': favicon ligado e existente')
    ok(all(x[1].strip() for x in p.h),f+': nenhum título vazio')
    bad=[u for u in p.hrefs if u.startswith('/') and not target(u)]
    ok(not bad,f+': todos os links internos apontam para arquivos que existem'+(f' (quebrados: {bad})' if bad else ''))
    if f not in('index.html','404.html'):
        ok(len(main)>=500,f'{f}: {len(main)} caracteres no conteúdo principal (mín. 500)')
        ok('/site.css' in open(f,encoding='utf-8').read() and os.path.exists('site.css') and os.path.exists('site.js'),f+': usa site.css/site.js')
        for l in ('/','/about/','/contact/','/privacy/'):ok(l in p.hrefs,f+': link de menu para '+l)
for k in('about','contact','privacy'):ok(len(open(k+'.md',encoding='utf-8').read())>=500,f'{k}.md: Markdown com 500+ caracteres')
ok(len(open('index.md',encoding='utf-8').read())>500,'index.md: não vazio');m=open('404.md',encoding='utf-8').read()
ok(len(m)>=20 and 'sitemap.xml' in m and 'llms.txt' in m,'404.md: mensagem + links para sitemap e llms.txt')
r=ET.parse('sitemap.xml').getroot();ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
us=[u.find(ns+'loc').text for u in r];ok(us==[B+'/',B+'/about/',B+'/contact/',B+'/privacy/'] and all(u.find(ns+'lastmod') is not None for u in r),'sitemap.xml: XML válido, 4 URLs (com barra final) e lastmod')
ok('Sitemap: '+B+'/sitemap.xml' in open('robots.txt').read(),'robots.txt aponta para o sitemap')
l=open('llms.txt',encoding='utf-8').read();ok('## When to use this' in l and l.startswith('# ') and B+'/about/' in l,'llms.txt: título, "When to use this" e links com barra final')
v=json.load(open('vercel.json'));rt=v['routes']
ok(any(x.get('dest')=='/index.md' and x['src']=='/' for x in rt),'vercel.json: "/" com Accept text/markdown -> index.md')
ok(any(x.get('dest')=='/$1.md' and 'about' in x['src'] for x in rt),'vercel.json: /about, /contact, /privacy em Markdown')
ok(rt[0]['headers']['Vary']=='Accept','vercel.json: Vary: Accept em todas as respostas')
ok(any(x.get('status')==404 and x.get('dest')=='/404.md' for x in rt) and any(x.get('status')==404 and x.get('dest')=='/404.html' for x in rt),'vercel.json: 404 em Markdown e em HTML')
ok(not any(str(x.get('dest','')).endswith('/index.html') for x in rt),'vercel.json: as páginas não dependem de regras de rota para abrir')
from PIL import Image
ok(Image.open('og.png').size==(1200,630),'og.png: 1200x630')
print('\n'+('TUDO OK' if not fails else f'{len(fails)} FALHA(S)'));sys.exit(1 if fails else 0)
