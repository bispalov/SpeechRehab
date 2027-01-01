#!/usr/bin/env python3
"""APK-частина (app/native.js) у звичайному Chromium: Capacitor і модулі Android підмінено заглушкою.
Перевіряє міст: розпізнавання (паузи, повторні запуски, помилки), голос, файли, «Назад», оновлення — і те,
що без Capacitor (сайт і PWA) нічого не змінюється. Node і Android не потрібні.
Запуск: python3 tests/test_native.py        (Playwright + Chromium, як для інших тестів)"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = 'SpeechRehab'
LS = {"app_lang": "uk", "sr.tour.offer": "0"}
UA = 'Mozilla/5.0 (Linux; Android 15; Phone; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/140.0.0.0 Mobile Safari/537.36'

STUB = r"""
(()=>{const L={},log=window.__calls=[];
const P={
 srStart:async a=>{log.push(['srStart',a]);if(window.__deny){const e=new Error('denied');e.code=window.__deny;throw e}},
 srStop:async a=>{log.push(['srStop',a])},srAbort:async a=>{log.push(['srAbort',a])},
 getInfo:async()=>({versionCode:50,versionName:'50',sdk:35,speech:true}),
 saveFile:async a=>{log.push(['saveFile',a]);return{path:'Download'}},share:async a=>{log.push(['share',a])},
 readClipboard:async()=>({text:'з буфера'}),writeClipboard:async a=>{log.push(['writeClipboard',a])},
 keepAwake:async a=>{log.push(['keepAwake',a])},openUrl:async a=>{log.push(['openUrl',a])},print:async a=>{log.push(['print',a])},
 canInstall:async()=>({allowed:!window.__noInst}),openInstallSettings:async()=>{log.push(['openInstallSettings'])},
 downloadApk:async a=>{log.push(['downloadApk',a]);(L.progress||[]).forEach(f=>f({p:.5}));return{path:'x'}},install:async a=>{log.push(['install'])},
 speak:async a=>{log.push(['speak',a]);if(window.__ttsHang)return new Promise(()=>{});(L.onRangeStart||[]).forEach(f=>f({start:0,end:3}))},
 stop:async()=>{log.push(['ttsStop'])},
 getSupportedVoices:async()=>({voices:[{voiceURI:'de',name:'d',lang:'de-DE'},{voiceURI:'uk-net',name:'Ukrainian',lang:'uk-UA',localService:false},{voiceURI:'uk-loc',name:'Ukrainian',lang:'uk-UA',localService:true},{voiceURI:'ru1',name:'Russian',lang:'ru-RU',localService:true},{voiceURI:'en1',name:'English',lang:'en-US',localService:true}]}),
 getSupportedLanguages:async()=>({languages:[]}),
 addListener:async(n,f)=>{(L[n]=L[n]||[]).push(f);return{remove(){L[n]=L[n].filter(x=>x!==f)}}}};
window.__sr=(type,o)=>{const s=log.filter(x=>x[0]==='srStart').pop();(L.sr||[]).forEach(f=>f(Object.assign({id:s[1].id,type},o||{})))};
window.Capacitor={isNativePlatform:()=>true,registerPlugin:()=>P};})();
"""
REC = r"""
window.__mk=(o)=>{const r=new webkitSpeechRecognition();Object.assign(r,{lang:'uk-UA',interimResults:true},o);window.__ev=[];
 r.onstart=()=>__ev.push('start');r.onend=()=>__ev.push('end');r.onerror=e=>__ev.push('err:'+e.error);r.onnomatch=()=>__ev.push('nomatch');
 r.onresult=e=>{const x=e.results[e.results.length-1];__ev.push((x.isFinal?'F:':'i:')+x[0].transcript+'#'+e.resultIndex+'/'+e.results.length+'/'+x.length)};
 __calls.length=0;window.__r=r;r.start();return r};
