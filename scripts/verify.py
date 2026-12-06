from pathlib import Path
from html.parser import HTMLParser
import json, hashlib, subprocess, sys, urllib.request, urllib.error, ssl, socket
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self):super().__init__();self.tags=[];self.json=[];self.injson=False
    def handle_starttag(self,t,a):
        a=dict(a);self.tags.append((t,a))
        if t=='script' and a.get('type')=='application/ld+json':self.injson=True
    def handle_endtag(self,t):
        if t=='script':self.injson=False
    def handle_data(self,d):
        if self.injson:self.json.append(d)
def hashes(folder):return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file()}
source=hashes(root/'dist')
subprocess.run([sys.executable,str(root/'scripts/build.py')],check=True)
first=hashes(root/'docs');subprocess.run([sys.executable,str(root/'scripts/build.py')],check=True)
assert first==hashes(root/'docs') and source==hashes(root/'dist'),'Build is not deterministic'
html=(root/'dist/index.html').read_text(encoding='utf-8');p=Page();p.feed(html)
assert sum(t=='style' and a.get('id')=='site-styles' for t,a in p.tags)==1
assert not any(t=='link' and a.get('rel')=='stylesheet' for t,a in p.tags)
assert sum(t=='h1' for t,a in p.tags)==1
assert [a['href'] for t,a in p.tags if t=='link' and a.get('rel')=='canonical']==['https://pro-pokolenie.com/']
assert not any(t=='form' for t,a in p.tags), 'The phone-only site must not pretend to submit leads'
assert not any(a.get('id')=='stay-form' for t,a in p.tags), 'The approved design removes the simulated picker'
assert any(t=='nav' and a.get('id')=='navigation' for t,a in p.tags)
assert any(t=='dialog' and a.get('id')=='info-dialog' for t,a in p.tags)
assert 'Отдельный визуальный макет' not in html and 'concept.css' not in html
assert all(a.get('href')=='tel:+79122129889' for t,a in p.tags if t=='a' and a.get('href','').startswith('tel:'))
assert any(t=='script' and a.get('src','').startswith('analytics.js') for t,a in p.tags)
assert len(p.json)==1 and len(json.loads(p.json[0])['@graph'])==3
ids={a['id'] for t,a in p.tags if 'id' in a}
for t,a in p.tags:
    if t=='a' and a.get('href','').startswith('#'):assert a['href'][1:] in ids
    if 'data-modal' in a:assert any(b.get('data-panel')==a['data-modal'] for _,b in p.tags)
assert '110085300' not in html and 'Почтение' not in html
assert 'noindex,follow' in (root/'docs/index.html').read_text(encoding='utf-8')
assert (root/'config/redirects.htaccess').read_bytes()==(root/'dist/.htaccess').read_bytes()
urls=[n.text for n in ET.parse(root/'dist/sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
assert urls==['https://pro-pokolenie.com/']
print('PASS local: deterministic build, metadata, JSON-LD, anchors, panels, sitemap, preview noindex')
if '--live' in sys.argv:
    class NR(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a):return None
    op=urllib.request.build_opener(NR)
    def get(u):
        try:return op.open(u,timeout=20)
        except urllib.error.HTTPError as e:return e
    base='https://pro-pokolenie.com/'
    for path in ['index.html','index','index/','INDEX.HTML','//']:
        r=get(base+path);assert r.status==301 and r.headers['Location']==base
    for host in ['www.pro-pokolenie.com','xn----jtbaligpdbbgck.xn--p1ai','www.xn----jtbaligpdbbgck.xn--p1ai']:
        for protocol in ['http','https']:
            r=get(protocol+'://'+host+'/');assert r.status==301 and r.headers['Location']==base
    for path in ['404.html','google074af20ceaef0a2c.html','yandex_0ba02dbc3b8caf75.html']:
        r=get(base+path);assert r.status==200 and r.headers.get('X-Robots-Tag')=='noindex'
    assert get(base+'missing-seo-check-20261201').status==404
    for path in ['.env','.htaccess','pokolenie-netangels.zip']:
        assert get(base+path).status in [403,404]
    for path in ['index.html','style.css','app.js','brand.css','robots.txt','sitemap.xml','404.html']:
        url=base if path=='index.html' else base+path
        r=get(url);assert r.status==200
        assert r.read()==(root/'dist'/path).read_bytes(),path+' differs on production'
    for t,a in p.tags:
        for key in ['src','href']:
            value=a.get(key,'')
            if value and not value.startswith(('#','http','data:','tel:','mailto:')):
                assert get(base+value).status==200,value
    r=get(base+'?utm_source=qa');assert r.status==200 and r.read()==(root/'dist/index.html').read_bytes()
    s=ssl.create_default_context().wrap_socket(socket.create_connection(('pro-pokolenie.com',443),timeout=10),server_hostname='pro-pokolenie.com')
    print('Certificate expires:',s.getpeercert()['notAfter']);s.close()
    print('PASS live: file equality, GET redirects, 404, protected files, resources, UTM, trusted HTTPS')
