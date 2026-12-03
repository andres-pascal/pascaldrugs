"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  Brain,
  Loader2,
  Lock,
  RefreshCw,
  SearchCheck,
  Sparkles,
} from "lucide-react";
import {
  analyzeMedications,
  getCatalogContext,
  getCountries,
  getRegimens,
} from "@/lib/api";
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
import { buildDefaultPrintableScheduleConfig } from "@/lib/schedulePrintUtils";
import type {
  AgeBand,
  AgreedActionPlan,
  AnalyzeResponse,
  BiogeogGroupOption,
  CareContextInput,
  CountryOption,
  IndicationOption,
  LocalFamilyProfile,
  MedicationCaseItem,
  ObservedSymptomOption,
  PatientProfileInput,
  PrescriptionSource,
  PresetRegimen,
  PrintableScheduleConfig,
  PrintTemplateMode,
  QuickEverydayScenario,
  SupportedGeneOption,
  SymptomJournalEntry,
  TreatmentStage,
  ViewMode,
} from "@/lib/types";
import { ActionPlanBuilder } from "@/components/ActionPlanBuilder";
import { AgreedPlanBanner } from "@/components/AgreedPlanBanner";
import { BeforeFirstDoseCard } from "@/components/BeforeFirstDoseCard";
import { CareContextForm } from "@/components/CareContextForm";
import { ClinicalBriefCard } from "@/components/ClinicalBriefCard";
import { DailyPillboxSchedule } from "@/components/DailyPillboxSchedule";
import { DrugCard } from "@/components/DrugCard";
import { DrugSearchInput } from "@/components/DrugSearchInput";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { HomeSymptomTriage } from "@/components/HomeSymptomTriage";
import { InteractionPanel } from "@/components/InteractionPanel";
import { PascalCompanion } from "@/components/PascalCompanion";
import { PascalFriendlyGuideCard } from "@/components/PascalFriendlyGuideCard";
import { PassiveAdrChecker } from "@/components/PassiveAdrChecker";
import { PathwayDiagram } from "@/components/PathwayDiagram";
import { PrintSheetRenderer } from "@/components/PrintSheetRenderer";
import { PrintableReport } from "@/components/PrintableReport";
import { PriorityBanner } from "@/components/PriorityBanner";
import { ProfileForm } from "@/components/ProfileForm";
import { RegimenMapCard } from "@/components/RegimenMapCard";

