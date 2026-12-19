# ApplyMate Android Setup & APK Build Guide

## 1. Prerequisites
- **Android Studio** (Ladybug / Koala or newer) with **Android SDK Platform 35** and **Build-Tools 35.0.0**
- **JDK 17+** (Java 21 is already installed on this machine)
- Running **ApplyMate Backend** (`uvicorn app.main:app --host 0.0.0.0 --port 8000`)

---

## 2. Opening the Project in Android Studio
1. Open Android Studio → **File → Open**.
2. Select the `android/` folder inside `AI_DOST`.
3. Allow Gradle sync to download dependencies (Compose BOM, Retrofit, OkHttp, Security-Crypto, ML Kit Text Recognition, Coil).

---

## 3. Configuring the Backend API Base URL
- **Android Emulator**: Uses `http://10.0.2.2:8000/api/` by default (pre-configured in `TokenStore.kt`).
- **Physical Android Phone**: Ensure your phone and PC are on the same Wi-Fi network, run the backend with `--host 0.0.0.0 --port 8000`, and tap **Configure Backend URL** on the Login screen (or **Settings**) to enter `http://<YOUR_PC_LOCAL_IP>:8000/api/`.

---

## 4. Building the Debug APK
Once Android Studio / Android SDK is installed, run from the `android/` directory:
```powershell
cd android
.\gradlew.bat assembleDebug
```
- **Output APK path**: `android/app/build/outputs/apk/debug/app-debug.apk`
- **Install via ADB**:
  ```powershell
  adb install -r android\app\build\outputs\apk\debug\app-debug.apk
  ```

---

## 5. Testing Android Share Intent
1. Log into ApplyMate on your Android device/emulator.
2. Open WhatsApp, Telegram, Gmail, or Chrome.
3. Select a placement message, URL, screenshot, or PDF and tap **Share → ApplyMate**.
4. Verify that **Share Capture Preview** opens (both from cold start and when ApplyMate is already open).
5. Review/edit the captured text, tap **Analyze Opportunity**, and confirm the opportunity appears in **Smart Placement Inbox**.
