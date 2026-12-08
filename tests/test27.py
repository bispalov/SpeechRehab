# v98: режим «🧮 Второй десяток» (11–20 по шагам: два числа → новое при 8 из 10, опора «13 = 3 + 10», угасание подсказки,
# «одинаковые или разные?», выбор, голос, сравнение после ошибки, итог).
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

SETUP = """
window.tnTask = (kind, n, o) => { o = o || {}; tnStop(); const c = { kind, n, lv: o.lv ?? 3, phase: 'ask', res: null, opts: o.opts || null, b: o.b ?? null, trans: false };
  tn.cur = c; tnRender(); return c; };
"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 740})
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    ctx.add_init_script(MOCK)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('dialog', lambda d: d.accept())
    pg.goto(URL); pg.wait_for_timeout(300)
    ev = pg.evaluate
    ev("localStorage.clear(); localStorage.setItem('app_lang','ru'); localStorage.setItem('sr.tour.offer','0'); localStorage.setItem('sr.brw.seen','-'); localStorage.setItem('app_timer_enabled','false')")
    pg.reload(); pg.wait_for_timeout(500)
    ev(SETUP)
    ev("document.getElementById('timerEnabled').checked=false; toggleTimerFeature()")
    TXT = lambda: ev("document.getElementById('teenScreen').innerText")
    SP = lambda: ev("__spoken.join(' | ')")
    ST = lambda: ev("JSON.parse(localStorage.getItem('sr.teen.ru')||'null')")

    # ===== стартовый экран
    order = ev("[...document.querySelectorAll('#modeSelect .mode-card')].map(c=>c.dataset.m)")
    ok(order.index('teen') == order.index('num') + 1, 'card right after 🔟 Numbers by ear: ' + str(order))
    ok(ev("document.getElementById('modeTeenTitle').innerText") == '🧮 Второй десяток', 'card title')
    ok('13 = 3 + 10' in ev("document.getElementById('modeTeenDesc').innerText"), 'card description mentions 13 = 3 + 10')

    # ===== знакомство с первыми двумя числами
    ev("__spoken=[]; document.querySelector('.mode-card[data-m=teen]').click()"); pg.wait_for_timeout(2200)
    ok(ev("screenName") == 'teen' and ev("tn.cur.kind") == 'intro' and ev("tn.cur.n") == 11, 'first: intro of 11')
    t = TXT()
    ok('Новое число' in t and '= 1 + 10' in t and 'ОДИН' in t and 'надцать' in t, 'intro shows 11, «= 1 + 10», «ОДИН·надцать»: ' + t[:120])
    ok(ev("document.querySelector('#teenScreen .tn-head').textContent") == 'ОДИН', 'head highlighted separately')
    sp = SP(); ok('Новое число.' in sp and 'один' in sp and 'одиннадцать' in sp and sp.index('один |') < sp.index('одиннадцать'), 'intro voice: «Новое число. один… одиннадцать»: ' + sp)
    ok(ev("tn.i") == 0, 'intro is not counted as a task')
    ev("document.querySelector('#teenScreen .tn-intro-next').click()"); pg.wait_for_timeout(700)
    ok(ev("tn.cur.kind") == 'intro' and ev("tn.cur.n") == 15 and '= 5 + 10' in TXT(), 'second intro: 15')
    ev("__spoken=[]; document.querySelector('#teenScreen .tn-intro-next').click()"); pg.wait_for_timeout(1800)
    ok(ev("tn.cur.kind") == 'choose' and ev("tn.cur.lv") == 0 and ev("tn.i") == 1, 'first task: choose (hint still needed)')
    ok(sorted(ev("tn.cur.opts")) == [11, 15], 'options: only the numbers in practice')
    ok(ev("!!document.querySelector('#teenScreen .tn-num.main') && !document.querySelector('#teenScreen .tn-num.main.faint')"), 'level 0: the number is visible on screen')
    nn = ev("tn.cur.n"); sp = SP()
    unit = {11: 'один', 15: 'пять'}[nn]; word = {11: 'одиннадцать', 15: 'пятнадцать'}[nn]
    ok(unit in sp and word in sp, 'level 0 voice: familiar number first, then the teen: ' + sp)
    ok(ev("document.querySelector('#teenScreen .tn-chips').innerText").count('○') == 6, 'chips: 11 and 15 with empty dots')
    ok(not ev("!!document.querySelector('#teenScreen .tn-chip.cur')"), 'the current number is not marked in the chips while answering (no giveaway)')
    st = ST(); ok(st['k'] == 2 and 11 in st['seen'] and 15 in st['seen'], 'progress saved: 2 numbers, both seen')

    # ===== верный выбор: подсказка бледнеет, к новому числу не считается
    ev(f"document.querySelectorAll('#teenScreen .tn-choice').forEach(b=>{{ if(+b.textContent==={nn}) b.click(); }})"); pg.wait_for_timeout(300)
    ok('Верно' in TXT(), 'correct choice: «Верно!»')
    st = ST(); ok(st['lv'][str(nn)] == 1 and st['h'] == [], 'level 0 → 1, supported answer not counted toward a new number')
    ok(ev("!!document.querySelector('#teenScreen .tn-chip.cur')"), 'after the answer the number is marked in the chips')
    ok(ev("loadStats().ru.modes.teen.days") is not None, 'statistics bucket «teen»')
    pg.wait_for_timeout(1700)
    ok(ev("tn.i") == 2 and ev("tn.cur.phase") == 'ask', 'auto: next task after the pause')

    # ===== ступени подсказки
    ev("localStorage.setItem('sr.teen.ru', JSON.stringify({k:2, h:[], lv:{11:1,15:1}, e:{}, seen:[11,15]}))")
    ev("tnTask('choose', 15, {lv:1, opts:[11,15]})")
    ok(ev("!!document.querySelector('#teenScreen .tn-num.main.faint')"), 'level 1: number faint')
    ev("tnTask('choose', 15, {lv:2, opts:[11,15]})")
    ok(ev("!!document.querySelector('#teenScreen .tn-hidden') && !document.querySelector('#teenScreen .tn-num')"), 'level 2: number hidden')
    ev("__spoken=[]; tnPresent()"); pg.wait_for_timeout(1500)
    ok('пять' in SP() and 'пятнадцать' in SP(), 'level 2: voice still gives «пять… пятнадцать»')
    ev("tnTask('choose', 15, {lv:3, opts:[11,15]}); __spoken=[]; tnPresent()"); pg.wait_for_timeout(600)
    ok(SP() == 'пятнадцать', 'level 3: only the number by ear: ' + SP())
    ev("__spoken=[]; document.querySelector('#teenScreen .tn-slow').click()"); pg.wait_for_timeout(1500)
    ok('пять' in SP() and 'пятнадцать' in SP(), '«Медленно» always with the familiar number')

    # ===== ошибка выбора: сравнение, путаница, возврат
    ev("localStorage.setItem('sr.teen.ru', JSON.stringify({k:4, h:[], lv:{11:3,15:3,18:3,12:3}, e:{}, seen:[11,15,18,12]})); tn.i=3; tn.conf={}")
    ev("tnTask('choose', 12, {lv:3, opts:[11,12,15]}); __spoken=[]; tnChoose(11)"); pg.wait_for_timeout(4500)
    t = TXT()
    ok('Не то число' in t and 'Было' in t and 'Вы выбрали' in t and '= 2 + 10' in t and '= 1 + 10' in t, 'error: «было / вы выбрали» with support: ' + t[:200])
    ok(ev("[...document.querySelectorAll('#teenScreen .tn-head')].map(e=>e.textContent).join(',')") == 'ДВЕ,ОДИН', 'heads ДВЕ / ОДИН highlighted')
    sp = SP(); ok('Было:' in sp and 'две' in sp and 'двенадцать' in sp and 'Вы выбрали:' in sp and 'одиннадцать' in sp, 'error voice compares both with support: ' + sp)
    st = ST(); ok(st['lv']['12'] == 2 and st['h'] == [0] and st['c'].get('12>11') == 1 and st['e']['12'] == 2, 'error: hint back one step, counted 0, confusion and weight saved')
    ok(ev("tn.reask.n") == 12 and ev("tn.reask.at") == 5, 'the number comes back two tasks later')
    ok(ev("!!document.querySelector('#teenScreen .tn-next.primary-btn')"), 'after an error: big «Дальше», no auto jump')
    pg.wait_for_timeout(1600); ok(ev("tn.cur.phase") == 'res', 'no auto jump after an error')
    ev("tn.i=5; tn.last=null"); ok(ev("tnPick(tnLoad())") == 12, 'reask picks 12 when due')
    ev("__spoken=[]; document.querySelector('#teenScreen .tn-num.cmp.other').click()"); pg.wait_for_timeout(1500)
    ok('одиннадцать' in SP(), 'tapping a compared number plays it')

    # ===== одинаковые или разные
    ev("tnTask('same', 13, {b:14}); __spoken=[]; tnPresent()"); pg.wait_for_timeout(1800)
    ok(SP() == 'тринадцать | четырнадцать', 'same/different: both numbers, no hint: ' + SP())
    ok('Одинаковые или разные' in TXT() and ev("document.querySelectorAll('#teenScreen .tn-yn .tn-ans').length") == 2, 'two answer buttons')
    ev("__spoken=[]; document.querySelector('#teenScreen .tn-same').click()"); pg.wait_for_timeout(3500)
    t = TXT(); ok('Не так' in t and 'Это были разные числа' in t and '= 3 + 10' in t and '= 4 + 10' in t, 'wrong «same»: shows they were different: ' + t.replace(chr(10),' ')[:400])
    ok('Это разные числа.' in SP() and 'три' in SP(), 'voice explains and plays both with support')
    ok(ev("tn.conf['13 → 14']") == 1, 'confusion 13 → 14 in session')
    ev("tnTask('same', 16, {b:16}); document.querySelector('#teenScreen .tn-same').click()"); pg.wait_for_timeout(200)
    ok('Верно' in TXT(), 'same numbers, «Одинаковые» → correct')
    ev("tnTask('same', 16, {b:16}); document.querySelector('#teenScreen .tn-diff').click()"); pg.wait_for_timeout(200)
    ok('Это было одно и то же число' in TXT(), 'same numbers, «Разные» → explained')

    # ===== новое число по 8 из 10
    ev("localStorage.setItem('sr.teen.ru', JSON.stringify({k:2, h:[1,1,1,0,1,1,1,0,1], lv:{11:3,15:3}, e:{}, seen:[11,15]})); tn.added=[]")
    ev("__spoken=[]; tnTask('choose', 11, {lv:3, opts:[11,15]}); tnChoose(11)"); pg.wait_for_timeout(1300)
    st = ST(); ok(st['k'] == 3 and st['h'] == [] and st['lv']['18'] == 0, '8 of 10 without hints → 18 added, history reset, starts with full hint')
    ok('Новое число: 18' in TXT() and 'Добавляем новое число' in SP(), 'shown and said')
    ev("tnNext()"); pg.wait_for_timeout(300)
    ok(ev("tn.cur.kind") == 'intro' and ev("tn.cur.n") == 18 and '= 8 + 10' in TXT() and 'ВОСЕМ' in TXT(), 'next: intro of 18 (ВОСЕМ·надцать)')
    ev("localStorage.setItem('sr.teen.ru', JSON.stringify({k:2, h:[1,1,1,0,1,1,0,0,1], lv:{11:3,15:3}, e:{}, seen:[11,15]}))")
    ev("tnTask('choose', 11, {lv:3, opts:[11,15]}); tnChoose(11)"); pg.wait_for_timeout(200)
    ok(ST()['k'] == 2, '7 of 10 with the default 8 → not yet')
    ev("tnSetChange('need', 7); localStorage.setItem('sr.teen.ru', JSON.stringify({k:2, h:[1,1,1,0,1,1,0,0,1], lv:{11:3,15:3}, e:{}, seen:[11,15]}))")
    ev("tnTask('choose', 11, {lv:3, opts:[11,15]}); tnChoose(11)"); pg.wait_for_timeout(200)
    ok(ST()['k'] == 3, 'setting 7 of 10 → added'); ev("tnSetChange('need', 8)")
    ev("localStorage.setItem('sr.teen.ru', JSON.stringify({k:2, h:[1,1,1,1,1,1,1,1,1], lv:{11:1,15:1}, e:{}, seen:[11,15]}))")
    ev("tnTask('choose', 11, {lv:1, opts:[11,15]}); tnChoose(11)"); pg.wait_for_timeout(200)
    ok(ST()['k'] == 2, 'answers with the number visible do not add a new one')
    ok('До нового числа' in TXT(), 'progress line to a new number')
    ev("document.querySelector('#teenScreen .tn-addnow').click()"); pg.wait_for_timeout(300)
    ok(ST()['k'] == 3 and ev("tn.cur.kind") == 'intro', '«➕ Добавить следующее число» works')
    ok(ev("tnOrder().join(',')") == '11,15,18,12,20,13,16,19,14,17', 'order: different-sounding first, 14/17 last')
    ev("tnSetChange('with20', 0)"); ok(20 not in ev("tnOrder()"), 'without 20'); ev("tnSetChange('with20', 1)")
    ev("localStorage.setItem('sr.teen.ru', JSON.stringify({k:10, h:[], lv:{}, e:{}, seen:[11,15,18,12,20,13,16,19,14,17]})); tnNext()"); pg.wait_for_timeout(200)
    ok('Все числа уже в работе' in TXT() and not ev("!!document.querySelector('#teenScreen .tn-addnow')"), 'all in: no add button')

    # ===== без угасания подсказки
    ev("tnSetChange('fade', 0); localStorage.setItem('sr.teen.ru', JSON.stringify({k:2, h:[], lv:{11:0,15:0}, e:{}, seen:[11,15]}))")
    ev("tnTask('choose', 15, {lv: tnLv(tnLoad(),15), opts:[11,15]}); __spoken=[]; tnPresent()"); pg.wait_for_timeout(600)
    ok(ev("tn.cur.lv") == 3 and ev("!!document.querySelector('#teenScreen .tn-hidden')"), 'fade off: number not shown')
    ok('пять' in SP(), 'fade off + emph on: familiar number always said')
    ev("tnSetChange('emph', 0); __spoken=[]; tnPresent()"); pg.wait_for_timeout(600)
    ok(SP() == 'пятнадцать', 'emph off: only the number')
    ev("tnSetChange('fade', 1); tnSetChange('emph', 1)")

    # ===== голосом
    ev("tnSetChange('task','voice'); localStorage.setItem('sr.teen.ru', JSON.stringify({k:6, h:[], lv:{11:3,15:3,18:3,12:3,20:3,13:3}, e:{}, seen:[11,15,18,12,20,13]})); localStorage.removeItem('sr.misslog')")
    ev("tnTask('voice', 13, {lv:3}); __srQueue.push({final:['тринадцать']}); document.querySelector('#teenScreen .tn-mic').click()"); pg.wait_for_timeout(400)
    ok('Верно' in TXT(), 'voice «тринадцать» → correct')
    ev("tnTask('voice', 13, {lv:3}); __srQueue.push({final:['13']}); tnMic()"); pg.wait_for_timeout(400)
    ok('Верно' in TXT(), 'voice «13» → correct')
    ev("tnTask('voice', 13, {lv:3}); __srQueue.push({interim:'тринадцать'}); tnMic()"); pg.wait_for_timeout(400)
    ok('Верно' in TXT(), 'only an interim result → correct (v97)')
    ev("tnTask('voice', 13, {lv:3}); __srQueue.push({final:['четырнадцать']}); tnMic()"); pg.wait_for_timeout(1400)
    t = TXT(); ok('Послышалось' in t and '14 — четырнадцать' in t, 'wrong voice: «послышалось 14»: ' + t[:200])
    ml = ev("JSON.parse(localStorage.getItem('sr.misslog'))"); ok(ml and ml[-1]['m'] == 'teen' and ml[-1]['w'] == '13', 'misslog entry for teen')
    ok(ev("mlModeName('teen')") == '🧮 Второй десяток', 'misslog mode name')
    ev("document.querySelector('#teenScreen .tn-countok').click()"); pg.wait_for_timeout(200)
    ok('Засчитано как верно' in TXT() and ST()['h'][-1] == 1 and ev("tn.reask") is None and ml and ev("JSON.parse(localStorage.getItem('sr.misslog')).slice(-1)[0].fix") == 1, '«Я сказал(а) верно»: counted, history fixed, no reask, misslog marked')
    ev("tnTask('voice', 13, {lv:3}); __srQueue.push({nothing:1}); tnMic()"); pg.wait_for_timeout(400)
    ok('Не удалось разобрать слово' in TXT() and ev("tn.cur.phase") == 'ask', 'nothing recognised: message, can try again')
    ev("tnTask('voice', 13, {lv:3}); __srQueue.push('hold'); tnMic()"); pg.wait_for_timeout(100)
    ok(ev("micBusy()") and 'Слушаю' in ev("document.querySelector('#teenScreen .tn-mic').textContent"), 'listening: red button, micBusy')
    ev("goHome()"); pg.wait_for_timeout(100); ok(not ev("tn.listening") and not ev("micBusy()"), 'leaving stops the microphone')
    ev("tnSetChange('task','mix')")

    # ===== итог
    ev("localStorage.setItem('sr.teen.ru', JSON.stringify({k:3, h:[], lv:{11:3,15:3,18:3}, e:{}, seen:[11,15,18]})); startMode('teen'); tn.i=10; tn.okN=7; tn.conf={'13 → 14':2}; tn.added=[18]; tnNext()"); pg.wait_for_timeout(300)
    t = TXT(); ok('Занятие закончено' in t and 'Верно: 7 из 10' in t and '13 → 14 (2)' in t and 'Новое число в этом занятии: 18' in t, 'summary: ' + t[:200])
    ev("document.querySelector('#teenScreen .tn-again').click()"); pg.wait_for_timeout(200)
    ok(ev("tn.i") == 1 and not ev("tn.summary"), '«Ещё занятие»')

    # ===== статистика, настройки, сброс, справка
    ev("goHome(); openStats ? openStats() : null"); pg.wait_for_timeout(200)
    ok('teen' in ev("STAT_TABS") and ev("statTabName('teen')") == '🧮 Второй десяток', 'stats tab')
    ev("try{closeStats()}catch(e){}; openSettings(); settShow('teen')"); pg.wait_for_timeout(200)
    ok(ev("document.getElementById('sgt_teen').textContent") == '🧮 Второй десяток' and ev("document.querySelectorAll('#tnSettBox select').length") == 5 and ev("document.querySelectorAll('#tnSettBox input[type=checkbox]').length") == 5, 'settings group: 5 lists + 5 checkboxes')
    ok(ev("[...document.querySelectorAll('.sg')].map(g=>g.dataset.g).join(',')").find('num,teen') >= 0, 'settings group right after 🔟')
    ev("document.getElementById('tnSetOpts').value='4'; document.getElementById('tnSetOpts').dispatchEvent(new Event('change'))"); ok(ev("tnSet().opts") == 4, 'setting saved')
    ev("document.querySelector('#tnSettBox .tn-reset').click()"); pg.wait_for_timeout(200)
    ok(ev("localStorage.getItem('sr.teen.ru')") is None and 'начата сначала' in ev("document.getElementById('tnSetMsg').textContent"), 'reset (after confirm)')
    ok(ev("Object.keys(localStorage).filter(k=>k.startsWith('sr.teen')).every(k=>bkOwnKey(k))"), 'keys go into the data copy')
    ev("closeSettings()")
    for lang in ['ru', 'uk', 'en']:
        ev(f"currentLang='{lang}'")
        keys = ev("helpParse(currentLang).items.length"); hk = ev("HELP_KEYS.length")
        ok(keys == hk == 52 and ev("helpParse(currentLang).keysOk"), f'{lang}: help items {keys} = keys {hk} = 52')
        ok(ev("helpParse(currentLang).items.find(i=>i.key==='m_teen').title").startswith('🧮'), f'{lang}: m_teen in place')
        ok(ev("helpParse(currentLang).items.find(i=>i.key==='s_teen').title").startswith('🧮'), f'{lang}: s_teen in place')
    ev("currentLang='ru'")
    ok(ev("TOUR_STEPS.teen.length") == 3 and ev("TOUR_T.ru.teen1") and ev("TOUR_T.uk.teen1") and ev("TOUR_T.en.teen1"), 'tutorial steps ru/uk/en')

    # ===== uk / en
    ev("localStorage.setItem('app_lang','uk')"); pg.reload(); pg.wait_for_timeout(500); ev(SETUP)
    ev("startMode('teen')"); pg.wait_for_timeout(300)
    ok(ev("document.getElementById('modeTeenTitle').innerText") == '🧮 Другий десяток', 'uk title')
    ev("tnTask('choose', 13, {lv:0, opts:[13,14]})")
    ok(ev("document.querySelector('#teenScreen .tn-word').textContent") == 'ТРИ·надцять', 'uk: ТРИ·надцять')
    ev("tnTask('choose', 20, {lv:0, opts:[12,20]})")
    ok(ev("document.querySelector('#teenScreen .tn-word').textContent") == 'ДВА·дцять' and '= 2 × 10' in TXT(), 'uk: 20 = 2 × 10, ДВА·дцять')
    ev("localStorage.setItem('app_lang','en')"); pg.reload(); pg.wait_for_timeout(500); ev(SETUP)
    ev("startMode('teen')"); pg.wait_for_timeout(300)
    ev("tnTask('choose', 13, {lv:0, opts:[13,14]})")
    ok(ev("document.querySelector('#teenScreen .tn-word').textContent") == 'THIR·teen', 'en: THIR·teen')
    ev("tnTask('choose', 11, {lv:0, opts:[11,12]})")
    ok(ev("document.querySelector('#teenScreen .tn-word').textContent") == 'ELEVEN', 'en: ELEVEN (no split)')
    ev("__spoken=[]; tnPresent()"); pg.wait_for_timeout(1500); ok(SP() == 'one | eleven', 'en voice: one… eleven')

    # ===== вёрстка
    SCN = [
      ('intro', "localStorage.removeItem('sr.teen.'+currentLang); startMode('teen'); tnStop()"),
      ('choose0', "tnTask('choose', 18, {lv:0, opts:[11,15,18,12]})"),
      ('choose3', "tnTask('choose', 17, {lv:3, opts:[14,16,17]})"),
      ('same', "tnTask('same', 16, {b:17})"),
      ('samebad', "tnAnswerSame(true); tnStop()"),
      ('choosebad', "tnTask('choose', 18, {lv:3, opts:[11,18]}); tnChoose(11); tnStop()"),
      ('voicebad', "tnTask('voice', 17, {lv:3}); tnResolve(false, {other:19, heardText:'19', viaVoice:true}); tnStop()"),
      ('voiceask', "tnTask('voice', 17, {lv:1})"),
      ('summary', "tn.summary=true; tn.cur=null; tn.i=20; tn.okN=13; tn.conf={'17 → 16':3,'14 → 40':1}; tn.added=[13]; tnRender()"),
      ('sett', "goHome(); openSettings(); settShow('teen')"),
    ]
    CHECK = r"""(() => { const out = [], vw = document.documentElement.clientWidth;
      document.querySelectorAll('#teenScreen button, #teenScreen .tn-word, #teenScreen .step-title, #tnSettBox label, #tnSettBox select, #tnSettBox button, #appTitle').forEach(e => {
        if (!e.offsetParent) return; const r = e.getBoundingClientRect(); if (!r.width) return;
        if (r.right > vw + 1 || r.left < -1) out.push('OUT ' + e.className + ' ' + (e.innerText||'').slice(0,20));
        if (e.scrollWidth > e.clientWidth + 2 && e.tagName !== 'SELECT') out.push('OVER ' + e.className + ' ' + (e.innerText||'').slice(0,20));
        if (e.tagName === 'BUTTON' && r.height < 40 && !e.closest('.sg-h')) out.push('SMALL ' + e.className + ' ' + Math.round(r.height));
      });
      if (document.documentElement.scrollWidth > vw + 1) out.push('HSCROLL');
      return out; })()"""
    bad = []
    for lang in ['ru', 'uk', 'en']:
        for w in [360, 313, 277, 240]:
            pgx = ctx.new_page(); pgx.set_viewport_size({'width': w, 'height': 640})
            pgx.on('pageerror', lambda e: errs.append(str(e))); pgx.on('dialog', lambda d: d.accept())
            pgx.goto(URL); pgx.wait_for_timeout(200)
            pgx.evaluate(f"localStorage.setItem('app_lang','{lang}'); localStorage.setItem('app_theme','dark')"); pgx.reload(); pgx.wait_for_timeout(400)
            pgx.evaluate(SETUP)
            for name, js in SCN:
                pgx.evaluate(js); pgx.wait_for_timeout(120)
                r = pgx.evaluate(CHECK)
                if r: bad.append(f'{lang} {w} {name}: {r[:3]}')
                if name in ('choose0', 'same') and w in (240, 360):
                    vis = pgx.evaluate("(() => { const a = document.querySelector('#teenScreen .tn-answers'); const r = a.getBoundingClientRect(); return r.bottom <= innerHeight + 1; })()")
                    if not vis: bad.append(f'{lang} {w} {name}: answers below the screen')
                if lang == 'ru' and w == 360 and name in ('choose0', 'samebad', 'summary'):
                    pgx.screenshot(path=f'/tmp/tn_{name}.png')
            pgx.close()
    ok(not bad, 'layout 10 scenes × 360/313/277/240 × ru/uk/en (dark theme): ' + '; '.join(bad[:6]))
    ok(not errs, 'no page errors: ' + str(errs[:3]))
    b.close()

print('\n%d/%d' % (n - len(fails), n))
sys.exit(1 if fails else 0)
