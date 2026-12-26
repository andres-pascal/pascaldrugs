# Checklist de Secretos, Firma y Envío a Tiendas — Concomitant Pascal (`v2.58.0`)

> **Arquitectura:** `com.drugsconcomitant.pascal` · **Modelo v1.0:** 100 % Gratuito (Zero-IAP · Apple 3.1.1 puro) · **Privacidad:** 0 % PHI (*"Data Not Collected"*) · **Clasificación:** Herramienta informativa de referencia farmacológica (No-SaMD).
>
> **Compilación 100 % en la nube (sin necesidad de Mac local):** ejecuta manualmente el workflow `.github/workflows/mobile-release.yml` en GitHub Actions (`Actions → Mobile Release (Android AAB + iOS IPA) → Run workflow`).

---

## 1. Secretos de GitHub Actions (`Settings → Secrets and variables → Actions`)

### A. Android (Google Play · ~25 USD pago único)
| Secreto GitHub | Qué contiene | Cómo obtenerlo en Windows |
|---|---|---|
| `ANDROID_KEYSTORE_BASE64` | Archivo `.jks` de firma de carga (*Upload Key*) en Base64 | Genera el keystore una sola vez y codifícalo con PowerShell (ver paso 2) |
| `ANDROID_KEYSTORE_PASS` | Contraseña del keystore | La que elijas al crear `pascal-upload.jks` (guárdala en tu gestor de contraseñas) |
| `ANDROID_KEY_ALIAS` | Alias de la llave (ej. `pascal-upload`) | El valor de `-alias` al crear el keystore |
| `ANDROID_KEY_PASS` | Contraseña de la llave | Mismo o distinto password de la llave |
| `PLAY_SERVICE_ACCOUNT_JSON` | *(Opcional)* JSON de cuenta de servicio Google Cloud vinculada a Play Console | Google Play Console → *Setup → API access* (si lo omites, descargas el `.aab` desde Artifacts y lo subes manualmente) |

### B. iOS (Apple Developer Program · 99 USD/año)
| Secreto GitHub | Qué contiene | Cómo obtenerlo |
|---|---|---|
| `APPLE_TEAM_ID` | ID de equipo Apple de 10 caracteres (ej. `ABCDE12345`) | [developer.apple.com/account](https://developer.apple.com/account) → *Membership details* |
| `ASC_KEY_ID` | Key ID de la llave API de App Store Connect | App Store Connect → *Users and Access → Integrations → App Store Connect API* (rol *App Manager*) |
| `ASC_ISSUER_ID` | Issuer ID (UUID) de la página de API | Misma pantalla arriba de la tabla de llaves |
| `ASC_KEY_CONTENT_BASE64` | Contenido del archivo `AuthKey_XXXXXX.p8` en Base64 | PowerShell: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("AuthKey_XXXXXX.p8"))` |
| `MATCH_GIT_URL` | URL de un repositorio Git **privado** vacío para certificados Fastlane Match | Crea `andres-pascal/pascal-ios-certs` (privado) y configura token/SSH |
| `MATCH_PASSWORD` | Contraseña de cifrado para Fastlane Match | Contraseña fuerte elegida por ti para cifrar el certificado en el repo privado |

> **Verificación previa sin pagar cuentas:** Puedes lanzar `Mobile Release` hoy mismo sin secretos; el job de Android generará un `.aab` de verificación y el job de iOS verificará la compilación nativa completa con `xcodebuild` en `macos-15`!

---

## 2. Generar Upload Keystore Android en Windows (una sola vez)

```powershell
# Requiere JDK 17/21 (keytool). Guarda pascal-upload.jks FUERA del repositorio Git!
keytool -genkeypair -v -keystore "$env:USERPROFILE\pascal-upload.jks" `
  -keyalg RSA -keysize 2048 -validity 10000 -alias pascal-upload

# Convertir a Base64 y copiar al portapapeles para pegar en ANDROID_KEYSTORE_BASE64:
[Convert]::ToBase64String([IO.File]::ReadAllBytes("$env:USERPROFILE\pascal-upload.jks")) | Set-Clipboard
```

---

## 3. Actualizar `.well-known` cuando tengas Team ID y Play App Signing

