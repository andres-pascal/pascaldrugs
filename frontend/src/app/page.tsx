"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  BookOpenCheck,
  Brain,
  CalendarRange,
  Check,
  FlaskConical,
  GitCompareArrows,
  Loader2,
  Lock,
  MapPin,
  Pill,
  QrCode,
  RefreshCw,
  RotateCcw,
  SearchCheck,
  ShieldAlert,
  ShieldCheck,
  Siren,
  Sparkles,
  Syringe,
  WifiOff,
  X,
} from "lucide-react";
import {
  ApiHttpError,
  analyzeMedications,
  getCatalogContext,
  getCountries,
  getDrugPosologyReference,
  getRegimens,
  verifyProLicense,
} from "@/lib/api";
import { IS_NATIVE_SHELL, SITE_URL } from "@/lib/brand";
import {
  buildCaseShareUrl,
  decodeCaseHash,
  encodeCaseHashAsync,
  encodeCaseHashSync,
  encodeCaseHashWithPin,
} from "@/lib/caseCodec";
import {
  clearCountryPreference,
  detectInitialCountry,
  saveCountryPreference,
} from "@/lib/countryDetect";
import {
  decodePascalDxOrdersHash,
  type PascalDxOriginBanner,
} from "@/lib/pascalDxBridge";
import {
  IDB_PROFILES_KEY,
  idbClearAll,
  idbGet,
  idbSet,
  loadProfileOfflineResult,
  saveProfileOfflineResult,
  stripExploratoryFromAnalyzeResponse,
  stripExploratoryGenotypesFromFamilyProfiles,
  stripExploratoryGenotypesFromProfile,
} from "@/lib/durableStore";
import {
  clearHospitalAccessKeyInSession,
  isHospitalUnlockedInSession,
} from "@/lib/hospitalAccess";
import {
  clearAllHospitalBeds,
  hydrateHospitalBeds,
  readHospitalBedsSync,
  removeHospitalBed,
  upsertHospitalBed,
  type AnonymousHospitalBed,
} from "@/lib/hospitalBedsStore";
import type { LocalHospitalLabsRecord } from "@/lib/hospitalLocalLabs";
import { useLocale } from "@/lib/i18n/LocaleContext";
import {
  buildPrePrintAnalyzeRequest,
  buildPrintSafetyAudit,
  extractFinalRegimenForPrintAudit,
} from "@/lib/printSafetyAudit";
import { expandFdcMedicationsForBatch } from "@/lib/planSwitchSync";
import {
  subscribeHospitalBackgroundAutoLock,
  subscribeNativeAppUrlOpen,
} from "@/lib/nativeBridge";
import {
  EMPTY_PRO_BRANDING,
  FREE_ANON_OPTIMIZER_RUNS,
  clearStoredProLicense,
  consumePascalKeyFromWindowHash,
  formatProPlanLabelEs,
  getRemainingFreeOptimizerRuns,
  hasHospitalLicenseAccess,
  hydrateOptimizerQuotaState,
  loadCustomProtocols,
  loadProBranding,
  loadStoredProLicense,
  readOptimizerQuotaState,
  saveCustomProtocols,
  saveStoredProLicense,
  subscribeProStateChanges,
  type OptimizerQuotaState,
} from "@/lib/proLicense";
import {
  buildTodayAlarmOccurrences,
  getActiveAlarmSchedulerAdapter,
} from "@/lib/alarmScheduler";
import { loadTodayDominoShifts } from "@/lib/safeDominoScheduler";
import {
  clearAlarmSnooze,
  deleteProfileAlarmStorage,
  dismissAlarmForToday,
  getAlarmSnoozeUntil,
  hasAlarmFiredRecently,
  isAlarmDismissedToday,
  loadAlarmPrefs,
  markAlarmFired,
  purgeAllAlarmStorage,
  saveAlarmPrefs,
  setAlarmSnoozeMinutes,
} from "@/lib/alarmStorage";
import {
  DEFAULT_MEDICATION_ALARM_PREFS,
  type MedicationAlarmPrefs,
  type ScheduledAlarmOccurrence,
} from "@/lib/alarmTypes";
import {
  appendRegimenChange,
  computeLiveStockDaysLeft,
  DAILY_TAKEN_UPDATED_EVENT,
  getTodayLocalYmd,
  loadDailyTakenDoses,
  markSingleDoseTaken,
  migrateDailyTakenDoses,
} from "@/lib/mobileUtils";
import {
  buildDefaultPrintableScheduleConfig,
  mergePrintableScheduleConfigs,
} from "@/lib/schedulePrintUtils";
import { applySwitchConductaToPosologies } from "@/lib/planSwitchSync";
import {
  applyAgreedPlanToSchedule,
  applyAgreedPlanToScheduleConfig,
  buildCriticalAlertsFingerprint,
  evaluatePosologyAlerts,
  hasAgreedPlanContent,
  reconcileAgreedPlanPosologies,
} from "@/lib/posologySafety";
import type {
  AgeBand,
  ClinicalConditionCode,
  DeclaredConditionContext,
  AgreedActionPlan,
  AnalyzeResponse,
  BiogeogGroupOption,
  CareContextInput,
  CompanionMood,
  CountryOption,
  CustomClinicalProtocol,
  DrugPosologyReference,
  ExternalConditionAlternativeLineInput,
  FullResolutionBundle,
  HospitalSafetyFinding,
  IndicationOption,
  LocalFamilyProfile,
  MedicationCaseItem,
  ObservedSymptomOption,
  PatientProfileInput,
  PlanBatchRegimenMutation,
  PosologyFrequencyCode,
  PosologyUnit,
  PrescriptionSource,
  PresetRegimen,
  PrintableScheduleConfig,
  PrintSafetyAudit,
  PrintTemplateMode,
  ProClinicBranding,
  QuickEverydayScenario,
  StoredProLicense,
  SupportedGeneOption,
  SymptomJournalEntry,
  TherapeuticOption,
  TreatmentStage,
  ViewMode,
} from "@/lib/types";
import { ActiveAlarmToast } from "@/components/ActiveAlarmToast";
import { AgreedPlanBanner } from "@/components/AgreedPlanBanner";
import { BeforeFirstDoseCard } from "@/components/BeforeFirstDoseCard";
import { CareContextForm } from "@/components/CareContextForm";
import { ClinicalBriefCard } from "@/components/ClinicalBriefCard";
import { GraphResolutionSummaryCard } from "@/components/GraphResolutionSummaryCard";
import { MobileDirectionalNav } from "@/components/MobileDirectionalNav";
import { DrugSearchInput } from "@/components/DrugSearchInput";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import {
  getPascalMoodMeta,
  PASCAL_MOOD_ORDER,
  PascalCompanion,
} from "@/components/PascalCompanion";
import { PascalFriendlyGuideCard } from "@/components/PascalFriendlyGuideCard";
import { hasSeenOnboardingTour } from "@/components/PascalOnboardingTour";
import { PriorityBanner } from "@/components/PriorityBanner";
import {
  isProfessionalAttestedInSession,
  ProfessionalGateModal,
  ProfessionalPersistentBanner,
} from "@/components/ProfessionalGateModal";
import { ProfileForm } from "@/components/ProfileForm";
import { TodayQuickBar } from "@/components/TodayQuickBar";

// Code-split heavy modals & post-analysis panels so mobile/low-RAM first load stays lean (<400 KB)
const ActionPlanBuilder = dynamic(
  () => import("@/components/ActionPlanBuilder").then((m) => m.ActionPlanBuilder),
  { ssr: false },
);
const ClinicalGuidelinesPanel = dynamic(
  () => import("@/components/ClinicalGuidelinesPanel").then((m) => m.ClinicalGuidelinesPanel),
  { ssr: false },
);
const DailyPillboxSchedule = dynamic(
  () => import("@/components/DailyPillboxSchedule").then((m) => m.DailyPillboxSchedule),
  { ssr: false },
);
const EmergencyWalletModal = dynamic(
  () => import("@/components/EmergencyWalletModal").then((m) => m.EmergencyWalletModal),
  { ssr: false },
);
const HomeSymptomTriage = dynamic(
  () => import("@/components/HomeSymptomTriage").then((m) => m.HomeSymptomTriage),
  { ssr: false },
);
const HospitalAccessModal = dynamic(
  () => import("@/components/HospitalAccessModal").then((m) => m.HospitalAccessModal),
  { ssr: false },
);
const HospitalBedDeckBar = dynamic(
  () => import("@/components/HospitalBedDeckBar").then((m) => m.HospitalBedDeckBar),
  { ssr: false },
);
const HospitalSafetyPanel = dynamic(
  () => import("@/components/HospitalSafetyPanel").then((m) => m.HospitalSafetyPanel),
  { ssr: false },
);
const InteractionPanel = dynamic(
  () => import("@/components/InteractionPanel").then((m) => m.InteractionPanel),
  { ssr: false },
);
const LabExamsModule = dynamic(
  () => import("@/components/LabExamsModule").then((m) => m.LabExamsModule),
  { ssr: false },
);
const MedicationAlarmsCard = dynamic(
  () => import("@/components/MedicationAlarmsCard").then((m) => m.MedicationAlarmsCard),
  { ssr: false },
);
const OrganCareMapCard = dynamic(
  () => import("@/components/OrganCareMapCard").then((m) => m.OrganCareMapCard),
  { ssr: false },
);
const PascalOnboardingTour = dynamic(
  () => import("@/components/PascalOnboardingTour").then((m) => m.PascalOnboardingTour),
  { ssr: false },
);
const PassiveAdrChecker = dynamic(
  () => import("@/components/PassiveAdrChecker").then((m) => m.PassiveAdrChecker),
  { ssr: false },
);
const PathwayDiagram = dynamic(
  () => import("@/components/PathwayDiagram").then((m) => m.PathwayDiagram),
  { ssr: false },
);
const PerDrugExplorer = dynamic(
  () => import("@/components/PerDrugExplorer").then((m) => m.PerDrugExplorer),
  { ssr: false },
);
const PgxReportImportModal = dynamic(
  () => import("@/components/PgxReportImportModal").then((m) => m.PgxReportImportModal),
  { ssr: false },
);
const PrePrintVerificationModal = dynamic(
  () => import("@/components/PrePrintVerificationModal").then((m) => m.PrePrintVerificationModal),
  { ssr: false },
);
const PrintSheetRenderer = dynamic(
  () => import("@/components/PrintSheetRenderer").then((m) => m.PrintSheetRenderer),
  { ssr: false },
);
const PrintableReport = dynamic(
  () => import("@/components/PrintableReport").then((m) => m.PrintableReport),
  { ssr: false },
);
const ProBrandingModal = dynamic(
  () => import("@/components/ProBrandingModal").then((m) => m.ProBrandingModal),
  { ssr: false },
);
const QuickMonographModal = dynamic(
  () => import("@/components/QuickMonographModal").then((m) => m.QuickMonographModal),
  { ssr: false },
);
const RegimenMapCard = dynamic(
  () => import("@/components/RegimenMapCard").then((m) => m.RegimenMapCard),
  { ssr: false },
);
const VaccinesGuidancePanel = dynamic(
  () => import("@/components/VaccinesGuidancePanel").then((m) => m.VaccinesGuidancePanel),
  { ssr: false },
);

const PROFILES_STORAGE_KEY = "pascal_caregiver_profiles_v2";
const ACTIVE_PROFILE_STORAGE_KEY = "pascal_active_profile_id_v1";
const LEGACY_CABINET_KEY = "pascal_local_cabinet_v1";
const VIEW_MODE_STORAGE_KEY = "pascal_view_mode_v1";
const LARGE_TEXT_STORAGE_KEY = "pascal_large_text_v1";
const OFFLINE_RESULT_STORAGE_KEY = "pascal_last_offline_result_v1";

interface OfflineCachedAnalysis {
  result: AnalyzeResponse;
  analyzedAt: string;
  scheduleConfig: PrintableScheduleConfig | null;
  medications: string[];
  profile: PatientProfileInput;
}

const FALLBACK_COUNTRIES: CountryOption[] = [
  {
    iso2: "CL",
    name_es: "Chile",
    locale: "es-CL",
    region: "LATAM",
    emergency_number_es: "131 (SAMU) / Salud Responde 600 360 7777",
    primary_biogeographical_group: "Latino",
    primary_biogeographical_group_es: "Latino / Mestizo Americano",
    secondary_groups: ["European", "American"],
    admixture_note_es:
      "La población chilena presenta mestizaje principalmente europeo e indígena americano; los valores reflejan probabilidades poblacionales de referencia.",
  },
  {
    iso2: "MX",
    name_es: "México",
    locale: "es-MX",
    region: "LATAM",
    emergency_number_es: "911 (Emergencias)",
    primary_biogeographical_group: "Latino",
    primary_biogeographical_group_es: "Latino / Mestizo Americano",
    secondary_groups: ["American", "European"],
    admixture_note_es:
      "Los porcentajes reflejan estimaciones poblacionales del grupo biogeográfico 'Latino' (CPIC CC0), no un genotipo individual.",
  },
  {
    iso2: "ES",
    name_es: "España",
    locale: "es-ES",
    region: "EUROPE",
    emergency_number_es: "112 (Emergencias) / 061",
    primary_biogeographical_group: "European",
    primary_biogeographical_group_es: "Europeo",
    secondary_groups: ["Near Eastern", "Latino"],
    admixture_note_es:
      "Se utiliza el grupo biogeográfico 'European' (CPIC CC0) como referencia poblacional.",
  },
];

const DEFAULT_PROFILE: PatientProfileInput = {
  age_band: "40-64",
  country_iso2: "CL",
  biogeographical_group: null,
  sex: "unspecified",
  pregnant: false,
  lactating: false,
  pregnant_or_lactating: false,
  renal_status: "normal",
  hepatic_status: "normal",
  care_setting: "outpatient",
  renal_context: "none",
  hepatic_child_pugh: "none",
  metabolic_flags: [],
  nutritional_flags: [],
  treatment_duration: "short_course",
  exposures: [],
  known_genotypes: [],
};

const DEFAULT_CARE_CONTEXT: CareContextInput = {
  observed_symptoms: [],
  adherence_barriers: [],
  dinner_style: "latam",
};

const VALID_AGES: AgeBand[] = ["0-17", "18-39", "40-64", "65-79", "80+"];

