# v96: сегодняшний день всегда на виду — полоска на стартовом экране и значок в шапке внутри режимов
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test24.py'), encoding='utf-8').read().split('fails = []')[0]
exec(_src)   # сайт, MOCK (распознавание и озвучка), NOW (воскресенье, 29 ноября 2026, 09:40)
from playwright.sync_api import sync_playwright

fails = []; n = 0
def ok(cond, name):
    global n; n += 1
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond: fails.append(name)

MODES = ['full', 'ser', 'listen', 'read', 'num', 'fph', 'wr', 'quiz', 'abc', 'hear', 'phr']
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(W=360, H=640, lang='ru', st=None, extra=''):
        c = b.new_context(viewport={'width': W, 'height': H})
        c.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
        c.add_init_script(MOCK); c.add_init_script(NOW)
        pg = c.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(250)
        pg.evaluate(f"localStorage.clear(); localStorage.setItem('app_lang','{lang}'); localStorage.setItem('sr.tour.offer','0'); localStorage.setItem('sr.brw.seen','-'); localStorage.setItem('app_theme','dark'); localStorage.setItem('app_timer_enabled','false'); localStorage.setItem('sr.day.ev', JSON.stringify([{{t:'Таблетки',k:'day',d:'',tm:'08:00'}}]))"
                    + (f"; localStorage.setItem('sr.day.set', JSON.stringify({json.dumps(st)}))" if st else '') + extra)
        pg.reload(); pg.wait_for_timeout(500)
        return c, pg, errs

    # ===== полоска на стартовом экране
    c, pg, errs = page()
    ev = pg.evaluate
    vis = lambda sel: ev(f"(()=>{{const e=document.querySelector('{sel}'); return !!e && getComputedStyle(e).display!=='none';}})()")
    ok(not vis('#dayStrip'), 'top of the start screen: no strip (the big card is visible)')
    ev("window.scrollTo(0, 600)"); pg.wait_for_timeout(200)
    ok(vis('#dayStrip'), 'scrolled down: strip appears')
    st = ev("document.getElementById('dayStrip').textContent")
    ok(st.startswith('📅 Воскресенье, 29 ноября'), 'strip text: ' + st)
    r = ev("(()=>{const s=document.getElementById('dayStrip').getBoundingClientRect(), h=document.querySelector('.app-header').getBoundingClientRect(); return [Math.round(s.top), Math.round(h.bottom), Math.round(s.height), s.right <= innerWidth + 1, s.left >= -1]})()")
    ok(abs(r[0] - r[1]) <= 1 and 44 <= r[2] <= 70 and r[3] and r[4], 'strip right under the header, one line, inside the screen: ' + str(r))
    ok(ev("(()=>{const e=document.getElementById('dayStrip'); return e.scrollWidth <= e.clientWidth + 1})()"), 'strip text not cut')
    ev("window.scrollTo(0, 0)"); pg.wait_for_timeout(200)
    ok(not vis('#dayStrip'), 'back to top: strip hides')
    ev("window.scrollTo(0, 600)"); pg.wait_for_timeout(200)
    pg.click('#dayStrip'); pg.wait_for_timeout(300)
    ok(ev("screenName") == 'day' and not vis('#dayStrip'), 'tap on the strip opens the mode, strip hidden there')
    ok(not vis('#dayChip'), 'no badge inside the day mode itself')
    ev("goHome(); daySetChange('home', 0); window.scrollTo(0, 600)"); pg.wait_for_timeout(200)
    ok(not vis('#dayStrip'), 'home setting off: no strip')
    ev("daySetChange('home', 1); localStorage.setItem('sr.home.hide', JSON.stringify(['day'])); homeSync(); window.scrollTo(0, 600)"); pg.wait_for_timeout(200)
    ok(not vis('#dayStrip'), 'day mode hidden from the start screen: no strip')
    ev("localStorage.removeItem('sr.home.hide'); homeSync()")
    # ===== значок в шапке режимов
    ok(not vis('#dayChip'), 'no badge on the start screen')
    ev("startMode('num')"); pg.wait_for_timeout(300)
    ok(vis('#dayChip'), 'badge in a mode')
    hdr = ev("(()=>{const b=document.querySelector('.app-header-in'); return [b.classList.contains('chip-line'), b.classList.contains('hdr2'), document.querySelector('.app-header').offsetHeight, document.getElementById('dayChip').textContent]})()")
    ok(not hdr[0] and hdr[2] <= 64, '360 px: header is one row, the day is a two-line button in it: ' + str(hdr))
    ok(hdr[3] == 'Воскресенье29 ноября' and ev("document.getElementById('dayChip').getAttribute('aria-label')") == 'Воскресенье, 29 ноября · 🌅 утро', 'weekday and date in full, part of the day in the label')
    ev("__spoken.length = 0"); pg.click('#dayChip'); pg.wait_for_timeout(300)
    ok(vis('#dayToast') and 'Воскресенье' in ev("document.getElementById('dayToast').textContent") and 'Таблетки в 08:00' in ev("document.getElementById('dayToast').textContent"), 'tap: the day big, with today event')
    ok(any('Сегодня воскресенье, 29 ноября 2026 года' in x for x in ev("__spoken")), 'tap: the day said aloud: ' + str(ev("__spoken")))
    ok(ev("screenName") == 'num', 'stays in the mode')
    pg.wait_for_timeout(4700)
    ok(not vis('#dayToast'), 'big day hides by itself')
    pg.click('#dayChip'); pg.wait_for_timeout(200); pg.click('#dayToast'); pg.wait_for_timeout(200)
    ok(not vis('#dayToast'), 'tap on the big day hides it')
    ev("__srQueue.push('hold'); nmMic()"); pg.wait_for_timeout(200)
    ev("__spoken.length = 0; dayChipTap()"); pg.wait_for_timeout(300)
    ok(vis('#dayToast') and not ev("__spoken.length"), 'microphone on: shown but not said')
    ev("stopModeRec()"); pg.wait_for_timeout(200)
    ev("goHome()"); pg.wait_for_timeout(200)
    ok(not vis('#dayToast'), 'big day closes when leaving the mode')
    ev("daySetChange('chip', 0); startMode('num')"); pg.wait_for_timeout(300)
    ok(not vis('#dayChip') and ev("document.querySelector('.app-header').offsetHeight") <= 64, 'badge setting off: no badge, header one row again')
    ev("daySetChange('chip', 1)"); pg.wait_for_timeout(200)
    ok(vis('#dayChip'), 'badge setting on again: badge back at once')
    ev("openSettings(); settShow('day')"); pg.wait_for_timeout(150)
    ok(ev("document.querySelectorAll('#daySettBox input[type=checkbox]').length") == 18 and ev("!!document.getElementById('daySetChip')"), 'settings: badge checkbox (18 checkboxes)')
    ev("closeSettings()")
    ok(not errs, 'no page errors: ' + str(errs))
    c.close()

    # ===== шапка во всех режимах: 360/313/277/240 × ru/uk/en — без выхода за край, значок не добавляет вторую полную строку
    for lang in ('ru', 'uk', 'en'):
        for z in (1.0, 1.15, 1.3, 1.5):
            W, H = round(360 / z), round(640 / z)
            c, pg, errs = page(W, H, lang)
            ev = pg.evaluate
            # высота шапки без значка — для сравнения
            ev("daySetChange('chip', 0); startMode('num')"); pg.wait_for_timeout(200)
            h0 = ev("document.querySelector('.app-header').offsetHeight")
            ev("daySetChange('chip', 1)"); pg.wait_for_timeout(200)
            bad = []
            for m in MODES:
                ev(f"startMode('{m}')"); pg.wait_for_timeout(150)
                g = ev("""(()=>{ const b=document.querySelector('.app-header-in'), ch=document.getElementById('dayChip');
                    const r=ch.getBoundingClientRect(); return [b.scrollWidth<=b.clientWidth+1, r.right<=innerWidth+1 && r.left>=-1, ch.scrollWidth<=ch.clientWidth+2, parseFloat(getComputedStyle(ch).fontSize), document.querySelector('.app-header').offsetHeight, getComputedStyle(ch).display] })()""")
                if not (g[0] and g[1] and g[2] and g[3] >= 14 and g[5] != 'none'): bad.append((m, g))
                if g[4] > h0 + 36: bad.append((m, 'header +' + str(g[4] - h0)))
            ok(not bad, f'{lang} {W}x{H}: header with the day badge in every mode ' + str(bad[:3]))
            ev("startMode('full'); dayChipTap()"); pg.wait_for_timeout(200)
            t = ev("(()=>{const e=document.getElementById('dayToast'), w=e.querySelector('.t-wd'), r=e.getBoundingClientRect(); return [r.left>=-1 && r.right<=innerWidth+1, w.scrollWidth<=w.clientWidth+1, r.bottom<=innerHeight]})()")
            ok(all(t), f'{lang} {W}x{H}: big day fits ' + str(t))
            ev("dayToastHide(); goHome()"); pg.wait_for_timeout(300); ev("window.scrollTo(0, 2000)"); pg.wait_for_timeout(250)
            s2 = ev("(()=>{const e=document.getElementById('dayStrip'); const r=e.getBoundingClientRect(); return [getComputedStyle(e).display!=='none', e.scrollWidth<=e.clientWidth+1, r.right<=innerWidth+1, parseFloat(getComputedStyle(e).fontSize)]})()")
            ok(s2[0] and s2[1] and s2[2] and s2[3] >= 16, f'{lang} {W}x{H}: strip fits, text ≥16px ' + str(s2))
            ok(not errs, f'{lang} {W}x{H}: no page errors ' + str(errs))
            c.close()
    b.close()
srv.shutdown()
print(f"{n - len(fails)}/{n} passed")
sys.exit(1 if fails else 0)
