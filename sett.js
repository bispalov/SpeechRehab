/* ⚙️ Настройки, вопросы, «Вид», «О приложении» и первая настройка — общий файл SeeColor, SeeSay, Govorim, MyVoice и SpeechRehab.
   Одинаковый во всех пяти: правку вносить во все. Образец — MyDay. Пункты у каждого приложения свои: SETT.init({groups}).
   Обычные <select>, галочки и ползунки остаются в разметке приложения; enhance() показывает вместо них крупные кнопки. */
'use strict';
const SETT=(()=>{
  const X={
    uk:{set:'Налаштування',close:'✕ Закрити',closeW:'Закрити',scr:'Екран',app:'Застосунок',view:'Вигляд',lang:'Мова',theme:'Тема',th:{dark:'Темна',light:'Світла',auto:'Як у системі'},txt:'Розмір тексту',tx:{m:'Звичайний',l:'Великий',xl:'Дуже великий'},txtN:'Додається до розміру шрифту, вибраного в телефоні.',
      lock:'Відкривати налаштування утриманням ⚙️',lockN:'3 секунди, щоб не збити випадково',hold:'Тримайте ⚙️ 3 секунди',copy:'Копія даних',copyN:'Збережіть копію перед зміною телефона. Завантаження замінить те, що є зараз.',copyS:'Зберегти, завантажити',tour:'Навчання',tourS:'Показати по кроках',wiz:'Перше налаштування',wizS:'Пройти перші кроки ще раз',
      web:'Це версія із сайту',webS:'Оновлюється сама',webP:'Застосунок відкрито із сайту. Коли є інтернет, він оновлюється сам. Щоб побачити нову версію, закрийте його й відкрийте знову.',apk:'Застосунок для Android (APK)',apkP:'Він установлюється окремо, зі своїм значком. Ваші дані самі туди не перейдуть: спершу збережіть тут копію, потім завантажте її там. Старий значок прибирайте, коли перевірите, що все на місці.',apkGo:'Завантажити APK',apkS:'З GitHub, остання версія',upd:'Оновлення',updNew:'Є нова версія {n}',updOk:'Версія {n}',gearUpd:'Налаштування, є оновлення',about:'Про застосунок',aboutS:'Версія {n}, автор, дані',ver:'Версія {n}',who:'Автор і код',author:'Автор',code:'Код і довідка на GitHub',lic:'Ліцензія MIT',made:'Код написав ШІ-асистент Claude (Anthropic) за завданням і під керівництвом автора.',apps:'Інші застосунки',all:'Усі застосунки автора',allN:'Бачу колір, Бачу і кажу, Говоримо разом, Мій голос, Знову слова, Мій день',
      yes:'Так',keep:'Залишити як є',noBack:'Повернути буде не можна.',more:' та інше',step:'Крок {i} з {n}',back:'← Назад',next:'Далі →',start:'Почати',look:'Як зручніше читати?',g:{who:'Для кого',kin:'Близькі',vo:'Голос',ctl:'Керування',home:'Головний екран і плитки',homeS:'Розмір плиток, що відкривати',plang:'Мова фраз'},uiLang:'Мова меню',ready:'✓ Готово',readyN:'Усе можна змінити пізніше: ⚙️.',teach:'🎓 Показати, як користуватися',load:'📂 Є копія даних: завантажити',auto:'автоматично',less:'Менше',plus:'Більше'},
    ru:{set:'Настройки',close:'✕ Закрыть',closeW:'Закрыть',scr:'Экран',app:'Приложение',view:'Вид',lang:'Язык',theme:'Тема',th:{dark:'Тёмная',light:'Светлая',auto:'Как в системе'},txt:'Размер текста',tx:{m:'Обычный',l:'Крупный',xl:'Очень крупный'},txtN:'Добавляется к размеру шрифта, выбранному в телефоне.',
      lock:'Открывать настройки удержанием ⚙️',lockN:'3 секунды, чтобы не сбить случайно',hold:'Держите ⚙️ 3 секунды',copy:'Копия данных',copyN:'Сохраните копию перед сменой телефона. Загрузка заменит то, что есть сейчас.',copyS:'Сохранить, загрузить',tour:'Обучение',tourS:'Показать по шагам',wiz:'Первая настройка',wizS:'Пройти первые шаги ещё раз',
      web:'Это версия с сайта',webS:'Обновляется сама',webP:'Приложение открыто с сайта. Когда есть интернет, оно обновляется само. Чтобы увидеть новую версию, закройте его и откройте снова.',apk:'Приложение для Android (APK)',apkP:'Оно устанавливается отдельно, со своим значком. Ваши данные сами туда не перейдут: сначала сохраните здесь копию, потом загрузите её там. Старый значок убирайте, когда проверите, что всё на месте.',apkGo:'Скачать APK',apkS:'С GitHub, последняя версия',upd:'Обновление',updNew:'Есть новая версия {n}',updOk:'Версия {n}',gearUpd:'Настройки, есть обновление',about:'О приложении',aboutS:'Версия {n}, автор, данные',ver:'Версия {n}',who:'Автор и код',author:'Автор',code:'Код и справка на GitHub',lic:'Лицензия MIT',made:'Код написан ИИ-ассистентом Claude (Anthropic) по заданию и под руководством автора.',apps:'Другие приложения',all:'Все приложения автора',allN:'Вижу цвет, Вижу и говорю, Говорим вместе, Мой голос, Снова слова, Мой день',
      yes:'Да',keep:'Оставить как есть',noBack:'Вернуть будет нельзя.',more:' и другое',step:'Шаг {i} из {n}',back:'← Назад',next:'Дальше →',start:'Начать',look:'Как удобнее читать?',g:{who:'Для кого',kin:'Близкие',vo:'Голос',ctl:'Управление',home:'Главный экран и плитки',homeS:'Размер плиток, что открывать',plang:'Язык фраз'},uiLang:'Язык меню',ready:'✓ Готово',readyN:'Всё можно изменить позже: ⚙️.',teach:'🎓 Показать, как пользоваться',load:'📂 Есть копия данных: загрузить',auto:'автоматически',less:'Меньше',plus:'Больше'},
    en:{set:'Settings',close:'✕ Close',closeW:'Close',scr:'Screen',app:'App',view:'Look',lang:'Language',theme:'Theme',th:{dark:'Dark',light:'Light',auto:'Same as system'},txt:'Text size',tx:{m:'Normal',l:'Large',xl:'Very large'},txtN:'Added to the font size chosen on the phone.',
      lock:'Open settings by holding ⚙️',lockN:'3 seconds, so nothing changes by accident',hold:'Hold ⚙️ for 3 seconds',copy:'Data backup',copyN:'Save a backup before changing phones. Loading replaces what is here now.',copyS:'Save, load',tour:'Training',tourS:'Show step by step',wiz:'First set-up',wizS:'Go through the first steps again',
      web:'This is the website version',webS:'Updates by itself',webP:'The app is open from the website. It updates by itself when there is internet. To see a new version, close it and open it again.',apk:'Android app (APK)',apkP:'It is installed separately and has its own icon. Your data does not move there by itself: first save a backup here, then load it there. Remove the old icon once you have checked that everything is in place.',apkGo:'Download the APK',apkS:'From GitHub, the latest version',upd:'Update',updNew:'New version {n} is available',updOk:'Version {n}',gearUpd:'Settings, update available',about:'About the app',aboutS:'Version {n}, author, data',ver:'Version {n}',who:'Author and code',author:'Author',code:'Code and help on GitHub',lic:'MIT licence',made:'The code is written by the AI assistant Claude (Anthropic) as instructed and supervised by the author.',apps:'Other apps',all:'All apps by the author',allN:'See Color, See & Say, Let’s talk together, My Voice, Words Again, My Day',
      yes:'Yes',keep:'Keep as is',noBack:'This cannot be undone.',more:' and more',step:'Step {i} of {n}',back:'← Back',next:'Next →',start:'Start',look:'What is easier to read?',g:{who:'For whom',kin:'Loved ones',vo:'Voice',ctl:'Control',home:'Home screen and tiles',homeS:'Tile size, what to open',plang:'Language of phrases'},uiLang:'Menu language',ready:'✓ Done',readyN:'You can change everything later: ⚙️.',teach:'🎓 Show me how to use it',load:'📂 I have a backup: load it',auto:'automatic',less:'Less',plus:'More'}};
  const CSS=`
.sx{--sc:var(--card,var(--card-bg));--sl:var(--line,var(--border));--sa:var(--acc,var(--accent))}
#sett.sx{padding:0 0 calc(40px + env(safe-area-inset-bottom));gap:0}
.st-h{display:flex;align-items:center;gap:8px;position:sticky;top:0;z-index:5;background:var(--navy);color:#fff;border-bottom:3px solid #F2B705;padding:calc(6px + env(safe-area-inset-top)) 8px 6px;margin:0}
.sx .st-h h2,.st-h h2{flex:1 1 0;min-width:0;margin:0 4px;color:#fff;font-size:max(17px,min(calc(23px*var(--ts,1)),6.6vw));line-height:1.15;overflow-wrap:break-word}
.sx .st-h button,.st-h button{flex:none;width:auto;min-height:52px;margin:0;padding:6px 12px;border:2px solid rgba(255,255,255,.5);border-radius:14px;background:rgba(255,255,255,.14);color:#fff;font-weight:700;font-size:max(15px,min(calc(17px*var(--ts,1)),5vw))}
.st-b{display:flex;flex-direction:column;gap:10px;padding:12px}.st-b>*{margin-top:0;margin-bottom:0}.st-b>[hidden]{display:none}
.st-o,.sx label.so{display:flex;align-items:center;gap:10px;position:relative;box-sizing:border-box;width:100%;min-width:0;min-height:60px;margin:0;padding:8px 12px;text-align:left;text-decoration:none;cursor:pointer;background:var(--sc);color:var(--ink);border:2px solid var(--sl);border-radius:14px;font-weight:600;font-size:calc(19px*var(--ts,1));line-height:1.2}
.st-o .i{flex:none;width:32px;text-align:center;font-size:26px}.st-o .b{flex:1 1 0;min-width:0;overflow-wrap:break-word}.st-o .k{flex:none;width:22px;text-align:center;font-size:20px}
.st-o .t{font-size:max(15px,min(1em,7.2vw))}.st-o .s,.sx label.so .s{display:block;margin-top:2px;font-size:calc(16px*var(--ts,1));font-weight:500;color:var(--mute)}
.st-o.on,.sx label.so.on{border-color:var(--ok);color:var(--ok)}.st-o.op{border-color:var(--hi)}.st-o.op .t{color:var(--hit)}.st-o.new{border-color:var(--hi)}.st-o.new .s{color:var(--hit)}
.st-o:disabled{opacity:.5}
.st-sub{display:flex;flex-direction:column;gap:8px;margin-left:6px;padding-left:8px;border-left:3px solid var(--hi)}
.sx label.so input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;box-shadow:none;cursor:pointer}
.sx label.so>span{flex:1 1 0;min-width:0;overflow-wrap:break-word}.sx label.so::after{content:"";flex:none;width:22px;text-align:center;font-size:20px}.sx label.so.on::after{content:"✓"}
.sx label.so:focus-within,.st-o:focus-visible,.st-seg button:focus-visible{outline:3px solid var(--sa);outline-offset:2px}
.sx select.st-src{position:absolute!important;width:2px!important;height:2px!important;min-width:0!important;min-height:0!important;padding:0!important;margin:0!important;border:0!important;opacity:0!important;pointer-events:none}
.st-l{margin:4px 0 0;font-size:calc(18px*var(--ts,1));font-weight:600;color:var(--ink)}.st-g{margin:10px 0 0!important;font-size:calc(19px*var(--ts,1));font-weight:700;color:var(--hit)}
.st-n{margin:0;font-size:calc(16px*var(--ts,1));font-weight:500;line-height:1.35;color:var(--mute);overflow-wrap:break-word}.st-w{margin:0;font-size:calc(18px*var(--ts,1));font-weight:500;line-height:1.35;color:var(--no)}.st-p{margin:0;overflow-wrap:break-word;font-size:calc(18px*var(--ts,1));line-height:1.35}
.st-t{margin:4px 0;text-align:center;font-weight:700;font-size:max(20px,min(calc(27px*var(--ts,1)),8vw));line-height:1.15;overflow-wrap:break-word}.st-c{text-align:center}
.st-seg{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(min(100%,calc(92px*var(--ts,1))),1fr))}.st-seg.n4,.st-seg.n2{grid-template-columns:repeat(auto-fit,minmax(min(100%,calc(108px*var(--ts,1))),1fr))}
.sx .st-seg button,.st-seg button{min-width:0;min-height:56px;width:auto;margin:0;padding:4px 5px;background:var(--sc);color:var(--ink);border:2px solid var(--sl);border-radius:14px;font-weight:600;font-size:max(16px,min(calc(17px*var(--ts,1)),5.4vw));line-height:1.15;overflow-wrap:break-word}
.sx .st-seg button.sel,.st-seg button.sel{border:3px solid var(--hi);color:var(--hit)}.st-seg button:disabled{opacity:.5}
.st-rng{display:flex;align-items:center;gap:8px}.st-rng input{flex:1 1 0;min-width:0;width:auto;margin:0;text-align:center}.sx .st-rng button,.st-rng button{flex:none;width:64px;min-height:56px;margin:0;padding:0;background:var(--sc);color:var(--ink);border:2px solid var(--sl);border-radius:14px;font-size:26px;font-weight:700}
.st-btn{box-sizing:border-box;width:100%;min-height:60px;margin:0;padding:8px 12px;background:var(--sc);color:var(--ink);border:2px solid var(--sl);border-radius:14px;font-weight:600;font-size:calc(19px*var(--ts,1));line-height:1.2;overflow-wrap:break-word}
.st-btn.go{min-height:70px;border:3px solid var(--ok);color:var(--ok);font-size:calc(22px*var(--ts,1))}.st-btn.no{border-color:var(--no);color:var(--no)}.st-btn.q{color:var(--mute)}.st-btn:disabled{opacity:.6}
.sx .st-in{box-sizing:border-box;width:100%;min-width:0;min-height:56px;margin:0;padding:8px 12px;background:var(--bg);color:var(--ink);border:2px solid var(--sl);border-radius:14px;font:inherit;font-weight:600;font-size:calc(19px*var(--ts,1));user-select:text}.st-f{display:flex;flex-direction:column;gap:6px}
.st-row{display:flex;gap:8px}.st-row>*{flex:1 1 0;min-width:0;width:auto}
.st-bar{height:16px;border-radius:8px;overflow:hidden;background:var(--sl)}.st-bar i{display:block;height:100%;width:0;background:var(--ok)}.st-news{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--sc);border-radius:12px;padding:12px;font-size:calc(17px*var(--ts,1));font-weight:500;line-height:1.35}
#stAsk{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:14px;background:rgba(0,0,0,.72);color:var(--ink)}
#stAsk>div{box-sizing:border-box;width:min(100%,520px);max-height:100%;overflow-y:auto;overscroll-behavior:contain;display:flex;flex-direction:column;gap:10px;padding:16px;background:var(--bg);border:3px solid var(--hi);border-radius:18px}
#stAsk .st-t{font-size:min(calc(23px*var(--ts,1)),7vw)}
#setup.sx{position:fixed;inset:0;z-index:90;display:flex;flex-direction:column;gap:0;padding:0;margin:0;max-width:none;max-height:none;overflow-y:auto;overscroll-behavior:contain;background:var(--bg);color:var(--ink)}#setup.sx>.st-b{flex:1 0 auto}#setup .st-sp{flex:1 1 auto}
.st-upd{position:relative;overflow:visible!important}.st-upd::after{content:"🔄";position:absolute;right:-5px;bottom:-9px;width:28px;height:28px;box-sizing:border-box;display:flex;align-items:center;justify-content:center;font-size:15px;line-height:1;background:#12181F;border:2px solid #F2B705;border-radius:50%;pointer-events:none}
.st-hold{position:relative}.st-hold::before{content:"";position:absolute;left:4px;right:4px;bottom:3px;height:6px;border-radius:3px;background:#F2B705;transform-origin:left;animation:stHold 3s linear both}@keyframes stHold{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media(max-width:340px){.sx *{hyphens:auto}}
@media(min-width:301px) and (max-width:519px){.st-seg.n4{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:300px){.st-o .i{width:26px;font-size:21px}.st-o,.sx label.so{gap:7px;padding:8px}.st-b{padding:8px}.st-h button{padding:4px 7px}}`;
  let heldOk=false,C=null,grp='',page='',listTop=0,lent=null,askOff=null,WZ=null;
  const T=()=>X[C&&C.lang()]||X.uk,f=(s,o)=>s.replace(/\{(\w+)\}/g,(_,k)=>o[k]);
  const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
  const btn=(c,x,on)=>{const b=el('button',c,x);b.type='button';b.addEventListener('click',on);return b};
  // Строка: значок, название, пояснение, справа ▶ / ▼ / ✓
  function opt(i,t,s,k,on,c){const b=btn('st-o'+(c?' '+c:''),null,on||(()=>{}));if(i)b.append(el('span','i',i));const x=el('span','b');x.append(el('span','t',t));if(s)x.append(el('span','s',s));b.append(x,el('span','k',k||''));return b}
  function link(i,t,s,url,id){const a=el('a','st-o');a.href=url;a.target='_blank';a.rel='noopener';if(id)a.id=id;const x=el('span','b');x.append(el('span','t',t));if(s)x.append(el('span','s',s));a.append(el('span','i',i),x,el('span','k','▶'));return a}
  function toggle(i,t,s,get,set,id){const b=opt(i,t,s,'',()=>{set(!get());dr()});if(id)b.id=id;const dr=()=>{const v=!!get();b.classList.toggle('on',v);b.setAttribute('aria-pressed',v);b.lastChild.textContent=v?'✓':''};dr();return b}
  function seg(opts,get,set,id){const g=el('div','st-seg n'+opts.length);if(id)g.id=id;g.setAttribute('role','group');opts.forEach(([v,x])=>{const b=btn(get()===v?'sel':'',x,()=>{set(v);g.querySelectorAll('button').forEach(y=>{y.classList.toggle('sel',y===b);y.setAttribute('aria-pressed',y===b)})});b.dataset.v=v;b.setAttribute('aria-pressed',get()===v);g.append(b)});return g}

  /* ---- окна: вопрос и выбор из списка (вместо confirm и системного списка) ---- */
  function over(...k){closeAsk();const o=el('div','sx'),d=el('div'),was=document.activeElement;o.id='stAsk';o.setAttribute('role','dialog');o.setAttribute('aria-modal','true');d.append(...k);o.append(d);document.body.append(o);
    const fb=d.querySelector('button');if(fb)fb.focus({preventScroll:true});o.addEventListener('click',e=>{e.stopPropagation();if(e.target===o)closeAsk()});o._was=was;return o}
  function closeAsk(){const o=document.getElementById('stAsk');if(!o)return false;const g=askOff;askOff=null;o.remove();if(o._was&&o._was.isConnected)o._was.focus({preventScroll:true});if(g)g();return true}
  // ask('Удалить все цвета?') → Promise<true|false>. n — пояснение ('' — без него), yes/no — надписи
  function ask(t,o){o=o||{};return new Promise(ok=>{const end=v=>{askOff=null;closeAsk();ok(v)},n=o.n==null?T().noBack:o.n;
    const k=btn('st-btn',o.no||T().keep,()=>end(false)),y=btn('st-btn '+(o.go?'go':'no'),o.yes||T().yes,()=>end(true));k.id='stNo';y.id='stYes';
    const [a,b]=C&&C.yesFirst||o.go?[y,k]:[k,y];over(el('p','st-t',t),...(n?[el('p','st-p st-c',n)]:[]),a,b);askOff=()=>ok(false)})}

  /* ---- крупные кнопки вместо галочек, списков и ползунков ---- */
  const fire=(e,...n)=>n.forEach(x=>e.dispatchEvent(new Event(x,{bubbles:true})));
  const cap=s=>s&&s[0].toLocaleUpperCase()+s.slice(1),clean=s=>cap(s.replace(/[\u{1F319}\u{2600}\u{1F4F1}\u{FE0F}]/gu,'').replace(/\s+/g,' ').trim());
  function enhance(box){
    box.querySelectorAll('input[type=checkbox]').forEach(c=>{const l=c.closest('label');if(!l||l.classList.contains('so'))return;l.classList.add('so')});
    box.querySelectorAll('input[type=range],input[type=number]').forEach(r=>{if(r.closest('.st-rng'))return;const w=el('div','st-rng'),mv=d=>()=>{const st=+r.step||1,k=r.type==='range'&&(r.max-r.min)/st>40?5:1,v=Math.min(r.max===''?1/0:+r.max,Math.max(r.min===''?-1/0:+r.min,(+r.value||0)+d*st*k));r.value=+v.toFixed(3);fire(r,'input','change')};
      r.before(w);const a=btn('','−',mv(-1)),b=btn('','+',mv(1));a.setAttribute('aria-label',T().less);b.setAttribute('aria-label',T().plus);w.append(a,r,b)});
    box.querySelectorAll('select').forEach(s=>{if(!s.classList.contains('st-src')){s.classList.add('st-src');s.tabIndex=-1;s.setAttribute('aria-hidden','true');const g=el('div','st-pick');s.after(g);new MutationObserver(()=>pick(s)).observe(s,{childList:true,attributes:true,attributeFilter:['disabled','hidden']})}});
    sync(box)}
  function pick(s){const g=s.nextElementSibling;if(!g||!g.classList.contains('st-pick'))return;const O=[...s.options].map(o=>[o.value,clean(o.textContent)]),sig=JSON.stringify([O,s.value,s.disabled,s.hidden,T().auto]);if(g._s===sig)return;g._s=sig;const had=g.contains(document.activeElement)?[...g.querySelectorAll('button')].indexOf(document.activeElement):-1;g.textContent='';g.hidden=s.hidden;
    const set=v=>{if(s.value===v)return;s.value=v;fire(s,'input','change');sync(s.closest('.sx')||document.body)},cur=O.find(o=>o[0]===s.value);
    if(O.length>1&&O.length<6&&O.every(o=>o[1].length<17&&o[1].split(/[\s-]/).every(w=>w.length<12))){g.append(seg(O,()=>s.value,set))}
    else g.append(opt('',cur?cur[1]:T().auto,'','▶',()=>{const ti=s.dataset.t||labelOf(s);over(...(ti?[el('p','st-t',ti)]:[]),...(O.length?O:[['',T().auto]]).map(([v,x])=>{const b=opt('',x,'',v===s.value?'✓':'',()=>{closeAsk();set(v)},v===s.value?'on':'');b.dataset.v=v;return b}),btn('st-btn q',T().closeW,closeAsk))}));
    g.querySelectorAll('button').forEach(b=>b.disabled=s.disabled);if(had>=0){const b=g.querySelectorAll('button')[had];if(b)b.focus({preventScroll:true})}}
  function labelOf(s){const l=s.closest('label')||(s.id&&document.querySelector('label[for="'+s.id+'"]'))||(s.previousElementSibling&&/LABEL|SPAN|P/.test(s.previousElementSibling.tagName)?s.previousElementSibling:null);if(!l)return'';const n=l.cloneNode(true);n.querySelectorAll('select,input,button,.st-pick,.fn,.note').forEach(x=>x.remove());return n.textContent.replace(/[:\s]+$/,'').trim()}
  function sync(box){if(!box)return;box.querySelectorAll('label.so input').forEach(c=>{const l=c.closest('label');l.classList.toggle('on',c.checked);l.style.opacity=c.disabled?.5:''});box.querySelectorAll('select.st-src').forEach(pick)}
  ['change','click'].forEach(ev=>document.addEventListener(ev,e=>{const b=e.target.closest&&e.target.closest('.sx');if(!b)return;if(ev==='change')sync(b);setTimeout(()=>{if(b.isConnected)sync(b)},0)}));

  /* ---- список групп и страницы ---- */
  const upd=()=>{const u=window.NATIVE&&NATIVE.upd;return u&&u.found?u.found():null};
  const GR={
    view:()=>({p:'view',i:'🎨',n:T().view,s:[C.langs.find(l=>l[0]===C.look.lang())[1],T().th[C.look.theme()],T().tx[C.look.txt()]].join(' · '),draw:drawView}),
    lock:()=>({i:'🔒',n:T().lock,s:T().lockN,chk:[locked,v=>{try{localStorage.setItem(C.key+'lock',v?'1':'0')}catch(_){}}],id:'setLock'}),
    upd:()=>window.NATIVE&&NATIVE.upd?{p:'upd',i:'🔄',n:T().upd,s:upd()?f(T().updNew,upd()):f(T().updOk,{n:C.about().ver}),draw:b=>NATIVE.upd.page(b),hot:!!upd()}:{p:'web',i:'🌐',n:T().web,s:T().webS,draw:drawWeb},   // на сайте вместо «Обновления»: видно, что это не APK
    about:()=>({p:'about',i:'ℹ️',n:T().about,s:f(T().aboutS,{n:C.about().ver}),draw:drawAbout}),
    wiz:()=>({p:'wiz',i:'🚀',n:T().wiz,s:T().wizS,go:()=>{C.close();setTimeout(()=>wiz(),200)}})
  };
  const groups=()=>C.groups(T(),GR).map(g=>({...g,rows:g.rows.filter(Boolean)}));
  const head=(t,on,id)=>{const d=el('div','st-h'),x=btn('x',T().close,on);if(id)x.id=id;d.append(el('h2','',t),x);return d};
  const root=()=>C.root();
  function giveBack(){if(lent){lent.home.append(lent.el);lent=null}}
  function rowEl(r){if(r.chk)return toggle(r.i,r.n,r.s,r.chk[0],r.chk[1],r.id);const b=opt(r.i,r.n,r.s,'▶',()=>r.go?r.go():show(r.p),r.hot?'new':'');if(r.p)b.dataset.p=r.p;return b}
  function draw(keep){const d=root();if(!d)return;if(page)return drawPage(keep);giveBack();const y=keep?d.scrollTop:0;d.classList.add('sx');d.textContent='';d.append(head(T().set,()=>C.close(),'stClose'));const m=el('div','st-b');d.append(m);
    groups().forEach(g=>{const R=g.rows,one=R.length===1&&!R[0].chk,op=grp===g.g,hot=R.some(r=>r.hot);const nm=R.filter(r=>!r.chk).map(r=>r.n.replace('?','')),li=(nm.length>4?nm.slice(0,3):nm).map((x,i)=>i?x[0].toLowerCase()+x.slice(1):x).join(', ')+(nm.length>4?T().more:'');
      const b=opt(g.i,g.n,hot?'🔄 '+f(T().updNew,upd()):g.s||(one?R[0].s:li),op&&!one?'▼':'▶',()=>{if(one){grp=g.g;return R[0].go?R[0].go():show(R[0].p)}grp=op?'':g.g;draw(true);if(!op)top(g.g);const q=root().querySelector('[data-g="'+g.g+'"]');if(q)q.focus({preventScroll:true})},'st-gr'+(op&&!one?' op':'')+(hot?' new':''));
      b.dataset.g=g.g;if(!one)b.setAttribute('aria-expanded',op);m.append(b);if(op&&!one){const s=el('div','st-sub');R.forEach(r=>s.append(rowEl(r)));m.append(s)}});
    d.scrollTop=y}
  function top(g){const d=root(),q=d&&d.querySelector('[data-g="'+g+'"]');if(!q)return;for(let i=0;i<2;i++)d.scrollTop+=q.getBoundingClientRect().top-d.querySelector('.st-h').getBoundingClientRect().bottom-10}
  const find=p=>{for(const g of groups())for(const r of g.rows)if(r.p===p)return{g,r};return null};
  function drawPage(keep){const d=root(),z=find(page);if(!z){page='';return draw()}giveBack();const y=keep?d.scrollTop:0;d.classList.add('sx');d.textContent='';d.append(head(z.r.n,back,'stClose'));const m=el('div','st-b');m.dataset.p=page;d.append(m);
    if(z.r.el){const e=typeof z.r.el==='string'?document.querySelector(z.r.el):z.r.el;lent={el:e,home:e.parentElement};m.append(e);e.classList.add('st-b');e.style.padding=0}if(z.r.draw)z.r.draw(m);enhance(m);d.scrollTop=y}
  function show(p){const d=root();if(d&&!page)listTop=d.scrollTop;const z=find(p);if(!z)return;if(z.r.go)return z.r.go();page=p;grp=z.g.g;drawPage()}
  // open(x): x — страница (✕ вернёт с неё в список) или группа, которую раскрыть в списке
  function open(x){page='';const z=x&&find(x),gs=groups();grp=z?z.g.g:gs.some(g=>g.g===x)?x:'';draw();if(grp)top(grp);if(z&&!z.r.go){listTop=root().scrollTop;show(x)}}
  function back(){if(closeAsk())return true;if(WZ&&document.getElementById('setup')){if(WZ.i>0){WZ.i--;wizDraw();return true}return false}if(page&&root()){page='';draw();const d=root();if(d)d.scrollTop=listTop;return true}return false}
  function closed(){closeAsk();giveBack();page=''}

  /* ---- общие страницы ---- */
  const lab=x=>el('p','st-l',x);
  function look(m){m.append(lab(T().txt),seg(Object.entries(T().tx),C.look.txt,v=>{C.look.setTxt(v)},'stTxt'),el('p','st-n',T().txtN),lab(T().theme),seg(Object.entries(T().th),C.look.theme,v=>{C.look.setTheme(v)},'stTheme'))}
  function drawView(m){const V=C.look.ui;m.append(lab(V?T().uiLang:T().lang),seg(V?V.list():C.langs,V?V.get:C.look.lang,v=>{(V?V.set:C.look.setLang)(v);if(root()&&page==='view')draw(true);badge()},'stLang'));look(m);if(C.viewMore)C.viewMore(m)}
  function drawWeb(m){const t=T();m.append(el('p','st-p',t.webP));if(!/Android/i.test(navigator.userAgent))return;   // iPhone и компьютеру APK не нужен
    m.append(el('p','st-g',t.apk),el('p','st-p',t.apkP),opt('💾',t.copy,t.copyS,'▶',()=>show('copy')),link('⬇️',t.apkGo,t.apkS,'https://github.com/bispalov/'+C.about().repo+'/releases/latest/download/'+C.about().repo+'.apk','webApk'))}
  function drawAbout(m){const a=C.about(),G='https://github.com/bispalov';m.append(el('p','st-t',a.name),el('p','st-p st-c',f(T().ver,{n:a.ver})),el('p','st-p',a.who),el('p','st-w',a.warn),el('p','st-n',a.priv));if(a.more)a.more(m);
    m.append(el('p','st-g',T().who),link('👤',T().author,'@bispalov',G,'abAuthor'),link('📄',T().code,T().lic,G+'/'+a.repo,'abSrc'),el('p','st-n',T().made),el('p','st-g',T().apps),link('🌐',T().all,T().allN,'https://bispalov.github.io/'+C.lang()+'/','abAll'))}

  /* ---- первая настройка: язык → вид → свои шаги приложения → готово ---- */
  function wiz(){WZ={i:0};wizDraw()}
  function wizEnd(teach){WZ=null;const d=document.getElementById('setup');if(d)d.remove();C.wiz.done(teach)}
  function wizDraw(){let d=document.getElementById('setup');if(!d){d=el('div');d.id='setup';d.setAttribute('role','dialog');document.body.append(d)}d.className='sx';d.textContent='';const own=C.wiz.steps(),N=own.length+3,i=WZ.i,a=C.about();
    d.append(head(T().wiz,()=>wizEnd(false),'stWizX'));const m=el('div','st-b');m.append(el('p','st-n st-c',f(T().step,{i:i+1,n:N})));d.append(m);const next=()=>{WZ.i++;wizDraw()};
    if(i===0){m.append(el('p','st-t','Мова · Язык · Language'),seg(C.langs,C.look.lang,v=>{C.look.setLang(v);wizDraw()},'suLang'),el('p','st-p',a.who),el('p','st-n',a.warn));if(C.wiz.load)m.append(btn('st-btn',T().load,C.wiz.load))}
    else if(i===1){m.append(el('p','st-t',T().look));look(m)}
    else if(i<N-1){const s=own[i-2];m.append(el('p','st-t',s.t));s.draw(m,next,wizEnd);enhance(m)}
    else{m.append(el('p','st-t',T().ready),el('p','st-p st-c',T().readyN));if(C.wiz.teach!==false){const b=btn('st-btn',T().teach,()=>wizEnd(true));b.id='suTeach';m.append(b)}}
    const r=el('div','st-row'),g=btn('st-btn go',i<N-1?T().next:T().start,()=>i<N-1?next():wizEnd(false));g.id='suNext';if(i)r.append(btn('st-btn go q',T().back,()=>{WZ.i--;wizDraw()}));r.append(g);m.append(el('div','st-sp'),r);d.scrollTop=0}
  // Один ответ из списка: [[значение, надпись, пояснение]]
  function choice(opts,get,set){const g=el('div','st-b');g.style.padding=0;const dr=()=>{g.textContent='';opts.forEach(([v,t,s])=>{const on=get()===v,b=opt('',t,s,on?'✓':'',()=>{set(v);dr()},on?'on':'');b.dataset.v=v;b.setAttribute('aria-pressed',on);g.append(b)})};dr();return g}

  /* ---- помощник форм: «Название (пояснение)» сам делит на название и пояснение ---- */
  const split=(x,n)=>{const m=!n&&x.match(/^(.{4,}?) \((.+)\)$/);return m?[m[1],cap(m[2])]:[x,n]};
  const F={
    sel(b,id,label,opts,get,set,note){const [x,n]=split(label,note),s=el('select'),l2=el('label','st-l',x);l2.htmlFor=id;s.id=id;s.dataset.t=x;opts.forEach(([v,t])=>{const o=el('option',null,t);o.value=String(v);s.append(o)});s.value=String(get());s.addEventListener('change',()=>set(s.value));b.append(l2,s);if(n)b.append(el('p','st-n',n));return s},
    chk(b,id,label,get,set,note){const [t,n]=split(label,note),l=el('label','so'),c=el('input'),x=el('span',null,t);c.type='checkbox';c.id=id;c.checked=!!get();c.addEventListener('change',()=>set(c.checked));if(n)x.append(el('span','s',n));l.append(c,x);b.append(l);return c},
    txt(b,id,label,get,set,type,area,note){const [t,n]=split(label,note),l=el('label','st-f'),i=el(area?'textarea':'input','st-in');if(area)i.rows=2;else i.type=type||'text';i.id=id;i.value=get()||'';['input','change'].forEach(e=>i.addEventListener(e,()=>set(i.value)));l.append(el('span','st-l',t),i);if(n)l.append(el('span','st-n',n));b.append(l);return i},
    rng(b,id,label,min,max,step,get,set){const t=v=>label+': '+v,l=el('label','st-l',t(get())),i=el('input');l.htmlFor=id;Object.assign(i,{type:'range',id,min,max,step});i.value=get();i.addEventListener('input',()=>{set(+i.value);l.textContent=t(get())});b.append(l,i);return i},
    btn(b,id,label,on,cls){const x=btn('st-btn'+(cls?' '+cls:''),label,on);x.id=id;b.append(x);return x},
    note(b,x){b.append(el('p','st-n',x))},grp(b,x){b.append(el('p','st-g',x))}
  };

  /* ---- ⚙️: значок обновления и вход удержанием ---- */
  function locked(){try{return localStorage.getItem(C.key+'lock')==='1'}catch(_){return false}}
  function badge(){const g=C&&document.querySelector(C.gear);if(!g)return;const u=!!upd();g.classList.toggle('st-upd',u);if(u)g.setAttribute('aria-label',T().gearUpd);else if(g.getAttribute('aria-label')!==T().set)g.setAttribute('aria-label',T().set);const d=root();if(d&&d.isConnected&&d.querySelector('.st-gr'))draw(true)}
  function hold(){let t=null,ok=false;const G=e=>e.target.closest&&e.target.closest(C.gear);const off=()=>{clearTimeout(t);t=null;document.querySelectorAll('.st-hold').forEach(x=>x.classList.remove('st-hold'))};
    addEventListener('pointerdown',e=>{const g=G(e);ok=false;if(!g||!locked())return;g.classList.add('st-hold');t=setTimeout(()=>{off();ok=heldOk=true;g.click();ok=heldOk=false},3000)},true);
    ['pointerup','pointercancel','pointerleave','blur'].forEach(x=>addEventListener(x,off,true));addEventListener('contextmenu',e=>{if(G(e)&&locked())e.preventDefault()},true);
    // с клавиатуры (Enter, экранный диктор) ⚙️ открывается сразу: блокировка — от случайного касания
    addEventListener('click',e=>{if(!G(e)||!locked()||ok||(e.isTrusted&&e.detail===0))return;e.stopImmediatePropagation();e.preventDefault();C.toast(T().hold)},true)}
  function init(c){C=c;const s=el('style','',CSS);s.id='stCss';document.head.append(s);hold();badge()}
  return{F,init,open,show,draw,back,closed,enhance,sync,ask,wiz,badge,opt,btn,seg,toggle,choice,el,closeAsk,t:T,get page(){return page},get group(){return grp},get _c(){return C},_g:GR,/* ⚙️ удержана 3 секунды: приложению с выбором «удержанием» не гасить это нажатие */get held(){return heldOk},get wizOn(){return!!document.getElementById('setup')},/* первая настройка не на первом шаге: «Назад» есть куда */get wizBack(){return!!(WZ&&WZ.i>0&&document.getElementById('setup'))}};
})();
