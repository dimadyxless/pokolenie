"""Deterministic copy build. dist is source; docs is GitHub Pages mirror."""
from pathlib import Path
import shutil
import re
root=Path(__file__).resolve().parents[1]
# This small static page embeds its CSS to avoid render-blocking round trips.
# CSS files remain the editable source; replace one generated block each build.
page=root/'dist/index.html'
html=page.read_text(encoding='utf-8')
css='\n'.join((root/'dist'/name).read_text(encoding='utf-8') for name in ['style.css','brand.css'])
block='<style id="site-styles">'+css+'</style>'
if '<style id="site-styles">' in html:
    html=re.sub(r'<style id="site-styles">.*?</style>',lambda _:block,html,flags=re.S)
else:
    html=re.sub(r'<link\b(?=[^>]*href="(?:style|brand)\.css[^\"]*")[^>]*>', '', html)
    html=html.replace('</head>',block+'</head>')
page.write_text(html,encoding='utf-8')
for source in (root/'dist').rglob('*'):
    if source.is_file():
        target=root/'docs'/source.relative_to(root/'dist')
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,target)
print('CSS synchronized into one style block; dist -> docs copied')
# Legacy GitHub Pages copy must not compete with the production domain.
page=root/'docs/index.html'
html=page.read_text(encoding='utf-8').replace('content="index,follow,max-image-preview:large"','content="noindex,follow"')
page.write_text(html,encoding='utf-8')
