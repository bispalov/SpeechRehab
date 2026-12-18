# v100: окно не масштабируется двумя пальцами и двойным касанием (viewport user-scalable=no + html { touch-action: pan-x pan-y }),
# прокрутка остаётся; проверка настоящими жестами через CDP (Input.synthesizePinchGesture / synthesizeScrollGesture / synthesizeTapGesture).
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

def page(b, url, w=360, h=640):
    ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    ctx.add_init_script(MOCK)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url); pg.wait_for_timeout(300)
    pg.evaluate("localStorage.setItem('app_lang','ru'); localStorage.setItem('sr.tour.offer','0'); localStorage.setItem('sr.brw.seen','-')")
    pg.reload(); pg.wait_for_timeout(600)
    cdp = ctx.new_cdp_session(pg)
    return ctx, pg, errs, cdp

# настоящие касания через CDP (Input.dispatchTouchEvent) — проходят весь путь обработки жестов браузера
def touch(pg, cdp, t, pts):
    cdp.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(pts)]})
def drag(pg, cdp, x, y, dy, steps=10):
    touch(pg, cdp, 'touchStart', [(x, y)])
    for k in range(1, steps + 1): touch(pg, cdp, 'touchMove', [(x, y + dy * k / steps)]); pg.wait_for_timeout(16)
    touch(pg, cdp, 'touchEnd', []); pg.wait_for_timeout(600)
def pinch(pg, cdp, x=180, y=300):
    touch(pg, cdp, 'touchStart', [(x - 30, y), (x + 30, y)])
    for k in range(1, 15): touch(pg, cdp, 'touchMove', [(x - 30 - 8 * k, y), (x + 30 + 8 * k, y)]); pg.wait_for_timeout(16)
    touch(pg, cdp, 'touchEnd', []); pg.wait_for_timeout(600)
def tap(pg, cdp, x, y):
    touch(pg, cdp, 'touchStart', [(x, y)]); pg.wait_for_timeout(30); touch(pg, cdp, 'touchEnd', [])
def scale(pg): return pg.evaluate("visualViewport.scale")

with sync_playwright() as p:
    b = p.chromium.launch()
    # контроль: без ограничения тот же щипок увеличивает — значит, проверка ниже настоящая
    src = open(os.path.join(ROOT, 'SpeechRehab', 'index.html'), encoding='utf-8').read()
    ctl = src.replace(', maximum-scale=1, user-scalable=no', '').replace('html { touch-action: pan-x pan-y; }', '')
    ok(ctl != src, 'control copy built')
    open(os.path.join(ROOT, 'SpeechRehab', 'zoomctl.html'), 'w', encoding='utf-8').write(ctl)
    ctx, pg, errs, cdp = page(b, URL.replace('index.html', 'zoomctl.html'))
    pinch(pg, cdp)
    ctl_scale = scale(pg)
    ok(ctl_scale > 1.3, 'control without the restriction: pinch zooms (%.2f)' % ctl_scale)
    ctx.close()

    ctx, pg, errs, cdp = page(b, URL)
    ev = pg.evaluate
    vp = ev("document.querySelector('meta[name=viewport]').content")
    ok('user-scalable=no' in vp and 'maximum-scale=1' in vp and 'width=device-width' in vp and 'initial-scale=1' in vp, 'viewport: ' + vp)
    ok(ev("getComputedStyle(document.documentElement).touchAction") == 'pan-x pan-y', 'html touch-action: pan-x pan-y')
    pinch(pg, cdp)
    ok(abs(scale(pg) - 1) < 0.01, 'pinch does not zoom (%.2f)' % scale(pg))
    ev("scrollTo(0,0)"); pg.wait_for_timeout(100)
    tap(pg, cdp, 180, 620); pg.wait_for_timeout(120); tap(pg, cdp, 180, 620); pg.wait_for_timeout(600)
    ok(abs(scale(pg) - 1) < 0.01, 'double tap does not zoom')
    # прокрутка пальцем
    ev("goHome(); scrollTo(0,0)"); pg.wait_for_timeout(200)
    ok(ev("document.documentElement.scrollHeight > innerHeight + 200"), 'start screen is longer than the window')
    drag(pg, cdp, 180, 520, -350)
    ok(ev("scrollY") > 150, 'finger scroll on the start screen: scrollY %d' % ev("scrollY"))
    y0 = ev("scrollY"); drag(pg, cdp, 180, 200, 350)
    ok(ev("scrollY") < y0 - 150, 'finger scroll back up: %d → %d' % (y0, ev("scrollY")))
    ev("startMode('full')"); pg.wait_for_timeout(400); ev("scrollTo(0,0)")
    long_full = ev("document.documentElement.scrollHeight > innerHeight + 150")
    drag(pg, cdp, 180, 520, -300)
    ok(ev("scrollY") > 100 or not long_full, 'finger scroll in the full trainer: scrollY %d' % ev("scrollY"))
    ev("goHome(); openSettings()"); pg.wait_for_timeout(300)
    box = ev("""(() => { const e = [...document.querySelectorAll('*')].find(e => { const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 50 && e.offsetParent; });
       if (!e) return null; window.__sc = e; e.scrollTop = 0; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, Math.min(innerHeight - 40, r.top + r.height * 0.7)]; })()""")
    if box:
        drag(pg, cdp, box[0], box[1], -250)
        ok(ev("__sc.scrollTop") > 80, 'finger scroll inside the settings window: %d' % ev("__sc.scrollTop"))
    else: ok(False, 'settings window has a scrollable area')
    ev("closeSettings()"); pg.wait_for_timeout(200)
    # обычное касание по-прежнему нажимает
    r = ev("(() => { scrollTo(0,0); const c = document.querySelector('.mode-card[data-m=num]'); c.scrollIntoView({block:'center'}); const b = c.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; })()")
    pg.wait_for_timeout(300); tap(pg, cdp, r[0], r[1]); pg.wait_for_timeout(600)
    ok(ev("screenName") == 'num', 'a tap still opens a mode (%s)' % ev("screenName"))
    pinch(pg, cdp, 180, 400)
    ok(abs(scale(pg) - 1) < 0.01, 'inside a mode pinch does not zoom either')
    ok(not errs, 'no page errors: ' + str(errs[:3]))
    b.close()

print('\n%d/%d' % (n - len(fails), n))
sys.exit(1 if fails else 0)