export default function HomePage() {
  const { locale, t } = useLocale();
  const localeRef = useRef(locale);
  localeRef.current = locale;

  const [viewMode, setViewMode] = useState<ViewMode>("patient");
  const [proGateOpen, setProGateOpen] = useState(false);
  const [pendingHospitalAfterGate, setPendingHospitalAfterGate] = useState(false);
  const [hospitalUnlocked, setHospitalUnlocked] = useState(false);
  const [hospitalGateOpen, setHospitalGateOpen] = useState(false);
  const [localHospitalLabs, setLocalHospitalLabs] = useState<LocalHospitalLabsRecord>({});
  const pendingHospitalActionRef = useRef<(() => void) | null>(null);
  const pendingHospitalCancelRef = useRef<(() => void) | null>(null);
  const [tourOpen, setTourOpen] = useState(false);
  const [tourInitialMode, setTourInitialMode] = useState<"welcome" | "tour">("welcome");
  const [tourInitialStepId, setTourInitialStepId] = useState<string | null>(null);
  const [alarmPrefs, setAlarmPrefs] = useState<MedicationAlarmPrefs>(() => ({
    ...DEFAULT_MEDICATION_ALARM_PREFS,
    enabledByDrug: {},
  }));
  const [takenTodayMap, setTakenTodayMap] = useState<Record<string, string>>({});
  const [ringingAlarm, setRingingAlarm] = useState<ScheduledAlarmOccurrence | null>(null);
  const [passiveSymptomText, setPassiveSymptomText] = useState("");
  const [passiveSymptomTiming, setPassiveSymptomTiming] = useState<
    "new_after_med" | "ongoing" | "unclear"
  >("new_after_med");
  const passiveSymptomRef = useRef<{
    text: string;
    timing: "new_after_med" | "ongoing" | "unclear";
  }>({ text: "", timing: "new_after_med" });
  const [medications, setMedications] = useState<string[]>([]);
  const [chronicMedications, setChronicMedications] = useState<string[]>([]);
  const [stages, setStages] = useState<Record<string, TreatmentStage>>({});
  const [prescriptionSources, setPrescriptionSources] = useState<
    Record<string, PrescriptionSource>
  >({});
  const [purposes, setPurposes] = useState<Record<string, string>>({});
  const [doses, setDoses] = useState<Record<string, string>>({});
  const [prescribers, setPrescribers] = useState<Record<string, string>>({});
  const [confirmedFormulations, setConfirmedFormulations] = useState<Record<string, "mycophenolate_ec_mps">>({});
  const confirmedFormulationsRef = useRef<Record<string, "mycophenolate_ec_mps">>({});
  confirmedFormulationsRef.current = confirmedFormulations;
  const [quickTestDrug, setQuickTestDrug] = useState<string | null>(null);
  const [lastExploratoryIntegration, setLastExploratoryIntegration] = useState<{
    added: string[];
    replaced: string | null;
    batchSummary?: string | null;
    ranImmediately: boolean;
    sourceLabel?: string;
    appliedBundle?: FullResolutionBundle | null;
    returnModule?: "summary" | "guidelines";
    prevAgreedPlan?: AgreedActionPlan | null;
    prevMedications: string[];
    prevChronic: string[];
    prevStages: Record<string, TreatmentStage>;
    prevSources: Record<string, PrescriptionSource>;
    prevPurposes: Record<string, string>;
    prevDoses: Record<string, string>;
    prevPrescribers: Record<string, string>;
    prevConfirmedFormulations?: Record<string, "mycophenolate_ec_mps">;
  } | null>(null);
  const [appliedPlanOnlyBundle, setAppliedPlanOnlyBundle] = useState<{
    bundle: FullResolutionBundle;
    baselineMedications: string[];
    sourceLabel: string;
  } | null>(null);
  const [profile, setProfile] = useState<PatientProfileInput>(DEFAULT_PROFILE);
  const [careContext, setCareContext] = useState<CareContextInput>(DEFAULT_CARE_CONTEXT);
  const [agreedPlan, setAgreedPlan] = useState<AgreedActionPlan | null>(null);
  const [extraPosologyRefs, setExtraPosologyRefs] = useState<Record<string, DrugPosologyReference>>({});

  const [countries, setCountries] = useState<CountryOption[]>(FALLBACK_COUNTRIES);
  const [biogeogGroups, setBiogeogGroups] = useState<BiogeogGroupOption[]>([]);
  const [supportedGenes, setSupportedGenes] = useState<SupportedGeneOption[]>([]);
  const [presets, setPresets] = useState<PresetRegimen[]>([]);
  const [indications, setIndications] = useState<IndicationOption[]>([]);
  const [symptomOptions, setSymptomOptions] = useState<ObservedSymptomOption[]>([]);
  const [adherenceBarrierOptions, setAdherenceBarrierOptions] = useState<
    { code: string; label_es: string }[]
  >([]);
  const [journalEntries, setJournalEntries] = useState<SymptomJournalEntry[]>([]);
  const [metaError, setMetaError] = useState(false);

  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [lastAnalyzedSignature, setLastAnalyzedSignature] = useState<string | null>(null);
  const [analyzedAt, setAnalyzedAt] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [printTemplate, setPrintTemplate] = useState<PrintTemplateMode>("consultation");
  const [printSafetyAudit, setPrintSafetyAudit] = useState<PrintSafetyAudit | null>(null);
  const [printAuditing, setPrintAuditing] = useState(false);
  const [pendingPrintModal, setPendingPrintModal] = useState<{
    template: PrintTemplateMode;
    audit: PrintSafetyAudit;
  } | null>(null);
  const [schedulePrintConfig, setSchedulePrintConfig] = useState<PrintableScheduleConfig | null>(null);
  const [activeModule, setActiveModule] = useState<
    "summary" | "by_drug" | "schedule" | "interactions" | "guidelines" | "exams" | "symptoms"
  >("summary");
  useEffect(() => {
    if (viewMode !== "professional" && activeModule === "guidelines") {
      setActiveModule("summary");
    }
  }, [viewMode, activeModule]);
  const [highlightedExamId, setHighlightedExamId] = useState<string | null>(null);
  const [examsSubTab, setExamsSubTab] = useState<"labs" | "vaccines">("labs");
  const [selectedDrugInnEn, setSelectedDrugInnEn] = useState<string | null>(null);
  const [drugDirGroupMode, setDrugDirGroupMode] = useState<"domain" | "priority">("domain");
  const [countrySourceHint, setCountrySourceHint] = useState<string | null>(null);
  const [detectedTimezoneIso2, setDetectedTimezoneIso2] = useState<string | null>(null);
  const [hasTimezoneCountryMismatch, setHasTimezoneCountryMismatch] = useState(false);
  const [showLocationClarifyBar, setShowLocationClarifyBar] = useState(false);

  const [savedProfiles, setSavedProfiles] = useState<LocalFamilyProfile[]>([]);
  const [activeProfileId, setActiveProfileId] = useState<string | null>(null);
  const [originHref, setOriginHref] = useState<string>("https://pascal.local/");
  const [compressedCaseToken, setCompressedCaseToken] = useState<string | null>(null);
  const [sharePin, setSharePin] = useState<string>("");
  const [pendingEncryptedHash, setPendingEncryptedHash] = useState<string | null>(null);
  const [unlockPinInput, setUnlockPinInput] = useState<string>("");
  const [unlockPinError, setUnlockPinError] = useState<boolean>(false);
  const [unlockCryptoError, setUnlockCryptoError] = useState<boolean>(false);
  const [largeText, setLargeText] = useState<boolean>(false);
  const [emergencyCardOpen, setEmergencyCardOpen] = useState<boolean>(false);
  const [monographQuery, setMonographQuery] = useState<string | null>(null);
  const [pgxModalOpen, setPgxModalOpen] = useState<boolean>(false);
  const [pgxModalTab, setPgxModalTab] = useState<"upload" | "raw_dna" | "paste" | "guided">("upload");
  const [pgxModalGene, setPgxModalGene] = useState<string | null>(null);
  const [showMobileHeroLevels, setShowMobileHeroLevels] = useState<boolean>(false);
  const [seoLandingNotice, setSeoLandingNotice] = useState<string | null>(null);
  const [capTruncationNotice, setCapTruncationNotice] = useState<string | null>(null);
  const [pascalDxBanner, setPascalDxBanner] = useState<PascalDxOriginBanner | null>(null);
  const [declaredConditions, setDeclaredConditions] = useState<DeclaredConditionContext[]>([]);
  const [externalConditionLines, setExternalConditionLines] = useState<ExternalConditionAlternativeLineInput[]>([]);
  const declaredConditionsRef = useRef<DeclaredConditionContext[]>([]);
  const drugConditionsRef = useRef<Record<string, ClinicalConditionCode>>({});
  const purposeFreeNotesRef = useRef<Record<string, string>>({});
  const [isOfflineFallback, setIsOfflineFallback] = useState<boolean>(false);

  // Pascal Pro Clínico (Zero-PHI Ed25519 local license, local clinic branding & clinical protocols)
  const [proLicense, setProLicense] = useState<StoredProLicense | null>(null);
  const [proBranding, setProBranding] = useState<ProClinicBranding>(EMPTY_PRO_BRANDING);
  const [customProtocols, setCustomProtocols] = useState<CustomClinicalProtocol[]>([]);
  const [proModalOpen, setProModalOpen] = useState(false);
  const [proModalTab, setProModalTab] = useState<"license" | "branding">("license");
  const [optimizerQuota, setOptimizerQuota] = useState<OptimizerQuotaState>(() => readOptimizerQuotaState());
  const [isCurrentRunPreset, setIsCurrentRunPreset] = useState(false);
  const [optimizerLaunchTick, setOptimizerLaunchTick] = useState(0);
  const [licenseToast, setLicenseToast] = useState<{ ok: boolean; text: string } | null>(null);
  const [hospitalBeds, setHospitalBeds] = useState<AnonymousHospitalBed[]>(() => readHospitalBedsSync());
  const [activeHospitalBedId, setActiveHospitalBedId] = useState<string | null>(null);
  const isProActive = Boolean(proLicense?.verified?.valid);

  useEffect(() => {
    const syncPro = () => {
      const lic = loadStoredProLicense();
      setProLicense(lic);
      setProBranding(loadProBranding());
      setCustomProtocols(loadCustomProtocols());
      setOptimizerQuota(readOptimizerQuotaState());
      if (hasHospitalLicenseAccess(lic)) {
        setHospitalUnlocked(true);
      }
    };
    syncPro();
    void hydrateOptimizerQuotaState().then(setOptimizerQuota);
    void hydrateHospitalBeds().then(setHospitalBeds);

    // v2.47.0 / v2.54.0: Native Capacitor Deep Links (#case= / #pascal_dx= only in native shell — Apple 3.1.1 blocks #pascal_key=)
    const unsubDeepLink = subscribeNativeAppUrlOpen((hashFragment) => {
      if (typeof window === "undefined") return;
      if (IS_NATIVE_SHELL && hashFragment.toLowerCase().includes("pascal_key=")) return;
      try {
        window.location.hash = hashFragment;
        window.dispatchEvent(new HashChangeEvent("hashchange"));
      } catch {
        // Ignore restricted history updates
      }
    });
    const unsubAutoLock = subscribeHospitalBackgroundAutoLock({
      isHospitalActive: () => isHospitalUnlockedInSession(),
      onAutoLock: () => {
        clearHospitalAccessKeyInSession();
        setHospitalUnlocked(false);
      },
    });

    // Web-only Ed25519 license activation & silent refresh (Apple 3.1.1: strictly disabled in native v1.0 Zero-IAP shell)
    if (!IS_NATIVE_SHELL) {
      const hashToken = consumePascalKeyFromWindowHash();
      if (hashToken) {
        void verifyProLicense(hashToken)
          .then((res) => {
            if (res.valid) {
              const stored: StoredProLicense = {
                token: hashToken,
                verified: res,
                verified_at_iso: new Date().toISOString(),
              };
              saveStoredProLicense(stored);
              setProLicense(stored);
              if (hasHospitalLicenseAccess(stored)) {
                setHospitalUnlocked(true);
              }
              setLicenseToast({
                ok: true,
                text: `Acceso activado: ${formatProPlanLabelEs(res.plan)}${res.holder_hint ? ` (${res.holder_hint})` : ""}${res.hospital_enabled ? " · Hospitalario 4-Ejes habilitado" : ""}.`,
              });
            } else {
              setLicenseToast({
                ok: false,
                text: res.detail_es || "La llave recibida en el enlace no es válida o ya expiró.",
              });
            }
          })
          .catch(() => {
            setLicenseToast({
              ok: false,
              text: "No se pudo verificar la llave del enlace en este momento. Intenta pegarla manualmente en Activar Pro.",
            });
          });
      } else {
        // Silent once-per-session re-verification of stored Ed25519 license (honors server jti revocations; offline-safe!)
        const existing = loadStoredProLicense();
        if (existing?.token) {
          void verifyProLicense(existing.token)
            .then((res) => {
              if (!res.valid) {
                clearStoredProLicense();
                setProLicense(null);
              } else {
                const refreshed: StoredProLicense = {
                  token: existing.token,
                  verified: res,
                  verified_at_iso: new Date().toISOString(),
                };
                saveStoredProLicense(refreshed);
                setProLicense(refreshed);
                if (hasHospitalLicenseAccess(refreshed)) {
                  setHospitalUnlocked(true);
                }
              }
            })
            .catch(() => {
              // Offline or transient network error: preserve locally cached verified Ed25519 license
            });
        }
      }
    }

    const unsubPro = subscribeProStateChanges(syncPro);
    return () => {
      unsubPro();
      unsubDeepLink();
      unsubAutoLock();
    };
  }, []);

  const handleToggleDeclaredCondition = useCallback((code: ClinicalConditionCode) => {
    const prev = declaredConditionsRef.current;
    const exists = prev.some((c) => c.condition_id === code);
    const next: DeclaredConditionContext[] = exists
      ? prev.filter((c) => c.condition_id !== code)
      : [
          ...prev,
          { condition_id: code, source: "clinician_selected" as const, time_phase: "unspecified" as const },
        ].slice(0, 12);
    declaredConditionsRef.current = next;
    setDeclaredConditions(next);
  }, []);

  const handleOpenProModal = useCallback((tab: "license" | "branding" = "license") => {
    setProModalTab(tab);
    setProModalOpen(true);
  }, []);

  const activeAbortRef = useRef<AbortController | null>(null);
  const activeProfileIdRef = useRef<string | null>(null);
  activeProfileIdRef.current = activeProfileId;
  const schedulePrintConfigRef = useRef<PrintableScheduleConfig | null>(null);
  schedulePrintConfigRef.current = schedulePrintConfig;
  const prevMedsSnapshotRef = useRef<{ meds: string[]; doses: Record<string, string> } | null>(null);
  const [heroMood, setHeroMood] = useState<CompanionMood>("calm");
  const heroMoodMeta = getPascalMoodMeta(heroMood);
  const resultsRef = useRef<HTMLDivElement>(null);

  const isHospitalCareSetting = (cs?: PatientProfileInput["care_setting"]) =>
    cs === "hospital_ward" || cs === "icu" || cs === "emergency_ed";

  const isHospitalMode =
    hospitalUnlocked &&
    viewMode === "professional" &&
    isHospitalCareSetting(profile.care_setting);
  const maxMedications = isHospitalMode
    ? 40
    : profile.care_setting === "outpatient_complex"
      ? 28
      : 18;

  const resolveSafeHydratedRegimen = useCallback(
    (
      rawProf: PatientProfileInput,
      rawMeds: string[],
      rawChronic: string[],
      allowHospital: boolean,
    ): {
      safeProfile: PatientProfileInput;
      safeMeds: string[];
      safeChronic: string[];
      truncationNotice: string | null;
    } => {
      if (allowHospital) {
        const cap = 40;
        const trimmed = rawMeds.slice(0, cap);
        const omitted = Math.max(0, rawMeds.length - trimmed.length);
        return {
          safeProfile: rawProf,
          safeMeds: trimmed,
          safeChronic: rawChronic.filter((c) => trimmed.includes(c)),
          truncationNotice:
            omitted > 0
              ? `El esquema importado tenía ${rawMeds.length} fármacos; se cargaron los primeros ${cap} (${omitted} omitidos por tope hospitalario).`
              : null,
        };
      }
      const needsComplexOutpatient =
        rawMeds.length > 18 || rawProf.care_setting === "outpatient_complex";
      const safeSetting = needsComplexOutpatient ? "outpatient_complex" : "outpatient";
      const cap = needsComplexOutpatient ? 28 : 18;
      const trimmed = rawMeds.slice(0, cap);
      const omitted = Math.max(0, rawMeds.length - trimmed.length);
      return {
        safeProfile: { ...rawProf, care_setting: safeSetting },
        safeMeds: trimmed,
        safeChronic: rawChronic.filter((c) => trimmed.includes(c)),
        truncationNotice:
          omitted > 0
            ? `El esquema tenía ${rawMeds.length} fármacos y superó el tope ambulatorio complejo (${cap}): quedaron ${omitted} fuera (${rawMeds.slice(cap).join(", ")}). Activa el entorno Hospitalario (≤40) para analizar la lista completa.`
            : null,
      };
    },
    [],
  );

  const activateHospitalModeAfterUnlock = useCallback(() => {
    if (!isProfessionalAttestedInSession()) {
      setPendingHospitalAfterGate(true);
      setProGateOpen(true);
      return;
    }
    setViewMode("professional");
    setProfile((prev) => ({
      ...prev,
      care_setting:
        prev.care_setting === "icu"
          ? "icu"
          : prev.care_setting === "emergency_ed"
            ? "emergency_ed"
            : "hospital_ward",
    }));
    try {
      window.localStorage.setItem(VIEW_MODE_STORAGE_KEY, "professional");
    } catch {
      // Ignore storage failures
    }
  }, []);

  const medicationsLengthRef = useRef(medications.length);
  medicationsLengthRef.current = medications.length;
  const hasHydratedInitialRef = useRef(false);

  const handleRequestViewMode = useCallback(
    (nextMode: ViewMode, opts?: { preserveCareSetting?: boolean }) => {
      if (nextMode === "professional" && !isProfessionalAttestedInSession()) {
        setPendingHospitalAfterGate(false);
        setProGateOpen(true);
        return;
      }
      setViewMode(nextMode);
      if (!opts?.preserveCareSetting) {
        setProfile((prev) => {
          const leavingHospital = isHospitalCareSetting(prev.care_setting);
          if (leavingHospital) {
            try {
              window.sessionStorage.removeItem("pascal_prev_round_ctx_v1");
            } catch {
              // Ignore
            }
          }
          if (nextMode === "professional") {
            if (leavingHospital) {
              return {
                ...prev,
                care_setting: medicationsLengthRef.current > 18 ? "outpatient_complex" : "outpatient",
                care_goal: "standard",
                renal_context: "none",
                hepatic_child_pugh: "none",
                metabolic_flags: [],
                nutritional_flags: [],
              };
            }
            return prev;
          }
          if (leavingHospital || (prev.care_setting && prev.care_setting !== "outpatient")) {
            return {
              ...prev,
              care_setting: "outpatient",
              care_goal: "standard",
              renal_context: "none",
              hepatic_child_pugh: "none",
              metabolic_flags: [],
              nutritional_flags: [],
            };
          }
          return prev;
        });
      }
      try {
        window.localStorage.setItem(VIEW_MODE_STORAGE_KEY, nextMode);
      } catch {
        // Ignore storage failures
      }
    },
    [],
  );

  const handleSelectHospitalMode = useCallback(() => {
    if (!isHospitalUnlockedInSession()) {
      pendingHospitalActionRef.current = activateHospitalModeAfterUnlock;
      pendingHospitalCancelRef.current = null;
      setHospitalGateOpen(true);
      return;
    }
    setHospitalUnlocked(true);
    activateHospitalModeAfterUnlock();
  }, [activateHospitalModeAfterUnlock]);

  const handleLockHospitalMode = useCallback(() => {
    clearHospitalAccessKeyInSession();
    try {
      window.sessionStorage.removeItem("pascal_prev_round_ctx_v1");
    } catch {
      // Ignore
    }
    setHospitalUnlocked(false);
    setPendingHospitalAfterGate(false);
    setLocalHospitalLabs({});
    setProfile((prev) =>
      isHospitalCareSetting(prev.care_setting)
        ? {
            ...prev,
            care_setting: medicationsLengthRef.current > 18 ? "outpatient_complex" : "outpatient",
            care_goal: "standard",
            renal_context: "none",
            hepatic_child_pugh: "none",
            metabolic_flags: [],
            nutritional_flags: [],
          }
        : prev,
    );
  }, []);

  const handleToggleLargeText = useCallback(() => {
    setLargeText((prev) => {
      const next = !prev;
      if (typeof document !== "undefined") {
        document.documentElement.classList.toggle("pascal-large-text", next);
      }
      try {
        window.localStorage.setItem(LARGE_TEXT_STORAGE_KEY, next ? "1" : "0");
      } catch {
        // Ignore storage failures
      }
      return next;
    });
  }, []);

  const handleChangePassiveSymptom = useCallback(
    (text: string, timing: "new_after_med" | "ongoing" | "unclear") => {
      setPassiveSymptomText(text);
      setPassiveSymptomTiming(timing);
      passiveSymptomRef.current = { text, timing };
    },
    [],
  );

  const currentSignature = useMemo(
    () =>
      JSON.stringify({
        medications,
        chronicMedications,
        stages,
        prescriptionSources,
        purposes,
        doses,
        prescribers,
        confirmedFormulations,
        declaredConditions,
        quickTestDrug,
        profile,
        careContext,
        passiveSymptomText,
        passiveSymptomTiming,
      }),
    [
      medications,
      chronicMedications,
      stages,
      prescriptionSources,
      purposes,
      doses,
      prescribers,
      confirmedFormulations,
      declaredConditions,
      quickTestDrug,
      profile,
      careContext,
      passiveSymptomText,
      passiveSymptomTiming,
    ],
  );
  const isStale =
    result !== null && lastAnalyzedSignature !== null && currentSignature !== lastAnalyzedSignature;

  const lastReconciledResultRef = useRef<AnalyzeResponse | null>(null);
  const hospLinkedByOptionRef = useRef<
    Record<string, import("@/lib/planSwitchSync").SwitchLinkRecord>
  >({});

  const memoizedDrugDefaultIndications = useMemo<Record<string, string[]>>(() => {
    if (!result?.drugs) return {};
    return Object.fromEntries(
      result.drugs.flatMap((ds) => {
        const inds = ds.drug.default_indications || [];
        if (!inds.length) return [];
        const keys = [
          ds.drug.input_query.toLowerCase(),
          ds.drug.inn_es.toLowerCase(),
          ds.drug.inn_es.split(" (")[0].trim().toLowerCase(),
        ];
        return keys.map((k) => [k, inds] as [string, string[]]);
      }),
    );
  }, [result]);

  // Auto-reconcile decoded `#case=` QR agreedPlan posology keys ONCE per newly arrived `result`
  // (NEVER re-runs on user keystrokes in Step 2 Posology!)
  useEffect(() => {
    if (!result || !agreedPlan?.posologies?.length) return;
    if (lastReconciledResultRef.current === result) return;
    lastReconciledResultRef.current = result;
    const reconciled = reconcileAgreedPlanPosologies(agreedPlan, result);
    if (reconciled && reconciled !== agreedPlan) {
      setAgreedPlan(reconciled);
    }
  }, [result, agreedPlan]);

  // Lifted critical prescribing-error lock (guards ActionPlanBuilder, PrintableReport, AgreedPlanBanner, QR & Print!)
  const criticalPosologyAlerts = useMemo(() => {
    if (!result || !agreedPlan?.posologies?.length) return [];
    return evaluatePosologyAlerts(agreedPlan.posologies, result, extraPosologyRefs).filter(
      (a) => a.severity === "critical",
    );
  }, [result, agreedPlan, extraPosologyRefs]);

  const criticalPosologyFingerprint = useMemo(
    () => buildCriticalAlertsFingerprint(criticalPosologyAlerts),
    [criticalPosologyAlerts],
  );

  const hasUnackedCriticalPosology =
    criticalPosologyAlerts.length > 0 &&
    agreedPlan?.critical_override_fingerprint !== criticalPosologyFingerprint;

  // Never leak unverified critical posology errors into QR URLs, Printed sheets, Pillbox, or ER wallet!
  const safeAgreedPlanForShare = useMemo<AgreedActionPlan | null>(() => {
    if (!agreedPlan) return null;
    if (!hasUnackedCriticalPosology) return agreedPlan;
    return { ...agreedPlan, posologies: [] };
  }, [agreedPlan, hasUnackedCriticalPosology]);

  // Propagate verified AgreedActionPlan posologies into Pillbox, TodayQuickBar, Fridge PDF & WhatsApp handoff!
  const effectiveDailySchedule = useMemo(
    () =>
      applyAgreedPlanToSchedule(
        result?.daily_schedule ?? null,
        hasUnackedCriticalPosology ? null : agreedPlan,
      ),
    [result?.daily_schedule, agreedPlan, hasUnackedCriticalPosology],
  );

  const effectiveScheduleConfig = useMemo(
    () =>
      applyAgreedPlanToScheduleConfig(
        schedulePrintConfig,
        hasUnackedCriticalPosology ? null : agreedPlan,
      ),
    [schedulePrintConfig, agreedPlan, hasUnackedCriticalPosology],
  );

  const effectiveResultForSchedule = useMemo(() => {
    if (!result) return null;
    if (!effectiveDailySchedule || effectiveDailySchedule === result.daily_schedule) return result;
    return { ...result, daily_schedule: effectiveDailySchedule };
  }, [result, effectiveDailySchedule]);

  const activeProfileKey = activeProfileId || "default";
  const isSafetyHoldActive =
    result?.passive_adr_assessment?.triage_level === "urgent_er" ||
    result?.before_first_dose?.verdict === "hold_and_confirm";

  useEffect(() => {
    setAlarmPrefs(loadAlarmPrefs(activeProfileKey));
    setTakenTodayMap(loadDailyTakenDoses(activeProfileKey));
    const onTakenUpdated = () => {
      setTakenTodayMap(loadDailyTakenDoses(activeProfileKey));
    };
    window.addEventListener(DAILY_TAKEN_UPDATED_EVENT, onTakenUpdated);
    return () => window.removeEventListener(DAILY_TAKEN_UPDATED_EVENT, onTakenUpdated);
  }, [activeProfileKey]);

  const handleChangeAlarmPrefs = useCallback(
    (next: MedicationAlarmPrefs) => {
      setAlarmPrefs(next);
      saveAlarmPrefs(activeProfileKey, next);
    },
    [activeProfileKey],
  );

  // Foreground live medication reminder tick (100% local, zero push servers, 0% PHI)
  useEffect(() => {
    if (!alarmPrefs.inAppAlarmsEnabled || !effectiveDailySchedule || viewMode === "professional") {
      return;
    }

    const checkDueAlarms = () => {
      const now = new Date();
      const nowMs = now.getTime();
      const liveTaken = loadDailyTakenDoses(activeProfileKey);
      const occurrences = buildTodayAlarmOccurrences(
        effectiveDailySchedule,
        effectiveScheduleConfig,
        alarmPrefs,
        liveTaken,
        now,
        activeProfileKey,
      );
      const adapter = getActiveAlarmSchedulerAdapter();

      for (const occ of occurrences) {
        if (occ.alreadyTaken) continue;
        if (isAlarmDismissedToday(occ.occurrenceId)) continue;
        const snoozeUntil = getAlarmSnoozeUntil(occ.occurrenceId);
        const isDue =
          snoozeUntil !== null
            ? nowMs >= snoozeUntil
            : nowMs >= occ.scheduledEpochMs && nowMs <= occ.scheduledEpochMs + 30 * 60_000;
        if (!isDue) continue;
        if (hasAlarmFiredRecently(occ.occurrenceId, snoozeUntil)) continue;

        markAlarmFired(occ.occurrenceId, nowMs);
        void adapter.notifyOccurrence(occ, alarmPrefs, localeRef.current);
        setRingingAlarm(occ);
        break;
      }
    };

    checkDueAlarms();
    const timer = window.setInterval(checkDueAlarms, 15_000);
    const onVisibility = () => {
      if (document.visibilityState === "visible") checkDueAlarms();
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [alarmPrefs, effectiveDailySchedule, effectiveScheduleConfig, viewMode, activeProfileKey]);

  // Native iOS/Android atomic lock-screen notification reconciliation (<=64 iOS cap, 0 ghost alarms, 0% PHI)
  useEffect(() => {
    if (!IS_NATIVE_SHELL) return;
    const adapter = getActiveAlarmSchedulerAdapter();
    if (
      !alarmPrefs.inAppAlarmsEnabled ||
      !effectiveDailySchedule ||
      viewMode === "professional" ||
      isSafetyHoldActive
    ) {
      void adapter.cancelAll();
      return;
    }
    if (!adapter.syncAtomicNativeSchedule) return;
    const now = new Date();
    const occurrences = buildTodayAlarmOccurrences(
      effectiveDailySchedule,
      effectiveScheduleConfig,
      alarmPrefs,
      takenTodayMap,
      now,
      activeProfileKey,
    );
    const dominoShifts = loadTodayDominoShifts(getTodayLocalYmd());
    void adapter.syncAtomicNativeSchedule({
      occurrences,
      agreedPlan: safeAgreedPlanForShare,
      dominoShifts,
      discreetMode: alarmPrefs.discreetMode,
    });
  }, [
    alarmPrefs,
    effectiveDailySchedule,
    effectiveScheduleConfig,
    takenTodayMap,
    safeAgreedPlanForShare,
    viewMode,
    activeProfileKey,
    isSafetyHoldActive,
  ]);

  const caseSnapshot = useMemo(
    () => ({
      medications,
      chronicMedications,
      stages,
      prescriptionSources,
      purposes,
      doses,
      prescribers,
      profile,
      careContext,
      agreedPlan: safeAgreedPlanForShare,
      scheduleConfig: schedulePrintConfig,
    }),
    [
      medications,
      chronicMedications,
      stages,
      prescriptionSources,
      purposes,
      doses,
      prescribers,
      profile,
      careContext,
      safeAgreedPlanForShare,
      schedulePrintConfig,
    ],
  );

  // Sync token for instant QR + async deflate-raw OR AES-256-GCM PIN encryption
  const syncCaseToken = useMemo(() => encodeCaseHashSync(caseSnapshot), [caseSnapshot]);
  useEffect(() => {
    let active = true;
    const cleanPin = sharePin.trim();
    const promise =
      cleanPin.length >= 4
        ? encodeCaseHashWithPin(caseSnapshot, cleanPin)
        : encodeCaseHashAsync(caseSnapshot);
    void promise.then((tok) => {
      if (active) setCompressedCaseToken(tok);
    });
    return () => {
      active = false;
    };
  }, [caseSnapshot, sharePin]);

  const effectiveCaseToken = compressedCaseToken || syncCaseToken;
  const proShareUrl = useMemo(
    () => buildCaseShareUrl(originHref, caseSnapshot, "professional", effectiveCaseToken),
    [originHref, caseSnapshot, effectiveCaseToken],
  );
  const caregiverShareUrl = useMemo(
    () => buildCaseShareUrl(originHref, caseSnapshot, "caregiver", effectiveCaseToken, "pillbox"),
    [originHref, caseSnapshot, effectiveCaseToken],
  );

  const loadMetadata = useCallback(async () => {
    setMetaError(false);
    try {
      const [countryRes, regimenRes, contextRes] = await Promise.all([
        getCountries(locale),
        getRegimens(locale),
        getCatalogContext(locale),
      ]);
      if (countryRes.countries.length > 0) setCountries(countryRes.countries);
      setBiogeogGroups(countryRes.biogeographical_groups);
      setSupportedGenes(countryRes.supported_genes || []);
      setPresets(regimenRes);
      setIndications(contextRes.indications || []);
      setSymptomOptions(contextRes.observed_symptoms || []);
      setAdherenceBarrierOptions(contextRes.adherence_barriers || []);
    } catch {
      setMetaError(true);
    }
  }, [locale]);

  useEffect(() => {
    void loadMetadata();
  }, [loadMetadata]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const hasSharedCase =
      window.location.hash.includes("case=") ||
      window.location.hash.includes("pascal_dx_orders=") ||
      window.location.search.includes("meds=");
    if (!hasSharedCase && !hasSeenOnboardingTour()) {
      setTourInitialMode("welcome");
      setTourOpen(true);
    }
  }, []);

  const runQuery = useCallback(
    async (
      medsToAnalyze: string[],
      chronicToUse: string[],
      stagesToUse: Record<string, TreatmentStage>,
      sourcesToUse: Record<string, PrescriptionSource>,
      purposesToUse: Record<string, string>,
      dosesToUse: Record<string, string>,
      prescribersToUse: Record<string, string>,
      profileToUse: PatientProfileInput,
      careContextToUse: CareContextInput,
      scrollToResults = false,
      quickDrug: string | null = null,
      overrideScheduleConfig: PrintableScheduleConfig | null = null,
      targetModuleAfter: "summary" | "by_drug" | "schedule" | "interactions" | "guidelines" | "exams" | "symptoms" = "summary",
      confirmedFormulationsOverride?: Record<string, "mycophenolate_ec_mps">,
    ) => {
      const formToUse = confirmedFormulationsOverride ?? confirmedFormulationsRef.current;
      const effectiveMeds =
        quickDrug && !medsToAnalyze.some((m) => m.toLowerCase() === quickDrug.toLowerCase())
          ? [...medsToAnalyze, quickDrug]
          : medsToAnalyze;
      if (effectiveMeds.length === 0) return;
      activeAbortRef.current?.abort();
      const controller = new AbortController();
      activeAbortRef.current = controller;

      const sig = JSON.stringify({
        medications: medsToAnalyze,
        chronicMedications: chronicToUse,
        stages: stagesToUse,
        prescriptionSources: sourcesToUse,
        purposes: purposesToUse,
        doses: dosesToUse,
        prescribers: prescribersToUse,
        confirmedFormulations: formToUse,
        declaredConditions: declaredConditionsRef.current,
        quickTestDrug: quickDrug,
        profile: profileToUse,
        careContext: careContextToUse,
        passiveSymptomText: passiveSymptomRef.current.text,
        passiveSymptomTiming: passiveSymptomRef.current.timing,
      });

      const chronicSet = new Set(chronicToUse.map((c) => c.toLowerCase()));
      const entries: MedicationCaseItem[] = effectiveMeds.map((name) => {
        const key = name.toLowerCase();
        const isQuick = quickDrug !== null && key === quickDrug.toLowerCase() && !medsToAnalyze.some((m) => m.toLowerCase() === key);
        const stage: TreatmentStage = isQuick
          ? "prn_otc"
          : stagesToUse[key] || (chronicSet.has(key) ? "chronic_months" : "to_start");
        const prescription_source: PrescriptionSource = isQuick
          ? "pharmacy_suggested"
          : sourcesToUse[key] || "prescribed_md";
        const status: MedicationCaseItem["status"] =
          stage === "prn_otc"
            ? "otc_supplement"
            : stage === "chronic_months"
              ? "chronic"
              : "new_rx";
        const rawPurpose = purposesToUse[key] || null;
        const isCanonPurpose = Boolean(rawPurpose && /^[a-z0-9_]{2,40}$/.test(rawPurpose));
        const freeNote = purposeFreeNotesRef.current[key] || (!isCanonPurpose && rawPurpose ? rawPurpose.slice(0, 70) : null);
        return {
          name,
          status,
          treatment_stage: stage,
          prescription_source,
          purpose_code: isCanonPurpose ? rawPurpose : null,
          purpose_free_es: freeNote,
          condition_id: drugConditionsRef.current[key] || null,
          dose_text: dosesToUse[key]?.trim() || null,
          prescriber_tag: prescribersToUse[key]?.trim() || null,
          confirmed_formulation: formToUse[key] || null,
        };
      });

      setLoading(true);
      setError(null);
      try {
        // Ephemeral 0% PHI shift-to-shift snapshot from browser sessionStorage (only in Hospitalario mode)
        const prevRoundKey = "pascal_prev_round_ctx_v1";
        let prevRoundCtx: import("@/lib/types").PreviousRoundContextInput | null = null;
        if (isHospitalCareSetting(profileToUse.care_setting)) {
          try {
            const rawPrev = window.sessionStorage.getItem(prevRoundKey);
            if (rawPrev) {
              const parsedPrev = JSON.parse(rawPrev) as import("@/lib/types").PreviousRoundContextInput;
              if (parsedPrev && Array.isArray(parsedPrev.previous_alert_ids)) {
                prevRoundCtx = parsedPrev;
              }
            }
          } catch {
            prevRoundCtx = null;
          }
        }
        const response = await analyzeMedications(
          {
            medications: effectiveMeds,
            chronic_medications: chronicToUse,
            medication_entries: entries,
            care_context: {
              ...careContextToUse,
              passive_symptom_text: passiveSymptomRef.current.text.trim() || null,
              passive_symptom_timing: passiveSymptomRef.current.timing,
            },
            profile: profileToUse,
            declared_conditions: declaredConditionsRef.current,
            previous_round_context: prevRoundCtx,
            lang: localeRef.current,
          },
          controller.signal,
        );
        if (controller.signal.aborted) return;
        // Persist canonical 5-family alert IDs from backend in sessionStorage ONLY (0% PHI) for next 8h shift
        if (isHospitalCareSetting(profileToUse.care_setting)) {
          try {
            const backendIds =
              response.longitudinal_delta?.current_alert_ids ||
              response.hospital_safety?.current_alert_ids ||
              null;
            const backendSevs =
              response.longitudinal_delta?.current_alert_severities ||
              response.hospital_safety?.current_alert_severities ||
              null;
            const alertIds: string[] = backendIds ? [...backendIds] : [];
            const alertSevs: Record<string, string> = backendSevs ? { ...backendSevs } : {};
            if (!backendIds) {
              for (const f of response.hospital_safety?.findings || []) {
                if (!f.attenuated_by_care_goal) {
                  alertIds.push(f.finding_id);
                  alertSevs[f.finding_id] = f.severity;
                }
              }
              for (const inter of response.interactions || []) {
                const aid =
                  inter.finding_id || `ddi:${[inter.drug_a_en, inter.drug_b_en].sort().join(":")}`;
                alertIds.push(aid);
                alertSevs[aid] = inter.severity;
              }
            }
            const pausedHome = entries
              .filter((e) => e.treatment_stage === "paused_md")
              .map((e) => e.name);
            const nextSnap: import("@/lib/types").PreviousRoundContextInput = {
              previous_round_label: "Ronda previa",
              previous_alert_ids: Array.from(new Set(alertIds)).slice(0, 250),
              previous_alert_severities: alertSevs,
              held_home_medications: pausedHome.slice(0, 25),
              was_aki_or_npo_previously:
                profileToUse.renal_context === "aki_unstable" ||
                (profileToUse.nutritional_flags || []).includes("npo_fasting"),
            };
            window.sessionStorage.setItem(prevRoundKey, JSON.stringify(nextSnap));
          } catch {
            // Ignore sessionStorage errors
          }
        }
        const freshScheduleCfg = buildDefaultPrintableScheduleConfig(response.daily_schedule);
        const nextScheduleCfg =
          overrideScheduleConfig ??
          mergePrintableScheduleConfigs(freshScheduleCfg, schedulePrintConfigRef.current);
        const nowFormatted = new Date().toLocaleString(
          response.country_context.locale || "es-ES",
          {
            dateStyle: "medium",
            timeStyle: "short",
          },
        );
        // Record concise local change mini-log ("Qué cambió hoy") when meds or doses changed
        if (prevMedsSnapshotRef.current) {
          const prevMedsLow = new Map(prevMedsSnapshotRef.current.meds.map((m) => [m.toLowerCase(), m]));
          const nextMedsLow = new Map(medsToAnalyze.map((m) => [m.toLowerCase(), m]));
          const diffs: string[] = [];
          for (const [k, label] of nextMedsLow.entries()) {
            if (!prevMedsLow.has(k)) {
              diffs.push(`+${label.split(" (")[0]}`);
            } else {
              const oldD = (prevMedsSnapshotRef.current.doses[k] || "").trim();
              const newD = (dosesToUse[k] || "").trim();
              if (newD && newD !== oldD) {
                diffs.push(`${label.split(" (")[0]} ${oldD || "sin dosis"}→${newD}`);
              }
            }
          }
          for (const [k, label] of prevMedsLow.entries()) {
            if (!nextMedsLow.has(k)) {
              diffs.push(`-${label.split(" (")[0]}`);
            }
          }
          if (diffs.length > 0) {
            appendRegimenChange(activeProfileIdRef.current || "default", diffs.join(" · "));
          }
        }
        prevMedsSnapshotRef.current = { meds: [...medsToAnalyze], doses: { ...dosesToUse } };
        setResult(response);
        setIsOfflineFallback(false);
        setSchedulePrintConfig(nextScheduleCfg);
        setSelectedDrugInnEn(response.drugs[0]?.drug.inn_en ?? null);
        setActiveModule(targetModuleAfter);
        setLastAnalyzedSignature(sig);
        setAnalyzedAt(nowFormatted);
        try {
          const cachedPayload: OfflineCachedAnalysis = {
            result: stripExploratoryFromAnalyzeResponse(response),
            analyzedAt: nowFormatted,
            scheduleConfig: nextScheduleCfg,
            medications: medsToAnalyze,
            profile: stripExploratoryGenotypesFromProfile(profileToUse),
          };
          window.localStorage.setItem(OFFLINE_RESULT_STORAGE_KEY, JSON.stringify(cachedPayload));
          if (activeProfileIdRef.current) {
            void saveProfileOfflineResult(activeProfileIdRef.current, response, nextScheduleCfg);
          }
        } catch {
          // Ignore quota errors
        }
        if (scrollToResults) {
          setTimeout(() => {
            resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
          }, 120);
        }
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        // Graceful offline & "lie-fi" fallback (e.g. hospital captive Wi-Fi, 502/503/504, network timeout)
        const isConnectivityFailure =
          (typeof navigator !== "undefined" && !navigator.onLine) ||
          err instanceof TypeError ||
          (err instanceof ApiHttpError && (err.status === 0 || err.status >= 502)) ||
          (err instanceof Error &&
            /sin conexi[oó]n|tard[oó] demasiado|failed to fetch|networkerror/i.test(err.message));
        try {
          if (isConnectivityFailure) {
            if (activeProfileIdRef.current) {
              const idbHit = await loadProfileOfflineResult(activeProfileIdRef.current);
              if (idbHit?.result) {
                setResult(idbHit.result);
                setSchedulePrintConfig(
                  idbHit.scheduleConfig ??
                    buildDefaultPrintableScheduleConfig(idbHit.result.daily_schedule),
                );
                setAnalyzedAt(idbHit.saved_at_iso.slice(0, 16).replace("T", " "));
                setIsOfflineFallback(true);
                setError(null);
                return;
              }
            }
            const rawOffline = window.localStorage.getItem(OFFLINE_RESULT_STORAGE_KEY);
            if (rawOffline) {
              const parsed = JSON.parse(rawOffline) as OfflineCachedAnalysis;
              if (parsed?.result) {
                setResult(parsed.result);
                setSchedulePrintConfig(
                  parsed.scheduleConfig ??
                    buildDefaultPrintableScheduleConfig(parsed.result.daily_schedule),
                );
                setAnalyzedAt(parsed.analyzedAt || "");
                setIsOfflineFallback(true);
                setError(null);
                return;
              }
            }
          }
        } catch {
          // Ignore cache read failures
        }
        setError(
          err instanceof Error
            ? err.message
            : "No se pudo completar el análisis en este momento. Intenta nuevamente.",
        );
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    },
    [],
  );

  useEffect(() => {
    if (!result || medications.length === 0) return;
    if ((result.lang || "es") === locale) return;
    void runQuery(
      medications,
      chronicMedications,
      stages,
      prescriptionSources,
      purposes,
      doses,
      prescribers,
      profile,
      careContext,
      false,
      quickTestDrug,
      null,
      activeModule,
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [locale]);

  // Hydrate local family profiles + stateless `#case=` hash fragment (with legacy `?meds=` fallback)
  // MUST run strictly ONCE on initial mount — NEVER re-run when medications or hospital care_setting change!
  useEffect(() => {
    if (hasHydratedInitialRef.current) return;
    hasHydratedInitialRef.current = true;
    setOriginHref(IS_NATIVE_SHELL ? SITE_URL : window.location.href);

    // 0. Restore A+ large text preference, session hospital unlock & persisted lens
    setHospitalUnlocked(isHospitalUnlockedInSession());
    try {
      if (window.localStorage.getItem(LARGE_TEXT_STORAGE_KEY) === "1") {
        setLargeText(true);
        document.documentElement.classList.add("pascal-large-text");
      }
      const savedMode = window.localStorage.getItem(VIEW_MODE_STORAGE_KEY);
      if (savedMode === "patient" || savedMode === "caregiver") {
        setViewMode(savedMode);
      } else if (savedMode === "professional" && isProfessionalAttestedInSession()) {
        setViewMode("professional");
      }
    } catch {
      // Ignore storage errors
    }

    // 1. Load local family profiles (migrating v1 cabinet if present)
    try {
      const rawV2 = window.localStorage.getItem(PROFILES_STORAGE_KEY);
      if (rawV2) {
        const parsed = JSON.parse(rawV2) as LocalFamilyProfile[];
        if (Array.isArray(parsed)) setSavedProfiles(parsed.slice(0, 5));
      } else {
        // Recover automatically from durable IndexedDB mirror if Safari cleared localStorage!
        void idbGet<LocalFamilyProfile[]>(IDB_PROFILES_KEY).then((idbProfiles) => {
          if (Array.isArray(idbProfiles) && idbProfiles.length > 0) {
            const safeList = idbProfiles.slice(0, 5);
            setSavedProfiles(safeList);
            try {
              window.localStorage.setItem(PROFILES_STORAGE_KEY, JSON.stringify(safeList));
            } catch {
              // Ignore quota errors
            }
          }
        });
        const rawLegacy = window.localStorage.getItem(LEGACY_CABINET_KEY);
        if (rawLegacy) {
          const leg = JSON.parse(rawLegacy) as {
            medications?: string[];
            chronicMedications?: string[];
          };
          if (Array.isArray(leg.medications) && leg.medications.length > 0) {
            const migrated: LocalFamilyProfile = {
              id: "legacy-1",
              label: "Mi botiquín",
              medications: leg.medications.slice(0, 18),
              chronic_medications: Array.isArray(leg.chronicMedications)
                ? leg.chronicMedications
                : [],
              purposes: {},
              doses: {},
              profile: DEFAULT_PROFILE,
              dinner_style: "latam",
              updated_at: new Date().toISOString(),
            };
            setSavedProfiles([migrated]);
            window.localStorage.setItem(PROFILES_STORAGE_KEY, JSON.stringify([migrated]));
          }
        }
      }
    } catch {
      // Ignore storage failures
    }

      // 2. Hydrate `#case=` hash fragment (zero server logging!) and auto-run analysis
    const hydrate = async () => {
      try {
        const rawJournal = window.localStorage.getItem("pascal_symptom_journal_v1");
        if (rawJournal) {
          const parsedJ = JSON.parse(rawJournal) as SymptomJournalEntry[];
          if (Array.isArray(parsedJ)) setJournalEntries(parsedJ.slice(0, 14));
        }
      } catch {
        // Ignore storage failures
      }

      if (window.location.hash && window.location.hash.includes("pascal_dx_orders=")) {
        const detectedCountry = detectInitialCountry();
        const dxDecoded = decodePascalDxOrdersHash(window.location.hash, detectedCountry.iso2);
        if (dxDecoded) {
          // Clear fragment immediately for 0-PHI browser history hygiene
          try {
            window.history.replaceState(null, "", window.location.pathname + window.location.search);
          } catch {
            // ignore history API errors
          }
          const dxNeedsHospital = isHospitalCareSetting(dxDecoded.profile.care_setting);
          const applyDxDecoded = (allowHospital: boolean) => {
            const { safeProfile: safeProf, safeMeds, safeChronic, truncationNotice } =
              resolveSafeHydratedRegimen(
                dxDecoded.profile,
                dxDecoded.medications,
                dxDecoded.chronicMedications,
                allowHospital,
              );
            setCapTruncationNotice(truncationNotice);
            handleRequestViewMode("professional", {
              preserveCareSetting: allowHospital || safeProf.care_setting === "outpatient_complex",
            });
            setPascalDxBanner(dxDecoded.banner);
            declaredConditionsRef.current = dxDecoded.declaredConditions;
            drugConditionsRef.current = dxDecoded.drugConditions;
            purposeFreeNotesRef.current = dxDecoded.purposeFreeNotes;
            setDeclaredConditions(dxDecoded.declaredConditions);
            setExternalConditionLines(dxDecoded.externalConditionLines || []);
            setMedications(safeMeds);
            setChronicMedications(safeChronic);
            setStages(dxDecoded.stages);
            setPrescriptionSources(dxDecoded.prescriptionSources);
            setPurposes(dxDecoded.purposes);
            setDoses(dxDecoded.doses);
            setPrescribers(dxDecoded.prescribers);
            setProfile(safeProf);
            setCareContext(dxDecoded.careContext);
            setAgreedPlan(null);
            if (safeMeds.length > 0) {
              void runQuery(
                safeMeds,
                safeChronic,
                dxDecoded.stages,
                dxDecoded.prescriptionSources,
                dxDecoded.purposes,
                dxDecoded.doses,
                dxDecoded.prescribers,
                safeProf,
                dxDecoded.careContext,
                true,
                null,
                null,
                "summary",
              );
            }
          };
          if (dxNeedsHospital && !isHospitalUnlockedInSession()) {
            pendingHospitalActionRef.current = () => applyDxDecoded(true);
            pendingHospitalCancelRef.current = () => applyDxDecoded(false);
            setHospitalGateOpen(true);
          } else {
            applyDxDecoded(dxNeedsHospital);
          }
          return;
        }
      }

      if (window.location.hash && window.location.hash.includes("case=")) {
        const decoded = await decodeCaseHash(window.location.hash);
        if (decoded?.needsPin) {
          setPendingEncryptedHash(window.location.hash);
          return;
        }
        if (decoded) {
          const caseNeedsHospital = isHospitalCareSetting(decoded.state.profile.care_setting);
          const applyCaseDecoded = (allowHospital: boolean) => {
            const { safeProfile: safeProf, safeMeds, safeChronic, truncationNotice } =
              resolveSafeHydratedRegimen(
                decoded.state.profile,
                decoded.state.medications,
                decoded.state.chronicMedications,
                allowHospital,
              );
            setCapTruncationNotice(truncationNotice);
            if (decoded.role) {
              handleRequestViewMode(decoded.role, {
                preserveCareSetting: allowHospital || safeProf.care_setting === "outpatient_complex",
              });
            }
            const decStages = decoded.state.stages || {};
            const decSources = decoded.state.prescriptionSources || {};
            const decPrescribers = decoded.state.prescribers || {};
            const targetMod =
              decoded.targetTab === "pillbox"
                ? "schedule"
                : decoded.targetTab === "symptoms"
                  ? "symptoms"
                  : "summary";
            setMedications(safeMeds);
            setChronicMedications(safeChronic);
            setStages(decStages);
            setPrescriptionSources(decSources);
            setPurposes(decoded.state.purposes);
            setDoses(decoded.state.doses);
            setPrescribers(decPrescribers);
            setProfile(safeProf);
            setCareContext(decoded.state.careContext);
            setAgreedPlan(decoded.state.agreedPlan);
            void runQuery(
              safeMeds,
              safeChronic,
              decStages,
              decSources,
              decoded.state.purposes,
              decoded.state.doses,
              decPrescribers,
              safeProf,
              decoded.state.careContext,
              true,
              null,
              decoded.state.scheduleConfig ?? null,
              targetMod,
            );
          };
          if (caseNeedsHospital && !isHospitalUnlockedInSession()) {
            pendingHospitalActionRef.current = () => applyCaseDecoded(true);
            pendingHospitalCancelRef.current = () => applyCaseDecoded(false);
            setHospitalGateOpen(true);
          } else {
            applyCaseDecoded(caseNeedsHospital);
          }
          return;
        }
      }

      // 3. Legacy & SEO `?meds=` query-string — auto-analyzes immediately on load!
      const params = new URLSearchParams(window.location.search);
      const medsParam = params.get("meds");
      const countryParam = params.get("country");
      const ageParam = params.get("age");
      const modeParam = params.get("mode");

      const hospitalUnlockedNow = isHospitalUnlockedInSession();
      if (modeParam === "hospital") {
        handleSelectHospitalMode();
      } else if (modeParam === "professional" || modeParam === "patient" || modeParam === "caregiver") {
        handleRequestViewMode(modeParam);
      }

      let hydratedProfile: PatientProfileInput = {
        ...DEFAULT_PROFILE,
        ...(modeParam === "hospital" && hospitalUnlockedNow ? { care_setting: "hospital_ward" as const } : {}),
      };
      let hydratedCare: CareContextInput = { ...DEFAULT_CARE_CONTEXT };

      if (countryParam || ageParam) {
        const nextIso =
          countryParam && /^[A-Za-z]{2}$/.test(countryParam) ? countryParam.toUpperCase() : null;
        hydratedProfile = {
          ...hydratedProfile,
          country_iso2: nextIso ?? hydratedProfile.country_iso2,
          age_band:
            ageParam && VALID_AGES.includes(ageParam as AgeBand)
              ? (ageParam as AgeBand)
              : hydratedProfile.age_band,
        };
        setProfile(hydratedProfile);
        if (nextIso) {
          hydratedCare = {
            ...hydratedCare,
            dinner_style: nextIso === "ES" ? "spain" : "latam",
          };
          setCareContext(hydratedCare);
          setCountrySourceHint("parámetro de enlace");
        }
      } else {
        // Passive 0%-PHI client-side country inference (saved preference -> IANA timezone -> locale)
        const detected = detectInitialCountry();
        hydratedProfile = {
          ...hydratedProfile,
          country_iso2: detected.iso2,
        };
        hydratedCare = {
          ...hydratedCare,
          dinner_style: detected.iso2 === "ES" ? "spain" : "latam",
        };
        setProfile(hydratedProfile);
        setCareContext(hydratedCare);
        setDetectedTimezoneIso2(detected.timezoneIso2);
        setHasTimezoneCountryMismatch(detected.hasTimezoneMismatch);
        setShowLocationClarifyBar(detected.needsUpfrontClarification);
        setCountrySourceHint(
          detected.source === "saved"
            ? detected.hasTimezoneMismatch
              ? "guardado antes (difiere de tu zona horaria)"
              : detected.isConfirmedByUser
                ? "confirmado por ti"
                : "preferencia guardada en tu navegador"
            : detected.source === "timezone"
              ? "detectado pasivamente por zona horaria local"
              : detected.source === "locale"
                ? "detectado por idioma del navegador"
                : null,
        );
      }

      if (medsParam) {
        const rawUrlMeds = medsParam
          .split(",")
          .map((m) => m.trim())
          .filter(Boolean);
        const allowUrlHospital = modeParam === "hospital" && hospitalUnlockedNow;
        const { safeProfile: urlSafeProf, safeMeds: parsedMeds, truncationNotice: urlTrunc } =
          resolveSafeHydratedRegimen(hydratedProfile, rawUrlMeds, [], allowUrlHospital);
        setCapTruncationNotice(urlTrunc);
        if (parsedMeds.length > 0) {
          const initStages: Record<string, TreatmentStage> = {};
          parsedMeds.forEach((m) => {
            initStages[m.toLowerCase()] = "to_start";
          });
          setMedications(parsedMeds);
          setChronicMedications([]);
          setStages(initStages);
          setPrescriptionSources({});
          setPurposes({});
          setDoses({});
          setPrescribers({});
          if (urlSafeProf.care_setting !== hydratedProfile.care_setting) {
            setProfile(urlSafeProf);
          }
          setSeoLandingNotice(
            `Analizando automáticamente ${parsedMeds.join(" + ")} desde el enlace. Puedes ajustar edad, país o sumar otros remedios arriba.`,
          );
          void runQuery(
            parsedMeds,
            [],
            initStages,
            {},
            {},
            {},
            {},
            urlSafeProf,
            hydratedCare,
            true,
            null,
          );
          return;
        }
      }

      // 4. Day-2+ Instant Restore (ONLINE & OFFLINE!): restore last saved botiquín / active profile immediately
      try {
        const lastActiveProfId = window.localStorage.getItem(ACTIVE_PROFILE_STORAGE_KEY);
        const isOfflineNow = typeof navigator !== "undefined" && !navigator.onLine;
        const rawProfilesAfter = window.localStorage.getItem(PROFILES_STORAGE_KEY);
        const parsedProfs: LocalFamilyProfile[] = rawProfilesAfter
          ? (JSON.parse(rawProfilesAfter) as LocalFamilyProfile[])
          : [];
        const targetProf =
          (lastActiveProfId ? parsedProfs.find((p) => p.id === lastActiveProfId) : null) ||
          parsedProfs[0] ||
          null;

        if (targetProf) {
          setActiveProfileId(targetProf.id);
          setMedications(targetProf.medications || []);
          setChronicMedications(targetProf.chronic_medications || []);
          setStages(targetProf.stages || {});
          setPrescriptionSources(targetProf.prescription_sources || {});
          setPurposes(targetProf.purposes || {});
          setDoses(targetProf.doses || {});
          setPrescribers(targetProf.prescribers || {});
          if (targetProf.profile) {
            const safeRestoredProf: PatientProfileInput =
              !isHospitalUnlockedInSession() && isHospitalCareSetting(targetProf.profile.care_setting)
                ? {
                    ...targetProf.profile,
                    care_setting:
                      (targetProf.medications || []).length > 18 ? "outpatient_complex" : "outpatient",
                  }
                : targetProf.profile;
            setProfile(safeRestoredProf);
          }
          if (targetProf.schedule_config) setSchedulePrintConfig(targetProf.schedule_config);
          prevMedsSnapshotRef.current = {
            meds: [...(targetProf.medications || [])],
            doses: { ...(targetProf.doses || {}) },
          };
          const idbCached = await loadProfileOfflineResult(targetProf.id);
          if (idbCached?.result) {
            setResult(idbCached.result);
            setSchedulePrintConfig(
              targetProf.schedule_config ??
                buildDefaultPrintableScheduleConfig(idbCached.result.daily_schedule),
            );
            setSelectedDrugInnEn(idbCached.result.drugs[0]?.drug.inn_en ?? null);
            setAnalyzedAt(idbCached.saved_at_iso.slice(0, 16).replace("T", " "));
            setIsOfflineFallback(isOfflineNow);
            return;
          }
        }

        const rawOffline = window.localStorage.getItem(OFFLINE_RESULT_STORAGE_KEY);
        if (rawOffline && (isOfflineNow || targetProf)) {
          const parsed = JSON.parse(rawOffline) as OfflineCachedAnalysis;
          if (parsed?.result) {
            if (!targetProf) {
              setMedications(parsed.medications || []);
            }
            setResult(parsed.result);
            setSchedulePrintConfig(
              targetProf?.schedule_config ??
                parsed.scheduleConfig ??
                buildDefaultPrintableScheduleConfig(parsed.result.daily_schedule),
            );
            setSelectedDrugInnEn(parsed.result.drugs[0]?.drug.inn_en ?? null);
            setAnalyzedAt(parsed.analyzedAt || "");
            setIsOfflineFallback(isOfflineNow);
          }
        }
      } catch {
        // Ignore cache restore errors
      }
    };
    void hydrate();
  }, [runQuery, handleRequestViewMode, handleSelectHospitalMode, resolveSafeHydratedRegimen]);

  // Auto-align dinner_style default & persist device-local country preference when switching country
  const handleProfileChange = (next: PatientProfileInput) => {
    if (next.country_iso2 !== profile.country_iso2) {
      saveCountryPreference(next.country_iso2);
      setCountrySourceHint("confirmado por ti");
      setShowLocationClarifyBar(false);
      setHasTimezoneCountryMismatch(false);
      setCareContext((prev) => ({
        ...prev,
        dinner_style: next.country_iso2 === "ES" ? "spain" : "latam",
      }));
    }
    setProfile(next);
  };

  const handleConfirmLocationCountry = (iso2: string) => {
    const cleanIso = iso2.toUpperCase();
    saveCountryPreference(cleanIso);
    setCountrySourceHint("confirmado por ti");
    setShowLocationClarifyBar(false);
    setHasTimezoneCountryMismatch(false);
    if (cleanIso !== profile.country_iso2) {
      setProfile((prev) => ({
        ...prev,
        country_iso2: cleanIso,
        biogeographical_group: null,
      }));
      setCareContext((prev) => ({
        ...prev,
        dinner_style: cleanIso === "ES" ? "spain" : "latam",
      }));
    }
  };

  const handleOpenPgxModal = (tab: "upload" | "raw_dna" | "paste" | "guided" = "upload", gene?: string) => {
    setPgxModalTab(tab);
    setPgxModalGene(gene || null);
    setPgxModalOpen(true);
  };

  const handleApplyPgxGenotypes = (merged: PatientProfileInput["known_genotypes"]) => {
    const nextProfile: PatientProfileInput = {
      ...profile,
      known_genotypes: merged,
    };
    setProfile(nextProfile);
    if (result && medications.length > 0) {
      void runQuery(
        medications,
        chronicMedications,
        stages,
        prescriptionSources,
        purposes,
        doses,
        prescribers,
        nextProfile,
        careContext,
        false,
        quickTestDrug,
        schedulePrintConfig,
        activeModule,
      );
    }
  };

  const handleHeaderCountryChange = (iso2: string) => {
    const cleanIso = iso2.toUpperCase();
    handleProfileChange({
      ...profile,
      country_iso2: cleanIso,
      biogeographical_group: null,
    });
  };

  const handleAddMedication = (name: string) => {
    const clean = name.trim();
    if (!clean || medications.length >= maxMedications) return;
    if (medications.some((m) => m.toLowerCase() === clean.toLowerCase())) return;
    setIsCurrentRunPreset(false);
    setMedications((prev) => [...prev, clean]);
    setStages((prev) => ({ ...prev, [clean.toLowerCase()]: "to_start" }));
  };

  const handleRemoveMedication = (name: string) => {
    const key = name.toLowerCase();
    setMedications((prev) => prev.filter((m) => m !== name));
    setChronicMedications((prev) => prev.filter((c) => c.toLowerCase() !== key));
    setStages((prev) => {
      const copy = { ...prev };
      delete copy[key];
      return copy;
    });
    setPrescriptionSources((prev) => {
      const copy = { ...prev };
      delete copy[key];
      return copy;
    });
    setPurposes((prev) => {
      const copy = { ...prev };
      delete copy[key];
      return copy;
    });
    setDoses((prev) => {
      const copy = { ...prev };
      delete copy[key];
      return copy;
    });
    setPrescribers((prev) => {
      const copy = { ...prev };
      delete copy[key];
      return copy;
    });
  };

  const handleSetStage = (name: string, stage: TreatmentStage) => {
    const key = name.toLowerCase();
    setStages((prev) => ({ ...prev, [key]: stage }));
    setChronicMedications((prev) => {
      const exists = prev.some((c) => c.toLowerCase() === key);
      if (stage === "chronic_months" && !exists) return [...prev, name];
      if (stage !== "chronic_months" && exists) return prev.filter((c) => c.toLowerCase() !== key);
      return prev;
    });
  };

  const handleSetPrescriptionSource = (name: string, source: PrescriptionSource) => {
    const key = name.toLowerCase();
    setPrescriptionSources((prev) => ({ ...prev, [key]: source }));
  };

  const handleSetPurpose = (name: string, purposeCode: string | null) => {
    const key = name.toLowerCase();
    setPurposes((prev) => {
      const copy = { ...prev };
      if (!purposeCode) delete copy[key];
      else copy[key] = purposeCode;
      return copy;
    });
  };

  const handleSetDose = (name: string, doseText: string) => {
    const key = name.toLowerCase();
    setDoses((prev) => ({ ...prev, [key]: doseText }));
  };

  const handleSetPrescriber = (name: string, prescriberTag: string) => {
    const key = name.toLowerCase();
    setPrescribers((prev) => ({ ...prev, [key]: prescriberTag }));
  };

  const handleQuickTestDrug = (drugName: string) => {
    const clean = drugName.trim();
    if (!clean) return;
    setQuickTestDrug(clean);
    void runQuery(
      medications,
      chronicMedications,
      stages,
      prescriptionSources,
      purposes,
      doses,
      prescribers,
      profile,
      careContext,
      true,
      clean,
    );
  };

  const handleClearQuickTest = () => {
    setQuickTestDrug(null);
    if (medications.length > 0 && result) {
      void runQuery(
        medications,
        chronicMedications,
        stages,
        prescriptionSources,
        purposes,
        doses,
        prescribers,
        profile,
        careContext,
        false,
        null,
      );
    }
  };

  const handleClearAll = () => {
    try {
      window.sessionStorage.removeItem("pascal_prev_round_ctx_v1");
    } catch {
      // Ignore
    }
    setMedications([]);
    setChronicMedications([]);
    setLocalHospitalLabs({});
    setStages({});
    setPrescriptionSources({});
    setPurposes({});
    setDoses({});
    setPrescribers({});
    setConfirmedFormulations({});
    declaredConditionsRef.current = [];
    setDeclaredConditions([]);
    drugConditionsRef.current = {};
    purposeFreeNotesRef.current = {};
    hospLinkedByOptionRef.current = {};
    setPascalDxBanner(null);
    setActiveProfileId(null);
    setQuickTestDrug(null);
    setLastExploratoryIntegration(null);
    setAgreedPlan(null);
    handleChangePassiveSymptom("", "new_after_med");
  };

  const handleIntegrateExploratoryDrugs = (
    drugsToAdd: string[],
    options: {
      runImmediately: boolean;
      replaceMedication?: string | null;
      batchMutations?: PlanBatchRegimenMutation[];
      sourceLabel?: string;
      appliedBundle?: FullResolutionBundle | null;
      prevAgreedPlanSnapshot?: AgreedActionPlan | null;
      returnModule?: "summary" | "guidelines";
    },
  ) => {
    let batch = options.batchMutations || [];
    const cleanedList = drugsToAdd.map((d) => d.trim()).filter(Boolean);
    if (cleanedList.length === 0 && batch.length === 0) return;

    const snapshot = {
      prevMedications: [...medications],
      prevChronic: [...chronicMedications],
      prevStages: { ...stages },
      prevSources: { ...prescriptionSources },
      prevPurposes: { ...purposes },
      prevDoses: { ...doses },
      prevPrescribers: { ...prescribers },
      prevConfirmedFormulations: { ...confirmedFormulations },
      prevAgreedPlan:
        options.prevAgreedPlanSnapshot !== undefined ? options.prevAgreedPlanSnapshot : agreedPlan,
      returnModule: options.returnModule || (batch.length > 0 ? "summary" : "guidelines"),
    };

    let nextMeds = [...medications];
    let nextChronic = [...chronicMedications];
    const nextStages: Record<string, TreatmentStage> = { ...stages };
    const nextSources: Record<string, PrescriptionSource> = { ...prescriptionSources };
    const nextPurposes: Record<string, string> = { ...purposes };
    const nextDoses: Record<string, string> = { ...doses };
    const nextPrescribers: Record<string, string> = { ...prescribers };
    const nextFormulations: Record<string, "mycophenolate_ec_mps"> = { ...confirmedFormulations };

    const resolveMatchingKeys = (rawName: string): Set<string> => {
      const k = rawName.trim().toLowerCase();
      const keys = new Set<string>([k]);
      if (result) {
        for (const ds of result.drugs) {
          const nEs = ds.drug.inn_es.toLowerCase();
          const nEsBase = ds.drug.inn_es.split(" (")[0].trim().toLowerCase();
          const nEn = ds.drug.inn_en.toLowerCase();
          const nQ = (ds.drug.input_query || "").toLowerCase();
          if (k === nEs || k === nEsBase || k === nEn || k === nQ) {
            if (nQ) keys.add(nQ);
            keys.add(nEs);
            keys.add(nEsBase);
          }
        }
      }
      return keys;
    };

    const actuallyAdded: string[] = [];
    const batchParts: string[] = [];
    let replaceClean: string | null = options.replaceMedication?.trim() || null;
    let effectiveProfileForRun: PatientProfileInput = profile;

    if (batch.length > 0) {
      // Phase 0 (v2.46.0): Atomic FDC component-splitting — if a mutation targets 1 ingredient of an FDC box
      // (e.g. Fenilefrina inside Dolex Gripa), split the FDC into monocomponents so surviving siblings (Paracetamol) stay intact!
      const fdcSplit = expandFdcMedicationsForBatch({
        medications: nextMeds,
        batchMutations: batch,
        dataDrugs: result?.drugs || [],
      });
      nextMeds = fdcSplit.medications;
      batch = fdcSplit.batchMutations;
      for (const [fdcLow, monoNames] of Object.entries(fdcSplit.splitFromFdcMap)) {
        const wasChronic = nextChronic.some((c) => c.toLowerCase() === fdcLow);
        const fdcStage = nextStages[fdcLow];
        const fdcSource = nextSources[fdcLow];
        const fdcPurpose = nextPurposes[fdcLow];
        const fdcPrescriber = nextPrescribers[fdcLow];
        nextChronic = nextChronic.filter((c) => c.toLowerCase() !== fdcLow);
        delete nextStages[fdcLow];
        delete nextSources[fdcLow];
        delete nextPurposes[fdcLow];
        delete nextDoses[fdcLow];
        delete nextPrescribers[fdcLow];
        for (const mono of monoNames) {
          const mk = mono.toLowerCase();
          if (fdcStage && !nextStages[mk]) nextStages[mk] = fdcStage;
          if (fdcSource && !nextSources[mk]) nextSources[mk] = fdcSource;
          if (fdcPurpose && !nextPurposes[mk]) nextPurposes[mk] = fdcPurpose;
          if (fdcPrescriber && !nextPrescribers[mk]) nextPrescribers[mk] = fdcPrescriber;
          if (wasChronic && !nextChronic.some((c) => c.toLowerCase() === mk)) nextChronic.push(mono);
        }
      }

      // Phase 1: Process ALL swap removals first, capturing inherited purpose & prescriber metadata
      const inheritedMeta = new Map<string, { purpose?: string; prescriber?: string; isChronic?: boolean }>();
      const swapAdds: string[] = [];
      for (const mut of batch) {
        if (mut.kind !== "swap") continue;
        const removeKeys = resolveMatchingKeys(mut.replaceDrugName);
        let foundPurpose: string | undefined;
        let foundPrescriber: string | undefined;
        let foundChronic = false;
        for (const rk of removeKeys) {
          if (!foundPurpose && nextPurposes[rk]) foundPurpose = nextPurposes[rk];
          if (!foundPrescriber && nextPrescribers[rk]) foundPrescriber = nextPrescribers[rk];
          if (nextChronic.some((c) => c.toLowerCase() === rk)) foundChronic = true;
        }
        nextMeds = nextMeds.filter((m) => !removeKeys.has(m.toLowerCase()));
        nextChronic = nextChronic.filter((m) => !removeKeys.has(m.toLowerCase()));
        for (const rk of removeKeys) {
          delete nextStages[rk];
          delete nextSources[rk];
          delete nextPurposes[rk];
          delete nextDoses[rk];
          delete nextPrescribers[rk];
        }
        const addClean = mut.addDrugName.trim();
        if (addClean) {
          swapAdds.push(addClean);
          inheritedMeta.set(addClean.toLowerCase(), {
            purpose: foundPurpose,
            prescriber: foundPrescriber,
            isChronic: foundChronic,
          });
          batchParts.push(`${mut.replaceDrugName} → ${addClean}`);
        }
      }

      // Phase 1B: Process explicit MBE deprescribing removals (e.g. AGA/ACG redundant PPI) cleanly (1-click Undo restores!)
      for (const mut of batch) {
        if (mut.kind !== "deprescribe") continue;
        const depKeys = resolveMatchingKeys(mut.drugName);
        const beforeLen = nextMeds.length;
        nextMeds = nextMeds.filter((m) => !depKeys.has(m.toLowerCase()));
        nextChronic = nextChronic.filter((m) => !depKeys.has(m.toLowerCase()));
        for (const dk of depKeys) {
          delete nextStages[dk];
          delete nextSources[dk];
          delete nextPurposes[dk];
          delete nextDoses[dk];
          delete nextPrescribers[dk];
          delete nextFormulations[dk];
        }
        if (nextMeds.length < beforeLen) {
          batchParts.push(`Retirar ${mut.drugName}`);
        }
      }

      // Phase 2: Process ALL temporary pauses (mark as `paused_md` without erasing drug history!)
      for (const mut of batch) {
        if (mut.kind !== "pause") continue;
        const pauseKeys = resolveMatchingKeys(mut.drugName);
        let matchedAny = false;
        for (const m of nextMeds) {
          const mk = m.toLowerCase();
          if (pauseKeys.has(mk)) {
            nextStages[mk] = "paused_md";
            matchedAny = true;
          }
        }
        if (matchedAny) {
          batchParts.push(
            `Pausa ${mut.drugName}${mut.resumeDays ? ` (${mut.resumeDays} d)` : ""}`,
          );
        }
      }

      // Phase 2B: Process persistent formulation confirmations (e.g. Myfortic® / EC-MPS -> closes the loop on re-analyze!)
      for (const mut of batch) {
        if (mut.kind !== "confirm_formulation") continue;
        const formKeys = resolveMatchingKeys(mut.drugName);
        let matchedForm = false;
        for (const m of nextMeds) {
          const mk = m.toLowerCase();
          if (formKeys.has(mk)) {
            nextFormulations[mk] = mut.formulation;
            matchedForm = true;
          }
        }
        if (matchedForm) {
          batchParts.push(`Formulación EC-MPS (${mut.drugName})`);
        }
      }

      // Phase 3: Deduplicated swap replacements + prophylaxis/enabler additions (ZERO silent cap drops or false banners!)
      const existing = new Set(nextMeds.map((m) => m.toLowerCase()));
      const allAdds = [
        ...swapAdds,
        ...batch.filter((m): m is Extract<PlanBatchRegimenMutation, { kind: "add" }> => m.kind === "add").map((m) => m.addDrugName.trim()),
      ].filter(Boolean);

      const projectedAddsNeeded = allAdds.filter((dn) => !existing.has(dn.toLowerCase())).length;
      let effectiveCap = maxMedications;
      if (
        !isHospitalMode &&
        effectiveCap < 28 &&
        nextMeds.length + projectedAddsNeeded > effectiveCap &&
        nextMeds.length + projectedAddsNeeded <= 28
      ) {
        effectiveCap = 28;
        effectiveProfileForRun = { ...profile, care_setting: "outpatient_complex" };
        setProfile(effectiveProfileForRun);
      }

      const addedLowerSet = new Set<string>();
      const skippedCapAdds: string[] = [];
      for (const drugName of allAdds) {
        const key = drugName.toLowerCase();
        if (existing.has(key)) continue;
        if (nextMeds.length >= effectiveCap) {
          skippedCapAdds.push(drugName);
          continue;
        }
        existing.add(key);
        addedLowerSet.add(key);
        nextMeds.push(drugName);
        nextStages[key] = "to_start";
        nextSources[key] = "prescribed_md";
        const meta = inheritedMeta.get(key);
        if (meta?.purpose) nextPurposes[key] = meta.purpose;
        if (meta?.prescriber) nextPrescribers[key] = meta.prescriber;
        if (meta?.isChronic && !nextChronic.some((c) => c.toLowerCase() === key)) {
          nextChronic.push(drugName);
        }
        actuallyAdded.push(drugName);
      }
      for (const mut of batch) {
        if (mut.kind === "add" && mut.addDrugName.trim()) {
          const cleanAdd = mut.addDrugName.trim();
          if (addedLowerSet.has(cleanAdd.toLowerCase())) {
            batchParts.push(`+${cleanAdd}`);
          }
        }
      }
      if (skippedCapAdds.length > 0) {
        setCapTruncationNotice(
          `No se pudieron añadir ${skippedCapAdds.join(", ")} porque la lista alcanzó el tope actual (${effectiveCap} fármacos). Activa el entorno Hospitalario (≤40) o retira fármacos no indispensables antes de re-analizar.`,
        );
      } else {
        setCapTruncationNotice(null);
      }
      replaceClean = null;
    } else {
      const replaceKey = replaceClean ? replaceClean.toLowerCase() : null;
      let inheritedPurpose: string | undefined;
      let inheritedPrescriber: string | undefined;

      if (replaceKey) {
        const resolvedQueriesToRemove = resolveMatchingKeys(replaceKey);
        for (const rk of resolvedQueriesToRemove) {
          if (!inheritedPurpose && nextPurposes[rk]) inheritedPurpose = nextPurposes[rk];
          if (!inheritedPrescriber && nextPrescribers[rk]) inheritedPrescriber = nextPrescribers[rk];
        }
        nextMeds = nextMeds.filter((m) => !resolvedQueriesToRemove.has(m.toLowerCase()));
        nextChronic = nextChronic.filter((m) => !resolvedQueriesToRemove.has(m.toLowerCase()));
        for (const rk of resolvedQueriesToRemove) {
          delete nextStages[rk];
          delete nextSources[rk];
          delete nextPurposes[rk];
          delete nextDoses[rk];
          delete nextPrescribers[rk];
        }
      }

      const existing = new Set(nextMeds.map((m) => m.toLowerCase()));
      for (const drugName of cleanedList) {
        if (nextMeds.length >= maxMedications) break;
        const key = drugName.toLowerCase();
        if (!existing.has(key)) {
          existing.add(key);
          nextMeds.push(drugName);
          nextStages[key] = "to_start";
          nextSources[key] = "prescribed_md";
          if (inheritedPurpose && !nextPurposes[key]) nextPurposes[key] = inheritedPurpose;
          if (inheritedPrescriber && !nextPrescribers[key]) nextPrescribers[key] = inheritedPrescriber;
          actuallyAdded.push(drugName);
        }
      }
    }

    if (actuallyAdded.length === 0 && !replaceClean && batchParts.length === 0) return;

    setQuickTestDrug(null);
    setSeoLandingNotice(null);
    setMedications(nextMeds);
    setChronicMedications(nextChronic);
    setStages(nextStages);
    setPrescriptionSources(nextSources);
    setPurposes(nextPurposes);
    setDoses(nextDoses);
    setPrescribers(nextPrescribers);
    setConfirmedFormulations(nextFormulations);
    setAppliedPlanOnlyBundle(null);
    setLastExploratoryIntegration({
      added: actuallyAdded.length > 0 ? actuallyAdded : cleanedList,
      replaced: replaceClean,
      batchSummary: batchParts.length > 0 ? batchParts.join(" · ") : null,
      ranImmediately: options.runImmediately,
      sourceLabel: options.sourceLabel || "Modo Explorativo",
      appliedBundle: options.appliedBundle ?? null,
      ...snapshot,
    });

    if (options.runImmediately) {
      void runQuery(
        nextMeds,
        nextChronic,
        nextStages,
        nextSources,
        nextPurposes,
        nextDoses,
        nextPrescribers,
        effectiveProfileForRun,
        careContext,
        true,
        null,
        null,
        "summary",
        nextFormulations,
      );
    } else if (typeof window !== "undefined") {
      window.setTimeout(() => {
        const el = document.getElementById("pascal-meds-search-anchor");
        el?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 60);
    }
  };

  const handleUndoExploratoryIntegration = () => {
    if (!lastExploratoryIntegration) return;
    const snap = lastExploratoryIntegration;
    setMedications(snap.prevMedications);
    setChronicMedications(snap.prevChronic);
    setStages(snap.prevStages);
    setPrescriptionSources(snap.prevSources);
    setPurposes(snap.prevPurposes);
    setDoses(snap.prevDoses);
    setPrescribers(snap.prevPrescribers);
    const restoredFormulations = snap.prevConfirmedFormulations || {};
    setConfirmedFormulations(restoredFormulations);
    if (snap.prevAgreedPlan !== undefined) {
      setAgreedPlan(snap.prevAgreedPlan);
    }
    setLastExploratoryIntegration(null);
    if (snap.ranImmediately && snap.prevMedications.length > 0) {
      void runQuery(
        snap.prevMedications,
        snap.prevChronic,
        snap.prevStages,
        snap.prevSources,
        snap.prevPurposes,
        snap.prevDoses,
        snap.prevPrescribers,
        profile,
        careContext,
        false,
        null,
        null,
        snap.returnModule || "guidelines",
        restoredFormulations,
      );
    }
  };

  const handleBulkAddMedications = (items: Array<{ name: string; dose: string }>) => {
    if (items.length === 0) return;
    setIsCurrentRunPreset(false);
    const nextMeds = [...medications];
    const nextDoses = { ...doses };
    const nextStages = { ...stages };
    const existing = new Set(nextMeds.map((m) => m.toLowerCase()));
    for (const it of items) {
      if (nextMeds.length >= maxMedications) break;
      const key = it.name.toLowerCase();
      if (!existing.has(key)) {
        existing.add(key);
        nextMeds.push(it.name);
        if (!nextStages[key]) nextStages[key] = "to_start";
      }
      if (it.dose.trim()) {
        nextDoses[key] = it.dose.trim();
      }
    }
    setMedications(nextMeds);
    setDoses(nextDoses);
    setStages(nextStages);
  };

  const handleSaveCustomProtocol = (name: string) => {
    const nextProto: CustomClinicalProtocol = {
      id: `proto-custom-${Date.now()}`,
      name,
      medications: [...medications],
      chronic_medications: [...chronicMedications],
      doses: { ...doses },
      purposes: { ...purposes },
      age_band: profile.age_band,
      created_at_iso: new Date().toISOString().slice(0, 10),
    };
    const nextList = [nextProto, ...customProtocols.filter((p) => p.name.toLowerCase() !== name.toLowerCase())];
    setCustomProtocols(nextList);
    saveCustomProtocols(nextList);
  };

  const handleLoadCustomProtocol = (proto: CustomClinicalProtocol) => {
    const nextStages: Record<string, TreatmentStage> = {};
    const chrSet = new Set((proto.chronic_medications || []).map((c) => c.toLowerCase()));
    for (const m of proto.medications) {
      nextStages[m.toLowerCase()] = chrSet.has(m.toLowerCase()) ? "chronic_months" : "to_start";
    }
    const nextProfile: PatientProfileInput = proto.age_band
      ? { ...profile, age_band: proto.age_band }
      : profile;
    setMedications(proto.medications);
    setChronicMedications(proto.chronic_medications || []);
    setStages(nextStages);
    setDoses(proto.doses || {});
    setPurposes(proto.purposes || {});
    setPrescribers({});
    setPrescriptionSources({});
    setQuickTestDrug(null);
    setAgreedPlan(null);
    setProfile(nextProfile);
    void runQuery(
      proto.medications,
      proto.chronic_medications || [],
      nextStages,
      {},
      proto.purposes || {},
      proto.doses || {},
      {},
      nextProfile,
      careContext,
      true,
      null,
    );
  };

  const handleDeleteCustomProtocol = (id: string) => {
    const nextList = customProtocols.filter((p) => p.id !== id);
    setCustomProtocols(nextList);
    saveCustomProtocols(nextList);
  };

  const persistProfiles = (nextList: LocalFamilyProfile[]) => {
    const sanitized = stripExploratoryGenotypesFromFamilyProfiles(nextList);
    setSavedProfiles(sanitized);
    try {
      window.localStorage.setItem(PROFILES_STORAGE_KEY, JSON.stringify(sanitized));
    } catch {
      // Ignore storage quota errors
    }
    void idbSet(IDB_PROFILES_KEY, sanitized);
  };

  /** 2-second Bidirectional QR Handoff: open any scanned `#case=` or `#pascal_dx_orders=` link directly inside the app! */
  const handleImportPascalCaseUrl = async (rawCaseUrl: string) => {
    const hashIdx = rawCaseUrl.indexOf("#");
    const hashPart = hashIdx >= 0 ? rawCaseUrl.slice(hashIdx) : rawCaseUrl;
    if (hashPart.includes("pascal_dx_orders=")) {
      const dxDecoded = decodePascalDxOrdersHash(hashPart, profile.country_iso2 || "CL");
      if (dxDecoded) {
        const dxNeedsHospital = isHospitalCareSetting(dxDecoded.profile.care_setting);
        const allowHosp = dxNeedsHospital && isHospitalUnlockedInSession();
        const { safeProfile: safeProf, safeMeds, safeChronic, truncationNotice } =
          resolveSafeHydratedRegimen(
            dxDecoded.profile,
            dxDecoded.medications,
            dxDecoded.chronicMedications,
            allowHosp,
          );
        setCapTruncationNotice(truncationNotice);
        handleRequestViewMode("professional", {
          preserveCareSetting: allowHosp || safeProf.care_setting === "outpatient_complex",
        });
        setPascalDxBanner(dxDecoded.banner);
        declaredConditionsRef.current = dxDecoded.declaredConditions;
        drugConditionsRef.current = dxDecoded.drugConditions;
        purposeFreeNotesRef.current = dxDecoded.purposeFreeNotes;
        setDeclaredConditions(dxDecoded.declaredConditions);
        setExternalConditionLines(dxDecoded.externalConditionLines || []);
        setMedications(safeMeds);
        setChronicMedications(safeChronic);
        setStages(dxDecoded.stages);
        setPrescriptionSources(dxDecoded.prescriptionSources);
        setPurposes(dxDecoded.purposes);
        setDoses(dxDecoded.doses);
        setPrescribers(dxDecoded.prescribers);
        setProfile(safeProf);
        setCareContext(dxDecoded.careContext);
        setAgreedPlan(null);
        if (safeMeds.length > 0) {
          void runQuery(
            safeMeds,
            safeChronic,
            dxDecoded.stages,
            dxDecoded.prescriptionSources,
            dxDecoded.purposes,
            dxDecoded.doses,
            dxDecoded.prescribers,
            safeProf,
            dxDecoded.careContext,
            true,
            null,
            null,
            "summary",
          );
        }
        return;
      }
    }
    const decoded = await decodeCaseHash(hashPart);
    if (decoded?.needsPin) {
      setPendingEncryptedHash(hashPart);
      return;
    }
    if (!decoded) return;
    const allowImportedHospital =
      isHospitalUnlockedInSession() && isHospitalCareSetting(decoded.state.profile.care_setting);
    const {
      safeProfile: safeDecodedProfile,
      safeMeds: safeDecodedMeds,
      safeChronic: safeDecodedChronic,
      truncationNotice: importTrunc,
    } = resolveSafeHydratedRegimen(
      decoded.state.profile,
      decoded.state.medications,
      decoded.state.chronicMedications,
      allowImportedHospital,
    );
    setCapTruncationNotice(importTrunc);
    if (decoded.role) {
      handleRequestViewMode(decoded.role, {
        preserveCareSetting:
          allowImportedHospital || safeDecodedProfile.care_setting === "outpatient_complex",
      });
    }
    const decStages = decoded.state.stages || {};
    const decSources = decoded.state.prescriptionSources || {};
    const decPrescribers = decoded.state.prescribers || {};
    const targetMod =
      decoded.targetTab === "pillbox"
        ? "schedule"
        : decoded.targetTab === "symptoms"
          ? "symptoms"
          : "summary";
    setMedications(safeDecodedMeds);
    setChronicMedications(safeDecodedChronic);
    setStages(decStages);
    setPrescriptionSources(decSources);
    setPurposes(decoded.state.purposes);
    setDoses(decoded.state.doses);
    setPrescribers(decPrescribers);
    setProfile(safeDecodedProfile);
    setCareContext(decoded.state.careContext);
    setAgreedPlan(decoded.state.agreedPlan);
    void runQuery(
      safeDecodedMeds,
      safeDecodedChronic,
      decStages,
      decSources,
      decoded.state.purposes,
      decoded.state.doses,
      decPrescribers,
      safeDecodedProfile,
      decoded.state.careContext,
      true,
      null,
      decoded.state.scheduleConfig ?? null,
      targetMod,
    );
  };

  const handleSaveProfile = (label: string) => {
    const existing = savedProfiles.find((p) => p.label.toLowerCase() === label.toLowerCase());
    const id = existing ? existing.id : `prof-${Date.now()}`;
    const nextItem: LocalFamilyProfile = {
      id,
      label,
      medications,
      chronic_medications: chronicMedications,
      stages,
      prescription_sources: prescriptionSources,
      purposes,
      doses,
      prescribers,
      profile,
      dinner_style: careContext.dinner_style,
      schedule_config: schedulePrintConfig,
      updated_at: new Date().toISOString(),
    };
    const nextList = [nextItem, ...savedProfiles.filter((p) => p.id !== id)].slice(0, 5);
    persistProfiles(nextList);
    migrateDailyTakenDoses(activeProfileId || "default", id);
    setActiveProfileId(id);
    try {
      window.localStorage.setItem(ACTIVE_PROFILE_STORAGE_KEY, id);
    } catch {
      /* ignore */
    }
    if (result) {
      void saveProfileOfflineResult(id, result);
    }
  };

  /** Auto-save every Pillbox edit (hours, cadences, food, stock) into active profile & offline snapshot (zero lost edits!). */
  const handleChangeScheduleConfig = useCallback(
    (nextCfg: PrintableScheduleConfig) => {
      setSchedulePrintConfig(nextCfg);
      const curProfId = activeProfileIdRef.current;
      if (curProfId) {
        setSavedProfiles((prev) => {
          const updated = prev.map((p) =>
            p.id === curProfId
              ? { ...p, schedule_config: nextCfg, updated_at: new Date().toISOString() }
              : p,
          );
          try {
            window.localStorage.setItem(PROFILES_STORAGE_KEY, JSON.stringify(updated));
          } catch {
            /* ignore */
          }
          void idbSet(IDB_PROFILES_KEY, updated);
          return updated;
        });
      }
      try {
        const raw = window.localStorage.getItem(OFFLINE_RESULT_STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw) as OfflineCachedAnalysis;
          parsed.scheduleConfig = nextCfg;
          window.localStorage.setItem(OFFLINE_RESULT_STORAGE_KEY, JSON.stringify(parsed));
        }
      } catch {
        /* ignore */
      }
    },
    [],
  );

  const handleRefillDrugStock = useCallback(
    (drugInnEn: string, addDays: number) => {
      if (!result?.daily_schedule) return;
      const base = schedulePrintConfigRef.current || buildDefaultPrintableScheduleConfig(result.daily_schedule);
      const curRow = base.rowOverrides[drugInnEn];
      if (!curRow) return;
      const liveNow = computeLiveStockDaysLeft(curRow.stock_days_left, curRow.stock_updated_at_iso) ?? 0;
      const nextCfg: PrintableScheduleConfig = {
        ...base,
        rowOverrides: {
          ...base.rowOverrides,
          [drugInnEn]: {
            ...curRow,
            stock_days_left: Math.min(365, liveNow + addDays),
            stock_updated_at_iso: getTodayLocalYmd(),
          },
        },
      };
      handleChangeScheduleConfig(nextCfg);
    },
    [result, handleChangeScheduleConfig],
  );

  const handleLoadProfile = (profileId: string) => {
    const found = savedProfiles.find((p) => p.id === profileId);
    if (!found) return;
    setActiveProfileId(found.id);
    try {
      window.localStorage.setItem(ACTIVE_PROFILE_STORAGE_KEY, found.id);
    } catch {
      /* ignore */
    }
    setMedications(found.medications);
    setChronicMedications(found.chronic_medications);
    const loadedStages: Record<string, TreatmentStage> = { ...(found.stages || {}) };
    const chrSet = new Set(found.chronic_medications.map((c) => c.toLowerCase()));
    for (const m of found.medications) {
      const k = m.toLowerCase();
      if (!loadedStages[k]) loadedStages[k] = chrSet.has(k) ? "chronic_months" : "to_start";
    }
    const loadedSources = found.prescription_sources || {};
    const loadedPurposes = found.purposes || {};
    const loadedDoses = found.doses || {};
    const loadedPrescribers = found.prescribers || {};
    const cleanCare: CareContextInput = {
      observed_symptoms: [],
      adherence_barriers: [],
      dinner_style: found.dinner_style || "latam",
    };

    // Strict isolation between family profiles: clear transient symptoms, agreed plan & quick tests!
    setStages(loadedStages);
    setPrescriptionSources(loadedSources);
    setPurposes(loadedPurposes);
    setDoses(loadedDoses);
    setPrescribers(loadedPrescribers);
    setQuickTestDrug(null);
    setAgreedPlan(null);
    handleChangePassiveSymptom("", "new_after_med");
    const allowSavedHospital =
      isHospitalUnlockedInSession() && isHospitalCareSetting(found.profile.care_setting);
    const {
      safeProfile: safeLoadedProfile,
      safeMeds: safeLoadedMeds,
      safeChronic: safeLoadedChronic,
      truncationNotice: loadTrunc,
    } = resolveSafeHydratedRegimen(
      found.profile,
      found.medications,
      found.chronic_medications,
      allowSavedHospital,
    );
    setCapTruncationNotice(loadTrunc);
    setMedications(safeLoadedMeds);
    setChronicMedications(safeLoadedChronic);
    setProfile(safeLoadedProfile);
    setCareContext(cleanCare);
    setSeoLandingNotice(null);

    try {
      const rawScopedJournal = window.localStorage.getItem(`pascal_symptom_journal_v1_${found.id}`);
      if (rawScopedJournal) {
        const parsedJ = JSON.parse(rawScopedJournal) as SymptomJournalEntry[];
        setJournalEntries(Array.isArray(parsedJ) ? parsedJ.slice(0, 14) : []);
      } else {
        setJournalEntries([]);
      }
    } catch {
      setJournalEntries([]);
    }

    if (safeLoadedMeds.length > 0) {
      void runQuery(
        safeLoadedMeds,
        safeLoadedChronic,
        loadedStages,
        loadedSources,
        loadedPurposes,
        loadedDoses,
        loadedPrescribers,
        safeLoadedProfile,
        cleanCare,
        true,
        null,
        found.schedule_config ?? null,
      );
    }
  };

  const handleDeleteProfile = (profileId: string) => {
    const nextList = savedProfiles.filter((p) => p.id !== profileId);
    persistProfiles(nextList);
    try {
      window.localStorage.removeItem(`pascal_symptom_journal_v1_${profileId}`);
    } catch {
      // Ignore storage errors
    }
    deleteProfileAlarmStorage(profileId);
    if (activeProfileId === profileId) setActiveProfileId(null);
  };

  const handlePurgeLocalData = () => {
    clearHospitalAccessKeyInSession();
    try {
      window.localStorage.removeItem(PROFILES_STORAGE_KEY);
      window.localStorage.removeItem(LEGACY_CABINET_KEY);
      window.localStorage.removeItem(ACTIVE_PROFILE_STORAGE_KEY);
      window.localStorage.removeItem("pascal_symptom_journal_v1");
      window.localStorage.removeItem(OFFLINE_RESULT_STORAGE_KEY);
      window.localStorage.removeItem("pascal_daily_taken_v1");
      window.localStorage.removeItem("pascal_pro_attested_v1");
      window.localStorage.removeItem("pascal_pro_role_v1");
      window.localStorage.removeItem("pascal_regimen_changelog_v1");
      window.sessionStorage.removeItem("pascal_pro_attested_v1");
      window.sessionStorage.removeItem("pascal_pro_role_v1");
      window.sessionStorage.removeItem("pascal_prev_round_ctx_v1");
      window.localStorage.removeItem(VIEW_MODE_STORAGE_KEY);
      window.localStorage.removeItem(LARGE_TEXT_STORAGE_KEY);
      document.documentElement.classList.remove("pascal-large-text");
      for (const prof of savedProfiles) {
        window.localStorage.removeItem(`pascal_symptom_journal_v1_${prof.id}`);
      }
      clearCountryPreference();
      if ("caches" in window) {
        void window.caches.keys().then((keys) => Promise.all(keys.map((k) => window.caches.delete(k))));
      }
    } catch {
      // Ignore storage errors
    }
    purgeAllAlarmStorage();
    void idbClearAll();
    setHospitalUnlocked(false);
    setLocalHospitalLabs({});
    setConfirmedFormulations({});
    declaredConditionsRef.current = [];
    setDeclaredConditions([]);
    drugConditionsRef.current = {};
    purposeFreeNotesRef.current = {};
    hospLinkedByOptionRef.current = {};
    setPascalDxBanner(null);
    setSavedProfiles([]);
    setActiveProfileId(null);
    setJournalEntries([]);
    setAlarmPrefs({ ...DEFAULT_MEDICATION_ALARM_PREFS, enabledByDrug: {} });
    setRingingAlarm(null);
    setIsOfflineFallback(false);
    setLargeText(false);
  };

  const handleApplyPreset = (preset: PresetRegimen) => {
    // Preserve the user's confirmed/detected country instead of silently hijacking it (e.g. to Colombia/Spain)!
    const keptCountry = profile.country_iso2 || preset.suggested_country_iso2;
    const nextProfile: PatientProfileInput = {
      ...profile,
      age_band: preset.suggested_age_band,
      country_iso2: keptCountry,
      biogeographical_group: null,
    };
    const nextPurposes: Record<string, string> = {};
    if (preset.default_purposes) {
      for (const [k, v] of Object.entries(preset.default_purposes)) {
        nextPurposes[k.toLowerCase()] = v;
      }
    }
    const nextSources: Record<string, PrescriptionSource> = {};
    if (preset.default_sources) {
      for (const [k, v] of Object.entries(preset.default_sources)) {
        nextSources[k.toLowerCase()] = v;
      }
    }
    const chrSet = new Set((preset.chronic_medications || []).map((c) => c.toLowerCase()));
    const nextStages: Record<string, TreatmentStage> = {};
    for (const m of preset.medications) {
      nextStages[m.toLowerCase()] = chrSet.has(m.toLowerCase()) ? "chronic_months" : "to_start";
    }
    const nextCare: CareContextInput = {
      ...careContext,
      dinner_style: keptCountry === "ES" ? "spain" : "latam",
    };
    setMedications(preset.medications);
    setChronicMedications(preset.chronic_medications || []);
    setStages(nextStages);
    setPrescriptionSources(nextSources);
    setPurposes(nextPurposes);
    setDoses({});
    setPrescribers({});
    setQuickTestDrug(null);
    setProfile(nextProfile);
    setCareContext(nextCare);
    setAgreedPlan(null);
    setIsCurrentRunPreset(true);
    void runQuery(
      preset.medications,
      preset.chronic_medications || [],
      nextStages,
      nextSources,
      nextPurposes,
      {},
      {},
      nextProfile,
      nextCare,
      true,
      null,
    );
  };

  const handleApplyQuickScenario = (scenario: QuickEverydayScenario) => {
    // Preserve the user's chosen/detected country instead of silently hijacking it!
    const keptCountry = profile.country_iso2 || scenario.country_iso2;
    const nextProfile: PatientProfileInput = {
      ...DEFAULT_PROFILE,
      age_band: scenario.age_band,
      pediatric_sub_band: scenario.pediatric_sub_band ?? null,
      weight_kg: scenario.weight_kg ?? null,
      country_iso2: keptCountry,
      exposures: scenario.exposures ?? [],
    };
    const nextStages: Record<string, TreatmentStage> = {};
    const chrSet = new Set((scenario.chronic_medications || []).map((c) => c.toLowerCase()));
    for (const m of scenario.medications) {
      const k = m.toLowerCase();
      nextStages[k] = scenario.stages?.[k] || (chrSet.has(k) ? "chronic_months" : "to_start");
    }
    const nextSources: Record<string, PrescriptionSource> = {};
    if (scenario.sources) {
      for (const [k, v] of Object.entries(scenario.sources)) {
        nextSources[k.toLowerCase()] = v;
      }
    }
    const nextCare: CareContextInput = {
      ...DEFAULT_CARE_CONTEXT,
      dinner_style: keptCountry === "ES" ? "spain" : "latam",
    };
    setMedications(scenario.medications);
    setChronicMedications(scenario.chronic_medications || []);
    setIsCurrentRunPreset(true);
    setStages(nextStages);
    setPrescriptionSources(nextSources);
    setPurposes({});
    setDoses({});
    setPrescribers({});
    setQuickTestDrug(null);
    setProfile(nextProfile);
    setCareContext(nextCare);
    setAgreedPlan(null);
    setIsCurrentRunPreset(true);
    void runQuery(
      scenario.medications,
      scenario.chronic_medications || [],
      nextStages,
      nextSources,
      {},
      {},
      {},
      nextProfile,
      nextCare,
      true,
      null,
    );
  };

  const handleUnlockEncryptedHash = async () => {
    if (!pendingEncryptedHash || !unlockPinInput.trim()) return;
    setUnlockPinError(false);
    setUnlockCryptoError(false);
    const decoded = await decodeCaseHash(pendingEncryptedHash, unlockPinInput.trim());
    if (decoded?.cryptoUnavailable) {
      setUnlockCryptoError(true);
      return;
    }
    if (!decoded || decoded.pinError || decoded.needsPin) {
      setUnlockPinError(true);
      return;
    }
    setPendingEncryptedHash(null);
    setUnlockPinInput("");
    const allowImportedHospital =
      isHospitalUnlockedInSession() && isHospitalCareSetting(decoded.state.profile.care_setting);
    const {
      safeProfile: safeDecodedProfile,
      safeMeds: safeDecodedMeds,
      safeChronic: safeDecodedChronic,
      truncationNotice: importTrunc,
    } = resolveSafeHydratedRegimen(
      decoded.state.profile,
      decoded.state.medications,
      decoded.state.chronicMedications,
      allowImportedHospital,
    );
    setCapTruncationNotice(importTrunc);
    if (decoded.role) {
      handleRequestViewMode(decoded.role, {
        preserveCareSetting:
          allowImportedHospital || safeDecodedProfile.care_setting === "outpatient_complex",
      });
    }
    const decStages = decoded.state.stages || {};
    const decSources = decoded.state.prescriptionSources || {};
    const decPrescribers = decoded.state.prescribers || {};
    const targetMod =
      decoded.targetTab === "pillbox"
        ? "schedule"
        : decoded.targetTab === "symptoms"
          ? "symptoms"
          : "summary";
    setMedications(safeDecodedMeds);
    setChronicMedications(safeDecodedChronic);
    setStages(decStages);
    setPrescriptionSources(decSources);
    setPurposes(decoded.state.purposes);
    setDoses(decoded.state.doses);
    setPrescribers(decPrescribers);
    setProfile(safeDecodedProfile);
    setCareContext(decoded.state.careContext);
    setAgreedPlan(decoded.state.agreedPlan);
    void runQuery(
      safeDecodedMeds,
      safeDecodedChronic,
      decStages,
      decSources,
      decoded.state.purposes,
      decoded.state.doses,
      decPrescribers,
      safeDecodedProfile,
      decoded.state.careContext,
      true,
      null,
      decoded.state.scheduleConfig ?? null,
      targetMod,
    );
  };

  const handlePrintTemplate = async (template: PrintTemplateMode) => {
    if (isStale || !result || printAuditing) return;
    if ((template === "agreed_plan" || template === "fridge_pillbox") && hasUnackedCriticalPosology) return;

    setPrintAuditing(true);
    try {
      const extraction = extractFinalRegimenForPrintAudit(result, agreedPlan);
      let freshAnalysis: AnalyzeResponse = result;
      let auditSource: "live_final_reanalysis" | "local_snapshot_fallback" = "live_final_reanalysis";

      if (extraction.activeEntries.length > 0) {
        try {
          const req = buildPrePrintAnalyzeRequest(
            extraction,
            result.profile_echo,
            careContext,
            result.lang || locale,
            declaredConditionsRef.current.length > 0
              ? declaredConditionsRef.current
              : result.declared_conditions_echo,
          );
          freshAnalysis = await analyzeMedications(req);
        } catch {
          freshAnalysis = result;
          auditSource = "local_snapshot_fallback";
        }
      }

      const verifiedAtEs = new Date().toLocaleString("es-ES", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });

      const audit = buildPrintSafetyAudit({
        freshAnalysis,
        extraction,
        agreedPlan,
        extraPosologyRefs,
        templateMode: template,
        auditSource,
        verifiedAtEs,
      });

      setPrintTemplate(template);
      setPrintSafetyAudit(audit);

      if (audit.status === "passed_clean") {
        setTimeout(() => {
          window.print();
        }, 120);
      } else {
        setPendingPrintModal({ template, audit });
      }
    } finally {
      setPrintAuditing(false);
    }
  };

  const handleConfirmPendingPrint = (clinicianAckNoteEs: string) => {
    if (!pendingPrintModal) return;
    const finalAudit: PrintSafetyAudit = {
      ...pendingPrintModal.audit,
      clinician_ack_note_es: clinicianAckNoteEs || undefined,
    };
    setPrintTemplate(pendingPrintModal.template);
    setPrintSafetyAudit(finalAudit);
    setPendingPrintModal(null);
    setTimeout(() => {
      window.print();
    }, 120);
  };

  const hasAgreedPlan = hasAgreedPlanContent(agreedPlan);

  const heroTitle =
    viewMode === "caregiver"
      ? t.hero.titleCaregiver
      : viewMode === "professional"
        ? isHospitalMode
          ? t.hero.titleHospital
          : t.hero.titlePro
        : t.hero.titlePatient;

  const heroSubtitle =
    viewMode === "caregiver"
      ? t.hero.subtitleCaregiver
      : viewMode === "professional"
        ? isHospitalMode
          ? t.hero.subtitleHospital
          : t.hero.subtitlePro
        : t.hero.subtitlePatient;

  const handleAddHospitalMonitoringCueToPlan = useCallback((cueText: string) => {
    const clean = cueText.trim();
    if (!clean) return;
    setAgreedPlan((prev) => {
      const base: AgreedActionPlan = prev ?? {
        decisions: [],
        posologies: [],
        follow_up_labs: [],
        clinician_note_es: "",
        created_date_iso: new Date().toISOString().slice(0, 10),
      };
      if (base.follow_up_labs.some((l) => l.trim().toLowerCase() === clean.toLowerCase())) {
        return base;
      }
      return {
        ...base,
        follow_up_labs: [...base.follow_up_labs, clean],
        created_date_iso: new Date().toISOString().slice(0, 10),
      };
    });
  }, []);

  const handleToggleHospitalStructuredOption = useCallback(
    (finding: HospitalSafetyFinding, option: TherapeuticOption) => {
      if (!result) return;
      const axisLabelMap: Record<string, string> = {
        renal: "Eje Renal",
        hepatic: "Eje Hepático",
        metabolic_electrolyte: "Eje Metabólico/Electrolitos",
        nutritional_route: "Eje Nutrición/Sonda/Vía",
      };
      const posRefsByInn: Record<string, DrugPosologyReference> = {};
      for (const r of result.posology_references || []) {
        posRefsByInn[r.inn_en.toLowerCase()] = r;
      }
      for (const [k, v] of Object.entries(extraPosologyRefs)) {
        posRefsByInn[k.toLowerCase()] = v;
      }

      const basePlanNow: AgreedActionPlan = agreedPlan ?? {
        decisions: [],
        posologies: [],
        follow_up_labs: [],
        clinician_note_es: "",
        created_date_iso: new Date().toISOString().slice(0, 10),
      };
      const exists = basePlanNow.decisions.some((d) => d.option_id === option.option_id);
      const axLabel = axisLabelMap[finding.axis] || "4-Ejes";
      const nextDecisions = exists
        ? basePlanNow.decisions.filter((d) => d.option_id !== option.option_id)
        : [
            ...basePlanNow.decisions,
            {
              option_id: option.option_id,
              action_type: option.action_type,
              target_drug_es: option.target_drug_es,
              label_es: option.label_es,
              resume_days: option.action_type === "pause_temporary" ? 7 : null,
              evidence_basis_es: `${axLabel} · ${finding.source_citation}`,
              evidence_kind: "hospital_4axis" as const,
              evidence_grade_es:
                option.evidence_grade_label_es ||
                (finding.severity === "critical" ? "Prioridad crítica 4-Ejes" : "Ajuste 4-Ejes"),
              acknowledged_finding_ids: [finding.finding_id],
            },
          ];

      const syncRes = applySwitchConductaToPosologies({
        optionId: option.option_id,
        isSelecting: !exists,
        actionType: option.action_type,
        targetDrugEs: option.target_drug_es,
        labelEs: option.label_es,
        replacementInnEn: option.replacement_drug_inn_en,
        replacementDisplayEs: option.replacement_drug_es,
        currentPosologies: basePlanNow.posologies || [],
        dataDrugs: result.drugs,
        posologyRefsByInn: posRefsByInn,
        linkedByOption: hospLinkedByOptionRef.current,
        customNoteEs: option.suggested_timing_note_es || null,
      });
      hospLinkedByOptionRef.current = syncRes.nextLinkedByOption;

      const repToFetch: { key: string; disp: string } | null =
        !exists && syncRes.addedReplacementKey && syncRes.needsReferenceFetch
          ? {
              key: syncRes.addedReplacementKey,
              disp: syncRes.addedReplacementDisplay || syncRes.addedReplacementKey,
            }
          : null;

      let nextLabs = [...basePlanNow.follow_up_labs];
      if (!exists && option.monitoring_labs?.length) {
        for (const lab of option.monitoring_labs.slice(0, 2)) {
          const cl = lab.trim();
          if (cl && !nextLabs.some((l) => l.trim().toLowerCase() === cl.toLowerCase())) {
            nextLabs = [...nextLabs, cl];
          }
        }
      }

      setAgreedPlan({
        ...basePlanNow,
        decisions: nextDecisions,
        posologies: syncRes.nextPosologies,
        follow_up_labs: nextLabs,
        created_date_iso: new Date().toISOString().slice(0, 10),
      });

      if (repToFetch) {
        const fetchedTarget = repToFetch;
        const activeInns = result.drugs
          .filter((d) => d.drug.resolved && !d.drug.is_paused_by_md)
          .map((d) => d.drug.inn_en);
        void getDrugPosologyReference(fetchedTarget.key || fetchedTarget.disp, {
          ageBand: result.profile_echo.age_band,
          renalStatus: result.profile_echo.renal_status,
          renalContext: result.profile_echo.renal_context,
          hepaticStatus: result.profile_echo.hepatic_status,
          hepaticChildPugh: result.profile_echo.hepatic_child_pugh,
          pediatricSubBand: result.profile_echo.pediatric_sub_band,
          isFrailOlderAdult: result.profile_echo.is_frail_older_adult,
          pregnant: result.profile_echo.pregnant,
          lactating: result.profile_echo.lactating,
          weightKg: result.profile_echo.weight_kg,
          activeInns,
          lang: result.lang || locale,
        })
          .then((fetched) => {
            const canonKey = fetched.inn_en.toLowerCase();
            setExtraPosologyRefs((prev) => ({
              ...prev,
              [canonKey]: fetched,
            }));
            const firstTyp = fetched.typical_regimens?.[0] || null;
            if (firstTyp) {
              setAgreedPlan((prev) => {
                if (!prev?.posologies) return prev;
                let changed = false;
                const nextPos = prev.posologies.map((p) => {
                  const pk = p.drug_inn_en.toLowerCase();
                  if ((pk === canonKey || pk === fetchedTarget.key.toLowerCase()) && p.dose_value == null) {
                    changed = true;
                    const nextFreq = (firstTyp.frequency_code ||
                      fetched.default_frequency_code ||
                      p.frequency_code ||
                      "q24h_am") as PosologyFrequencyCode;
                    return {
                      ...p,
                      drug_inn_en: canonKey,
                      drug_display_es: fetched.inn_es.split(" (")[0].trim() || p.drug_display_es,
                      dose_value: firstTyp.dose_value,
                      dose_unit: (firstTyp.unit || fetched.canonical_unit || p.dose_unit || "mg") as PosologyUnit,
                      frequency_code: nextFreq,
                      duration_days: p.duration_days ?? firstTyp.duration_days_hint ?? null,
                      weekly_day: nextFreq === "weekly" ? p.weekly_day || "L" : p.weekly_day,
                    };
                  }
                  return p;
                });
                return changed ? { ...prev, posologies: nextPos } : prev;
              });
            }
          })
          .catch(() => {});
      }
    },
    [result, extraPosologyRefs, agreedPlan, locale],
  );

  return (
    <>
      <div className="screen-app-shell flex min-h-screen flex-col">
        <Header
          viewMode={viewMode}
          onViewModeChange={handleRequestViewMode}
          isHospitalMode={isHospitalMode}
          hospitalUnlocked={hospitalUnlocked}
          onSelectHospitalMode={handleSelectHospitalMode}
          countryIso2={profile.country_iso2}
          countries={countries}
          onCountryChange={handleHeaderCountryChange}
          countrySourceHint={countrySourceHint}
          largeText={largeText}
          onToggleLargeText={handleToggleLargeText}
          hasResults={Boolean(result)}
          onOpenEmergencyCard={() => setEmergencyCardOpen(true)}
          savedProfiles={savedProfiles.map((p) => ({
            id: p.id,
            label: p.label,
            medCount: p.medications.length,
          }))}
          activeProfileId={activeProfileId}
          onSelectProfile={handleLoadProfile}
          onOpenTour={() => {
            setTourInitialStepId(null);
            setTourInitialMode("tour");
            setTourOpen(true);
          }}
        />

        <PascalOnboardingTour
          open={tourOpen}
          initialMode={tourInitialMode}
          initialStepId={tourInitialStepId}
          onOpenPgxModal={(tab) => {
            setTourOpen(false);
            handleOpenPgxModal(tab || "upload");
          }}
          onClose={() => {
            setTourOpen(false);
            setTourInitialStepId(null);
          }}
        />

        <ActiveAlarmToast
          occurrence={viewMode === "professional" ? null : ringingAlarm}
          discreetMode={alarmPrefs.discreetMode}
          isSafetyHoldActive={isSafetyHoldActive}
          onMarkTaken={(occ) => {
            markSingleDoseTaken(activeProfileKey, occ.doseTakenKey);
            clearAlarmSnooze(occ.occurrenceId);
            setRingingAlarm(null);
          }}
          onSnooze10m={(occ) => {
            setAlarmSnoozeMinutes(occ.occurrenceId, 10);
            setRingingAlarm(null);
          }}
          onDismissToday={(occ) => {
            dismissAlarmForToday(occ.occurrenceId);
            clearAlarmSnooze(occ.occurrenceId);
            setRingingAlarm(null);
          }}
        />

        {licenseToast && (
          <div
            role="status"
            className={`no-print mx-auto mt-2 flex max-w-5xl items-center justify-between gap-3 rounded-xl border px-4 py-2.5 text-xs font-bold shadow-xs ${
              licenseToast.ok
                ? "border-emerald-300 bg-emerald-50 text-emerald-950"
                : "border-rose-300 bg-rose-50 text-rose-950"
            }`}
          >
            <span>{licenseToast.text}</span>
            <button
              type="button"
              onClick={() => setLicenseToast(null)}
              aria-label="Cerrar notificación de licencia"
              className="rounded-lg p-1 hover:bg-black/5"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        )}

        {viewMode === "professional" && (
          <ProfessionalPersistentBanner onSwitchToPatient={() => handleRequestViewMode("patient")} />
        )}

        <HospitalAccessModal
          open={hospitalGateOpen}
          onUnlocked={() => {
            setHospitalUnlocked(true);
            setHospitalGateOpen(false);
            const action = pendingHospitalActionRef.current;
            pendingHospitalActionRef.current = null;
            pendingHospitalCancelRef.current = null;
            if (action) {
              action();
            } else {
              activateHospitalModeAfterUnlock();
            }
          }}
          onCancel={() => {
            setHospitalGateOpen(false);
            const onCancelFallback = pendingHospitalCancelRef.current;
            pendingHospitalActionRef.current = null;
            pendingHospitalCancelRef.current = null;
            if (onCancelFallback) {
              onCancelFallback();
            }
          }}
        />

        <ProfessionalGateModal
          open={proGateOpen}
          onConfirm={() => {
            setProGateOpen(false);
            setViewMode("professional");
            try {
              window.localStorage.setItem(VIEW_MODE_STORAGE_KEY, "professional");
            } catch {
              // Ignore
            }
            if (pendingHospitalAfterGate && isHospitalUnlockedInSession()) {
              setPendingHospitalAfterGate(false);
              setHospitalUnlocked(true);
              setProfile((prev) => ({
                ...prev,
                care_setting:
                  prev.care_setting === "icu"
                    ? "icu"
                    : prev.care_setting === "emergency_ed"
                      ? "emergency_ed"
                      : "hospital_ward",
              }));
            } else {
              setPendingHospitalAfterGate(false);
            }
          }}
          onCancel={() => {
            setProGateOpen(false);
            setPendingHospitalAfterGate(false);
          }}
        />

        <main className="mx-auto w-full max-w-6xl flex-1 space-y-5 px-3 pt-4 pb-24 sm:space-y-6 sm:px-6 sm:pt-6 sm:pb-8">
          {/* PIN Unlock Banner ALWAYS above Hero so mobile users opening a shared link see it immediately! */}
          {pendingEncryptedHash && (
            <section className="no-print rounded-2xl border-2 border-teal-500 bg-teal-50 p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-start gap-2.5 text-xs text-teal-950">
                  <Lock className="mt-0.5 h-5 w-5 shrink-0 text-teal-800" aria-hidden="true" />
                  <div>
                    <div className="text-sm font-bold">Caso compartido protegido con PIN (cifrado AES-256-GCM)</div>
                    <p className="mt-0.5 text-slate-700">
                      Ingresa el PIN que compartió quien te envió este enlace o QR para descifrar el caso localmente en tu navegador.
                    </p>
                  </div>
                </div>
                <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto">
                  <input
                    type="password"
                    inputMode="numeric"
                    value={unlockPinInput}
                    onChange={(e) => setUnlockPinInput(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && void handleUnlockEncryptedHash()}
                    placeholder="Ingresar PIN"
                    aria-label="PIN para descifrar el caso compartido"
                    className="min-h-[44px] flex-1 rounded-xl border border-teal-400 bg-white px-3 py-2 text-base text-slate-900 sm:w-36 sm:flex-none sm:text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => void handleUnlockEncryptedHash()}
                    className="min-h-[44px] rounded-xl bg-teal-800 px-4 py-2 text-xs font-bold text-white hover:bg-teal-900"
                  >
                    Abrir caso
                  </button>
                </div>
              </div>
              {unlockPinError && (
                <p className="mt-2 text-xs font-semibold text-rose-800" role="alert">
                  PIN incorrecto o enlace alterado. Verifica el código con quien compartió el caso.
                </p>
              )}
              {unlockCryptoError && (
                <p className="mt-2 text-xs font-semibold text-amber-900" role="alert">
                  Este navegador integrado no soporta descifrado seguro (Web Crypto). Abre este enlace en Safari o Chrome.
                </p>
              )}
            </section>
          )}

          {isOfflineFallback && (
            <div
              role="status"
              className="no-print flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-sky-300 bg-sky-50 px-4 py-3 text-xs font-medium text-sky-950"
            >
              <span className="flex items-center gap-2">
                <WifiOff className="h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
                <strong>Modo sin conexión:</strong> estás viendo tu último pastillero guardado localmente ({analyzedAt || "última consulta"}).
              </span>
              {result && (
                <button
                  type="button"
                  onClick={() => setEmergencyCardOpen(true)}
                  className="inline-flex min-h-[36px] items-center gap-1 rounded-lg bg-rose-700 px-3 py-1 text-xs font-bold text-white hover:bg-rose-800"
                >
                  <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                  Tarjeta de Urgencias
                </button>
              )}
            </div>
          )}

          {pascalDxBanner && (
            <div
              role="status"
              className="no-print space-y-2 rounded-2xl border border-indigo-300 bg-indigo-50/90 px-4 py-3 text-xs text-indigo-950 shadow-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-indigo-700 px-2.5 py-0.5 text-[11px] font-bold text-white">
                    Pascal Clínico
                  </span>
                  <strong className="text-sm font-bold text-indigo-950">
                    {pascalDxBanner.diseaseNameEs}
                    {pascalDxBanner.icd11Code ? ` (${pascalDxBanner.icd11Code})` : ""}
                  </strong>
                  <span className="rounded-full border border-indigo-200 bg-white px-2 py-0.5 text-[11px] font-semibold text-indigo-800">
                    {pascalDxBanner.settingLabelEs}
                  </span>
                  <span className="text-[11px] text-indigo-700">
                    {pascalDxBanner.baselineCount} basal · {pascalDxBanner.proposedCount} propuesto · 0 % PHI en servidor
                  </span>
                </div>
                <div className="flex items-center gap-3">
                  <a
                    href="https://clinico.drugsconcomitant.com/"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs font-bold text-indigo-800 underline hover:text-indigo-950"
                  >
                    ← Volver a Pascal Clínico
                  </a>
                  <button
                    type="button"
                    onClick={() => {
                    setPascalDxBanner(null);
                    declaredConditionsRef.current = [];
                    drugConditionsRef.current = {};
                    purposeFreeNotesRef.current = {};
                    setDeclaredConditions([]);
                  }}
                    className="text-xs font-bold text-indigo-700 underline hover:text-indigo-950"
                  >
                    Ocultar
                  </button>
                </div>
              </div>

              {pascalDxBanner.contextBadges.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {pascalDxBanner.contextBadges.map((badge) => (
                    <span
                      key={badge}
                      className="rounded-full bg-white/90 px-2.5 py-0.5 text-[11px] font-medium text-indigo-900 ring-1 ring-indigo-200"
                    >
                      {badge}
                    </span>
                  ))}
                </div>
              )}

              {declaredConditions.length > 0 && (
                <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                  <span className="font-bold text-indigo-950">Escenarios clínicos heredados (0 % PHI):</span>
                  {declaredConditions.map((dc) => (
                    <button
                      key={dc.condition_id}
                      type="button"
                      onClick={() => {
                        const next = declaredConditions.filter((c) => c.condition_id !== dc.condition_id);
                        declaredConditionsRef.current = next;
                        setDeclaredConditions(next);
                      }}
                      title="Quitar escenario heredado"
                      className="inline-flex items-center gap-1 rounded-full bg-indigo-900/90 px-2.5 py-0.5 text-[11px] font-bold text-white hover:bg-indigo-800"
                    >
                      {dc.condition_id.replace(/_/g, " ")} ×
                    </button>
                  ))}
                </div>
              )}

              {pascalDxBanner.supportiveCareItems.length > 0 && (
                <div className="rounded-xl border border-sky-200 bg-sky-50/90 px-3 py-2 text-[11px] text-sky-950">
                  <span className="font-bold">Soporte hospitalario activo en Pascal Clínico (fuera de lista de medicamentos): </span>
                  <span className="inline-flex flex-wrap gap-1.5 align-middle">
                    {pascalDxBanner.supportiveCareItems.map((sup) => (
                      <span
                        key={sup.id}
                        title={sup.note_es}
                        className="rounded-full bg-white px-2 py-0.5 font-semibold text-sky-900 ring-1 ring-sky-300"
                      >
                        {sup.label_es}
                      </span>
                    ))}
                  </span>
                </div>
              )}

              {pascalDxBanner.supportiveCrossAlerts.map((alertText) => (
                <div
                  key={alertText}
                  className="rounded-xl border border-amber-300 bg-amber-50 px-3 py-1.5 text-[11px] font-semibold text-amber-950"
                >
                  ⚠ {alertText}
                </div>
              ))}

              {pascalDxBanner.unmappedAllergies.length > 0 && (
                <div className="rounded-xl border border-rose-300 bg-rose-50 px-3 py-1.5 text-[11px] font-semibold text-rose-950">
                  Alergias adicionales recibidas desde Pascal Clínico (verificar manualmente):{" "}
                  {pascalDxBanner.unmappedAllergies.join(" · ")}
                </div>
              )}

              {pascalDxBanner.notices.map((msg) => (
                <p key={msg} className="text-[11px] text-indigo-900">
                  • {msg}
                </p>
              ))}
            </div>
          )}

          {seoLandingNotice && (
            <div
              role="status"
              className="no-print flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-teal-300 bg-teal-50 px-4 py-2.5 text-xs font-medium text-teal-950"
            >
              <span>{seoLandingNotice}</span>
              <button
                type="button"
                onClick={() => setSeoLandingNotice(null)}
                className="text-xs font-bold text-teal-800 underline"
              >
                Ocultar
              </button>
            </div>
          )}

          {/* Day-2+ Instant "Hoy · Mis tomas" Bar (appears immediately whenever a regimen/botiquín is loaded!) */}
          {effectiveResultForSchedule && viewMode !== "professional" && (
            <TodayQuickBar
              result={effectiveResultForSchedule}
              scheduleConfig={effectiveScheduleConfig}
              activeProfileLabel={
                savedProfiles.find((p) => p.id === activeProfileId)?.label || null
              }
              profileKey={activeProfileId || "default"}
              onJumpToPillbox={() => {
                setActiveModule("schedule");
                setTimeout(() => {
                  resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
                }, 40);
              }}
              onRefillDrugStock={handleRefillDrugStock}
            />
          )}

          {/* Hero / Intro — Compact on mobile so #drug-search lands near the top! */}
          <section className="no-print rounded-2xl border border-teal-200/80 bg-gradient-to-br from-teal-950 via-teal-900 to-slate-900 p-4 text-white shadow-md sm:rounded-3xl sm:p-7">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between lg:gap-6">
              <div className="max-w-2xl space-y-2">
                <div className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-2.5 py-0.5 text-[11px] font-semibold text-teal-100 ring-1 ring-white/15 sm:px-3 sm:py-1 sm:text-xs">
                  <Sparkles className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  {viewMode === "professional"
                    ? "Un mismo caso compartido · CPIC CC0 · FDA/OpenFDA · AEMPS CIMA · EMA · RxNorm"
                    : "Hola, soy Pascal · Gratis, sin registro y con evidencia científica"}
                </div>
                <h1 className="text-lg font-bold tracking-tight sm:text-3xl">{heroTitle}</h1>
                <p className="hidden text-sm leading-relaxed text-teal-50/95 sm:block">{heroSubtitle}</p>
                <p className="text-xs leading-relaxed text-teal-50/90 sm:hidden">
                  {viewMode === "professional"
                    ? "Conciliación, fenoconversión CYP/PGx, FAERS y Plan Acordado con QR (0 % PHI)."
                    : "Revisa cruces entre remedios, horarios del pastillero y señales de alerta según tu país."}
                </p>
                {viewMode !== "professional" && (
                  <p className="hidden text-xs leading-relaxed text-teal-100/85 sm:block">
                    Te explico con calma si la combinación es esperada, si conviene preguntar algo más a tu médico, el tiempo habitual y qué pasa con comidas, alcohol o fumar — incluso si algún remedio te lo sugirieron en la farmacia o un conocido.
                  </p>
                )}

                <div className="flex flex-wrap items-center gap-2 pt-0.5">
                  <Link
                    href="/rapido"
                    className="inline-flex min-h-[34px] items-center gap-1.5 rounded-xl bg-amber-400/95 px-3 py-1.5 text-xs font-extrabold text-slate-950 shadow-xs transition hover:bg-amber-300"
                  >
                    <span aria-hidden="true">⚡</span>
                    {locale === "en"
                      ? "10-Second Quick Radar (5 Layers) →"
                      : locale === "pt"
                        ? "Radar Rápido 10 s (5 Camadas) →"
                        : "Radar Rápido 10 s (solo fármacos → 5 capas) →"}
                  </Link>
                  {viewMode === "professional" && (
                    <Link
                      href="/guias"
                      className="inline-flex min-h-[34px] items-center gap-1.5 rounded-xl bg-white/12 px-3 py-1.5 text-xs font-bold text-white ring-1 ring-white/25 transition hover:bg-white/20"
                    >
                      <BookOpenCheck className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
                      {locale === "en"
                        ? "Explore 13 Clinical Guidelines & Lines →"
                        : locale === "pt"
                          ? "Explorar 13 Diretrizes e Linhas →"
                          : "Explorar 13 Guías y Líneas de Tratamiento →"}
                    </Link>
                  )}
                  {viewMode !== "professional" && (
                    <button
                      type="button"
                      onClick={() => setShowMobileHeroLevels((s) => !s)}
                      className="inline-flex min-h-[34px] items-center gap-1.5 rounded-xl bg-white/10 px-3 py-1 text-xs font-semibold text-teal-100 ring-1 ring-white/20 hover:bg-white/15 sm:hidden"
                    >
                      <span className={`h-2 w-2 rounded-full ${heroMoodMeta.dotClass}`} aria-hidden="true" />
                      {showMobileHeroLevels ? "Ocultar niveles" : "3 niveles de Pascal"}
                    </button>
                  )}
                </div>
              </div>

              {viewMode !== "professional" && (
                <div
                  className={`${
                    showMobileHeroLevels ? "flex" : "hidden sm:flex"
                  } shrink-0 flex-col items-center gap-3 rounded-2xl bg-white/[0.08] p-3.5 ring-1 ring-white/15 backdrop-blur-md sm:flex-row sm:items-center sm:rounded-3xl sm:p-4 lg:w-[345px] lg:flex-col lg:text-center`}
                >
                  <div className="flex flex-col items-center gap-2">
                    <PascalCompanion
                      mood={heroMood}
                      size="md"
                      animated
                      className="ring-white/40"
                    />
                    <span className="text-[10.5px] font-semibold tracking-wide text-teal-100/85 uppercase">
                      Cómo te avisa Pascal
                    </span>
                  </div>

                  <div className="flex flex-1 flex-col items-center gap-2.5 sm:items-start lg:w-full lg:items-center">
                    <div
                      className="inline-flex items-center gap-1 rounded-full bg-slate-950/45 p-1 ring-1 ring-white/15"
                      role="group"
                      aria-label="Previsualizar niveles de acompañamiento de Pascal"
                    >
                      {PASCAL_MOOD_ORDER.map((m) => {
                        const meta = getPascalMoodMeta(m);
                        const active = heroMood === m;
                        return (
                          <button
                            key={m}
                            type="button"
                            aria-pressed={active}
                            onClick={() => setHeroMood(m)}
                            className={`inline-flex min-h-[34px] cursor-pointer items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-bold transition ${
                              active
                                ? "bg-white text-slate-900 shadow-sm"
                                : "text-teal-100/90 hover:bg-white/10 hover:text-white"
                            }`}
                          >
                            <span
                              className={`h-2 w-2 rounded-full ${meta.dotClass}`}
                              aria-hidden="true"
                            />
                            {meta.shortLabel}
                          </button>
                        );
                      })}
                    </div>

                    <div
                      key={heroMood}
                      className="pascal-mood-enter space-y-0.5 text-center sm:text-left lg:text-center"
                    >
                      <div className="text-xs font-bold text-white">
                        {heroMoodMeta.badgeText} ·{" "}
                        <span className="font-medium text-teal-200">
                          {heroMoodMeta.trafficLabel}
                        </span>
                      </div>
                      <p className="text-[11.5px] leading-snug text-teal-50/90">
                        {heroMoodMeta.shortHeroEs}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </section>

          {metaError && (
            <div
              role="alert"
              className="no-print flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-950"
            >
              <span className="flex items-center gap-2 font-medium">
                <AlertTriangle className="h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
                No se pudo cargar el listado completo de países y catálogos. Puedes consultar igualmente o reintentar.
              </span>
              <button
                type="button"
                onClick={() => void loadMetadata()}
                className="inline-flex items-center gap-1 rounded-lg bg-white px-3 py-1.5 font-semibold text-amber-950 ring-1 ring-amber-400 hover:bg-amber-100"
              >
                <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                Reintentar
              </button>
            </div>
          )}

          {/* Input Form Card */}
          <section
            id="pascal-meds-search-anchor"
            className="no-print scroll-mt-24 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6"
          >
            {showLocationClarifyBar && (() => {
              const currentCountryName =
                countries.find((c) => c.iso2 === profile.country_iso2)?.name_es || profile.country_iso2;
              const tzCountryName = detectedTimezoneIso2
                ? countries.find((c) => c.iso2 === detectedTimezoneIso2)?.name_es || detectedTimezoneIso2
                : null;
              return (
                <div
                  role="region"
                  aria-label="Confirmar ubicación actual para marcas, guías y urgencias"
                  className={`mb-4 flex flex-wrap items-center justify-between gap-2.5 rounded-2xl border px-3.5 py-2.5 text-xs ${
                    hasTimezoneCountryMismatch
                      ? "border-amber-300 bg-amber-50/90 text-amber-950"
                      : "border-teal-200 bg-teal-50/75 text-teal-950"
                  }`}
                >
                  <div className="flex items-start gap-2">
                    <MapPin
                      className={`mt-0.5 h-4 w-4 shrink-0 ${
                        hasTimezoneCountryMismatch ? "text-amber-700" : "text-teal-700"
                      }`}
                      aria-hidden="true"
                    />
                    <div className="space-y-0.5">
                      {hasTimezoneCountryMismatch && tzCountryName && detectedTimezoneIso2 ? (
                        <>
                          <div className="font-extrabold">
                            Confirma tu país actual: tienes marcado {currentCountryName}, pero tu zona horaria indica {tzCountryName}
                          </div>
                          <p className="text-[11px] opacity-90">
                            El país define marcas comerciales, guías clínicas locales y teléfono de urgencias (0 % PHI · sin GPS). En tus búsquedas habituales no volverá a preguntarse.
                          </p>
                        </>
                      ) : (
                        <>
                          <div className="font-extrabold">
                            ¿Consultas desde {currentCountryName}?
                          </div>
                          <p className="text-[11px] opacity-90">
                            Lo usamos para marcas locales, guías de tu país y urgencias (detectado pasivamente sin GPS · 0 % PHI). Una vez confirmado no aparecerá en tus búsquedas regulares.
                          </p>
                        </>
                      )}
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {hasTimezoneCountryMismatch && detectedTimezoneIso2 && tzCountryName ? (
                      <>
                        <button
                          type="button"
                          onClick={() => handleConfirmLocationCountry(detectedTimezoneIso2)}
                          className="inline-flex min-h-[34px] items-center gap-1 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white shadow-2xs transition hover:bg-teal-900"
                        >
                          <Check className="h-3.5 w-3.5" aria-hidden="true" />
                          Cambiar a {tzCountryName}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleConfirmLocationCountry(profile.country_iso2)}
                          className="inline-flex min-h-[34px] items-center gap-1 rounded-xl border border-amber-300 bg-white px-2.5 py-1.5 text-xs font-bold text-amber-950 transition hover:bg-amber-100"
                        >
                          Seguir en {currentCountryName}
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={() => handleConfirmLocationCountry(profile.country_iso2)}
                        className="inline-flex min-h-[34px] items-center gap-1 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white shadow-2xs transition hover:bg-teal-900"
                      >
                        <Check className="h-3.5 w-3.5" aria-hidden="true" />
                        Sí, estoy en {currentCountryName}
                      </button>
                    )}
                    <select
                      aria-label="Elegir otro país"
                      value={profile.country_iso2}
                      onChange={(e) => handleConfirmLocationCountry(e.target.value)}
                      className="min-h-[34px] rounded-xl border border-slate-300 bg-white px-2.5 py-1 text-xs font-bold text-slate-900 focus:border-teal-700 focus:outline-none"
                    >
                      {countries.map((c) => (
                        <option key={`clarify-${c.iso2}`} value={c.iso2}>
                          {c.name_es}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              );
            })()}
            {capTruncationNotice && (
              <div
                role="alert"
                className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-amber-400 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-950"
              >
                <span className="flex items-start gap-2 font-bold">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                  <span>{capTruncationNotice}</span>
                </span>
                <div className="flex flex-wrap items-center gap-1.5">
                  {!isHospitalMode && (
                    <button
                      type="button"
                      onClick={() => {
                        setCapTruncationNotice(null);
                        handleSelectHospitalMode();
                      }}
                      className="rounded-lg bg-indigo-900 px-2.5 py-1 text-[11px] font-extrabold text-white hover:bg-indigo-950"
                    >
                      Activar Hospitalario (≤40)
                    </button>
                  )}
                  <button
                    type="button"
                    aria-label="Cerrar aviso de tope"
                    onClick={() => setCapTruncationNotice(null)}
                    className="rounded-lg p-1 text-amber-800 hover:bg-amber-100"
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </div>
              </div>
            )}
            {lastExploratoryIntegration && !lastExploratoryIntegration.ranImmediately && (
              <div
                role="status"
                className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-violet-300 bg-violet-50 px-3.5 py-2.5 text-xs text-violet-950"
              >
                <span className="flex items-center gap-1.5 font-semibold">
                  <Sparkles className="h-3.5 w-3.5 shrink-0 text-violet-700" aria-hidden="true" />
                  <span>
                    Agregadas desde <strong>{lastExploratoryIntegration.sourceLabel || "Modo Explorativo"}</strong>:{" "}
                    <strong>{lastExploratoryIntegration.added.join(", ")}</strong>
                    {lastExploratoryIntegration.replaced
                      ? ` (en reemplazo de ${lastExploratoryIntegration.replaced})`
                      : ""}
                    . Ajusta etapa o dosis si deseas y presiona <strong>Actualizar análisis</strong>.
                  </span>
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={handleUndoExploratoryIntegration}
                    className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-violet-950 ring-1 ring-violet-300 hover:bg-violet-100"
                  >
                    <RotateCcw className="h-3 w-3" aria-hidden="true" />
                    Deshacer
                  </button>
                  <button
                    type="button"
                    aria-label="Cerrar aviso"
                    onClick={() => setLastExploratoryIntegration(null)}
                    className="rounded-lg p-1 text-violet-700 hover:bg-violet-100"
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </div>
              </div>
            )}
            {isHospitalMode && (
              <div className="mb-4">
                <HospitalBedDeckBar
                  beds={hospitalBeds}
                  activeBedId={activeHospitalBedId}
                  currentMedCount={medications.length}
                  onSelectBed={(bed) => {
                    setActiveHospitalBedId(bed.bedId);
                    setMedications(bed.medications);
                    setDoses(bed.doses);
                    setStages(bed.stages);
                    setProfile(bed.profile);
                    setAgreedPlan(null);
                    setIsCurrentRunPreset(false);
                    try {
                      if (bed.previousRoundContext) {
                        window.sessionStorage.setItem(
                          "pascal_prev_round_ctx_v1",
                          JSON.stringify(bed.previousRoundContext),
                        );
                      } else {
                        window.sessionStorage.removeItem("pascal_prev_round_ctx_v1");
                      }
                    } catch {
                      // Ignore
                    }
                    void runQuery(
                      bed.medications,
                      chronicMedications,
                      bed.stages,
                      prescriptionSources,
                      purposes,
                      bed.doses,
                      prescribers,
                      bed.profile,
                      careContext,
                      true,
                      null,
                    );
                  }}
                  onSaveCurrentToBed={(label, overwriteBedId) => {
                    try {
                      let roundCtx: import("@/lib/types").PreviousRoundContextInput | null = null;
                      try {
                        const rawPrev = window.sessionStorage.getItem("pascal_prev_round_ctx_v1");
                        if (rawPrev) {
                          roundCtx = JSON.parse(rawPrev) as import("@/lib/types").PreviousRoundContextInput;
                        }
                      } catch {
                        roundCtx = null;
                      }
                      const cs =
                        profile.care_setting === "icu"
                          ? "icu"
                          : profile.care_setting === "emergency_ed"
                            ? "emergency_ed"
                            : "hospital_ward";
                      const { beds: nextBeds, savedBed } = upsertHospitalBed(hospitalBeds, {
                        bedId: overwriteBedId,
                        label,
                        careSetting: cs,
                        medications,
                        doses,
                        stages,
                        profile,
                        previousRoundContext: roundCtx,
                      });
                      setHospitalBeds(nextBeds);
                      setActiveHospitalBedId(savedBed.bedId);
                      return null;
                    } catch (err) {
                      return err instanceof Error ? err.message : "No se pudo guardar la cama anónima.";
                    }
                  }}
                  onDeleteBed={(bedId) => {
                    setHospitalBeds((prev) => removeHospitalBed(prev, bedId));
                    if (activeHospitalBedId === bedId) setActiveHospitalBedId(null);
                  }}
                  onClearAllBeds={() => {
                    setHospitalBeds(clearAllHospitalBeds());
                    setActiveHospitalBedId(null);
                  }}
                />
              </div>
            )}
            <div className="space-y-6">
              <DrugSearchInput
                medications={medications}
                chronicMedications={chronicMedications}
                stages={stages}
                prescriptionSources={prescriptionSources}
                purposes={purposes}
                doses={doses}
                prescribers={prescribers}
                indications={indications}
                drugDefaultIndications={memoizedDrugDefaultIndications}
                countryIso2={profile.country_iso2}
                viewMode={viewMode}
                isHospitalMode={isHospitalMode}
                maxMedications={maxMedications}
                loading={loading}
                quickTestDrug={quickTestDrug}
                onAddMedication={handleAddMedication}
                onRemoveMedication={handleRemoveMedication}
                onSetStage={handleSetStage}
                onSetPrescriptionSource={handleSetPrescriptionSource}
                onSetPurpose={handleSetPurpose}
                onSetDose={handleSetDose}
                onSetPrescriber={handleSetPrescriber}
                onQuickTestDrug={handleQuickTestDrug}
                onClearQuickTest={handleClearQuickTest}
                onClearAll={handleClearAll}
                presets={presets}
                onApplyPreset={handleApplyPreset}
                onApplyQuickScenario={handleApplyQuickScenario}
                savedProfiles={savedProfiles}
                activeProfileId={activeProfileId}
                onSaveProfile={handleSaveProfile}
                onLoadProfile={handleLoadProfile}
                onDeleteProfile={handleDeleteProfile}
                onReplaceSavedProfiles={(restored) => {
                  persistProfiles(restored);
                  setActiveProfileId(restored[0]?.id ?? null);
                }}
                onPurgeLocalData={handlePurgeLocalData}
                isProActive={isProActive}
                agreedPlan={agreedPlan}
                resolvedDrugInns={(result?.drugs || []).filter((d) => d.drug.resolved).map((d) => d.drug.inn_en)}
                customProtocols={customProtocols}
                onBulkAddMedications={handleBulkAddMedications}
                onImportPascalCaseUrl={(rawUrl) => void handleImportPascalCaseUrl(rawUrl)}
                onOpenMonograph={setMonographQuery}
                onSaveCustomProtocol={handleSaveCustomProtocol}
                onLoadCustomProtocol={handleLoadCustomProtocol}
                onDeleteCustomProtocol={handleDeleteCustomProtocol}
                onOpenProModal={handleOpenProModal}
              />

              <div className="border-t border-slate-100 pt-5">
                <ProfileForm
                  profile={profile}
                  viewMode={viewMode}
                  onChange={handleProfileChange}
                  countries={countries}
                  biogeogGroups={biogeogGroups}
                  supportedGenes={supportedGenes}
                  medications={medications}
                  countrySourceHint={countrySourceHint}
                  detectedTimezoneIso2={detectedTimezoneIso2}
                  onConfirmCountry={handleConfirmLocationCountry}
                  onOpenPgxModal={handleOpenPgxModal}
                  onLockHospitalMode={handleLockHospitalMode}
                  localHospitalLabs={isHospitalMode ? localHospitalLabs : undefined}
                  onChangeLocalHospitalLabs={setLocalHospitalLabs}
                  declaredConditions={declaredConditions}
                  onToggleDeclaredCondition={handleToggleDeclaredCondition}
                  onOpenPgxTour={() => {
                    setTourInitialStepId("pharmacogenetics_pgx");
                    setTourInitialMode("tour");
                    setTourOpen(true);
                  }}
                />
              </div>

              {symptomOptions.length > 0 && (
                <div className="border-t border-slate-100 pt-4">
                  <CareContextForm
                    careContext={careContext}
                    symptomOptions={symptomOptions}
                    adherenceBarrierOptions={adherenceBarrierOptions}
                    viewMode={viewMode}
                    onChange={setCareContext}
                    passiveSymptomText={passiveSymptomText}
                    passiveSymptomTiming={passiveSymptomTiming}
                    onChangePassiveSymptom={handleChangePassiveSymptom}
                  />
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                <p className="text-xs text-slate-600">
                  Puedes cambiar entre <strong>Para mí</strong>, <strong>Cuidador/a</strong>,{" "}
                  <strong>Profesional</strong> y <strong>Hospitalario</strong> arriba sin perder tu lista.
                </p>
                <button
                  type="button"
                  disabled={loading || medications.length === 0}
                  onClick={() =>
                    void runQuery(
                      medications,
                      chronicMedications,
                      stages,
                      prescriptionSources,
                      purposes,
                      doses,
                      prescribers,
                      profile,
                      careContext,
                      true,
                      quickTestDrug,
                    )
                  }
                  className="inline-flex items-center gap-2 rounded-xl bg-teal-800 px-6 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {loading ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                      {t.hero.analyzingBtn}
                    </>
                  ) : (
                    <>
                      <SearchCheck className="h-4 w-4" aria-hidden="true" />
                      {isStale ? t.hero.updateBtn : t.hero.analyzeBtn} ({medications.length})
                    </>
                  )}
                </button>
              </div>
            </div>
          </section>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-2xl border border-rose-300 bg-rose-50 p-4 text-sm text-rose-950"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {/* Sticky Stale-Results Guard Banner */}
          {isStale && (
            <div
              role="alert"
              className="no-print sticky top-[102px] z-20 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-400 bg-amber-100 px-4 py-3 text-xs font-semibold text-amber-950 shadow-md sm:top-16"
            >
              <span className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
                Modificaste medicamentos, dosis, síntomas o perfil: el informe de abajo corresponde a la consulta anterior. Actualízalo antes de compartir o imprimir.
              </span>
              <button
                type="button"
                disabled={loading || medications.length === 0}
                onClick={() =>
                  void runQuery(
                    medications,
                    chronicMedications,
                    stages,
                    prescriptionSources,
                    purposes,
                    doses,
                    prescribers,
                    profile,
                    careContext,
                    false,
                    quickTestDrug,
                  )
                }
                className="inline-flex items-center gap-1.5 rounded-xl bg-amber-900 px-3.5 py-2 text-xs font-bold text-white hover:bg-amber-950 disabled:opacity-50"
              >
                <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                Actualizar ahora
              </button>
            </div>
          )}

          {/* Role-Adaptive Modular Results Workspace (5 Clear Modules — Zero Endless Scroll!) */}
          <div ref={resultsRef} id="pascal-results" className="scroll-mt-28" aria-live="polite">
            {lastExploratoryIntegration && lastExploratoryIntegration.ranImmediately && (
              lastExploratoryIntegration.appliedBundle ? (
                <GraphResolutionSummaryCard
                  bundle={lastExploratoryIntegration.appliedBundle}
                  baselineMedications={lastExploratoryIntegration.prevMedications}
                  mode="applied"
                  reanalyzed
                  sourceLabel={lastExploratoryIntegration.sourceLabel}
                  onUndo={handleUndoExploratoryIntegration}
                  onDismiss={() => setLastExploratoryIntegration(null)}
                />
              ) : (
                <div
                  role="status"
                  className="no-print mb-3 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-teal-300 bg-teal-50 px-4 py-2.5 text-xs text-teal-950 shadow-2xs"
                >
                  <span className="flex items-center gap-1.5 font-semibold">
                    <Sparkles className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                    <span>
                      <strong>
                        {lastExploratoryIntegration.sourceLabel || "Modo Explorativo"} integrado y re-analizado:
                      </strong>{" "}
                      {lastExploratoryIntegration.batchSummary ? (
                        <>
                          se aplicaron en conjunto: <strong>{lastExploratoryIntegration.batchSummary}</strong>.
                        </>
                      ) : (
                        <>
                          se{" "}
                          {lastExploratoryIntegration.replaced
                            ? `reemplazó ${lastExploratoryIntegration.replaced} por `
                            : "integró "}
                          <strong>{lastExploratoryIntegration.added.join(", ")}</strong> en tu búsqueda y en este informe.
                        </>
                      )}
                    </span>
                  </span>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={handleUndoExploratoryIntegration}
                      className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-teal-950 ring-1 ring-teal-300 hover:bg-teal-100"
                    >
                      <RotateCcw className="h-3 w-3" aria-hidden="true" />
                      Deshacer y volver al esquema anterior
                    </button>
                    <button
                      type="button"
                      aria-label="Cerrar aviso"
                      onClick={() => setLastExploratoryIntegration(null)}
                      className="rounded-lg p-1 text-teal-700 hover:bg-teal-100"
                    >
                      <X className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              )
            )}
            {appliedPlanOnlyBundle && !(lastExploratoryIntegration && lastExploratoryIntegration.ranImmediately && lastExploratoryIntegration.appliedBundle) && (
              <GraphResolutionSummaryCard
                bundle={appliedPlanOnlyBundle.bundle}
                baselineMedications={appliedPlanOnlyBundle.baselineMedications}
                mode="applied"
                reanalyzed={false}
                sourceLabel={appliedPlanOnlyBundle.sourceLabel}
                onDismiss={() => setAppliedPlanOnlyBundle(null)}
              />
            )}
            {result && (() => {
              const isPediatric = result.profile_echo.age_band === "0-17";
              const isChildUnder12 =
                isPediatric && result.profile_echo.pediatric_sub_band !== "12-17";
              const promoteCaregiverAcb =
                viewMode === "caregiver" &&
                !isPediatric &&
                Boolean(
                  result.anticholinergic_burden &&
                    (result.anticholinergic_burden.total_acb_score >= 3 ||
                      result.anticholinergic_burden.sedative_count >= 2),
                );
              const interactionCount = result.interactions.length + result.exposure_alerts.length;
              const tier1InterCount = result.interactions.filter(
                (i) => i.actionability_tier === "avoid_modify",
              ).length;
              const hasUrgentAdr = result.passive_adr_assessment?.triage_level === "urgent_er";
              const labExamsList = result.lab_exam_guides ?? [];
              const clinicalGuidelinesList = result.clinical_guidelines ?? [];
              const drugGuidelineMatchesList = result.drug_guideline_matches ?? [];
              const matchedDrugGuideCount = drugGuidelineMatchesList.filter((m) => m.matched).length;
              const hasHoldBeforeDrawLab = labExamsList.some((ex) => ex.hold_pill_until_after_draw);

              const jumpToModule = (
                mod: "summary" | "by_drug" | "schedule" | "interactions" | "guidelines" | "exams" | "symptoms",
              ) => {
                setActiveModule(mod);
                setTimeout(() => {
                  resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
                }, 40);
              };

              const jumpToDrug = (innEn: string) => {
                setSelectedDrugInnEn(innEn);
                jumpToModule("by_drug");
              };

              const moduleTabs: Array<{
                id: "summary" | "by_drug" | "schedule" | "interactions" | "guidelines" | "exams" | "symptoms";
                label: string;
                badge?: string;
                badgeTone?: "rose" | "amber" | "teal" | "slate" | "emerald";
              }> = [
                {
                  id: "summary",
                  label: viewMode === "professional" ? t.modules.summaryPro : t.modules.summary,
                  badge:
                    result.overall_vigilance_level === "priority"
                      ? t.modules.priorityBadge
                      : result.overall_vigilance_level === "moderate"
                        ? t.modules.moderateBadge
                        : t.modules.okBadge,
                  badgeTone:
                    result.overall_vigilance_level === "priority"
                      ? "rose"
                      : result.overall_vigilance_level === "moderate"
                        ? "amber"
                        : "emerald",
                },
                {
                  id: "by_drug",
                  label: t.modules.byDrug,
                  badge: String(result.drugs.length),
                  badgeTone: "teal",
                },
                {
                  id: "schedule",
                  label: t.modules.schedule,
                  badge: "PDF",
                  badgeTone: "teal",
                },
                {
                  id: "interactions",
                  label: t.modules.interactions,
                  badge: String(interactionCount),
                  badgeTone: tier1InterCount > 0 ? "rose" : interactionCount > 0 ? "amber" : "emerald",
                },
                ...(viewMode === "professional"
                  ? [
                      {
                        id: "guidelines" as const,
                        label: t.modules.guidelines,
                        badge:
                          clinicalGuidelinesList.length > 0
                            ? String(clinicalGuidelinesList.length)
                            : matchedDrugGuideCount > 0
                              ? String(matchedDrugGuideCount)
                              : "13",
                        badgeTone: (clinicalGuidelinesList.length > 0 ? "teal" : "slate") as "teal" | "slate",
                      },
                    ]
                  : []),
                {
                  id: "exams",
                  label: `${viewMode === "professional" ? t.modules.examsPro : t.modules.exams} y Vacunas`,
                  badge: result.vaccine_guidance?.has_summary_banner_alert
                    ? "Vacunas"
                    : hasHoldBeforeDrawLab
                      ? t.modules.examDayBadge
                      : labExamsList.length > 0
                        ? String(labExamsList.length)
                        : undefined,
                  badgeTone:
                    result.vaccine_guidance?.has_summary_banner_alert &&
                    result.vaccine_guidance.summary_banner_severity === "priority"
                      ? "rose"
                      : result.vaccine_guidance?.has_summary_banner_alert || hasHoldBeforeDrawLab
                        ? "amber"
                        : "teal",
                },
                {
                  id: "symptoms",
                  label: t.modules.symptoms,
                  badge: hasUrgentAdr
                    ? t.modules.urgentBadge
                    : result.symptom_correlations.length > 0
                      ? String(result.symptom_correlations.length)
                      : undefined,
                  badgeTone: hasUrgentAdr ? "rose" : "slate",
                },
              ];

              const badgeStyle = (tone: "rose" | "amber" | "teal" | "slate" | "emerald" = "slate", isActive: boolean) => {
                if (isActive) {
                  if (tone === "rose") return "bg-rose-500 text-white";
                  return "bg-white/20 text-white";
                }
                switch (tone) {
                  case "rose":
                    return "bg-rose-100 text-rose-900";
                  case "amber":
                    return "bg-amber-100 text-amber-950";
                  case "emerald":
                    return "bg-emerald-100 text-emerald-900";
                  case "teal":
                    return "bg-teal-100 text-teal-900";
                  default:
                    return "bg-slate-200 text-slate-800";
                }
              };

              return (
                <ErrorBoundary>
                  <div className={`space-y-4 transition-opacity ${isStale ? "opacity-60" : "opacity-100"}`}>
                    {/* 1. Returned Clinician Agreed Plan pinned above modules in Patient & Caregiver views */}
                    {viewMode !== "professional" && (
                      <AgreedPlanBanner
                        plan={agreedPlan}
                        hasUnackedCritical={hasUnackedCriticalPosology}
                        onPrintAgreedPlan={() => handlePrintTemplate("agreed_plan")}
                        onDismiss={() => setAgreedPlan(null)}
                      />
                    )}

                    {/* 2. Prominent 5-Module Workspace Navigation Bar */}
                    <nav
                      aria-label="Módulos del informe Pascal"
                      className="rounded-2xl border border-slate-200 bg-white p-2 shadow-xs"
                    >
                      <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2 px-1.5">
                        <span className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                          {t.modules.navCaption}
                        </span>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-[11px] text-slate-500">
                            {result.drugs.length} {t.modules.activePrinciples} · {result.country_context.country_name_es}
                          </span>
                          <button
                            type="button"
                            onClick={() => setEmergencyCardOpen(true)}
                            className="inline-flex min-h-[30px] items-center gap-1 rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold text-indigo-950 transition hover:bg-indigo-100"
                          >
                            <QrCode className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                            {locale === "en"
                              ? "Clinician QR / ER"
                              : locale === "pt"
                                ? "QR Médico / Urgência"
                                : "QR Médico / Urgencias"}
                          </button>
                        </div>
                      </div>
                      <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Módulos de resultados">
                        {moduleTabs.map((tab) => {
                          const isActive = activeModule === tab.id;
                          return (
                            <button
                              key={tab.id}
                              type="button"
                              role="tab"
                              aria-selected={isActive}
                              onClick={() => setActiveModule(tab.id)}
                              className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold transition-colors duration-75 ${
                                isActive
                                  ? "bg-teal-800 text-white shadow-xs"
                                  : "bg-slate-50 text-slate-800 ring-1 ring-slate-200 hover:bg-teal-50/70 hover:text-teal-950"
                              }`}
                            >
                              {tab.id === "summary" && <ShieldCheck className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                              {tab.id === "by_drug" && <Pill className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                              {tab.id === "schedule" && <CalendarRange className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                              {tab.id === "interactions" && <GitCompareArrows className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                              {tab.id === "guidelines" && <BookOpenCheck className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                              {tab.id === "exams" && <FlaskConical className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                              {tab.id === "symptoms" && <Activity className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                              <span>{tab.label}</span>
                              {tab.badge && (
                                <span
                                  className={`rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${badgeStyle(
                                    tab.badgeTone,
                                    isActive,
                                  )}`}
                                >
                                  {tab.badge}
                                </span>
                              )}
                            </button>
                          );
                        })}
                      </div>
                    </nav>

                    {/* MODULE 1: SUMMARY (Clean focused executive answer + instant jumps to drugs & modules!) */}
                    {activeModule === "summary" && (
                      <div className="space-y-4">
                        {/* Always surface Urgent Passive ADR red banner at the very top of Resumen */}
                        {hasUrgentAdr && result.passive_adr_assessment && (
                          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-rose-500 bg-rose-50 p-4 text-xs text-rose-950 shadow-xs">
                            <div className="flex items-start gap-2.5">
                              <Siren className="mt-0.5 h-5 w-5 shrink-0 text-rose-700" aria-hidden="true" />
                              <div>
                                <div className="text-sm font-extrabold text-rose-950">
                                  {result.passive_adr_assessment.headline_es}
                                </div>
                                <p className="mt-0.5 text-xs text-rose-900">
                                  {result.passive_adr_assessment.next_steps_es[0]}
                                </p>
                              </div>
                            </div>
                            <button
                              type="button"
                              onClick={() => jumpToModule("symptoms")}
                              className="rounded-xl bg-rose-700 px-3.5 py-2 text-xs font-bold text-white hover:bg-rose-800"
                            >
                              Ver evaluación completa del síntoma →
                            </button>
                          </div>
                        )}

                        {/* Surface 24-48h Consult Passive ADR strip in Resumen so reported discomfort (e.g. falls/dizziness) never hides */}
                        {!hasUrgentAdr &&
                          result.passive_adr_assessment?.triage_level === "consult_24_48h" && (
                            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-400 bg-amber-50 p-3.5 text-xs text-amber-950 shadow-2xs">
                              <div className="flex items-start gap-2.5">
                                <Activity className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                                <div>
                                  <div className="font-extrabold text-amber-950">
                                    Molestia reportada (revisión recomendada en 24–48 h): {result.passive_adr_assessment.headline_es}
                                  </div>
                                  {result.passive_adr_assessment.next_steps_es[0] && (
                                    <p className="mt-0.5 text-[11px] text-amber-900">
                                      {result.passive_adr_assessment.next_steps_es[0]}
                                    </p>
                                  )}
                                </div>
                              </div>
                              <button
                                type="button"
                                onClick={() => jumpToModule("symptoms")}
                                className="rounded-xl bg-amber-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-amber-900"
                              >
                                Ver causas y pasos →
                              </button>
                            </div>
                          )}

                        {/* Contextual Vaccine × Drug/Profile Alert Strip (ONLY shown when a real rule triggers) */}
                        {result.vaccine_guidance?.has_summary_banner_alert &&
                          result.vaccine_guidance.summary_banner_headline_es && (
                            <div
                              className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border p-3.5 text-xs shadow-2xs ${
                                result.vaccine_guidance.summary_banner_severity === "priority"
                                  ? "border-rose-300 bg-rose-50/90 text-rose-950"
                                  : "border-amber-300 bg-amber-50/90 text-amber-950"
                              }`}
                            >
                              <div className="flex min-w-0 flex-1 items-start gap-2.5">
                                <Syringe
                                  className={`mt-0.5 h-4 w-4 shrink-0 ${
                                    result.vaccine_guidance.summary_banner_severity === "priority"
                                      ? "text-rose-700"
                                      : "text-amber-700"
                                  }`}
                                  aria-hidden="true"
                                />
                                <div className="min-w-0">
                                  <div className="text-xs font-extrabold sm:text-sm">
                                    Cruce con vacunas: {result.vaccine_guidance.summary_banner_headline_es}
                                  </div>
                                  {result.vaccine_guidance.summary_banner_detail_es && (
                                    <p className="mt-0.5 line-clamp-2 text-[11px] leading-relaxed opacity-90 sm:text-xs">
                                      {result.vaccine_guidance.summary_banner_detail_es}
                                    </p>
                                  )}
                                </div>
                              </div>
                              <button
                                type="button"
                                onClick={() => {
                                  setExamsSubTab("vaccines");
                                  jumpToModule("exams");
                                }}
                                className={`shrink-0 rounded-xl px-3 py-2 text-xs font-bold text-white transition ${
                                  result.vaccine_guidance.summary_banner_severity === "priority"
                                    ? "bg-rose-700 hover:bg-rose-800"
                                    : "bg-amber-800 hover:bg-amber-900"
                                }`}
                              >
                                Ver vacunas y seguridad →
                              </button>
                            </div>
                          )}

                        {viewMode === "professional" ? (
                          <>
                            <ClinicalBriefCard
                              data={result}
                              agreedPlan={agreedPlan}
                              journalEntries={journalEntries}
                              localHospitalLabs={isHospitalMode ? localHospitalLabs : undefined}
                              isProActive={isProActive}
                              proBranding={proBranding}
                              onPrintClinicalDossier={() => handlePrintTemplate("clinical_dossier")}
                              onOpenProModal={IS_NATIVE_SHELL ? undefined : handleOpenProModal}
                              onOpenOptimizer={() => setOptimizerLaunchTick((t) => t + 1)}
                              optimizerQuotaLabelEs={
                                IS_NATIVE_SHELL
                                  ? null
                                  : isProActive
                                    ? `${formatProPlanLabelEs(proLicense?.verified?.plan)} · Ilimitado`
                                    : isHospitalMode
                                      ? "Modo Hospitalario · Ilimitado"
                                      : isCurrentRunPreset
                                        ? "Ejemplo gratuito · no consume cuota"
                                        : `${getRemainingFreeOptimizerRuns(optimizerQuota)}/${FREE_ANON_OPTIMIZER_RUNS} resoluciones complejas gratis este mes`
                              }
                            />
                            {isHospitalMode && result.hospital_safety && (
                              <HospitalSafetyPanel
                                assessment={result.hospital_safety}
                                longitudinalDelta={result.longitudinal_delta}
                                onResetRoundComparison={() => {
                                  try {
                                    window.sessionStorage.removeItem("pascal_prev_round_ctx_v1");
                                  } catch {
                                    // Ignore
                                  }
                                  setResult((prev) =>
                                    prev ? { ...prev, longitudinal_delta: null } : prev,
                                  );
                                }}
                                localHospitalLabs={localHospitalLabs}
                                existingPlanLabs={agreedPlan?.follow_up_labs || []}
                                selectedDecisionIds={(agreedPlan?.decisions || []).map(
                                  (d) => d.option_id,
                                )}
                                onToggleStructuredOption={handleToggleHospitalStructuredOption}
                                onAddMonitoringCueToPlan={handleAddHospitalMonitoringCueToPlan}
                                onJumpToExam={(examId) => {
                                  setExamsSubTab("labs");
                                  setHighlightedExamId(examId);
                                  jumpToModule("exams");
                                }}
                              />
                            )}
                            <ActionPlanBuilder
                              data={result}
                              isHospitalMode={isHospitalMode}
                              agreedPlan={agreedPlan}
                              onChangePlan={setAgreedPlan}
                              externalConditionLines={externalConditionLines}
                              pascalDxDiseaseId={pascalDxBanner?.diseaseId || null}
                              pascalDxDiseaseNameEs={pascalDxBanner?.diseaseNameEs || null}
                              isProActive={isProActive}
                              isCurrentRunPreset={isCurrentRunPreset}
                              externalOptimizerLaunchTick={optimizerLaunchTick}
                              onOpenProModal={handleOpenProModal}
                              onOpenPgxModal={handleOpenPgxModal}
                              extraPosologyRefs={extraPosologyRefs}
                              onAddExtraPosologyRef={(ref) =>
                                setExtraPosologyRefs((prev) => ({
                                  ...prev,
                                  [ref.inn_en.toLowerCase()]: ref,
                                }))
                              }
                              onApplyPlanSwapToAnalysis={({
                                addDrugName,
                                replaceDrugName,
                                batchMutations,
                                nextPlan,
                                sourceLabel,
                                appliedBundle,
                              }) => {
                                const prevPlanSnap = agreedPlan;
                                setAgreedPlan(nextPlan);
                                handleIntegrateExploratoryDrugs(
                                  addDrugName ? [addDrugName] : [],
                                  {
                                    runImmediately: true,
                                    replaceMedication: replaceDrugName,
                                    batchMutations,
                                    sourceLabel,
                                    appliedBundle: appliedBundle ?? null,
                                    prevAgreedPlanSnapshot: prevPlanSnap,
                                    returnModule: "summary",
                                  },
                                );
                              }}
                              onGraphBundleApplied={(bundle, sourceLabel) => {
                                setAppliedPlanOnlyBundle({
                                  bundle,
                                  baselineMedications: [...medications],
                                  sourceLabel,
                                });
                              }}
                              scheduleConfig={effectiveScheduleConfig}
                              returnShareUrl={caregiverShareUrl}
                              onPrintAgreedPlan={() => handlePrintTemplate("agreed_plan")}
                              onPrintAdjustedPillbox={() => handlePrintTemplate("fridge_pillbox")}
                              onJumpToGuidelines={() => jumpToModule("guidelines")}
                              onJumpToSchedule={() => jumpToModule("schedule")}
                            />
                          </>
                        ) : viewMode === "caregiver" ? (
                          <>
                            <BeforeFirstDoseCard
                              beforeFirstDose={result.before_first_dose}
                              duplicateAlerts={result.duplicate_alerts}
                              allergyAlerts={result.allergy_alerts}
                              viewMode={viewMode}
                            />
                            {result.friendly_guide && (
                              <PascalFriendlyGuideCard
                                guide={result.friendly_guide}
                                viewMode={viewMode}
                                drivingSafety={result.driving_safety}
                                pediatricLiquidAlerts={result.pediatric_liquid_alerts}
                                comboExpansions={result.combo_expansions_es}
                                unresolvedInputs={result.unresolved_inputs}
                                dataConfidence={result.data_confidence}
                                isChildUnder12={isChildUnder12}
                                isStale={isStale}
                                onPrintConsultation={() => handlePrintTemplate("consultation")}
                              />
                            )}
                            {promoteCaregiverAcb && result.anticholinergic_burden && (
                              <section className="rounded-2xl border-2 border-rose-300 bg-rose-50/90 p-4 shadow-xs">
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <div className="flex items-center gap-2 text-sm font-bold text-rose-950">
                                    <Brain className="h-4 w-4 text-rose-800" aria-hidden="true" />
                                    Riesgo acumulado de sueño, confusión o caídas en casa
                                  </div>
                                  <span className="rounded-full bg-rose-800 px-2.5 py-0.5 text-xs font-bold text-white">
                                    ACB = {result.anticholinergic_burden.total_acb_score} ·{" "}
                                    {result.anticholinergic_burden.sedative_count}{" "}
                                    {result.anticholinergic_burden.sedative_count === 1 ? "sedante" : "sedantes"}
                                  </span>
                                </div>
                                <p className="mt-2 text-xs leading-relaxed text-slate-800">
                                  {result.anticholinergic_burden.patient_summary_es}
                                </p>
                                <div className="mt-2 flex flex-wrap gap-1.5">
                                  {result.anticholinergic_burden.items.map((it) => (
                                    <span
                                      key={it.drug_inn_en}
                                      className="rounded-lg bg-white px-2.5 py-1 text-[11px] font-semibold text-rose-950 ring-1 ring-rose-300"
                                    >
                                      {it.drug_inn_es}
                                      {it.acb_score > 0 ? ` (ACB ${it.acb_score})` : ""}
                                      {it.is_sedative ? " · Sedante" : ""}
                                    </span>
                                  ))}
                                </div>
                              </section>
                            )}
                          </>
                        ) : result.friendly_guide ? (
                          <PascalFriendlyGuideCard
                            guide={result.friendly_guide}
                            viewMode={viewMode}
                            allergyAlerts={result.allergy_alerts}
                            duplicateAlerts={result.duplicate_alerts}
                            drivingSafety={result.driving_safety}
                            pediatricLiquidAlerts={result.pediatric_liquid_alerts}
                            comboExpansions={result.combo_expansions_es}
                            unresolvedInputs={result.unresolved_inputs}
                            dataConfidence={result.data_confidence}
                            isChildUnder12={isChildUnder12}
                            isStale={isStale}
                            onPrintConsultation={() => handlePrintTemplate("consultation")}
                          />
                        ) : (
                          <PriorityBanner
                            data={result}
                            viewMode={viewMode}
                            isStale={isStale}
                            onPrintConsultation={() => handlePrintTemplate("consultation")}
                          />
                        )}

                        {/* Calm 3-Lens Categorical Organ Care Map for Patient & Caregiver (Zero 0-100 scores · No-SaMD) */}
                        {viewMode !== "professional" && result.organ_load_profile && (
                          <OrganCareMapCard
                            profile={result.organ_load_profile}
                            viewMode={viewMode}
                            hideElevatedCnsCard={promoteCaregiverAcb}
                            onJumpToExam={(examId) => {
                              setExamsSubTab("labs");
                              setHighlightedExamId(examId);
                              jumpToModule("exams");
                            }}
                            onSelectDrug={(inn) => jumpToDrug(inn)}
                          />
                        )}

                        {/* Patient & Caregiver Alarms and Reminders Module directly inside the Summary! */}
                        {viewMode !== "professional" && effectiveDailySchedule && (
                          <MedicationAlarmsCard
                            schedule={effectiveDailySchedule}
                            scheduleConfig={effectiveScheduleConfig}
                            interactions={result.interactions}
                            posologyReferences={result.posology_references}
                            alarmPrefs={alarmPrefs}
                            takenMap={takenTodayMap}
                            profileKey={activeProfileKey}
                            isSafetyHoldActive={isSafetyHoldActive}
                            onChangeScheduleConfig={handleChangeScheduleConfig}
                            onChangeAlarmPrefs={handleChangeAlarmPrefs}
                          />
                        )}

                        {/* Fast Visual Directory: Jump straight to ANY individual medication OR module in 1 tap */}
                        <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="text-xs font-bold text-slate-900">
                              ¿Qué quieres revisar ahora? (acceso directo por medicamento o módulo)
                            </div>
                            {result.drugs.length >= 5 && (
                              <div
                                className="inline-flex rounded-lg bg-slate-100 p-0.5 ring-1 ring-slate-200"
                                role="tablist"
                                aria-label="Agrupación de medicamentos"
                              >
                                <button
                                  type="button"
                                  role="tab"
                                  aria-selected={drugDirGroupMode === "domain"}
                                  onClick={() => setDrugDirGroupMode("domain")}
                                  className={`rounded-md px-2 py-0.5 text-[10.5px] font-bold transition ${
                                    drugDirGroupMode === "domain"
                                      ? "bg-teal-800 text-white shadow-2xs"
                                      : "text-slate-700 hover:bg-white"
                                  }`}
                                >
                                  Por función / cuidado
                                </button>
                                <button
                                  type="button"
                                  role="tab"
                                  aria-selected={drugDirGroupMode === "priority"}
                                  onClick={() => setDrugDirGroupMode("priority")}
                                  className={`rounded-md px-2 py-0.5 text-[10.5px] font-bold transition ${
                                    drugDirGroupMode === "priority"
                                      ? "bg-teal-800 text-white shadow-2xs"
                                      : "text-slate-700 hover:bg-white"
                                  }`}
                                >
                                  Por prioridad
                                </button>
                              </div>
                            )}
                          </div>

                          {/* 1-tap per-medication pills (grouped by 12 non-stigmatizing domains when >=5 meds) */}
                          <div className="space-y-2">
                            <span className="block text-[11px] font-semibold text-slate-500">
                              Ver ficha individual por medicamento:
                            </span>
                            {result.drugs.length >= 5 && drugDirGroupMode === "domain" ? (
                              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                                {(() => {
                                  const groups = new Map<
                                    string,
                                    { label: string; color: string; items: typeof result.drugs }
                                  >();
                                  for (const ds of result.drugs) {
                                    const domId = ds.drug.clinical_domain_id || "general";
                                    const domLabel =
                                      ds.drug.clinical_domain_label_es || "Otros tratamientos";
                                    const domColor = ds.drug.clinical_domain_color || "slate";
                                    const bucket = groups.get(domId) || {
                                      label: domLabel,
                                      color: domColor,
                                      items: [],
                                    };
                                    bucket.items.push(ds);
                                    groups.set(domId, bucket);
                                  }
                                  const dotClassByColor: Record<string, string> = {
                                    rose: "bg-rose-500",
                                    teal: "bg-teal-600",
                                    amber: "bg-amber-500",
                                    sky: "bg-sky-500",
                                    orange: "bg-orange-500",
                                    indigo: "bg-indigo-600",
                                    emerald: "bg-emerald-600",
                                    violet: "bg-violet-600",
                                    cyan: "bg-cyan-600",
                                    pink: "bg-pink-500",
                                    slate: "bg-slate-500",
                                    blue: "bg-blue-600",
                                  };
                                  return Array.from(groups.entries()).map(([domId, g]) => (
                                    <div
                                      key={`dir-dom-${domId}`}
                                      className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-2.5 space-y-1.5"
                                    >
                                      <div className="flex items-center gap-1.5 text-[11px] font-extrabold text-slate-800">
                                        <span
                                          className={`h-2 w-2 rounded-full ${dotClassByColor[g.color] || "bg-slate-500"}`}
                                          aria-hidden="true"
                                        />
                                        <span>{g.label}</span>
                                        <span className="font-semibold text-slate-500">
                                          ({g.items.length})
                                        </span>
                                      </div>
                                      <div className="flex flex-wrap gap-1.5">
                                        {g.items.map((ds) => {
                                          const dot =
                                            ds.vigilance_level === "priority"
                                              ? "bg-rose-600"
                                              : ds.vigilance_level === "moderate" ||
                                                  ds.vigilance_level === "incomplete"
                                                ? "bg-amber-500"
                                                : "bg-emerald-600";
                                          return (
                                            <button
                                              key={`quick-${ds.drug.inn_en}`}
                                              type="button"
                                              title={ds.drug.multi_indication_hint_es || undefined}
                                              onClick={() => jumpToDrug(ds.drug.inn_en)}
                                              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-bold text-slate-900 transition hover:border-teal-500 hover:bg-teal-50/70"
                                            >
                                              <span
                                                className={`h-2 w-2 rounded-full ${dot}`}
                                                aria-hidden="true"
                                              />
                                              <span>{ds.drug.inn_es.split(" (")[0]}</span>
                                              {ds.drug.raw_dose_text && (
                                                <span className="font-mono-code text-[10px] font-normal text-slate-500">
                                                  {ds.drug.raw_dose_text}
                                                </span>
                                              )}
                                            </button>
                                          );
                                        })}
                                      </div>
                                    </div>
                                  ));
                                })()}
                              </div>
                            ) : (
                              <div className="flex flex-wrap gap-1.5">
                                {result.drugs.map((ds) => {
                                  const dot =
                                    ds.vigilance_level === "priority"
                                      ? "bg-rose-600"
                                      : ds.vigilance_level === "moderate" ||
                                          ds.vigilance_level === "incomplete"
                                        ? "bg-amber-500"
                                        : "bg-emerald-600";
                                  return (
                                    <button
                                      key={`quick-${ds.drug.inn_en}`}
                                      type="button"
                                      title={ds.drug.multi_indication_hint_es || undefined}
                                      onClick={() => jumpToDrug(ds.drug.inn_en)}
                                      className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold text-slate-900 transition hover:border-teal-500 hover:bg-teal-50/70"
                                    >
                                      <span className={`h-2 w-2 rounded-full ${dot}`} aria-hidden="true" />
                                      <span>{ds.drug.inn_es}</span>
                                      {ds.drug.raw_dose_text && (
                                        <span className="font-mono-code text-[10px] font-normal text-slate-500">
                                          {ds.drug.raw_dose_text}
                                        </span>
                                      )}
                                    </button>
                                  );
                                })}
                              </div>
                            )}
                          </div>

                          {/* Quick Module Cards (Guidelines card ONLY in Professional lens!) */}
                          <div
                            className={`grid gap-2 border-t border-slate-100 pt-3 sm:grid-cols-2 ${
                              viewMode === "professional" ? "lg:grid-cols-5" : "lg:grid-cols-4"
                            }`}
                          >
                            <button
                              type="button"
                              onClick={() => jumpToModule("schedule")}
                              className="flex items-start gap-2.5 rounded-xl border border-teal-200 bg-teal-50/60 p-3 text-left transition hover:bg-teal-100/70"
                            >
                              <CalendarRange className="mt-0.5 h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
                              <div>
                                <div className="text-xs font-bold text-teal-950">{t.modules.cardScheduleTitle}</div>
                                <div className="mt-0.5 text-[11px] text-slate-700">
                                  {t.modules.cardScheduleDesc}
                                </div>
                              </div>
                            </button>

                            <button
                              type="button"
                              onClick={() => jumpToModule("interactions")}
                              className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/60 p-3 text-left transition hover:bg-amber-100/70"
                            >
                              <GitCompareArrows className="mt-0.5 h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
                              <div>
                                <div className="text-xs font-bold text-amber-950">
                                  {t.modules.cardInteractionsTitle} ({interactionCount})
                                </div>
                                <div className="mt-0.5 text-[11px] text-slate-700">
                                  {viewMode === "professional"
                                    ? t.modules.cardInteractionsDesc
                                    : t.modules.cardInteractionsDescPatient}
                                </div>
                              </div>
                            </button>

                            {viewMode === "professional" && (
                              <button
                                type="button"
                                onClick={() => jumpToModule("guidelines")}
                                className="flex items-start gap-2.5 rounded-xl border border-indigo-200 bg-indigo-50/70 p-3 text-left transition hover:bg-indigo-100/80"
                              >
                                <BookOpenCheck className="mt-0.5 h-4 w-4 shrink-0 text-indigo-800" aria-hidden="true" />
                                <div>
                                  <div className="text-xs font-bold text-indigo-950">
                                    {t.modules.cardGuidelinesTitle} ({clinicalGuidelinesList.length})
                                  </div>
                                  <div className="mt-0.5 text-[11px] text-slate-700">
                                    {t.modules.cardGuidelinesDescPro}
                                  </div>
                                </div>
                              </button>
                            )}

                            <button
                              type="button"
                              onClick={() => jumpToModule("exams")}
                              className="flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50/60 p-3 text-left transition hover:bg-emerald-100/70"
                            >
                              <FlaskConical className="mt-0.5 h-4 w-4 shrink-0 text-emerald-800" aria-hidden="true" />
                              <div>
                                <div className="text-xs font-bold text-emerald-950">
                                  {viewMode === "professional"
                                    ? `${t.modules.cardExamsProTitle} (${labExamsList.length})`
                                    : `${t.modules.cardExamsTitle} (${labExamsList.length})`}
                                </div>
                                <div className="mt-0.5 text-[11px] text-slate-700">
                                  {viewMode === "professional"
                                    ? t.modules.cardExamsProDesc
                                    : t.modules.cardExamsDesc}
                                </div>
                              </div>
                            </button>

                            <button
                              type="button"
                              onClick={() => jumpToModule("symptoms")}
                              className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50/50 p-3 text-left transition hover:bg-rose-100/60"
                            >
                              <Activity className="mt-0.5 h-4 w-4 shrink-0 text-rose-800" aria-hidden="true" />
                              <div>
                                <div className="text-xs font-bold text-rose-950">{t.modules.cardSymptomsTitle}</div>
                                <div className="mt-0.5 text-[11px] text-slate-700">
                                  {t.modules.cardSymptomsDesc}
                                </div>
                              </div>
                            </button>
                          </div>
                        </section>
                      </div>
                    )}

                    {/* MODULE 2: PER-MEDICATION FOCUSED EXPLORER ("Por medicamento") */}
                    {activeModule === "by_drug" && (
                      <PerDrugExplorer
                        data={result}
                        viewMode={viewMode}
                        selectedInnEn={selectedDrugInnEn}
                        onSelectInnEn={setSelectedDrugInnEn}
                        scheduleConfig={schedulePrintConfig}
                        onJumpToSchedule={() => jumpToModule("schedule")}
                        onJumpToInteractions={() => jumpToModule("interactions")}
                        onOpenMonograph={setMonographQuery}
                        onEnterPgxGene={(gene) => handleOpenPgxModal("guided", gene)}
                      />
                    )}

                    {/* MODULE 3: VISUAL PILLBOX + WEEKLY CALENDAR + PRINT/SHARE HANDOFF */}
                    {activeModule === "schedule" && effectiveResultForSchedule && (
                      <div className="space-y-4">
                        <DailyPillboxSchedule
                          schedule={effectiveDailySchedule}
                          viewMode={viewMode}
                          isChildUnder12={isChildUnder12}
                          fullData={effectiveResultForSchedule}
                          analyzedAt={analyzedAt}
                          scheduleConfig={effectiveScheduleConfig}
                          onChangeScheduleConfig={handleChangeScheduleConfig}
                          onPrintFridgeSheet={() => handlePrintTemplate("fridge_pillbox")}
                          caregiverShareUrl={caregiverShareUrl}
                          pinProtected={sharePin.trim().length >= 4}
                          profileKey={activeProfileId || "default"}
                          proBranding={proBranding}
                          isProActive={isProActive}
                        />
                        <PrintableReport
                          data={effectiveResultForSchedule}
                          viewMode={viewMode}
                          isStale={isStale}
                          proShareUrl={proShareUrl}
                          caregiverShareUrl={caregiverShareUrl}
                          sharePin={sharePin}
                          onSharePinChange={setSharePin}
                          hasAgreedPlan={hasAgreedPlan}
                          hasUnackedCritical={hasUnackedCriticalPosology}
                          scheduleConfig={effectiveScheduleConfig}
                          onPrintTemplate={handlePrintTemplate}
                        />
                      </div>
                    )}

                    {/* MODULE 4: INTERACTIONS, COHERENCE & METABOLIC MAP */}
                    {activeModule === "interactions" && (
                      <div className="space-y-4">
                        <InteractionPanel
                          interactions={result.interactions}
                          exposureAlerts={result.exposure_alerts}
                          faersPairs={result.faers_co_reported_pairs}
                          drugsCount={result.drugs.length}
                          unresolvedCount={result.unresolved_inputs.length}
                          hasPartialCoverage={result.drugs.some((d) => d.data_coverage === "partial_live_only")}
                          viewMode={viewMode}
                        />
                        <RegimenMapCard
                          coherence={result.regimen_coherence}
                          anticholinergicBurden={result.anticholinergic_burden}
                          hideAcb={isPediatric}
                          familyComparisons={result.family_comparisons}
                          graphInsights={result.graph_insights}
                          currentMedications={medications}
                          maxMedications={maxMedications}
                          onIntegrateFamilyDrugs={(drugsToAdd, opts) =>
                            handleIntegrateExploratoryDrugs(drugsToAdd, {
                              ...opts,
                              sourceLabel: "Comparador de familia",
                            })
                          }
                          ribefSubregionNote={result.country_context.ribef_subregion_note_es}
                          viewMode={viewMode}
                        />
                        <PathwayDiagram
                          pathways={result.pathway_map}
                          phenoconversions={result.phenoconversions}
                          viewMode={viewMode}
                        />
                      </div>
                    )}

                    {/* MODULE 5: CLINICAL GUIDELINES, DRUG MATCH MATRIX & TREATMENT LINES (PROFESSIONAL LENS ONLY!) */}
                    {activeModule === "guidelines" && viewMode === "professional" && (
                      <ClinicalGuidelinesPanel
                        matchedGuidelines={clinicalGuidelinesList}
                        drugGuidelineMatches={drugGuidelineMatchesList}
                        activeDrugsSummary={result.drugs
                          .filter((d) => !d.drug.is_paused_by_md && d.drug.resolved)
                          .map((d) => ({
                            inn_en: d.drug.inn_en,
                            inn_es: d.drug.inn_es,
                            input_query: d.drug.input_query,
                          }))}
                        currentMedications={medications}
                        maxMedications={maxMedications}
                        viewMode={viewMode}
                        defaultCountryIso2={result.country_context.iso2}
                        defaultCountryNameEs={result.country_context.country_name_es}
                        onTestAlternativeDrug={handleQuickTestDrug}
                        onIntegrateExploratoryDrugs={handleIntegrateExploratoryDrugs}
                        onJumpToExam={(examId) => {
                          setExamsSubTab("labs");
                          setHighlightedExamId(examId);
                          jumpToModule("exams");
                        }}
                      />
                    )}

                    {/* MODULE 6: DUAL-LENS EXAMS & VACCINES (ZERO-OVERLOAD 2-PILL SWITCHER · NO-SaMD) */}
                    {activeModule === "exams" && (
                      <div id="pascal-lab-exams-anchor" className="space-y-4">
                        <div
                          role="tablist"
                          aria-label="Submódulos de exámenes y vacunas"
                          className="inline-flex w-full flex-wrap gap-1.5 rounded-2xl border border-slate-200 bg-white p-1.5 shadow-2xs sm:w-auto"
                        >
                          <button
                            type="button"
                            role="tab"
                            aria-selected={examsSubTab === "labs"}
                            onClick={() => setExamsSubTab("labs")}
                            className={`inline-flex min-h-[40px] flex-1 items-center justify-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-extrabold transition sm:flex-none ${
                              examsSubTab === "labs"
                                ? "bg-teal-800 text-white shadow-xs"
                                : "text-slate-700 hover:bg-slate-100"
                            }`}
                          >
                            <FlaskConical className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                            Exámenes de laboratorio
                            {labExamsList.length > 0 && (
                              <span
                                className={`rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${
                                  examsSubTab === "labs"
                                    ? "bg-white/20 text-white"
                                    : "bg-slate-200 text-slate-700"
                                }`}
                              >
                                {labExamsList.length}
                              </span>
                            )}
                          </button>

                          <button
                            type="button"
                            role="tab"
                            aria-selected={examsSubTab === "vaccines"}
                            onClick={() => setExamsSubTab("vaccines")}
                            className={`inline-flex min-h-[40px] flex-1 items-center justify-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-extrabold transition sm:flex-none ${
                              examsSubTab === "vaccines"
                                ? "bg-teal-800 text-white shadow-xs"
                                : "text-slate-700 hover:bg-slate-100"
                            }`}
                          >
                            <Syringe className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                            Vacunas y seguridad
                            {result.vaccine_guidance?.has_summary_banner_alert && (
                              <span
                                className={`rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${
                                  examsSubTab === "vaccines"
                                    ? "bg-white/20 text-white"
                                    : result.vaccine_guidance.summary_banner_severity === "priority"
                                      ? "bg-rose-600 text-white"
                                      : "bg-amber-600 text-white"
                                }`}
                              >
                                Alerta
                              </span>
                            )}
                          </button>
                        </div>

                        {examsSubTab === "labs" ? (
                          <LabExamsModule
                            exams={labExamsList}
                            monitoringOrders={result.monitoring_orders}
                            viewMode={viewMode}
                            highlightedExamId={highlightedExamId}
                          />
                        ) : result.vaccine_guidance ? (
                          <VaccinesGuidancePanel
                            guidance={result.vaccine_guidance}
                            viewMode={viewMode}
                          />
                        ) : (
                          <div className="rounded-2xl border border-slate-200 bg-white p-5 text-xs text-slate-600">
                            Actualiza el análisis para cargar la orientación vacunal para tu esquema y país.
                          </div>
                        )}
                      </div>
                    )}

                    {/* MODULE 6: PASSIVE SYMPTOM CHECKER & HOME SYMPTOM COMPASS */}
                    {activeModule === "symptoms" && (
                      <div className="space-y-4">
                        <PassiveAdrChecker
                          medications={result.drugs.map((d) => d.drug.inn_es)}
                          profile={result.profile_echo}
                          initialAssessment={result.passive_adr_assessment ?? null}
                          emergencyNumber={result.country_context.emergency_number_es}
                          adrPortalName={result.country_context.adr_portal_name_es}
                          adrPortalUrl={result.country_context.adr_portal_url}
                          viewMode={viewMode}
                        />
                        <HomeSymptomTriage
                          correlations={result.symptom_correlations}
                          triageItems={result.symptom_triage}
                          emergencyNumber={result.country_context.emergency_number_es}
                          adrPortalName={result.country_context.adr_portal_name_es}
                          adrPortalUrl={result.country_context.adr_portal_url}
                          medicationsList={result.drugs.map((d) => d.drug.inn_es)}
                          viewMode={viewMode}
                          profileKey={activeProfileId || "default"}
                          onJournalChange={setJournalEntries}
                        />
                      </div>
                    )}
                  </div>
                </ErrorBoundary>
              );
            })()}
          </div>
        </main>

        <Footer countryIso2={profile.country_iso2} viewMode={viewMode} />

        {/* Mobile Sticky Bottom Action / Navigation Bar (< 640px) */}
        {(medications.length > 0 || result) && (
          <div
            className={`no-print fixed inset-x-0 z-30 border-t border-slate-200/90 bg-white/95 px-2.5 pt-2 shadow-[0_-4px_20px_-6px_rgba(15,23,42,0.18)] backdrop-blur-md sm:hidden ${
              IS_NATIVE_SHELL
                ? "bottom-[calc(3.65rem+env(safe-area-inset-bottom))] pb-2"
                : "bottom-0 pb-safe"
            }`}
          >
            {medications.length > 0 && (!result || isStale) ? (
              <button
                type="button"
                disabled={loading}
                onClick={() =>
                  void runQuery(
                    medications,
                    chronicMedications,
                    stages,
                    prescriptionSources,
                    purposes,
                    doses,
                    prescribers,
                    profile,
                    careContext,
                    true,
                    quickTestDrug,
                  )
                }
                className={`flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-extrabold text-white shadow-sm transition disabled:opacity-50 ${
                  isStale ? "bg-amber-800 hover:bg-amber-900" : "bg-teal-800 hover:bg-teal-900"
                }`}
              >
                  {loading ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                      {t.hero.analyzingBtn}
                    </>
                  ) : (
                    <>
                      <SearchCheck className="h-4 w-4" aria-hidden="true" />
                      {isStale ? t.hero.updateBtn : t.hero.analyzeBtn} ({medications.length}) →
                    </>
                  )}
              </button>
            ) : result ? (
              <MobileDirectionalNav
                viewMode={viewMode}
                isHospitalMode={isHospitalMode}
                activeModule={activeModule}
                onSelectModule={(id) => {
                  setActiveModule(id);
                  setTimeout(() => {
                    resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
                  }, 40);
                }}
                onOpenEmergencyCard={() => setEmergencyCardOpen(true)}
                onToggleLargeText={handleToggleLargeText}
                largeText={largeText}
                onOpenOptimizer={() => setOptimizerLaunchTick((tk) => tk + 1)}
                hasOptimizerConflicts={Boolean(
                  (result.clinical_brief_30s?.tier1_count || 0) > 0 ||
                    (result.clinical_brief_30s?.tier2_count || 0) > 0 ||
                    (result.duplicate_alerts?.length || 0) > 0 ||
                    (result.allergy_alerts?.length || 0) > 0,
                )}
                labels={{
                  summary: t.modules.mobSummary,
                  meds: t.modules.mobMeds,
                  schedule: t.modules.mobSchedule,
                  interactions: t.modules.mobInteractions,
                  guidelines: t.modules.mobGuidelines,
                  exams: t.modules.mobExams,
                  symptoms: t.modules.mobSymptoms,
                }}
              />
            ) : null}
          </div>
        )}
      </div>

      {result && (
        <EmergencyWalletModal
          open={emergencyCardOpen}
          onClose={() => setEmergencyCardOpen(false)}
          data={result}
          profileKey={activeProfileId || "default"}
          scheduleConfig={effectiveScheduleConfig}
          agreedPlan={safeAgreedPlanForShare}
          proShareUrl={proShareUrl}
        />
      )}

      <QuickMonographModal
        query={monographQuery}
        countryIso2={profile.country_iso2}
        viewMode={viewMode}
        onClose={() => setMonographQuery(null)}
      />

      <PgxReportImportModal
        key={`pgx-modal-${pgxModalOpen ? "open" : "closed"}-${pgxModalTab}-${pgxModalGene || "all"}`}
        open={pgxModalOpen}
        onClose={() => setPgxModalOpen(false)}
        viewMode={viewMode}
        medications={medications}
        supportedGenes={supportedGenes}
        existingGenotypes={profile.known_genotypes}
        initialGene={pgxModalGene}
        initialTab={pgxModalTab}
        onApplyGenotypes={handleApplyPgxGenotypes}
      />

      <ProBrandingModal
        open={proModalOpen}
        initialTab={proModalTab}
        proLicense={proLicense}
        onLicenseChange={setProLicense}
        onBrandingChange={setProBranding}
        onClose={() => setProModalOpen(false)}
      />

      {/* Floating status pill during live pre-print final safety verification */}
      {printAuditing && (
        <div
          role="status"
          aria-live="assertive"
          className="no-print fixed right-4 bottom-4 z-50 flex items-center gap-2 rounded-2xl border border-indigo-300 bg-indigo-950 px-4 py-2.5 text-xs font-extrabold text-white shadow-xl"
        >
          <Loader2 className="h-4 w-4 animate-spin text-amber-300" aria-hidden="true" />
          Ejecutando verificación final de interacciones antes de imprimir…
        </div>
      )}

      <PrePrintVerificationModal
        open={Boolean(pendingPrintModal)}
        templateMode={pendingPrintModal?.template || printTemplate}
        audit={pendingPrintModal?.audit || null}
        onCancel={() => setPendingPrintModal(null)}
        onConfirmPrint={handleConfirmPendingPrint}
      />

      {/* Decoupled 1-Page Dedicated Print Sheet (ONLY visible in @media print!) */}
      {effectiveResultForSchedule && (
        <PrintSheetRenderer
          data={effectiveResultForSchedule}
          templateMode={printTemplate}
          analyzedAt={analyzedAt}
          agreedPlan={safeAgreedPlanForShare}
          proQrUrl={proShareUrl}
          caregiverQrUrl={caregiverShareUrl}
          journalEntries={journalEntries}
          scheduleConfig={effectiveScheduleConfig}
          viewMode={viewMode}
          proBranding={proBranding}
          isProActive={isProActive}
          printSafetyAudit={printSafetyAudit}
        />
      )}
    </>
  );
}
