"""Deterministic copy build. dist is source; docs is GitHub Pages mirror."""
from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[1]
for source in (root/'dist').rglob('*'):
    if source.is_file():
        target=root/'docs'/source.relative_to(root/'dist')
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,target)
print('dist -> docs: copied without injecting markup')
# Legacy GitHub Pages copy must not compete with the production domain.
page=root/'docs/index.html'
html=page.read_text(encoding='utf-8').replace('content="index,follow,max-image-preview:large"','content="noindex,follow"')
page.write_text(html,encoding='utf-8')
