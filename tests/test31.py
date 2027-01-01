# v104: единый стиль (DESIGN.md) — шапка в одну строку, день недели и число в ней целиком, «Размер текста», буквы клавиатур
# целиком внутри рамок, окна на весь экран с «✕ Закрыть», сводки групп настроек, слова на кнопках не рвутся
import os, re, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sr_site import autoyes, sopen, sclose, setv, yes, make_root, serve
srv, URL = serve(make_root())
MOCK = """
if(!sessionStorage.getItem('x')){sessionStorage.setItem('x','1');localStorage.setItem('sr.tour.offer','0');localStorage.setItem('sr.brw.seen','-');localStorage.setItem('app_lang','%s');localStorage.setItem('app_timer_enabled','true');}
speechSynthesis.speak=()=>{};class F{start(){}stop(){}abort(){}};window.SpeechRecognition=window.webkitSpeechRecognition=F;
Object.defineProperty(navigator,'serviceWorker',{get(){return {register:()=>Promise.reject(new Error('blocked')),addEventListener(){}}}});"""
fails = []; n = 0
def ok(cond, name):
    global n; n += 1
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond: fails.append(name)
MODES = ['full', 'ser', 'listen', 'read', 'num', 'fph', 'wr', 'quiz', 'abc', 'hear', 'phr', 'day']
ORDER = "[...document.querySelectorAll('.app-header-in > *')].filter(e=>e.getClientRects().length&&!e.classList.contains('hgap')).sort((a,b)=>a.getBoundingClientRect().left-b.getBoundingClientRect().left).map(e=>e.id||e.className).join()"
FS = "(q=>parseFloat(getComputedStyle(document.querySelector(q)).fontSize))"
KEYS = """(sel=>{const k=[...document.querySelectorAll(sel)].filter(b=>b.clientWidth);return {n:k.length,out:k.filter(b=>{const r=document.createRange();r.selectNodeContents(b);const q=r.getBoundingClientRect(),z=b.getBoundingClientRect();return q.left<z.left||q.right>z.right}).map(b=>b.textContent),min:Math.min(...k.map(b=>parseFloat(getComputedStyle(b).fontSize))),h:Math.max(...k.map(b=>b.offsetHeight))}})"""
BROKEN = """(()=>{const o=[];document.querySelectorAll('.option-btn,.assist-btn,.primary-btn,.next-btn,.speak-main-btn,.abc-word,.abc-kbt,.mode-title,.win h2,#sett .t').forEach(e=>{if(!e.getClientRects().length)return;const w=document.createTreeWalker(e,4);let t;while(t=w.nextNode()){const re=/[\\p{L}’]{2,}/gu;let m;while(m=re.exec(t.data)){const g=document.createRange();g.setStart(t,m.index);g.setEnd(t,m.index+m[0].length);const q=[...g.getClientRects()].filter(r=>r.width>1);if(q.length>1&&Math.abs(q[0].top-q[q.length-1].top)>4)o.push(m[0])}}if(e.scrollWidth>e.clientWidth+2)o.push('over:'+e.textContent)});if(document.documentElement.scrollWidth>innerWidth+1)o.push('hscroll');return o})()"""

