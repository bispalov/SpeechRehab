/* Мост «Знову слова» → Android. Лише в APK: build-www.js підключає цей файл перед кодом застосунку, на сайті його немає.
   Код сайту викликає звичайні веб-API; тих, яких у WebView Android немає, підміняємо модулем SpeechRehabNativePlugin:
   1) SpeechRecognition — розпізнавання мовлення самого Android;   2) speechSynthesis — системний голос;
   3) <a download>, navigator.share, буфер обміну, wakeLock, window.open, window.print;
   4) NATIVE.about / back / updCheck — версія, кнопка «Назад», оновлення з GitHub.
   Файл однаковий у SeeSay, Govorim, SpeechRehab і MyVoice; відрізняється лише блок CFG. */
(function () {
  const C = window.Capacitor; if (!C || !C.isNativePlatform || !C.isNativePlatform()) return;
  // ---- налаштування застосунку ----
  const CFG = {
    name: 'SpeechRehab', repo: 'SpeechRehab',
    lang: () => localStorage.getItem('app_lang') || currentLang,
    back: () => { if (!navDepth() && !TOUR.active && !TOUR.offer) return false; if (history.state && history.state.sr) history.back(); else appBack(); return true },
    busy: () => navDepth() || TOUR.active || TOUR.offer   // оновлення пропонуємо лише на головному екрані
  };
  const reg = n => (C.registerPlugin ? C.registerPlugin(n) : C.Plugins[n]);
  const TTS = reg('TextToSpeech'), SC = reg(CFG.name + 'Native');
  const def = (o, k, v) => { try { Object.defineProperty(o, k, { value: v, configurable: true, writable: true }) } catch (_) { try { o[k] = v } catch (e) {} } };
  const later = (f, ms) => setTimeout(f, ms || 0);

  // Застосунки попереджають «відкрито всередині Facebook/Instagram» за ознакою «; wv)» — в APK це не так
  const UA = navigator.userAgent.replace('; wv)', ')');
  try { Object.defineProperty(navigator, 'userAgent', { get: () => UA, configurable: true }) } catch (_) {}

  // Файли вже в APK: service worker не потрібен (інакше після оновлення APK показував би стару версію з кешу)
  def(navigator, 'serviceWorker', { controller: null, ready: new Promise(() => {}), register: () => new Promise(() => {}), getRegistration: async () => undefined, getRegistrations: async () => [], addEventListener() {}, removeEventListener() {} });

  // ================= розпізнавання мовлення =================
  /* Інтерфейс — як у Chrome (start/stop/abort, onstart/onresult/onnomatch/onerror/onend, results[i][j].transcript, isFinal).
     Android слухає одну фразу й зупиняється після паузи, тому тут:
     • continuous=true — після кожної фрази або тиші слухання само починається знову, доки не викликано stop()/abort();
     • continuous=false — якщо людина ще не почала говорити, тиша не обриває слухання (PATIENCE мс, приблизно як у Chrome);
     • якщо Android не дав остаточного результату, а проміжний був, — сказане не губиться: проміжний стає остаточним;
     • continuous=true і від служби HANG мс жодної події (зависла або прийняла мовлення за фон) — тихо запускаємо її знову;
     • tvMode=true («режим для телевізора», Android 13+, вмикає сам застосунок) — звук безперервно записує модуль, один сеанс віддає
       багато фраз (подія seg). Не вийшло — повертаємось до звичайного способу до наступного запуску застосунку. */
  const PATIENCE = 8000, HANG = 9000, TV_HANG = 20000, TV_DEAF = 120, TV_LOUD = 18;   // по 0,5 с звуку без тексту: TV_DEAF — від самого початку жодного слова, TV_LOUD — новий сеанс
  let tvBad = false;
  let srSeq = 0, srCur = null, noSrvShown = false;
  const NET = { 1: 1, 2: 1, 4: 1, 11: 1 }, BUSY = { 5: 1, 8: 1, 10: 1 };
  class SR extends EventTarget {
    constructor() {
      super(); this.lang = ''; this.continuous = false; this.interimResults = false; this.maxAlternatives = 1; this.processLocally = false; this.tvMode = false;
      for (const k of ['start', 'end', 'result', 'nomatch', 'error', 'audiostart', 'audioend', 'soundstart', 'soundend', 'speechstart', 'speechend']) this['on' + k] = null;
      this._on = false;
    }
    _fire(type, p) {
      const e = new Event(type); for (const k in p || {}) def(e, k, p[k]);
      const f = this['on' + type]; if (typeof f === 'function') { try { f.call(this, e) } catch (x) { console.error(x) } }
      this.dispatchEvent(e);
    }
    start() {
      if (this._on) throw new DOMException("Failed to execute 'start' on 'SpeechRecognition': recognition has already started.", 'InvalidStateError');
      if (srCur) srCur._end('aborted');
      this._on = true; this._fin = []; this._im = null; this._stopping = false; this._started = false; this._begun = false; this._tries = 0; this._t0 = Date.now(); this._tm = null; this._sid = 0; this._tv = false; this._tvText = false; this._loud = 0; this._deaf = 0;
      srCur = this; this._open(false);
    }
    stop() {
      if (!this._on || this._stopping) return; this._stopping = true;
      if (!this._live) { this._commit(); this._end(); return }
      SC.srStop({ id: this._sid }).catch(() => {});
      clearTimeout(this._tm); this._tm = later(() => { this._commit(); this._end() }, 2500);   // Android не відповів — віддаємо, що є
    }
    abort() { if (this._on) this._end('aborted') }
    _watch() {
      clearTimeout(this._wd); if (!this.continuous) return;
      this._wd = later(() => this._hang(), this._tv ? TV_HANG : HANG);
    }
    _hang() {   // новий номер — пізні події старого сеансу відкидаються
      if (!this._on || !this._live || this._stopping) return; this._live = false; this._sid = ++srSeq; this._none();
    }
    _open(restart) {
      if (!this._on) return;
      clearTimeout(this._tm); const id = this._sid = ++srSeq; this._live = true; this._deaf = 0; this._tv = !!(this.tvMode && this.continuous && !tvBad && window.NATIVE.tv);
      SC.srStart({ id, lang: this.lang || document.documentElement.lang || 'uk-UA', max: Math.max(1, this.maxAlternatives | 0), series: !!this.continuous, tv: this._tv, restart: !!restart, offline: !!this.processLocally || navigator.onLine === false })
        .then(() => { if (id === this._sid && this._on && this._live) this._watch() })   // після запуску: вікно дозволу на мікрофон не підганяємо
        .catch(e => {
          if (id !== this._sid || !this._on) return; const c = e && e.code;
          if (c === 'tv') { this._tvOff(); return }
          if (c === 'no-service' && !noSrvShown) { noSrvShown = true; say(T('noSr'), 9000) }
          this._end(c === 'not-allowed' ? 'not-allowed' : 'service-not-allowed');
        });
    }
    _tvOff() { tvBad = true; this._tv = false; this._commit(); if (!CFG.tvQuiet) say(T('tvOff'), 9000); if (this._stopping) this._end(); else this._again(150) }
    _level(v) {
      if (!this._tv || !this._live || this._stopping || v <= 30) return;
      if (!this._tvText && ++this._loud > TV_DEAF) { this._tvOff(); return }
      if (++this._deaf > TV_LOUD) this._hang();   // звук є, а тексту немає ~9 с — служба прийняла мовлення за фон
    }
    _again(ms) { this._live = false; clearTimeout(this._tm); this._tm = later(() => this._open(true), ms || 60) }
    _list(texts, conf, fin) {
      const n = Math.max(1, this.maxAlternatives | 0), a = texts.slice(0, n).map((t, i) => ({ transcript: t, confidence: (conf && conf[i]) || 0 }));
      a.isFinal = fin; a.item = i => a[i]; return a;
    }
    _result(idx, interim) {
      const r = this._fin.concat(interim ? [interim] : []); r.item = i => r[i];
      this._fire('result', { results: r, resultIndex: idx });
    }
    _commit(texts, conf) {   // остаточний результат; порожній — беремо останній проміжний
      const t = (texts || []).filter(x => String(x).trim()), im = this._im; this._im = null;
      if (!t.length && !im) return false;
      this._fin.push(t.length ? this._list(t, conf, true) : this._list(im, null, true)); this._result(this._fin.length - 1); return true;
    }
    _ev(e) {
      if (!this._on) return; const texts = e.texts || []; this._watch(); if (this._tv && String(texts[0] || '').trim()) { this._tvText = true; this._deaf = 0 }
      switch (e.type) {
        case 'ready': if (!this._started) { this._started = true; this._fire('start'); this._fire('audiostart') } break;
        case 'begin': if (!this._begun) { this._begun = true; this._fire('soundstart'); this._fire('speechstart') } break;
        case 'partial':
          if (!String(texts[0] || '').trim()) break; this._tries = 0; this._begun = true;
          if (this._im && this._im[0] === texts[0]) break; this._im = texts.slice();
          if (this.interimResults) this._result(this._fin.length, this._list(texts, null, false)); break;
        case 'seg': this._tries = 0; this._commit(texts, e.conf); break;   // фраза готова, сеанс триває
        case 'tvbad': this._live = false; if (this._tvText) this._none(); else this._tvOff(); break;
        case 'final': this._live = false; this._tries = 0; if (!this._commit(texts, e.conf)) { this._none(); break } this._next(); break;
        case 'error': this._live = false; this._err(e.code | 0); break;
      }
    }
    _next() { if (this._on) { if (this.continuous && !this._stopping) this._again(); else this._end() } }
    _none() {                // фраза закінчилась без тексту
      if (this._commit()) { this._next(); return }
      if (this._stopping) { this._end(); return }
      if (this.continuous) { this._again(150); return }
      if (!this._begun && Date.now() - this._t0 < PATIENCE) { this._again(); return }   // ще мовчить — чекаємо
      if (this._begun) { this._fire('nomatch', { results: [], resultIndex: 0 }); this._end() } else this._end('no-speech');
    }
    _err(c) {
      if (c === 6 || c === 7) { this._tries = 0; this._none(); return }   // тиша / не розібрав: служба працює — попередні збої не рахуємо
      if (c === 9) { this._end('not-allowed'); return }
      if (this._tv && (c === 3 || c === 12 || c === 13 || (!NET[c] && this._tries >= 2))) { this._tvOff(); return }   // служба не приймає наш звук
      if (c === 3) { this._commit(); this._end('audio-capture'); return }
      if (c === 12 || c === 13) { this._end('language-not-supported'); return }
      const had = this._commit();                              // зв'язок обірвався посеред фрази — сказане не губиться
      if (this._stopping || (had && !this.continuous)) { this._end(); return }
      if (this._tries++ < 3) { this._again(300 * this._tries); return }   // служба зайнята чи мережа моргнула
      this._end(NET[c] ? 'network' : BUSY[c] ? 'aborted' : 'service-not-allowed');
    }
    _end(err) {
      if (!this._on) return; this._on = false; this._live = false; clearTimeout(this._tm); clearTimeout(this._wd);
      if (srCur === this) srCur = null; SC.srAbort({ id: this._sid }).catch(() => {});
      later(() => { if (err) this._fire('error', { error: err, message: '' }); if (this._started) this._fire('audioend'); this._fire('end') });
    }
  }
  SC.srAbort({ id: 0, reset: true }).catch(() => {});
  SC.addListener('sr', e => { if (srCur && e && e.id === srCur._sid) srCur._ev(e) });
  SC.addListener('srLevel', e => { if (!srCur || !srCur._tv) return; srCur._level(e.v | 0); const f = window.NATIVE.onLevel; if (srCur && srCur._tv && f) f(e.v | 0) });
  // Застосунок сховали — мікрофон вимикаємо (вікно дозволу Android слухання не скасовує)
  document.addEventListener('visibilitychange', () => { if (document.hidden && srCur && srCur._started) srCur._end('aborted') });
  def(window, 'SpeechRecognition', SR); def(window, 'webkitSpeechRecognition', SR);

  // ================= голос =================
  let queue = [], cur = null, gen = 0, voices = [];
  const synth = new EventTarget();
  class Utt extends EventTarget {
    constructor(t) { super(); this.text = String(t == null ? '' : t); this.lang = ''; this.rate = 1; this.pitch = 1; this.volume = 1; this.voice = null; for (const k of ['start', 'end', 'error', 'boundary', 'mark', 'pause', 'resume']) this['on' + k] = null }
  }
  const uf = (u, type, p) => { const e = new Event(type); for (const k in p || {}) def(e, k, p[k]); def(e, 'utterance', u); const f = u['on' + type]; if (typeof f === 'function') { try { f.call(u, e) } catch (x) { console.error(x) } } u.dispatchEvent(e) };
  // Android читає не більше ~4000 знаків за раз — довгий текст ділимо по реченнях
  const parts = s => { const a = []; let at = 0; while (s.length - at > 3500) { let k = Math.max(s.lastIndexOf('. ', at + 3500), s.lastIndexOf('\n', at + 3500)); if (k <= at) k = s.lastIndexOf(' ', at + 3500); if (k <= at) k = at + 3500; a.push([at, s.slice(at, k + 1)]); at = k + 1 } a.push([at, s.slice(at)]); return a };
  let base = 0;
  const speakOne = async (u, g) => {
    if (!u.text.trim()) return;
    for (const [at, text] of parts(u.text)) {
      for (let k = 0; ; k++) {
        if (g !== gen) return; base = at;
        const idx = u.voice && u.voice._i >= 0 ? u.voice._i : -1;
        try { await TTS.speak({ text, lang: u.lang || (u.voice && u.voice.lang) || 'uk-UA', rate: u.rate || 1, pitch: u.pitch || 1, volume: u.volume == null ? 1 : u.volume, voice: idx, category: 'playback' }); break }
        catch (e) { if (k < 12 && /not yet initialized/i.test(String(e && e.message))) { await new Promise(r => later(r, 300)); continue } throw e }   // перші секунди після запуску синтезатор ще вантажиться
      }
    }
  };
  const run = async () => {
    if (cur) return; const g = gen;
    while (queue.length && g === gen) {
      const u = cur = queue.shift(); uf(u, 'start', { charIndex: 0 }); let bad = false;
      try { await speakOne(u, g) } catch (_) { bad = true }
      if (g !== gen) return; cur = null;
      if (bad) uf(u, 'error', { error: 'synthesis-failed' }); else uf(u, 'end', { charIndex: u.text.length });
    }
  };
  Object.assign(synth, {
    speak(u) { queue.push(u); run() },
    cancel() { const c = cur, q = queue; gen++; queue = []; cur = null; if (c || q.length) { TTS.stop().catch(() => {}); later(() => { if (c) uf(c, 'error', { error: 'interrupted' }); q.forEach(u => uf(u, 'error', { error: 'canceled' })) }) } },
    getVoices() { return voices }, pause() {}, resume() {}, onvoiceschanged: null, paused: false
  });
  Object.defineProperty(synth, 'speaking', { get: () => !!cur || queue.length > 0 });
  Object.defineProperty(synth, 'pending', { get: () => queue.length > 0 });
  TTS.addListener('onRangeStart', e => { if (cur && e) uf(cur, 'boundary', { name: 'word', charIndex: base + (e.start | 0), charLength: (e.end | 0) - (e.start | 0) }) });
  // Першим для кожної мови — голос, вибраний у налаштуваннях телефону, далі всі встановлені
  const loadVoices = async n => {
    let l = []; try { l = (await TTS.getSupportedVoices()).voices || [] } catch (_) {}
    if (!l.length) { try { l = ((await TTS.getSupportedLanguages()).languages || []).map(x => ({ lang: x, voiceURI: null })) } catch (_) {} }
    if (!l.length) { if (n < 20) later(() => loadVoices(n + 1), 500); return }
    const want = { uk: 'uk-UA', ru: 'ru-RU', en: 'en-US' }, sys = [], all = [], cnt = {};
    l.forEach((v, i) => {
      const lang = String(v.lang || '').replace('_', '-'), p = lang.slice(0, 2).toLowerCase(); if (!want[p]) return;
      if (!cnt[p]) { cnt[p] = 0; sys.push({ voiceURI: 'android:' + p, name: T('sysVoice') + ' (' + p + ')', lang: want[p], localService: true, default: true, _i: -1 }) }
      if (v.voiceURI) all.push({ voiceURI: v.voiceURI, name: (v.name || lang) + ' ' + (++cnt[p]), lang, localService: v.localService !== false, default: false, _i: i });
    });
    voices = sys.concat(all.sort((a, b) => b.localService - a.localService));
    const e = new Event('voiceschanged'); if (typeof synth.onvoiceschanged === 'function') { try { synth.onvoiceschanged(e) } catch (x) { console.error(x) } } synth.dispatchEvent(e);
  };
  def(window, 'speechSynthesis', synth); def(window, 'SpeechSynthesisUtterance', Utt);

  // ================= файли, поділитися, буфер, екран, посилання, друк =================
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (!this.hasAttribute('download') || !/^(blob|data):/.test(this.href)) return click.call(this);
    const name = this.download || CFG.name;
    fetch(this.href).then(r => r.blob()).then(b => new Promise((ok, no) => { const f = new FileReader(); f.onload = () => ok({ data: String(f.result).split(',')[1] || '', mime: b.type || 'application/octet-stream' }); f.onerror = no; f.readAsDataURL(b) }))
      .then(x => SC.saveFile({ name, mime: x.mime, data: x.data })).catch(e => say(T('saveErr') + ' ' + String(e && e.message || e), 6000));
  };
  def(navigator, 'share', d => SC.share({ text: String(d && d.text || ''), url: String(d && d.url || ''), title: String(d && d.title || '') }));
  def(navigator, 'clipboard', { readText: () => SC.readClipboard().then(r => r.text || ''), writeText: t => SC.writeClipboard({ text: String(t) }) });
  const locks = new Set();
  def(navigator, 'wakeLock', { request: async () => {
    const l = new EventTarget(); l.type = 'screen'; l.released = false; l.onrelease = null;
    l.release = async () => { if (l.released) return; l.released = true; locks.delete(l); if (!locks.size) SC.keepAwake({ on: false }).catch(() => {}); const e = new Event('release'); if (l.onrelease) l.onrelease(e); l.dispatchEvent(e) };
    locks.add(l); await SC.keepAwake({ on: true }); return l;
  } });
  document.addEventListener('visibilitychange', () => { if (document.hidden) [...locks].forEach(l => l.release()) });   // як у Chrome: далі застосунок просить знову
  const wopen = window.open;
  window.open = function (url, ...a) { if (/^(https?|tel|sms|mailto):/i.test(String(url)) && !String(url).startsWith(location.origin)) { SC.openUrl({ url: String(url) }).catch(() => {}); return { closed: false, close() {}, focus() {} } } return wopen.call(window, url, ...a) };
  window.print = () => { SC.print({ name: document.title || CFG.name }).catch(() => {}).then(() => window.dispatchEvent(new Event('afterprint'))) };

  // ================= оновлення, «Про застосунок», «Назад» =================
  const TX = {
    uk: { tvOff: 'Режим для телевізора на цьому телефоні не спрацював. Субтитри працюють звичайним способом.', noSr: 'У телефоні немає розпізнавання мовлення. Встановіть або увімкніть застосунок «Google» чи «Speech Services by Google».', saveErr: 'Не вдалося зберегти файл.', sysVoice: 'Голос телефону',
      app: 'Застосунок для Android, версія {n}. Нові версії він знаходить на GitHub і пропонує встановити.', check: '🔄 Перевірити оновлення', auto: 'Перевіряти оновлення під час запуску', checking: 'Перевіряю…', none: 'У вас найновіша версія ({n}).', building: 'Версія {n} ще збирається — спробуйте за кілька хвилин.', err: 'Не вдалося перевірити чи завантажити оновлення. Перевірте інтернет.',
      t: 'Оновлення', nw: 'Доступна версія {n} (у вас — {me}).', size: 'Розмір ≈{mb} МБ. Ваші налаштування й дані збережуться.', go: '⬇️ Оновити', later: 'Пізніше', skip: 'Пропустити цю версію', perm: 'Android просить один раз дозволити встановлення оновлень із цього застосунку. Натисніть кнопку, увімкніть «Дозволити з цього джерела» й поверніться назад.', permGo: '⚙️ Дозволити', dl: 'Завантаження…', ready: 'Завантажено. Натисніть «Встановити» у вікні Android.', again: '📦 Встановити', close: 'Закрити' },
    ru: { tvOff: 'Режим для телевизора на этом телефоне не сработал. Субтитры работают обычным способом.', noSr: 'В телефоне нет распознавания речи. Установите или включите приложение «Google» или «Speech Services by Google».', saveErr: 'Не удалось сохранить файл.', sysVoice: 'Голос телефона',
      app: 'Приложение для Android, версия {n}. Новые версии оно находит на GitHub и предлагает установить.', check: '🔄 Проверить обновления', auto: 'Проверять обновления при запуске', checking: 'Проверяю…', none: 'У вас самая новая версия ({n}).', building: 'Версия {n} ещё собирается — попробуйте через несколько минут.', err: 'Не удалось проверить или загрузить обновление. Проверьте интернет.',
      t: 'Обновление', nw: 'Доступна версия {n} (у вас — {me}).', size: 'Размер ≈{mb} МБ. Ваши настройки и данные сохранятся.', go: '⬇️ Обновить', later: 'Позже', skip: 'Пропустить эту версию', perm: 'Android просит один раз разрешить установку обновлений из этого приложения. Нажмите кнопку, включите «Разрешить из этого источника» и вернитесь назад.', permGo: '⚙️ Разрешить', dl: 'Загрузка…', ready: 'Загружено. Нажмите «Установить» в окне Android.', again: '📦 Установить', close: 'Закрыть' },
    en: { tvOff: 'TV mode did not work on this phone. Captions continue in the usual way.', noSr: 'This phone has no speech recognition. Install or turn on the “Google” app or “Speech Services by Google”.', saveErr: 'Could not save the file.', sysVoice: 'Phone voice',
      app: 'Android app, version {n}. It finds new versions on GitHub and offers to install them.', check: '🔄 Check for updates', auto: 'Check for updates at start', checking: 'Checking…', none: 'You have the latest version ({n}).', building: 'Version {n} is still being built — try again in a few minutes.', err: 'Could not check or download the update. Check the internet.',
      t: 'Update', nw: 'Version {n} is available (you have {me}).', size: 'Size ≈{mb} MB. Your settings and data are kept.', go: '⬇️ Update', later: 'Later', skip: 'Skip this version', perm: 'Android asks once to allow installing updates from this app. Tap the button, turn on “Allow from this source” and come back.', permGo: '⚙️ Allow', dl: 'Downloading…', ready: 'Downloaded. Tap “Install” in the Android window.', again: '📦 Install', close: 'Close' }
  };
  const L = () => { let l = ''; try { l = CFG.lang() } catch (_) {} return TX[l] ? l : 'uk' };
  const T = (k, p) => { let s = TX[L()][k]; for (const x in p || {}) s = s.replace('{' + x + '}', p[x]); return s };
  const ls = { get(k, d) { try { const v = localStorage.getItem('apk.' + k); return v === null ? d : JSON.parse(v) } catch (_) { return d } }, set(k, v) { try { localStorage.setItem('apk.' + k, JSON.stringify(v)) } catch (_) {} } };
  const el = (t, txt, on, cls) => { const e = document.createElement(t); if (txt != null) e.textContent = txt; if (on) e.addEventListener('click', on); if (cls) e.className = cls; return e };
  const css = () => { if (document.getElementById('apkCss')) return; const s = el('style', `
#apkMsg{position:fixed;left:12px;right:12px;bottom:calc(24px + env(safe-area-inset-bottom,0px));z-index:2147483647;background:#1E293B;color:#EEF2F5;border:2px solid #3B82F6;border-radius:14px;padding:14px;font:600 18px/1.35 system-ui,Roboto,sans-serif;text-align:center}
#apkUpd{position:fixed!important;inset:0!important;z-index:2147483646!important;display:block!important;box-sizing:border-box;max-width:none!important;max-height:none!important;width:auto!important;height:auto!important;margin:0!important;transform:none!important;border:0!important;border-radius:0!important;overflow:auto;background:#12181F!important;color:#EEF2F5!important;padding:20px 16px 32px!important;font:600 19px/1.4 system-ui,Roboto,sans-serif;text-align:left}
#apkUpd h2{margin:0 0 12px;font-size:24px;color:#EEF2F5}#apkUpd p{margin:0 0 12px;color:#EEF2F5}#apkUpd .n{white-space:pre-wrap;overflow-wrap:anywhere;font-weight:400;font-size:17px;background:#1E293B;border-radius:12px;padding:12px;margin:0 0 12px;color:#EEF2F5}
#apkUpd .bar{height:14px;border-radius:7px;background:#334155;overflow:hidden;margin:0 0 12px}#apkUpd .bar i{display:block;height:100%;width:0;background:#3B82F6}
#apkUpd button{display:block;box-sizing:border-box;width:100%;min-width:0;min-height:58px;margin:0 0 12px;padding:10px 14px;border:2px solid #64748B;border-radius:14px;background:#1E293B;color:#EEF2F5;font:700 19px/1.25 system-ui,Roboto,sans-serif;text-align:center}#apkUpd button.go{border-color:#3B82F6;background:#1E3A8A}#apkUpd button:disabled{opacity:.5}
.apkbox{margin:14px 0;padding:12px 0;border-top:1px solid rgba(128,140,155,.5)}.apkbox p{margin:0 0 10px;font-size:17px;line-height:1.4}.apkbox button{display:block;box-sizing:border-box;width:100%;min-height:54px;margin:0 0 10px;padding:8px 12px;border:2px solid #3B82F6;border-radius:12px;background:transparent;color:inherit;font:700 18px/1.25 system-ui,Roboto,sans-serif}
.apkbox label{display:flex!important;align-items:center;gap:12px;min-height:48px;font-size:17px}.apkbox input{width:26px;height:26px;min-width:26px;flex:none;margin:0}`); s.id = 'apkCss'; document.head.append(s) };
  let msgT; function say(t, ms) { const f = () => { css(); let d = document.getElementById('apkMsg'); if (!d) { d = el('div'); d.id = 'apkMsg'; d.setAttribute('role', 'status'); document.body.append(d) } d.textContent = t; clearTimeout(msgT); msgT = later(() => d.remove(), ms || 3500) }; if (document.body) f(); else addEventListener('DOMContentLoaded', f) }

  let busy = false;
  const closeUpd = () => { const d = document.getElementById('apkUpd'); if (d) d.remove(); return !!d };
  async function updCheck(manual) {
    if (busy) return; const now = Date.now(); if (!manual && now - ls.get('updAt', 0) < 12 * 3600e3) return;
    busy = true; if (manual) say(T('checking'), 15000);
    try {
      const me = (await SC.getInfo()).versionCode | 0;
      const r = await fetch('https://api.github.com/repos/bispalov/' + CFG.repo + '/releases/latest', { cache: 'no-store' }); if (!r.ok) throw new Error('HTTP ' + r.status);
      const j = await r.json(), n = parseInt((String(j.tag_name || '').match(/(\d+)$/) || [])[1]) || 0;
      const a = (j.assets || []).find(x => x.name === CFG.name + '-v' + n + '.apk'); ls.set('updAt', now);
      if (n > me && a) { const m = document.getElementById('apkMsg'); if (m) m.remove(); if (manual || ls.get('updSkip', 0) !== n) offer(n, me, a, String(j.body || ''), manual ? 99 : 0) }
      else if (manual) say(n > me ? T('building', { n }) : T('none', { n: me }), 5000);
    } catch (_) { if (manual) say(T('err'), 5000) }
    busy = false;
  }
  // Сама перевірка не перекриває відкрите вікно, розмову чи «Допомогу» — чекає, поки екран звільниться
  const inUse = () => { try { return !!srCur || synth.speaking || document.hidden || !!CFG.busy() } catch (_) { return false } };
  function offer(n, me, a, notes, k) {
    if (k < 99 && inUse()) { if (k < 40) later(() => offer(n, me, a, notes, k + 1), 15000); return }
    closeUpd(); css(); const d = el('div', null, null, 'modal'); d.id = 'apkUpd'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true');
    d.append(el('h2', '🔄 ' + T('t')), el('p', T('nw', { n, me })));
    const nt = notes.replace(/\r/g, '').trim(); if (nt) d.append(el('div', nt.length > 900 ? nt.slice(0, 900) + '…' : nt, null, 'n'));
    d.append(el('p', T('size', { mb: Math.max(1, Math.round(a.size / 1048576)) })));
    const st = el('div'), row = el('div'); const go = el('button', T('go'), () => runUpd(a, st, row), 'go'); go.id = 'apkGo';
    row.append(go, el('button', T('later'), closeUpd), el('button', T('skip'), () => { ls.set('updSkip', n); closeUpd() })); d.append(st, row); document.body.append(d);
  }
  async function runUpd(a, st, row) {
    if (!(await SC.canInstall()).allowed) {
      st.replaceChildren(el('p', T('perm')));
      row.replaceChildren(el('button', T('permGo'), () => { SC.openInstallSettings(); document.addEventListener('visibilitychange', function f() { if (!document.hidden) { document.removeEventListener('visibilitychange', f); later(() => { if (row.isConnected) runUpd(a, st, row) }, 400) } }) }, 'go'), el('button', T('later'), closeUpd)); return;
    }
    row.querySelectorAll('button').forEach(b => { b.disabled = true });
    const p = el('p', T('dl')), bar = el('div', null, null, 'bar'), i = el('i'); bar.append(i); st.replaceChildren(p, bar);
    const h = await SC.addListener('progress', e => { i.style.width = Math.round(e.p * 100) + '%'; p.textContent = T('dl') + ' ' + Math.round(e.p * 100) + ' %' });
    try {
      await SC.downloadApk({ url: a.browser_download_url }); i.style.width = '100%'; p.textContent = T('ready'); await SC.install();
      row.replaceChildren(el('button', T('again'), () => SC.install(), 'go'), el('button', T('close'), closeUpd));
    } catch (_) {
      st.replaceChildren(el('p', T('err'))); row.replaceChildren(el('button', T('go'), () => runUpd(a, st, row), 'go'), el('button', T('close'), closeUpd));
    }
    try { h.remove() } catch (_) {}
  }

  window.NATIVE = {
    plugin: SC, tts: TTS, updCheck,
    tv: false,               // чи вміє телефон «режим для телевізора» (Android 13+)
    onLevel: null,           // (0–100) рівень звуку в цьому режимі
    tvRetry() { tvBad = false },
    // «Назад» телефону (MainActivity). true — застосунок сам щось закрив; false — згорнути
    back() { if (closeUpd()) return true; try { return !!CFG.back() } catch (e) { console.error(e); return false } },
    // блок у «ℹ️ Про застосунок» (index.html викликає його лише в APK)
    about(box) {
      css(); const old = box.querySelector('.apkbox'); if (old) old.remove();
      const d = el('div', null, null, 'apkbox'), p = el('p', T('app', { n: '…' })); SC.getInfo().then(i => { p.textContent = T('app', { n: i.versionName }) }).catch(() => {});
      const b = el('button', T('check'), () => updCheck(true)); b.id = 'apkCheck'; b.type = 'button';
      const l = el('label'), c = el('input'); c.type = 'checkbox'; c.id = 'apkAuto'; c.checked = ls.get('updAuto', true); c.addEventListener('change', () => ls.set('updAuto', c.checked)); l.append(c, el('span', T('auto')));
      d.append(p, b, l); box.append(d);
    }
  };
  SC.getInfo().then(i => { window.NATIVE.tv = !!i.tv }).catch(() => {});
  loadVoices(0);
  if (ls.get('updAuto', true)) later(() => updCheck(false), 8000);   // тихо, не частіше ніж раз на 12 годин
})();
