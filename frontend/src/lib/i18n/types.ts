/** Strict multilingual i18n types (ES / EN / PT, extensible to FR / DE / IT and reusable in Web + iOS/Android). */

export type SupportedLocale = "es" | "en" | "pt";

export const SUPPORTED_LOCALES: readonly SupportedLocale[] = ["es", "en", "pt"] as const;
export const PLANNED_LOCALES = ["fr", "de", "it"] as const;

export const LOCALE_META: Record<
  SupportedLocale,
  { code: SupportedLocale; shortLabel: string; nativeName: string; bcp47: string }
> = {
  es: { code: "es", shortLabel: "ES", nativeName: "Español", bcp47: "es-ES" },
  en: { code: "en", shortLabel: "EN", nativeName: "English", bcp47: "en-US" },
  pt: { code: "pt", shortLabel: "PT", nativeName: "Português", bcp47: "pt-BR" },
};

export interface UiDictionary {
  common: {
    brandName: string;
    brandShort: string;
    appVersion: string;
    close: string;
    copy: string;
    copied: string;
    backToApp: string;
    loading: string;
    officialSource: string;
    zeroPhiTag: string;
    noSamdShort: string;
    viewAll: string;
  };
  header: {
    pillPro: string;
    pillHospital: string;
    pillPatient: string;
    subtitlePro: string;
    subtitleHospital: string;
    subtitlePatient: string;
    lensPatient: string;
    lensCaregiver: string;
    lensPro: string;
    lensHospital: string;
    countryLabel: string;
    tourBtn: string;
    tourTitle: string;
    emergencyCardTitle: string;
    emergencyBtn: string;
    guidelinesBtn: string;
    guidelinesTitle: string;
    noRegTag: string;
    largeTextTitle: string;
    largeTextReset: string;
    langAriaLabel: string;
    lensesAriaLabel: string;
    proBadgeActive: string;
    countryTooltip: string;
  };
  footer: {
    summaryLine: string;
    noticeLink: string;
    privacyLink: string;
    proLink: string;
    interactionsLink: string;
    combosLink: string;
    guidelinesLink: string;
    suggestBtn: string;
    pilotBtn: string;
    nonSamdNote: string;
  };
  hero: {
    titlePatient: string;
    titleCaregiver: string;
    titlePro: string;
    titleHospital: string;
    subtitlePatient: string;
    subtitleCaregiver: string;
    subtitlePro: string;
    subtitleHospital: string;
    moodGuideBtn: string;
    analyzeBtn: string;
    analyzingBtn: string;
    updateBtn: string;
    quickExamplesToggle: string;
    searchPlaceholder: string;
  };
  modules: {
    navCaption: string;
    activePrinciples: string;
    summary: string;
    summaryPro: string;
    byDrug: string;
    schedule: string;
    interactions: string;
    exams: string;
    examsPro: string;
    guidelines: string;
    symptoms: string;
    examDayBadge: string;
    urgentBadge: string;
    priorityBadge: string;
    moderateBadge: string;
    okBadge: string;
    mobSummary: string;
    mobMeds: string;
    mobSchedule: string;
    mobInteractions: string;
    mobExams: string;
    mobGuidelines: string;
    mobSymptoms: string;
    cardScheduleTitle: string;
    cardScheduleDesc: string;
    cardInteractionsTitle: string;
    cardInteractionsDesc: string;
    cardInteractionsDescPatient: string;
    cardExamsTitle: string;
    cardExamsProTitle: string;
    cardExamsDesc: string;
    cardExamsProDesc: string;
    cardGuidelinesTitle: string;
    cardGuidelinesDescPatient: string;
    cardGuidelinesDescPro: string;
    cardSymptomsTitle: string;
    cardSymptomsDesc: string;
  };
  labs: {
    badgePro: string;
    badgeCaregiver: string;
    badgePatient: string;
    zeroDataBadge: string;
    titlePro: string;
    titlePatient: string;
    subtitlePro: string;
    subtitlePatient: string;
    exploreAll17Pro: string;
    exploreAll17Patient: string;
    backToRegimen: string;
    searchPlaceholder: string;
    holdBannerTitle: string;
    holdBannerQuestion: string;
    emptySearchTitle: string;
    emptySearchDesc: string;
    emptyRegimenTitle: string;
    emptyRegimenDesc: string;
    proScheduleTitle: string;
    safetyTag: string;
    efficacyTag: string;
    troughBadge: string;
    timingLabel: string;
    bracketPrompt: string;
    meaningLabel: string;
    drugConsLabel: string;
    sourceLabel: string;
    noSamdFoot: string;
    showPrepPro: string;
    hidePrepPro: string;
    prepProHeading: string;
    timelineLabel: string;
    block1: string;
    block2Yes: string;
    block2No: string;
    block3Prep: string;
    block4Timeline: string;
    block4Freq: string;
    block5NoStop: string;
    block6Questions: string;
    copyQuestions: string;
    copiedQuestions: string;
    linkedTo: string;
    takeAfterTag: string;
    errorLoad: string;
    copyHeaderPrefix: string;
  };
  guidelines: {
    badge: string;
    synthBadge: string;
    title: string;
    subtitle: string;
    exploreAll12: string;
    backToRegimen: string;
    tabIntl: string;
    tabLocal: string;
    jurisdictionLabel: string;
    emptyTitle: string;
    emptyDesc: string;
    officialSource: string;
    keysTitle: string;
    cautionTitle: string;
    monitoringLabel: string;
    jumpToLabs: string;
    localAdaptPrefix: string;
    officialPortal: string;
    formularyLabel: string;
    editorialReview: string;
    cc0Label: string;
    origSynthLabel: string;
    disclaimerFoot: string;
    loadingLocal: string;
    errorLoad: string;
    heartsFallbackLabel: string;
    drugMatchHeading: string;
    drugMatchSubPro: string;
    drugMatchSubPatient: string;
    drugMatchNoGuideline: string;
    linesHeading: string;
    preferredCombosTitle: string;
    avoidCombosTitle: string;
    goalsHeading: string;
    patientViewTitle: string;
    patientQuestionsTitle: string;
    copyPatientQuestions: string;
    copiedPatientQuestions: string;
    gradeInfoLabel: string;
    matchedByProfile: string;
    notInRegimenTag: string;
  };
  calendar: {
    icsTitlePrefix: string;
    icsTakePrefix: string;
    icsDiscreetTitle: string;
    icsReminderFooter: string;
  };
  proLanding: {
    backBtn: string;
    badge: string;
    title: string;
    subtitle: string;
    complianceHeading: string;
    noticeLink: string;
    privacyLink: string;
  };
}
