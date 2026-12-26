package io.github.bispalov.speechrehab;

import android.Manifest;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.media.AudioManager;
import android.media.MediaScannerConnection;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.print.PageRange;
import android.print.PrintAttributes;
import android.print.PrintDocumentAdapter;
import android.print.PrintManager;
import android.provider.MediaStore;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.util.Base64;
import android.view.WindowManager;
import androidx.core.content.FileProvider;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;

/**
 * «Знову слова» — те, чого не вміє WebView Android (сайту цей файл не стосується):
 *  srStart / srStop / srAbort — розпізнавання мовлення самого Android (SpeechRecognizer).
 *      Події "sr" {id, type: ready|begin|partial|final|error, texts, conf, code}. Один виклик srStart = одна фраза;
 *      повторні запуски, довгі паузи й інтерфейс SpeechRecognition — у native.js;
 *  getInfo      — версія APK (versionCode = номер релізу vN), чи є в телефоні розпізнавання;
 *  saveFile     — зберегти файл у «Завантаження» (зображення — у «Галерею», Pictures/SpeechRehab);
 *  share, readClipboard, writeClipboard, keepAwake, openUrl, print;
 *  downloadApk, canInstall, openInstallSettings, install — оновлення із застосунку.
 */
@CapacitorPlugin(
    name = "SpeechRehabNative",
    permissions = { @Permission(alias = "mic", strings = { Manifest.permission.RECORD_AUDIO }) }
)
public class SpeechRehabNativePlugin extends Plugin {

    private static final String RELEASES = "https://github.com/bispalov/SpeechRehab/releases/download/";
    private final Handler ui = new Handler(Looper.getMainLooper());

    // ---------------------------------------------------------------- розпізнавання мовлення

    private SpeechRecognizer sr;
    private int srId = 0;             // сеанс, події якого зараз приймаються (0 — жоден); лише головний потік
    private int srCancelled = 0;      // сеанси з номером не більшим за цей уже скасовано (поки питали дозвіл)
    private boolean muted = false;
    private boolean foreign = false;  // у телефоні грає чужа музика чи голос — гучність не чіпаємо
    private final Runnable unmute = this::unmuteNow;

    @PluginMethod
    public void srStart(PluginCall call) {
        if (getPermissionState("mic") == PermissionState.GRANTED) srBegin(call);
        else requestPermissionForAlias("mic", call, "srPermission");
    }

    @PermissionCallback
    private void srPermission(PluginCall call) {
        if (getPermissionState("mic") == PermissionState.GRANTED) srBegin(call);
        else call.reject("microphone permission denied", "not-allowed");
    }

