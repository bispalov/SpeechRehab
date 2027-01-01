#!/usr/bin/env python3
"""SpeechRehab v107, v109: раскрытый раздел настроек начинается у верха окна (раньше оказывался за его пределами); короткий последний раздел виден целиком;
при открытии окна из режима заголовок нужного раздела виден; ширина 240 и 360, обычный и очень крупный текст, с подстройкой прокрутки браузером и без неё."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sr_site import make_root, serve
srv, URL = serve(make_root())
from playwright.sync_api import sync_playwright
OK = FAIL = 0; errs = []
def check(n, c, x=''):
    global OK, FAIL
    if c: OK += 1; print('PASS', n)
    else: FAIL += 1; print('FAIL', n, x)
BOX, HEAD, STICKY = '#sett', '', '.st-h'
POS = """([bx,g])=>{const s=document.querySelector(bx),x=s.querySelector('.st-gr[data-g="'+g+'"]'),n=x.nextElementSibling,op=!!n&&n.classList.contains('st-sub'),r=x.getBoundingClientRect(),sr=s.getBoundingClientRect(),
 t=s.querySelector('.st-h').getBoundingClientRect().bottom;return {y:Math.round(r.top-t),h:r.bottom<=sr.bottom,open:op,end:s.scrollTop+s.clientHeight>=s.scrollHeight-2,all:r.top>=t-1&&(op?n:x).getBoundingClientRect().bottom<=sr.bottom+1}}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(w, h, ts='1'):
        c = b.new_context(viewport={'width': w, 'height': h}, service_workers='block', has_touch=True, is_mobile=True)
        ls = {'app_lang': 'uk', 'sr.tour.offer': '0', 'sr.brw.seen': '-'}
        c.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;const o=" + json.dumps(ls) + ";for(const k in o)localStorage.setItem(k,o[k])}window.webkitSpeechRecognition=function(){this.start=this.stop=this.abort=()=>{}};")
        pg = c.new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(URL); pg.wait_for_timeout(400)
        pg.evaluate("t=>document.documentElement.style.setProperty('--ts',t)", ts); return c, pg
    for w, h, ts, anchor in ((360, 640, '1', True), (360, 640, '1', False), (240, 480, '1', False), (360, 640, '1.4', True)):
        c, pg = page(w, h, ts); tag = f'{w}x{h} text {ts}{"" if anchor else " no anchoring"}'
        if not anchor: pg.add_style_tag(content='*{overflow-anchor:none!important}')
        pg.evaluate("settOpen()"); pg.wait_for_timeout(250)
        gs = pg.evaluate("b=>[...document.querySelectorAll(b+' .st-gr')].filter(x=>x.hasAttribute('aria-expanded')).map(x=>x.dataset.g)", BOX); bad = []
        for g in gs[1:] + gs[-2::-1]:
            pg.locator(f'{BOX} .st-gr[data-g="{g}"]').click(); pg.wait_for_timeout(120)
            r = pg.evaluate(POS, [BOX, g])
            if not (r['open'] and (0 <= r['y'] <= 16 or (r['end'] and r['all']))): bad.append((g, r))
        check(f'{tag}: section starts at the top ({len(gs)} sections, down and up)', len(gs) > 4 and not bad, bad)
        g = gs[-2]; pg.locator(f'{BOX} .st-gr[data-g="{gs[0]}"]').click(); pg.wait_for_timeout(100)
        check(f'{tag}: closing keeps the heading in view', pg.evaluate(POS, [BOX, gs[0]])['h'] and not pg.evaluate(POS, [BOX, gs[0]])['open']); c.close()
    for w, h in ((360, 640), (240, 400)):
        c, pg = page(w, h); pg.mouse.click(2, 300)   # «Назад» начинает работать после первого касания
        for g in ('fph', 'num', 'read', 'abc'):
            pg.evaluate("closeSettings();settOpen('"+g+"')"); pg.wait_for_timeout(200)
            r = pg.evaluate("g=>{const s=document.querySelector('#sett'),m=s.querySelector('.st-b');return m.dataset.p===g&&s.scrollTop===0&&s.scrollWidth<=s.clientWidth}", g); check(f'{w}x{h}: opened from a tool, page {g} from its top', r)
            pg.evaluate("history.back()"); pg.wait_for_timeout(250); check(f'{w}x{h}: Back from {g} → the list', pg.locator('#sett .st-gr').count() == 7)
        c.close()
    b.close()
check('no js errors', not errs, errs[:3])
print('%d/%d passed' % (OK, OK + FAIL)); sys.exit(1 if FAIL else 0)
