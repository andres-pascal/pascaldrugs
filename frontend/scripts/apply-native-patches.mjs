/**
 * Idempotent Native Project Hardening Patcher for Concomitant Pascal (iOS & Android · Phase 1).
 *
 * Run automatically after `npx cap sync` (and inside `.github/workflows/mobile-release.yml`) to
 * guarantee Apple App Store & Google Play compliance on every clean or incremental native build:
 *   - Android: hardened AndroidManifest.xml (allowBackup=false, dataExtractionRules, HTTPS-only,
 *     SCHEDULE_EXACT_ALARM only, App Links, FileProvider), `data_extraction_rules.xml`, monochrome
 *     `ic_stat_pascal_pill.xml`, synchronized versionName/versionCode, and env-driven release signing.
 *   - iOS: depth-aware merge of `Info.plist.pascal-patch.xml` (Camera, PhotoLibrary, WKAppBoundDomains,
 *     ITSAppUsesNonExemptEncryption=false, ATS, URL scheme), `PrivacyInfo.xcprivacy` + `App.entitlements`
 *     copy & Xcode `project.pbxproj` registration, and synchronized MARKETING_VERSION.
 */

import fs from "node:fs";
import path from "node:path";

const frontendDir = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(frontendDir, "..");
const mobileDir = path.join(repoRoot, "mobile");

const pkg = JSON.parse(fs.readFileSync(path.join(frontendDir, "package.json"), "utf-8"));
const appVersion = String(pkg.version || "2.58.0").trim();
const [maj = 2, min = 58, pat = 0] = appVersion.split(".").map((n) => Number.parseInt(n, 10) || 0);
const versionCode = maj * 100000 + min * 100 + pat;

function ensureDir(dirPath) {
  fs.mkdirSync(dirPath, { recursive: true });
}

/**
 * Parse top-level `<key>Name</key> <value>...</value>` pairs from a plist XML fragment using
 * real tag-depth tracking so nested `<array>`/`<dict>` blocks (e.g. `CFBundleURLTypes`) are
 * never truncated.
 */
function parseTopLevelPlistEntries(xmlText) {
  const cleaned = xmlText.replace(/<!--[\s\S]*?-->/g, "");
  const entries = [];
  let i = 0;

  while (i < cleaned.length) {
    const keyStart = cleaned.indexOf("<key>", i);
    if (keyStart === -1) break;
    const keyEnd = cleaned.indexOf("</key>", keyStart);
    if (keyEnd === -1) break;
    const keyName = cleaned.slice(keyStart + 5, keyEnd).trim();

    let pos = keyEnd + 6;
    while (pos < cleaned.length && /\s/.test(cleaned[pos])) pos += 1;
    if (cleaned[pos] !== "<") {
      i = pos;
      continue;
    }

    const openTagEnd = cleaned.indexOf(">", pos);
    if (openTagEnd === -1) break;
    const openTag = cleaned.slice(pos, openTagEnd + 1);
    const valStart = pos;
    let valEnd = openTagEnd + 1;

    // Self-closing tag like <true/>, <false/>, <array/>, <dict/>
    if (!openTag.endsWith("/>")) {
      const tagNameMatch = openTag.match(/^<([A-Za-z0-9_-]+)/);
      const tagName = tagNameMatch ? tagNameMatch[1] : "";
      let depth = 1;
      let cursor = openTagEnd + 1;
      const tokenRe = new RegExp(`<(/?)${tagName}(?:\\s[^>]*)?(/?)>`, "g");
      tokenRe.lastIndex = cursor;
      let tok;
      while (depth > 0 && (tok = tokenRe.exec(cleaned)) !== null) {
        const isClose = tok[1] === "/";
        const isSelfClose = tok[2] === "/";
        if (isClose) {
          depth -= 1;
        } else if (!isSelfClose) {
          depth += 1;
        }
        valEnd = tok.index + tok[0].length;
      }
      if (depth !== 0) {
        throw new Error(`Unbalanced plist XML tag <${tagName}> while parsing key "${keyName}"`);
      }
    }

    entries.push({
      keyName,
      rawValue: cleaned.slice(valStart, valEnd).trim(),
    });
    i = valEnd;
  }

  return entries;
}

