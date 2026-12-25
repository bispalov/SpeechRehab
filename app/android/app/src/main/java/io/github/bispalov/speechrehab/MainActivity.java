package io.github.bispalov.speechrehab;

import android.os.Bundle;
import android.webkit.WebView;
import androidx.activity.EdgeToEdge;
import androidx.activity.OnBackPressedCallback;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        // Власний модуль застосунку: розпізнавання мовлення, файли, оновлення (див. SpeechRehabNativePlugin)
        registerPlugin(SpeechRehabNativePlugin.class);
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        // Кнопка/жест «Назад» Android: рішення приймає сам застосунок (NATIVE.back у native.js → appBack сайту):
        // закриває вікно або повертає на попередній екран. На головному екрані — згорнути застосунок.
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                WebView wv = getBridge() != null ? getBridge().getWebView() : null;
                if (wv == null) { moveTaskToBack(true); return; }
                wv.evaluateJavascript("(window.NATIVE&&NATIVE.back())?'1':'0'", v -> {
                    if (!"\"1\"".equals(v)) moveTaskToBack(true);
                });
            }
        });
    }
}
