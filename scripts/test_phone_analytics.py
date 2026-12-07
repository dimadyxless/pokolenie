"""Exercise real page handlers with local-only routes and a stubbed Metrika."""
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGES = json.loads((ROOT / 'config/pages.json').read_text(encoding='utf-8'))['pages']
EXPECTED = Counter(header=7, hero=1, aside=2, content=4, contacts=2, bottom=12)
PAGE_PLACES = {
    'index.html': ['header', 'hero', 'bottom', 'bottom'],
    'about.html': ['header', 'bottom', 'bottom'],
    'care.html': ['header', 'aside', 'content', 'bottom', 'bottom'],
    'terms.html': ['header', 'content', 'bottom', 'bottom'],
    'start.html': ['header', 'content', 'bottom', 'bottom'],
    'questions.html': ['header', 'aside', 'content', 'bottom', 'bottom'],
    'contacts.html': ['header', 'contacts', 'contacts'],
}


def local_route(route):
    url = urlsplit(route.request.url)
    # Nothing reaches production, Metrika or any external service.
    if url.hostname not in {'pro-pokolenie.com', 'preview.test'}:
        route.abort()
        return
    name = unquote(url.path).lstrip('/') or 'index.html'
    if name == 'analytics.js':
        route.fulfill(status=200, content_type='application/javascript', body='')
        return
    path = (ROOT / 'dist' / name).resolve()
    if not path.is_relative_to((ROOT / 'dist').resolve()) or not path.is_file():
        route.fulfill(status=404, body='')
        return
    types = {'.html': 'text/html; charset=utf-8', '.js': 'application/javascript',
             '.woff2': 'font/woff2', '.webp': 'image/webp', '.avif': 'image/avif'}
    route.fulfill(status=200, content_type=types.get(path.suffix, 'application/octet-stream'), body=path.read_bytes())


STUB = """
window.phoneCalls = [];
window.ym = (...args) => window.phoneCalls.push(args);
// Suppress the external telephone handler in this test, after app listeners run.
window.addEventListener('click', event => {
  if (event.target instanceof Element && event.target.closest('a[href^="tel:"]')) {
    window.phoneDefaultPrevented = event.defaultPrevented;
    event.preventDefault();
  }
});
"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', headless=True)
    tested = 0
    for viewport in [{'width': 1440, 'height': 1000}, {'width': 390, 'height': 844}]:
        context = browser.new_context(viewport=viewport, service_workers='block')
        context.route('**/*', local_route)
        context.add_init_script(STUB)
        errors = []
        page = context.new_page()
        page.on('pageerror', lambda error: errors.append(str(error)))
        observed = Counter()
        for item in PAGES:
            page.goto('https://pro-pokolenie.com/' + ('' if item['file'] == 'index.html' else item['file']))
            page.wait_for_function("document.querySelector('#year').textContent === String(new Date().getFullYear())")
            links = page.locator('a[href^="tel:"]')
            assert links.count() == len(PAGE_PLACES[item['file']])
            for index in range(links.count()):
                link = links.nth(index)
                placement = link.get_attribute('data-phone-placement')
                assert placement == PAGE_PLACES[item['file']][index], (item['file'], index, placement)
                observed[placement] += 1
                assert link.get_attribute('href') == 'tel:+79122129889'
                for nested in [False, True]:
                    page.evaluate('window.phoneCalls = []; window.phoneDefaultPrevented = null')
                    link.evaluate("""(link, nested) => {
                      const target = nested ? link.appendChild(document.createElement('span')) : link;
                      target.dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true}));
                      if (nested) target.remove();
                    }""", nested)
                    assert page.evaluate('window.phoneCalls') == [
                        [114810770, 'reachGoal', 'phone_click'],
                        [114810770, 'reachGoal', 'phone_' + placement]], (item['file'], index, nested)
                    assert page.evaluate('window.phoneDefaultPrevented') is False
                    tested += 1
            # Unrelated navigation click does not count as a phone click.
            page.evaluate("""() => {
              window.phoneCalls = [];
              const a = document.createElement('a'); a.href = '#'; document.body.append(a);
              a.dispatchEvent(new MouseEvent('click', {bubbles:true,cancelable:true})); a.remove();
            }""")
            assert page.evaluate('window.phoneCalls') == []
        assert observed == EXPECTED, observed
        # Native keyboard activation reaches the same single handler.
        page.goto('https://pro-pokolenie.com/')
        page.locator('.header-call').focus()
        page.keyboard.press('Enter')
        assert page.evaluate('window.phoneCalls') == [[114810770, 'reachGoal', 'phone_click'], [114810770, 'reachGoal', 'phone_header']]
        # Missing or throwing analytics must not block tel: or raise page errors.
        for replacement in ['delete window.ym', "window.ym = () => { throw new Error('test analytics unavailable'); }"]:
            page.evaluate('() => {' + replacement + '}')
            page.locator('.header-call').evaluate("el => el.dispatchEvent(new MouseEvent('click', {bubbles:true,cancelable:true}))")
            assert page.evaluate('window.phoneDefaultPrevented') is False
        # Unknown placement keeps only the universal goal.
        page.evaluate("window.ym=(...args)=>window.phoneCalls.push(args);window.phoneCalls=[]")
        page.locator('.header-call').evaluate("el => {el.dataset.phonePlacement='unknown';el.click()}")
        assert page.evaluate('window.phoneCalls') == [[114810770, 'reachGoal', 'phone_click']]
        # Preview hostname sends neither goal.
        page.goto('https://preview.test/')
        page.locator('.header-call').evaluate('el => el.click()')
        assert page.evaluate('window.phoneCalls') == []
        assert not errors, errors
        context.close()
    context = browser.new_context(java_script_enabled=False, service_workers='block')
    context.route('**/*', local_route)
    page = context.new_page()
    page.goto('https://pro-pokolenie.com/')
    assert page.locator('.header-call').get_attribute('href') == 'tel:+79122129889'
    context.close()
    browser.close()
print(f'PASS phone analytics: {tested} link/nested-target checks across 7 pages at 1440/390 px; keyboard, preview, unavailable analytics, no JS; zero real telemetry')
