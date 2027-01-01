"""Общий запуск сайта для тестов SpeechRehab.

Тесты не зависят от папки конкретного компьютера: приложение берётся из корня репозитория
(папка над tests/) или из переменной окружения SR_APP. Сайт собирается во временной папке
как /SpeechRehab/ и раздаётся на свободном порту.

По умолчанию вместо больших словарей подставляются маленькие заглушки из tests/fixtures
(тесты рассчитаны на них: «корова» = «ко-ро-ва», картинка 🐮 и т. п.), а lex/ и extra-dict.json
не подключаются. SR_REAL_DICTS=1 — подключить настоящие словари.
"""
import os, shutil, tempfile, atexit, threading, http.server, functools

TESTS = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.environ.get('SR_APP') or os.path.dirname(TESTS))
FIX = os.path.join(TESTS, 'fixtures')
APP_FILES = ('index.html', 'sett.js', 'sw.js', 'manifest.json', 'icon-192.png', 'icon-512.png')
STUBS = ('dict-ru.js', 'dict-uk.js', 'dict-en.js', 'accents.js')


def make_root(real_dicts=None):
    """Временная папка с подпапкой SpeechRehab/ — корень для http-сервера."""
    real = (os.environ.get('SR_REAL_DICTS') == '1') if real_dicts is None else real_dicts
    root = tempfile.mkdtemp(prefix='srtest-')
    site = os.path.join(root, 'SpeechRehab')
    os.makedirs(site)
    if real:
        for f in os.listdir(APP):
            if f in ('tests', '.git'):
                continue
            os.symlink(os.path.join(APP, f), os.path.join(site, f))
    else:
        for f in APP_FILES:
            src = os.path.join(APP, f)
            if os.path.exists(src):
                os.symlink(src, os.path.join(site, f))
        for f in STUBS:
            shutil.copy(os.path.join(FIX, f), site)
    atexit.register(shutil.rmtree, root, True)
    return root


def serve(root, port=0):
    """Поднять http-сервер (порт 0 — любой свободный). Вернуть (сервер, адрес index.html)."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k): pass
    H = functools.partial(Quiet, directory=root)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://127.0.0.1:%d/SpeechRehab/index.html' % srv.server_address[1]


def shots_dir():
    d = os.environ.get('SR_SHOTS') or os.path.join(tempfile.gettempdir(), 'sr-shots')
    os.makedirs(d, exist_ok=True)
    return d


# --- Настройки (sett.js): группы → строки → страницы ---
def sopen(pg, page=None):
    """Открыть настройки: список групп или сразу страницу (train, wr, day, read, num, fph, ser, phr, abc, praise, time, voice, touch, home, copy, tour, view, about)."""
    pg.evaluate('p => p ? settOpen(p) : settOpen()', page); pg.wait_for_timeout(60)


def sclose(pg):
    pg.evaluate('closeSettings()'); pg.wait_for_timeout(60)


def setv(pg, page, ident, val):
    """Изменить настройку на её странице, как это делает человек, и закрыть настройки."""
    was = pg.evaluate('settIsOpen() ? (SETT.page || "-") : ""')
    if was != page: pg.evaluate('p => settOpen(p)', page)
    ok = pg.evaluate("""([id, v]) => {
      const e = document.querySelector('#sett #' + id) || document.querySelector('#sett #s_' + id); if (!e) return false;
      if (e.type === 'checkbox') { if (e.checked !== !!v) e.click(); return true; }
      if (e.tagName === 'SELECT' && ![...e.options].some(o => o.value === String(v))) return false;
      e.value = String(v); ['input', 'change'].forEach(x => e.dispatchEvent(new Event(x, { bubbles: true }))); return true; }""", [ident, val])
    assert ok, 'нет настройки %s = %s' % (ident, val)
    if not was: pg.evaluate('closeSettings()')
    pg.wait_for_timeout(60)


def yes(pg, sure=True):
    """Ответить на вопрос приложения (вместо системного confirm)."""
    pg.click('#stYes' if sure else '#stNo'); pg.wait_for_timeout(60)


# Тесты открывают приложение не в первый раз: иначе его закрывала бы «Первая настройка». first=True — действительно первый запуск.
SEED = "try { if (!localStorage.getItem('sr.test')) localStorage.setItem('sr.test', '1'); } catch (_) {}"
import playwright.sync_api as _pw
_ctx, _page = _pw.Browser.new_context, _pw.Browser.new_page
def _new_context(self, *a, first=False, **k):
    c = _ctx(self, *a, **k)
    if not first: c.add_init_script(SEED)
    return c
def _new_page(self, *a, **k):
    p = _page(self, *a, **k); p.add_init_script(SEED); return p
_pw.Browser.new_context, _pw.Browser.new_page = _new_context, _new_page


def autoyes(pg):
    """Сразу отвечать «Да» на вопросы приложения."""
    js = "new MutationObserver(() => { const y = document.querySelector('#stYes'); if (y) y.click(); }).observe(document, { childList: true, subtree: true });"
    pg.add_init_script(js)
    if pg.url != 'about:blank': pg.evaluate(js)   # страница уже открыта