/** Remove an existing top-level key+value entry from an Info.plist body cleanly using depth tracking. */
function removeTopLevelPlistKey(plistXml, targetKey) {
  const dictOpen = plistXml.indexOf("<dict>");
  const dictClose = plistXml.lastIndexOf("</dict>");
  if (dictOpen === -1 || dictClose === -1) return plistXml;

  const body = plistXml.slice(dictOpen + 6, dictClose);
  const needle = `<key>${targetKey}</key>`;
  let searchFrom = 0;

  // Walk top-level children of root <dict> so we never touch nested keys of the same name
  let depth = 0;
  const tagRe = /<(\/?)(dict|array|key|string|true|false|integer|real|data|date)(?:\s[^>]*)?(\/?)>/g;
  let m;
  let matchStart = -1;

  while ((m = tagRe.exec(body)) !== null) {
    const isClose = m[1] === "/";
    const tag = m[2];
    const isSelfClose = m[3] === "/";

    if (depth === 0 && !isClose && tag === "key") {
      if (body.startsWith(needle, m.index)) {
        matchStart = m.index;
        // Find matching value block immediately following </key>
        const afterKey = m.index + needle.length;
        const sub = parseTopLevelPlistEntries(body.slice(m.index));
        if (sub.length > 0 && sub[0].keyName === targetKey) {
          const valIdx = body.indexOf(sub[0].rawValue, afterKey);
          if (valIdx !== -1) {
            const matchEnd = valIdx + sub[0].rawValue.length;
            const trimmedStart = body.slice(0, matchStart).replace(/[ \t]*$/, "");
            const trimmedEnd = body.slice(matchEnd).replace(/^\r?\n/, "");
            return (
              plistXml.slice(0, dictOpen + 6) +
              trimmedStart +
              trimmedEnd +
              plistXml.slice(dictClose)
            );
          }
        }
      }
    }

    if ((tag === "dict" || tag === "array") && !isSelfClose) {
      depth += isClose ? -1 : 1;
    }
    searchFrom = tagRe.lastIndex;
  }
  void searchFrom;
  return plistXml;
}

