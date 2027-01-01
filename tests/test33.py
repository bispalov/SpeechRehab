#!/usr/bin/env python3
"""SpeechRehab v106: тема «Как в системе» — следует за телефоном сразу, без перезапуска; «Тёмная» и «Светлая» от телефона не зависят;
по умолчанию тёмная, прежний выбор сохранён; три языка; ширина 240."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sr_site import autoyes, sopen, sclose, setv, yes, make_root, serve
srv, URL = serve(make_root())
from playwright.sync_api import sync_playwright
OK = FAIL = 0; errs = []
def check(n, c, x=''):
    global OK, FAIL
    if c: OK += 1; print('PASS', n)
    else: FAIL += 1; print('FAIL', n, x)
TH = "document.documentElement.getAttribute('data-theme')"
SEL = '#stTheme'
OPEN = "settOpen('view')"
NAMES = {'ru': 'Как в системе', 'uk': 'Як у системі', 'en': 'Same as system'}
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(system, theme=None, lang='ru', w=360):
        c = b.new_context(viewport={'width': w, 'height': 740}, service_workers='block', color_scheme=system, has_touch=True, is_mobile=True)
        st = {}
        ls = {'app_lang': lang, 'sr.tour.offer': '0', 'sr.brw.seen': '-'}
        if theme: ls['app_theme'] = theme
        c.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;const o=" + json.dumps(ls) + ";for(const k in o)localStorage.setItem(k,o[k])}window.webkitSpeechRecognition=function(){this.start=this.stop=this.abort=()=>{}};")
        pg = c.new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(URL); pg.wait_for_timeout(400); return c, pg
    # выбор пользователя важнее системы
    for theme, want in ((None, 'dark'), ('dark', 'dark'), ('light', 'light'), ('auto', None)):
        for system in ('light', 'dark'):
            c, pg = page(system, theme); w = want or system; check(f'theme {theme or "not chosen"}, system {system}: {w}', pg.evaluate(TH) == w, pg.evaluate(TH))
            other = 'dark' if system == 'light' else 'light'; pg.emulate_media(color_scheme=other); pg.wait_for_timeout(100)
            w = want or other; check(f'theme {theme or "not chosen"}, system switched to {other}: {w}', pg.evaluate(TH) == w, pg.evaluate(TH)); c.close()
    # выбор в настройках, цвета, перезапуск
    for lang in NAMES:
        c, pg = page('light', 'dark', lang, 240); pg.evaluate(OPEN); pg.wait_for_timeout(250)
        o = pg.evaluate("[...document.querySelectorAll('" + SEL + " button')].map(o=>[o.dataset.v,o.textContent])")
        check(f'{lang}: dark, light, as in system', [x[0] for x in o] == ['dark', 'light', 'auto'] and NAMES[lang] in o[2][1], o)
        pg.click(SEL + ' [data-v=auto]'); pg.wait_for_timeout(500)
        check(f'{lang}: applied at once', pg.evaluate(TH) == 'light' and pg.evaluate("getComputedStyle(document.body).backgroundColor") == 'rgb(209, 203, 189)')
        check(f'{lang}: 240 px, no sideways scroll', pg.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        pg.reload(); pg.wait_for_timeout(400); check(f'{lang}: kept after restart', pg.evaluate(TH) == 'light' and pg.evaluate("localStorage.getItem('app_theme')") == 'auto', pg.evaluate("localStorage.getItem('app_theme')"))
        pg.emulate_media(color_scheme='dark'); pg.wait_for_timeout(500)
        check(f'{lang}: phone turned dark', pg.evaluate(TH) == 'dark' and pg.evaluate("getComputedStyle(document.body).backgroundColor") == 'rgb(18, 24, 31)', pg.evaluate("getComputedStyle(document.body).backgroundColor"))
        pg.evaluate(OPEN); pg.wait_for_timeout(250); check(f'{lang}: settings show the choice', pg.evaluate("document.querySelector('" + SEL + " .sel').dataset.v") == 'auto')
        pg.click(SEL + ' [data-v=light]'); pg.wait_for_timeout(200); check(f'{lang}: back to light', pg.evaluate(TH) == 'light' and pg.evaluate("localStorage.getItem('app_theme')") == 'light'); c.close()
    check('no page errors', not errs, errs[:3]); b.close()
print(f'{OK} / {OK + FAIL} passed'); sys.exit(1 if FAIL else 0)
