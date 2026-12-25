# Concomitant Pascal Móvil — Guía Capacitor iOS y Android (`v2.47.0`)

Esta carpeta contiene las plantillas nativas listas para **Apple App Store** y **Google Play Store** preservando las 3 invariantes del proyecto: **100 % Clean-Room**, **100 % No-SaMD** y **0 % PHI**.

## 1. Compilación Dual (Web VPS vs. Bundle Nativo Capacitor)

- **Web / VPS Docker (por defecto):** `npm run build` compila con `output: "standalone"` (intacto).
- **Bundle estático Capacitor (iOS/Android) con auditoría automática Apple 3.1.1 / 4.2:**
  ```bash
  cd frontend
  npm run build:capacitor
  ```
  > `scripts/build-capacitor-export.mjs` mueve temporalmente `src/app/api` durante `next build` (`output: "export"`, `NEXT_PUBLIC_NATIVE_SHELL=true`), audita `frontend/out/` (0 rutas `/api`, 0 precios web ni enlaces comerciales en modo nativo, presencia de `.well-known`), y restaura `src/app/api` en `finally`.

## 2. Inicialización Nativa (Mac/Xcode para iOS · Windows/Linux Android Studio para Android)

```bash
cd frontend
npm install @capacitor/core @capacitor/cli @capacitor/app @capacitor/local-notifications @capacitor/preferences @capacitor/share @capacitor/haptics
npx cap add ios
npx cap add android
npx cap sync
```

Luego copiar los manifiestos endurecidos incluidos en este repositorio:
1. **iOS (`mobile/ios/`):**
   - Copiar `mobile/ios/PrivacyInfo.xcprivacy` → `ios/App/App/PrivacyInfo.xcprivacy`.
   - Fusionar `mobile/ios/Info.plist.pascal-patch.xml` dentro de `ios/App/App/Info.plist`.
   - En Xcode → *Signing & Capabilities* añadir **Associated Domains**: `applinks:drugsconcomitant.com`, y reemplazar `TEAM_ID_REPLACE_IN_XCODE` en `frontend/public/.well-known/apple-app-site-association`.
2. **Android (`mobile/android/`):**
   - Aplicar `mobile/android/AndroidManifest.pascal-template.xml` sobre `android/app/src/main/AndroidManifest.xml`.
   - Reemplazar `REPLACE_WITH_GOOGLE_PLAY_APP_SIGNING_SHA256_FINGERPRINT` en `frontend/public/.well-known/assetlinks.json` con la huella SHA-256 de Google Play App Signing.

## 3. Reglas Obligatorias de Revisión (Selladas por CI Gates 28 y 30)

### Apple App Store
1. **Guideline 4.2 (Valor nativo real):** bundle local en `webDir: "out"` + alarmas nativas (`@capacitor/local-notifications`, tope móvil de **64 notificaciones pendientes** con reconciliación atómica en `safeDominoScheduler.ts` y `.timeSensitive`), puente nativo `nativeBridge.ts` (Universal Links, Keychain, Haptics, Share, auto-lock hospitalario 15 min), TTS offline y OCR local 100 % en dispositivo.
2. **Guideline 3.1.1 (Pagos digitales):** con `NEXT_PUBLIC_NATIVE_SHELL=true`, `ProBrandingModal`, `ProLandingClient`, `HospitalAccessModal`, `ActionPlanBuilder` y `brand.ts` ocultan precios web, enlaces comerciales y campos de llaves externas; además `.well-known/apple-app-site-association` excluye `/profesionales*`.
3. **Privacidad (`PrivacyInfo.xcprivacy`):** `NSPrivacyTracking = false`, `NSPrivacyCollectedDataTypes = []`, solo `CA92.1` (UserDefaults locales sin PHI).

### Google Play Store
1. **Alarmas exactas (CRÍTICO):** declarar **únicamente** `SCHEDULE_EXACT_ALARM`, `POST_NOTIFICATIONS` y `RECEIVE_BOOT_COMPLETED`. Prohibido declarar el permiso restringido de alarmas automáticas (bloqueado por CI Gates 28 y 30).
2. **Privacidad en reposo:** `android:allowBackup="false"`, `android:fullBackupContent="false"`, `android:usesCleartextTraffic="false"`.
3. **Health Apps Declaration:** marcar exclusivamente `Medication and treatment management` y `Medical reference and education` (NO *Medical Device* — arquitectura No-SaMD).
