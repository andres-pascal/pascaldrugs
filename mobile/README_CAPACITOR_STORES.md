# Concomitant Pascal Móvil — Guía Capacitor iOS y Android (`v2.45.0`)

Esta carpeta documenta la preparación nativa y las reglas obligatorias de revisión para **Apple App Store** y **Google Play Store** preservando las 3 invariantes del proyecto: **100 % Clean-Room**, **100 % No-SaMD** y **0 % PHI**.

## 1. Compilación Dual (Web VPS vs. Bundle Nativo Capacitor)

- **Web / VPS Docker (por defecto):** `npm run build` compila con `output: "standalone"` (intacto).
- **Bundle estático Capacitor (iOS/Android):**
  ```bash
  cd frontend
  NEXT_BUILD_TARGET=capacitor \
  NEXT_PUBLIC_NATIVE_SHELL=true \
  NEXT_PUBLIC_API_BASE=https://drugsconcomitant.com/api/v1 \
  npm run build:capacitor
  ```
  > Nota: `scripts/build-capacitor-export.mjs` mueve temporalmente `src/app/api` fuera del árbol solo durante `next build` (las apps nativas consultan directamente `https://drugsconcomitant.com/api/v1` vía CORS `capacitor://localhost` / `https://localhost`, ya habilitado y validado en `test_v220`), y lo restaura automáticamente en `finally`.

## 2. Permisos y Reglas Obligatorias (Apple App Store & Google Play)

### Apple App Store
1. **Guideline 4.2 (Valor nativo real):** bundle local en `webDir: "out"` + alarmas nativas (`@capacitor/local-notifications`, tope móvil de **64 notificaciones pendientes** con reconciliación atómica en `safeDominoScheduler.ts` y nivel `.timeSensitive`), TTS offline y OCR local 100 % en el dispositivo.
2. **Guideline 3.1.1 (Pagos digitales):** con `NEXT_PUBLIC_NATIVE_SHELL=true`, `ProBrandingModal`, `ProLandingClient`, `HospitalAccessModal`, `ActionPlanBuilder` y `brand.ts` ocultan precios web, formularios de prueba web, enlaces `mailto:` comerciales y campos de llaves externas.
3. **Privacidad (`PrivacyInfo.xcprivacy`):**
   - Declarar `NSPrivacyTracking = false`, `NSPrivacyCollectedDataTypes = []` (0 % PHI).
   - Excluir el contenedor de datos de respaldo iCloud (`NSURLIsExcludedFromBackupKey = true`).
   - Cámara: uso estricto local (`NSCameraUsageDescription`) con limpieza de canvas en `finally` y `saveToGallery: false`.

### Google Play Store
1. **Alarmas exactas (CRÍTICO):**
   - Declarar **únicamente** `android.permission.SCHEDULE_EXACT_ALARM`, `android.permission.POST_NOTIFICATIONS` y `android.permission.RECEIVE_BOOT_COMPLETED`.
   - **PROHIBIDO** declarar el permiso restringido de alarmas automáticas (bloqueado por CI Gate 28).
2. **Privacidad en reposo:** configurar `android:allowBackup="false"` en `AndroidManifest.xml`.
3. **Health Apps Declaration:** marcar exclusivamente:
   - `Medication and treatment management`
   - `Medical reference and education`
   - **NO** marcar *Medical Device* (arquitectura No-SaMD).