    private void srBegin(final PluginCall call) {
        final int id = call.getInt("id", 0);
        final String lang = call.getString("lang", "uk-UA");
        final int max = call.getInt("max", 1);
        final boolean offline = Boolean.TRUE.equals(call.getBoolean("offline", false));
        final boolean series = Boolean.TRUE.equals(call.getBoolean("series", false));
        final boolean restart = Boolean.TRUE.equals(call.getBoolean("restart", false));
        ui.post(() -> {
            if (id <= srCancelled) { call.resolve(); return; }
            if (!SpeechRecognizer.isRecognitionAvailable(getContext())) { call.reject("no recognition service", "no-service"); return; }
            try {
                srDestroy();
                Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                i.putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang);
                i.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, Math.max(1, max));
                i.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
                i.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, getContext().getPackageName());
                if (offline) i.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
                if (!series) {
                    // Одна фраза: людині з афазією потрібні довші паузи між словами (частина телефонів це враховує)
                    i.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 2500L);
                    i.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 2500L);
                }
                if (restart) muteFor(3000);   // повторний запуск — без сигналу «слухаю»
                else checkForeign();
                srId = id;
                sr = SpeechRecognizer.createSpeechRecognizer(getContext());
                sr.setRecognitionListener(new Listener(id, series));
                sr.startListening(i);
                call.resolve();
            } catch (Exception e) {
                srDestroy();
                unmuteNow();
                call.reject(String.valueOf(e.getMessage()), "client");
            }
        });
    }

    /** Договорили: Android віддасть те, що встиг розпізнати (final або error). */
    @PluginMethod
    public void srStop(PluginCall call) {
        final int id = call.getInt("id", 0);
        ui.post(() -> {
            if (sr != null && id == srId) try { sr.stopListening(); } catch (Exception ignored) {}
            call.resolve();
        });
    }

    /** Скасувати сеанс: подій від нього більше не буде. */
    @PluginMethod
    public void srAbort(PluginCall call) {
        final int id = call.getInt("id", 0);
        final boolean reset = Boolean.TRUE.equals(call.getBoolean("reset", false));   // сторінка завантажилась заново — номери сеансів з початку
        ui.post(() -> {
            if (reset) { srCancelled = 0; srDestroy(); }
            else if (id > srCancelled) srCancelled = id;
            if (id >= srId) srDestroy();
            unmuteNow();
            call.resolve();
        });
    }

    private void srDestroy() {
        SpeechRecognizer r = sr;
        sr = null;
        srId = 0;
        if (r != null) {
            try { r.cancel(); } catch (Exception ignored) {}
            try { r.destroy(); } catch (Exception ignored) {}
        }
    }

    private void srEmit(int id, String type, Bundle b, int code) {
        if (id != srId) return;
        JSObject o = new JSObject();
        o.put("id", id);
        o.put("type", type);
        if (code != 0) o.put("code", code);
        if (b != null) {
            JSArray texts = new JSArray(), conf = new JSArray();
            ArrayList<String> list = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
            float[] c = b.getFloatArray(SpeechRecognizer.CONFIDENCE_SCORES);
            ArrayList<String> tail = "partial".equals(type) ? b.getStringArrayList("android.speech.extra.UNSTABLE_TEXT") : null;
            if (list != null) for (int k = 0; k < list.size(); k++) {
                String s = list.get(k) == null ? "" : list.get(k);
                if (tail != null && k < tail.size() && tail.get(k) != null) s += tail.get(k);
                texts.put(s);
                conf.put((Object) Double.valueOf(c != null && k < c.length && c[k] >= 0 ? Math.round(c[k] * 1000) / 1000.0 : 0));
            }
            o.put("texts", texts);
            o.put("conf", conf);
        }
        notifyListeners("sr", o);
    }

    private class Listener implements RecognitionListener {
        private final int id;
        private final boolean series;
        private boolean ended = false;    // фраза закінчилась: далі можливий сигнал самої служби
        private boolean done = false;     // після final/error Android інколи надсилає ще один error

        Listener(int id, boolean series) { this.id = id; this.series = series; }

        @Override public void onReadyForSpeech(Bundle p) {
            if (id == srId && muted) { ui.removeCallbacks(unmute); ui.postDelayed(unmute, 350); }
            // Сигнал «слухаю» вже стих, сигналу кінця ще немає — видно, чи грає щось чуже
            if (series) ui.postDelayed(() -> { if (id == srId && !ended) checkForeign(); }, 1200);
            srEmit(id, "ready", null, 0);
        }
        @Override public void onBeginningOfSpeech() { srEmit(id, "begin", null, 0); }
        @Override public void onRmsChanged(float v) {}
        @Override public void onBufferReceived(byte[] b) {}
        // Безперервне слухання: сигнал кінця фрази теж не потрібен — одразу буде новий запуск
        @Override public void onEndOfSpeech() { quietEnd(4000); }
        @Override public void onPartialResults(Bundle b) { if (!done) srEmit(id, "partial", b, 0); }
        @Override public void onResults(Bundle b) { if (done) return; done = true; ended = true; srEmit(id, "final", b, 0); }
        @Override public void onError(int code) { if (done) return; done = true; quietEnd(1500); srEmit(id, "error", null, code); }
        @Override public void onEvent(int t, Bundle p) {}
        private void quietEnd(long ms) { ended = true; if (series && id == srId) muteFor(ms); }
    }

    /** Лише коли сама служба мовчить: її власний сигнал isMusicActive() теж вважає музикою, і приглушення не вмикалось би. */
    private void checkForeign() {
        try { foreign = ((AudioManager) getContext().getSystemService(Context.AUDIO_SERVICE)).isMusicActive(); }
        catch (Exception ignored) { foreign = false; }
    }

    private void muteFor(long ms) {
        ui.removeCallbacks(unmute);
        if (!muted) try {
            AudioManager am = (AudioManager) getContext().getSystemService(Context.AUDIO_SERVICE);
            if (foreign || am.isStreamMute(AudioManager.STREAM_MUSIC)) return;   // чужу музику чи голос не чіпаємо
            am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_MUTE, 0);
            muted = true;
        } catch (Exception ignored) {}   // «Не турбувати» може заборонити — тоді просто буде чути сигнал
        if (muted) ui.postDelayed(unmute, ms);
    }

    private void unmuteNow() {
        ui.removeCallbacks(unmute);
        if (!muted) return;
        muted = false;
        try {
            AudioManager am = (AudioManager) getContext().getSystemService(Context.AUDIO_SERVICE);
            am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_UNMUTE, 0);
        } catch (Exception ignored) {}
    }

    @Override
    protected void handleOnPause() { super.handleOnPause(); unmuteNow(); }

    @Override
    protected void handleOnDestroy() { srDestroy(); unmuteNow(); super.handleOnDestroy(); }

    // ---------------------------------------------------------------- версія, файли, дрібниці

    @PluginMethod
    public void getInfo(PluginCall call) {
        try {
            PackageInfo pi = getContext().getPackageManager().getPackageInfo(getContext().getPackageName(), 0);
            long code = Build.VERSION.SDK_INT >= 28 ? pi.getLongVersionCode() : pi.versionCode;
            JSObject r = new JSObject();
            r.put("versionCode", code);
            r.put("versionName", pi.versionName);
            r.put("sdk", Build.VERSION.SDK_INT);
            r.put("speech", SpeechRecognizer.isRecognitionAvailable(getContext()));
            call.resolve(r);
        } catch (Exception e) {
            call.reject(e.getMessage());
        }
    }

    @PluginMethod
    public void saveFile(PluginCall call) {
        String name = call.getString("name", "SpeechRehab.bin");
        String mime = call.getString("mime", "application/octet-stream");
        int semi = mime.indexOf(';');
        if (semi > 0) mime = mime.substring(0, semi).trim();
        String data = call.getString("data");
        if (data == null) { call.reject("no data"); return; }
        boolean image = mime.startsWith("image/");
        try {
            byte[] bytes = Base64.decode(data, Base64.DEFAULT);
            String where;
            if (Build.VERSION.SDK_INT >= 29) {
                ContentResolver cr = getContext().getContentResolver();
                ContentValues v = new ContentValues();
                v.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                v.put(MediaStore.MediaColumns.MIME_TYPE, mime);
                String dir = image ? Environment.DIRECTORY_PICTURES + "/SpeechRehab" : Environment.DIRECTORY_DOWNLOADS;
                v.put(MediaStore.MediaColumns.RELATIVE_PATH, dir);
                v.put(MediaStore.MediaColumns.IS_PENDING, 1);
                Uri col = image ? MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY)
                                : MediaStore.Downloads.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY);
                Uri uri = cr.insert(col, v);
                if (uri == null) throw new Exception("insert failed");
                try (OutputStream os = cr.openOutputStream(uri)) { os.write(bytes); }
                v.clear();
                v.put(MediaStore.MediaColumns.IS_PENDING, 0);
                cr.update(uri, v, null, null);
                where = dir;
            } else {
                // Android 8–9: папка застосунку (без додаткових дозволів)
                File dir = getContext().getExternalFilesDir(image ? Environment.DIRECTORY_PICTURES : Environment.DIRECTORY_DOWNLOADS);
                if (dir == null) throw new Exception("no storage");
                dir.mkdirs();
                File f = new File(dir, new File(name).getName());
                try (FileOutputStream os = new FileOutputStream(f)) { os.write(bytes); }
                MediaScannerConnection.scanFile(getContext(), new String[] { f.getAbsolutePath() }, new String[] { mime }, null);
                where = f.getParent();
            }
            JSObject r = new JSObject();
            r.put("gallery", image);
            r.put("path", where);
            call.resolve(r);
        } catch (Exception e) {
            call.reject("save failed: " + e.getMessage());
        }
    }

    @PluginMethod
    public void share(PluginCall call) {
        String text = call.getString("text", ""), url = call.getString("url", ""), title = call.getString("title", "");
        if (!url.isEmpty()) text = text.isEmpty() ? url : text + "\n" + url;
        Intent i = new Intent(Intent.ACTION_SEND);
        i.setType("text/plain");
        i.putExtra(Intent.EXTRA_TEXT, text);
        if (!title.isEmpty()) i.putExtra(Intent.EXTRA_SUBJECT, title);
        try { getActivity().startActivity(Intent.createChooser(i, null)); call.resolve(); }
        catch (Exception e) { call.reject(e.getMessage()); }
    }

    @PluginMethod
    public void readClipboard(PluginCall call) {
        ui.post(() -> {
            JSObject r = new JSObject();
            String s = "";
            try {
                ClipData c = ((ClipboardManager) getContext().getSystemService(Context.CLIPBOARD_SERVICE)).getPrimaryClip();
                if (c != null && c.getItemCount() > 0) { CharSequence t = c.getItemAt(0).coerceToText(getContext()); if (t != null) s = t.toString(); }
            } catch (Exception e) { call.reject(e.getMessage()); return; }
            r.put("text", s);
            call.resolve(r);
        });
    }

    @PluginMethod
    public void writeClipboard(PluginCall call) {
        final String t = call.getString("text", "");
        ui.post(() -> {
            try {
                ((ClipboardManager) getContext().getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("SpeechRehab", t));
                call.resolve();
            } catch (Exception e) { call.reject(e.getMessage()); }
        });
    }

    @PluginMethod
    public void keepAwake(PluginCall call) {
        final boolean on = Boolean.TRUE.equals(call.getBoolean("on", false));
        ui.post(() -> {
            if (on) getActivity().getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            else getActivity().getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            call.resolve();
        });
    }

    /** Відкрити посилання в браузері / WhatsApp / дзвінках / SMS. */
    @PluginMethod
    public void openUrl(PluginCall call) {
        Uri u = Uri.parse(call.getString("url", ""));
        String s = String.valueOf(u.getScheme());
        if (!s.matches("https?|tel|sms|smsto|mailto|geo")) { call.reject("scheme"); return; }
        try { getActivity().startActivity(new Intent("tel".equals(s) ? Intent.ACTION_DIAL : Intent.ACTION_VIEW, u)); call.resolve(); }
        catch (Exception e) { call.reject(e.getMessage()); }
    }

    /** window.print(): системне вікно друку («Зберегти як PDF» або принтер). Відповідь — коли вікно закрито. */
    @PluginMethod
    public void print(PluginCall call) {
        final String name = call.getString("name", "SpeechRehab");
        ui.post(() -> {
            try {
                final PrintDocumentAdapter a = getBridge().getWebView().createPrintDocumentAdapter(name);
                PrintManager pm = (PrintManager) getActivity().getSystemService(Context.PRINT_SERVICE);
                pm.print(name, new PrintDocumentAdapter() {
                    @Override public void onStart() { a.onStart(); }
                    @Override public void onLayout(PrintAttributes o, PrintAttributes n, CancellationSignal c, LayoutResultCallback cb, Bundle e) { a.onLayout(o, n, c, cb, e); }
                    @Override public void onWrite(PageRange[] p, ParcelFileDescriptor d, CancellationSignal c, WriteResultCallback cb) { a.onWrite(p, d, c, cb); }
                    @Override public void onFinish() { a.onFinish(); call.resolve(); }
                }, new PrintAttributes.Builder().build());
            } catch (Exception e) { call.reject(e.getMessage()); }
        });
    }

    // ---------------------------------------------------------------- оновлення

    @PluginMethod
    public void downloadApk(final PluginCall call) {
        final String url = call.getString("url", "");
        if (!url.startsWith(RELEASES)) { call.reject("wrong url"); return; }   // лише релізи цього застосунку
        new Thread(() -> {
            HttpURLConnection c = null;
            try {
                File dir = new File(getContext().getCacheDir(), "updates");
                dir.mkdirs();
                File[] old = dir.listFiles();
                if (old != null) for (File f : old) f.delete();
                File out = new File(dir, "SpeechRehab-update.apk");
                // GitHub віддає файл через перенаправлення на інший сервер — ідемо за ним вручну
                String u = url;
                for (int i = 0; i < 6; i++) {
                    if (!u.startsWith("https://")) throw new Exception("not https");
                    c = (HttpURLConnection) new URL(u).openConnection();
                    c.setInstanceFollowRedirects(false);
                    c.setConnectTimeout(20000);
                    c.setReadTimeout(30000);
                    int code = c.getResponseCode();
                    if (code >= 300 && code < 400) { u = String.valueOf(c.getHeaderField("Location")); c.disconnect(); c = null; continue; }
                    if (code != 200) throw new Exception("HTTP " + code);
                    break;
                }
                if (c == null) throw new Exception("too many redirects");
                long total = c.getContentLengthLong(), done = 0, last = 0;
                try (InputStream is = c.getInputStream(); FileOutputStream os = new FileOutputStream(out)) {
                    byte[] buf = new byte[65536];
                    int n;
                    while ((n = is.read(buf)) > 0) {
                        os.write(buf, 0, n);
                        done += n;
                        long now = System.currentTimeMillis();
                        if (total > 0 && now - last > 250) {
                            last = now;
                            JSObject p = new JSObject();
                            p.put("p", (double) done / total);
                            notifyListeners("progress", p);
                        }
                    }
                }
                if (total > 0 && done != total) throw new Exception("incomplete");
                JSObject r = new JSObject();
                r.put("path", out.getAbsolutePath());
                r.put("size", done);
                call.resolve(r);
            } catch (Exception e) {
                call.reject("download failed: " + e.getMessage());
            } finally {
                if (c != null) c.disconnect();
            }
        }).start();
    }

    @PluginMethod
    public void canInstall(PluginCall call) {
        JSObject r = new JSObject();
        r.put("allowed", getContext().getPackageManager().canRequestPackageInstalls());
        call.resolve(r);
    }

    @PluginMethod
    public void openInstallSettings(PluginCall call) {
        Intent i = new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getContext().getPackageName()));
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        getContext().startActivity(i);
        call.resolve();
    }

    @PluginMethod
    public void install(PluginCall call) {
        File f = new File(new File(getContext().getCacheDir(), "updates"), "SpeechRehab-update.apk");
        if (!f.exists()) { call.reject("file missing"); return; }
        Uri uri = FileProvider.getUriForFile(getContext(), getContext().getPackageName() + ".fileprovider", f);
        Intent i = new Intent(Intent.ACTION_VIEW);
        i.setDataAndType(uri, "application/vnd.android.package-archive");
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        getContext().startActivity(i);
        call.resolve();
    }
}