function patchAndroid() {
  const androidDir = path.join(frontendDir, "android");
  if (!fs.existsSync(androidDir)) {
    console.log("[apply-native-patches] frontend/android not found; skipping Android patches.");
    return;
  }

  const mainDir = path.join(androidDir, "app", "src", "main");
  const manifestDest = path.join(mainDir, "AndroidManifest.xml");
  const manifestSrc = path.join(mobileDir, "android", "AndroidManifest.pascal-template.xml");
  const rulesSrc = path.join(mobileDir, "android", "data_extraction_rules.xml");
  const rulesDestDir = path.join(mainDir, "res", "xml");
  const rulesDest = path.join(rulesDestDir, "data_extraction_rules.xml");
  const iconSrc = path.join(mobileDir, "android", "res", "drawable", "ic_stat_pascal_pill.xml");
  const iconDestDir = path.join(mainDir, "res", "drawable");
  const iconDest = path.join(iconDestDir, "ic_stat_pascal_pill.xml");

  // 1. Copy hardened AndroidManifest.xml + data_extraction_rules.xml + monochrome notification icon
  fs.copyFileSync(manifestSrc, manifestDest);
  ensureDir(rulesDestDir);
  fs.copyFileSync(rulesSrc, rulesDest);
  ensureDir(iconDestDir);
  fs.copyFileSync(iconSrc, iconDest);

  // 2. Patch app/build.gradle versionName, versionCode, and optional env-driven release signing
  const appGradlePath = path.join(androidDir, "app", "build.gradle");
  if (fs.existsSync(appGradlePath)) {
    let gradle = fs.readFileSync(appGradlePath, "utf-8");
    gradle = gradle.replace(/versionCode\s+\d+/, `versionCode ${versionCode}`);
    gradle = gradle.replace(/versionName\s+"[^"]+"/, `versionName "${appVersion}"`);

    const signingMarker = "// PASCAL_ENV_RELEASE_SIGNING";
    if (!gradle.includes(signingMarker)) {
      const signingBlock = `
    ${signingMarker}
    signingConfigs {
        release {
            def ksPath = System.getenv("PASCAL_ANDROID_KEYSTORE_PATH")
            if (ksPath != null && !ksPath.isEmpty()) {
                storeFile file(ksPath)
                storePassword System.getenv("PASCAL_ANDROID_KEYSTORE_PASS")
                keyAlias System.getenv("PASCAL_ANDROID_KEY_ALIAS")
                keyPassword System.getenv("PASCAL_ANDROID_KEY_PASS")
            }
        }
    }
    buildTypes {`;
      gradle = gradle.replace(/\n\s*buildTypes\s*\{/, signingBlock);
      gradle = gradle.replace(
        /release\s*\{\s*\n(\s*minifyEnabled[^\n]*\n)/,
        `release {\n            if (System.getenv("PASCAL_ANDROID_KEYSTORE_PATH")) {\n                signingConfig signingConfigs.release\n            }\n$1`,
      );
    }
    fs.writeFileSync(appGradlePath, gradle, "utf-8");
  }

  // 3. Audit variables.gradle SDK floor (>= 35 target/compile for Google Play 2025/2026)
  const varsGradlePath = path.join(androidDir, "variables.gradle");
  if (fs.existsSync(varsGradlePath)) {
    const vars = fs.readFileSync(varsGradlePath, "utf-8");
    const targetMatch = vars.match(/targetSdkVersion\s*=\s*(\d+)/);
    const targetSdk = targetMatch ? Number.parseInt(targetMatch[1], 10) : 0;
    if (targetSdk > 0 && targetSdk < 35) {
      const updated = vars
        .replace(/compileSdkVersion\s*=\s*\d+/, "compileSdkVersion = 35")
        .replace(/targetSdkVersion\s*=\s*\d+/, "targetSdkVersion = 35");
      fs.writeFileSync(varsGradlePath, updated, "utf-8");
    }
  }

  console.log(
    `[apply-native-patches] Android hardened OK (versionName=${appVersion}, versionCode=${versionCode}, manifest + FileProvider + data_extraction_rules + ic_stat_pascal_pill).`,
  );
}

function patchIos() {
  const iosDir = path.join(frontendDir, "ios");
  if (!fs.existsSync(iosDir)) {
    console.log("[apply-native-patches] frontend/ios not found; skipping iOS patches.");
    return;
  }

  const iosAppDir = path.join(iosDir, "App", "App");
  const infoPlistPath = path.join(iosAppDir, "Info.plist");
  const patchXmlPath = path.join(mobileDir, "ios", "Info.plist.pascal-patch.xml");
  const privacySrc = path.join(mobileDir, "ios", "PrivacyInfo.xcprivacy");
  const privacyDest = path.join(iosAppDir, "PrivacyInfo.xcprivacy");
  const entSrc = path.join(mobileDir, "ios", "App.entitlements");
  const entDest = path.join(iosAppDir, "App.entitlements");

  // 1. Copy PrivacyInfo.xcprivacy (Apple mandatory privacy manifest) & App.entitlements (Universal Links)
  ensureDir(iosAppDir);
  fs.copyFileSync(privacySrc, privacyDest);
  if (fs.existsSync(entSrc)) {
    fs.copyFileSync(entSrc, entDest);
  }

  // 2. Depth-aware, idempotent merge of Info.plist.pascal-patch.xml into Info.plist
  if (fs.existsSync(infoPlistPath) && fs.existsSync(patchXmlPath)) {
    let plist = fs.readFileSync(infoPlistPath, "utf-8");
    const entries = parseTopLevelPlistEntries(fs.readFileSync(patchXmlPath, "utf-8"));

    for (const { keyName } of entries) {
      plist = removeTopLevelPlistKey(plist, keyName);
    }

    const formattedBlocks = entries.map(
      ({ keyName, rawValue }) =>
        `\t<key>${keyName}</key>\n\t${rawValue.replace(/\r?\n/g, "\n\t")}`,
    );

    const lastDictClose = plist.lastIndexOf("</dict>");
    if (lastDictClose === -1) {
      throw new Error(`Malformed Info.plist: missing closing </dict> in ${infoPlistPath}`);
    }
    plist = `${plist.slice(0, lastDictClose).replace(/\s*$/, "\n")}${formattedBlocks.join("\n")}\n</dict>\n</plist>\n`;

    // Self-verify balanced <dict> and <array> tags before saving
    const openDicts = (plist.match(/<dict>/g) || []).length;
    const closeDicts = (plist.match(/<\/dict>/g) || []).length;
    const openArrays = (plist.match(/<array>/g) || []).length;
    const closeArrays = (plist.match(/<\/array>/g) || []).length;
    if (openDicts !== closeDicts || openArrays !== closeArrays) {
      throw new Error(
        `Info.plist tag imbalance detected after patch: dict(${openDicts}/${closeDicts}), array(${openArrays}/${closeArrays})`,
      );
    }
    fs.writeFileSync(infoPlistPath, plist, "utf-8");
  }

  // 3. Register PrivacyInfo.xcprivacy & App.entitlements + version parity inside project.pbxproj
  const pbxPath = path.join(iosDir, "App", "App.xcodeproj", "project.pbxproj");
  if (fs.existsSync(pbxPath)) {
    let pbx = fs.readFileSync(pbxPath, "utf-8");
    pbx = pbx.replace(/MARKETING_VERSION\s*=\s*[^;]+;/g, `MARKETING_VERSION = ${appVersion};`);
    pbx = pbx.replace(/CURRENT_PROJECT_VERSION\s*=\s*[^;]+;/g, `CURRENT_PROJECT_VERSION = ${versionCode};`);

    // Register PrivacyInfo.xcprivacy into Xcode Resources Build Phase (Apple ITMS-91053 compliance)
    if (!pbx.includes("PrivacyInfo.xcprivacy")) {
      const PRIV_BUILD_ID = "A1B2C3D42580000100000001";
      const PRIV_FILE_ID = "A1B2C3D42580000100000002";
      pbx = pbx.replace(
        "/* Begin PBXBuildFile section */\n",
        `/* Begin PBXBuildFile section */\n\t\t${PRIV_BUILD_ID} /* PrivacyInfo.xcprivacy in Resources */ = {isa = PBXBuildFile; fileRef = ${PRIV_FILE_ID} /* PrivacyInfo.xcprivacy */; };\n`,
      );
      pbx = pbx.replace(
        "/* Begin PBXFileReference section */\n",
        `/* Begin PBXFileReference section */\n\t\t${PRIV_FILE_ID} /* PrivacyInfo.xcprivacy */ = {isa = PBXFileReference; lastKnownFileType = text.xml; path = PrivacyInfo.xcprivacy; sourceTree = "<group>"; };\n`,
      );
      pbx = pbx.replace(
        "504EC3131FED79650016851F /* Info.plist */,\n",
        `504EC3131FED79650016851F /* Info.plist */,\n\t\t\t\t${PRIV_FILE_ID} /* PrivacyInfo.xcprivacy */,\n`,
      );
      pbx = pbx.replace(
        "50379B232058CBB4000EE86E /* capacitor.config.json in Resources */,\n",
        `50379B232058CBB4000EE86E /* capacitor.config.json in Resources */,\n\t\t\t\t${PRIV_BUILD_ID} /* PrivacyInfo.xcprivacy in Resources */,\n`,
      );
    }

    // Register App.entitlements file reference & CODE_SIGN_ENTITLEMENTS for Universal Links
    if (!pbx.includes("App.entitlements") && fs.existsSync(entDest)) {
      const ENT_FILE_ID = "A1B2C3D42580000100000003";
      pbx = pbx.replace(
        "/* Begin PBXFileReference section */\n",
        `/* Begin PBXFileReference section */\n\t\t${ENT_FILE_ID} /* App.entitlements */ = {isa = PBXFileReference; lastKnownFileType = text.plist.entitlements; path = App.entitlements; sourceTree = "<group>"; };\n`,
      );
      pbx = pbx.replace(
        "504EC3131FED79650016851F /* Info.plist */,\n",
        `504EC3131FED79650016851F /* Info.plist */,\n\t\t\t\t${ENT_FILE_ID} /* App.entitlements */,\n`,
      );
      pbx = pbx.replace(
        /INFOPLIST_FILE = App\/Info\.plist;/g,
        "CODE_SIGN_ENTITLEMENTS = App/App.entitlements;\n\t\t\t\tINFOPLIST_FILE = App/Info.plist;",
      );
    }

    fs.writeFileSync(pbxPath, pbx, "utf-8");
  }

  console.log(
    `[apply-native-patches] iOS hardened OK (MARKETING_VERSION=${appVersion}, build=${versionCode}, Info.plist XML verified + PrivacyInfo.xcprivacy + App.entitlements registered in Xcode).`,
  );
}

patchAndroid();
patchIos();