window.__n=k=>__calls.filter(x=>x[0]===k).length;
"""

class H(http.server.SimpleHTTPRequestHandler):
    native = True
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path.split('?')[0]
        if p in ('/', '/index.html') or p == '/web.html':
            s = open(os.path.join(APP, 'index.html'), encoding='utf-8').read()
            if p != '/web.html': s = s.replace('<head>', '<head>\n<script src="native.js"></script>', 1)
            return self.out(s, 'text/html; charset=utf-8')
        if p == '/native.js': return self.out(open(os.path.join(APP, 'app', 'native.js'), encoding='utf-8').read(), 'text/javascript; charset=utf-8')
        super().do_GET()
    def out(self, s, t):
        b = s.encode('utf-8'); self.send_response(200); self.send_header('Content-Type', t); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=APP))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_address[1]}/'
R = []
def ck(n, ok, x=''):
    R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + ('' if ok else '  ' + str(x)))
REL = {'tag_name': 'v51', 'body': 'Нове: перевірка', 'assets': [{'name': NAME + '.apk', 'size': 5 << 20, 'browser_download_url': 'bad'},
       {'name': NAME + '-v51.apk', 'size': 5 << 20, 'browser_download_url': 'https://github.com/bispalov/x/releases/download/v51/a.apk'}]}

def page(b, errs, native=True, ls=None, path='index.html'):
    c = b.new_context(viewport={'width': 360, 'height': 640}, service_workers='block', user_agent=UA)
    def route(r):
        u = r.request.url
        if u.startswith(BASE): r.continue_()
        elif 'api.github.com' in u: r.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'}, body=json.dumps(REL))
        else: r.abort()
    c.route('**/*', route); pg = c.new_page(); pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    d = dict(LS); d.update(ls or {})
    pg.add_init_script('if(!sessionStorage.__i){' + ''.join(f'localStorage.setItem({json.dumps(k)},{json.dumps(v)});' for k, v in d.items()) + 'sessionStorage.__i=1}' + (STUB if native else '') + REC)
    pg.goto(BASE + path); pg.wait_for_timeout(700)
    return pg

with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    pg = page(b, errs); ev = pg.evaluate; W = pg.wait_for_timeout

    ck('NATIVE є, застосунок запустився', ev("!!window.NATIVE&&document.body.innerText.length>20"))
    ck('немає плашки «відкрито у вбудованому браузері»', ev("!document.querySelector('#iab')&&!/; wv\\)/.test(navigator.userAgent)"))
    ck('service worker в APK не реєструється', ev("navigator.serviceWorker.controller===null"))

    # --- одна фраза ---
    ev("__mk({continuous:false,maxAlternatives:3})"); W(30)
    ck('srStart: мова, варіанти, без restart', ev("(a=>a.lang==='uk-UA'&&a.max===3&&!a.restart&&!a.series)(__calls.find(x=>x[0]==='srStart')[1])"))
    ck('подвійний start — помилка, як у Chrome', ev("(()=>{try{__r.start();return false}catch(e){return e.name==='InvalidStateError'}})()"))
    ev("__sr('ready');__sr('begin');__sr('partial',{texts:['добрий']});__sr('partial',{texts:['добрий']});__sr('final',{texts:['добрий день','добрий тень','а','б'],conf:[.9]})"); W(50)
    ck('проміжний → остаточний → end', ev("__ev.join()") == 'start,i:добрий#0/1/1,F:добрий день#0/1/3,end', ev("__ev.join()"))
    ev("__mk({continuous:false})"); W(30); ev("__sr('ready');__sr('error',{code:7})"); W(200)
    ck('ще мовчить — слухає далі, без end', ev("__n('srStart')") == 2 and 'end' not in ev("__ev.join()"), ev("__ev.join()"))
    ck('повторний запуск — тихий (restart)', ev("__calls.filter(x=>x[0]==='srStart')[1][1].restart===true"))
    ck('onstart лише один раз', (ev("__sr('ready')"), ev("__ev.filter(x=>x==='start').length"))[1] == 1)
    ev("__r._t0-=20000;__sr('error',{code:6})"); W(100)
    ck('довга тиша → no-speech + end', ev("__ev.join()") == 'start,err:no-speech,end', ev("__ev.join()"))
    ev("__mk({continuous:false})"); W(30); ev("__sr('ready');__sr('begin');__sr('error',{code:7})"); W(100)
    ck('говорив, але не розібрано → nomatch + end одразу', ev("__ev.join()") == 'start,nomatch,end', ev("__ev.join()"))
    ev("__mk({continuous:false})"); W(30); ev("__sr('ready');__sr('partial',{texts:['вода']});__sr('error',{code:7})"); W(100)
    ck('проміжний не губиться', ev("__ev.join()") == 'start,i:вода#0/1/1,F:вода#0/1/1,end', ev("__ev.join()"))
    ev("__mk({continuous:false,interimResults:false})"); W(30); ev("__sr('ready');__sr('partial',{texts:['вода']});__sr('final',{texts:['']})"); W(100)
    ck('interimResults=false — лише остаточний', ev("__ev.join()") == 'start,F:вода#0/1/1,end', ev("__ev.join()"))

    # --- безперервно ---
    ev("__mk({continuous:true})"); W(30); ev("__sr('ready');__sr('final',{texts:['перша']})"); W(150)
    ck('continuous: після фрази слухає далі', ev("__n('srStart')") == 2 and ev("__calls.filter(x=>x[0]==='srStart')[1][1].series"))
    ev("__sr('ready');__sr('error',{code:7})"); W(300); ev("__sr('ready');__sr('final',{texts:['друга']})"); W(150)
    ck('continuous: тиша не зупиняє, індекси ростуть', ev("__ev.join()") == 'start,F:перша#0/1/1,F:друга#1/2/1', ev("__ev.join()"))
    ev("__sr('ready');__sr('partial',{texts:['третя']});__r.stop()"); W(50)
    ck('stop: просить Android договорити', ev("__n('srStop')") == 1 and 'end' not in ev("__ev.join()"))
    ev("__sr('final',{texts:['третя фраза']})"); W(80)
    ck('stop: остаточний результат, end, без нового запуску', ev("__ev.slice(-2).join()") == 'F:третя фраза#2/3/1,end' and ev("__n('srStart')") == 4, [ev("__ev.join()"), ev("__n('srStart')")])
    ev("__mk({continuous:true})"); W(30); ev("__sr('ready');__sr('partial',{texts:['недо']});__r.stop()"); W(2800)
    ck('stop без відповіді Android — сказане збережено', ev("__ev.slice(-2).join()") == 'F:недо#0/1/1,end', ev("__ev.join()"))
    ev("__mk({continuous:true})"); W(30); ev("__sr('ready');__r.abort();__sr('final',{texts:['зайве']})"); W(80)
    ck('abort: aborted + end, пізні події відкинуто', ev("__ev.join()") == 'start,err:aborted,end', ev("__ev.join()"))
    ev("__mk({continuous:true})"); W(30); ev("__sr('ready')")
    for ms in (400, 700, 1000): ev("__sr('error',{code:2})"); W(ms)
    ck('мережа: три спроби мовчки', ev("__n('srStart')") == 4 and 'err' not in ev("__ev.join()"), [ev("__n('srStart')"), ev("__ev.join()")])
    ev("__sr('error',{code:2})"); W(80)
    ck('мережа: потім network + end', ev("__ev.join()") == 'start,err:network,end', ev("__ev.join()"))
    ev("__mk({continuous:true})"); W(30); ev("__sr('ready')")
    for _ in range(5): ev("__sr('error',{code:2})"); W(400); ev("__sr('ready');__sr('error',{code:7})"); W(220)
    ck('поодинокі збої мережі між тишею не зупиняють слухання', 'err' not in ev("__ev.join()") and ev("__r._on"), ev("__ev.join()"))
    ev("__r.abort()"); W(50)
    ev("__mk({continuous:true})"); W(30); ev("__sr('ready');__sr('partial',{texts:['завис']})"); W(8000)
    ck('служба мовчить менше 9 с — не чіпаємо', ev("__n('srStart')") == 1)
    old = ev("__calls.find(x=>x[0]==='srStart')[1].id"); W(1500)
    ck('служба зависла → тихий перезапуск, сказане збережено', ev("__n('srStart')") == 2 and ev("__calls.filter(x=>x[0]==='srStart')[1][1].restart===true") and ev("__ev.join()") == 'start,i:завис#0/1/1,F:завис#0/1/1', ev("__ev.join()"))
    ev(f"__sr('final',{{id:{old},texts:['пізнє']}})"); W(80)
    ck('пізні події завислого сеансу відкинуто', 'пізнє' not in ev("__ev.join()"))
    ev("__r.abort()"); W(50)
    ev("window.__deny='not-allowed';__mk({})"); W(80)
    ck('немає дозволу → not-allowed', ev("__ev.join()") == 'err:not-allowed,end', ev("__ev.join()"))
    ev("window.__deny='no-service';__mk({})"); W(80)
    ck('немає служби → підказка й service-not-allowed', ev("__ev.join()") == 'err:service-not-allowed,end' and ev("!!document.querySelector('#apkMsg')"))
    ev("window.__deny=null;document.querySelector('#apkMsg').remove()")

    # --- голос ---
    v = ev("speechSynthesis.getVoices().map(v=>v.voiceURI)")
    ck('голоси: системний першим, без чужих мов', v[0] == 'android:uk' and 'de' not in v and v.index('uk-loc') < v.index('uk-net'), v)
    ev("""window.__t=[];__calls.length=0;const u=new SpeechSynthesisUtterance('Привіт');u.lang='uk-UA';u.rate=.8;u.onstart=()=>__t.push('s');u.onboundary=e=>__t.push('b'+e.charIndex);u.onend=()=>__t.push('e');speechSynthesis.speak(u)"""); W(60)
    ck('speak → start, boundary, end', ev("__t.join()") == 's,b0,e' and ev("(a=>a.text==='Привіт'&&a.rate===.8&&a.voice===-1)(__calls.find(x=>x[0]==='speak')[1])"), ev("__t.join()"))
    ev("""window.__ttsHang=1;__t.length=0;const a=new SpeechSynthesisUtterance('а');a.onerror=e=>__t.push(e.error);a.onend=()=>__t.push('end');speechSynthesis.speak(a);window.__sp=speechSynthesis.speaking;speechSynthesis.cancel();window.__ttsHang=0;const c=new SpeechSynthesisUtterance('б');c.voice=speechSynthesis.getVoices().find(v=>v.voiceURI==='uk-loc');c.onend=()=>__t.push('б');speechSynthesis.speak(c)"""); W(80)
    ck('cancel → interrupted, наступна фраза звучить вибраним голосом', sorted(ev("__t")) == ['interrupted', 'б'] and ev("__sp") and ev("__calls.filter(x=>x[0]==='speak').pop()[1].voice") == 2 and not ev("speechSynthesis.speaking"), ev("__t"))
    ev("__calls.length=0;speechSynthesis.speak(new SpeechSynthesisUtterance('Речення номер один. '.repeat(400)))"); W(100)
    ck('довгий текст ділиться на частини без втрат', ev("(a=>a.length>=3&&a.every(x=>x.length<=3600)&&a.join('')==='Речення номер один. '.repeat(400))(__calls.filter(x=>x[0]==='speak').map(x=>x[1].text))"))

    # --- файли, поділитися, буфер, екран, посилання ---
    ev("""__calls.length=0;const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['{"ї":1}'],{type:'application/json'}));a.download='copy.json';a.click()"""); W(150)
    ck('завантаження → saveFile', ev("(a=>a&&a.name==='copy.json'&&a.mime==='application/json'&&decodeURIComponent(escape(atob(a.data)))==='{\"ї\":1}')((__calls.find(x=>x[0]==='saveFile')||[])[1])"))
    ck('share, буфер обміну', ev("(async()=>{await navigator.share({text:'т'});await navigator.clipboard.writeText('к');return __n('share')===1&&__n('writeClipboard')===1&&await navigator.clipboard.readText()==='з буфера'})()"))
    ck('wakeLock вмикає й вимикає екран', ev("(async()=>{__calls.length=0;const l=await navigator.wakeLock.request('screen');let r=0;l.addEventListener('release',()=>r++);await l.release();return JSON.stringify(__calls.map(x=>x[1].on))==='[true,false]'&&r===1&&l.released})()"))
    ck('window.open зовнішнього посилання', ev("(()=>{__calls.length=0;const w=window.open('https://wa.me/380','_blank','noopener');return !!w&&__n('openUrl')===1})()"))

    # --- оновлення: нічого не вискакує, лише значок на ⚙️ і сторінка «Застосунок → Оновлення» (sett.js) ---
    OPEN = "settOpen('upd')"; BADGE = "document.querySelector('#settingsBtn').classList.contains('st-upd')"
    ev("localStorage.removeItem('apk.upd');localStorage.removeItem('apk.updAt')"); ev(OPEN); W(150)
    ck('сторінка «Оновлення»: версія, перевірка ввімкнена', '50' in pg.inner_text('.sx') and pg.get_attribute('#setUpdAuto', 'aria-pressed') == 'true')
    pg.click('#updCheck'); pg.wait_for_selector('#updGo')
    t = pg.inner_text('.sx'); ck('нова версія: номер, текст, розмір', '51' in t and 'Нове: перевірка' in t and '5' in t, t)
    ck('кнопки не виходять за екран', ev("[...document.querySelectorAll('.sx button')].every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.height>=50})"))
    ev("window.__noInst=1;__calls.length=0"); pg.click('#updGo'); W(150)
    ck('спершу — дозвіл на встановлення', ev("__n('downloadApk')") == 0 and 'Дозволити' in pg.inner_text('#updGo'))
    ev("window.__noInst=0;SETT.back()"); ck('«Назад» — до списку, значок на ⚙️', ev(BADGE)); ev(OPEN); W(100); pg.click('#updGo'); W(300)
    ck('завантажує файл версії (не постійну копію) і відкриває встановлення', ev("(__calls.find(x=>x[0]==='downloadApk')||[,{}])[1].url") == REL['assets'][1]['browser_download_url'] and ev("__n('install')") == 1)
    ev("SETT.back()"); ev(OPEN); W(100); pg.click('#updSkip'); W(150); ck('пропущена версія: значка немає, оновити вручну можна', not ev(BADGE) and pg.locator('#updGo').count() == 1)
    ev("localStorage.setItem('apk.updAt','0');localStorage.setItem('apk.updSkip','0');NATIVE.upd.check(false)"); W(300); ck('автоперевірка мовчки показує значок', ev(BADGE))
    ev("document.querySelectorAll('#apkMsg').forEach(x=>x.remove())")

    # --- у самому застосунку ---
    ev("goHome();openSettings()"); W(150)
    ck('«Назад» закриває налаштування', (ev("NATIVE.back()"), W(200), ev("!overlayOpen('sett')&&screenName==='select'"))[2])
    ev("__calls.length=0;recognizeOnce(()=>{window.__st=1},r=>{window.__res=r})"); W(60)
    ev("__sr('ready');__sr('begin');__sr('final',{texts:['Корова','корона','ворона']})"); W(100)
    ck('вправа: три варіанти до перевірки', ev("__st===1&&__res.alts.join()==='корова,корона,ворона'&&__res.how==='final'"), ev("JSON.stringify(__res)"))
    ev("__res=null;recognizeOnce(null,r=>{window.__res=r})"); W(60); ev("__sr('ready');__sr('partial',{texts:['сто']});__sr('error',{code:7})"); W(100)
    ck('коротке слово лише проміжним — зараховано', ev("__res&&__res.transcript==='сто'"), ev("JSON.stringify(__res)"))
    ev("__res=null;recognizeOnce(null,r=>{window.__res=r})"); W(60); ev("__sr('ready');__sr('begin');__sr('error',{code:7})"); W(100)
    ck('не розібрано → «no-result», а не тиша', ev("__res&&__res.error==='no-result'"), ev("JSON.stringify(__res)"))
    ev("startMode('full')"); W(400); ck('«Назад» з режиму — на головний', (ev("NATIVE.back()"), W(200), ev("screenName==='select'"))[2])
    W(200); ck('на головному екрані «Назад» згортає', ev("NATIVE.back()===false"))
    ck('без помилок JavaScript (APK)', not errs, errs[:3])

    # --- сайт / PWA: усе як було ---
    e2 = []; w = page(b, e2, native=False, path='web.html')
    ck('сайт: немає NATIVE і підмін', w.evaluate("!window.NATIVE&&!document.querySelector('.apkbox')&&!('_open' in ((window.webkitSpeechRecognition||function(){}).prototype||{}))"))
    ck('сайт: native.js без Capacitor нічого не змінює', page(b, e2, native=False).evaluate("!window.NATIVE&&/; wv\\)/.test(navigator.userAgent)"))
    # на сайті замість «Оновлення» — «Це версія із сайту» з посиланням на APK; в APK цього рядка немає
    SHOW = "settOpen();SETT.show('%s');!!document.querySelector('.sx [data-p=%s]')"
    ck('сайт: рядок «версія із сайту», APK і копія даних', w.evaluate(SHOW % ('web', 'web')) and w.get_attribute('#webApk', 'href') == 'https://github.com/bispalov/SpeechRehab/releases/latest/download/SpeechRehab.apk')
    ck('сайт: «Оновлення» немає', not w.evaluate("SETT.back();" + SHOW % ('upd', 'upd')))
    ck('APK: рядка «версія із сайту» немає', not page(b, e2).evaluate(SHOW % ('web', 'web')))
    ck('без помилок JavaScript (сайт)', not e2, e2[:3])
    b.close()
print(f'\n{sum(R)} / {len(R)} passed')
sys.exit(0 if all(R) else 1)
