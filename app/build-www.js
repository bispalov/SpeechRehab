// Збірка www/ для APK: ті самі файли, що й на сайті, + міст до Android (capacitor.js, native.js).
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..'), OUT = path.join(__dirname, 'www');
fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT);
// Новий файл сайту — додайте і сюди, і в paths у .github/workflows/android.yml
for (const f of ['index.html', 'sett.js', 'accents.js', 'dict-en.js', 'dict-ru.js', 'dict-uk.js', 'extra-dict.json', 'manifest.json', 'icon-192.png', 'icon-512.png', 'lex'])
  fs.cpSync(path.join(ROOT, f), path.join(OUT, f), { recursive: true });
fs.copyFileSync(path.join(__dirname, 'node_modules/@capacitor/core/dist/capacitor.js'), path.join(OUT, 'capacitor.js'));
fs.copyFileSync(path.join(__dirname, 'native.js'), path.join(OUT, 'native.js'));
const p = path.join(OUT, 'index.html'); let s = fs.readFileSync(p, 'utf8');
if (!s.includes('<head>')) throw new Error('no <head>');
s = s.replace('<head>', '<head>\n<script src="capacitor.js"></script>\n<script src="native.js"></script>');
fs.writeFileSync(p, s);
const v = (s.match(/const APP_VERSION\s*=\s*(\d+)/) || [])[1]; if (!v) throw new Error('no APP_VERSION');
fs.writeFileSync(path.join(__dirname, 'version.txt'), v + '\n');
console.log('www готово, версія', v);
