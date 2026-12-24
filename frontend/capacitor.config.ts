/**
 * Capacitor Native App Configuration for Concomitant Pascal (iOS & Android · v2.45.0).
 *
 * Security & App Store / Google Play Compliance Guarantees:
 * - Bundles static Next.js output (`webDir: "out"`) on-device (Apple Guideline 4.2 compliance).
 * - Strictly forbids cleartext/mixed HTTP content (`allowMixedContent: false`, HTTPS-only API calls).
 * - Uses `NEXT_PUBLIC_NATIVE_SHELL=true` during `npm run build:capacitor` so web pricing,
 *   mailto sales links, and external key inputs are hidden cleanly (Apple Guideline 3.1.1).
 * - Local alarms use `@capacitor/local-notifications` with atomic reconciliation (<=64 pending iOS,
 *   Android `SCHEDULE_EXACT_ALARM` only — strictly avoiding Google Play restricted exact alarm permissions).
 */

export interface PascalCapacitorConfig {
  appId: string;
  appName: string;
  webDir: string;
  server: {
    androidScheme: "https";
    iosScheme: "capacitor";
    hostname: string;
    cleartext: false;
  };
  ios: {
    contentInset: "automatic";
    allowsLinkPreview: false;
    limitsNavigationsToAppBoundDomains: true;
  };
  android: {
    allowMixedContent: false;
    captureInput: true;
    webContentsDebuggingEnabled: false;
  };
  plugins: {
    LocalNotifications: {
      smallIcon: string;
      iconColor: string;
      sound: string;
    };
    SplashScreen: {
      launchAutoHide: boolean;
      backgroundColor: string;
    };
  };
}

const config: PascalCapacitorConfig = {
  appId: "com.drugsconcomitant.pascal",
  appName: "Concomitant Pascal",
  webDir: "out",
  server: {
    androidScheme: "https",
    iosScheme: "capacitor",
    hostname: "localhost",
    cleartext: false,
  },
  ios: {
    contentInset: "automatic",
    allowsLinkPreview: false,
    limitsNavigationsToAppBoundDomains: true,
  },
  android: {
    allowMixedContent: false,
    captureInput: true,
    webContentsDebuggingEnabled: false,
  },
  plugins: {
    LocalNotifications: {
      smallIcon: "ic_stat_pascal_pill",
      iconColor: "#0f766e",
      sound: "default",
    },
    SplashScreen: {
      launchAutoHide: true,
      backgroundColor: "#0f172a",
    },
  },
};

export default config;
