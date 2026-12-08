# «📅 Какой сегодня день» (v94): карточка, вопросы, ступени подсказок, события, повтор, вопрос в других режимах
import threading, http.server, functools, json, sys
from playwright.sync_api import sync_playwright

import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sr_site import make_root
ROOT = make_root()
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
class Q(http.server.ThreadingHTTPServer): pass
H.log_message = lambda *a: None
srv = Q(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/SpeechRehab/index.html' % srv.server_address[1]

# воскресенье, 29 ноября 2026, 09:40 (местное время)
NOW = r"""window.__dayNow = new Date(2026, 10, 29, 9, 40, 0).getTime(); window.__dayNowSet = Date.now();"""
MOCK = r"""
try { if (localStorage.getItem("sr.tour.offer") === null) localStorage.setItem("sr.tour.offer", "0"); } catch (e) {}
try { if (localStorage.getItem("sr.brw.seen") === null) localStorage.setItem("sr.brw.seen", "-"); } catch (e) {}
window.__spoken = []; window.__srQueue = []; window.__srLive = 0;
class FakeSR {
  constructor(){ this.lang=''; this.maxAlternatives=1; }
  start(){ window.__srLive++; this._on=true; const me=this;
    setTimeout(()=>{ me.onstart && me.onstart();
      const job = window.__srQueue.shift();
      if (!job || job==='hold') return;
      setTimeout(()=>{ if(!me._on) return;
        if (job.error) { me.onerror && me.onerror({error: job.error}); }
        else { const r=[...job.alts.map(t=>({transcript:t}))]; r.isFinal=true;
               me.onresult && me.onresult({results:[r], resultIndex:0}); }
        me._end(); }, 20);
    }, 10); }
  _end(){ if(!this._on) return; this._on=false; window.__srLive--; this.onend && this.onend(); }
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
    ctx.add_init_script(MOCK); ctx.add_init_script(NOW)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('dialog', lambda d: d.accept())
    pg.goto(URL); pg.wait_for_timeout(300)
    ev = pg.evaluate
    def fresh(lang='ru', st=None, extra=''):
        ev(f"localStorage.clear(); localStorage.setItem('app_lang','{lang}'); localStorage.setItem('sr.tour.offer','0'); localStorage.setItem('sr.brw.seen','-'); localStorage.setItem('app_timer_enabled','false')"
           + (f"; localStorage.setItem('sr.day.set', JSON.stringify({json.dumps(st)}))" if st else '') + extra)
        pg.reload(); pg.wait_for_timeout(450)
    def settle():
        for _ in range(40):
            if not ev("!!(dd.cur && dd.cur.trans)"): break
            pg.wait_for_timeout(100)
        pg.wait_for_timeout(150)
    def setq(id_, method, lv=None):
        ev(f"dayStop(); dd.cur.id='{id_}'; dd.cur.q=dayMakeQ('{id_}'); dd.cur.method='{method}'; dd.cur.phase='ask'; dd.cur.res=null; dd.cur.cueOn=false; " + (f"dd.cur.lv={lv}; " if lv is not None else '') + "dayRender()")

    fresh()
    # ===== стартовый экран
    order = ev("[...document.querySelectorAll('#modeSelect .mode-card[data-m]')].map(c=>c.dataset.m)")
    ok(order[0] == 'day' and ev("HOME_MODES[0]") == 'day', 'first on the start screen: ' + str(order[:3]))
    ok(ev("document.querySelector('.mode-card[data-m=day]').classList.contains('day-home')"), 'highlighted card')
    d = ev("document.getElementById('modeDayDesc').textContent")
    ok('Воскресенье' in d and '29 ноября 2026' in d and 'утро' in d, 'today on the card: ' + d)
    ok(ev("document.querySelector('.mode-card[data-m=day]').getBoundingClientRect().top < document.querySelector('.mode-card[data-m=full]').getBoundingClientRect().top"), 'above all other modes')
    # не «последний режим», не запуск с последнего
    ev("startMode('num')"); pg.wait_for_timeout(200); ev("goHome()"); pg.wait_for_timeout(100)
    ev("startMode('day')"); pg.wait_for_timeout(300)
    ok(ev("localStorage.getItem('sr.last')") == 'num', 'sr.last stays the previous mode')
    ok(ev("localStorage.getItem('sr.lastScr')") != 'day', 'not remembered for resume')
    ev("goHome()"); pg.wait_for_timeout(150)
    ok(not ev("document.querySelector('.mode-card[data-m=day]').classList.contains('last')") and ev("document.querySelector('.mode-card[data-m=num]').classList.contains('last')"), '«▶ Continue» stays on the previous mode')
    ev("localStorage.setItem('sr.resume','1'); startMode('day')"); pg.wait_for_timeout(200)
    pg.reload(); pg.wait_for_timeout(600)
    ok(ev("screenName") == 'num', 'resume on start opens the previous mode, not the day mode: ' + ev("screenName"))
    pg.mouse.click(3, 300)   # после запуска с последнего режима звук молчит до первого касания
    ev("localStorage.removeItem('sr.resume'); goHome()")
    ev("daySetChange('home', 0)"); pg.wait_for_timeout(100)
    ok(ev("document.getElementById('modeDayDesc').textContent") == ev("dayT().desc"), 'home setting off: plain description')
    ev("daySetChange('home', 1)")

    # ===== карточка «Сегодня»
    ev("__spoken.length=0; startMode('day')"); pg.wait_for_timeout(900)
    ok(ev("document.querySelector('#dayScreen .day-wd').textContent") == 'Воскресенье', 'weekday big')
    ok(ev("document.querySelector('#dayScreen .day-date').textContent") == '29 ноября 2026', 'date')
    ps = ev("document.querySelector('#dayScreen .day-ps').textContent")
    ok('Утро' in ps and 'Осень' in ps and '09:40' in ps, 'part of day, season, clock: ' + ps)
    ok('Сегодня воскресенье, 29 ноября 2026 года. Сейчас утро. Осень.' in ev("__spoken"), 'card read aloud on opening: ' + str(ev("__spoken")))
    ok(ev("document.querySelectorAll('#dayScreen .day-cal-d').length") == 30 and ev("document.querySelector('#dayScreen .day-cal-d.today').textContent") == '29', 'calendar: 30 days, today framed')
    ok(ev("document.querySelector('#dayScreen .day-cal-w.now').textContent") == 'Вс', 'weekday column marked')
    ok(not ev("!!document.querySelector('#dayScreen .day-cardmic')"), 'no «Repeat» button by default')
    ev("daySetChange('cardRep', 1)"); pg.wait_for_timeout(100)
    ok(ev("!!document.querySelector('#dayScreen .day-cardmic')"), 'card repeat setting: button')
    ev("__srQueue.push({alts:['сегодня воскресенье']}); document.querySelector('#dayScreen .day-cardmic').click()"); pg.wait_for_timeout(500)
    ok(ev("dd.cardRes && dd.cardRes.ok") is True, 'weekday repeated by voice')
    ev("__srQueue.push({alts:['понедельник']}); document.querySelector('#dayScreen .day-cardmic').click()"); pg.wait_for_timeout(500)
    ok(ev("dd.cardRes && dd.cardRes.ok") is False and 'Правильно так' in ev("document.getElementById('dayScreen').textContent"), 'wrong weekday: calm correction')
    ev("daySetChange('cardRep', 0)")

    # ===== вопросы: тексты и ответы
    exp = {'wday': ('воскресенье', 'Какой сегодня день недели?'), 'date': ('29', 'Какое сегодня число?'), 'month': ('ноябрь', 'Какой сейчас месяц?'), 'year': ('2026', 'Какой сейчас год?'),
           'part': ('утро', 'Сейчас утро, день, вечер или ночь?'), 'season': ('осень', 'Какое сейчас время года?'), 'yest': ('суббота', 'Какой день недели был вчера?'),
           'tomor': ('понедельник', 'Какой день недели будет завтра?'), 'nextm': ('декабрь', 'Какой месяц будет следующим?'), 'time': ('09:40', 'Сколько сейчас времени?')}
    for k, (x, txt) in exp.items():
        q = ev(f"dayMakeQ('{k}')")
        ok(q['x'] == x and q['text'] == txt and x in q['opts'] and len(q['opts']) == 3 and len(set(q['opts'])) == 3, f'question {k}: {q["x"]} / {q["text"]} / {q["opts"]}')
    ok(ev("dayMakeQ('date').answer") == 'Сегодня 29 ноября.' and ev("dayMakeQ('yest').answer") == 'Вчера была суббота.', 'answer sentences')
    yn = ev("(()=>{ const out=new Set(); for(let i=0;i<40;i++){ const q=dayMakeQ('yest'); out.add(q.ynText+'|'+q.ynTruth); } return [...out]; })()")
    ok(any(x.startswith('Вчера была суббота?|true') for x in yn) and all(('Вчера был ' in x or 'Вчера была ' in x or 'Вчера было ' in x) for x in yn), 'yes/no with the right gender: ' + str(yn[:4]))
    ok(all(x.split('|')[1] == ('true' if 'суббота' in x else 'false') for x in yn), 'yes/no truth matches the statement')
    # голосом
    V = [("wday", "в воскресенье", True), ("wday", "сегодня воскресенье", True), ("wday", "понедельник", False),
         ("date", "двадцать девятое", True), ("date", "29-е", True), ("date", "двадцать девять", True), ("date", "двадцать восьмое", False),
         ("year", "две тысячи двадцать шестой", True), ("year", "двадцать шестой", True), ("year", "2026", True), ("year", "двадцать пятый", False),
         ("month", "ноябрь", True), ("month", "ноября", True), ("month", "октябрь", False),
         ("part", "утром", True), ("part", "вечер", False), ("season", "осенью", True), ("season", "зима", False),
         ("yest", "в субботу", True), ("tomor", "понедельник", True), ("nextm", "декабрь", True),
         ("time", "9:40", True), ("time", "девять сорок", True), ("time", "девять часов сорок минут", True), ("time", "восемь", False)]
    for k, said, want in V:
        got = ev(f"dayVoiceOk(dayMakeQ('{k}'), [{json.dumps(said, ensure_ascii=False)}])")
        ok(got == want, f'voice {k}: «{said}» → {got}')
    ok(ev("dayHeardOpt(dayMakeQ('wday'), ['кажется понедельник'])") in ('понедельник', 'кажется понедельник'), 'heard option for confusion stats')

    # ===== занятие: выбор, ступени, ошибка, повтор через пару вопросов
    fresh(st={'task': 'choice', 'sess': 5, 'cardSay': 0})
    ev("startMode('day'); dayStartQs()"); pg.wait_for_timeout(600)
    ok(ev("dd.view") == 'q' and ev("dd.cur.phase") == 'ask', 'questions started')
    setq('wday', 'choice', 1)
    ok(ev("!!document.querySelector('#dayScreen .day-cal')") and 'посмотрите на календарь' in ev("document.getElementById('dayScreen').textContent"), 'step 1: calendar as a hint')
    ok(ev("document.querySelectorAll('#dayScreen .fp-choice').length") == 3, 'three options')
    ev("[...document.querySelectorAll('#dayScreen .fp-choice')].find(b=>b.textContent==='воскресенье').click()"); settle()
    ok(ev("dd.cur.res.ok") is True and ev("dayLv('wday')") == 2, 'right: step goes up to 2')
    pg.wait_for_timeout(1800)
    ok(ev("dd.i") == 2, 'next question by itself')
    setq('wday', 'choice', 2)
    ok(not ev("!!document.querySelector('#dayScreen .day-cal')"), 'step 2: no hint')
    ev("[...document.querySelectorAll('#dayScreen .fp-choice')].find(b=>b.textContent!=='воскресенье').click()"); pg.wait_for_timeout(300)
    t = ev("document.getElementById('dayScreen').textContent")
    ok(ev("dd.cur.phase") == 'shown' and 'Правильно так:Сегодня воскресенье.' in t.replace('\n', ''), 'mistake: the answer shown calmly')
    ok('Неверно' not in t and 'Неправильно' not in t, 'no «wrong!»')
    ok(ev("!!document.querySelector('#dayScreen .day-cal')"), 'calendar shown after a mistake')
    ok(ev("dayLv('wday')") == 0, 'step back to 0 (answer shown next time)')
    ok(ev("dd.reask.some(r=>r.id==='wday' && r.at===dd.i+2)"), 'asked again two questions later')
    ok(ev("((loadStats().ru.modes||{}).day||{}).words['воскресенье'].bad") >= 1, 'mistake in the mode statistics')
    ev("document.querySelector('#dayScreen .day-understood').click()"); pg.wait_for_timeout(200)
    ok(ev("dd.cur.phase") == 'done' and ev("!!document.querySelector('#dayScreen .day-next')"), '«Got it» → next button')
    seq = ev("(()=>{ const ids=[]; for(let i=0;i<3;i++){ dayNextQ(false); ids.push(dd.cur.id); } dayStop(); return ids; })()")
    ok('wday' in seq[1:], 'the missed question came back: ' + str(seq))
    # ступень 0: ответ показан, нужный вариант подсвечен
    setq('wday', 'choice', 0)
    ok('Ответ:' in ev("document.getElementById('dayScreen').textContent") and ev("document.querySelector('#dayScreen .fp-choice.day-hint').textContent") == 'воскресенье', 'step 0: answer shown, right option highlighted')
    # подсказка ступенями выключена — всегда без подсказки
    ev("daySetChange('ladder',0)"); ok(ev("dayLv('wday')") == 2, 'ladder off: no hints'); ev("daySetChange('ladder',1)")
    # итог
    ev("dd.i=5; dd.reask=[]; dd.okN=3; dd.total=5; dd.hard={'Сегодня воскресенье.':1}; dayNextQ(false)"); pg.wait_for_timeout(200)
    t = ev("document.getElementById('dayScreen').textContent")
    ok('Занятие закончено' in t and 'Верно: 3 из 5' in t and 'Сегодня воскресенье.' in t, 'summary')

    # ===== голосом: ошибка → повторить → верно
    fresh(st={'task': 'voice', 'sess': 0, 'cardSay': 0})
    ev("startMode('day'); dayStartQs()"); pg.wait_for_timeout(500)
    setq('date', 'voice', 2)
    ev("__srQueue.push({alts:['двадцать восьмое']}); document.querySelector('#dayScreen .day-mic').click()"); pg.wait_for_timeout(600)
    ok(ev("dd.cur.phase") == 'rep' and 'Повторите: 29' in ev("document.getElementById('dayScreen').textContent"), 'voice mistake: asked to repeat')
    ok(ev("document.querySelector('#dayScreen .nm-heard b').textContent") == '28', 'heard number shown: ' + ev("document.querySelector('#dayScreen .nm-heard b').textContent"))
    ok(ev("JSON.parse(localStorage.getItem('sr.misslog')).slice(-1)[0].m") == 'day', 'rejected answer in the log')
    ev("__srQueue.push({alts:['двадцать девятое']}); document.querySelector('#dayScreen .day-mic').click()"); settle(); pg.wait_for_timeout(200)
    ok(ev("dd.cur.phase") == 'done' and ev("dd.cur.res.ok") is True, 'repeated correctly')
    # «Я сказал верно»
    ev("dayNextQ(false)"); pg.wait_for_timeout(200); setq('month', 'voice', 2)
    ev("__srQueue.push({alts:['абракадабра']}); document.querySelector('#dayScreen .day-mic').click()"); pg.wait_for_timeout(600)
    ev("document.querySelector('#dayScreen .day-countok').click()"); settle()
    ok(ev("dd.cur.res.counted") is True and ev("dayLv('month')") == 2 and not ev("dd.reask.some(r=>r.id==='month')"), '«I said it correctly»: counted, no re-ask')
    # ошибка распознавания — без петли
    ev("dayNextQ(false)"); pg.wait_for_timeout(200); setq('wday', 'voice', 2)
    ev("__srQueue.push({error:'no-speech'}); document.querySelector('#dayScreen .day-mic').click()"); pg.wait_for_timeout(500)
    ok(ev("dd.cur.phase") == 'ask' and ev("!!dd.cur.res.err") and not ev("dd.listening"), 'recognition error: message, stays')
    # да / нет
    ev("dayNextQ(false)"); pg.wait_for_timeout(200); setq('wday', 'yesno', 2)
    truth = ev("dd.cur.q.ynTruth")
    ok(ev("document.querySelector('#dayScreen .day-q').textContent").startswith('Сегодня ') and ev("document.querySelectorAll('#dayScreen .fp-yn .fp-choice').length") == 2, 'yes/no statement with two buttons')
    ev(f"document.querySelector('#dayScreen .fp-choice.{'yes' if truth else 'no'}').click()"); settle()
    ok(ev("dd.cur.res.ok") is True, 'yes/no answered right')
    ev("dayNextQ(false)"); pg.wait_for_timeout(200); setq('wday', 'yesno', 2)
    truth = ev("dd.cur.q.ynTruth")
    ev(f"__srQueue.push({{alts:['{'да' if truth else 'нет'}']}}); document.querySelector('#dayScreen .day-micyn').click()"); settle()
    ok(ev("dd.cur.res.ok") is True, 'yes/no by voice')
    # по очереди
    ev("daySetChange('task','mix')")
    ms = ev("(()=>{ const m=[]; for(let i=0;i<3;i++){ dayNextQ(false); m.push(dd.cur.method); } dayStop(); return m; })()")
    ok(sorted(ms) == ['choice', 'voice', 'yesno'], 'mix: all three methods in turn: ' + str(ms))
    # микрофон сам
    ev("daySetChange('task','voice'); daySetChange('autoMic',1); __srQueue.push('hold'); dayNextQ(false)"); pg.wait_for_timeout(1500)
    ok(ev("dd.listening") is True, 'autoMic: microphone on after the question')
    ev("stopModeRec(); daySetChange('autoMic',0)"); pg.wait_for_timeout(200)

    # ===== мои события
    fresh(st={'cardSay': 0})
    ev("startMode('day')"); pg.wait_for_timeout(300)
    ev("document.querySelector('#dayScreen .day-evbtn').click()"); pg.wait_for_timeout(200)
    ok(ev("!!document.getElementById('dayEvText')"), 'events editor open')
    ev("document.getElementById('dayEvText').value='Сын приедет'; document.getElementById('dayEvKind').value='once'; document.getElementById('dayEvKind').onchange(); document.getElementById('dayEvDate').value='2026-12-05'; document.querySelector('#dayScreen .day-evadd').click()"); pg.wait_for_timeout(150)
    ev("document.getElementById('dayEvText').value='Врач'; document.getElementById('dayEvKind').value='week'; document.getElementById('dayEvKind').onchange(); document.getElementById('dayEvWday').value='2'; document.getElementById('dayEvTime').value='11:00'; document.querySelector('#dayScreen .day-evadd').click()"); pg.wait_for_timeout(150)
    ev("document.getElementById('dayEvText').value='Таблетки'; document.getElementById('dayEvKind').value='day'; document.getElementById('dayEvKind').onchange(); document.getElementById('dayEvTime').value='08:00'; document.querySelector('#dayScreen .day-evadd').click()"); pg.wait_for_timeout(150)
    ev("document.getElementById('dayEvText').value='День рождения внучки'; document.getElementById('dayEvKind').value='year'; document.getElementById('dayEvKind').onchange(); document.getElementById('dayEvDate').value='2020-12-01'; document.querySelector('#dayScreen .day-evadd').click()"); pg.wait_for_timeout(150)
    ev("document.getElementById('dayEvText').value='Старое'; document.getElementById('dayEvKind').value='once'; document.getElementById('dayEvKind').onchange(); document.getElementById('dayEvDate').value='2026-11-01'; document.querySelector('#dayScreen .day-evadd').click()"); pg.wait_for_timeout(150)
    evs = ev("dayEvLoad()")
    ok([e['k'] for e in evs] == ['once', 'week', 'day', 'year', 'once'] and evs[3]['d'] == '12-01' and evs[1]['tm'] == '11:00', 'events saved: ' + str(evs))
    ev("document.getElementById('dayEvText').value=''; document.querySelector('#dayScreen .day-evadd').click()"); pg.wait_for_timeout(150)
    ok(ev("dayEvLoad().length") == 5 and ev("!!document.querySelector('#dayScreen .day-evmsg')"), 'empty event rejected')
    items = ev("[...document.querySelectorAll('#dayScreen .day-evitem')].map(e=>e.textContent)")
    ok('Сын приедет — суббота, 5 декабря' in items[0] and 'вторник в 11:00' in items[1] and 'каждый день в 08:00' in items[2] and 'каждый год: 1 декабря' in items[3] and 'прошло' in items[4], 'list: ' + str(items))
    w = {i: ev(f"dayEvWhen(dayEvLoad()[{i}], dayNow())") for i in range(4)}
    ok(w[0]['x'] == 'в субботу' and w[1]['x'] == 'во вторник' and w[2]['x'].startswith('утром') and w[3]['x'] == 'во вторник', 'when: ' + str([w[i]['x'] for i in range(4)]))
    C = ev("dayCandidates()")
    ok(all(x in C for x in ['ev0w', 'ev0d', 'ev1w', 'ev2w', 'ev3w', 'ev3d', 'evtoday']) and 'ev4w' not in C and 'ev4d' not in C, 'event questions, past event skipped: ' + str(C))
    ok(ev("dayMakeQ('ev0w').text") == 'Когда — Сын приедет?' and ev("dayMakeQ('ev0d').x") == '6 дней' and ev("dayMakeQ('evtoday').x") == 'Таблетки в 08:00', 'event question texts')
    ok(ev("dayVoiceOk(dayMakeQ('ev0w'), ['в субботу'])") is True and ev("dayVoiceOk(dayMakeQ('evtoday'), ['таблетки'])") is True and ev("dayVoiceOk(dayMakeQ('ev0d'), ['шесть'])") is True, 'event answers by voice')
    ev("dayOpen()"); pg.wait_for_timeout(200)
    t = ev("document.querySelector('#dayScreen .day-card').textContent")
    ok('Сегодня: Таблетки в 08:00' in t and 'Завтра: Таблетки в 08:00' in t, 'card shows today and tomorrow events: ' + t)
    ok(ev("[...document.querySelectorAll('#dayScreen .day-cal-d.ev')].map(e=>e.textContent)") == ['1', '3', '10', '17', '24'], 'calendar: weekly events (Tuesdays) and the past event dotted')
    ev("dayHomeSync()"); ok('📌 Таблетки в 08:00' in ev("document.getElementById('modeDayDesc').textContent"), 'home card shows today event')
    ev("dd.view='ev'; dayRender()"); pg.wait_for_timeout(100)
    ev("document.querySelectorAll('#dayScreen .day-evdel')[4].click()"); pg.wait_for_timeout(150)
    ok(ev("dayEvLoad().length") == 4, 'event deleted')

    # ===== вопрос в других режимах
    ev("goHome(); daySetChange('pop', 2)")
    st = ev("dayPopState()")
    ok(st['day'] == '2026-11-29' and set(st['it'].keys()) == {'wday', 'date', 'part', 'month', 'evtoday'}, 'pop schedule created')
    ev("startMode('num')"); pg.wait_for_timeout(300)
    ev("(()=>{ const s=dayPopState(); Object.values(s.it).forEach(x=>x.due=Date.now()+3600000); s.it.wday.due=Date.now()-1000; dayPopSave(s); })(); dayPopLastAct=Date.now()-10000; stopModeRec(); nm.listening=false; speechSynthesis.cancel()")
    ev("dayPopTick()"); pg.wait_for_timeout(200)
    ok(ev("overlayOpen('dayPop')") and 'Какой сегодня день недели?' in ev("document.getElementById('dayPopBox').textContent"), 'question appears in another mode')
    ev("[...document.querySelectorAll('#dayPopBox .fp-choice')].find(b=>b.textContent==='воскресенье').click()"); pg.wait_for_timeout(300)
    s1 = ev("dayPopState().it.wday")
    ok(s1['s'] == 1 and 3.5 * 60000 < s1['due'] - ev("Date.now()") <= 4 * 60000 + 1000, 'right: next time later (4 min): ' + str(s1))
    pg.wait_for_timeout(1900)
    ok(not ev("overlayOpen('dayPop')"), 'closes by itself after a right answer')
    ok(ev("((loadStats().ru.modes||{}).day||{}).words['воскресенье'].ok") >= 1 and not ev("(((loadStats().ru.modes||{}).num||{}).words||{})['воскресенье']"), 'counted in the day mode statistics, not in numbers')
    ev("(()=>{ const s=dayPopState(); s.it.wday.due=Date.now()-1000; dayPopSave(s); })(); dayPopLastAct=Date.now()-10000; dayPopTick()"); pg.wait_for_timeout(200)
    ev("[...document.querySelectorAll('#dayPopBox .fp-choice')].find(b=>b.textContent!=='воскресенье').click()"); pg.wait_for_timeout(300)
    ok(ev("dayPopState().it.wday.s") == 0 and 'Правильно так' in ev("document.getElementById('dayPopBox').textContent") and ev("!!document.querySelector('#dayPopBox .day-popok')"), 'wrong: answer shown, interval back to the start')
    ev("document.querySelector('#dayPopBox .day-popok').click()"); pg.wait_for_timeout(150)
    ok(not ev("overlayOpen('dayPop')"), 'closed with «Got it»')
    # не мешает
    ev("(()=>{ const s=dayPopState(); s.it.wday.due=Date.now()-1000; dayPopSave(s); })(); dayPopLastAct=Date.now()-10000; __srQueue.push('hold'); nmMic()"); pg.wait_for_timeout(200)
    ev("dayPopTick()"); ok(not ev("overlayOpen('dayPop')"), 'not while the microphone is on'); ev("stopModeRec()"); pg.wait_for_timeout(200)
    ev("dayPopLastAct=Date.now(); dayPopTick()"); ok(not ev("overlayOpen('dayPop')"), 'not right after a tap')
    ev("goHome(); dayPopLastAct=Date.now()-10000; dayPopTick()"); ok(not ev("overlayOpen('dayPop')"), 'not on the start screen')
    ev("startMode('num'); dayPopLastAct=Date.now()-10000; stopModeRec(); speechSynthesis.cancel(); dayPopTick()"); pg.wait_for_timeout(200)
    ok(ev("overlayOpen('dayPop')"), 'due again')
    ev("appBack()"); pg.wait_for_timeout(150)
    ok(not ev("overlayOpen('dayPop')"), 'Back closes the question')
    ev("window.__dayNow = new Date(2026, 10, 30, 9, 0, 0).getTime(); window.__dayNowSet = Date.now()")
    ok(ev("dayPopFresh().day") == '2026-11-30' and ev("dayPopState().it.wday.s") == 0, 'new day: intervals start again')
    ev("window.__dayNow = new Date(2026, 10, 29, 9, 40, 0).getTime(); window.__dayNowSet = Date.now(); daySetChange('pop', 0)")
    ev("(()=>{ const s=dayPopState(); s.it={wday:{s:0,due:0}}; dayPopSave(s); })(); dayPopLastAct=Date.now()-10000; dayPopTick()"); pg.wait_for_timeout(100)
    ok(not ev("overlayOpen('dayPop')"), 'setting off: never')
    ev("goHome()")

    # ===== настройки, справка, обучение, статистика
    ev("openSettings(); settShow('day')"); pg.wait_for_timeout(150)
    groups = ev("[...document.querySelectorAll('#settingsPanel .sg')].map(g=>g.dataset.g)")
    ok(groups.index('day') == groups.index('touch') + 1, 'settings group after «Control and taps»: ' + str(groups[:4]))
    ok(ev("document.querySelectorAll('#daySettBox select').length") == 5 and ev("document.querySelectorAll('#daySettBox input[type=checkbox]').length") == 18, 'settings: 5 lists, 18 checkboxes')
    ev("closeSettings(); localStorage.setItem('sr.day.set', JSON.stringify({q:{wday:0,date:0,month:0,year:0,part:0,season:0,rel:0,time:0,ev:0}}))")
    ok(ev("daySet().q.wday") == 1 and ev("dayCandidates()") == ['wday'], 'nothing chosen: still asks the day of the week')
    ok(ev("HELP_KEYS.length") == 52 and ev("HELP_KEYS[0]") == 'm_day' and ev("HELP_KEYS.includes('s_day')"), 'help keys')
    for L in ('ru', 'uk', 'en'):
        ok(ev(f"helpParse('{L}').items.length") == 52, f'{L}: 52 help items')
        ok(ev(f"helpParse('{L}').items[0].title").startswith('📅'), f'{L}: first help item is the day mode')
        ok(ev(f"[1,2,3,4].every(i => TOUR_T['{L}']['day'+i])"), f'{L}: tutorial texts')
    ok(ev("TOUR_STEPS.day.length") == 4 and ev("STAT_TABS[1]") == 'day' and ev("statTabName('day')") == '📅 Какой сегодня день', 'tutorial, stats tab')
    ok(ev("HELP_MODE.day[0]") == 'm_day', 'mode help')
    # язык
    ev("localStorage.setItem('app_lang','uk')"); pg.reload(); pg.wait_for_timeout(400)
    ok(ev("document.getElementById('modeDayTitle').textContent") == '📅 Який сьогодні день' and 'Неділя' in ev("document.getElementById('modeDayDesc').textContent") and '29 листопада 2026' in ev("document.getElementById('modeDayDesc').textContent"), 'uk home card')
    ok(ev("dayVoiceOk(dayMakeQ('date'), ['двадцять дев’яте'])") is True and ev("dayVoiceOk(dayMakeQ('wday'), ['у неділю'])") is True and ev("dayVoiceOk(dayMakeQ('year'), ['дві тисячі двадцять шостий'])") is True, 'uk voice answers')
    ok(ev("dayMakeQ('yest').answer") == 'Учора була субота.', 'uk answer sentence')
    ev("localStorage.setItem('app_lang','en')"); pg.reload(); pg.wait_for_timeout(400)
    ok(ev("dayMakeQ('date').answer") == 'Today is November 29.' and ev("dayVoiceOk(dayMakeQ('date'), ['twenty ninth'])") is True and ev("dayVoiceOk(dayMakeQ('wday'), ['Sunday'])") is True, 'en')
    ok(not errs, 'no page errors: ' + str(errs))
    ctx.close()

    # ===== вёрстка и тёмная тема: 360/313/277/240 × ru/uk/en
    GEO = r"""(sel => {
      const vw = document.documentElement.clientWidth, out = [];
      document.querySelectorAll(sel).forEach(e => {
        if (!e.offsetParent) return;
        const r = e.getBoundingClientRect();
        if (r.right > vw + 1 || r.left < -1) out.push('OUT ' + (e.id || e.className) + ' ' + Math.round(r.right));
        if (e.tagName === 'BUTTON' && e.scrollWidth > e.clientWidth + 2) out.push('TEXT ' + e.className + ' «' + e.textContent.slice(0, 20) + '»');
        if (e.tagName === 'BUTTON' && r.height < 40 && !e.closest('.day-cal')) out.push('SMALL ' + e.className + ' ' + Math.round(r.height));
      });
      const wd = document.querySelector('#dayScreen .day-wd'); if (wd && wd.offsetParent && wd.scrollWidth > wd.clientWidth + 1) out.push('WEEKDAY CUT');
      if (document.documentElement.scrollWidth > vw + 1) out.push('HSCROLL');
      document.querySelectorAll('#dayScreen .day-card, #dayScreen .fp-choice, #dayScreen input, #dayScreen select, #dayPop .help-panel, .mode-card.day-home').forEach(e => {
        if (!e.offsetParent) return;
        const bg = getComputedStyle(e).backgroundColor.match(/[\d.]+/g).map(Number);
        const a = bg.length > 3 ? bg[3] : 1, l = 0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2];
        if (a > 0.3 && l > 110) out.push('LIGHT BG ' + (e.id || e.className) + ' ' + bg);
      });
      return out;
    })"""
    EVS = json.dumps([{'t': 'Сын приедет в гости', 'k': 'once', 'd': '2026-12-05', 'tm': ''}, {'t': 'Врач', 'k': 'week', 'd': '2', 'tm': '11:00'}, {'t': 'Таблетки от давления', 'k': 'day', 'd': '', 'tm': '08:00'}], ensure_ascii=False)
    for lang in ('ru', 'uk', 'en'):
        for z in (1.0, 1.15, 1.3, 1.5):
            W, Hh = round(360 / z), round(640 / z)
            c2 = b.new_context(viewport={'width': W, 'height': Hh})
            c2.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
            c2.add_init_script(MOCK); c2.add_init_script(NOW)
            p2 = c2.new_page(); e2 = []; p2.on('pageerror', lambda e: e2.append(str(e)))
            p2.goto(URL); p2.wait_for_timeout(250)
            p2.evaluate(f"localStorage.setItem('app_lang','{lang}'); localStorage.setItem('sr.tour.offer','0'); localStorage.setItem('sr.brw.seen','-'); localStorage.setItem('app_theme','dark'); localStorage.setItem('sr.day.set', JSON.stringify({{cardSay:0, cardRep:1}})); localStorage.setItem('sr.day.ev', {json.dumps(EVS)})")
            p2.reload(); p2.wait_for_timeout(450)
            tag = f'{lang} {W}x{Hh}'
            scenes = [
                ('home', "goHome()", '#modeSelect *'),
                ('card', "startMode('day')", '#dayScreen *'),
                ('q-choice', "dayStartQs(); dayStop(); dd.cur.id='wday'; dd.cur.q=dayMakeQ('wday'); dd.cur.method='choice'; dd.cur.lv=1; dayRender()", '#dayScreen *'),
                ('q-long', "dayStop(); dd.cur.id='ev0w'; dd.cur.q=dayMakeQ('ev0w'); dd.cur.method='choice'; dd.cur.lv=0; dayRender()", '#dayScreen *'),
                ('q-yesno', "dd.cur.id='yest'; dd.cur.q=dayMakeQ('yest'); dd.cur.method='yesno'; dd.cur.lv=2; dayRender()", '#dayScreen *'),
                ('q-voice-rep', "dd.cur.id='date'; dd.cur.q=dayMakeQ('date'); dd.cur.method='voice'; dd.cur.lv=2; dd.cur.phase='rep'; dd.cur.cueOn=true; dd.cur.res={ok:false, heard:'двадцать восьмое число', viaVoice:true}; dayRender()", '#dayScreen *'),
                ('summary', "dd.summary=true; dd.okN=3; dd.total=5; dd.hard={'Сегодня воскресенье.':1,'Сейчас ноябрь.':1}; dayRender()", '#dayScreen *'),
                ('events', "dd.summary=false; dd.view='ev'; dd.msg='x'; dayRender()", '#dayScreen *'),
                ('popup', "startMode('num'); stopModeRec(); dayPopShow('month')", '#dayPop *'),
                ('settings', "dayPopClose(); openSettings(); settShow('day')", '#daySettBox *'),
            ]
            for name, js, sel in scenes:
                p2.evaluate("document.documentElement.setAttribute('data-theme','dark');" + js); p2.wait_for_timeout(250)
                g = p2.evaluate(GEO, sel)
                ok(not g, f'{tag} {name}: layout ' + str(g[:4]))
                if name == 'q-choice':
                    vis = p2.evaluate("(()=>{const r=[...document.querySelectorAll('#dayScreen .fp-choice')].pop().getBoundingClientRect(); return r.bottom <= innerHeight*2.2})()")
                    ok(vis, f'{tag} q-choice: options close to the question')
                if name == 'q-yesno':
                    vis = p2.evaluate("(()=>{ window.scrollTo(0,0); const r=document.querySelector('#dayScreen .fp-choice.no').getBoundingClientRect(); return r.bottom <= innerHeight + 1 })()")
                    ok(vis, f'{tag} q-yesno: both buttons visible without scrolling')
            ok(not e2, f'{tag}: no page errors ' + str(e2))
            c2.close()
    b.close()
srv.shutdown()
print(f"{n - len(fails)}/{n} passed")
sys.exit(1 if fails else 0)
