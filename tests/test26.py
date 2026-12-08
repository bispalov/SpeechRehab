# v97: распознавание без окончательного результата (жалоба: «сто» в 🧩 — никакой реакции).
# Chrome на Android на коротких словах иногда присылает только промежуточный результат, событие nomatch или просто конец.
import threading, http.server, functools, json, sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sr_site import make_root
ROOT = make_root()
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
class Q(http.server.ThreadingHTTPServer): pass
H.log_message = lambda *a: None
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
    ev("document.getElementById('timerEnabled').checked=false; toggleTimerFeature(); startMode('full')"); pg.wait_for_timeout(400)
    # слово «сто» как задание
    ev("targetWordClean='сто'; targetWordSyllables='сто'; speechPassed=false; speechAttempts=0; try{updateNextLock()}catch(e){}")
    box = lambda: ev("document.getElementById('speechResultBox').innerText")
    last = lambda: ev("(JSON.parse(localStorage.getItem('sr.misslog')||'[]')).slice(-1)[0] || null")
    def say(job, wait=400):
        ev(f"document.getElementById('speechResultBox').innerText=''; __srQueue.push({json.dumps(job, ensure_ascii=False)}); toggleRecording()"); pg.wait_for_timeout(wait)

    # ===== 🧩 полный тренажёр
    say({'final': ['сто']})
    ok('верно' in box().lower() or 'правильно' in box().lower(), 'final «сто» accepted as before: ' + box())
    ok(ev("__srInterim.slice(-1)[0]") is True, 'interim results are now requested')
    ev("speechPassed=false; speechAttempts=0")
    say({'final': ['100']})
    ok('верно' in box().lower() or 'правильно' in box().lower(), '«100» accepted: ' + box())
    ev("speechPassed=false; speechAttempts=0")
    say({'interim': 'сто'})
    ok('верно' in box().lower() or 'правильно' in box().lower(), 'only an intermediate result «сто», then end: accepted (was: no reaction): ' + box())
    ev("speechPassed=false; speechAttempts=0")
    say({'nomatch': ['сто', 'стоп']})
    ok('верно' in box().lower() or 'правильно' in box().lower(), 'nomatch with alternatives: accepted: ' + box())
    ev("speechPassed=false; speechAttempts=0; localStorage.removeItem('sr.misslog')")
    a0 = ev("speechAttempts")
    say({'nothing': 1})
    ok('Не удалось разобрать слово' in box(), 'nothing at all: message instead of silence: ' + box())
    e = last()
    ok(e and e['err'] == 'no-result' and e['w'] == 'сто', 'written to the log as no-result: ' + str(e))
    ok(ev("speechAttempts") == a0 + 1, 'counted as an attempt (Next unlocks after 3)')
    ok(ev("isRecording") is False and ev("document.getElementById('recordBtn').innerText") == ev("i18n.ru.recordBtnStart"), 'button back to «record»')
    say({'interim': 'стол'})
    e = last()
    ok('Вы сказали' in box() and 'стол' in box() and e and e.get('how') == 'interim' and e['a'] == ['стол'], 'wrong intermediate word: shown, log says via interim: ' + str(e))
    ok('via: interim' in ev("mlText()"), 'copy for the developer includes «via: interim»')
    say({'error': 'no-speech'})
    ok(box() == ev("mt().noSpeech"), 'no-speech error: old message, only once')
    say({'error': 'network'})
    ok(box() == ev("mt().needNet") and last()['err'] == 'network', 'network error: message, not overwritten by «could not make out»')
    # нажали «стоп» сами
    ev("document.getElementById('speechResultBox').innerText=''; __srQueue.push('hold'); toggleRecording()"); pg.wait_for_timeout(200)
    ev("toggleRecording()"); pg.wait_for_timeout(200)
    ok('Не удалось разобрать слово' in box() and ev("isRecording") is False, 'stopped by hand before speaking: message, not stuck')
    # verdict after final then end: no extra message
    ev("speechPassed=false; speechAttempts=0")
    say({'final': ['сто']})
    ok('Не удалось' not in box(), 'final result: no «could not make out» afterwards')

    # ===== другие режимы (recognizeOnce): 👂, 📖, 🔟, 💬, 📅
    ev("goHome(); startMode('num'); nmStop(); nm.cur.n=100; nm.cur.ctx=null; nmRender()"); pg.wait_for_timeout(200)
    ev("__srQueue.push({interim:'сто'}); nmMic()"); pg.wait_for_timeout(500)
    ok(ev("nm.cur.res && nm.cur.res.ok") is True, 'numbers: intermediate «сто» accepted')
    ev("nmNext(); nmStop(); nm.cur.n=100; nm.cur.ctx=null; nmRender(); __srQueue.push({nothing:1}); nmMic()"); pg.wait_for_timeout(500)
    ok(ev("nm.cur.res && nm.cur.res.err") == ev("mt().noResult"), 'numbers: nothing → «could not make out»')
    res = ev("new Promise(r => { __srQueue.push({nomatch:['сто']}); recognizeOnce(null, x => r(x)); })")
    ok(res.get('transcript') == 'сто' and res.get('how') == 'nomatch', 'recognizeOnce: nomatch alternatives used: ' + str(res))
    res = ev("new Promise(r => { __srQueue.push({final:['сто']}); recognizeOnce(null, x => r(x)); })")
    ok(res.get('transcript') == 'сто' and res.get('how') == 'final', 'recognizeOnce: final as before')
    res = ev("new Promise(r => { __srQueue.push({error:'no-speech'}); recognizeOnce(null, x => r(x)); })")
    ok(res.get('error') == 'no-speech', 'recognizeOnce: no-speech error as before')
    res = ev("new Promise(r => { __srQueue.push('hold'); recognizeOnce(null, x => r(x)); setTimeout(()=>stopModeRec(), 100); })")
    ok(res.get('error') == 'aborted', 'recognizeOnce: cancelled → aborted (no message)')

    # ===== 🔢 «По одному слову»: промежуточный текст как запасной
    ev("goHome(); startMode('ser')"); pg.wait_for_timeout(300)
    ok(ev("typeof serStepListen") == 'function', 'series: step listener present')
    for L, txt in (('uk', 'Не вдалося розібрати слово'), ('en', 'could not be made out')):
        ev(f"localStorage.setItem('app_lang','{L}')"); pg.reload(); pg.wait_for_timeout(400)
        ok(txt in ev("recErrorText('no-result')"), f'{L}: message text')
    ok(not errs, 'no page errors: ' + str(errs))
    b.close()
srv.shutdown()
print(f"{n - len(fails)}/{n} passed")
sys.exit(1 if fails else 0)
