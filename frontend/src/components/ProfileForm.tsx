"use client";

import { useEffect, useId, useMemo, useState } from "react";
import {
  Activity,
  Building2,
  Calculator,
  ChevronDown,
  ChevronUp,
  Coffee,
  Dna,
  Droplets,
  Globe2,
  HeartPulse,
  Lock,
  Plus,
  ShieldAlert,
  Trash2,
  Upload,
  Utensils,
} from "lucide-react";
import { formatPgxSourceLabel, getRelevantGenesForMedicationNames } from "@/lib/pgxDiplotypeClient";
import {
  applyLocalLabsToProfile,
  evaluateLocalLabValue,
  getEvaluatedLocalLabBadges,
  HOSPITAL_LAB_SPECS,
  type LocalHospitalLabsRecord,
  type LocalLabKey,
} from "@/lib/hospitalLocalLabs";
import type {
  AgeBand,
  AllergyTag,
  BiogeogGroupOption,
  CareSetting,
  ClinicalConditionCode,
  CountryOption,
  DeclaredConditionContext,
  ExcipientTag,
  ExposureTag,
  HepaticChildPugh,
  HepaticStatus,
  KnownGenotypeInput,
  MetabolicFlag,
  NutritionalFlag,
  PatientProfileInput,
  PediatricSubBand,
  PhenotypeCode,
  RenalContext,
  RenalStatus,
  SexOption,
  SupportedGeneOption,
  TreatmentDuration,
  ViewMode,
} from "@/lib/types";

interface ProfileFormProps {
  profile: PatientProfileInput;
  viewMode: ViewMode;
  onChange: (next: PatientProfileInput) => void;
  countries: CountryOption[];
  biogeogGroups: BiogeogGroupOption[];
  supportedGenes: SupportedGeneOption[];
  medications?: string[];
  countrySourceHint?: string | null;
  detectedTimezoneIso2?: string | null;
  onConfirmCountry?: (iso2: string) => void;
  onOpenPgxModal?: (tab?: "upload" | "raw_dna" | "paste" | "guided", gene?: string) => void;
  onOpenPgxTour?: () => void;
  onLockHospitalMode?: () => void;
  localHospitalLabs?: LocalHospitalLabsRecord;
  onChangeLocalHospitalLabs?: (next: LocalHospitalLabsRecord) => void;
  declaredConditions?: DeclaredConditionContext[];
  onToggleDeclaredCondition?: (code: ClinicalConditionCode) => void;
}

const CONTEXTUAL_CONDITION_SUGGESTIONS: Array<{
  code: ClinicalConditionCode;
  label: string;
  medPatterns: RegExp;
  hepaticAlso?: boolean;
}> = [
  { code: "mechanical_heart_valve", label: "Válvula mecánica / SAF", medPatterns: /warfarin|acenocumar|sintrom|coumadin/i },
  { code: "af_nonvalvular", label: "FA no valvular", medPatterns: /warfarin|acenocumar|apixab|rivaroxab|dabigatr|edoxab/i },
  { code: "af_recent_pci", label: "FA + Stent / ICP", medPatterns: /clopidogrel|ticagrelor|prasugrel/i },
  { code: "cirrhosis_ascites", label: "Cirrosis / Ascitis", medPatterns: /espironolact|spironolact|furosemid|lactulos|rifaximin|carvedilol|propranolol/i, hepaticAlso: true },
  { code: "portal_htn_variceal_prophylaxis", label: "HTA portal / Várices", medPatterns: /carvedilol|propranolol|nadolol/i, hepaticAlso: true },
  { code: "hfref_four_pillars", label: "IC-FEr (4 pilares)", medPatterns: /espironolact|spironolact|eplerenon|sacubitril|carvedilol|bisoprolol|empaglifloz|dapaglifloz/i },
  { code: "esophagitis_la_cd_barrett_ugib", label: "Esofagitis C/D · Barrett · HDA", medPatterns: /omeprazol|pantoprazol|esomeprazol|lansoprazol|rabeprazol|vonoprazan|fexuprazan/i },
  { code: "septic_shock_esbl", label: "Shock séptico / BLEE", medPatterns: /meropenem|ertapenem|imipenem/i },
  { code: "hbv_chronic_coinfection", label: "VHB / HBsAg+", medPatterns: /rilpivirin|dolutegrav|bictegrav|tenofovir|emtricitab|lamivudin|entecavir/i },
  { code: "oncology_fluoropyrimidine", label: "Oncología 5-FU / Capecitabina", medPatterns: /capecitab|fluorouracil|oxaliplat/i },
];

const AGE_OPTIONS: { value: AgeBand; label: string }[] = [
  { value: "0-17", label: "Menor de 18 años (0–17)" },
  { value: "18-39", label: "Adulto joven (18–39)" },
  { value: "40-64", label: "Adulto (40–64)" },
  { value: "65-79", label: "Adulto mayor (65–79)" },
  { value: "80+", label: "Adulto mayor (80+ años)" },
];

const PEDIATRIC_SUB_BAND_OPTIONS: { value: PediatricSubBand; label: string }[] = [
  { value: "0-2", label: "Bebé / lactante (0–2 años)" },
  { value: "3-5", label: "Preescolar (3–5 años)" },
  { value: "6-11", label: "Escolar (6–11 años)" },
  { value: "12-17", label: "Adolescente (12–17 años)" },
];

const FALLBACK_GENES: SupportedGeneOption[] = [
  {
    gene: "CYP2C19",
    valid_phenotypes: [
      { code: "PM", label_es: "PM · Metabolizador Lento" },
      { code: "IM", label_es: "IM · Metabolizador Intermedio" },
      { code: "NM", label_es: "NM · Metabolizador Normal" },
      { code: "RM", label_es: "RM · Metabolizador Rápido" },
      { code: "UM", label_es: "UM · Metabolizador Ultrarrápido" },
    ],
  },
  {
    gene: "CYP2D6",
    valid_phenotypes: [
      { code: "PM", label_es: "PM · Metabolizador Lento" },
      { code: "IM", label_es: "IM · Metabolizador Intermedio" },
      { code: "NM", label_es: "NM · Metabolizador Normal" },
      { code: "UM", label_es: "UM · Metabolizador Ultrarrápido" },
    ],
  },
];

const EXPOSURE_OPTIONS: { id: ExposureTag; label: string }[] = [
  { id: "dairy_supplements", label: "Lácteos / Ensure® / calcio / hierro / Almax" },
  { id: "alcohol", label: "Alcohol" },
  { id: "energy_drinks_caffeine", label: "Bebidas energéticas / pre-entreno / alta cafeína" },
  { id: "vaping_nicotine", label: "Vapeo / nicotina sin humo" },
  { id: "grapefruit", label: "Pomelo / toronja" },
  { id: "potassium_salt", label: "Sal con potasio (Biosal / Sal Light)" },
  { id: "sedative_herbs", label: "Infusiones relajantes (valeriana / tilo)" },
  { id: "bleeding_supplements", label: "Suplementos naturales (ginkgo / ajo / omega-3)" },
  { id: "st_johns_wort", label: "Hierba de San Juan" },
  { id: "cbd", label: "CBD / cannabis medicinal" },
  { id: "smoking", label: "Tabaco" },
];

const PRIMARY_ALLERGY_OPTIONS: { id: AllergyTag; label: string }[] = [
  { id: "penicillin_betalactam", label: "Penicilinas / betalactámicos" },
  { id: "sulfonamide", label: "Sulfamidas" },
  { id: "nsaid_aspirin", label: "AINEs / Aspirina" },
];

const EXTRA_ALLERGY_OPTIONS: { id: AllergyTag; label: string }[] = [
  { id: "macrolides", label: "Macrólidos" },
  { id: "fluoroquinolones", label: "Fluoroquinolonas" },
  { id: "opioids", label: "Opioides" },
  { id: "ace_inhibitors", label: "IECA (angioedema)" },
  { id: "statins", label: "Estatinas" },
  { id: "iodine_contrast", label: "Yodo / contraste" },
  { id: "latex", label: "Látex" },
];

const EXCIPIENT_OPTIONS: { id: ExcipientTag; label: string }[] = [
  { id: "lactose", label: "Intolerancia a lactosa" },
  { id: "gluten", label: "Celiaquía / gluten" },
  { id: "sulfites", label: "Alergia a sulfitos" },
];

const HOSPITAL_RENAL_CONTEXT_OPTIONS: { id: RenalContext; label: string; hint: string }[] = [
  {
    id: "aki_unstable",
    label: "LRA / TFG inestable (Cr ↑≥0,3 o ×1,5)",
    hint: "Injuria renal aguda KDIGO ≥1 (aumento Cr ≥0,3 mg/dL en 48 h o ≥1,5× basal, u oliguria): fórmulas crónicas no son fiables",
  },
  {
    id: "hemodialysis",
    label: "Hemodiálisis (HD)",
    hint: "Hemodiálisis intermitente (fracción dializable y programación posdiálisis)",
  },
  {
    id: "peritoneal_dialysis",
    label: "Diálisis peritoneal (DP)",
    hint: "CAPD / APD",
  },
  {
    id: "crrt",
    label: "TRRC / CRRT (UCI)",
    hint: "Terapia de reemplazo renal continua (evitar subdosificación por topes anúricos)",
  },
  {
    id: "arc_hyperfiltration",
    label: "Hiperfiltración / ARC (TFGe >130)",
    hint: "Aclaramiento renal aumentado >130 mL/min (UCI sepsis, trauma, quemados: riesgo de infradosificación)",
  },
];

