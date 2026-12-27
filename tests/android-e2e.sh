#!/bin/bash
# Запускається всередині емулятора Android (GitHub Actions): встановлює APK, відкриває WebView через DevTools і перевіряє міст native.js.
set -x
adb install -r "$APK" || exit 1
adb shell pm grant io.github.bispalov.speechrehab android.permission.RECORD_AUDIO || true
# Спершу дочекатися робочого столу: якщо застосунок відкрито раніше за нього, під застосунком порожньо і «Назад» нема куди згортати
for i in $(seq 1 30); do adb shell input keyevent 3; sleep 2; adb shell dumpsys activity activities | grep -i topResumedActivity | grep -qi launcher && break; done
adb shell dumpsys activity activities | grep -i topResumedActivity
adb logcat -c
adb shell am start -n io.github.bispalov.speechrehab/.MainActivity
sleep 15
PID=$(adb shell pidof io.github.bispalov.speechrehab | tr -d '\r')
SOCK=webview_devtools_remote_$PID   # саме наш WebView: на робочому столі є ще й віджет пошуку Google
echo "pid=$PID sock=$SOCK"
adb forward tcp:9222 localabstract:${SOCK:-webview_devtools_remote_$PID}
curl -s http://localhost:9222/json/version || true
timeout 900 node tests/android-e2e.js > e2e.out 2>&1; echo "exit=$?" >> e2e.out
adb logcat -d | grep -iE "Capacitor|chromium|Console|Speech|Recogni|FATAL|OutOfMemory|lowmemory|ActivityManager: .*seecolor" | tail -300 > logcat.out
cat e2e.out
grep -q "exit=0" e2e.out
