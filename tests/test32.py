# v105: тёмная тема — ни одного светлого блока с тёмным текстом. Для каждого правила CSS с фоном или цветом текста создаётся элемент,
# измеряются яркость фона и контраст; то же — на настоящих экранах с ответами «верно», «ещё раз», подсказкой, отдыхом. Светлая тема не изменилась
import os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sr_site import autoyes, sopen, sclose, setv, yes, make_root, serve
srv, URL = serve(make_root())
fails = []; n = 0
def ok(cond, name):
    global n; n += 1
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond: fails.append(name)
SCAN = r"""()=>{const P=c=>{const m=c.match(/[\d.]+/g).map(Number);return [m[0],m[1],m[2],m[3]===undefined?1:m[3]]};
const lum=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])};
const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1);
const out=new Map();const st=document.createElement('style');st.textContent='*{transition:none!important;animation:none!important}';document.head.append(st);
const walk=rs=>{for(const r of rs){if(r.cssRules&&r.type!==1&&r.type!==7){walk(r.cssRules);continue}if(!r.selectorText||r.selectorText==='.st-bar i')continue;const s=r.style;
if(!(s.background||s.backgroundColor||s.backgroundImage||s.color))continue;
for(let sel of r.selectorText.split(/,(?![^(]*\))/)){sel=sel.trim();if(/^(:root|html|\[data-theme="?(dark|light)"?\]$)|::/.test(sel)&&/::|^(:root|html)$/.test(sel))continue;if(/data-theme="light"|:root:not/.test(sel))continue;
const core=sel.replace(/\[data-theme="?dark"?\]\s*/,'').replace(/:(hover|active|focus|focus-visible|disabled|checked|first-child|last-child|not\([^)]*\)|has\([^)]*\)|is\([^)]*\)|nth-child\([^)]*\))/g,'');
const parts=core.split(/\s*[>+~\s]\s*/).filter(Boolean);let par=document.body,top=null,el=null;
try{for(const q of parts){if(/^(body|html)/.test(q))continue;const tag=(q.match(/^[a-z][a-z0-9]*/i)||['div'])[0];el=document.createElement(tag);const id=q.match(/#([\w-]+)/);if(id)el.id=id[1];(q.match(/\.[\w-]+/g)||[]).forEach(c=>el.classList.add(c.slice(1)));(q.match(/\[([\w-]+)(?:="?([^"\]]*)"?)?\]/g)||[]).forEach(a=>{const m=a.match(/\[([\w-]+)(?:="?([^"\]]*)"?)?\]/);el.setAttribute(m[1],m[2]||'')});if(!top)top=el;par.append(el);par=el}}catch(e){continue}
if(!el)continue;
const chain=[];for(let e=el;e;e=e.parentElement)chain.unshift(e);let bg=[255,255,255,1];for(const e of chain){const c=getComputedStyle(e);const g=c.backgroundImage.match(/gradient/)?[...c.backgroundImage.matchAll(/rgba?\([^)]*\)/g)].map(m=>P(m[0])):[];if(g.length)bg=over(g.sort((a,b)=>lum(b)-lum(a))[0],bg);else bg=over(P(c.backgroundColor),bg)}
const c=getComputedStyle(el),fg=over(P(c.color),bg),a=lum(bg),b=lum(fg),cr=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
if(a>.3||cr<4.5)out.set(core,[a.toFixed(2),cr.toFixed(1),bg.slice(0,3).map(Math.round).join(),fg.slice(0,3).map(Math.round).join(),parseFloat(c.fontSize)]);top.remove()}}};
for(const s of document.styleSheets)walk(s.cssRules);st.remove();return [...out]}"""
# видимые элементы со своим фоном: яркость фона
LIGHT = r"""()=>{const l=c=>{const m=c.match(/[\d.]+/g).map(Number);if(m[3]!==undefined&&m[3]<.5)return 0;const f=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4};return .2126*f(m[0])+.7152*f(m[1])+.0722*f(m[2])};
return [...document.body.querySelectorAll('*')].filter(e=>e.getClientRects().length&&l(getComputedStyle(e).backgroundColor)>.3).map(e=>(e.id||e.className||e.tagName)+' '+getComputedStyle(e).backgroundColor).slice(0,5)}"""
BOX = "(t=>{const b=document.getElementById('speechResultBox');b.className='speech-result-box '+t;b.textContent='Слово';const c=getComputedStyle(b);return [c.backgroundColor,c.color]})"
SCENES = [('home', "goHome()"), ('full', "startMode('full')"), ('hint', "document.getElementById('hintBox').style.display='block';document.getElementById('hintBox').textContent='К…'"),
  ('praise', "showFeedback('praise')"), ('retry', "showFeedback('retry')"), ('correct', BOX + "('correct')"), ('incorrect', BOX + "('incorrect')"), ('info', BOX + "('info')"), ('rest', "startRestNow()"),
  ('listen', "goHome();startMode('listen')"), ('letters', "renderListenStep(3)"), ('read', "goHome();startMode('read')"), ('num', "goHome();startMode('num')"), ('fph', "goHome();startMode('fph')"), ('wr', "goHome();startMode('wr')"),
  ('quiz', "goHome();startMode('quiz')"), ('abc', "goHome();startMode('abc')"), ('hear', "goHome();startMode('hear')"), ('phr', "goHome();startMode('phr')"), ('ser', "goHome();startMode('ser')"), ('day', "goHome();startMode('day')"),
  ('home again', "goHome()"), ('settings', "openSettings()"), ('stats', "closeSettings();openStats()"), ('dict', "closeStats();openDict()"), ('help', "closeDict();openHelp()")]
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def page(theme, lang='ru'):
        c = b.new_context(viewport={'width': 360, 'height': 740})
        c.add_init_script("localStorage.setItem('sr.tour.offer','0');localStorage.setItem('sr.brw.seen','-');localStorage.setItem('app_lang','%s');localStorage.setItem('app_theme','%s');speechSynthesis.speak=()=>{};class F{start(){}stop(){}abort(){}};window.SpeechRecognition=window.webkitSpeechRecognition=F;Object.defineProperty(navigator,'serviceWorker',{get(){return {register:()=>Promise.reject(new Error('x')),addEventListener(){}}}});" % (lang, theme))
        pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(URL); pg.wait_for_timeout(500); return c, pg
    c, pg = page('dark')
    r = pg.evaluate(SCAN); ok(not r, 'dark: every rule has a dark background and contrast >= 4.5 ' + str(r[:5]))
    ok(pg.evaluate("getComputedStyle(document.documentElement).colorScheme") == 'dark', 'dark: system controls are dark too')
    for name, js in SCENES:
        pg.evaluate(js + ';0'); pg.wait_for_timeout(250); q = pg.evaluate(LIGHT); ok(not q, f'dark {name}: no light blocks ' + str(q))
    pg.evaluate("closeHelp();themeSet('light')"); ok(pg.evaluate("getComputedStyle(document.documentElement).colorScheme") == 'light', 'theme switch: light')
    c.close()
    c, pg = page('light'); pg.evaluate("startMode('full')")
    for t, want in (('correct', ['rgb(205, 218, 198)', 'rgb(6, 64, 31)']), ('incorrect', ['rgb(234, 205, 196)', 'rgb(110, 13, 5)']), ('info', ['rgb(229, 224, 212)', 'rgb(11, 15, 19)'])):
        ok(pg.evaluate(BOX + f"('{t}')") == want, f'light {t}: sand palette (v108)')
    c.close(); ok(not errs, 'no page errors ' + str(errs[:3])); b.close()
srv.shutdown()
print(f"{n - len(fails)}/{n} passed")
sys.exit(1 if fails else 0)
