from pathlib import Path
import urllib.request,urllib.error,urllib.parse,json,hashlib,ssl,socket,concurrent.futures,xml.etree.ElementTree as ET,re
from bs4 import BeautifulSoup
out=Path(__file__).resolve().parent;base='https://pro-pokolenie.com/'
class NR(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a):return None
op=urllib.request.build_opener(NR)
def get(url,ua='Acceptance audit',gzip=False):
 try:
  req=urllib.request.Request(url,headers={'User-Agent':ua,**({'Accept-Encoding':'gzip'} if gzip else {})})
  try:r=op.open(req,timeout=20)
  except urllib.error.HTTPError as e:r=e
  body=r.read();return {'url':url,'ua':ua,'status':r.status,'headers':dict(r.headers),'sha256':hashlib.sha256(body).hexdigest(),'bytes':len(body)},body
 except Exception as e:return {'url':url,'error':str(e)},b''
paths=['','robots.txt','sitemap.xml','404.html','missing-acceptance-20261201','index','index/','index.html','INDEX.HTML','?utm_source=acceptance','?foo=bar','//','assets/','.env','.htaccess','pokolenie-netangels.zip','google074af20ceaef0a2c.html','yandex_0ba02dbc3b8caf75.html']
urls=[base+p for p in paths]+['https://dimadyxless.github.io/pokolenie/']
for h in ['pro-pokolenie.com','www.pro-pokolenie.com','xn----jtbaligpdbbgck.xn--p1ai','www.xn----jtbaligpdbbgck.xn--p1ai','pro-pokolenie.ru','www.pro-pokolenie.ru']:
 for proto in ['http','https']:
  urls.append(proto+'://'+h+'/')
results=list(concurrent.futures.ThreadPoolExecutor(8).map(get,urls));rows=[x[0] for x in results]
html=results[0][1].decode();(out/'live-index.html').write_text(html,encoding='utf-8'); soup=BeautifulSoup(html,'html.parser')
for path in ['robots.txt','sitemap.xml']:(out/path).write_bytes(results[paths.index(path)][1])
resources=set()
for tag in soup.select('[src],link[href]'):
 u=tag.get('src') or tag.get('href');
 if u and not u.startswith('data:'):resources.add(urllib.parse.urljoin(base,u))
for tag in soup.select('[srcset]'):
 for src in tag['srcset'].split(','):resources.add(urllib.parse.urljoin(base,src.strip().split()[0]))
resources.add(soup.select_one('meta[property="og:image"]')['content'])
rr=list(concurrent.futures.ThreadPoolExecutor(8).map(get,sorted(resources)));rows += [x[0] for x in rr]
for ua in ['Googlebot','Googlebot Smartphone','YandexBot','OAI-SearchBot','ChatGPT-User','GPTBot','bingbot']:
 rows.append(get(base,ua)[0])
rows.append(get(base,gzip=True)[0])
ids={x['id'] for x in soup.select('[id]')}
a={'title':[x.get_text() for x in soup.select('title')],'description':[x['content'] for x in soup.select('meta[name=description]')],'h1':[x.get_text(' ',strip=True) for x in soup.select('h1')],'canonical':[x['href'] for x in soup.select('link[rel=canonical]')],'robots':[x['content'] for x in soup.select('meta[name=robots]')],'lang':soup.html.get('lang'),'jsonld':[json.loads(x.string) for x in soup.select('script[type="application/ld+json"]')],'links':[x.get('href') for x in soup.select('a[href]')],'bad_anchors':[x['href'] for x in soup.select('a[href^="#"]') if x['href'][1:] not in ids],'forms':[str(x) for x in soup.select('form')],'old_brand_matches':re.findall(r'Почтени\w*|pochtenie[^\s"<>]*|pro-pokolenie\.ru|110085300|(?:tel:|mailto:)[^"<>]*',html,re.I),'snippet_limits':bool(soup.select('[data-nosnippet]')),'images':[{'src':x.get('src'),'alt':x.get('alt'),'width':x.get('width'),'height':x.get('height'),'loading':x.get('loading'),'fetchpriority':x.get('fetchpriority')} for x in soup.select('img')]}
(out/'http.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8');(out/'html-analysis.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf-8')
print('Saved HTTP and HTML evidence:', len(rows), 'requests')
