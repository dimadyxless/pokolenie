"""One-time migration from the backed-up static site. Runtime stays plain HTML/CSS/JS."""
from pathlib import Path
import json, re
from bs4 import BeautifulSoup
from PIL import Image

root = Path(__file__).resolve().parents[1]
dist = root / 'dist'
backup = root.parent / 'backups/seo-geo-2026-12-01/dist'
soup = BeautifulSoup((backup/'index.html').read_text(encoding='utf-8'), 'html.parser')
base = 'https://pro-pokolenie.com/'
title = 'Пансионат «Поколение»: проживание и уход за пожилыми'
description = 'Новый пансионат «Поколение» с опытной командой. Проживание и повседневный уход за пожилыми людьми. Медицинские услуги не оказываются.'
soup.title.string = title
soup.find('meta', attrs={'name':'description'})['content'] = description
def tag(element, **attrs):
    t=soup.new_tag(element, attrs=attrs); soup.head.append(t); return t
tag('link', rel='canonical', href=base)
tag('meta', name='robots', content='index,follow,max-image-preview:large')
for p,c in {'og:type':'website','og:locale':'ru_RU','og:site_name':'Поколение','og:title':title,'og:description':description,'og:url':base,'og:image':base+'assets/hero-ru-1200.webp','og:image:width':'1200','og:image:height':'800','og:image:alt':'Иллюстрация: пожилая пара танцует вместе'}.items():
    tag('meta', property=p, content=c)
tag('meta', name='twitter:card', content='summary_large_image')
data={'@context':'https://schema.org','@graph':[
 {'@type':'Organization','@id':base+'#organization','name':'Поколение','url':base,'logo':{'@type':'ImageObject','url':base+'assets/logo-album-transparent.png'},'description':'Пансионат с проживанием и повседневным уходом за пожилыми людьми. Медицинские услуги не оказываются.'},
 {'@type':'WebSite','@id':base+'#website','url':base,'name':'Поколение','inLanguage':'ru','publisher':{'@id':base+'#organization'}},
 {'@type':'WebPage','@id':base+'#webpage','url':base,'name':title,'description':description,'inLanguage':'ru','isPartOf':{'@id':base+'#website'},'about':{'@id':base+'#organization'}}]}
t=tag('script', type='application/ld+json');t.string=json.dumps(data,ensure_ascii=False,separators=(',',':'))
soup.find('h1').clear()
soup.find('h1').append('Пансионат');soup.find('h1').append(soup.new_tag('br'));soup.find('h1').append('«Поколение».')
# Keep artwork and crop unchanged; generate smaller modern-format delivery copies.
for stem in ['hero','care','support','life']:
    im=Image.open(backup/f'assets/{stem}-ru.png').convert('RGB')
    for width in [640,1200]:
        resized=im.resize((width,round(im.height*width/im.width)),Image.Resampling.LANCZOS)
        resized.save(dist/f'assets/{stem}-ru-{width}.webp',quality=86,method=6)
    el=soup.find('img',src=f'assets/{stem}-ru.png')
    el['src']=f'assets/{stem}-ru-1200.webp'
    el['srcset']=f'assets/{stem}-ru-640.webp 640w, assets/{stem}-ru-1200.webp 1200w'
    el['sizes']='(max-width: 700px) 100vw, 56vw' if stem=='hero' else '(max-width: 700px) 100vw, 440px'
    el['width']=str(im.width);el['height']=str(im.height);el['decoding']='async'
    el['alt']={'hero':'Иллюстрация: пожилая пара танцует вместе','care':'Иллюстрация: женщина беседует с пожилой женщиной за чаем','support':'Иллюстрация: помощь пожилой женщине при ходьбе','life':'Иллюстрация: пожилая пара отдыхает у окна'}[stem]
    if stem=='hero':el['fetchpriority']='high';el['loading']='eager'
    else:el['loading']='lazy'
soup.select_one('.footer-bottom').find_all('span')[-1].string='Изображения сгенерированы и не показывают реальных постояльцев, сотрудников или помещения.'
for p in soup.select('#faq details p'):
    if p.get_text().startswith('Она зависит'):
        p.string='Стоимость и состав тарифа пока не опубликованы. До заселения важно согласовать цену, включённый уход и возможные дополнительные расходы.'
# Put modal copy in server-delivered HTML instead of JS string literals.
app=(backup/'app.js').read_text(encoding='utf-8')
entries=re.findall(r"^(\w+):\['([^']*)','(.*?)'\]",app,re.M)
body=soup.select_one('#dialog-body')
for key,heading,html in entries:
    section=soup.new_tag('section',attrs={'data-panel':key,'data-title':heading,'hidden':''})
    if key=='care':
        html='<p>Пансионат предоставляет проживание и повседневный уход за пожилыми людьми. Конкретный объём помощи и возможность заселения необходимо согласовать до заключения договора.</p><p>Медицинские услуги, лечение, диагностика и медицинская реабилитация не оказываются.</p>'
    if key=='privacy':
        html='<p>На сайте пока нет отправки заявок и полей для контактных данных. Выбор в блоке подбора проживания обрабатывается только в браузере и не отправляется на сервер.</p><p>Перед подключением заявок будут опубликованы сведения об операторе и политика обработки персональных данных. Эта справка не заменяет такую политику.</p>'
    section.append(BeautifulSoup(html,'html.parser'));body.append(section)
soup.select_one('#info-dialog')['aria-labelledby']='dialog-title'
soup.select_one('#year').string='2026'
nos=soup.new_tag('noscript');nos.string='Интерактивное меню и окна требуют JavaScript. Основные сведения о проживании и уходе доступны в разделах этой страницы.'
soup.footer.append(nos)
soup.select_one('script[src="app.js"]')['src']='app.js?v=20261201-seo'
soup.select_one('link[href^="style.css"]')['href']='style.css?v=20261201-seo'
(dist/'index.html').write_text(str(soup),encoding='utf-8')
css=(backup/'style.css').read_text(encoding='utf-8').replace("url('assets/care-ru.png')","url('assets/care-ru-1200.webp')")
css+='\n[hidden]{display:none!important}dialog{max-height:calc(100dvh - 32px);overflow-y:auto} .footer-bottom span:last-child{max-width:440px}\n'
(dist/'style.css').write_text(css,encoding='utf-8')
(dist/'robots.txt').write_text('User-agent: *\nAllow: /\n\n# Search access is enabled. Training policy is unchanged (allowed).\nSitemap: '+base+'sitemap.xml\n',encoding='utf-8')
(dist/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'+base+'</loc><lastmod>2026-12-01</lastmod></url></urlset>\n',encoding='utf-8')
