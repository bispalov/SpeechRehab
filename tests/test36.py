#!/usr/bin/env python3
"""SpeechRehab v109: настройки как в остальных приложениях — семь групп, страницы, «Назад», первая настройка, вопросы вместо системных окон, скрытые поля и страницы показывают одно и то же."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sr_site import make_root, serve, setv, sopen, sclose
srv, URL = serve(make_root())
from playwright.sync_api import sync_playwright
OK = FAIL = 0; errs = []
def check(n, c, x=''):
    global OK, FAIL
    if c: OK += 1; print('PASS', n)
    else: FAIL += 1; print('FAIL', n, x)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(first=False, lang='ru', w=360):
        c = b.new_context(viewport={'width': w, 'height': 740}, service_workers='block', has_touch=True, is_mobile=True, locale='ru-RU', first=first)
        if not first: c.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('app_lang','" + lang + "');localStorage.setItem('sr.tour.offer','0');localStorage.setItem('sr.brw.seen','-')}")
        c.add_init_script("window.webkitSpeechRecognition=function(){this.start=this.stop=this.abort=()=>{}};")
        pg = c.new_page(); pg.set_default_timeout(6000); pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(URL); pg.wait_for_timeout(400); return c, pg, pg.evaluate
    # первый запуск
    c, pg, ev = page(True)
    check('first start: set-up is shown, language from the phone', pg.is_visible('#setup') and ev('currentLang') == 'ru')
    check('set-up does not hold «Back» on its first step', not ev('SETT.wizBack'))
    pg.click('#suNext'); pg.wait_for_timeout(80); pg.click('#stTxt [data-v=l]'); check('text size in set-up', ev('txtGet()') == 'l')
    pg.click('#suNext'); pg.wait_for_timeout(80); pg.locator('#suOpts button, #suOpts label').nth(2).click(); pg.wait_for_timeout(80); check('number of options saved', ev('optionsCount') == 4 and ev("document.getElementById('optionsCountSelect').value") == '4')
    ev('history.back()'); pg.wait_for_timeout(300); check('phone «Back»: previous step, not exit', pg.is_visible('#setup') and pg.is_visible('#stTxt'))
    pg.click('#suNext'); pg.click('#suNext'); pg.wait_for_timeout(80); pg.click('#suTeach'); pg.wait_for_timeout(700)
    check('«Show me»: trainer with its tutorial', not pg.query_selector('#setup') and ev('screenName') == 'full' and ev('!!TOUR.active'))
    ev('tourEnd()'); pg.reload(); pg.wait_for_timeout(400); check('second start: no set-up', not pg.query_selector('#setup') and ev('optionsCount') == 4); c.close()
    # страницы и «Назад»
    c, pg, ev = page()
    pg.click('#settingsBtn'); pg.wait_for_timeout(100); check('seven closed groups', pg.locator('#sett .st-gr').count() == 7 and pg.locator('#sett [aria-expanded=true]').count() == 0)
    pg.click('#sett .st-gr[data-g=run]'); pg.wait_for_timeout(60); sopen(pg, 'time'); ev('history.back()'); pg.wait_for_timeout(250); check('Back: page → list', ev('settIsOpen() && !SETT.page'))
    ev('history.back()'); pg.wait_for_timeout(250); check('Back: list → app', not ev('settIsOpen()'))
    pg.keyboard.press('Escape'); sopen(pg, 'wr'); pg.keyboard.press('Escape'); pg.wait_for_timeout(60); check('Esc: page → list', ev('settIsOpen() && !SETT.page')); sclose(pg)
    for m, want in (('full', 'train'), ('listen', 'train'), ('wr', 'wr'), ('abc', 'abc'), ('hear', 'abc'), ('num', 'num'), ('day', 'day')):
        ev(f"goHome();startMode('{m}');openSettings()"); check(f'from {m}: page {want}', ev('SETT.page') == want); sclose(pg)
    ev('goHome()')
    # значения: страница → хранилище → логика
    for pgn, i, v, js in (('train', 'optionsCountSelect', 3, 'optionsCount===3'), ('train', 'strictSpeech', True, "document.getElementById('strictSpeech').checked"), ('train', 'buildLettersSelect', 'abc', "lbSet()==='abc'"), ('wr', 'setWrGiven', 2, 'wrGivenN()===2'), ('praise', 'hintIdleSelect', 20, 'ihSec()===20'), ('praise', 'hintVoice', True, 'ihVoiceOn()'), ('voice', 'setVerdict', False, '!verdictOn()'), ('voice', 'rateRange', .9, "document.getElementById('rateRange').value==='0.9'"), ('time', 'playMinutes', 7, 'timerSecondsLeft>400&&timerSecondsLeft<=420'), ('touch', 'tapVib', True, 'tapSet().vib'), ('ser', 'serCheckSelect', 'step', "serPref().check==='step'"), ('home', 'resumeOnStart', True, "localStorage['sr.resume']==='1'"), ('fph', 'fpSetOpts', 4, 'fpSet().opts===4'), ('day', 'daySetQ_time', True, '!!daySet().q.time')):
        setv(pg, pgn, i, v); check(f'{pgn}: {i} = {v}', ev(js))
    pg.reload(); pg.wait_for_timeout(500)
    check('kept after restart', ev("optionsCount===3&&document.getElementById('strictSpeech').checked&&document.getElementById('playMinutes').value==='7'&&document.getElementById('rateRange').value==='0.9'"))
    setv(pg, 'train', 'strictSpeech', False); ev('goHome()')
    # язык: всё приложение меняется сразу, страница остаётся
    sopen(pg, 'view'); pg.click('#stLang [data-v=en]'); pg.wait_for_timeout(150); check('language: page and app change at once', ev('currentLang') == 'en' and 'Text size' in ev("document.getElementById('sett').textContent") and ev("localStorage['app_lang']") == 'en'); ev("setLang('ru')"); sclose(pg)
    # вопрос вместо системного окна
    ev("startMode('quiz');quiz.active=true"); pg.click('#homeBtn'); pg.wait_for_timeout(80); check('leaving the test asks first', pg.is_visible('#stAsk') and ev('screenName') == 'quiz')
    ev('history.back()'); pg.wait_for_timeout(250); check('Back closes only the question', not pg.query_selector('#stAsk') and ev('screenName') == 'quiz')
    pg.click('#homeBtn'); pg.click('#stYes'); pg.wait_for_timeout(100); check('«Yes» leaves the test', ev('screenName') == 'select')
    # последний режим на стартовом экране не прячется
    ev("localStorage.setItem('sr.home.hide',JSON.stringify(HOME_MODES.slice(1)))"); sopen(pg, 'home'); pg.click('label:has(#s_home_' + ev('HOME_MODES[0]') + ')'); pg.wait_for_timeout(80); check('the last mode cannot be hidden', ev("document.querySelectorAll('#sett input[data-m]:checked').length") == 1); sclose(pg)
    c.close()
    # подписи на трёх языках, ничего не выходит за 240 точек
    for l in ('uk', 'ru', 'en'):
        c, pg, ev = page(False, l, 240); ps = ev("SETT._c.groups(SETT.t(),SETT._g).flatMap(g=>g.rows).filter(r=>r&&r.p&&!r.go).map(r=>r.p)"); bad = []
        for q in ps:
            sopen(pg, q); t = ev("document.getElementById('sett').innerText")
            if 'undefined' in t or 'null' in t or ev("(()=>{const d=document.getElementById('sett');return d.scrollWidth>d.clientWidth+1})()"): bad.append(q)
        check(f'{l}: {len(ps)} pages fit 240 px, no empty texts', len(ps) >= 17 and not bad, bad); c.close()
    b.close()
check('no js errors', not errs, errs[:3])
print('%d/%d passed' % (OK, OK + FAIL)); sys.exit(1 if FAIL else 0)
