# v99: «🔟 Числа на слух» — набор «11–20 по шагам» (вместо отменённого режима «🧮 Второй десяток»):
# сначала 11 и 15, новое число — когда 8 из последних 10 узнаны с первого раза; кнопки выбора только из чисел в работе.
import threading, http.server, functools, json, sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sr_site import make_root
ROOT = make_root()
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
class Q(http.server.ThreadingHTTPServer): pass
H.func.log_message = lambda *a: None
srv = Q(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/SpeechRehab/index.html' % srv.server_address[1]

# задания распознавания: {final:[...]}, {interim:'...'} (только промежуточный и конец), {nomatch:[...]}, {nothing:1}, {error:'...'}
MOCK = r"""
try { if (localStorage.getItem("sr.tour.offer") === null) localStorage.setItem("sr.tour.offer", "0"); } catch (e) {}
try { if (localStorage.getItem("sr.brw.seen") === null) localStorage.setItem("sr.brw.seen", "-"); } catch (e) {}
window.__spoken = []; window.__srQueue = []; window.__srStarts = 0; window.__srInterim = [];
function mkRes(list, fin) { const r = list.map(t => ({ transcript: t })); r.isFinal = fin; return r; }
class FakeSR {
  constructor(){ this.lang=''; this.maxAlternatives=1; this.interimResults=false; }
  start(){ window.__srStarts++; window.__srInterim.push(this.interimResults); this._on=true; const me=this;
    setTimeout(()=>{ me.onstart && me.onstart();
      const job = window.__srQueue.shift();
      if (!job || job==='hold') return;
      setTimeout(()=>{ if(!me._on) return;
        if (job.error) { me.onerror && me.onerror({error: job.error}); }
        else if (job.final) { me.onresult && me.onresult({results:[mkRes(job.final, true)], resultIndex:0}); }
        else if (job.interim) { if (me.interimResults) me.onresult && me.onresult({results:[mkRes([job.interim], false)], resultIndex:0}); }
        else if (job.nomatch) { me.onnomatch && me.onnomatch({results:[mkRes(job.nomatch, true)], resultIndex:0}); }
        me._end(); }, 20);
    }, 10); }
  _end(){ if(!this._on) return; this._on=false; this.onend && this.onend(); }
  stop(){ this._end(); }
  abort(){ if(!this._on) return; this.onerror && this.onerror({error:'aborted'}); this._end(); }
}
window.SpeechRecognition = FakeSR; window.webkitSpeechRecognition = FakeSR;
speechSynthesis.speak = u => { window.__spoken.push(u.text); setTimeout(()=>{u.onstart&&u.onstart(); u.onend&&u.onend();},5); };
Object.defineProperty(navigator, 'serviceWorker', {get(){return {register:()=>Promise.reject(new Error('blocked')), addEventListener(){}}}});
"""

fails = []; n = 0
def ok(cond, name):
    global n; n += 1
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 740})
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    ctx.add_init_script(MOCK)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(300)
    ev = pg.evaluate
    ev("localStorage.clear(); localStorage.setItem('app_lang','ru'); localStorage.setItem('sr.tour.offer','0'); localStorage.setItem('sr.brw.seen','-'); localStorage.setItem('app_timer_enabled','false')")
    pg.reload(); pg.wait_for_timeout(500)
    ST = lambda: ev("JSON.parse(localStorage.getItem('sr.num.steps.ru')||'null')")
    SETST = lambda k, h: ev(f"localStorage.setItem('sr.num.steps.ru', JSON.stringify({{k:{k}, h:{h}}})); nm.pool=null")

    # ===== режима «Второй десяток» больше нет
    ok(not ev("!!document.querySelector('.mode-card[data-m=teen]')") and 'teen' not in ev("HOME_MODES") and 'teen' not in ev("STAT_TABS"), 'no separate «Второй десяток» mode')

    # ===== настройка
    ev("openSettings(); settShow('num')"); pg.wait_for_timeout(200)
    opts = ev("[...document.querySelectorAll('#nmSetRange option')].map(o=>o.value)")
    ok('steps' in opts and opts.index('steps') == opts.index('teens') + 1, 'range option «11–20 по шагам» after 11–19')
    ok(ev("document.querySelector('#nmSetRange option[value=steps]').textContent") == '11–20 по шагам', 'option text')
    ok(ev("getComputedStyle(document.getElementById('nmSetSteps')).display") == 'none', 'steps box hidden for other ranges')
    ev("const s=document.getElementById('nmSetRange'); s.value='steps'; s.dispatchEvent(new Event('change'))"); pg.wait_for_timeout(100)
    ok(ev("nmSet().range") == 'steps' and ev("getComputedStyle(document.getElementById('nmSetSteps')).display") != 'none', 'chosen: steps box shown')
    t = ev("document.getElementById('nmSetSteps').innerText")
    ok('Сейчас в работе: 11, 15' in t and '8' in t and 'Сейчас: 0 из 0' in t, 'box: numbers in practice and rule: ' + t.replace('\n', ' / '))
    ev("const s=document.getElementById('nmSetRange'); s.value='to20'; s.dispatchEvent(new Event('change'))")
    ok(ev("getComputedStyle(document.getElementById('nmSetSteps')).display") == 'none', 'other range: box hidden again')
    ev("nmSetChange('range','steps'); closeSettings()")

    # ===== только числа в работе
    ev("startMode('num'); nmStop()"); pg.wait_for_timeout(200)
    ok(ev("nmPool().join(',')") == '11,15', 'pool: 11, 15')
    picks = ev("(() => { const r = new Set(); for (let i = 0; i < 80; i++) { nm.last = null; r.add(nmPick()); } return [...r].sort(); })()")
    ok(sorted(picks) == [11, 15], 'only 11 and 15 are played: ' + str(picks))
    ev("nmSetChange('answer','choice'); nmSetChange('opts', 4); nm.cur = null; nmNext(); nmStop()"); pg.wait_for_timeout(200)
    o = ev("[...document.querySelectorAll('#numScreen .nm-choice')].map(b=>+b.textContent.match(/\\d+/)[0])")
    ok(sorted(o) == [11, 15], 'answer buttons only from the numbers in practice (2, although 4 set): ' + str(o))
    scr = ev("document.getElementById('numScreen').innerText")
    ok('в работе' not in scr.lower() and 'шаг' not in scr.lower(), 'practice screen shows nothing new')

    # ===== счёт и новое число
    ev("nm.cur = null; nmNext(); nmStop()"); pg.wait_for_timeout(100)
    nn = ev("nm.cur.n"); ev(f"nmChoose({nn})"); pg.wait_for_timeout(100)
    ok(ST()['h'] == [1], 'first try right → 1')
    ev("nmStop(); nm.cur = null; nmNext(); nmStop()"); nn = ev("nm.cur.n"); other = 26 - nn
    ev(f"nmChoose({other})"); pg.wait_for_timeout(100)
    ok(ST()['h'] == [1, 0] and ev("nm.cur.phase") == 'read', 'first try wrong → 0, read step as usual')
    ev("nmReadDone()"); pg.wait_for_timeout(1800)
    ok(ST()['h'] == [1, 0], 'reading and the second hearing do not count')
    SETST(2, [1,1,1,0,1,1,1,0,1])
    ev("nmStop(); nm.cur = null; nmNext(); nmStop()"); nn = ev("nm.cur.n"); ev(f"nmChoose({nn})"); pg.wait_for_timeout(100)
    st = ST(); ok(st['k'] == 3 and st['h'] == [], '8 of 10 at the first try → 18 added, history reset')
    ok(ev("nmPool().join(',')") == '11,15,18' and ev("nm.fresh") == 5, 'pool now 11, 15, 18; the new one comes more often')
    fresh = ev("(() => { let c = 0; for (let i = 0; i < 200; i++) { nm.fresh = 5; nm.last = null; nm.pool = null; if (nmPick() === 18) c++; } return c; })()")
    ok(fresh > 80, f'new number picked more often while fresh: {fresh}/200')
    SETST(2, [1,1,1,0,1,1,0,0,1])
    ev("nmStop(); nm.cur = null; nmNext(); nmStop()"); nn = ev("nm.cur.n"); ev(f"nmChoose({nn})"); pg.wait_for_timeout(100)
    ok(ST()['k'] == 2 and len(ST()['h']) == 10, '7 of 10 → not yet')
    ev("nmStop(); nmSetChange('range','to20')"); SETST(2, [])
    ev("nm.cur = null; nmNext(); nmStop()"); nn = ev("nm.cur.n"); ev(f"nmChoose({nn})"); pg.wait_for_timeout(100)
    ok(ST()['h'] == [], 'other ranges do not touch the steps progress')
    ev("nmStop(); nmSetChange('range','steps')")

    # ===== голосом и «Я сказал(а) верно»
    ev("nmSetChange('answer','voice')"); SETST(2, [1,1,1,1,1,1,1,0,0])
    ev("nm.cur = null; nmNext(); nmStop()"); nn = ev("nm.cur.n"); wrong = 'пятнадцать' if nn == 11 else 'одиннадцать'
    ev(f"__srQueue.push({{final:['{wrong}']}}); nmMic()"); pg.wait_for_timeout(500)
    ok(ST()['h'][-1] == 0 and ST()['k'] == 2, 'voice wrong → 0')
    ev("nmStop(); nmCountOk()"); pg.wait_for_timeout(200)
    ok(ST()['k'] == 3, '«Я сказал(а) верно» turns it into 1 → 8 of 10 → new number')

    # ===== кнопки в настройках
    SETST(3, [1, 0])
    ev("openSettings(); settShow('num'); nmStepsInfo()"); pg.wait_for_timeout(200)
    ok('11, 15, 18' in ev("document.getElementById('nmSetSteps').innerText") and 'Сейчас: 1 из 2' in ev("document.getElementById('nmSetSteps').innerText"), 'box shows current numbers and count')
    ev("document.querySelector('#nmSetSteps .nm-st-add').click()"); pg.wait_for_timeout(100)
    ok(ST()['k'] == 4 and '11, 15, 18, 12' in ev("document.getElementById('nmSetSteps').innerText"), '«Добавить следующее число»')
    ev("document.querySelector('#nmSetSteps .nm-st-reset').click()"); pg.wait_for_timeout(100)
    ok(ST() is None and 'Сейчас в работе: 11, 15' in ev("document.getElementById('nmSetSteps').innerText"), '«Начать снова с двух чисел»')
    SETST(10, [])
    ev("nmStepsInfo()")
    ok('Все числа от 11 до 20 уже в работе' in ev("document.getElementById('nmSetSteps').innerText") and ev("getComputedStyle(document.querySelector('#nmSetSteps .nm-st-add')).display") == 'none', 'all in: no add button')
    ok(ev("nmPool().join(',')") == '11,15,18,12,20,13,16,19,14,17', 'order: different-sounding first, 14 and 17 last')
    ok(ev("bkOwnKey('sr.num.steps.ru')"), 'progress goes into the data copy')
    ev("closeSettings()")

    # ===== справка, языки
    for L, word in [('ru', '11–20 по шагам'), ('uk', '11–20 по кроках'), ('en', '11–20 step by step')]:
        ev(f"currentLang='{L}'")
        ok(word in ev("helpParse(currentLang).items.find(i=>i.key==='s_num').html"), f'{L}: help mentions {word}')
        ok(ev("nmT().ranges.steps").startswith(word) and ev("nmT().stNow") and ev("nmT().stRule").count('{k}') == 1, f'{L}: texts')
    ev("currentLang='ru'")
    ok(ev("helpParse('ru').items.length") == ev("HELP_KEYS.length") == 50, 'help: 50 items')

    # ===== вёрстка настройки
    bad = []
    for lang in ['ru', 'uk', 'en']:
        for w in [360, 313, 277, 240]:
            q = ctx.new_page(); q.set_viewport_size({'width': w, 'height': 640}); q.on('pageerror', lambda e: errs.append(str(e)))
            q.goto(URL); q.wait_for_timeout(200)
            q.evaluate(f"localStorage.setItem('app_lang','{lang}'); localStorage.setItem('app_theme','dark'); localStorage.setItem('sr.num.set', JSON.stringify({{range:'steps'}}))"); q.reload(); q.wait_for_timeout(400)
            q.evaluate("openSettings(); settShow('num')"); q.wait_for_timeout(150)
            r = q.evaluate(r"""(() => { const out = [], vw = document.documentElement.clientWidth;
              document.querySelectorAll('#nmSetSteps, #nmSetSteps *').forEach(e => { const r = e.getBoundingClientRect(); if (!r.width) return;
                if (r.right > vw + 1 || r.left < -1) out.push('OUT ' + e.className);
                if (e.scrollWidth > e.clientWidth + 2) out.push('OVER ' + e.className);
                if (e.tagName === 'BUTTON' && r.height < 40) out.push('SMALL ' + e.className); });
              if (document.documentElement.scrollWidth > vw + 1) out.push('HSCROLL'); return out; })()""")
            if r: bad.append(f'{lang} {w}: {r[:3]}')
            if lang == 'ru' and w == 360:
                q.evaluate("document.getElementById('nmSetSteps').scrollIntoView({block:'center'})"); q.wait_for_timeout(100); q.screenshot(path='/tmp/nm_steps.png')
            q.close()
    ok(not bad, 'layout of the steps box 360/313/277/240 × ru/uk/en: ' + '; '.join(bad[:5]))
    ok(not errs, 'no page errors: ' + str(errs[:3]))
    b.close()

print('\n%d/%d' % (n - len(fails), n))
sys.exit(1 if fails else 0)
