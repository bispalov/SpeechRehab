# v101: перетаскивание слова в собранной фразе «Подсказки по сказанному» сохраняет новый порядок (из Govorim v83):
# перестановка узла снимала захват указателя, pointerup уходил соседнему слову, порядок не сохранялся. Настоящие касания через CDP.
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

def touch(cdp, t, pts):
    cdp.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(pts)]})

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    ctx.add_init_script(MOCK)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(300)
    ev = pg.evaluate
    ev("localStorage.setItem('app_lang','ru'); localStorage.setItem('sr.tour.offer','0'); localStorage.setItem('sr.brw.seen','-')")
    pg.reload(); pg.wait_for_timeout(600)
    cdp = ctx.new_cdp_session(pg)
    CHIPS = "[...document.querySelectorAll('#hearSug .hchips .chip[data-i]')].map(c => c.textContent.replace(/[ ?✕]+$/, ''))"
    def fill():
        ev("startMode('hear')"); pg.wait_for_timeout(400)
        ev("__srQueue.push({final:['мама хочет пить чай']}); [...document.querySelectorAll('#hearScreen button')].find(b => b.textContent.includes('Говорить')).click()")
        pg.wait_for_timeout(1500)
        return ev(CHIPS)
    def rect(i):
        return ev(f"(() => {{ const c = document.querySelectorAll('#hearSug .hchips .chip[data-i]')[{i}]; c.scrollIntoView({{block:'center'}}); const r = c.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }})()")

    words = fill()
    ok(words == ['мама', 'хочет', 'пить', 'чай'], 'phrase built from speech: ' + str(words))
    # первое слово удержанием «берётся» и тянется за правый край третьего
    r0 = rect(0); pg.wait_for_timeout(300); r0 = rect(0); r2 = rect(2)
    x0, y0 = r0[0] + r0[2] / 2, r0[1] + r0[3] / 2
    x1, y1 = r2[0] + r2[2] - 4, r2[1] + r2[3] / 2
    touch(cdp, 'touchStart', [(x0, y0)]); pg.wait_for_timeout(650)
    ok(ev("!!document.querySelector('#hearSug .hchips .chip.drag')"), 'holding takes the word (.drag)')
    for k in range(1, 13):
        touch(cdp, 'touchMove', [(x0 + (x1 - x0) * k / 12, y0 + (y1 - y0) * k / 12)]); pg.wait_for_timeout(30)
    touch(cdp, 'touchEnd', []); pg.wait_for_timeout(700)
    ev("HP.refresh()"); pg.wait_for_timeout(300)   # перерисовать из сохранённого порядка: без исправления слова возвращались на места
    after = ev(CHIPS)
    ok(after != words and sorted(after) == sorted(words), 'new order is kept after release: ' + str(after))
    ok(after.index('мама') > 0, '«мама» moved to the right')
    ok(not ev("!!document.querySelector('#hearSug .hchips .chip.drag')"), 'word released (no .drag left)')
    # короткое касание по-прежнему убирает слово (у неотмеченного «?» слова)
    i = next(k for k, w in enumerate(after) if w in ('пить', 'чай'))
    r = rect(i); pg.wait_for_timeout(200); r = rect(i)
    touch(cdp, 'touchStart', [(r[0] + r[2] / 2, r[1] + r[3] / 2)]); pg.wait_for_timeout(60); touch(cdp, 'touchEnd', []); pg.wait_for_timeout(600)
    left = ev(CHIPS)
    ok(len(left) == 3 and after[i] not in left, 'a short tap still removes the word: ' + str(left))
    # прокрутка пальцем по словам (без удержания) — не перетаскивание
    before = ev(CHIPS)
    r = rect(0); pg.wait_for_timeout(200); r = rect(0)
    touch(cdp, 'touchStart', [(r[0] + r[2] / 2, r[1] + r[3] / 2)])
    for k in range(1, 8): touch(cdp, 'touchMove', [(r[0] + r[2] / 2, r[1] + r[3] / 2 - 25 * k)]); pg.wait_for_timeout(16)
    touch(cdp, 'touchEnd', []); pg.wait_for_timeout(600)
    ok(ev(CHIPS) == before, 'a quick vertical swipe scrolls and does not move or remove words')
    ok(not errs, 'no page errors: ' + str(errs[:3]))
    b.close()

print('\n%d/%d' % (n - len(fails), n))
sys.exit(1 if fails else 0)
