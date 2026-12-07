"""Deterministic static build: dist is source, docs is a noindex mirror."""
from pathlib import Path
import json
import re
import shutil

root = Path(__file__).resolve().parents[1]
config = json.loads((root / 'config/pages.json').read_text(encoding='utf-8'))
css = (root / 'dist' / config['stylesheet']).read_text(encoding='utf-8')
block = '<style id="site-styles">' + css + '</style>'
for item in config['pages']:
    page = root / 'dist' / item['file']
    html = page.read_text(encoding='utf-8')
    html = re.sub(r'<link\b(?=[^>]*rel="stylesheet")[^>]*>', '', html)
    if '<style id="site-styles">' in html:
        html = re.sub(r'<style id="site-styles">.*?</style>', lambda _: block, html, flags=re.S)
    else:
        html = html.replace('</head>', block + '</head>')
    page.write_text(html, encoding='utf-8')

for source in (root / 'dist').rglob('*'):
    if source.is_file():
        target = root / 'docs' / source.relative_to(root / 'dist')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
for item in config['pages']:
    page = root / 'docs' / item['file']
    html = page.read_text(encoding='utf-8').replace('content="index,follow,max-image-preview:large"', 'content="noindex,follow"')
    page.write_text(html, encoding='utf-8')
print('CSS synchronized into all 7 pages; dist -> docs copied; mirror pages noindex')