const PROFILES_STORAGE_KEY = "pascal_caregiver_profiles_v2";
const LEGACY_CABINET_KEY = "pascal_local_cabinet_v1";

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
      "Los porcentajes reflejan estimaciones poblacionales del grupo ClinPGx 'Latino', no un genotipo individual.",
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
      "Se utiliza el grupo biogeográfico ClinPGx 'European' como referencia poblacional.",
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
  const [viewMode, setViewMode] = useState<ViewMode>("patient");
  const [medications, setMedications] = useState<string[]>([]);
  const [chronicMedications, setChronicMedications] = useState<string[]>([]);
  const [stages, setStages] = useState<Record<string, TreatmentStage>>({});
  const [prescriptionSources, setPrescriptionSources] = useState<
    Record<string, PrescriptionSource>
  >({});
  const [purposes, setPurposes] = useState<Record<string, string>>({});
  const [doses, setDoses] = useState<Record<string, string>>({});
  const [prescribers, setPrescribers] = useState<Record<string, string>>({});
  const [quickTestDrug, setQuickTestDrug] = useState<string | null>(null);
  const [profile, setProfile] = useState<PatientProfileInput>(DEFAULT_PROFILE);
  const [careContext, setCareContext] = useState<CareContextInput>(DEFAULT_CARE_CONTEXT);
  const [agreedPlan, setAgreedPlan] = useState<AgreedActionPlan | null>(null);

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
  const [schedulePrintConfig, setSchedulePrintConfig] = useState<PrintableScheduleConfig | null>(null);
  const [countrySourceHint, setCountrySourceHint] = useState<string | null>(null);

  const [savedProfiles, setSavedProfiles] = useState<LocalFamilyProfile[]>([]);
  const [activeProfileId, setActiveProfileId] = useState<string | null>(null);
  const [originHref, setOriginHref] = useState<string>("https://pascal.local/");
  const [compressedCaseToken, setCompressedCaseToken] = useState<string | null>(null);
  const [sharePin, setSharePin] = useState<string>("");
  const [pendingEncryptedHash, setPendingEncryptedHash] = useState<string | null>(null);
  const [unlockPinInput, setUnlockPinInput] = useState<string>("");
  const [unlockPinError, setUnlockPinError] = useState<boolean>(false);

  const activeAbortRef = useRef<AbortController | null>(null);
  const resultsRef = useRef<HTMLDivElement>(null);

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
        quickTestDrug,
        profile,
        careContext,
      }),
    [
      medications,
      chronicMedications,
      stages,
      prescriptionSources,
      purposes,
      doses,
      prescribers,
      quickTestDrug,
      profile,
      careContext,
    ],
  );
  const isStale =
    result !== null && lastAnalyzedSignature !== null && currentSignature !== lastAnalyzedSignature;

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
      agreedPlan,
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
      agreedPlan,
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
    () => buildCaseShareUrl(originHref, caseSnapshot, "caregiver", effectiveCaseToken),
    [originHref, caseSnapshot, effectiveCaseToken],
  );

  const loadMetadata = useCallback(async () => {
    setMetaError(false);
    try {
      const [countryRes, regimenRes, contextRes] = await Promise.all([
        getCountries(),
        getRegimens(),
        getCatalogContext(),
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
  }, []);

  useEffect(() => {
    void loadMetadata();
  }, [loadMetadata]);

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
    ) => {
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
        quickTestDrug: quickDrug,
        profile: profileToUse,
        careContext: careContextToUse,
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
        return {
          name,
          status,
          treatment_stage: stage,
          prescription_source,
          purpose_code: purposesToUse[key] || null,
          dose_text: dosesToUse[key]?.trim() || null,
          prescriber_tag: prescribersToUse[key]?.trim() || null,
        };
      });

      setLoading(true);
      setError(null);
      try {
        const response = await analyzeMedications(
          {
            medications: effectiveMeds,
            chronic_medications: chronicToUse,
            medication_entries: entries,
            care_context: careContextToUse,
            profile: profileToUse,
          },
          controller.signal,
        );
        if (controller.signal.aborted) return;
        setResult(response);
        setSchedulePrintConfig(buildDefaultPrintableScheduleConfig(response.daily_schedule));
        setLastAnalyzedSignature(sig);
        setAnalyzedAt(
          new Date().toLocaleString(response.country_context.locale || "es-ES", {
            dateStyle: "medium",
            timeStyle: "short",
          }),
        );
        if (scrollToResults) {
          setTimeout(() => {
            resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
          }, 120);
        }
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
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

  // Hydrate local family profiles + stateless `#case=` hash fragment (with legacy `?meds=` fallback)
  useEffect(() => {
    setOriginHref(window.location.href);

    // 1. Load local family profiles (migrating v1 cabinet if present)
    try {
      const rawV2 = window.localStorage.getItem(PROFILES_STORAGE_KEY);
      if (rawV2) {
        const parsed = JSON.parse(rawV2) as LocalFamilyProfile[];
        if (Array.isArray(parsed)) setSavedProfiles(parsed.slice(0, 5));
      } else {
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

      if (window.location.hash && window.location.hash.includes("case=")) {
        const decoded = await decodeCaseHash(window.location.hash);
        if (decoded?.needsPin) {
          setPendingEncryptedHash(window.location.hash);
          return;
        }
        if (decoded) {
          if (decoded.role) setViewMode(decoded.role);
          const decStages = decoded.state.stages || {};
          const decSources = decoded.state.prescriptionSources || {};
          const decPrescribers = decoded.state.prescribers || {};
          setMedications(decoded.state.medications);
          setChronicMedications(decoded.state.chronicMedications);
          setStages(decStages);
          setPrescriptionSources(decSources);
          setPurposes(decoded.state.purposes);
          setDoses(decoded.state.doses);
          setPrescribers(decPrescribers);
          setProfile(decoded.state.profile);
          setCareContext(decoded.state.careContext);
          setAgreedPlan(decoded.state.agreedPlan);
          void runQuery(
            decoded.state.medications,
            decoded.state.chronicMedications,
            decStages,
            decSources,
            decoded.state.purposes,
            decoded.state.doses,
            decPrescribers,
            decoded.state.profile,
            decoded.state.careContext,
            true,
            null,
          );
          return;
        }
      }

      // 3. Legacy `?meds=` query-string fallback
      const params = new URLSearchParams(window.location.search);
      const medsParam = params.get("meds");
      const countryParam = params.get("country");
      const ageParam = params.get("age");
      const modeParam = params.get("mode");

      if (modeParam === "professional" || modeParam === "patient" || modeParam === "caregiver") {
        setViewMode(modeParam);
      }
      if (medsParam) {
        const parsedMeds = medsParam
          .split(",")
          .map((m) => m.trim())
          .filter(Boolean)
          .slice(0, 18);
        if (parsedMeds.length > 0) {
          setMedications(parsedMeds);
          setChronicMedications([]);
          setPurposes({});
          setDoses({});
        }
      }
      if (countryParam || ageParam) {
        const nextIso =
          countryParam && /^[A-Za-z]{2}$/.test(countryParam) ? countryParam.toUpperCase() : null;
        setProfile((prev) => ({
          ...prev,
          country_iso2: nextIso ?? prev.country_iso2,
          age_band:
            ageParam && VALID_AGES.includes(ageParam as AgeBand)
              ? (ageParam as AgeBand)
              : prev.age_band,
        }));
        if (nextIso) {
          setCareContext((prev) => ({
            ...prev,
            dinner_style: nextIso === "ES" ? "spain" : "latam",
          }));
          setCountrySourceHint("parámetro de enlace");
        }
      } else {
        // Passive 0%-PHI client-side country inference (saved preference -> IANA timezone -> locale)
        const detected = detectInitialCountry();
        setProfile((prev) => ({
          ...prev,
          country_iso2: detected.iso2,
        }));
        setCareContext((prev) => ({
          ...prev,
          dinner_style: detected.iso2 === "ES" ? "spain" : "latam",
        }));
        setCountrySourceHint(
          detected.source === "saved"
            ? "preferencia guardada en tu navegador"
            : detected.source === "timezone"
              ? "detectado pasivamente por zona horaria local"
              : detected.source === "locale"
                ? "detectado por idioma del navegador"
                : null,
        );
      }
    };
    void hydrate();
  }, [runQuery]);

  // Auto-align dinner_style default & persist device-local country preference when switching country
  const handleProfileChange = (next: PatientProfileInput) => {
    if (next.country_iso2 !== profile.country_iso2) {
      saveCountryPreference(next.country_iso2);
      setCountrySourceHint("seleccionado por ti");
      setCareContext((prev) => ({
        ...prev,
        dinner_style: next.country_iso2 === "ES" ? "spain" : "latam",
      }));
    }
    setProfile(next);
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
    if (!clean || medications.length >= 18) return;
    if (medications.some((m) => m.toLowerCase() === clean.toLowerCase())) return;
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
    setMedications([]);
    setChronicMedications([]);
    setStages({});
    setPrescriptionSources({});
    setPurposes({});
    setDoses({});
    setPrescribers({});
    setQuickTestDrug(null);
    setAgreedPlan(null);
  };

  const persistProfiles = (nextList: LocalFamilyProfile[]) => {
    setSavedProfiles(nextList);
    try {
      window.localStorage.setItem(PROFILES_STORAGE_KEY, JSON.stringify(nextList));
    } catch {
      // Ignore storage quota errors
    }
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
      updated_at: new Date().toISOString(),
    };
    const nextList = [nextItem, ...savedProfiles.filter((p) => p.id !== id)].slice(0, 5);
    persistProfiles(nextList);
    setActiveProfileId(id);
  };

  const handleLoadProfile = (profileId: string) => {
    const found = savedProfiles.find((p) => p.id === profileId);
    if (!found) return;
    setActiveProfileId(found.id);
    setMedications(found.medications);
    setChronicMedications(found.chronic_medications);
    const loadedStages: Record<string, TreatmentStage> = { ...(found.stages || {}) };
    const chrSet = new Set(found.chronic_medications.map((c) => c.toLowerCase()));
    for (const m of found.medications) {
      const k = m.toLowerCase();
      if (!loadedStages[k]) loadedStages[k] = chrSet.has(k) ? "chronic_months" : "to_start";
    }
    setStages(loadedStages);
    setPrescriptionSources(found.prescription_sources || {});
    setPurposes(found.purposes || {});
    setDoses(found.doses || {});
    setPrescribers(found.prescribers || {});
    setQuickTestDrug(null);
    setProfile(found.profile);
    setCareContext((prev) => ({ ...prev, dinner_style: found.dinner_style || "latam" }));
  };

  const handleDeleteProfile = (profileId: string) => {
    const nextList = savedProfiles.filter((p) => p.id !== profileId);
    persistProfiles(nextList);
    if (activeProfileId === profileId) setActiveProfileId(null);
  };

  const handlePurgeLocalData = () => {
    try {
      window.localStorage.removeItem(PROFILES_STORAGE_KEY);
      window.localStorage.removeItem(LEGACY_CABINET_KEY);
      window.localStorage.removeItem("pascal_symptom_journal_v1");
      clearCountryPreference();
    } catch {
      // Ignore storage errors
    }
    setSavedProfiles([]);
    setActiveProfileId(null);
    setJournalEntries([]);
  };

  const handleApplyPreset = (preset: PresetRegimen) => {
    const nextProfile: PatientProfileInput = {
      ...profile,
      age_band: preset.suggested_age_band,
      country_iso2: preset.suggested_country_iso2,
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
      dinner_style: preset.suggested_country_iso2 === "ES" ? "spain" : "latam",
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
    setStages(nextStages);
    setPrescriptionSources(nextSources);
    setPurposes({});
    setDoses({});
    setPrescribers({});
    setQuickTestDrug(null);
    setProfile(nextProfile);
    setCareContext(nextCare);
    setAgreedPlan(null);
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
    const decoded = await decodeCaseHash(pendingEncryptedHash, unlockPinInput.trim());
    if (!decoded || decoded.pinError || decoded.needsPin) {
      setUnlockPinError(true);
      return;
    }
    setPendingEncryptedHash(null);
    setUnlockPinInput("");
    if (decoded.role) setViewMode(decoded.role);
    const decStages = decoded.state.stages || {};
    const decSources = decoded.state.prescriptionSources || {};
    const decPrescribers = decoded.state.prescribers || {};
    setMedications(decoded.state.medications);
    setChronicMedications(decoded.state.chronicMedications);
    setStages(decStages);
    setPrescriptionSources(decSources);
    setPurposes(decoded.state.purposes);
    setDoses(decoded.state.doses);
    setPrescribers(decPrescribers);
    setProfile(decoded.state.profile);
    setCareContext(decoded.state.careContext);
    setAgreedPlan(decoded.state.agreedPlan);
    void runQuery(
      decoded.state.medications,
      decoded.state.chronicMedications,
      decStages,
      decSources,
      decoded.state.purposes,
      decoded.state.doses,
      decPrescribers,
      decoded.state.profile,
      decoded.state.careContext,
      true,
      null,
    );
  };

  const handlePrintTemplate = (template: PrintTemplateMode) => {
    if (isStale || !result) return;
    setPrintTemplate(template);
    setTimeout(() => {
      window.print();
    }, 90);
  };

  const hasAgreedPlan = Boolean(
    agreedPlan &&
      (agreedPlan.decisions.length > 0 ||
        agreedPlan.follow_up_labs.length > 0 ||
        agreedPlan.clinician_note_es.trim().length > 0),
  );

  const heroTitle =
    viewMode === "caregiver"
      ? "Organiza el botiquín familiar, los horarios 24h y qué vigilar antes de dar cada dosis"
      : viewMode === "professional"
        ? "Resumen clínico de 30s: farmacogenómica poblacional, DDGI, conciliación y cierre de ciclo"
        : "Comprende cómo combinan tus medicamentos según tu edad y población";

  const heroSubtitle =
    viewMode === "caregiver"
      ? "Verifica si una receta nueva se cruza con la medicación habitual, detecta cajas repetidas con distinto nombre, arma el pastillero del día y lleva una hoja clara de 1 página a la farmacia o consulta."
      : viewMode === "professional"
        ? "Cruza normalización RxNorm/DCI, dosis, duplicidades, frecuencias ClinPGx/CPIC/DPWG (incluyendo NUDT15, HLA-B, DPYD, VKORC1), fenoconversión Capa 1×2 y señales FAERS 2×2 — con copiado para HCE, nota SEFAC/Dáder y Plan Acordado con QR de retorno."
        : "Ingresa los medicamentos que tomas a diario junto con cualquier tratamiento nuevo (por ejemplo, erradicación de H. pylori). Pascal traduce los datos poblacionales a un lenguaje claro, sin alarmas innecesarias, para conversar con tu médico o farmacéutico.";

  return (
    <>
      <div className="screen-app-shell flex min-h-screen flex-col">
        <Header
          viewMode={viewMode}
          onViewModeChange={setViewMode}
          countryIso2={profile.country_iso2}
          countries={countries}
          onCountryChange={handleHeaderCountryChange}
          countrySourceHint={countrySourceHint}
        />

        <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 pt-6 sm:px-6">
          {/* Hero / Intro — 3-Lens copy + Pascal Fila Brasileiro companion */}
          <section className="no-print rounded-3xl border border-teal-200/80 bg-gradient-to-br from-teal-900 via-teal-800 to-slate-900 p-6 text-white shadow-md sm:p-8">
            <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="max-w-3xl space-y-2.5">
                <div className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-teal-100 ring-1 ring-white/15">
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  {viewMode === "professional"
                    ? "Un mismo caso compartido · CPIC · DPWG · ClinPGx · RxNorm · OpenFDA · CIMA"
                    : "Hola, soy Pascal · Gratis, sin registro y basado en evidencia científica"}
                </div>
                <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{heroTitle}</h1>
                <p className="text-sm leading-relaxed text-teal-50/95">{heroSubtitle}</p>
                {viewMode !== "professional" && (
                  <p className="text-xs text-teal-100/90">
                    Te explico con calma si la combinación es esperada, si conviene preguntar algo más a tu médico, el tiempo habitual y qué pasa con comidas, alcohol o fumar — incluso si algún remedio te lo sugirieron en la farmacia o un conocido.
                  </p>
                )}
              </div>
              {viewMode !== "professional" && (
                <div className="flex shrink-0 flex-row items-center gap-3 sm:flex-col sm:text-center">
                  <PascalCompanion mood="calm" size="lg" className="ring-white/30" />
                  <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] font-semibold text-teal-50 ring-1 ring-white/20">
                    Pascal · Tu acompañante
                  </span>
                </div>
              )}
            </div>
          </section>

          {pendingEncryptedHash && (
            <section className="no-print rounded-2xl border-2 border-teal-500 bg-teal-50 p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-start gap-2.5 text-xs text-teal-950">
                  <Lock className="mt-0.5 h-5 w-5 shrink-0 text-teal-800" aria-hidden="true" />
                  <div>
                    <div className="font-bold">Caso compartido protegido con PIN (cifrado AES-256-GCM)</div>
                    <p className="mt-0.5 text-slate-700">
                      Ingresa el PIN que compartió quien te envió este enlace o QR para descifrar el caso localmente en tu navegador.
                    </p>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <input
                    type="password"
                    value={unlockPinInput}
                    onChange={(e) => setUnlockPinInput(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && void handleUnlockEncryptedHash()}
                    placeholder="Ingresar PIN"
                    aria-label="PIN para descifrar el caso compartido"
                    className="w-36 rounded-lg border border-teal-400 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                  />
                  <button
                    type="button"
                    onClick={() => void handleUnlockEncryptedHash()}
                    className="rounded-lg bg-teal-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-teal-900"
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
            </section>
          )}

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
          <section className="no-print rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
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
                countryIso2={profile.country_iso2}
                viewMode={viewMode}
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
                onPurgeLocalData={handlePurgeLocalData}
              />

              <div className="border-t border-slate-100 pt-5">
                <ProfileForm
                  profile={profile}
                  viewMode={viewMode}
                  onChange={handleProfileChange}
                  countries={countries}
                  biogeogGroups={biogeogGroups}
                  supportedGenes={supportedGenes}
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
                  />
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                <p className="text-xs text-slate-600">
                  Puedes cambiar entre <strong>Para mí</strong>, <strong>Cuidador/a</strong> y{" "}
                  <strong>Profesional</strong> arriba sin volver a ejecutar la consulta.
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
                      {viewMode === "professional"
                        ? "Analizando vías, horarios, CPIC y FAERS…"
                        : "Revisando tus medicamentos, horarios y cuidados…"}
                    </>
                  ) : (
                    <>
                      <SearchCheck className="h-4 w-4" aria-hidden="true" />
                      {isStale ? "Actualizar análisis" : "Analizar esquema"} ({medications.length}{" "}
                      {medications.length === 1 ? "medicamento" : "medicamentos"})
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
              className="no-print sticky top-16 z-20 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-400 bg-amber-100 px-4 py-3 text-xs font-semibold text-amber-950 shadow-md"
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

          {/* Role-Adaptive Results Dashboard */}
          <div ref={resultsRef} id="pascal-results" aria-live="polite">
            {result && (
              <ErrorBoundary>
                <div className={`space-y-6 transition-opacity ${isStale ? "opacity-60" : "opacity-100"}`}>
                  {/* 1. Returned Clinician Agreed Plan pinned at top in Patient & Caregiver views */}
                  {viewMode !== "professional" && (
                    <AgreedPlanBanner
                      plan={agreedPlan}
                      onPrintAgreedPlan={() => handlePrintTemplate("agreed_plan")}
                      onDismiss={() => setAgreedPlan(null)}
                    />
                  )}

                  {/* 2. Lens-Specific Top Priority Layer */}
                  {(() => {
                    const isPediatric = result.profile_echo.age_band === "0-17";
                    const isChildUnder12 =
                      isPediatric &&
                      result.profile_echo.pediatric_sub_band !== "12-17";
                    const promoteCaregiverAcb =
                      viewMode === "caregiver" &&
                      !isPediatric &&
                      Boolean(
                        result.anticholinergic_burden &&
                          (result.anticholinergic_burden.total_acb_score >= 3 ||
                            result.anticholinergic_burden.sedative_count >= 2),
                      );

                    if (viewMode === "professional") {
                      return (
                        <>
                          <ClinicalBriefCard data={result} journalEntries={journalEntries} />
                          {result.friendly_guide && (
                            <PascalFriendlyGuideCard
                              guide={result.friendly_guide}
                              viewMode={viewMode}
                              comboExpansions={result.combo_expansions_es}
                              isChildUnder12={isChildUnder12}
                            />
                          )}
                          <BeforeFirstDoseCard
                            beforeFirstDose={result.before_first_dose}
                            duplicateAlerts={result.duplicate_alerts}
                            allergyAlerts={result.allergy_alerts}
                            viewMode={viewMode}
                          />
                          <ActionPlanBuilder
                            data={result}
                            agreedPlan={agreedPlan}
                            onChangePlan={setAgreedPlan}
                            returnShareUrl={caregiverShareUrl}
                            onPrintAgreedPlan={() => handlePrintTemplate("agreed_plan")}
                          />
                        </>
                      );
                    }

                    if (viewMode === "caregiver") {
                      return (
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
                              comboExpansions={result.combo_expansions_es}
                              unresolvedInputs={result.unresolved_inputs}
                              isChildUnder12={isChildUnder12}
                              isStale={isStale}
                              onPrintConsultation={() => handlePrintTemplate("consultation")}
                            />
                          )}
                          {/* Promoted Passive ADR Checker right under Friendly Guide in Caregiver view! */}
                          <PassiveAdrChecker
                            medications={result.drugs.map((d) => d.drug.inn_es)}
                            profile={result.profile_echo}
                            initialAssessment={result.passive_adr_assessment ?? null}
                            emergencyNumber={result.country_context.emergency_number_es}
                            adrPortalName={result.country_context.adr_portal_name_es}
                            adrPortalUrl={result.country_context.adr_portal_url}
                            viewMode={viewMode}
                          />
                          {/* Promoted Sedative / Fall Risk Card BEFORE Pillbox for Caregivers */}
                          {promoteCaregiverAcb && result.anticholinergic_burden && (
                            <section className="rounded-2xl border-2 border-rose-300 bg-rose-50/90 p-4 shadow-xs">
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <div className="flex items-center gap-2 text-sm font-bold text-rose-950">
                                  <Brain className="h-4 w-4 text-rose-800" aria-hidden="true" />
                                  Riesgo acumulado de sueño, confusión o caídas en casa
                                </div>
                                <span className="rounded-full bg-rose-800 px-2.5 py-0.5 text-xs font-bold text-white">
                                  ACB = {result.anticholinergic_burden.total_acb_score} ·{" "}
                                  {result.anticholinergic_burden.sedative_count} sedantes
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
                          <DailyPillboxSchedule
                            schedule={result.daily_schedule}
                            viewMode={viewMode}
                            isChildUnder12={isChildUnder12}
                            fullData={result}
                            analyzedAt={analyzedAt}
                            scheduleConfig={schedulePrintConfig}
                            onChangeScheduleConfig={setSchedulePrintConfig}
                            onPrintFridgeSheet={() => handlePrintTemplate("fridge_pillbox")}
                          />
                          <HomeSymptomTriage
                            correlations={result.symptom_correlations}
                            triageItems={result.symptom_triage}
                            emergencyNumber={result.country_context.emergency_number_es}
                            adrPortalName={result.country_context.adr_portal_name_es}
                            adrPortalUrl={result.country_context.adr_portal_url}
                            medicationsList={result.drugs.map((d) => d.drug.inn_es)}
                            viewMode={viewMode}
                            onJournalChange={setJournalEntries}
                          />
                        </>
                      );
                    }

                    // Patient Mode ("Para mí"): Single Unified Master Pascal Card (ZERO 3-banner stacking!)
                    return result.friendly_guide ? (
                      <PascalFriendlyGuideCard
                        guide={result.friendly_guide}
                        viewMode={viewMode}
                        allergyAlerts={result.allergy_alerts}
                        duplicateAlerts={result.duplicate_alerts}
                        comboExpansions={result.combo_expansions_es}
                        unresolvedInputs={result.unresolved_inputs}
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
                    );
                  })()}

                  {/* 2A. Passive, Anti-Nocebo Free-Text Discomfort Checker (already promoted above in Caregiver mode!) */}
                  {viewMode !== "caregiver" && (
                    <PassiveAdrChecker
                      medications={result.drugs.map((d) => d.drug.inn_es)}
                      profile={result.profile_echo}
                      initialAssessment={result.passive_adr_assessment ?? null}
                      emergencyNumber={result.country_context.emergency_number_es}
                      adrPortalName={result.country_context.adr_portal_name_es}
                      adrPortalUrl={result.country_context.adr_portal_url}
                      viewMode={viewMode}
                    />
                  )}

                  {/* 2B. Regimen Coherence Map: Synergies, Goals, ACB Burden (hidden in <18!), Family Comparator, SADMANS & SDM Tapering */}
                  <RegimenMapCard
                    coherence={result.regimen_coherence}
                    anticholinergicBurden={result.anticholinergic_burden}
                    hideAcb={
                      result.profile_echo.age_band === "0-17" ||
                      (viewMode === "caregiver" &&
                        Boolean(
                          result.anticholinergic_burden &&
                            (result.anticholinergic_burden.total_acb_score >= 3 ||
                              result.anticholinergic_burden.sedative_count >= 2),
                        ))
                    }
                    familyComparisons={result.family_comparisons}
                    ribefSubregionNote={result.country_context.ribef_subregion_note_es}
                    viewMode={viewMode}
                  />

                  {/* 3. Concomitant Interactions & Everyday Exposures */}
                  <InteractionPanel
                    interactions={result.interactions}
                    exposureAlerts={result.exposure_alerts}
                    faersPairs={result.faers_co_reported_pairs}
                    drugsCount={result.drugs.length}
                    unresolvedCount={result.unresolved_inputs.length}
                    hasPartialCoverage={result.drugs.some((d) => d.data_coverage === "partial_live_only")}
                    viewMode={viewMode}
                  />

                  {/* 4. Schedule & Symptom Compass in Patient / Professional lenses */}
                  {viewMode === "patient" && (
                    <>
                      <DailyPillboxSchedule
                        schedule={result.daily_schedule}
                        viewMode={viewMode}
                        isChildUnder12={
                          result.profile_echo.age_band === "0-17" &&
                          result.profile_echo.pediatric_sub_band !== "12-17"
                        }
                        fullData={result}
                        analyzedAt={analyzedAt}
                        scheduleConfig={schedulePrintConfig}
                        onChangeScheduleConfig={setSchedulePrintConfig}
                        onPrintFridgeSheet={() => handlePrintTemplate("fridge_pillbox")}
                      />
                      <HomeSymptomTriage
                        correlations={result.symptom_correlations}
                        triageItems={result.symptom_triage}
                        emergencyNumber={result.country_context.emergency_number_es}
                        adrPortalName={result.country_context.adr_portal_name_es}
                        adrPortalUrl={result.country_context.adr_portal_url}
                        medicationsList={result.drugs.map((d) => d.drug.inn_es)}
                        viewMode={viewMode}
                        onJournalChange={setJournalEntries}
                      />
                    </>
                  )}

                  {viewMode === "professional" && (
                    <>
                      <PathwayDiagram
                        pathways={result.pathway_map}
                        phenoconversions={result.phenoconversions}
                        viewMode={viewMode}
                      />
                      {result.symptom_correlations.length > 0 && (
                        <HomeSymptomTriage
                          correlations={result.symptom_correlations}
                          triageItems={result.symptom_triage}
                          emergencyNumber={result.country_context.emergency_number_es}
                          adrPortalName={result.country_context.adr_portal_name_es}
                          adrPortalUrl={result.country_context.adr_portal_url}
                          medicationsList={result.drugs.map((d) => d.drug.inn_es)}
                          viewMode={viewMode}
                          onJournalChange={setJournalEntries}
                        />
                      )}
                    </>
                  )}

                  {/* 5. Individual Drug Cards */}
                  <section className="space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h2 className="text-base font-bold text-slate-900">
                        Vigilancia individual por medicamento ({result.drugs.length})
                      </h2>
                      <span className="text-xs text-slate-600">
                        Ordenados desde prioridad de acción hacia seguimiento habitual
                      </span>
                    </div>
                    <div className="space-y-4">
                      {result.drugs.map((item) => (
                        <DrugCard
                          key={item.drug.inn_en}
                          item={item}
                          viewMode={viewMode}
                          countryLocale={result.country_context.locale || "es-ES"}
                        />
                      ))}
                    </div>
                  </section>

                  {/* 6. Pathway diagram at bottom for Patient/Caregiver or Schedule for Professional */}
                  {viewMode === "patient" && (
                    <PathwayDiagram
                      pathways={result.pathway_map}
                      phenoconversions={result.phenoconversions}
                      viewMode={viewMode}
                    />
                  )}
                  {viewMode === "professional" && (
                    <DailyPillboxSchedule
                      schedule={result.daily_schedule}
                      viewMode={viewMode}
                      isChildUnder12={
                        result.profile_echo.age_band === "0-17" &&
                        result.profile_echo.pediatric_sub_band !== "12-17"
                      }
                      fullData={result}
                      analyzedAt={analyzedAt}
                      scheduleConfig={schedulePrintConfig}
                      onChangeScheduleConfig={setSchedulePrintConfig}
                      onPrintFridgeSheet={() => handlePrintTemplate("fridge_pillbox")}
                    />
                  )}

                  {/* 7. Closed-Loop Share, WhatsApp, QR & 3 Dedicated 1-Page Print Templates */}
                  <PrintableReport
                    data={result}
                    viewMode={viewMode}
                    isStale={isStale}
                    proShareUrl={proShareUrl}
                    caregiverShareUrl={caregiverShareUrl}
                    sharePin={sharePin}
                    onSharePinChange={setSharePin}
                    hasAgreedPlan={hasAgreedPlan}
                    onPrintTemplate={handlePrintTemplate}
                  />
                </div>
              </ErrorBoundary>
            )}
          </div>
        </main>

        <Footer countryIso2={profile.country_iso2} viewMode={viewMode} />
      </div>

      {/* Decoupled 1-Page Dedicated Print Sheet (ONLY visible in @media print!) */}
      {result && (
        <PrintSheetRenderer
          data={result}
          templateMode={printTemplate}
          analyzedAt={analyzedAt}
          agreedPlan={agreedPlan}
          proQrUrl={proShareUrl}
          caregiverQrUrl={caregiverShareUrl}
          journalEntries={journalEntries}
          scheduleConfig={schedulePrintConfig}
        />
      )}
    </>
  );
}