const HOSPITAL_HEPATIC_CHILD_OPTIONS: { id: HepaticChildPugh; label: string; hint: string }[] = [
  { id: "child_a", label: "Child-Pugh A (5–6 pts)", hint: "Cirrosis compensada: puntaje Child-Pugh 5–6" },
  { id: "child_b", label: "Child-Pugh B (7–9 pts)", hint: "Compromiso funcional moderado: puntaje Child-Pugh 7–9" },
  { id: "child_c", label: "Child-Pugh C (10–15 pts)", hint: "Cirrosis descompensada: puntaje Child-Pugh 10–15" },
  {
    id: "acute_cholestatic",
    label: "Colestasis / Falla aguda (BT >2 · FA/GGT ↑)",
    hint: "Ictericia obstructiva / colestasis (bilirrubina total >2 mg/dL o FA/GGT elevadas) o falla hepática aguda",
  },
];

const HOSPITAL_METABOLIC_OPTIONS: { id: MetabolicFlag; label: string; hint: string }[] = [
  { id: "hypokalemia", label: "K+ bajo (<3,5 mEq/L)", hint: "Hipokalemia: K+ sérico <3,5 mEq/L (severa <3,0)" },
  { id: "hyperkalemia", label: "K+ alto (>5,0 mEq/L)", hint: "Hiperkalemia: K+ sérico >5,0 mEq/L (severa >5,5–6,0)" },
  { id: "hyponatremia", label: "Na+ bajo (<135 mEq/L)", hint: "Hiponatremia / SIADH: Na+ sérico <135 mEq/L (moderada-severa <130)" },
  { id: "hypomagnesemia", label: "Mg2+ bajo (<1,7 mg/dL)", hint: "Hipomagnesemia: Mg2+ <1,7 mg/dL (<0,7 mmol/L)" },
  { id: "hyperglycemia_dka", label: "Hiperglucemia / CAD (>180–250 mg/dL)", hint: "Hiperglucemia hospitalaria sostenida >180 mg/dL o cetoacidosis (incl. euDKA por iSGLT2)" },
  { id: "hypoglycemia_risk", label: "Hipoglucemia (<70 mg/dL / riesgo)", hint: "Glucemia <70 mg/dL o alto riesgo de hipoglucemia intrahospitalaria" },
  { id: "metabolic_acidosis", label: "Acidosis (pH <7,35 · HCO3 <20 · Lact ≥2)", hint: "Acidosis metabólica (pH <7,35, HCO3- <20 mEq/L) o hiperlactatemia (lactato ≥2 mmol/L)" },
  { id: "baseline_qtc_prolonged", label: "QTc prolongado (≥470 ms)", hint: "QTc basal ≥470 ms (alto riesgo de Torsades de Pointes ≥500 ms)" },
  { id: "obesity_severe", label: "Obesidad severa (IMC ≥35 kg/m²)", hint: "IMC ≥35–40 kg/m² (ajustes por peso real vs. ajustado/ideal en HBPM, vancomicina, aminoglucósidos)" },
];

const HOSPITAL_NUTRITIONAL_OPTIONS: { id: NutritionalFlag; label: string; hint: string }[] = [
  {
    id: "hypoalbuminemia_malnutrition",
    label: "Hipoalbuminemia (<3,0 g/dL · <2,5 severa)",
    hint: "Albúmina sérica <3,0 g/dL (<2,5 g/dL severa) o desnutrición/sarcopenia (IMC <18,5): eleva fracción libre de fenitoína, valproato, AVK",
  },
  { id: "enteral_tube_sng_peg", label: "Sonda enteral (SNG / PEG)", hint: "Administración por sonda nasogástrica/gastrostomía: alerta NO TRITURAR y pausa NE 1–2 h" },
  { id: "parenteral_nutrition_tpn", label: "Nutrición parenteral (NPT)", hint: "NPT central/periférica: incompatibilidad Y-site (ceftriaxona + Ca2+) y carga lipídica (propofol)" },
  { id: "npo_fasting", label: "Ayuno / NPO", hint: "Régimen cero / nada por boca: puente parenteral de críticos y pausa de antidiabéticos" },
  { id: "refeeding_risk", label: "Realimentación (P <2,5 · ayuno >5 d)", hint: "Riesgo de síndrome de realimentación: fósforo <2,5 mg/dL, K+/Mg2+ bajos o ayuno prolongado >5 días" },
  { id: "dysphagia", label: "Disfagia", hint: "Trastorno de deglución / riesgo aspiración y esofagitis cáustica por comprimidos" },
];

