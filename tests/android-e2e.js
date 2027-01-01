// Перевірка APK у справжньому Android WebView (емулятор у GitHub Actions) через Chrome DevTools Protocol, без Playwright.
// Рядки « OK » / « FAIL » / « INFO » workflow показує в анотаціях запуску; є FAIL — запуск червоний.
const { execSync } = require('child_process');
const T0 = Date.now(); let fails = 0;
const log = (...a) => console.log(((Date.now() - T0) / 1000).toFixed(0) + 's', ...a);
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function cdp() {
  let t; for (let k = 0; k < 20 && !t; k++) { try { t = (await (await fetch('http://localhost:9222/json')).json()).find(x => x.type === 'page' && /localhost/.test(x.url)) } catch (_) {} if (!t) await sleep(1500) }
  if (!t) throw new Error('no page');
  const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no });
  let id = 0; const wait = new Map();
  ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && wait.has(m.id)) { wait.get(m.id)(m); wait.delete(m.id) }
    else if (m.method === 'Runtime.exceptionThrown') { fails++; log(' FAIL PAGEERROR', JSON.stringify(m.params.exceptionDetails).slice(0, 400)) } };
  const send = (method, params) => new Promise(ok => { const k = ++id; wait.set(k, ok); ws.send(JSON.stringify({ id: k, method, params })) });
  await send('Runtime.enable', {});
  return async (code, ms) => { const r = await Promise.race([send('Runtime.evaluate', { expression: code, awaitPromise: true, returnByValue: true, userGesture: true }), sleep(ms || 20000).then(() => { throw new Error('TIMEOUT') })]);
    const x = r.result && r.result.exceptionDetails; if (x) throw new Error((x.exception && x.exception.description) || x.text); return r.result && r.result.result && r.result.result.value };
}
const adb = c => execSync('adb shell ' + c).toString();
(async () => {
  const ev = await cdp();
  const step = async (name, code, ok, ms) => { try { const v = await ev(code, ms); const g = !ok || ok(v); if (!g) fails++; log(!ok ? ' INFO ' : g ? ' OK ' : ' FAIL ', name, JSON.stringify(v).slice(0, 420)); return v } catch (e) { fails++; log(' FAIL ', name, e.message.slice(0, 300)) } };
  await ev(`(()=>{const d=${JSON.stringify({"app_lang": "uk", "sr.tour.offer": "0"})};for(const k in d)localStorage.setItem(k,d[k]);setTimeout(()=>location.reload(),50);return 1})()`); await sleep(5000);
  await step('env', `({ver:typeof APP_VERSION!=='undefined'&&APP_VERSION,native:!!window.NATIVE,iab:!!document.querySelector('#iab'),text:document.body.innerText.length,ua:navigator.userAgent})`, v => v.native && !v.iab && v.text > 20);
  await step('first set-up passes', `(async()=>{for(let i=0;i<9&&SETT.wizOn;i++){document.querySelector('#suNext').click();await new Promise(r=>setTimeout(r,250))}return SETT.wizOn})()`, v => v === false);
  await step('getInfo', `NATIVE.plugin.getInfo()`, v => v.versionCode > 0);
  await step('voices', `speechSynthesis.getVoices().slice(0,5).map(v=>v.name+'|'+v.lang)`);
  await step('files (fetch lex)', `fetch('lex/uk.txt').then(r=>r.text()).then(t=>t.length)`, v => v > 1000);
  await step('clipboard', `navigator.clipboard.writeText('перевірка').then(()=>navigator.clipboard.readText())`, v => v === 'перевірка');
  await step('saveFile', `NATIVE.plugin.saveFile({name:'e2e.json',mime:'application/json',data:btoa('{}')})`, v => /Download/.test(v.path));
  await step('wakeLock', `navigator.wakeLock.request('screen').then(l=>l.release().then(()=>l.released))`, v => v === true);
  // розпізнавання: мікрофон емулятора мовчить, тож важливо, що модуль відповідає подіями, а не зависає
  await step('speech one phrase', `new Promise(ok=>{const E=[],r=new webkitSpeechRecognition();r.lang='en-US';r.interimResults=true;for(const k of ['start','end','error','nomatch','result'])r['on'+k]=e=>{E.push(k+(e.error?':'+e.error:''));if(k==='end')ok(E)};r.start();setTimeout(()=>{E.push('stop()');r.stop()},9000);setTimeout(()=>ok(E.concat('NO END')),20000)})`, v => v.includes('end'), 25000);
  await step('speech abort', `new Promise(ok=>{const E=[],r=new webkitSpeechRecognition();r.continuous=true;for(const k of ['start','end','error'])r['on'+k]=e=>{E.push(k+(e.error?':'+e.error:''));if(k==='end')ok(E)};r.start();setTimeout(()=>r.abort(),1500);setTimeout(()=>ok(E.concat('NO END')),6000)})`, v => v[v.length - 1] === 'end');
  await step('update page: check answers', `(async()=>{settOpen('upd');await NATIVE.upd.check(true);return (document.querySelector('#updMsg')||{}).textContent+'|'+!!document.querySelector('#updGo')})()`, v => v.length > 6, 30000);
  await step('Back: page → list → closed', `(async()=>{const w=()=>new Promise(r=>setTimeout(r,600)),a=NATIVE.back();await w();const l=!!document.querySelector('#sett .st-gr'),b=NATIVE.back();await w();return [a,l,b,settIsOpen()]})()`, v => v.join() === 'true,true,true,false');

  // тема «Як у системі»: нічний режим телефона вмикається й вимикається на ходу
  await step('theme: as in system', "(()=>{themePref='auto';themeApply();return document.documentElement.dataset.theme})()", v => v === 'dark' || v === 'light');
  for (const [m, want] of [['yes', 'dark'], ['no', 'light'], ['yes', 'dark']]) { adb('cmd uimode night ' + m); await sleep(3000);
    await step('theme follows system: night ' + m, "[document.documentElement.dataset.theme,matchMedia('(prefers-color-scheme: dark)').matches]", v => v[0] === want) }
  await step('open settings', "(()=>{openSettings();return overlayOpen('sett')})()", v => v === true); adb('input keyevent 4'); await sleep(1500);
  await step('Back closes settings, app stays', "[overlayOpen('sett'),document.visibilityState]", v => v[0] === false && v[1] === 'visible');
  adb('input keyevent 4'); await sleep(2500);
  await step('Back on home minimizes', `document.visibilityState`, v => v === 'hidden');
  log('DONE fails=' + fails); process.exit(fails ? 1 : 0);
})().catch(e => { log(' FAIL FATAL', e.message); process.exit(1) });
