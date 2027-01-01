# -*- coding: utf-8 -*-
"""SpeechRehab v108: песочная светлая тема — контраст цветов (DESIGN.md) и текста на экранах."""
import functools, http.server, json, os, threading
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
AUDIT = open(os.path.join(HERE, 'audit_light.js'), encoding='utf-8').read()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
ok = n = 0
def check(name, cond, info=''):
    global ok, n; n += 1; ok += bool(cond); print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else ' ' + str(info)))
LS = {'app_lang': 'ru', 'app_theme': 'light', 'sr.tour.offer': '0'}
PAL = """()=>{const c=getComputedStyle(document.documentElement),v=k=>c.getPropertyValue('--'+k).trim(),L=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(x=>x<=.03928?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0),C=(a,b)=>{const x=L(v(a)),y=L(v(b));return(Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const T=['text-color','mute','hit','ok','no'];return{card:L(v('input-bg')),txt:Math.min(...T.map(k=>C(k,'input-bg'))),txtBg:Math.min(...T.map(k=>C(k,'bg-color'))),brd:Math.min(C('input-border','input-bg'),C('hi','input-bg'))}}"""
SCENES = [('home', 'goHome()'), ('full', "startMode('full')"), ('hear', "goHome();startMode('hear')"), ('day', "goHome();startMode('day')"), ('fph', "goHome();startMode('fph')"), ('settings', 'goHome();openSettings()')]
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block'); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    c.add_init_script('const o=' + json.dumps(LS) + ';for(const k in o)localStorage.setItem(k,o[k])')
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_timeout(500)
    check('light theme is on', pg.evaluate("document.documentElement.dataset.theme") == 'light')
    q = pg.evaluate(PAL); check('palette: no white, contrast', q['card'] < .78 and q['txt'] >= 9 and q['txtBg'] >= 7 and q['brd'] >= 3, q)
    for name, js in SCENES:
        pg.evaluate(js); pg.wait_for_timeout(350); bad = pg.evaluate(AUDIT)
        if os.environ.get('SHOTS'): pg.screenshot(path=os.path.join(os.environ['SHOTS'], 'SpeechRehab-' + name + '.png'))
        check(f'{name}: text contrast', not bad, bad)
    check('no script errors', not errs, errs); b.close()
srv.shutdown(); print(f'{ok} / {n} passed'); raise SystemExit(ok != n)