with sync_playwright() as p:
    b = p.chromium.launch()
    errs = []
    def page(w, h, lang='ru', theme=None):
        c = b.new_context(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)
        c.add_init_script(MOCK % lang)
        pg = c.new_page(); pg.set_default_timeout(6000); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(500); return c, pg
    # ===== шапка
    c, pg = page(360, 740); ev = pg.evaluate
    ok(ev(ORDER) == 'hlogo,statsBtn,settingsBtn,helpBtn', 'home: logo, 📊 ⚙️ ❓: ' + ev(ORDER))
    ok(ev("document.getElementById('appTitle').getBoundingClientRect().width") <= 1, 'app name is not shown in the header')
    h0 = ev("document.querySelector('.app-header').offsetHeight")
    for m in MODES:
        ev(f"goHome(); startMode('{m}')"); pg.wait_for_timeout(120)
        want = 'homeBtn,' + ('' if m == 'day' else 'dayChip,') + 'hdrTimer,statsBtn,settingsBtn,helpBtn'
        ok(ev(ORDER) == want and ev("document.querySelector('.app-header').offsetHeight") <= h0 + 2, f'{m}: 🏠 day timer 📊 ⚙️ ❓ in one row')
    ev("startMode('num')"); t = ev("[...document.querySelectorAll('#dayChip span')].map(e=>e.textContent)")
    ok(len(t) == 2 and re.match(r'^[А-Я][а-я]+$', t[0]) and re.match(r'^\d+ [а-я]+$', t[1]), 'day: full weekday and date ' + str(t))
    pg.click('#homeBtn'); ok(ev("screenName") == 'select' and pg.is_visible('.hlogo'), '🏠 goes home, logo is back')
    # ===== «Размер текста»
    pg.click('#settingsBtn'); ev("settOpen('view')")
    LB = "('#sett .st-l')"
    f0 = ev(FS + LB)
    pg.click('#stTxt [data-v=xl]'); pg.wait_for_timeout(100)
    ok(abs(ev(FS + LB) / f0 - 1.3) < .02, 'extra large: labels ×1.3')
    ev("SETT.open('scr')"); ok('Очень крупный' in ev("document.getElementById('sett').textContent"), 'summary shows the new size')
    pg.reload(); pg.wait_for_timeout(500)
    ok(ev("document.documentElement.style.getPropertyValue('--ts')") == '1.3' and ev("bkKeys().includes('sr.txt')"), 'size kept after restart and included in the backup')
    ev("txtSet('m')"); ok(ev("document.documentElement.style.getPropertyValue('--ts')") == '', 'normal size: no multiplier')
    ev("localStorage.setItem('sr.txt','zzz'); txtApply()"); ok(ev("txtGet()") == 'm', 'broken value is normal size')
    # ===== окна
    for op, cl, i in (('openStats()', 'closeStats()', 'stats'), ('openDict()', 'closeDict()', 'dict'), ('openHelp()', 'closeHelp()', 'help')):
        ev(op); pg.wait_for_timeout(100)
        r = ev(f"(()=>{{const w=document.querySelector('#{i}Overlay .help-panel').getBoundingClientRect(),x=document.getElementById('{i}Close').getBoundingClientRect();return [w.left,w.top,w.right-innerWidth,w.bottom-innerHeight,innerWidth-x.right,x.height]}})()")
        ok(all(abs(v) <= 1 for v in r[:4]) and r[4] <= 16 and r[5] >= 50 and 'Закрыть' in ev(f"document.getElementById('{i}Close').textContent"), f'{i}: full screen, «✕ Закрыть» on the right')
        ev(f"document.getElementById('{i}Body').scrollTop=500"); ok(pg.is_visible(f'#{i}Close') and ev(f"document.getElementById('{i}Close').getBoundingClientRect().top") < 30, f'{i}: header stays when scrolled')
        pg.click(f'#{i}Close'); ok(not pg.is_visible(f'#{i}Overlay'), f'{i}: closes')
    ev("settOpen('num')"); pg.wait_for_timeout(100); r = ev("(()=>{const w=document.getElementById('sett').getBoundingClientRect(),x=document.querySelector('#sett .st-h .x').getBoundingClientRect();return [w.left,w.top,w.right-innerWidth,w.bottom-innerHeight,innerWidth-x.right,x.height]})()")
    ok(all(abs(v) <= 1 for v in r[:4]) and r[4] <= 16 and r[5] >= 44, 'settings: full screen, «✕ Закрыть» on the right ' + str(r))
    ev("document.getElementById('sett').scrollTop=500"); ok(ev("document.querySelector('#sett .st-h .x').getBoundingClientRect().top") < 30, 'settings: header stays when scrolled')
    ev("SETT.open()"); s = ev("[...document.querySelectorAll('#sett .st-gr .s')].map(e=>e.textContent)"); ok(len(s) == 7 and all(len(x) > 3 for x in s), 'summaries under groups')
    ev("closeSettings()"); c.close()
    # ===== буквы клавиатур и слова на кнопках
    for w, h in ((360, 740), (277, 570), (240, 500), (800, 1000)):
        for lang in ('uk', 'ru', 'en'):
            c, pg = page(w, h, lang); ev = pg.evaluate; tag = f'{w} {lang}'
            ev("startMode('wr'); wrSetLevel(1)"); pg.wait_for_timeout(100); k = ev(KEYS + "('.abc-letters .abc-letter')")
            ok(k['n'] >= 26 and not k['out'] and k['min'] >= 18 and k['h'] <= 50, f'writing keyboard {tag}: letters inside keys, big ' + str(k))
            ev("localStorage.setItem('sr.kb.small','true'); wrRender()"); pg.wait_for_timeout(60); k2 = ev(KEYS + "('.abc-letters .abc-letter')")
            ok(not k2['out'] and k2['h'] < k['h'], f'smaller keyboard {tag} ' + str(k2)); ev("localStorage.removeItem('sr.kb.small')")
            ev("goHome(); startMode('abc')"); pg.wait_for_timeout(60); k = ev(KEYS + "('.abc-letters .abc-letter')")
            ok(k['n'] > 0 and not k['out'], f'ABC keyboard {tag}')
            bad = []
            for ts in ('m', 'xl'):
                ev(f"goHome(); txtSet('{ts}')")
                for m in MODES:
                    ev(f"goHome(); startMode('{m}')"); pg.wait_for_timeout(50); q = ev(BROKEN)
                    if q: bad.append((ts, m, q[:3]))
                ev("goHome(); openSettings()"); pg.wait_for_timeout(50); q = ev(BROKEN); ev("closeSettings()")
                if q: bad.append((ts, 'sett', q[:3]))
            ok(not bad, f'{tag}: words on buttons whole, no sideways scroll ' + str(bad[:4])); c.close()
    ok(not errs, 'no page errors ' + str(errs[:3]))
    b.close()
srv.shutdown()
print(f"{n - len(fails)}/{n} passed")
sys.exit(1 if fails else 0)