Antes de publicar a producción, reemplaza los dos marcadores en `frontend/public/.well-known/` y despliega la web:
1. `frontend/public/.well-known/apple-app-site-association`: cambia `TEAM_ID_REPLACE_IN_XCODE` por tu Apple Team ID real de 10 caracteres.
2. `frontend/public/.well-known/assetlinks.json`: cambia `REPLACE_WITH_GOOGLE_PLAY_APP_SIGNING_SHA256_FINGERPRINT` por la huella SHA-256 de **Play App Signing** (Google Play Console → *App integrity → App signing*).

---

## 4. Declaraciones Regulatorias y de Privacidad en Consolas

### Google Play Console
- **App Category:** `Medical` (Medicina).
- **Health Apps Declaration:**
  - Marcar **SÍ**: *Medication & Pain Management* y *Medical Reference & Education*.
  - Marcar **NO**: *Clinical Decision Support (diagnosis/treatment prescriptions)* — la app es exclusivamente referencia farmacológica estructurada (No-SaMD).
- **Data Safety Form:**
  - *Does your app collect or share any of the required user data types?* → **No** (*Data Not Collected / Data Not Shared*).
  - En modo nativo (`X-Pascal-Native-Shell: 1`), el servidor incluso desactiva el contador agregado de términos no resueltos y el dispositivo nunca guarda respaldos en la nube (`android:allowBackup="false"` + `data_extraction_rules.xml`).
- **Alarmas:** La app declara únicamente `SCHEDULE_EXACT_ALARM` (permiso opt-in controlado por el usuario en Ajustes de Android 14+); nunca usa permisos restringidos de reloj/alarma.

### Apple App Store Connect
- **Primary Category:** `Medical` · **Age Rating:** `12+` (Medical/Treatment Information — *Frequent/Intense*).
- **App Privacy (Nutrition Labels):** **Data Not Collected** (respaldado por `PrivacyInfo.xcprivacy` con `NSPrivacyTracking = false`, `NSPrivacyCollectedDataTypes = []`, `NSPrivacyAccessedAPICategoryUserDefaults` razón `CA92.1`).
- **Export Compliance:** `ITSAppUsesNonExemptEncryption = false` ya declarado en `Info.plist` (sin cuestionario manual en cada subida).

---

## 5. App Review Notes listas para pegar (ES / EN / PT)

### English (Recommended for Apple App Review & Google Play Review)
> **Concomitant Pascal** is a 100 % free, no-account, zero-PHI pharmacological reference and personal medication schedule tool (non-SaMD). No login, subscription, or in-app purchase is required — every feature in the mobile app is unlocked natively.
>
> **Regulatory & Citations (Guideline 1.4.1):** All drug–drug interactions, pharmacogenetic notes, and clinical guideline references display explicit verifiable public institutional sources (FDA DailyMed/Labels, AEMPS CIMA, CPIC, ESC/AHA/ACC, KDIGO, WHO AWaRe) and clear informational disclaimers.
>
> **3 Quick Test Cases (no login required):**
> 1. **Home → Analyzer:** Tap the preset or search `Clopidogrel` + `Omeprazol`, tap **Analizar**. Inspect the CYP2C19 interaction warning with official source citation and alternative PPIs.
> 2. **Bottom Tab → Radar 10s (`/rapido`):** Tap the preset *Warfarina + Claritromicina + Simvastatina* to inspect the 5-layer conflict check, MBE guidelines, and native Share/Export patient sheet.
> 3. **Medication Alarms & Barcode/OCR:** Open the **Plan y Horario** tab to test local on-device medication reminders (`SCHEDULE_EXACT_ALARM` / iOS Local Notifications) or tap the camera button to scan a medication box locally (100 % on-device, zero image uploads).

### Español (notas adicionales para revisores hispanohablantes)
> **Concomitant Pascal** es una herramienta 100 % gratuita, sin registro y con 0 % de datos personales (0 % PHI) para consulta de interacciones medicamentosas, horarios locales de pastillero y referencia farmacológica con fuentes oficiales públicas verificables (FDA, AEMPS CIMA, CPIC, guías internacionales). No requiere cuenta ni compras integradas y no realiza diagnósticos ni prescripciones médicas (No-SaMD).
