"""Verify seven static pages, deterministic mirror, links and optional live release."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib, json, re, socket, ssl, subprocess, sys
import urllib.request, urllib.error
from urllib.parse import urljoin, urlsplit, unquote
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
config = json.loads((root / 'config/pages.json').read_text(encoding='utf-8'))
pages = config['pages']
base = 'https://pro-pokolenie.com/'

class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.tags = []; self.json = []; self.injson = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs); self.tags.append((tag, attrs))
        if tag == 'script' and attrs.get('type') == 'application/ld+json': self.injson = True
    def handle_endtag(self, tag):
        if tag == 'script': self.injson = False
    def handle_data(self, data):
        if self.injson: self.json.append(data)

def hashes(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file()}

source = hashes(root / 'dist')
subprocess.run([sys.executable, str(root / 'scripts/build.py')], check=True)
first = hashes(root / 'docs')
subprocess.run([sys.executable, str(root / 'scripts/build.py')], check=True)
assert first == hashes(root / 'docs') and source == hashes(root / 'dist'), 'Build is not deterministic'
parsed = {}
titles = set()
local_assets = set()
for item in pages:
    filename = item['file']
    html = (root / 'dist' / filename).read_text(encoding='utf-8')
    p = Page(); p.feed(html); parsed[filename] = p
    assert sum(t == 'style' and a.get('id') == 'site-styles' for t, a in p.tags) == 1, filename
    assert not any(t == 'link' and a.get('rel') == 'stylesheet' for t, a in p.tags), filename
    assert sum(t == 'h1' for t, _ in p.tags) == 1, filename
    assert [a['href'] for t, a in p.tags if t == 'link' and a.get('rel') == 'canonical'] == [item['canonical']], filename
    assert [a['content'] for t, a in p.tags if t == 'meta' and a.get('name') == 'description'] == [item['description']], filename
    assert [a['content'] for t, a in p.tags if t == 'meta' and a.get('property') == 'og:url'] == [item['canonical']], filename
    assert [a['content'] for t, a in p.tags if t == 'meta' and a.get('name') == 'robots'] == ['index,follow,max-image-preview:large'], filename
    title = re.search(r'<title>(.*?)</title>', html).group(1)
    assert title == item['title'] and title not in titles, filename
    titles.add(title)
    assert not any(t == 'form' for t, a in p.tags), 'Phone-only site must not simulate leads'
    assert any(t == 'nav' and a.get('id') == 'navigation' for t, a in p.tags), filename
    assert any(t == 'dialog' and a.get('id') == 'info-dialog' for t, a in p.tags), filename
    assert all(a['href'] == 'tel:+79122129889' for t, a in p.tags if t == 'a' and a.get('href', '').startswith('tel:')), filename
    assert any(t == 'script' and a.get('src', '').startswith('analytics.js') for t, a in p.tags), filename
    assert any(t == 'script' and a.get('src') == 'app-20261207-phone.js' for t, a in p.tags), filename
    phone_places = {'header', 'hero', 'aside', 'content', 'contacts', 'bottom'}
    assert all(a.get('data-phone-placement') in phone_places for t, a in p.tags if t == 'a' and a.get('href', '').startswith('tel:')), filename
    assert len(p.json) == 1
    graph = json.loads(p.json[0])['@graph']
    assert len(graph) == (3 if filename == 'index.html' else 4), filename
    assert graph[0]['telephone'] == '+79122129889' and graph[2]['url'] == item['canonical'], filename
    if filename != 'index.html':
        assert graph[3]['@type'] == 'BreadcrumbList' and graph[3]['itemListElement'][1]['item'] == item['canonical'], filename
    ids = [a['id'] for t, a in p.tags if 'id' in a]
    assert len(ids) == len(set(ids)), ('Duplicate ids', filename)
    for tag, attrs in p.tags:
        if 'data-modal' in attrs:
            assert any(a.get('data-panel') == attrs['data-modal'] for _, a in p.tags), filename
        for attr in ['href', 'src']:
            value = attrs.get(attr, '')
            if not value or value.startswith(('http:', 'https:', 'data:', 'tel:', 'mailto:')): continue
            resolved = urlsplit(urljoin(base + filename, value))
            path = unquote(resolved.path).lstrip('/') or 'index.html'
            assert (root / 'dist' / path).is_file(), (filename, value, path)
            if resolved.fragment:
                target = Page(); target.feed((root / 'dist' / path).read_text(encoding='utf-8'))
                assert any(a.get('id') == resolved.fragment for _, a in target.tags), (filename, value)
            local_assets.add(path)
        for attr in ['srcset', 'imagesrcset']:
            for entry in attrs.get(attr, '').split(','):
                if entry.strip():
                    path = entry.strip().split()[0]
                    assert (root / 'dist' / path).is_file(), (filename, path)
                    local_assets.add(path)
    assert not any(x in html for x in ['Отдельный визуальный макет', 'concept.css', 'noindex,nofollow', 'site.js', 'plan.html', '127.0.0.1', '110085300', 'Почтение']), filename
    mirror = (root / 'docs' / filename).read_text(encoding='utf-8')
    assert html.replace('content="index,follow,max-image-preview:large"', 'content="noindex,follow"') == mirror, filename

legacy = {'home','care','life','support','about','services','terms','stay','visit','questions','faq','contacts','careers'}
assert legacy <= {a.get('id') for _, a in parsed['index.html'].tags}
assert (root / 'config/redirects.htaccess').read_bytes() == (root / 'dist/.htaccess').read_bytes()
urls = [n.text for n in ET.parse(root / 'dist/sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
assert urls == [item['canonical'] for item in pages]
for value in re.findall(r'url\(([^)]+)\)', (root / 'dist' / config['stylesheet']).read_text(encoding='utf-8')):
    value = value.strip(' \"\'')
    assert (root / 'dist' / value).is_file(), value
    local_assets.add(value)
print('PASS local: 7 pages, deterministic build, metadata, JSON-LD, links, legacy anchors, panels, sitemap, mirror noindex')

if '--live' in sys.argv:
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args): return None
    opener = urllib.request.build_opener(NoRedirect)
    def get(url):
        try: return opener.open(url, timeout=30)
        except urllib.error.HTTPError as error: return error
    for path in ['index.html','index','index/','INDEX.HTML','//']:
        response = get(base + path)
        assert response.status == 301 and response.headers['Location'] == base, path
    for host in ['www.pro-pokolenie.com','xn----jtbaligpdbbgck.xn--p1ai','www.xn----jtbaligpdbbgck.xn--p1ai']:
        for protocol in ['http','https']:
            response = get(protocol+'://'+host+'/')
            assert response.status == 301 and response.headers['Location'] == base
    for path in ['404.html','google074af20ceaef0a2c.html','yandex_0ba02dbc3b8caf75.html']:
        response = get(base + path)
        assert response.status == 200 and response.headers.get('X-Robots-Tag') == 'noindex', path
    assert get(base + 'missing-release-check-20261207').status == 404
    for path in ['.env','.htaccess','pokolenie-netangels.zip']:
        assert get(base + path).status in [403,404], path
    for path in sorted(local_assets | {item['file'] for item in pages} | {'sitemap.xml','robots.txt','404.html','style.css','app.js','brand.css',config['stylesheet']}):
        response = get(base if path == 'index.html' else base + path)
        assert response.status == 200, path
        assert response.read() == (root / 'dist' / path).read_bytes(), path + ' differs on production'
    for item in pages:
        response = get(item['canonical'] + '?utm_source=qa')
        assert response.status == 200 and response.read() == (root / 'dist' / item['file']).read_bytes(), item['file']
    with ssl.create_default_context().wrap_socket(socket.create_connection(('pro-pokolenie.com',443),timeout=10),server_hostname='pro-pokolenie.com') as connection:
        print('Certificate expires:', connection.getpeercert()['notAfter'])
    print('PASS live: all 7 pages match, assets, GET redirects, 404, protected files, UTM, trusted HTTPS')