export function ProfileForm({
  profile,
  viewMode,
  onChange,
  countries,
  biogeogGroups,
  supportedGenes,
  medications = [],
  countrySourceHint = null,
  detectedTimezoneIso2 = null,
  onConfirmCountry,
  onOpenPgxModal,
  onOpenPgxTour,
  onLockHospitalMode,
  localHospitalLabs,
  onChangeLocalHospitalLabs,
  declaredConditions = [],
  onToggleDeclaredCondition,
}: ProfileFormProps) {
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [showMoreAllergies, setShowMoreAllergies] = useState(false);
  const [showLocalClassifier, setShowLocalClassifier] = useState(false);
  const [localClassifierFeedback, setLocalClassifierFeedback] = useState<string | null>(null);
  // Fallback local RAM state when parent does not manage `localHospitalLabs`
  const [internalLabs, setInternalLabs] = useState<LocalHospitalLabsRecord>({});
  const activeLocalLabs = localHospitalLabs ?? internalLabs;
  const setActiveLocalLabs = onChangeLocalHospitalLabs ?? setInternalLabs;
  const recordedLabBadges = useMemo(
    () => getEvaluatedLocalLabBadges(activeLocalLabs),
    [activeLocalLabs],
  );
  const relevantPgxGenes = useMemo(
    () => getRelevantGenesForMedicationNames(medications),
    [medications],
  );
  const declaredGeneMap = useMemo(
    () => new Map(profile.known_genotypes.map((kg) => [kg.gene, kg])),
    [profile.known_genotypes],
  );
  const geneOptions = supportedGenes.length > 0 ? supportedGenes : FALLBACK_GENES;
  const [newGene, setNewGene] = useState(geneOptions[0].gene);
  const [newPheno, setNewPheno] = useState<PhenotypeCode>(geneOptions[0].valid_phenotypes[0].code);
  const advancedPanelId = useId();

  const selectedCountry = countries.find((c) => c.iso2 === profile.country_iso2);
  const selectedGeneObj = geneOptions.find((g) => g.gene === newGene) || geneOptions[0];

  useEffect(() => {
    const validCodes = selectedGeneObj.valid_phenotypes.map((p) => p.code);
    if (!validCodes.includes(newPheno)) {
      setNewPheno(validCodes[0]);
    }
  }, [selectedGeneObj, newPheno]);

  const addKnownGenotype = () => {
    const filtered = profile.known_genotypes.filter((g) => g.gene !== newGene);
    const nextEntry: KnownGenotypeInput = isPro
      ? {
          gene: newGene,
          phenotype: newPheno,
          source_context: "clinician_record",
          assay_modality: "validated_pgx_report",
          evidence_status: "clinical_confirmed",
        }
      : {
          gene: newGene,
          phenotype: newPheno,
          source_context: "patient_verbal",
          assay_modality: "verbal_or_unknown",
          evidence_status: "exploratory_raw_unconfirmed",
        };
    onChange({
      ...profile,
      known_genotypes: [...filtered, nextEntry],
    });
  };

  const removeKnownGenotype = (gene: string) => {
    onChange({
      ...profile,
      known_genotypes: profile.known_genotypes.filter((g) => g.gene !== gene),
    });
  };

  const toggleExposure = (tag: ExposureTag) => {
    const exists = profile.exposures.includes(tag);
    onChange({
      ...profile,
      exposures: exists
        ? profile.exposures.filter((t) => t !== tag)
        : [...profile.exposures, tag],
    });
  };

  const toggleAllergy = (tag: AllergyTag) => {
    const cur = profile.allergies || [];
    const exists = cur.includes(tag);
    onChange({
      ...profile,
      allergies: exists ? cur.filter((t) => t !== tag) : [...cur, tag],
    });
  };

  const toggleExcipient = (tag: ExcipientTag) => {
    const cur = profile.excipient_intolerances || [];
    const exists = cur.includes(tag);
    onChange({
      ...profile,
      excipient_intolerances: exists ? cur.filter((t) => t !== tag) : [...cur, tag],
    });
  };

  const handleSexChange = (nextSex: SexOption) => {
    onChange({
      ...profile,
      sex: nextSex,
      pregnant: nextSex === "male" ? false : profile.pregnant,
      lactating: nextSex === "male" ? false : profile.lactating,
      pregnant_or_lactating: nextSex === "male" ? false : profile.pregnant || profile.lactating,
    });
  };

  const sectionTitle =
    viewMode === "caregiver"
      ? "2. Edad y país de la persona que cuidas (anónimo)"
      : viewMode === "professional"
        ? "2. Perfil poblacional y contexto clínico (anónimo)"
        : "2. Tu edad y país (anónimo)";

  const isPro = viewMode === "professional";
  const isHospitalMode =
    isPro &&
    (profile.care_setting === "hospital_ward" ||
      profile.care_setting === "icu" ||
      profile.care_setting === "emergency_ed");

  const toggleMetabolicFlag = (flag: MetabolicFlag) => {
    const cur = profile.metabolic_flags || [];
    if (cur.includes(flag)) {
      onChange({ ...profile, metabolic_flags: cur.filter((f) => f !== flag) });
      return;
    }
    // Enforce physiological mutual exclusions (K+ low vs high, hypoglycemia vs hyperglycemia)
    const opposite: Partial<Record<MetabolicFlag, MetabolicFlag>> = {
      hypokalemia: "hyperkalemia",
      hyperkalemia: "hypokalemia",
      hypoglycemia_risk: "hyperglycemia_dka",
      hyperglycemia_dka: "hypoglycemia_risk",
    };
    const opp = opposite[flag];
    const next = [...cur.filter((f) => f !== opp), flag];
    onChange({ ...profile, metabolic_flags: next });
  };

  const toggleNutritionalFlag = (flag: NutritionalFlag) => {
    const cur = profile.nutritional_flags || [];
    const next = cur.includes(flag) ? cur.filter((f) => f !== flag) : [...cur, flag];
    onChange({ ...profile, nutritional_flags: next });
  };

  const handleSetCareSetting = (nextSetting: CareSetting) => {
    onChange({ ...profile, care_setting: nextSetting });
  };

  const handleUpdateLocalLabField = (key: LocalLabKey, val: string) => {
    setActiveLocalLabs({
      ...activeLocalLabs,
      [key]: val,
    });
    if (localClassifierFeedback) setLocalClassifierFeedback(null);
  };

  const handleApplyLocalRamClassifier = (wipeNumbersAfter: boolean) => {
    const { nextProfile, appliedLabels } = applyLocalLabsToProfile(activeLocalLabs, profile);
    onChange(nextProfile);
    if (wipeNumbersAfter) {
      setActiveLocalLabs({});
      setLocalClassifierFeedback(
        appliedLabels.length > 0
          ? `Categorías aplicadas (${appliedLabels.join(" · ")}) y números borrados de la memoria (0 % PHI).`
          : "Sin rangos anormales mapeados · números borrados de la memoria (0 % PHI).",
      );
    } else {
      setLocalClassifierFeedback(
        appliedLabels.length > 0
          ? `Categorías activadas (${appliedLabels.join(" · ")}) · valores conservados solo en RAM local para tu registro/evolución HCE (nunca se envían al servidor).`
          : "Valores conservados solo en RAM local para tu registro/evolución HCE (sin rangos anormales que activar · nunca se envían al servidor).",
      );
    }
  };

  const handleClearLocalLabs = () => {
    setActiveLocalLabs({});
    setLocalClassifierFeedback("Valores numéricos borrados de la memoria RAM.");
  };
  const isPediatric = profile.age_band === "0-17";
  const isChildUnder12 =
    isPediatric && (!profile.pediatric_sub_band || profile.pediatric_sub_band !== "12-17");
  const isOlderAdult = profile.age_band === "65-79" || profile.age_band === "80+";
  const showPregLact = profile.sex !== "male" && !isChildUnder12 && !isOlderAdult;

  const visibleExposureOptions = isChildUnder12
    ? EXPOSURE_OPTIONS.filter(
        (e) =>
          ![
            "alcohol",
            "smoking",
            "cbd",
            "st_johns_wort",
            "energy_drinks_caffeine",
            "vaping_nicotine",
          ].includes(e.id),
      )
    : EXPOSURE_OPTIONS;

  const extraActiveCount =
    profile.exposures.length +
    (profile.excipient_intolerances?.length || 0) +
    (isPro ? 0 : profile.renal_status !== "normal" ? 1 : 0) +
    (isPro ? 0 : profile.hepatic_status !== "normal" ? 1 : 0) +
    profile.known_genotypes.length;

  const handleAgeChange = (nextAge: AgeBand) => {
    const nextIsChild = nextAge === "0-17";
    const nextSubBand: PediatricSubBand | null = nextIsChild
      ? profile.pediatric_sub_band || "6-11"
      : null;
    const hidePreg =
      (nextIsChild && nextSubBand !== "12-17") || nextAge === "65-79" || nextAge === "80+";
    onChange({
      ...profile,
      age_band: nextAge,
      pediatric_sub_band: nextSubBand,
      weight_kg: nextIsChild ? profile.weight_kg ?? null : null,
      pregnant: hidePreg ? false : profile.pregnant,
      lactating: hidePreg ? false : profile.lactating,
      pregnant_or_lactating: hidePreg ? false : profile.pregnant || profile.lactating,
      is_frail_older_adult: nextAge === "65-79" || nextAge === "80+" ? profile.is_frail_older_adult : false,
    });
  };

  return (
    <div className="space-y-4">
      <div className="text-sm font-semibold text-slate-900">{sectionTitle}</div>

      <div className={`grid gap-3 ${isPro ? "sm:grid-cols-2 lg:grid-cols-4" : "sm:grid-cols-2"}`}>
        <div>
          <label htmlFor="age-band" className="mb-1 block text-xs font-semibold text-slate-700">
            Rango de edad
          </label>
          <select
            id="age-band"
            value={profile.age_band}
            onChange={(e) => handleAgeChange(e.target.value as AgeBand)}
            className="min-h-[44px] w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 focus:border-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-600/20 sm:text-sm"
          >
            {AGE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <div className="mb-1 flex flex-wrap items-center justify-between gap-1">
            <label htmlFor="country-select" className="text-xs font-semibold text-slate-700">
              {isPro ? "País / Región de referencia" : "País"}
            </label>
            {detectedTimezoneIso2 &&
            detectedTimezoneIso2 !== profile.country_iso2 &&
            onConfirmCountry ? (
              <button
                type="button"
                onClick={() => onConfirmCountry(detectedTimezoneIso2)}
                className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-950 ring-1 ring-amber-300 transition hover:bg-amber-200"
              >
                Usar {countries.find((c) => c.iso2 === detectedTimezoneIso2)?.name_es || detectedTimezoneIso2} (tu zona horaria)
              </button>
            ) : (
              countrySourceHint && (
                <span className="text-[10px] font-medium text-slate-500">
                  {countrySourceHint}
                </span>
              )
            )}
          </div>
          <select
            id="country-select"
            value={profile.country_iso2}
            onChange={(e) =>
              onChange({
                ...profile,
                country_iso2: e.target.value,
                biogeographical_group: null,
              })
            }
            className="min-h-[44px] w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 focus:border-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-600/20 sm:text-sm"
          >
            {countries.map((c) => (
              <option key={c.iso2} value={c.iso2}>
                {isPro ? `${c.name_es} (${c.primary_biogeographical_group_es})` : c.name_es}
              </option>
            ))}
          </select>
        </div>

        {isPro && (
          <>
            <div>
              <label htmlFor="duration-select" className="mb-1 block text-xs font-semibold text-slate-700">
                Duración del esquema nuevo
              </label>
              <select
                id="duration-select"
                value={profile.treatment_duration}
                onChange={(e) =>
                  onChange({ ...profile, treatment_duration: e.target.value as TreatmentDuration })
                }
                className="min-h-[44px] w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 focus:border-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-600/20 sm:text-sm"
              >
                <option value="short_course">Esquema corto (ej. 7–14 días)</option>
                <option value="chronic">Uso prolongado / crónico (&gt;8 semanas)</option>
              </select>
            </div>

            <div>
              <label htmlFor="sex-select" className="mb-1 block text-xs font-semibold text-slate-700">
                Sexo biológico (opcional)
              </label>
              <select
                id="sex-select"
                value={profile.sex}
                onChange={(e) => handleSexChange(e.target.value as SexOption)}
                className="min-h-[44px] w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 focus:border-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-600/20 sm:text-sm"
              >
                <option value="unspecified">No especificar</option>
                <option value="female">Femenino</option>
                <option value="male">Masculino</option>
              </select>
            </div>
          </>
        )}
      </div>

      {/* Pediatric sub-band + optional weight (auto-shown when 0-17 selected) */}
      {isPediatric && (
        <div className="grid gap-3 rounded-xl border border-sky-200 bg-sky-50/70 p-3 sm:grid-cols-2">
          <div>
            <label htmlFor="ped-sub-band" className="mb-1 block text-xs font-semibold text-sky-950">
              Etapa infantil / adolescente
            </label>
            <select
              id="ped-sub-band"
              value={profile.pediatric_sub_band || "6-11"}
              onChange={(e) => {
                const nextSub = e.target.value as PediatricSubBand;
                const hidePreg = nextSub !== "12-17";
                onChange({
                  ...profile,
                  pediatric_sub_band: nextSub,
                  pregnant: hidePreg ? false : profile.pregnant,
                  lactating: hidePreg ? false : profile.lactating,
                  pregnant_or_lactating: hidePreg ? false : profile.pregnant || profile.lactating,
                });
              }}
              className="min-h-[44px] w-full rounded-lg border border-sky-300 bg-white px-3 py-2 text-base font-medium text-slate-900 focus:border-teal-700 focus:outline-none sm:text-xs"
            >
              {PEDIATRIC_SUB_BAND_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="ped-weight-kg" className="mb-1 block text-xs font-semibold text-sky-950">
              Peso aproximado en kg (opcional, orientativo)
            </label>
            <input
              id="ped-weight-kg"
              type="number"
              min={2}
              max={120}
              step={0.5}
              value={profile.weight_kg ?? ""}
              onChange={(e) => {
                const raw = e.target.value;
                const parsed = raw === "" ? null : Number(raw);
                onChange({
                  ...profile,
                  weight_kg: parsed && Number.isFinite(parsed) && parsed > 0 && parsed <= 150 ? parsed : null,
                });
              }}
              placeholder="Ej. 20 kg"
              className="min-h-[44px] w-full rounded-lg border border-sky-300 bg-white px-3 py-2 text-base text-slate-900 placeholder:text-slate-500 focus:border-teal-700 focus:outline-none sm:text-xs"
            />
          </div>
        </div>
      )}

      {/* Hospitalario 4-Axis Categorical Safety Selector (STRICTLY visible ONLY in Hospitalario lens!) */}
      {isHospitalMode ? (
        <div className="space-y-3 rounded-2xl border-2 border-indigo-200 bg-indigo-50/45 p-3.5 text-xs">
          {/* Compact 1-line Ward vs ICU sub-toggle + Local RAM Classifier trigger */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-indigo-200/80 pb-2.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 font-extrabold text-indigo-950">
                <Building2 className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                Entorno Hospitalario (≤40 fármacos · 4 Ejes):
              </span>
              <div
                className="inline-flex rounded-lg border border-indigo-300 bg-white p-0.5"
                role="group"
                aria-label="Nivel hospitalario"
              >
                <button
                  type="button"
                  aria-pressed={profile.care_setting === "emergency_ed"}
                  onClick={() => handleSetCareSetting("emergency_ed")}
                  className={`rounded-md px-2.5 py-1 text-[11px] font-bold transition ${
                    profile.care_setting === "emergency_ed"
                      ? "bg-amber-700 text-white shadow-2xs"
                      : "text-amber-950 hover:bg-amber-50"
                  }`}
                >
                  Guardia / Urgencias
                </button>
                <button
                  type="button"
                  aria-pressed={profile.care_setting === "hospital_ward"}
                  onClick={() => handleSetCareSetting("hospital_ward")}
                  className={`rounded-md px-2.5 py-1 text-[11px] font-bold transition ${
                    profile.care_setting === "hospital_ward"
                      ? "bg-indigo-800 text-white shadow-2xs"
                      : "text-indigo-950 hover:bg-indigo-50"
                  }`}
                >
                  Sala / Piso
                </button>
                <button
                  type="button"
                  aria-pressed={profile.care_setting === "icu"}
                  onClick={() => handleSetCareSetting("icu")}
                  className={`rounded-md px-2.5 py-1 text-[11px] font-bold transition ${
                    profile.care_setting === "icu"
                      ? "bg-rose-800 text-white shadow-2xs"
                      : "text-rose-950 hover:bg-rose-50"
                  }`}
                >
                  UCI / Crítico
                </button>
              </div>
              <div
                className="inline-flex rounded-lg border border-violet-300 bg-white p-0.5"
                role="group"
                aria-label="Objetivo terapéutico hospitalario"
                title="En modo Confort / LET se atenúan alertas preventivas/NPO para priorizar control sintomático inmediato"
              >
                <button
                  type="button"
                  aria-pressed={(profile.care_goal ?? "standard") === "standard"}
                  onClick={() => onChange({ ...profile, care_goal: "standard" })}
                  className={`rounded-md px-2 py-1 text-[11px] font-bold transition ${
                    (profile.care_goal ?? "standard") === "standard"
                      ? "bg-slate-800 text-white shadow-2xs"
                      : "text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  Estándar
                </button>
                <button
                  type="button"
                  aria-pressed={profile.care_goal === "comfort_palliative_let"}
                  onClick={() => onChange({ ...profile, care_goal: "comfort_palliative_let" })}
                  className={`rounded-md px-2 py-1 text-[11px] font-bold transition ${
                    profile.care_goal === "comfort_palliative_let"
                      ? "bg-violet-800 text-white shadow-2xs"
                      : "text-violet-950 hover:bg-violet-50"
                  }`}
                >
                  Confort · LET
                </button>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                aria-expanded={showLocalClassifier}
                onClick={() => {
                  setShowLocalClassifier((s) => !s);
                  setLocalClassifierFeedback(null);
                }}
                className={`inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-bold transition ${
                  showLocalClassifier || recordedLabBadges.length > 0
                    ? "border-teal-500 bg-teal-50 text-teal-950"
                    : "border-teal-300 bg-white text-teal-950 hover:bg-teal-50"
                }`}
              >
                <Calculator className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                {showLocalClassifier
                  ? "Ocultar valores numéricos"
                  : recordedLabBadges.length > 0
                    ? `Valores numéricos (${recordedLabBadges.length} en registro RAM)`
                    : "Ingresar valores numéricos + registro (RAM · 0 % PHI)"}
              </button>
              {onLockHospitalMode && (
                <button
                  type="button"
                  onClick={onLockHospitalMode}
                  title="Bloquear módulo Hospitalario y volver a vista Profesional ambulatoria"
                  className="inline-flex min-h-[32px] items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-bold text-slate-700 transition hover:bg-slate-100"
                >
                  <Lock className="h-3.5 w-3.5 text-slate-600" aria-hidden="true" />
                  Bloquear
                </button>
              )}
            </div>
          </div>

          {/* Persistent 1-line summary bar when numeric labs are retained in RAM (even if editor is collapsed!) */}
          {!showLocalClassifier && recordedLabBadges.length > 0 && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-teal-200 bg-white px-3 py-2 text-[11px]">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="inline-flex items-center gap-1 font-extrabold text-teal-950">
                  <Lock className="h-3 w-3 text-teal-700" aria-hidden="true" />
                  Registro local (RAM · se incluye al copiar evolución HCE):
                </span>
                {recordedLabBadges.map((b) => (
                  <span
                    key={`ram-pill-${b.key}`}
                    className={`rounded-md px-2 py-0.5 font-bold ring-1 ${
                      b.tone === "critical"
                        ? "bg-rose-50 text-rose-950 ring-rose-300"
                        : b.tone === "caution"
                          ? "bg-amber-50 text-amber-950 ring-amber-300"
                          : "bg-emerald-50 text-emerald-950 ring-emerald-200"
                    }`}
                  >
                    {b.shortLabel} {b.formattedValue} {b.unit}
                    {b.tone !== "normal" ? ` · ${b.tagEs}` : ""}
                  </span>
                ))}
              </div>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setShowLocalClassifier(true)}
                  className="rounded-md bg-teal-50 px-2 py-0.5 font-bold text-teal-950 ring-1 ring-teal-300 hover:bg-teal-100"
                >
                  Editar
                </button>
                <button
                  type="button"
                  onClick={handleClearLocalLabs}
                  className="rounded-md bg-slate-100 px-2 py-0.5 font-semibold text-slate-700 hover:bg-rose-50 hover:text-rose-900"
                >
                  Borrar
                </button>
              </div>
            </div>
          )}

          {/* 100% Client-Side RAM-only Numeric Reference, Auto-Classifier & Clinical Record Entry */}
          {showLocalClassifier && (
            <div className="space-y-3 rounded-xl border border-teal-300 bg-white p-3.5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-1.5 font-extrabold text-teal-950">
                    <Lock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                    Ingreso numérico opcional para autoclasificación y registro local (100 % en RAM · 0 % PHI en servidor)
                  </div>
                  <p className="text-[11px] text-slate-600">
                    Puedes ingresar los valores que dispongas (ej. <strong>Albúmina 2,3</strong>, <strong>TFGe 26</strong>, <strong>K+ 3,1</strong>). Pascal marca automáticamente los chips de rango correspondientes y conserva los números solo en tu pantalla para copiarlos a la evolución HCE (nunca viajan al servidor ni se guardan en disco).
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
                {HOSPITAL_LAB_SPECS.map((spec) => {
                  const val = activeLocalLabs[spec.key] || "";
                  const evalBadge = evaluateLocalLabValue(spec.key, val);
                  return (
                    <label
                      key={spec.key}
                      className={`space-y-1 rounded-lg border p-2 text-[11px] ${
                        evalBadge?.tone === "critical"
                          ? "border-rose-300 bg-rose-50/40"
                          : evalBadge?.tone === "caution"
                            ? "border-amber-300 bg-amber-50/40"
                            : "border-slate-200 bg-slate-50/50"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-bold text-slate-900">
                          {spec.label}{" "}
                          <span className="font-normal text-slate-500">({spec.unit})</span>
                        </span>
                        {evalBadge && (
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-extrabold ${
                              evalBadge.tone === "critical"
                                ? "bg-rose-800 text-white"
                                : evalBadge.tone === "caution"
                                  ? "bg-amber-800 text-white"
                                  : "bg-emerald-700 text-white"
                            }`}
                          >
                            {evalBadge.tagEs}
                          </span>
                        )}
                      </div>
                      <input
                        type="number"
                        step={spec.step}
                        min={spec.min}
                        max={spec.max}
                        value={val}
                        onChange={(e) => handleUpdateLocalLabField(spec.key, e.target.value)}
                        placeholder={spec.placeholder}
                        className="w-full rounded-md border border-slate-300 bg-white px-2 py-1 text-xs font-semibold text-slate-900 placeholder:font-normal placeholder:text-slate-400 focus:border-teal-700 focus:outline-none"
                      />
                      <div className="text-[10px] leading-tight text-slate-600">
                        <span className="font-semibold text-slate-700">{spec.normalRangeEs}</span>
                        {" · "}
                        <span>{spec.alertCutoffEs}</span>
                      </div>
                    </label>
                  );
                })}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
                <span className="text-[10px] text-slate-600">
                  Al analizar, al servidor solo se envían las categorías de rango (ej. «Hipoalbuminemia &lt;3,0 g/dL»). Los números quedan únicamente en tu memoria local para el registro clínico.
                </span>
                <div className="flex flex-wrap items-center gap-1.5">
                  {recordedLabBadges.length > 0 && (
                    <button
                      type="button"
                      onClick={handleClearLocalLabs}
                      className="inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-rose-50 hover:text-rose-900"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      Borrar números
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => handleApplyLocalRamClassifier(true)}
                    className="inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-teal-300 bg-teal-50 px-2.5 py-1 text-xs font-bold text-teal-950 hover:bg-teal-100"
                  >
                    Aplicar y borrar números
                  </button>
                  <button
                    type="button"
                    onClick={() => handleApplyLocalRamClassifier(false)}
                    className="inline-flex min-h-[34px] items-center gap-1.5 rounded-lg bg-teal-800 px-3 py-1 text-xs font-bold text-white hover:bg-teal-900"
                  >
                    Aplicar y conservar para registro HCE
                  </button>
                </div>
              </div>
            </div>
          )}
          {localClassifierFeedback && (
            <p role="status" className="rounded-lg bg-emerald-50 px-2.5 py-1.5 text-[11px] font-bold text-emerald-950 ring-1 ring-emerald-300">
              {localClassifierFeedback}
            </p>
          )}

          {/* 4 Categorical Axes Grid */}
          <div className="grid grid-cols-1 gap-2.5 lg:grid-cols-2">
            {/* Axis 1: Renal */}
            <div className="space-y-1.5 rounded-xl bg-white p-2.5 ring-1 ring-indigo-200/80">
              <div className="flex items-center gap-1.5 text-[11px] font-extrabold text-indigo-950">
                <Droplets className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                1. Eje Renal y Depuración
              </div>
              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  title="Enfermedad renal crónica moderada: TFGe 30–59 mL/min/1,73 m²"
                  aria-pressed={profile.renal_status === "moderate_ckd"}
                  onClick={() =>
                    onChange({
                      ...profile,
                      renal_status: profile.renal_status === "moderate_ckd" ? "normal" : "moderate_ckd",
                      renal_context:
                        profile.renal_status !== "moderate_ckd" && profile.renal_context === "arc_hyperfiltration"
                          ? "none"
                          : profile.renal_context,
                    })
                  }
                  className={`min-h-[30px] rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
                    profile.renal_status === "moderate_ckd"
                      ? "bg-indigo-800 text-white"
                      : "bg-slate-50 text-slate-800 ring-1 ring-slate-300 hover:bg-indigo-50"
                  }`}
                >
                  ERC moderada (TFGe 30–59)
                </button>
                <button
                  type="button"
                  title="Enfermedad renal crónica severa: TFGe <30 mL/min/1,73 m²"
                  aria-pressed={profile.renal_status === "severe_ckd"}
                  onClick={() => {
                    const turningOff = profile.renal_status === "severe_ckd";
                    const isDialysis =
                      profile.renal_context === "hemodialysis" ||
                      profile.renal_context === "peritoneal_dialysis" ||
                      profile.renal_context === "crrt";
                    onChange({
                      ...profile,
                      renal_status: turningOff ? "normal" : "severe_ckd",
                      renal_context: turningOff
                        ? isDialysis
                          ? "none"
                          : profile.renal_context
                        : profile.renal_context === "arc_hyperfiltration"
                          ? "none"
                          : profile.renal_context,
                    });
                  }}
                  className={`min-h-[30px] rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
                    profile.renal_status === "severe_ckd"
                      ? "bg-rose-800 text-white"
                      : "bg-slate-50 text-slate-800 ring-1 ring-slate-300 hover:bg-rose-50"
                  }`}
                >
                  ERC grave (TFGe &lt;30)
                </button>
                {HOSPITAL_RENAL_CONTEXT_OPTIONS.map((opt) => {
                  const active = (profile.renal_context || "none") === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      title={opt.hint}
                      aria-pressed={active}
                      onClick={() =>
                        onChange({
                          ...profile,
                          renal_context: active ? "none" : opt.id,
                          renal_status:
                            !active && (opt.id === "hemodialysis" || opt.id === "peritoneal_dialysis" || opt.id === "crrt")
                              ? "severe_ckd"
                              : !active && opt.id === "arc_hyperfiltration"
                                ? "normal"
                                : profile.renal_status,
                        })
                      }
                      className={`min-h-[30px] rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
                        active
                          ? "bg-rose-800 text-white shadow-2xs"
                          : "bg-slate-50 text-slate-800 ring-1 ring-slate-300 hover:bg-indigo-50"
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Axis 2: Hepatic */}
            <div className="space-y-1.5 rounded-xl bg-white p-2.5 ring-1 ring-indigo-200/80">
              <div className="flex items-center gap-1.5 text-[11px] font-extrabold text-amber-950">
                <HeartPulse className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                2. Eje Hepático y Biliar
              </div>
              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  title="Transaminasas elevadas o hepatopatía crónica sin puntaje Child-Pugh especificado"
                  aria-pressed={profile.hepatic_status === "impaired" && (!profile.hepatic_child_pugh || profile.hepatic_child_pugh === "none")}
                  onClick={() => {
                    const isAstAltActive =
                      profile.hepatic_status === "impaired" &&
                      (!profile.hepatic_child_pugh || profile.hepatic_child_pugh === "none");
                    onChange({
                      ...profile,
                      hepatic_status: isAstAltActive ? "normal" : "impaired",
                      hepatic_child_pugh: "none",
                    });
                  }}
                  className={`min-h-[30px] rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
                    profile.hepatic_status === "impaired" && (!profile.hepatic_child_pugh || profile.hepatic_child_pugh === "none")
                      ? "bg-amber-800 text-white"
                      : "bg-slate-50 text-slate-800 ring-1 ring-slate-300 hover:bg-amber-50"
                  }`}
                >
                  Alteración hepática (AST/ALT ↑)
                </button>
                {HOSPITAL_HEPATIC_CHILD_OPTIONS.map((opt) => {
                  const active = (profile.hepatic_child_pugh || "none") === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      title={opt.hint}
                      aria-pressed={active}
                      onClick={() =>
                        onChange({
                          ...profile,
                          hepatic_child_pugh: active ? "none" : opt.id,
                          hepatic_status: active ? "normal" : "impaired",
                        })
                      }
                      className={`min-h-[30px] rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
                        active
                          ? opt.id === "child_c" || opt.id === "acute_cholestatic"
                            ? "bg-rose-800 text-white"
                            : "bg-amber-800 text-white"
                          : "bg-slate-50 text-slate-800 ring-1 ring-slate-300 hover:bg-amber-50"
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Axis 3: Metabolic / Electrolytes / QTc */}
            <div className="space-y-1.5 rounded-xl bg-white p-2.5 ring-1 ring-indigo-200/80">
              <div className="flex items-center gap-1.5 text-[11px] font-extrabold text-violet-950">
                <Activity className="h-3.5 w-3.5 text-violet-700" aria-hidden="true" />
                3. Eje Metabólico, Electrolitos y QTc
              </div>
              <div className="flex flex-wrap gap-1.5">
                {HOSPITAL_METABOLIC_OPTIONS.map((opt) => {
                  const active = (profile.metabolic_flags || []).includes(opt.id);
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      title={opt.hint}
                      aria-pressed={active}
                      onClick={() => toggleMetabolicFlag(opt.id)}
                      className={`min-h-[30px] rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
                        active
                          ? "bg-violet-800 text-white shadow-2xs"
                          : "bg-slate-50 text-slate-800 ring-1 ring-slate-300 hover:bg-violet-50"
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Axis 4: Nutritional & Administration Route */}
            <div className="space-y-1.5 rounded-xl bg-white p-2.5 ring-1 ring-indigo-200/80">
              <div className="flex items-center gap-1.5 text-[11px] font-extrabold text-teal-950">
                <Utensils className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                4. Eje Nutricional, Sonda y Vía
              </div>
              <div className="flex flex-wrap gap-1.5">
                {HOSPITAL_NUTRITIONAL_OPTIONS.map((opt) => {
                  const active = (profile.nutritional_flags || []).includes(opt.id);
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      title={opt.hint}
                      aria-pressed={active}
                      onClick={() => toggleNutritionalFlag(opt.id)}
                      className={`min-h-[30px] rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
                        active
                          ? "bg-teal-800 text-white shadow-2xs"
                          : "bg-slate-50 text-slate-800 ring-1 ring-slate-300 hover:bg-teal-50"
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      ) : isPro ? (
        /* Outpatient Professional Point-of-Care Quick Organ Function Chips + Complex Polypharmacy (<=28 meds, zero GRECO lock!) */
        <div className="space-y-2 rounded-xl border border-indigo-200 bg-indigo-50/60 px-3.5 py-2.5 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-indigo-200/70 pb-2">
            <span className="inline-flex items-center gap-1.5 font-bold text-indigo-950">
              <Building2 className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
              Capacidad ambulatoria (APS / Consulta):
            </span>
            <div className="inline-flex rounded-lg border border-indigo-300 bg-white p-0.5" role="group" aria-label="Capacidad ambulatoria">
              <button
                type="button"
                aria-pressed={profile.care_setting !== "outpatient_complex"}
                onClick={() => handleSetCareSetting("outpatient")}
                className={`rounded-md px-2.5 py-1 text-[11px] font-bold transition ${
                  profile.care_setting !== "outpatient_complex"
                    ? "bg-indigo-800 text-white shadow-2xs"
                    : "text-indigo-950 hover:bg-indigo-50"
                }`}
              >
                Estándar (≤18)
              </button>
              <button
                type="button"
                aria-pressed={profile.care_setting === "outpatient_complex"}
                onClick={() => handleSetCareSetting("outpatient_complex")}
                title="Permite conciliar hasta 28 fármacos en APS, Geriatría o control post-alta sin contraseña hospitalaria"
                className={`rounded-md px-2.5 py-1 text-[11px] font-bold transition ${
                  profile.care_setting === "outpatient_complex"
                    ? "bg-teal-800 text-white shadow-2xs"
                    : "text-teal-950 hover:bg-teal-50"
                }`}
              >
                Polifarmacia compleja / Post-alta (≤28)
              </button>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 font-bold text-indigo-950">
              <HeartPulse className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
              Función orgánica rápida:
            </span>
            <button
              type="button"
              aria-pressed={profile.renal_status === "moderate_ckd"}
              onClick={() =>
                onChange({
                  ...profile,
                  renal_status: profile.renal_status === "moderate_ckd" ? "normal" : "moderate_ckd",
                })
              }
              className={`min-h-[38px] rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                profile.renal_status === "moderate_ckd"
                  ? "bg-indigo-800 text-white shadow-2xs"
                  : "bg-white text-indigo-950 ring-1 ring-indigo-300 hover:bg-indigo-100"
              }`}
            >
              ERC moderada (TFG 30–59)
            </button>
            <button
              type="button"
              aria-pressed={profile.renal_status === "severe_ckd"}
              onClick={() =>
                onChange({
                  ...profile,
                  renal_status: profile.renal_status === "severe_ckd" ? "normal" : "severe_ckd",
                })
              }
              className={`min-h-[38px] rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                profile.renal_status === "severe_ckd"
                  ? "bg-rose-800 text-white shadow-2xs"
                  : "bg-white text-rose-950 ring-1 ring-rose-300 hover:bg-rose-50"
              }`}
            >
              ERC grave (TFG &lt;30)
            </button>
            <button
              type="button"
              aria-pressed={profile.hepatic_status === "impaired"}
              onClick={() =>
                onChange({
                  ...profile,
                  hepatic_status: profile.hepatic_status === "impaired" ? "normal" : "impaired",
                })
              }
              className={`min-h-[38px] rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                profile.hepatic_status === "impaired"
                  ? "bg-amber-800 text-white shadow-2xs"
                  : "bg-white text-amber-950 ring-1 ring-amber-300 hover:bg-amber-50"
              }`}
            >
              Hepatopatía / Cirrosis
            </button>
          </div>
        </div>
      ) : null}

      {/* Always-visible Critical Safety Checks: Allergies + Pregnancy/Lactation + Senior Frailty */}
      <div className="space-y-2.5 rounded-xl bg-slate-50 px-3.5 py-3 text-xs text-slate-700 ring-1 ring-slate-200/80">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1 font-semibold text-rose-950">
            <ShieldAlert className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
            ¿Alergia conocida?
          </span>
          <div className="flex flex-wrap items-center gap-1.5">
            {PRIMARY_ALLERGY_OPTIONS.map((al) => {
              const active = (profile.allergies || []).includes(al.id);
              return (
                <button
                  key={al.id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleAllergy(al.id)}
                  className={`min-h-[34px] rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    active
                      ? "bg-rose-800 text-white shadow-2xs"
                      : "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-rose-50"
                  }`}
                >
                  {al.label}
                </button>
              );
            })}
            {(showMoreAllergies ||
              EXTRA_ALLERGY_OPTIONS.some((al) => (profile.allergies || []).includes(al.id))) &&
              EXTRA_ALLERGY_OPTIONS.map((al) => {
                const active = (profile.allergies || []).includes(al.id);
                return (
                  <button
                    key={al.id}
                    type="button"
                    aria-pressed={active}
                    onClick={() => toggleAllergy(al.id)}
                    className={`min-h-[34px] rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                      active
                        ? "bg-rose-800 text-white shadow-2xs"
                        : "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-rose-50"
                    }`}
                  >
                    {al.label}
                  </button>
                );
              })}
            <button
              type="button"
              onClick={() => setShowMoreAllergies((s) => !s)}
              className="min-h-[34px] rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
            >
              {showMoreAllergies ? "Menos alergias" : "+ Más alergias (macrólidos, IECA, yodo…)"}
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200/80 pt-2.5">
          <div className="flex flex-wrap items-center gap-4">
            {showPregLact && (
              <>
                <label className="inline-flex cursor-pointer items-center gap-2 font-medium text-slate-800">
                  <input
                    type="checkbox"
                    checked={profile.pregnant}
                    onChange={(e) =>
                      onChange({
                        ...profile,
                        pregnant: e.target.checked,
                        pregnancy_trimester: e.target.checked ? (profile.pregnancy_trimester || "unspecified") : "unspecified",
                        pregnant_or_lactating: e.target.checked || profile.lactating,
                      })
                    }
                    className="h-4 w-4 rounded border-slate-400 text-teal-800 focus:ring-teal-700"
                  />
                  Embarazo actual
                </label>
                {profile.pregnant && (
                  <label className="inline-flex items-center gap-1.5 font-medium text-rose-900">
                    <span className="text-xs font-bold">Trimestre:</span>
                    <select
                      aria-label="Trimestre gestacional"
                      value={profile.pregnancy_trimester || "unspecified"}
                      onChange={(e) =>
                        onChange({
                          ...profile,
                          pregnancy_trimester: e.target.value as "unspecified" | "t1" | "t2" | "t3",
                        })
                      }
                      className="rounded-md border border-rose-300 bg-rose-50/70 px-2 py-1 text-xs font-semibold text-rose-950 focus:border-rose-500 focus:outline-none"
                    >
                      <option value="unspecified">No especificado</option>
                      <option value="t1">1.er Trimestre (T1 · 1–13 sem)</option>
                      <option value="t2">2.º Trimestre (T2 · 14–27 sem)</option>
                      <option value="t3">3.er Trimestre (T3 · ≥28 sem)</option>
                    </select>
                  </label>
                )}
                <label className="inline-flex cursor-pointer items-center gap-2 font-medium text-slate-800">
                  <input
                    type="checkbox"
                    checked={profile.lactating}
                    onChange={(e) =>
                      onChange({
                        ...profile,
                        lactating: e.target.checked,
                        pregnant_or_lactating: profile.pregnant || e.target.checked,
                      })
                    }
                    className="h-4 w-4 rounded border-slate-400 text-teal-800 focus:ring-teal-700"
                  />
                  Lactancia materna
                </label>
              </>
            )}

            {isOlderAdult && (
              <>
                <label className="inline-flex cursor-pointer items-center gap-2 font-medium text-slate-800">
                  <input
                    type="checkbox"
                    checked={Boolean(profile.is_frail_older_adult)}
                    onChange={(e) =>
                      onChange({ ...profile, is_frail_older_adult: e.target.checked })
                    }
                    className="h-4 w-4 rounded border-slate-400 text-teal-800 focus:ring-teal-700"
                  />
                  Fragilidad / prevención de caídas
                </label>
                <label className="inline-flex items-center gap-1.5 font-medium text-slate-800">
                  <span>Riñón:</span>
                  <select
                    aria-label="Función renal rápida adulto mayor"
                    value={profile.renal_status}
                    onChange={(e) =>
                      onChange({ ...profile, renal_status: e.target.value as RenalStatus })
                    }
                    className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-semibold text-slate-900"
                  >
                    <option value="normal">Normal / confirmado</option>
                    <option value="unspecified">No verificado / sin examen reciente</option>
                    <option value="moderate_ckd">ERC moderada</option>
                    <option value="severe_ckd">ERC avanzada (TFG &lt;30)</option>
                  </select>
                </label>
              </>
            )}
          </div>

          <button
            type="button"
            aria-expanded={showAdvanced}
            aria-controls={advancedPanelId}
            onClick={() => setShowAdvanced((s) => !s)}
            className="inline-flex min-h-[38px] items-center gap-1.5 text-left font-semibold text-teal-900 hover:text-teal-950"
          >
            {isPro ? (
              <Dna className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            ) : (
              <HeartPulse className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
            )}
            <span>
              {isPro
                ? "Exposiciones (alcohol/CBD/lácteos), excipientes, grupo CPIC o genotipo"
                : "Riñón, hígado, lácteos/calcio, alcohol, hierbas o examen genético (opcional)"}
            </span>
            {extraActiveCount > 0 ? (
              <span className="rounded-full bg-teal-800 px-1.5 py-0.5 text-[10px] font-bold text-white">
                {extraActiveCount}
              </span>
            ) : null}
            {showAdvanced ? (
              <ChevronUp className="h-4 w-4 shrink-0" aria-hidden="true" />
            ) : (
              <ChevronDown className="h-4 w-4 shrink-0" aria-hidden="true" />
            )}
          </button>
        </div>

        {/* Always-accessible Pharmacogenetics (PGx) Quick Strip — 0% PHI local report upload or partial entry */}
        {onOpenPgxModal && (
          <div className="border-t border-slate-200/80 pt-2.5 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="inline-flex items-center gap-1 font-semibold text-indigo-950">
                  <Dna className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                  {isPro
                    ? "Farmacogenética (PGx):"
                    : "¿Tienes examen genético o te dijeron un resultado?"}
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-800 ring-1 ring-emerald-200">
                  <Lock className="h-2.5 w-2.5" aria-hidden="true" />
                  100 % local · 0 % PHI
                </span>
                {onOpenPgxTour && (
                  <button
                    type="button"
                    onClick={onOpenPgxTour}
                    className="rounded-full bg-violet-50 px-2 py-0.5 text-[10px] font-bold text-violet-900 ring-1 ring-violet-200 hover:bg-violet-100"
                  >
                    ¿Cómo funciona?
                  </button>
                )}
              </div>
              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => onOpenPgxModal("upload")}
                  className="inline-flex min-h-[34px] items-center gap-1.5 rounded-lg bg-indigo-700 px-2.5 py-1 text-xs font-semibold text-white shadow-2xs transition hover:bg-indigo-800"
                >
                  <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                  {isPro ? "Importar PGx (PDF / VCF / ADN)" : "Subir reporte o archivo ADN"}
                </button>
                <button
                  type="button"
                  onClick={() => onOpenPgxModal("guided")}
                  className="inline-flex min-h-[34px] items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-indigo-900 ring-1 ring-indigo-300 transition hover:bg-indigo-50"
                >
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                  Declarar dato parcial
                </button>
              </div>
            </div>

            {/* Contextual relevant genes for the current prescription */}
            {relevantPgxGenes.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-600">
                <span className="font-medium text-slate-700">Relevantes en tu lista:</span>
                {relevantPgxGenes.slice(0, 8).map((gene) => {
                  const declared = declaredGeneMap.get(gene);
                  return (
                    <button
                      key={gene}
                      type="button"
                      onClick={() => onOpenPgxModal("guided", gene)}
                      className={`rounded-full px-2 py-0.5 font-mono-code text-[11px] font-bold transition ${
                        declared
                          ? "bg-indigo-700 text-white"
                          : "bg-white text-indigo-900 ring-1 ring-indigo-200 hover:bg-indigo-50"
                      }`}
                    >
                      {gene}
                      {declared ? `: ${declared.diplotype ? `${declared.diplotype} · ` : ""}${declared.phenotype}` : " +"}
                    </button>
                  );
                })}
              </div>
            )}

            {/* Declared genotypes always visible without expanding accordion (3-tier visual distinction) */}
            {profile.known_genotypes.length > 0 && (
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-1.5">
                  {profile.known_genotypes.map((kg) => {
                    const isRaw =
                      kg.evidence_status === "exploratory_raw_unconfirmed" ||
                      (kg.assay_modality != null && kg.assay_modality !== "validated_pgx_report");
                    const isVcfRaw =
                      kg.assay_modality === "clinical_wes_vcf" ||
                      kg.assay_modality === "clinical_wgs_vcf" ||
                      kg.assay_modality === "clinical_gvcf";
                    const chipStyle = !isRaw
                      ? "bg-indigo-50 text-indigo-950 ring-indigo-300"
                      : isVcfRaw
                        ? "bg-sky-50 text-sky-950 ring-sky-300"
                        : "bg-amber-50 text-amber-950 ring-amber-300";
                    const badgeStyle = !isRaw
                      ? "text-indigo-900"
                      : isVcfRaw
                        ? "text-sky-900"
                        : "text-amber-900";
                    return (
                      <span
                        key={`top-${kg.gene}`}
                        className={`inline-flex items-center gap-1.5 rounded-lg py-1 pl-2.5 pr-1 text-[11px] font-semibold ring-1 ${chipStyle}`}
                        title={formatPgxSourceLabel(kg.source_context, "es")}
                      >
                        <span className="font-mono-code font-bold">{kg.gene}</span>
                        {kg.diplotype && (
                          <span className="font-mono-code opacity-80">{kg.diplotype}</span>
                        )}
                        <span className={`rounded bg-white px-1.5 py-0.5 font-mono-code text-[10px] font-extrabold ${badgeStyle}`}>
                          {kg.phenotype}
                        </span>
                        {isRaw && (
                          <span className="rounded bg-white/80 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-tight">
                            {kg.assay_modality === "verbal_or_unknown"
                              ? "Referido sin informe"
                              : isVcfRaw
                                ? "VCF sin confirmar"
                                : "DTC orientativo"}
                          </span>
                        )}
                        <button
                          type="button"
                          onClick={() => removeKnownGenotype(kg.gene)}
                          className="inline-flex h-5 w-5 items-center justify-center rounded text-rose-700 hover:bg-rose-100"
                          aria-label={`Eliminar resultado de ${kg.gene}`}
                        >
                          <Trash2 className="h-3 w-3" aria-hidden="true" />
                        </button>
                      </span>
                    );
                  })}
                </div>
                {profile.known_genotypes.some(
                  (kg) =>
                    kg.evidence_status === "exploratory_raw_unconfirmed" ||
                    (kg.assay_modality != null && kg.assay_modality !== "validated_pgx_report"),
                ) && (
                  <p className="text-[10px] font-medium text-amber-900">
                    Solo sesión actual (RAM): las señales de archivos crudos de ADN no se guardan en el navegador ni sustituyen un examen clínico validado.
                  </p>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {isPro && onToggleDeclaredCondition && (() => {
        const medJoined = medications.join(" ");
        const activeIds = new Set(declaredConditions.map((c) => c.condition_id));
        const hasHepatic = profile.hepatic_status === "impaired" || profile.hepatic_child_pugh !== "none";
        const relevant = CONTEXTUAL_CONDITION_SUGGESTIONS.filter(
          (item) =>
            activeIds.has(item.code) ||
            (medJoined.length > 0 && item.medPatterns.test(medJoined)) ||
            (item.hepaticAlso && hasHepatic),
        ).slice(0, 6);
        if (relevant.length === 0) return null;
        return (
          <div className="rounded-xl border border-indigo-200/80 bg-indigo-50/40 px-3 py-2">
            <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
              <span className="font-extrabold text-indigo-950">
                Escenarios que cambian conducta (opcional · 0 % PHI):
              </span>
              {relevant.map((item) => {
                const on = activeIds.has(item.code);
                return (
                  <button
                    key={item.code}
                    type="button"
                    aria-pressed={on}
                    onClick={() => onToggleDeclaredCondition(item.code)}
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold transition ${
                      on
                        ? "bg-indigo-800 text-white shadow-2xs"
                        : "bg-white text-indigo-950 ring-1 ring-indigo-200 hover:bg-indigo-100"
                    }`}
                  >
                    {on ? "✓ " : "+ "}
                    {item.label}
                  </button>
                );
              })}
            </div>
          </div>
        );
      })()}

      {isPro && selectedCountry && (
        <p className="flex items-start gap-2 text-xs leading-relaxed text-slate-600">
          <Globe2 className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
          <span>{selectedCountry.admixture_note_es}</span>
        </p>
      )}

      {showAdvanced && (
        <div
          id={advancedPanelId}
          className="space-y-4 rounded-xl border border-teal-200 bg-teal-50/40 p-4"
        >
          <div>
            <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-800">
              <Coffee className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              Alimentos, infusiones, lácteos/calcio o hábitos habituales (toca los que apliquen):
            </div>
            <div className="flex flex-wrap gap-1.5">
              {visibleExposureOptions.map((exp) => {
                const active = profile.exposures.includes(exp.id);
                return (
                  <button
                    key={exp.id}
                    type="button"
                    aria-pressed={active}
                    onClick={() => toggleExposure(exp.id)}
                    className={`min-h-[38px] rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                      active
                        ? "bg-teal-800 text-white shadow-2xs"
                        : "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-slate-100"
                    }`}
                  >
                    {exp.label}
                  </button>
                );
              })}
            </div>
          </div>

          {!isPro && (
            <div className="grid gap-3 border-t border-teal-200/70 pt-3 sm:grid-cols-2">
              <div>
                <label htmlFor="duration-select" className="mb-1 block text-xs font-semibold text-slate-800">
                  Duración general del tratamiento nuevo
                </label>
                <select
                  id="duration-select"
                  value={profile.treatment_duration}
                  onChange={(e) =>
                    onChange({ ...profile, treatment_duration: e.target.value as TreatmentDuration })
                  }
                  className="min-h-[42px] w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:min-h-0 sm:text-xs"
                >
                  <option value="short_course">Esquema corto (ej. 7–14 días)</option>
                  <option value="chronic">Uso prolongado / crónico (&gt;8 semanas)</option>
                </select>
              </div>
              <div>
                <label htmlFor="sex-select" className="mb-1 block text-xs font-semibold text-slate-800">
                  Sexo biológico (opcional)
                </label>
                <select
                  id="sex-select"
                  value={profile.sex}
                  onChange={(e) => handleSexChange(e.target.value as SexOption)}
                  className="min-h-[42px] w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:min-h-0 sm:text-xs"
                >
                  <option value="unspecified">No especificar</option>
                  <option value="female">Femenino</option>
                  <option value="male">Masculino</option>
                </select>
              </div>
            </div>
          )}
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label htmlFor="renal-select" className="mb-1 block text-xs font-semibold text-slate-800">
                ¿Diagnóstico de riñón / enfermedad renal?
              </label>
              <select
                id="renal-select"
                value={profile.renal_status}
                onChange={(e) => {
                  const nextRenal = e.target.value as RenalStatus;
                  onChange({
                    ...profile,
                    renal_status: nextRenal,
                    ...(nextRenal === "normal" || nextRenal === "unspecified" ? { renal_context: "none" as const } : {}),
                  });
                }}
                className="min-h-[42px] w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:min-h-0 sm:text-xs"
              >
                <option value="normal">Normal o sin diagnóstico renal</option>
                <option value="unspecified">No verificado / sin examen reciente</option>
                <option value="moderate_ckd">
                  {isPro ? "Riñón con función reducida moderada (ERC 3)" : "Riñón con función reducida moderada"}
                </option>
                <option value="severe_ckd">
                  {isPro
                    ? "Insuficiencia renal avanzada (ERC 4–5 / TFG <30)"
                    : "Riñón con función muy reducida (avanzado o diálisis)"}
                </option>
              </select>
            </div>

            <div>
              <label htmlFor="hepatic-select" className="mb-1 block text-xs font-semibold text-slate-800">
                ¿Enfermedad hepática / cirrosis?
              </label>
              <select
                id="hepatic-select"
                value={profile.hepatic_status}
                onChange={(e) => {
                  const nextHep = e.target.value as HepaticStatus;
                  onChange({
                    ...profile,
                    hepatic_status: nextHep,
                    ...(nextHep === "normal" || nextHep === "unspecified" ? { hepatic_child_pugh: "none" as const } : {}),
                  });
                }}
                className="min-h-[42px] w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:min-h-0 sm:text-xs"
              >
                <option value="normal">Normal o sin diagnóstico hepático</option>
                <option value="unspecified">No verificado / sin examen reciente</option>
                <option value="impaired">Enfermedad hepática crónica / cirrosis</option>
              </select>
            </div>

            <div>
              <label htmlFor="biogeog-override" className="mb-1 block text-xs font-semibold text-slate-800">
                Grupo biogeográfico (CPIC CC0)
              </label>
              <select
                id="biogeog-override"
                value={profile.biogeographical_group || ""}
                onChange={(e) =>
                  onChange({ ...profile, biogeographical_group: e.target.value || null })
                }
                className="min-h-[42px] w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:min-h-0 sm:text-xs"
              >
                <option value="">Automático según país</option>
                {biogeogGroups.map((g) => (
                  <option key={g.id} value={g.id}>
                    {g.label_es} ({g.id})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Excipients (allergies & frailty are always visible above) */}
          <div className="border-t border-teal-200/70 pt-3">
            <div className="mb-1.5 text-xs font-semibold text-slate-800">
              Intolerancias a excipientes (para verificar el envase):
            </div>
            <div className="flex flex-wrap gap-1.5">
              {EXCIPIENT_OPTIONS.map((ex) => {
                const active = (profile.excipient_intolerances || []).includes(ex.id);
                return (
                  <button
                    key={ex.id}
                    type="button"
                    aria-pressed={active}
                    onClick={() => toggleExcipient(ex.id)}
                    className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                      active
                        ? "bg-amber-800 text-white shadow-2xs"
                        : "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-amber-50"
                    }`}
                  >
                    {ex.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="border-t border-teal-200/70 pt-3">
            <div className="mb-2 text-xs font-semibold text-slate-800">
              ¿Ya cuentas con un examen farmacogenético personal? (reemplaza la probabilidad poblacional y ajusta la fenoconversión)
            </div>
            <div className="flex flex-wrap items-end gap-2">
              <div>
                <label htmlFor="pgx-gene-select" className="mb-1 block text-xs font-medium text-slate-700">
                  Gen / Biomarcador
                </label>
                <select
                  id="pgx-gene-select"
                  value={newGene}
                  onChange={(e) => setNewGene(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-2 font-mono-code text-xs text-slate-900"
                >
                  {geneOptions.map((g) => (
                    <option key={g.gene} value={g.gene}>
                      {g.gene}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="pgx-pheno-select" className="mb-1 block text-xs font-medium text-slate-700">
                  Resultado / Fenotipo
                </label>
                <select
                  id="pgx-pheno-select"
                  value={newPheno}
                  onChange={(e) => setNewPheno(e.target.value as PhenotypeCode)}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-900"
                >
                  {selectedGeneObj.valid_phenotypes.map((p) => (
                    <option key={p.code} value={p.code}>
                      {p.label_es}
                    </option>
                  ))}
                </select>
              </div>

              <button
                type="button"
                onClick={addKnownGenotype}
                className="inline-flex items-center gap-1 rounded-lg bg-teal-800 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-900"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                Aplicar resultado
              </button>
            </div>

            {profile.known_genotypes.length > 0 && (
              <div className="mt-2.5 flex flex-wrap gap-2">
                {profile.known_genotypes.map((kg) => (
                  <span
                    key={kg.gene}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-white py-1 pl-2.5 pr-1 font-mono-code text-xs font-semibold text-teal-950 ring-1 ring-teal-300"
                  >
                    {kg.gene}: {kg.phenotype}
                    <button
                      type="button"
                      onClick={() => removeKnownGenotype(kg.gene)}
                      className="inline-flex h-6 w-6 items-center justify-center rounded text-rose-700 hover:bg-rose-50 hover:text-rose-900"
                      aria-label={`Eliminar resultado de ${kg.gene}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </span>
                ))}
              </div>
            )}
            {!isPro && selectedCountry && (
              <p className="mt-3 flex items-start gap-2 border-t border-teal-200/70 pt-3 text-xs leading-relaxed text-slate-600">
                <Globe2 className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
                <span>{selectedCountry.admixture_note_es}</span>
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
