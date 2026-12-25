"use client";

import dynamic from "next/dynamic";
import { ChangeEvent, useEffect, useId, useRef, useState } from "react";
import {
  Award,
  Bookmark,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ClipboardList,
  Clock,
  Dna,
  Download,
  FlaskConical,
  FolderHeart,
  HeartPulse,
  Layers,
  Leaf,
  Lock,
  PauseCircle,
  Pill,
  PlayCircle,
  Plus,
  Repeat,
  ScanBarcode,
  Search,
  Sparkles,
  Stethoscope,
  Store,
  Tag,
  Trash2,
  Upload,
  UserRound,
  X,
  Zap,
} from "lucide-react";
import { searchDrugs, suggestMissingDrug } from "@/lib/api";
import { CATALOG_METRICS, IS_NATIVE_SHELL } from "@/lib/brand";
import {
  exportEncryptedProfilesBackup,
  importEncryptedProfilesBackup,
} from "@/lib/durableStore";
import { useLocale } from "@/lib/i18n/LocaleContext";
import { parseBulkMedicationList, STARTER_CLINICAL_PROTOCOLS } from "@/lib/proLicense";

const BoxBarcodeScanner = dynamic(
  () => import("./BoxBarcodeScanner").then((m) => m.BoxBarcodeScanner),
  { ssr: false },
);
import type {
  CustomClinicalProtocol,
  DrugSearchItem,
  IndicationOption,
  LocalFamilyProfile,
  PrescriptionSource,
  PresetRegimen,
  QuickEverydayScenario,
  TreatmentStage,
  ViewMode,
} from "@/lib/types";

interface DrugSearchInputProps {
  medications: string[];
  chronicMedications: string[];
  stages: Record<string, TreatmentStage>;
  prescriptionSources: Record<string, PrescriptionSource>;
  purposes: Record<string, string>;
  doses: Record<string, string>;
  prescribers: Record<string, string>;
  indications: IndicationOption[];
  drugDefaultIndications?: Record<string, string[]>;
  countryIso2: string;
  viewMode: ViewMode;
  isHospitalMode?: boolean;
  maxMedications?: number;
  loading: boolean;
  quickTestDrug: string | null;
  onAddMedication: (name: string) => void;
  onRemoveMedication: (name: string) => void;
  onSetStage: (name: string, stage: TreatmentStage) => void;
  onSetPrescriptionSource: (name: string, source: PrescriptionSource) => void;
  onSetPurpose: (name: string, purposeCode: string | null) => void;
  onSetDose: (name: string, doseText: string) => void;
  onSetPrescriber: (name: string, prescriberTag: string) => void;
  onQuickTestDrug: (drugName: string) => void;
  onClearQuickTest: () => void;
  onClearAll: () => void;
  presets: PresetRegimen[];
  onApplyPreset: (preset: PresetRegimen) => void;
  onApplyQuickScenario?: (scenario: QuickEverydayScenario) => void;
  savedProfiles: LocalFamilyProfile[];
  activeProfileId: string | null;
  onSaveProfile: (label: string) => void;
  onLoadProfile: (profileId: string) => void;
  onDeleteProfile: (profileId: string) => void;
  onReplaceSavedProfiles?: (profiles: LocalFamilyProfile[]) => void;
  onPurgeLocalData: () => void;
  isProActive?: boolean;
  agreedPlan?: import("@/lib/types").AgreedActionPlan | null;
  resolvedDrugInns?: string[];
  customProtocols?: CustomClinicalProtocol[];
  onBulkAddMedications?: (items: Array<{ name: string; dose: string }>) => void;
  onImportPascalCaseUrl?: (rawCaseUrl: string) => void;
  onOpenMonograph?: (query: string) => void;
  onSaveCustomProtocol?: (name: string) => void;
  onLoadCustomProtocol?: (proto: CustomClinicalProtocol) => void;
  onDeleteCustomProtocol?: (id: string) => void;
  onOpenProModal?: (tab?: "license" | "branding") => void;
}

const DEFAULT_MAX_MEDS = 18;

const STAGE_OPTIONS: { value: TreatmentStage; label: string; short: string; hint: string }[] = [
  { value: "to_start", label: "Por empezar / Receta nueva", short: "Por empezar", hint: "Recién recetado o antes de la primera toma" },
  { value: "starting_weeks", label: "Primeras semanas", short: "Primeras sem.", hint: "Iniciado hace pocos días o semanas" },
  { value: "chronic_months", label: "Uso diario crónico (meses+)", short: "Crónico", hint: "Medicación habitual que tomas desde hace meses" },
  { value: "prn_otc", label: "Puntual / Según molestia", short: "Puntual", hint: "Uso ocasional solo cuando hay síntoma o venta libre" },
  { value: "paused_md", label: "Pausado por médico", short: "Pausado", hint: "Suspendido temporalmente por indicación médica" },
];

const SOURCE_OPTIONS: { value: PrescriptionSource; short: string; pill: string; title: string }[] = [
  { value: "prescribed_md", short: "Receta médica", pill: "Médico", title: "Indicado con receta por tu médico o profesional prescriptor" },
  { value: "pharmacy_suggested", short: "En farmacia", pill: "Farmacia", title: "Sugerido o comprado en farmacia sin receta médica" },
  { value: "self_or_other", short: "Cuenta propia / tercero", pill: "Propia / tercero", title: "Recomendado por familiar/conocido o por cuenta propia" },
];

function StageIcon({ stage, className = "h-3.5 w-3.5" }: { stage: TreatmentStage; className?: string }) {
  switch (stage) {
    case "chronic_months":
      return <Repeat className={className} aria-hidden="true" />;
    case "starting_weeks":
      return <Clock className={className} aria-hidden="true" />;
    case "prn_otc":
      return <Zap className={className} aria-hidden="true" />;
    case "paused_md":
      return <PauseCircle className={className} aria-hidden="true" />;
    default:
      return <PlayCircle className={className} aria-hidden="true" />;
  }
}

function SourceIcon({ source, className = "h-3.5 w-3.5" }: { source: PrescriptionSource; className?: string }) {
  switch (source) {
    case "pharmacy_suggested":
      return <Store className={className} aria-hidden="true" />;
    case "self_or_other":
      return <UserRound className={className} aria-hidden="true" />;
    default:
      return <Stethoscope className={className} aria-hidden="true" />;
  }
}

const COUNTRY_PLACEHOLDERS: Record<string, string> = {
  CL: "Ej: Losartán, Tapsin, Eutirox, Kitadol, Omeprazol, Atorvastatina 40 mg...",
  ES: "Ej: Enantyum, Frenadol, Nolotil, Gelocatil, Sintrom, Orfidal...",
  MX: "Ej: Tempra, Flanax, XL-3, Metformina, Losartán, Melatonina...",
  AR: "Ej: Tafirol 500, Actron 600, Migral, Alopurinol, Colchicina...",
  CO: "Ej: Dolex, Advil, Noxpirin, Fosfomicina, Fenazopiridina, Losartán...",
  PE: "Ej: Panadol, Apronax, Sildenafilo, Isosorbida, Tamsulosina, Enalapril...",
};

const QUICK_EVERYDAY_SCENARIOS: QuickEverydayScenario[] = [
  {
    id: "q-flu-hta",
    label_es: "Gripe / antigripal + presión alta",
    subtitle_es: "Losartán + Tapsin + Paracetamol",
    medications: ["Losartán", "Tapsin", "Paracetamol"],
    chronic_medications: ["Losartán"],
    stages: { losartán: "chronic_months", tapsin: "prn_otc", paracetamol: "prn_otc" },
    sources: { tapsin: "pharmacy_suggested", paracetamol: "self_or_other" },
    age_band: "40-64",
    country_iso2: "CL",
  },
  {
    id: "q-pediatric-fever",
    label_es: "Fiebre / antibiótico infantil",
    subtitle_es: "Amoxicilina + Ibuprofeno + Paracetamol + Aspirina",
    medications: ["Amoxicilina", "Ibuprofeno", "Paracetamol", "Aspirina"],
    chronic_medications: [],
    stages: { amoxicilina: "to_start", ibuprofeno: "prn_otc", paracetamol: "prn_otc", aspirina: "prn_otc" },
    sources: { aspirina: "self_or_other" },
    age_band: "0-17",
    pediatric_sub_band: "6-11",
    weight_kg: 22,
    country_iso2: "MX",
  },
  {
    id: "q-back-pain",
    label_es: "Lumbalgia / dolor agudo",
    subtitle_es: "Enantyum + Prednisona + Diazepam + Omeprazol",
    medications: ["Enantyum", "Prednisona", "Diazepam", "Omeprazol"],
    chronic_medications: [],
    stages: { enantyum: "to_start", prednisona: "to_start", diazepam: "to_start", omeprazol: "to_start" },
    age_band: "40-64",
    country_iso2: "ES",
  },
  {
    id: "q-glp1-ozempic",
    label_es: "Ozempic (Semaglutida) + tiroides",
    subtitle_es: "Semaglutida + Metformina + Levotiroxina + Rosuvastatina",
    medications: ["Semaglutida", "Metformina", "Levotiroxina", "Rosuvastatina"],
    chronic_medications: ["Metformina", "Levotiroxina", "Rosuvastatina"],
    stages: { semaglutida: "starting_weeks", metformina: "chronic_months", levotiroxina: "chronic_months", rosuvastatina: "chronic_months" },
    age_band: "40-64",
    country_iso2: "CL",
  },
  {
    id: "q-uti-ocp",
    label_es: "Cistitis / hongos + anticonceptivo",
    subtitle_es: "Fosfomicina + Fluconazol + Fenazopiridina + Píldora",
    medications: ["Anticonceptivo oral combinado", "Fosfomicina", "Fluconazol", "Fenazopiridina"],
    chronic_medications: ["Anticonceptivo oral combinado"],
    stages: { "anticonceptivo oral combinado": "chronic_months", fosfomicina: "to_start", fluconazol: "to_start", fenazopiridina: "prn_otc" },
    sources: { fluconazol: "pharmacy_suggested", fenazopiridina: "pharmacy_suggested" },
    age_band: "18-39",
    country_iso2: "CO",
  },
  {
    id: "q-anxiety-herbs",
    label_es: "Ansiedad + naturales / melatonina",
    subtitle_es: "Sertralina + Clonazepam + Melatonina + Hierba de San Juan / CBD",
    medications: ["Sertralina", "Clonazepam", "Melatonina", "Magnesio"],
    chronic_medications: ["Sertralina"],
    stages: { sertralina: "starting_weeks", clonazepam: "prn_otc", melatonina: "prn_otc", magnesio: "chronic_months" },
    sources: { melatonina: "pharmacy_suggested", magnesio: "self_or_other" },
    exposures: ["st_johns_wort", "cbd"],
    age_band: "18-39",
    country_iso2: "MX",
  },
  {
    id: "q-discreet-heart-ed",
    label_es: "Consulta discreta: corazón + Sildenafilo",
    subtitle_es: "Isosorbida + Tamsulosina + Bisoprolol + Sildenafilo",
    medications: ["Mononitrato de isosorbida", "Tamsulosina", "Bisoprolol", "Aspirina", "Sildenafilo"],
    chronic_medications: ["Mononitrato de isosorbida", "Tamsulosina", "Bisoprolol", "Aspirina"],
    stages: { "mononitrato de isosorbida": "chronic_months", tamsulosina: "chronic_months", bisoprolol: "chronic_months", aspirina: "chronic_months", sildenafilo: "prn_otc" },
    sources: { sildenafilo: "pharmacy_suggested" },
    age_band: "40-64",
    country_iso2: "PE",
  },
  {
    id: "q-gout-alcohol",
    label_es: "Gota + estatina + alcohol",
    subtitle_es: "Alopurinol + Colchicina + Naproxeno + Atorvastatina",
    medications: ["Alopurinol", "Colchicina", "Naproxeno", "Atorvastatina"],
    chronic_medications: ["Alopurinol", "Atorvastatina"],
    stages: { alopurinol: "chronic_months", atorvastatina: "chronic_months", colchicina: "to_start", naproxeno: "prn_otc" },
    exposures: ["alcohol"],
    age_band: "40-64",
    country_iso2: "AR",
  },
];

function pillSourceClass(opt: PrescriptionSource, active: boolean): string {
  if (!active) return "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50";
  switch (opt) {
    case "pharmacy_suggested":
      return "bg-amber-100 text-amber-950 ring-1 ring-amber-400 font-bold";
    case "self_or_other":
      return "bg-orange-100 text-orange-950 ring-1 ring-orange-400 font-bold";
    default:
      return "bg-teal-100 text-teal-950 ring-1 ring-teal-400 font-bold";
  }
}

const MULTIPURPOSE_QUICK_CHIPS: { match: string[]; chips: { code: string; label: string }[] }[] = [
  {
    match: ["omeprazol", "esomeprazol", "pantoprazol", "lansoprazol", "rabeprazol"],
    chips: [
      { code: "h_pylori", label: "H. pylori" },
      { code: "gastroprotection", label: "Protector gástrico" },
      { code: "gerd_ulcer", label: "Reflujo / gastritis" },
    ],
  },
  {
    match: ["aspirina", "adiro", "ácido acetilsalicílico", "acido acetilsalicilico", "cardioaspirina"],
    chips: [
      { code: "antiplatelet_cv", label: "Corazón / stent" },
      { code: "pain_inflammation", label: "Dolor / fiebre" },
    ],
  },
  {
    match: ["amitriptilina"],
    chips: [
      { code: "neuropathic_pain", label: "Dolor nervioso / migraña" },
      { code: "depression_anxiety", label: "Ánimo / sueño" },
    ],
  },
  {
    match: ["prednisona", "prednisolona"],
    chips: [
      { code: "allergy_asthma", label: "Asma / alergia" },
      { code: "autoimmune_rheum", label: "Inflamación / reuma" },
      { code: "pain_inflammation", label: "Brote agudo" },
    ],
  },
  {
    match: ["clonazepam", "lorazepam", "alprazolam", "diazepam"],
    chips: [
      { code: "sleep_anxiety", label: "Dormir / insomnio" },
      { code: "depression_anxiety", label: "Ansiedad" },
      { code: "epilepsy_neuralgia", label: "Convulsiones" },
    ],
  },
  {
    match: ["quetiapina"],
    chips: [
      { code: "psychosis_mood", label: "Psicosis / bipolar" },
      { code: "depression_anxiety", label: "Ánimo / ansiedad" },
      { code: "sleep_anxiety", label: "Dormir" },
    ],
  },
  {
    match: ["warfarina", "acenocumarol", "sintrom"],
    chips: [
      { code: "anticoagulation", label: "Válvula mecánica / FA / TEV" },
    ],
  },
  {
    match: ["espironolactona", "eplerenona"],
    chips: [
      { code: "hypertension_hf", label: "IC / HTA / Ascitis" },
    ],
  },
  {
    match: ["carvedilol", "propranolol", "nadolol"],
    chips: [
      { code: "hypertension_hf", label: "Corazón / HTA portal" },
      { code: "arrhythmia", label: "Ritmo / FA" },
      { code: "neuropathic_pain", label: "Migraña / temblor" },
    ],
  },
  {
    match: ["metotrexato", "micofenolato"],
    chips: [
      { code: "autoimmune_rheum", label: "Autoinmune / AR / LES" },
      { code: "oncology_transplant", label: "Trasplante / Oncología" },
    ],
  },
  {
    match: ["gabapentina", "pregabalina", "carbamazepina", "valproato", "acido valproico", "ácido valproico"],
    chips: [
      { code: "epilepsy_neuralgia", label: "Epilepsia / neuralgia" },
      { code: "neuropathic_pain", label: "Dolor neuropático" },
      { code: "psychosis_mood", label: "Estabilizador ánimo" },
    ],
  },
];

const FDC_QUICK_GROUPS: {
  id: string;
  label: string;
  items: { addValue: string; display: string; hint: string }[];
}[] = [
  {
    id: "hiv",
    label: "VIH / PrEP",
    items: [
      { addValue: "TLD", display: "TLD (Acriptega/Telura)", hint: "TDF + Lamivudina + Dolutegravir" },
      { addValue: "Biktarvy", display: "Biktarvy", hint: "Bictegravir + Emtricitabina + TAF" },
      { addValue: "Truvada", display: "Truvada (PrEP/VIH)", hint: "Emtricitabina + Tenofovir TDF" },
      { addValue: "Descovy", display: "Descovy (PrEP/VIH)", hint: "Emtricitabina + Tenofovir TAF" },
      { addValue: "Dovato", display: "Dovato", hint: "Dolutegravir + Lamivudina" },
      { addValue: "Triumeq", display: "Triumeq", hint: "Abacavir + Dolutegravir + Lamivudina" },
      { addValue: "Symtuza", display: "Symtuza", hint: "Darunavir + Cobicistat + FTC + TAF" },
      { addValue: "Darunavir + Ritonavir", display: "Darunavir + Ritonavir (DRV/r)", hint: "Inhibidor de proteasa potenciado" },
      { addValue: "Rezolsta", display: "Rezolsta / Prezcobix", hint: "Darunavir + Cobicistat" },
      { addValue: "Atazanavir + Ritonavir", display: "Atazanavir + Ritonavir (ATV/r)", hint: "Inhibidor de proteasa potenciado" },
      { addValue: "Kaletra", display: "Kaletra", hint: "Lopinavir + Ritonavir" },
      { addValue: "Genvoya", display: "Genvoya", hint: "Elvitegravir + Cobicistat + FTC + TAF" },
      { addValue: "Odefsey", display: "Odefsey", hint: "Emtricitabina + Rilpivirina + TAF" },
      { addValue: "Juluca", display: "Juluca", hint: "Dolutegravir + Rilpivirina" },
      { addValue: "Atripla", display: "Atripla", hint: "Efavirenz + Emtricitabina + TDF" },
      { addValue: "Delstrigo", display: "Delstrigo", hint: "Doravirina + Lamivudina + TDF" },
      { addValue: "Evotaz", display: "Evotaz", hint: "Atazanavir + Cobicistat" },
      { addValue: "Kivexa", display: "Kivexa / Epzicom", hint: "Abacavir + Lamivudina" },
      { addValue: "Cimduo", display: "Cimduo / Temixys", hint: "Tenofovir TDF + Lamivudina" },
    ],
  },
  {
    id: "infections",
    label: "H. pylori · TB · Hep C",
    items: [
      { addValue: "Pylera", display: "Pylera", hint: "Bismuto + Metronidazol + Tetraciclina" },
      { addValue: "Pylopac", display: "Pylopac / Helipack", hint: "Lansoprazol + Claritromicina + Amoxicilina" },
      { addValue: "Talicia", display: "Talicia", hint: "Omeprazol + Amoxicilina + Rifabutina" },
      { addValue: "Voquezna Triple Pak", display: "Voquezna Triple Pak", hint: "Vonoprazán + Amoxicilina + Claritromicina" },
      { addValue: "RHZE", display: "RHZE / 4FDC (TB)", hint: "Rifampicina + Isoniazida + Pirazinamida + Etambutol" },
      { addValue: "Rifater", display: "Rifater (TB)", hint: "Rifampicina + Isoniazida + Pirazinamida" },
      { addValue: "Rifinah", display: "Rifinah (TB)", hint: "Rifampicina + Isoniazida" },
      { addValue: "Epclusa", display: "Epclusa (Hep C)", hint: "Sofosbuvir + Velpatasvir" },
      { addValue: "Maviret", display: "Maviret (Hep C)", hint: "Glecaprevir + Pibrentasvir" },
      { addValue: "Paxlovid", display: "Paxlovid (COVID-19)", hint: "Nirmatrelvir + Ritonavir" },
      { addValue: "Amoxicilina + Ácido clavulánico", display: "Augmentine (Amox/Clav)", hint: "Amoxicilina + Ácido clavulánico" },
      { addValue: "Cotrimoxazol", display: "Bactrim / Septrin", hint: "Sulfametoxazol + Trimetoprima" },
    ],
  },
  {
    id: "cardiometabolic",
    label: "Cardio y Diabetes",
    items: [
      { addValue: "Exforge", display: "Exforge", hint: "Valsartán + Amlodipino" },
      { addValue: "Exforge HCT", display: "Exforge HCT", hint: "Amlodipino + Valsartán + HCTZ" },
      { addValue: "Cozaar Plus", display: "Cozaar Plus", hint: "Losartán + Hidroclorotiazida" },
      { addValue: "Entresto", display: "Entresto", hint: "Sacubitrilo + Valsartán" },
      { addValue: "Trinomia", display: "Trinomia", hint: "AAS + Atorvastatina + Ramipril" },
      { addValue: "DuoPlavin", display: "DuoPlavin", hint: "Ácido acetilsalicílico + Clopidogrel" },
      { addValue: "Atozet", display: "Atozet", hint: "Atorvastatina + Ezetimiba" },
      { addValue: "Janumet", display: "Janumet", hint: "Sitagliptina + Metformina" },
      { addValue: "Xigduo", display: "Xigduo", hint: "Dapagliflozina + Metformina" },
      { addValue: "Jardiance Duo", display: "Jardiance Duo", hint: "Empagliflozina + Metformina" },
      { addValue: "Kombiglyze XR", display: "Kombiglyze XR", hint: "Saxagliptina + Metformina" },
      { addValue: "Soliqua", display: "Soliqua", hint: "Insulina glargina + Lixisenatida" },
    ],
  },
  {
    id: "pain_resp_neuro",
    label: "Dolor · Respiratorio · Neuro",
    items: [
      { addValue: "Zaldiar", display: "Zaldiar / Ultracet", hint: "Tramadol + Paracetamol" },
      { addValue: "Skudexa", display: "Skudexa", hint: "Tramadol + Dexketoprofeno" },
      { addValue: "Vimovo", display: "Vimovo", hint: "Naproxeno + Esomeprazol" },
      { addValue: "Norflex Plus", display: "Norflex Plus", hint: "Orfenadrina + Paracetamol" },
      { addValue: "Targin", display: "Targin", hint: "Oxicodona + Naloxona" },
      { addValue: "Symbicort", display: "Symbicort", hint: "Budesonida + Formoterol" },
      { addValue: "Relvar Ellipta", display: "Relvar Ellipta", hint: "Fluticasona + Vilanterol" },
      { addValue: "Trelegy Ellipta", display: "Trelegy Ellipta", hint: "Fluticasona + Umeclidinio + Vilanterol" },
      { addValue: "Stalevo", display: "Stalevo (Parkinson)", hint: "Levodopa + Carbidopa + Entacapona" },
      { addValue: "Sinemet", display: "Sinemet / Madopar", hint: "Levodopa + Carbidopa / Benserazida" },
    ],
  },
  {
    id: "other_fdc",
    label: "Anticonceptivos · Peso · Otros",
    items: [
      { addValue: "Yasmin", display: "Yasmin / Yaz", hint: "Anticonceptivo oral combinado" },
      { addValue: "Microgynon", display: "Microgynon / Loette", hint: "Anticonceptivo oral combinado" },
      { addValue: "Diane 35", display: "Diane 35", hint: "Anticonceptivo oral combinado" },
      { addValue: "Cariban", display: "Cariban / Bonjesta", hint: "Doxilamina + Piridoxina (embarazo)" },
      { addValue: "Mysimba", display: "Mysimba / Contrave", hint: "Naltrexona + Bupropión" },
      { addValue: "Symbyax", display: "Symbyax", hint: "Olanzapina + Fluoxetina" },
      { addValue: "Combodart", display: "Combodart / Duodart", hint: "Dutasterida + Tamsulosina" },
      { addValue: "Vesomni", display: "Vesomni", hint: "Solifenacina + Tamsulosina" },
      { addValue: "Frenadol", display: "Frenadol", hint: "Paracetamol + Dextrometorfano + Clorfenamina" },
      { addValue: "Tapsin", display: "Tapsin", hint: "Paracetamol + Fenilefrina + Clorfenamina + Cafeína" },
    ],
  },
];

function getQuickPurposeChips(medName: string): { code: string; label: string }[] | null {
  const lower = medName.toLowerCase();
  for (const entry of MULTIPURPOSE_QUICK_CHIPS) {
    if (entry.match.some((tok) => lower.includes(tok))) {
      return entry.chips;
    }
  }
  return null;
}

function stagePillClass(stage: TreatmentStage, active: boolean): string {
  if (!active) return "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50";
  switch (stage) {
    case "chronic_months":
      return "bg-indigo-100 text-indigo-950 ring-1 ring-indigo-400 font-bold";
    case "starting_weeks":
      return "bg-sky-100 text-sky-950 ring-1 ring-sky-400 font-bold";
    case "prn_otc":
      return "bg-amber-100 text-amber-950 ring-1 ring-amber-400 font-bold";
    case "paused_md":
      return "bg-rose-100 text-rose-950 ring-1 ring-rose-400 font-bold";
    default:
      return "bg-teal-100 text-teal-950 ring-1 ring-teal-400 font-bold";
  }
}

export function DrugSearchInput({
  medications,
  chronicMedications,
  stages,
  prescriptionSources,
  purposes,
  doses,
  prescribers,
  indications,
  drugDefaultIndications = {},
  countryIso2,
  viewMode,
  isHospitalMode = false,
  maxMedications = DEFAULT_MAX_MEDS,
  loading,
  quickTestDrug,
  onAddMedication,
  onRemoveMedication,
  onSetStage,
  onSetPrescriptionSource,
  onSetPurpose,
  onSetDose,
  onSetPrescriber,
  onQuickTestDrug,
  onClearQuickTest,
  onClearAll,
  presets,
  onApplyPreset,
  onApplyQuickScenario,
  savedProfiles,
  activeProfileId,
  onSaveProfile,
  onLoadProfile,
  onDeleteProfile,
  onReplaceSavedProfiles,
  onPurgeLocalData,
  isProActive = false,
  agreedPlan = null,
  resolvedDrugInns = [],
  customProtocols = [],
  onBulkAddMedications,
  onImportPascalCaseUrl,
  onOpenMonograph,
  onSaveCustomProtocol,
  onLoadCustomProtocol,
  onDeleteCustomProtocol,
  onOpenProModal,
}: DrugSearchInputProps) {
  const { locale, t } = useLocale();
  const [query, setQuery] = useState("");
  const [searchCategory, setSearchCategory] = useState<"all" | "medication" | "supplement">("all");
  const [activeSuppTab, setActiveSuppTab] = useState<"vitamin" | "mineral" | "herbal" | "nutraceutical">("vitamin");
  const [showBulkPaste, setShowBulkPaste] = useState(false);
  const [bulkPasteText, setBulkPasteText] = useState("");
  const [kardexFilter, setKardexFilter] = useState("");
  const [showSaveProtocol, setShowSaveProtocol] = useState(false);
  const [protocolNameInput, setProtocolNameInput] = useState("");
  const [quickQuery, setQuickQuery] = useState("");
  const [quickSuggestions, setQuickSuggestions] = useState<DrugSearchItem[]>([]);
  const [quickOpen, setQuickOpen] = useState(false);
  const [suggestions, setSuggestions] = useState<DrugSearchItem[]>([]);
  const [open, setOpen] = useState(false);
  const [searching, setSearching] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [searchError, setSearchError] = useState(false);
  const [editingMed, setEditingMed] = useState<string | null>(null);
  const [localDrugIndications, setLocalDrugIndications] = useState<Record<string, string[]>>({});
  const [showAllIndicationsByMed, setShowAllIndicationsByMed] = useState<Record<string, boolean>>({});
  const [showScanner, setShowScanner] = useState(false);
  const [showBackupBox, setShowBackupBox] = useState(false);
  const [backupPin, setBackupPin] = useState("");
  const [backupStatus, setBackupStatus] = useState<{ ok: boolean; text: string } | null>(null);
  const backupFileInputRef = useRef<HTMLInputElement | null>(null);

  const handleExportProfilesBackup = async () => {
    setBackupStatus(null);
    if (savedProfiles.length === 0) {
      setBackupStatus({ ok: false, text: "Primero guarda al menos 1 botiquín en este dispositivo." });
      return;
    }
    try {
      const jsonStr = await exportEncryptedProfilesBackup(savedProfiles, backupPin);
      const blob = new Blob([jsonStr], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `pascal-botiquines-${new Date().toISOString().slice(0, 10)}.pascal-backup.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      setBackupStatus({
        ok: true,
        text: `Respaldo cifrado AES-256-GCM descargado (${savedProfiles.length} botiquines). Guarda tu PIN en un lugar seguro.`,
      });
    } catch (err) {
      setBackupStatus({
        ok: false,
        text: err instanceof Error ? err.message : "No se pudo generar el respaldo cifrado.",
      });
    }
  };

  const handleImportBackupFile = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !onReplaceSavedProfiles) return;
    setBackupStatus(null);
    try {
      const text = await file.text();
      const restored = await importEncryptedProfilesBackup(text, backupPin);
      onReplaceSavedProfiles(restored);
      setBackupStatus({
        ok: true,
        text: `Restaurados ${restored.length} botiquín(es) en este dispositivo (guardados en IndexedDB y localStorage).`,
      });
    } catch (err) {
      setBackupStatus({
        ok: false,
        text: err instanceof Error ? err.message : "No se pudo restaurar el respaldo.",
      });
    }
  };
  const [showSavePrompt, setShowSavePrompt] = useState(false);
  const [profileLabelInput, setProfileLabelInput] = useState("");
  const [confirmDeleteProfileId, setConfirmDeleteProfileId] = useState<string | null>(null);
  const [confirmOverwriteOldest, setConfirmOverwriteOldest] = useState(false);
  const [confirmPurge, setConfirmPurge] = useState(false);
  const [cabinetFeedback, setCabinetFeedback] = useState<string | null>(null);
  const [searchNotice, setSearchNotice] = useState<string | null>(null);
  const [suggestStatus, setSuggestStatus] = useState<"idle" | "sending" | "sent">("idle");
  const [activeFdcTab, setActiveFdcTab] = useState<string>("hiv");
  const boxRef = useRef<HTMLDivElement>(null);
  const quickBoxRef = useRef<HTMLDivElement>(null);
  const listboxId = useId();

  const atLimit = medications.length >= maxMedications;

  const extractTypedDose = (raw: string, selectedName: string): string | null => {
    const trimmed = raw.trim();
    if (!trimmed) return null;
    if (/\b(?:xl\s*-?\s*3|t\s*-?\s*4|b\s*-?\s*12|b\s*-?\s*6|d\s*-?\s*3|omega\s*-?\s*3)\s*$/i.test(trimmed)) {
      return null;
    }
    const conc = trimmed.match(/\b(\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g|ui)\s*\/\s*(?:\d+(?:[.,]\d+)?\s*)?(?:ml|m2|m²|kg|día|dia|24\s*h|h))\b/i);
    if (conc) return conc[1].replace(/\s+/g, " ").trim();
    const ratio = trimmed.match(/\b(\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g)?\s*\/\s*\d+(?:[.,]\d+)?(?:\s*\/\s*\d+(?:[.,]\d+)?)?\s*(?:mg|mcg|ug|g)?)\b/i);
    if (ratio) return ratio[1].replace(/\s+/g, " ").trim();
    const explicit = trimmed.match(/\b(\d+(?:[.,]\d+)?)\s*(mg|mcg|ug|g|ml|ui)\b/i);
    if (explicit) return `${explicit[1]} ${explicit[2].toLowerCase()}`;
    const bare = trimmed.match(/(?<=\s)(0[.,]25|0[.,]4|0[.,]5|1|2|2[.,]5|4|5|7[.,]5|10|12[.,]5|15|20|25|30|40|50|60|75|80|81|88|100|112|125|137|150|160|200|250|300|320|400|500|575|600|650|750|800|850|875|1000)\s*$/);
    if (bare) {
      const isMcgDrug = /levotirox|eutirox|synthroid|t4|digoxin|fentanil|tamsulosin/i.test(`${trimmed} ${selectedName}`);
      const num = parseFloat(bare[1].replace(",", "."));
      return isMcgDrug && num >= 12.5 ? `${bare[1]} mcg` : `${bare[1]} mg`;
    }
    return null;
  };

  const isMedicationAlreadyListed = (candidateName: string): boolean => {
    const normCand = candidateName.trim().toLowerCase();
    return medications.some((m) => m.trim().toLowerCase() === normCand);
  };

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) {
        setOpen(false);
        setActiveIndex(-1);
      }
      if (quickBoxRef.current && !quickBoxRef.current.contains(e.target as Node)) {
        setQuickOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    const trimmed = quickQuery.trim();
    if (trimmed.length < 2) {
      setQuickSuggestions([]);
      setQuickOpen(false);
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const res = await searchDrugs(trimmed, countryIso2, controller.signal, locale);
        if (!controller.signal.aborted) {
          setQuickSuggestions(res.slice(0, 6));
          setQuickOpen(res.length > 0);
        }
      } catch {
        // Ignore live quick-test autocomplete failures
      }
    }, 240);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [quickQuery, countryIso2, locale]);

  const hydratedIndsAttemptedRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setSuggestions([]);
      setSearching(false);
      setOpen(false);
      setSearchError(false);
      setActiveIndex(-1);
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(async () => {
      setSearching(true);
      setSearchError(false);
      try {
        const res = await searchDrugs(trimmed, countryIso2, controller.signal, locale, searchCategory);
        if (controller.signal.aborted) return;
        setSuggestions(res);
        setOpen(true);
        setActiveIndex(res.length > 0 ? 0 : -1);
      } catch (err) {
        if (controller.signal.aborted || (err instanceof DOMException && err.name === "AbortError")) return;
        setSuggestions([]);
        setSearchError(true);
        setOpen(true);
      } finally {
        if (!controller.signal.aborted) {
          setSearching(false);
        }
      }
    }, 220);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, countryIso2, locale, searchCategory]);

  // Silently hydrate canonical per-drug indications ONCE when opening "¿Para qué / Dosis?" on a med not yet cached
  useEffect(() => {
    if (!editingMed) return;
    const medKey = editingMed.toLowerCase();
    if (
      hydratedIndsAttemptedRef.current.has(medKey) ||
      (localDrugIndications[medKey] && localDrugIndications[medKey].length > 0) ||
      (drugDefaultIndications[medKey] && drugDefaultIndications[medKey].length > 0)
    ) {
      return;
    }
    const cleanQuery = editingMed.split(" (")[0].trim();
    if (cleanQuery.length < 2) return;
    hydratedIndsAttemptedRef.current.add(medKey);
    const controller = new AbortController();
    void searchDrugs(cleanQuery, countryIso2, controller.signal, locale, "all")
      .then((hits) => {
        if (controller.signal.aborted || !hits.length) return;
        const cleanLow = cleanQuery.toLowerCase();
        const exact = hits.find(
          (h) =>
            h.inn_es.toLowerCase() === medKey ||
            h.inn_es.split(" (")[0].trim().toLowerCase() === cleanLow ||
            h.inn_en.toLowerCase() === cleanLow ||
            (h.matched_alias && h.matched_alias.toLowerCase() === cleanLow),
        );
        if (exact?.default_indications && exact.default_indications.length > 0) {
          setLocalDrugIndications((prev) => ({
            ...prev,
            [medKey]: exact.default_indications,
          }));
        }
      })
      .catch(() => {
        hydratedIndsAttemptedRef.current.delete(medKey);
      });
    return () => controller.abort();
  }, [editingMed, countryIso2, locale, localDrugIndications, drugDefaultIndications]);

  const selectMedication = (
    name: string,
    preserveDoseFromQuery = false,
    defaultInds?: string[],
  ) => {
    if (atLimit) return;
    if (defaultInds && defaultInds.length > 0) {
      setLocalDrugIndications((prev) => ({
        ...prev,
        [name.trim().toLowerCase()]: defaultInds,
      }));
    }
    const typedDose = preserveDoseFromQuery ? extractTypedDose(query, name) : null;
    if (isMedicationAlreadyListed(name)) {
      if (typedDose) {
        onSetDose(name, typedDose);
        setSearchNotice(`"${name}" ya estaba en tu lista; se actualizó su dosis a ${typedDose}.`);
      } else {
        setSearchNotice(`"${name}" ya está en tu lista de medicamentos.`);
      }
      setTimeout(() => setSearchNotice(null), 3200);
      setQuery("");
      setSuggestions([]);
      setOpen(false);
      setActiveIndex(-1);
      return;
    }
    onAddMedication(name);
    if (typedDose) {
      onSetDose(name, typedDose);
    }
    setQuery("");
    setSuggestions([]);
    setOpen(false);
    setActiveIndex(-1);
    setSuggestStatus("idle");
  };

  const handleSuggestFromEmpty = async () => {
    const clean = query.trim();
    if (clean.length < 2 || suggestStatus === "sending") return;
    setSuggestStatus("sending");
    try {
      await suggestMissingDrug(clean);
      setSuggestStatus("sent");
    } catch {
      setSuggestStatus("idle");
    }
  };

  const suggestionChipLabel = (item: DrugSearchItem): string => {
    if (item.preferred_add_value) {
      return item.preferred_add_value;
    }
    if (item.is_combo) {
      const alias =
        item.matched_alias && !item.matched_alias.startsWith("¿")
          ? item.matched_alias.trim()
          : "";
      const base = item.inn_es.split(" (")[0].trim();
      if (base.toLowerCase() === "antigripal combinado" && alias) {
        return alias;
      }
      return base || item.inn_es;
    }
    return item.inn_es;
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Escape") {
      setOpen(false);
      setActiveIndex(-1);
      return;
    }
    if (open && suggestions.length > 0) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIndex((prev) => (prev + 1) % suggestions.length);
        return;
      }
      if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIndex((prev) => (prev <= 0 ? suggestions.length - 1 : prev - 1));
        return;
      }
      if (e.key === "Enter") {
        e.preventDefault();
        if (activeIndex >= 0 && activeIndex < suggestions.length) {
          const picked = suggestions[activeIndex];
          selectMedication(suggestionChipLabel(picked), true, picked.default_indications);
        } else if (query.trim()) {
          selectMedication(query.trim(), false);
        }
        return;
      }
    }
    if (e.key === "Enter") {
      e.preventDefault();
      if (query.trim()) {
        selectMedication(query.trim());
      }
    }
  };

  const handleConfirmSaveProfile = (forceOverwrite = false) => {
    const clean = profileLabelInput.trim() || (viewMode === "caregiver" ? "Familiar en casa" : "Mi botiquín");
    const isUpdatingExisting = savedProfiles.some(
      (p) => p.label.toLowerCase() === clean.toLowerCase(),
    );
    if (!isUpdatingExisting && savedProfiles.length >= 5 && !forceOverwrite) {
      setConfirmOverwriteOldest(true);
      return;
    }
    onSaveProfile(clean);
    setProfileLabelInput("");
    setShowSavePrompt(false);
    setConfirmOverwriteOldest(false);
    setCabinetFeedback(`Botiquín "${clean}" guardado solo en este dispositivo.`);
    setTimeout(() => setCabinetFeedback(null), 2800);
  };

  const getStage = (name: string): TreatmentStage => {
    const key = name.toLowerCase();
    if (stages[key]) return stages[key];
    return chronicMedications.some((c) => c.toLowerCase() === key) ? "chronic_months" : "to_start";
  };

  const handleSubmitQuickTest = () => {
    const clean = quickQuery.trim();
    if (!clean || loading) return;
    onQuickTestDrug(clean);
    setQuickQuery("");
  };

  const indicationLabel = (code?: string) => {
    if (!code) return null;
    const found = indications.find((i) => i.code === code);
    if (!found) return null;
    return viewMode === "professional" ? found.clinical_es : found.plain_es;
  };

  const headingLabel =
    viewMode === "caregiver"
      ? "1. ¿Qué medicamentos toma la persona que cuidas (y cuál es nuevo)?"
      : viewMode === "professional"
        ? isHospitalMode
          ? "1. Kardex hospitalario / UCI: ingresa o pega el esquema completo (hasta 40 fármacos · 0 % PHI)"
          : "1. Conciliación terapéutica: medicación crónica y prescripciones nuevas (opcional: dosis + indicación)"
        : "1. ¿Qué medicamento o medicamentos tomas (o vas a iniciar)?";

  const localizedPlaceholder =
    COUNTRY_PLACEHOLDERS[countryIso2.toUpperCase()] ||
    "Ej: Omeprazol, Atorvastatina 40 mg, Losartán, Paracetamol, Tapsin, Enantyum...";

  const lowerMeds = medications.map((m) => m.toLowerCase());
  const hasPde5 = lowerMeds.some(
    (m) => m.includes("sildenafil") || m.includes("tadalafil") || m.includes("viagra") || m.includes("cialis"),
  );
  const hasNitrateOrAlpha = lowerMeds.some(
    (m) =>
      m.includes("isosorbid") ||
      m.includes("nitroglicerin") ||
      m.includes("cafinitrin") ||
      m.includes("nicorandil") ||
      m.includes("tamsulosin") ||
      m.includes("doxazosin"),
  );
  const hasSemaglutide = lowerMeds.some(
    (m) => m.includes("semaglutid") || m.includes("ozempic") || m.includes("wegovy") || m.includes("rybelsus"),
  );
  const hasRybelsusExplicit = lowerMeds.some((m) => m.includes("rybelsus"));

  return (
    <div className="space-y-4">
      <div>
        <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
          <label htmlFor="drug-search" className="text-sm font-semibold text-slate-900">
            {headingLabel}
          </label>
          <span
            className={`text-xs ${
              isHospitalMode
                ? "rounded-full bg-indigo-50 px-2.5 py-0.5 font-bold text-indigo-950 ring-1 ring-indigo-300"
                : "text-slate-600"
            }`}
          >
            {medications.length}/{maxMedications} activos{isHospitalMode ? " · Hospitalario" : ""}
          </span>
        </div>

        {/* Clear Category Filter: All vs Medications vs Supplements/Vitamins */}
        <div className="mb-2 flex flex-wrap items-center gap-1.5" role="group" aria-label="Filtrar buscador por categoría">
          {(
            [
              {
                id: "all",
                label: locale === "en" ? "All" : locale === "pt" ? "Todos" : "Todos",
              },
              {
                id: "medication",
                label: locale === "en" ? "Medications" : locale === "pt" ? "Medicamentos" : "Medicamentos",
              },
              {
                id: "supplement",
                label:
                  locale === "en"
                    ? "Supplements & Vitamins"
                    : locale === "pt"
                      ? "Suplementos e Vitaminas"
                      : "Suplementos y Vitaminas",
              },
            ] as const
          ).map((catOpt) => {
            const active = searchCategory === catOpt.id;
            return (
              <button
                key={catOpt.id}
                type="button"
                aria-pressed={active}
                onClick={() => setSearchCategory(catOpt.id)}
                className={`inline-flex min-h-[30px] items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold transition ${
                  active
                    ? catOpt.id === "supplement"
                      ? "bg-emerald-800 text-white shadow-2xs"
                      : "bg-slate-900 text-white shadow-2xs"
                    : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                {catOpt.id === "supplement" && <Leaf className="h-3 w-3" aria-hidden="true" />}
                {catOpt.id === "medication" && <Pill className="h-3 w-3" aria-hidden="true" />}
                {catOpt.label}
              </button>
            );
          })}
        </div>

        {/* Isolated relative container: dropdown ALWAYS anchors right below #drug-search! */}
        <div ref={boxRef} className="relative">
          <div className="flex gap-1.5 sm:gap-2">
            <div className="relative min-w-0 flex-1">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
                aria-hidden="true"
              />
              <input
                id="drug-search"
                type="text"
                role="combobox"
                aria-autocomplete="list"
                aria-expanded={open}
                aria-controls={listboxId}
                aria-activedescendant={
                  open && activeIndex >= 0 ? `${listboxId}-opt-${activeIndex}` : undefined
                }
                autoComplete="off"
                autoCorrect="off"
                autoCapitalize="none"
                spellCheck={false}
                enterKeyHint="search"
                disabled={atLimit}
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setSuggestions([]);
                  setActiveIndex(-1);
                  setOpen(false);
                  setSuggestStatus("idle");
                }}
                onFocus={(e) => {
                  if (suggestions.length > 0 || searchError) setOpen(true);
                  if (typeof window !== "undefined" && window.innerWidth < 640) {
                    e.currentTarget.scrollIntoView({ behavior: "smooth", block: "nearest" });
                  }
                }}
                onKeyDown={handleKeyDown}
                placeholder={
                  atLimit
                    ? `Max ${maxMedications}`
                    : locale === "es"
                      ? localizedPlaceholder
                      : t.hero.searchPlaceholder
                }
                className="min-h-[44px] w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-9 pr-3 text-base text-slate-900 placeholder:text-slate-500 focus:border-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-600/20 disabled:bg-slate-100 sm:pl-10 sm:pr-4 sm:text-sm"
              />
            </div>
            <button
              type="button"
              onClick={() => query.trim() && selectMedication(query.trim())}
              disabled={!query.trim() || atLimit}
              aria-label={locale === "en" ? "Add medication" : locale === "pt" ? "Adicionar medicamento" : "Agregar medicamento"}
              className="inline-flex min-h-[44px] shrink-0 items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-3 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-40 sm:px-4"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              <span className="hidden xs:inline sm:inline">
                {locale === "en" ? "Add" : locale === "pt" ? "Adicionar" : "Agregar"}
              </span>
            </button>
            <button
              type="button"
              disabled={atLimit}
              onClick={() => setShowScanner((s) => !s)}
              aria-label={
                locale === "en"
                  ? "Scan box, prescription, or pharmacy receipt"
                  : locale === "pt"
                    ? "Escanear caixa, receita ou recibo"
                    : "Escanear caja, receta médica o boleta de compra"
              }
              title={
                locale === "en"
                  ? "Photo/PDF reader for boxes, prescriptions & receipts (100% local Zero-PHI) + barcode/QR"
                  : locale === "pt"
                    ? "Leitor de foto/PDF de caixas, receitas e recibos (100% local 0% PHI) + código/QR"
                    : "Lector de foto/PDF de cajas, recetas médicas y boletas (100 % local 0 % PHI) + código/QR"
              }
              className="inline-flex min-h-[44px] min-w-[44px] shrink-0 items-center justify-center gap-1.5 rounded-xl border border-teal-300 bg-teal-50 px-2.5 py-2.5 text-xs font-semibold text-teal-950 transition hover:bg-teal-100 disabled:opacity-40 sm:px-3"
            >
              <ScanBarcode className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">
                {locale === "en" ? "Box / Rx" : locale === "pt" ? "Caixa / receita" : "Caja / receta"}
              </span>
            </button>
            {viewMode === "professional" && onBulkAddMedications && (
              <button
                type="button"
                disabled={atLimit}
                onClick={() => setShowBulkPaste((s) => !s)}
                aria-label={
                  locale === "en"
                    ? "Paste medication list or prescription"
                    : locale === "pt"
                      ? "Colar lista de medicamentos ou receita"
                      : "Pegar lista rápida de medicamentos o receta"
                }
                title={
                  locale === "en"
                    ? "Paste a medication list from WhatsApp, email, or prescription"
                    : locale === "pt"
                      ? "Colar lista de remédios do WhatsApp ou receita"
                      : "Pegar una lista de remedios desde WhatsApp o receta"
                }
                className="inline-flex min-h-[44px] min-w-[44px] shrink-0 items-center justify-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-2.5 py-2.5 text-xs font-bold text-indigo-950 transition hover:bg-indigo-100 disabled:opacity-40 sm:px-3"
              >
                <ClipboardList className="h-4 w-4" aria-hidden="true" />
                <span className="hidden sm:inline">
                  {locale === "en" ? "Paste list" : locale === "pt" ? "Colar lista" : "Pegar lista"}
                </span>
              </button>
            )}
          </div>

          {viewMode === "professional" && showBulkPaste && onBulkAddMedications && (
            <div className="mt-2 space-y-2 rounded-xl border border-indigo-300 bg-indigo-50/70 p-3 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-indigo-950">
                  {isHospitalMode
                    ? locale === "en"
                      ? "Paste Kardex / inpatient orders (up to 40 drugs · strips patient/bed headers & IV/PO routes locally · Zero-PHI)"
                      : locale === "pt"
                        ? "Colar prescrição hospitalar / Kardex (até 40 fármacos · remove cabeçalhos e vias IV/VO localmente · 0% PHI)"
                        : "Pegar Kardex, epicrisis o indicaciones médicas (hasta 40 fármacos · limpia encabezados/RUT/cama y vías IV/VO/SNG en tu equipo · 0 % PHI)"
                    : locale === "en"
                      ? "Paste medication list or prescription (comma or new line · doses extracted automatically · Zero-PHI)"
                      : locale === "pt"
                        ? "Colar lista de medicamentos ou receita (vírgula ou linha · doses extraídas automaticamente · 0% PHI)"
                        : "Pegar lista, receta o mensaje de WhatsApp (separados por coma o línea · se extraen dosis automáticamente)"}
                </span>
                <button
                  type="button"
                  onClick={() => setShowBulkPaste(false)}
                  className="text-slate-500 hover:text-slate-800"
                  aria-label="Cerrar pegado rápido"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
              <textarea
                rows={isHospitalMode ? 5 : 3}
                value={bulkPasteText}
                onChange={(e) => setBulkPasteText(e.target.value)}
                placeholder={
                  isHospitalMode
                    ? "Ej. Kardex Sala/UCI (1 por línea o separados por coma):\nMeropenem 1 g IV c/8h\nVancomicina 1 g IV c/12h\nFurosemida 40 mg IV\nEnoxaparina 40 mg SC\nNoradrenalina BIC\nPropofol BIC"
                    : "Ej:\nLosartán 50 mg\nMetformina 850 mg\nAtorvastatina 40 mg\nClopidogrel 75 mg"
                }
                className="w-full rounded-lg border border-indigo-200 bg-white px-3 py-2 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-600 focus:outline-none"
              />
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-[11px] text-indigo-900">
                  {parseBulkMedicationList(bulkPasteText, maxMedications).length}{" "}
                  {locale === "en"
                    ? `medication(s) detected (max ${maxMedications}) · Zero-PHI`
                    : locale === "pt"
                      ? `medicamento(s) detectado(s) (máx. ${maxMedications}) · 0% PHI`
                      : `fármaco(s) detectado(s) (máx. ${maxMedications}) · 0 % PHI en servidor`}
                </span>
                <button
                  type="button"
                  disabled={parseBulkMedicationList(bulkPasteText, maxMedications).length === 0}
                  onClick={() => {
                    const parsed = parseBulkMedicationList(bulkPasteText, maxMedications);
                    if (parsed.length > 0) {
                      const remainingSlots = Math.max(0, maxMedications - medications.length);
                      const addedCount = Math.min(parsed.length, remainingSlots);
                      onBulkAddMedications(parsed);
                      setBulkPasteText("");
                      setShowBulkPaste(false);
                      setSearchNotice(
                        addedCount < parsed.length
                          ? `Agregados ${addedCount} de ${parsed.length} fármacos (tope ${maxMedications} alcanzado).`
                          : `Agregados ${addedCount} fármacos desde lista pegada.`,
                      );
                    }
                  }}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-lg bg-indigo-800 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-indigo-900 disabled:opacity-40"
                >
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                  {locale === "en"
                    ? "Load list into regimen"
                    : locale === "pt"
                      ? "Carregar lista no esquema"
                      : "Cargar lista al esquema"}
                </button>
              </div>
            </div>
          )}

          {open && (
            <div
              id={listboxId}
              role="listbox"
              className="absolute left-0 right-0 top-full z-40 mt-1.5 max-h-[38dvh] overflow-y-auto rounded-xl border border-slate-300 bg-white p-1.5 shadow-2xl sm:max-h-72"
            >
              {searching && (
                <div className="px-3 py-2.5 text-xs text-slate-600">Buscando principios activos y marcas…</div>
              )}
              {!searching && searchError && (
                <div className="px-3 py-2.5 text-xs text-amber-900">
                  No se pudieron cargar sugerencias en línea. Igualmente puedes presionar <strong>Enter</strong> o <strong>+</strong> con el principio activo de la caja.
                </div>
              )}
              {!searching && !searchError && suggestions.length === 0 && query.trim().length >= 2 && (
                <div className="space-y-2 px-3 py-2.5 text-xs text-slate-700">
                  <p>
                    {viewMode === "professional" ? (
                      <>
                        Sin coincidencias directas en el Cubo Curado para &ldquo;{query.trim()}&rdquo;. Prueba escribiendo la <strong>DCI / principio activo</strong> (p. ej. <em>paracetamol</em>, <em>losartán</em>, <em>amoxicilina</em>) o presiona <strong>Enter</strong> para intentarlo igual.
                      </>
                    ) : (
                      <>
                        No reconocí la marca &ldquo;{query.trim()}&rdquo; directamente. Mira en la caja la <strong>letra pequeña debajo de la marca</strong> (principio activo, p. ej. <em>paracetamol</em>, <em>ibuprofeno</em>, <em>losartán</em>) o presiona <strong>Enter</strong> para intentarlo igual.
                      </>
                    )}
                  </p>
                  <div className="flex flex-wrap items-center gap-2">
                    {suggestStatus === "sent" ? (
                      <span className="inline-flex items-center gap-1 font-semibold text-teal-800">
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                        Sugerencia anónima registrada para la próxima actualización del Cubo.
                      </span>
                    ) : (
                      <button
                        type="button"
                        disabled={suggestStatus === "sending"}
                        onClick={() => void handleSuggestFromEmpty()}
                        className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-teal-300 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-950 transition hover:bg-teal-100 disabled:opacity-50"
                      >
                        <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                        {suggestStatus === "sending" ? "Enviando..." : "Sugerir esta marca al Cubo (0 % PHI)"}
                      </button>
                    )}
                  </div>
                </div>
              )}
              {suggestions.map((item, index) => {
                const highlighted = index === activeIndex;
                const chipLabel = suggestionChipLabel(item);
                const alreadyListed = isMedicationAlreadyListed(chipLabel) || isMedicationAlreadyListed(item.inn_es);
                return (
                  <button
                    key={`${item.inn_en}-${item.rxcui ?? item.inn_es}-${index}`}
                    id={`${listboxId}-opt-${index}`}
                    role="option"
                    aria-selected={highlighted}
                    type="button"
                    onMouseEnter={() => setActiveIndex(index)}
                    onClick={() => selectMedication(chipLabel, true, item.default_indications)}
                    className={`flex min-h-[44px] w-full items-center justify-between gap-2 rounded-lg px-3 py-2 text-left transition ${
                      highlighted ? "bg-teal-50 ring-1 ring-teal-300" : "hover:bg-slate-50"
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-sm font-semibold text-slate-900">{item.inn_es}</span>
                        {item.product_category === "supplement" ? (
                          <>
                            <span className="inline-flex items-center gap-0.5 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-950 ring-1 ring-emerald-300">
                              <Leaf className="h-3 w-3" aria-hidden="true" />
                              {locale === "en" ? "Supplement" : "Suplemento"}
                            </span>
                            {item.dual_regulatory_status && (
                              <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-bold text-amber-950 ring-1 ring-amber-300">
                                {locale === "en"
                                  ? "Also exists as Rx drug"
                                  : locale === "pt"
                                    ? "Também existe como medicamento"
                                    : "También existe como medicamento"}
                              </span>
                            )}
                          </>
                        ) : (
                          !item.is_combo && (
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                item.dual_regulatory_status
                                  ? "bg-indigo-100 text-indigo-950 ring-1 ring-indigo-300"
                                  : "bg-slate-100 font-semibold text-slate-600"
                              }`}
                            >
                              {item.dual_regulatory_status
                                ? locale === "en"
                                  ? "Registered Medication"
                                  : "Medicamento registrado"
                                : locale === "en"
                                  ? "Medication"
                                  : "Medicamento"}
                            </span>
                          )
                        )}
                        {alreadyListed && (
                          <span className="inline-flex items-center gap-0.5 rounded bg-emerald-100 px-1.5 py-0.5 text-[11px] font-semibold text-emerald-900">
                            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            Ya en tu lista
                          </span>
                        )}
                        {item.is_combo && (
                          <span className="inline-flex items-center gap-0.5 rounded bg-indigo-100 px-1.5 py-0.5 text-xs font-semibold text-indigo-900">
                            <Layers className="h-3 w-3" aria-hidden="true" />
                            Combinado
                          </span>
                        )}
                        {item.matched_alias && (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-700">
                            {item.matched_alias.startsWith("¿") ? item.matched_alias : `marca: ${item.matched_alias}`}
                          </span>
                        )}
                        {viewMode === "professional" && item.has_cpic_guideline && (
                          <span className="inline-flex items-center gap-0.5 rounded bg-teal-100 px-1.5 py-0.5 text-xs font-semibold text-teal-900">
                            <Dna className="h-3 w-3" aria-hidden="true" />
                            PGx
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-600">
                        {viewMode === "professional"
                          ? item.therapeutic_class_es
                          : item.patient_role_es || item.therapeutic_class_es}
                      </p>
                    </div>
                    {viewMode === "professional" && (
                      <span className="shrink-0 font-mono-code text-xs text-slate-600">
                        {item.source === "rxnorm_live" ? "RxNorm" : item.rxcui ? `RxCUI ${item.rxcui}` : ""}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {showScanner && (
          <div className="mt-2.5">
            <BoxBarcodeScanner
              countryIso2={countryIso2}
              existingMedications={medications}
              resolvedDrugInns={resolvedDrugInns}
              agreedPlan={agreedPlan}
              maxMedications={maxMedications}
              onResolvedIngredients={(ings, doseText) => {
                ings.forEach((ing) => {
                  onAddMedication(ing);
                  if (doseText && ings.length === 1) onSetDose(ing, doseText);
                });
              }}
              onBulkResolvedItems={onBulkAddMedications}
              onQuickTestDrug={onQuickTestDrug}
              onImportPascalCaseUrl={onImportPascalCaseUrl}
              onClose={() => setShowScanner(false)}
            />
          </div>
        )}

        {searchNotice && (
          <p className="mt-1.5 flex items-center gap-1.5 rounded-lg border border-teal-200 bg-teal-50 px-2.5 py-1.5 text-xs font-medium text-teal-950">
            <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
            {searchNotice}
          </p>
        )}

        <p className="mt-1.5 text-xs text-slate-600">
          Escribe marca, principio activo o <strong>combinación en 1 pastilla</strong> (ej.{" "}
          <em>Pylera</em>, <em>Biktarvy</em>, <em>TLD</em>, <em>Exforge</em>,{" "}
          <em>Janumet</em>, <em>Tapsin</em>).{" "}
          {viewMode !== "professional" && (
            <span className="hidden font-medium text-teal-900 sm:inline">
              Si alguno fue sugerido en la farmacia o por un conocido, márcalo abajo sin juicios: Pascal te orienta con evidencia.
            </span>
          )}
        </p>

        {/* Collapsible Fixed-Dose Combination (FDC) Quick Explorer */}
        <details className="group mt-2 rounded-xl border border-indigo-200/80 bg-indigo-50/40 px-3 py-2 text-xs">
          <summary className="flex min-h-[36px] cursor-pointer list-none items-center justify-between gap-2 font-semibold text-indigo-950 hover:text-indigo-800">
            <span className="inline-flex flex-wrap items-center gap-1.5">
              <Layers className="h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
              <span>Combinaciones en 1 pastilla</span>
              <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-bold text-indigo-800 ring-1 ring-indigo-200">
                {viewMode === "professional"
                  ? `${CATALOG_METRICS.combos} FDC · Pylera · VIH · TB · Cardio`
                  : `${CATALOG_METRICS.combos} combinados · Pylera · Cardio · VIH`}
              </span>
            </span>
            <ChevronDown className="h-4 w-4 shrink-0 text-indigo-600 transition-transform group-open:rotate-180" aria-hidden="true" />
          </summary>

          <div className="mt-2.5 space-y-2.5 border-t border-indigo-200/70 pt-2.5">
            <p className="text-xs text-slate-700">
              Al agregar cualquiera de estas presentaciones, <strong>Pascal la desempaqueta automáticamente</strong> en todos sus principios activos para revisar interacciones ocultas y horarios.
            </p>
            <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Categorías de combinaciones fijas">
              {FDC_QUICK_GROUPS.map((grp) => {
                const active = activeFdcTab === grp.id;
                return (
                  <button
                    key={grp.id}
                    type="button"
                    role="tab"
                    aria-selected={active}
                    onClick={() => setActiveFdcTab(grp.id)}
                    className={`min-h-[36px] rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                      active
                        ? "bg-indigo-800 text-white shadow-2xs"
                        : "bg-white text-indigo-950 ring-1 ring-indigo-200 hover:bg-indigo-100/70"
                    }`}
                  >
                    {grp.label}
                  </button>
                );
              })}
            </div>

            {FDC_QUICK_GROUPS.filter((g) => g.id === activeFdcTab).map((grp) => (
              <div key={grp.id} className="flex flex-wrap gap-1.5">
                {grp.items.map((item) => {
                  const alreadyIn = isMedicationAlreadyListed(item.addValue);
                  return (
                    <button
                      key={item.addValue}
                      type="button"
                      disabled={atLimit || alreadyIn}
                      title={`${item.display}: ${item.hint}`}
                      onClick={() => {
                        onAddMedication(item.addValue);
                        setSearchNotice(`Agregado: ${item.display} (${item.hint}).`);
                      }}
                      className={`inline-flex min-h-[36px] items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                        alreadyIn
                          ? "bg-emerald-100 text-emerald-900 ring-1 ring-emerald-300"
                          : "bg-white text-slate-800 ring-1 ring-indigo-200 hover:border-indigo-400 hover:bg-indigo-100/60 hover:text-indigo-950 disabled:opacity-50"
                      }`}
                    >
                      {alreadyIn ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                      ) : (
                        <Plus className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                      )}
                      <span>{item.display}</span>
                    </button>
                  );
                })}
              </div>
            ))}
          </div>
        </details>

        {/* Collapsible Differentiated Explorer: Supplements, Vitamins & Herbal Products (37) */}
        <details className="group mt-2 rounded-xl border border-emerald-200/90 bg-emerald-50/45 px-3 py-2 text-xs">
          <summary className="flex min-h-[36px] cursor-pointer list-none items-center justify-between gap-2 font-semibold text-emerald-950 hover:text-emerald-800">
            <span className="inline-flex flex-wrap items-center gap-1.5">
              <Leaf className="h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
              <span>
                {locale === "en"
                  ? "Supplements, Vitamins & Herbals"
                  : locale === "pt"
                    ? "Suplementos, Vitaminas e Fitoterápicos"
                    : "Suplementos, Vitaminas y Fitoterápicos"}
              </span>
              <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-bold text-emerald-900 ring-1 ring-emerald-300">
                {CATALOG_METRICS.supplements} · Biotina · Vit. K · Magnesio · Cúrcuma · Levadura roja
              </span>
            </span>
            <ChevronDown className="h-4 w-4 shrink-0 text-emerald-700 transition-transform group-open:rotate-180" aria-hidden="true" />
          </summary>

          <div className="mt-2.5 space-y-2.5 border-t border-emerald-200/70 pt-2.5">
            <p className="rounded-lg bg-white/90 px-2.5 py-1.5 text-[11px] leading-relaxed text-emerald-950 ring-1 ring-emerald-200">
              <strong>Diferenciación clara:</strong> los suplementos, vitaminas y plantas medicinales{" "}
              <strong>NO son medicamentos</strong> ni sustituyen tratamientos médicos, pero <strong>SÍ pueden bloquear la absorción</strong> de fármacos, duplicar efectos o alterar exámenes de sangre (ej. biotina en TSH/troponina).
            </p>
            <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Categorías de suplementos y vitaminas">
              {(
                [
                  { id: "vitamin", label: "Vitaminas (10)" },
                  { id: "mineral", label: "Minerales (6)" },
                  { id: "herbal", label: "Fitoterápicos / Plantas (12)" },
                  { id: "nutraceutical", label: "Nutracéuticos / Fibra (9)" },
                ] as const
              ).map((tab) => {
                const active = activeSuppTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    aria-selected={active}
                    onClick={() => setActiveSuppTab(tab.id)}
                    className={`min-h-[34px] rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                      active
                        ? "bg-emerald-800 text-white shadow-2xs"
                        : "bg-white text-emerald-950 ring-1 ring-emerald-200 hover:bg-emerald-100/70"
                    }`}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </div>

            {(
              {
                vitamin: [
                  { add: "Biotina", label: "Biotina (Vit. B7)", hint: "Altera TSH/troponina" },
                  { add: "Vitamina D3", label: "Vitamina D3", hint: "Hueso / inmunidad" },
                  { add: "Vitamina B12", label: "Vitamina B12", hint: "Metformina / IBP" },
                  { add: "Ácido fólico", label: "Ácido fólico (B9)", hint: "Embarazo / Metotrexato" },
                  { add: "Vitamina K", label: "Vitamina K (K1/K2)", hint: "Antagoniza warfarina" },
                  { add: "Vitamina C", label: "Vitamina C", hint: "Ayuda absorción hierro" },
                  { add: "Vitamina E", label: "Vitamina E", hint: "Sangrado en dosis altas" },
                  { add: "Complejo B", label: "Vitamina B1 / Complejo B", hint: "Neurobión / B-complex" },
                  { add: "Piridoxina", label: "Vitamina B6", hint: "Embarazo / neuropatía" },
                  { add: "Multivitamínico", label: "Multivitamínico (Centrum/Supradyn)", hint: "Contiene Ca/Fe/Mg/Zn" },
                ],
                mineral: [
                  { add: "Magnesio", label: "Magnesio", hint: "Quelación tiroides/VIH" },
                  { add: "Calcio", label: "Calcio", hint: "Separar ≥4 h levotiroxina" },
                  { add: "Hierro", label: "Hierro (sulfato ferroso)", hint: "Separar ≥4 h levotiroxina" },
                  { add: "Zinc", label: "Zinc", hint: "Separar antibióticos" },
                  { add: "Cloruro de potasio", label: "Potasio (suplemento)", hint: "Vigilar con IECA/ARA-II" },
                  { add: "Selenio", label: "Selenio", hint: "Soporte tiroideo" },
                ],
                herbal: [
                  { add: "Arroz de levadura roja", label: "Arroz de levadura roja", hint: "Estatina oculta (Monacolina K)" },
                  { add: "Hierba de San Juan", label: "Hierba de San Juan", hint: "Inductor fuerte CYP3A4" },
                  { add: "Ginkgo biloba", label: "Ginkgo biloba", hint: "Riesgo sangrado" },
                  { add: "Cúrcuma", label: "Cúrcuma / Curcumina", hint: "Precaución anticoagulantes" },
                  { add: "Berberina", label: "Berberina", hint: "Inhibidor CYP3A4 / glucosa" },
                  { add: "Ashwagandha", label: "Ashwagandha", hint: "Tiroides / sedación" },
                  { add: "Valeriana", label: "Valeriana / Pasiflora", hint: "Sedación aditiva" },
                  { add: "Ginseng", label: "Ginseng", hint: "Reduce INR warfarina" },
                  { add: "Ajo concentrado", label: "Ajo concentrado", hint: "Antiplaquetario" },
                  { add: "Extracto de té verde", label: "Extracto té verde (EGCG)", hint: "OATP1A2 / hígado" },
                  { add: "Cardo mariano", label: "Cardo mariano", hint: "Silimarina" },
                  { add: "Arándano rojo", label: "Arándano rojo (Cranberry)", hint: "Control INR con warfarina" },
                ],
                nutraceutical: [
                  { add: "Omega-3", label: "Omega-3 / Aceite pescado", hint: "Vigilar sangrado dosis altas" },
                  { add: "Melatonina", label: "Melatonina", hint: "Sueño / CYP1A2" },
                  { add: "Coenzima Q10", label: "Coenzima Q10", hint: "Vigilar INR con warfarina" },
                  { add: "Glucosamina", label: "Glucosamina / Condroitina", hint: "Sube INR con warfarina" },
                  { add: "Carbón activado", label: "Carbón activado", hint: "Separar ≥3 h de TODO fármaco" },
                  { add: "Psyllium", label: "Psyllium / Fibra (Metamucil)", hint: "Separar ≥2 h levotiroxina" },
                  { add: "Probióticos", label: "Probióticos (Floratil/BioGaia)", hint: "Separar ≥2 h antibióticos" },
                  { add: "CBD", label: "CBD / Cannabidiol", hint: "Inhibidor CYP2C19/3A4" },
                  { add: "Colágeno", label: "Colágeno hidrolizado", hint: "Bajo riesgo interacción" },
                ],
              } as const
            )[activeSuppTab].map((s) => {
              const alreadyIn = isMedicationAlreadyListed(s.add);
              return (
                <button
                  key={s.add}
                  type="button"
                  disabled={atLimit || alreadyIn}
                  title={s.hint}
                  onClick={() => {
                    onAddMedication(s.add);
                    setSearchNotice(`Suplemento agregado: ${s.label} (${s.hint}).`);
                  }}
                  className={`mr-1.5 mb-1.5 inline-flex min-h-[34px] items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    alreadyIn
                      ? "bg-emerald-200 text-emerald-950 ring-1 ring-emerald-400"
                      : "bg-white text-slate-800 ring-1 ring-emerald-200 hover:bg-emerald-100/70 disabled:opacity-50"
                  }`}
                >
                  {alreadyIn ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-800" aria-hidden="true" />
                  ) : (
                    <Leaf className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                  )}
                  <span>{s.label}</span>
                </button>
              );
            })}
          </div>
        </details>
      </div>

      {/* Multi-profile local family cabinets + selected medications with 1-tap Purpose & Dose */}
      <div className="space-y-3 rounded-xl border border-dashed border-slate-300 bg-slate-50/80 p-3">
        {/* Local Family Cabinets Strip */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-2.5">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-700">
              <FolderHeart className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
              {isHospitalMode
                ? `Esquemas guardados · 0 % PHI (${savedProfiles.length}/5):`
                : viewMode === "professional"
                  ? `Esquemas en este dispositivo (${savedProfiles.length}/5):`
                  : `Botiquines en este dispositivo (${savedProfiles.length}/5):`}
            </span>
            {savedProfiles.length === 0 ? (
              <span className="text-xs text-slate-500">ninguno guardado aún</span>
            ) : (
              savedProfiles.map((prof) => {
                const isActive = prof.id === activeProfileId;
                const confirming = confirmDeleteProfileId === prof.id;
                return (
                  <span
                    key={prof.id}
                    className={`inline-flex min-h-[38px] items-center rounded-lg text-xs font-semibold ring-1 ${
                      isActive
                        ? "bg-amber-100 text-amber-950 ring-amber-400"
                        : "bg-white text-slate-800 ring-slate-300"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setConfirmDeleteProfileId(null);
                        onLoadProfile(prof.id);
                      }}
                      className="min-h-[38px] px-2.5 py-1 hover:underline"
                    >
                      {prof.label} ({prof.medications.length})
                    </button>
                    {confirming ? (
                      <span className="inline-flex items-center gap-1 border-l border-rose-200 bg-rose-50 px-1.5 py-1">
                        <button
                          type="button"
                          onClick={() => {
                            setConfirmDeleteProfileId(null);
                            onDeleteProfile(prof.id);
                          }}
                          className="rounded bg-rose-700 px-2 py-0.5 text-[11px] font-bold text-white hover:bg-rose-800"
                        >
                          Borrar
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteProfileId(null)}
                          className="rounded px-1.5 py-0.5 text-[11px] text-slate-600 hover:bg-white"
                        >
                          No
                        </button>
                      </span>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setConfirmDeleteProfileId(prof.id)}
                        aria-label={`Borrar perfil ${prof.label}`}
                        className="inline-flex min-h-[38px] min-w-[34px] items-center justify-center px-1.5 text-slate-500 hover:text-rose-800"
                      >
                        <X className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                    )}
                  </span>
                );
              })
            )}
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {medications.length > 0 && (
              <>
                <button
                  type="button"
                  onClick={() => {
                    const activeProf = savedProfiles.find((p) => p.id === activeProfileId);
                    if (!showSavePrompt && activeProf) {
                      setProfileLabelInput(activeProf.label);
                    }
                    setShowSavePrompt((s) => !s);
                  }}
                  className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
                >
                  <Bookmark className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  {viewMode === "professional"
                    ? activeProfileId
                      ? "Actualizar esquema"
                      : "Guardar esquema"
                    : activeProfileId
                      ? "Actualizar botiquín"
                      : "Guardar botiquín"}
                </button>
                <button
                  type="button"
                  onClick={onClearAll}
                  className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-rose-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-800 hover:bg-rose-50"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Limpiar lista
                </button>
              </>
            )}
            {onReplaceSavedProfiles && (
              <button
                type="button"
                onClick={() => {
                  setShowBackupBox((b) => !b);
                  setBackupStatus(null);
                }}
                className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-teal-200 bg-teal-50/80 px-2.5 py-1.5 text-xs font-semibold text-teal-950 hover:bg-teal-100"
              >
                <Lock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Respaldo PIN
              </button>
            )}
            {savedProfiles.length > 0 &&
              (confirmPurge ? (
                <span className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-rose-50 px-2 py-1 text-xs">
                  <span className="font-semibold text-rose-900">¿Borrar todo?</span>
                  <button
                    type="button"
                    onClick={() => {
                      setConfirmPurge(false);
                      onPurgeLocalData();
                    }}
                    className="rounded bg-rose-700 px-2 py-0.5 font-bold text-white hover:bg-rose-800"
                  >
                    Sí
                  </button>
                  <button
                    type="button"
                    onClick={() => setConfirmPurge(false)}
                    className="rounded px-1.5 py-0.5 font-semibold text-slate-700 hover:bg-white"
                  >
                    No
                  </button>
                </span>
              ) : (
                <button
                  type="button"
                  onClick={() => setConfirmPurge(true)}
                  className="min-h-[38px] rounded-lg px-2 py-1.5 text-xs font-medium text-slate-600 underline hover:text-rose-800"
                >
                  Borrar datos locales
                </button>
              ))}
          </div>
        </div>

        {showBackupBox && onReplaceSavedProfiles && (
          <div className="space-y-2 rounded-lg border border-teal-200 bg-white p-2.5 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-bold text-teal-950">
                Respaldo cifrado AES-256-GCM (protege tus botiquines si cambias de celular o Safari limpia caché · 0 % PHI)
              </span>
              <button
                type="button"
                onClick={() => setShowBackupBox(false)}
                className="text-slate-500 hover:text-slate-800"
                aria-label="Cerrar respaldo cifrado"
              >
                <X className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
            <input
              ref={backupFileInputRef}
              type="file"
              accept=".json,application/json"
              onChange={(e) => void handleImportBackupFile(e)}
              className="hidden"
            />
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="password"
                value={backupPin}
                onChange={(e) => setBackupPin(e.target.value)}
                placeholder="PIN (mín. 4 caracteres)"
                aria-label="PIN para cifrar o descifrar respaldo de botiquines"
                className="min-h-[38px] w-44 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900"
              />
              <button
                type="button"
                disabled={backupPin.trim().length < 4 || savedProfiles.length === 0}
                onClick={() => void handleExportProfilesBackup()}
                className="inline-flex min-h-[38px] items-center gap-1 rounded-lg bg-teal-800 px-3 py-1.5 font-bold text-white hover:bg-teal-900 disabled:opacity-40"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Exportar ({savedProfiles.length})
              </button>
              <button
                type="button"
                disabled={backupPin.trim().length < 4}
                onClick={() => backupFileInputRef.current?.click()}
                className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-teal-300 bg-teal-50 px-3 py-1.5 font-bold text-teal-950 hover:bg-teal-100 disabled:opacity-40"
              >
                <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                Restaurar archivo
              </button>
            </div>
            {backupStatus && (
              <p
                role="status"
                className={`rounded-lg px-2.5 py-1.5 text-[11px] font-semibold ${
                  backupStatus.ok
                    ? "bg-emerald-50 text-emerald-900 ring-1 ring-emerald-200"
                    : "bg-rose-50 text-rose-900 ring-1 ring-rose-200"
                }`}
              >
                {backupStatus.text}
              </p>
            )}
          </div>
        )}

        {showSavePrompt && (
          <div className="space-y-2 rounded-lg bg-white p-2.5 ring-1 ring-teal-300">
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="text"
                maxLength={32}
                value={profileLabelInput}
                onChange={(e) => {
                  setProfileLabelInput(e.target.value);
                  setConfirmOverwriteOldest(false);
                }}
                onKeyDown={(e) => e.key === "Enter" && handleConfirmSaveProfile(false)}
                placeholder='Alias sin nombre real (ej. "Papá 78", "Mi botiquín")'
                className="min-h-[42px] min-w-48 flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-base text-slate-900 sm:text-xs"
              />
              <button
                type="button"
                onClick={() => handleConfirmSaveProfile(false)}
                className="min-h-[42px] rounded-lg bg-teal-800 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-teal-900"
              >
                Guardar solo aquí
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowSavePrompt(false);
                  setConfirmOverwriteOldest(false);
                }}
                className="min-h-[42px] rounded-lg px-2.5 py-1.5 text-xs text-slate-600 hover:bg-slate-100"
              >
                Cancelar
              </button>
            </div>
            {confirmOverwriteOldest && savedProfiles.length >= 5 && (
              <div
                role="alert"
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-950"
              >
                <span>
                  Ya tienes <strong>5/5 botiquines guardados</strong>. Si guardas uno nuevo, se
                  reemplazará el más antiguo (<strong>{savedProfiles[savedProfiles.length - 1]?.label}</strong>).
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => handleConfirmSaveProfile(true)}
                    className="rounded-lg bg-amber-800 px-3 py-1.5 font-bold text-white hover:bg-amber-900"
                  >
                    Sí, reemplazar más antiguo
                  </button>
                  <button
                    type="button"
                    onClick={() => setConfirmOverwriteOldest(false)}
                    className="rounded-lg border border-amber-300 bg-white px-2.5 py-1.5 font-semibold text-amber-950 hover:bg-amber-100"
                  >
                    Cancelar
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {cabinetFeedback && (
          <p className="text-xs font-semibold text-teal-800" role="status">
            {cabinetFeedback}
          </p>
        )}

        {medications.length === 0 ? (
          <p className="flex items-center gap-2 py-1 text-xs text-slate-600">
            <Pill className="h-4 w-4 text-slate-500" aria-hidden="true" />
            Escribe tus medicamentos arriba (genérico o marca comercial), o despliega abajo los ejemplos en 1 clic.
          </p>
        ) : (
          <div className="space-y-3">
            {/* Compact Visual Legend: Clock (Stage) + Doctor / Pharmacy / Self (Origin) */}
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-lg bg-white/80 px-2.5 py-1.5 text-[11px] text-slate-700 ring-1 ring-slate-200/80">
              <span className="font-bold text-slate-900">
                {viewMode === "professional" ? "Marca en cada fármaco:" : "Marca en cada remedio:"}
              </span>
              <span className="inline-flex items-center gap-1 font-medium text-teal-900">
                <Clock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Etapa (por empezar · crónico · puntual)
              </span>
              <span className="text-slate-300" aria-hidden="true">
                |
              </span>
              <span className="inline-flex items-center gap-1 font-medium text-teal-900">
                <Stethoscope className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Médico
              </span>
              <span className="inline-flex items-center gap-1 font-medium text-amber-900">
                <Store className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                Farmacia
              </span>
              <span className="inline-flex items-center gap-1 font-medium text-orange-900">
                <UserRound className="h-3.5 w-3.5 text-orange-700" aria-hidden="true" />
                Propia / tercero
              </span>
            </div>
            {isHospitalMode && medications.length >= 8 && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-indigo-200 bg-indigo-50/60 px-2.5 py-1.5 text-xs">
                <span className="font-bold text-indigo-950">
                  Vista Kardex compacta ({medications.length}/{maxMedications} fármacos)
                </span>
                <div className="relative flex-1 sm:max-w-xs">
                  <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-indigo-500" aria-hidden="true" />
                  <input
                    type="text"
                    value={kardexFilter}
                    onChange={(e) => setKardexFilter(e.target.value)}
                    placeholder="Filtrar fármaco en Kardex…"
                    aria-label="Filtrar fármacos en el Kardex hospitalario"
                    className="w-full rounded-lg border border-indigo-200 bg-white py-1 pl-7 pr-6 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none"
                  />
                  {kardexFilter && (
                    <button
                      type="button"
                      onClick={() => setKardexFilter("")}
                      aria-label="Limpiar filtro"
                      className="absolute right-1.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                    >
                      <X className="h-3 w-3" aria-hidden="true" />
                    </button>
                  )}
                </div>
              </div>
            )}
            <div
              className={
                isHospitalMode
                  ? "grid grid-cols-1 items-start gap-2 sm:grid-cols-2 lg:grid-cols-3"
                  : "flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-start sm:gap-2.5"
              }
            >
              {(isHospitalMode && kardexFilter.trim()
                ? medications.filter((m) => m.toLowerCase().includes(kardexFilter.trim().toLowerCase()))
                : medications
              ).map((med) => {
                const stage = getStage(med);
                const key = med.toLowerCase();
                const curSource: PrescriptionSource = prescriptionSources[key] || "prescribed_md";
                const curPurpose = purposes[key] || "";
                const curDose = doses[key] || "";
                const curPrescriber = prescribers[key] || "";
                const isEditing = editingMed === med;
                const purposeText = indicationLabel(curPurpose);
                const quickChips = !curPurpose ? getQuickPurposeChips(med) : null;
                const activeStageMeta = STAGE_OPTIONS.find((s) => s.value === stage) || STAGE_OPTIONS[0];
                const activeSourceMeta = SOURCE_OPTIONS.find((s) => s.value === curSource) || SOURCE_OPTIONS[0];
                return (
                  <div
                    key={med}
                    className={`flex flex-col gap-2 rounded-xl bg-white p-2.5 text-xs shadow-2xs ring-1 ${
                      stage === "paused_md"
                        ? "border-dashed opacity-85 ring-rose-300"
                        : curSource !== "prescribed_md"
                          ? "ring-amber-400"
                          : "ring-teal-300"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-1.5">
                      <div className="flex min-w-0 flex-1 flex-wrap items-center gap-1.5">
                        <Pill
                          className={`h-3.5 w-3.5 shrink-0 ${
                            stage === "paused_md"
                              ? "text-rose-600"
                              : curSource !== "prescribed_md"
                                ? "text-amber-700"
                                : "text-teal-700"
                          }`}
                          aria-hidden="true"
                        />
                        <span
                          className={`text-sm font-bold ${
                            stage === "paused_md" ? "text-slate-600 line-through" : "text-slate-900"
                          }`}
                        >
                          {med}
                        </span>
                        {curDose && (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono-code text-[11px] text-slate-800">
                            {curDose}
                          </span>
                        )}

                        {/* Compact mobile status pills (tapping opens full stage/origin/dose editor!) */}
                        {!isEditing && (
                          <div className="flex flex-wrap items-center gap-1 sm:hidden">
                            <button
                              type="button"
                              onClick={() => setEditingMed(med)}
                              className={`inline-flex min-h-[30px] items-center gap-1 rounded-lg px-2 py-0.5 text-[11px] ${stagePillClass(stage, true)}`}
                            >
                              <StageIcon stage={stage} className="h-3 w-3 shrink-0" />
                              {activeStageMeta.short}
                            </button>
                            <button
                              type="button"
                              onClick={() => setEditingMed(med)}
                              className={`inline-flex min-h-[30px] items-center gap-1 rounded-lg px-2 py-0.5 text-[11px] ${pillSourceClass(curSource, true)}`}
                            >
                              <SourceIcon source={curSource} className="h-3 w-3 shrink-0" />
                              {activeSourceMeta.pill}
                            </button>
                          </div>
                        )}

                        {onOpenMonograph && (
                          <button
                            type="button"
                            onClick={() => onOpenMonograph(med)}
                            title="Abrir Ficha Rápida (Renal · Hepático · Embarazo · Lactancia)"
                            className="inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-2 py-1 text-xs font-semibold text-teal-900 hover:bg-teal-100 sm:min-h-[28px] sm:text-[11px]"
                          >
                            <BookOpen className="h-3 w-3" aria-hidden="true" />
                            <span>Ficha</span>
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => setEditingMed(isEditing ? null : med)}
                          className="inline-flex min-h-[34px] items-center gap-1 rounded-lg bg-slate-100 px-2 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200 sm:min-h-[28px] sm:text-[11px]"
                        >
                          <Tag className="h-3 w-3" aria-hidden="true" />
                          <span className="sm:hidden">{isEditing ? "Listo" : "Ajustar"}</span>
                          <span className="hidden sm:inline">
                            {purposeText || curPrescriber
                              ? "Editar"
                              : isHospitalMode
                                ? "Indicación / Dosis"
                                : "¿Para qué / Dosis?"}
                          </span>
                          {isEditing ? (
                            <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
                          ) : (
                            <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                          )}
                        </button>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          if (isEditing) setEditingMed(null);
                          onRemoveMedication(med);
                        }}
                        aria-label={`Quitar ${med}`}
                        className="inline-flex min-h-[34px] min-w-[34px] shrink-0 items-center justify-center rounded-lg text-slate-500 hover:bg-rose-100 hover:text-rose-900 sm:min-h-[28px] sm:min-w-[28px]"
                      >
                        <X className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>

                    {/* Row 2: Visual Didactic Stage Pills (collapsed in compact Hospital Kardex mode unless editing!) */}
                    <div
                      className={`${
                        isEditing ? "flex" : isHospitalMode ? "hidden" : "hidden sm:flex"
                      } flex-wrap items-center gap-1.5 border-t border-slate-100 pt-1.5`}
                      role="group"
                      aria-label={`Etapa temporal de ${med}`}
                    >
                      <span className="mr-0.5 inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
                        <Clock className="h-3 w-3 text-slate-400" aria-hidden="true" />
                        Etapa:
                      </span>
                      {STAGE_OPTIONS.map((opt) => {
                        const active = stage === opt.value;
                        return (
                          <button
                            key={opt.value}
                            type="button"
                            aria-pressed={active}
                            title={`${opt.label} — ${opt.hint}`}
                            onClick={() => onSetStage(med, opt.value)}
                            className={`inline-flex min-h-[36px] items-center gap-1 rounded-lg px-2.5 py-1 text-xs transition sm:min-h-[28px] sm:px-2 sm:py-0.5 sm:text-[11px] ${stagePillClass(
                              opt.value,
                              active,
                            )}`}
                          >
                            <StageIcon stage={opt.value} className="h-3 w-3 shrink-0" />
                            {opt.short}
                          </button>
                        );
                      })}
                    </div>

                    {/* Row 3: Visual Didactic Source Pills (collapsed in compact Hospital Kardex mode unless editing!) */}
                    <div
                      className={`${
                        isEditing ? "flex" : isHospitalMode ? "hidden" : "hidden sm:flex"
                      } flex-wrap items-center gap-1.5 border-t border-slate-100 pt-1.5`}
                      role="group"
                      aria-label={`Quién indicó ${med}`}
                    >
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
                        <Stethoscope className="h-3 w-3 text-slate-400" aria-hidden="true" />
                        Indicado por:
                      </span>
                      {SOURCE_OPTIONS.map((opt) => {
                        const active = curSource === opt.value;
                        return (
                          <button
                            key={opt.value}
                            type="button"
                            aria-pressed={active}
                            title={opt.title}
                            onClick={() => onSetPrescriptionSource(med, opt.value)}
                            className={`inline-flex min-h-[36px] items-center gap-1 rounded-lg px-2.5 py-1 text-xs transition sm:min-h-[28px] sm:px-2 sm:py-0.5 sm:text-[11px] ${pillSourceClass(
                              opt.value,
                              active,
                            )}`}
                          >
                            <SourceIcon source={opt.value} className="h-3 w-3 shrink-0" />
                            {opt.pill}
                          </button>
                        );
                      })}
                    </div>

                    {!isEditing && (purposeText || curPrescriber) && (
                      <div className="flex flex-wrap items-center gap-2 text-xs text-teal-900 sm:text-[11px]">
                        {purposeText && <span>Motivo: {purposeText}</span>}
                        {curPrescriber && (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-700">
                            Recetó: {curPrescriber}
                          </span>
                        )}
                      </div>
                    )}

                    {/* Inline 1-tap disambiguation chips for multipurpose drugs */}
                    {!isEditing && quickChips && (
                      <div className="flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-1.5 text-xs sm:text-[11px]">
                        <span className="text-slate-500">¿Para qué?:</span>
                        {quickChips.map((chip) => (
                          <button
                            key={chip.code}
                            type="button"
                            onClick={() => onSetPurpose(med, chip.code)}
                            className="min-h-[32px] rounded-md bg-teal-50 px-2 py-1 font-medium text-teal-900 ring-1 ring-teal-200 hover:bg-teal-100 sm:min-h-0 sm:px-1.5 sm:py-0.5"
                          >
                            {chip.label}
                          </button>
                        ))}
                      </div>
                    )}

                    {isEditing && (() => {
                      const knownCodes = Array.from(
                        new Set([
                          ...(localDrugIndications[key] || []),
                          ...(drugDefaultIndications[key] || []),
                          ...((getQuickPurposeChips(med) || []).map((c) => c.code)),
                          ...(curPurpose ? [curPurpose] : []),
                        ]),
                      );
                      const scopedInds = indications.filter((ind) => knownCodes.includes(ind.code));
                      const otherInds = indications.filter((ind) => !knownCodes.includes(ind.code));
                      const showAllForThis = Boolean(showAllIndicationsByMed[key]);
                      return (
                        <div
                          className={`mt-1 flex flex-col gap-2 border-t border-slate-200 pt-2 ${
                            isHospitalMode ? "" : "sm:flex-row sm:flex-wrap sm:items-center"
                          }`}
                        >
                          <div className="flex flex-wrap items-center gap-1.5">
                            <select
                              aria-label={`Motivo de ${med}`}
                              value={curPurpose}
                              onChange={(e) => onSetPurpose(med, e.target.value || null)}
                              className={`min-h-[42px] w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-base text-slate-900 sm:min-h-0 sm:text-xs ${
                                isHospitalMode ? "flex-1" : "sm:max-w-60"
                              }`}
                            >
                              <option value="">
                                {scopedInds.length > 0
                                  ? "Indicación habitual (opcional)"
                                  : viewMode === "professional"
                                    ? "Indicación clínica (opcional)"
                                    : "¿Para qué lo toma? (opcional)"}
                              </option>
                              {scopedInds.length > 0 ? (
                                <>
                                  <optgroup label={`Indicaciones habituales de ${med.split(" (")[0]}`}>
                                    {scopedInds.map((ind) => (
                                      <option key={ind.code} value={ind.code}>
                                        {viewMode === "professional" ? ind.clinical_es : ind.plain_es}
                                      </option>
                                    ))}
                                  </optgroup>
                                  {showAllForThis && otherInds.length > 0 && (
                                    <optgroup label="Otras indicaciones (uso especial / fuera de ficha)">
                                      {otherInds.map((ind) => (
                                        <option key={ind.code} value={ind.code}>
                                          {viewMode === "professional" ? ind.clinical_es : ind.plain_es}
                                        </option>
                                      ))}
                                    </optgroup>
                                  )}
                                </>
                              ) : (
                                indications.map((ind) => (
                                  <option key={ind.code} value={ind.code}>
                                    {viewMode === "professional" ? ind.clinical_es : ind.plain_es}
                                  </option>
                                ))
                              )}
                            </select>
                            {scopedInds.length > 0 && otherInds.length > 0 && (
                              <button
                                type="button"
                                onClick={() =>
                                  setShowAllIndicationsByMed((prev) => ({
                                    ...prev,
                                    [key]: !prev[key],
                                  }))
                                }
                                title="Por seguridad solo mostramos indicaciones habituales de este fármaco; pulsa aquí únicamente si se usa para un motivo distinto (fuera de ficha)."
                                className="shrink-0 rounded-md border border-slate-200 bg-white px-2 py-1 text-[10px] font-semibold text-slate-600 transition hover:bg-slate-100"
                              >
                                {showAllForThis ? "Solo habituales" : "+ Otra (off-label)"}
                              </button>
                            )}
                          </div>
                          <div
                            className={
                              isHospitalMode
                                ? "grid grid-cols-2 gap-1.5"
                                : "flex flex-col gap-2 sm:flex-row sm:items-center"
                            }
                          >
                            <input
                              type="text"
                              maxLength={24}
                              aria-label={`Dosis de ${med}`}
                              value={curDose}
                              onChange={(e) => onSetDose(med, e.target.value)}
                              placeholder={isHospitalMode ? "Dosis (ej. 50 mg)" : "Dosis (ej. 20 mg)"}
                              className={`min-h-[42px] w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-base text-slate-900 sm:min-h-0 sm:text-xs ${
                                isHospitalMode ? "" : "sm:w-28"
                              }`}
                            />
                            <input
                              type="text"
                              maxLength={32}
                              aria-label={`Especialista o centro que indicó ${med}`}
                              value={curPrescriber}
                              onChange={(e) => onSetPrescriber(med, e.target.value)}
                              placeholder={
                                isHospitalMode
                                  ? "Servicio (ej. UCI, Cardio)"
                                  : viewMode === "professional"
                                    ? "Especialidad (ej. Cardio)"
                                    : "¿Quién lo recetó?"
                              }
                              className={`min-h-[42px] w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-base text-slate-900 sm:min-h-0 sm:text-xs ${
                                isHospitalMode ? "" : "sm:w-44"
                              }`}
                            />
                          </div>
                        </div>
                      );
                    })()}
                  </div>
                );
              })}
            </div>

            {/* Private Inline Micro-Checks (Sildenafil/Tadalafil Nitrate safety & Semaglutide route) */}
            {hasPde5 && !hasNitrateOrAlpha && (
              <div className="rounded-xl border border-rose-300 bg-rose-50/90 p-3 text-xs text-rose-950">
                <div className="flex items-start gap-2">
                  <Lock className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                  <div className="space-y-1.5">
                    <div className="font-bold">
                      Chequeo privado (solo en tu pantalla): ¿tomas medicamentos para el corazón o la próstata?
                    </div>
                    <p className="leading-relaxed text-rose-900">
                      Mezclar sildenafilo/tadalafilo con <strong>nitratos</strong> (isosorbida, nitroglicerina) puede desplomar la presión de forma peligrosa. Si tomas alguno de estos, agrégalo en 1 clic:
                    </p>
                    <div className="flex flex-wrap gap-1.5 pt-0.5">
                      {["Mononitrato de isosorbida", "Nitroglicerina", "Tamsulosina", "Doxazosina"].map((item) => (
                        <button
                          key={item}
                          type="button"
                          disabled={atLimit}
                          onClick={() => onAddMedication(item)}
                          className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-rose-950 ring-1 ring-rose-300 hover:bg-rose-100"
                        >
                          <HeartPulse className="h-3 w-3 text-rose-700" aria-hidden="true" />+ {item}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {hasSemaglutide && !hasRybelsusExplicit && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-sky-200 bg-sky-50/80 px-3 py-2 text-xs text-sky-950">
                <span>
                  <strong>Semaglutida:</strong> por defecto la programamos como <strong>pluma inyectable 1 vez por semana</strong> (Ozempic/Wegovy). ¿Tomas la pastilla diaria en ayunas (Rybelsus)?
                </span>
                <button
                  type="button"
                  onClick={() => {
                    const semMed = medications.find(
                      (m) => m.toLowerCase().includes("semaglutid") || m.toLowerCase().includes("ozempic"),
                    );
                    if (semMed) onSetDose(semMed, "oral Rybelsus");
                  }}
                  className="rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-sky-950 ring-1 ring-sky-300 hover:bg-sky-100"
                >
                  Cambiar a Rybelsus oral diario
                </button>
              </div>
            )}

            {/* Pocket Quick-Check / What-If Candidate Drug Simulator (Available in ALL modes including Professional!) */}
            <div ref={quickBoxRef} className="relative rounded-xl border border-indigo-200 bg-indigo-50/50 p-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-950">
                  <FlaskConical className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                  {viewMode === "professional"
                    ? "Simulador What-If: probar +1 fármaco candidato sin alterar la lista base"
                    : "🏪 En la farmacia: ¿puedo comprar o sumar 1 remedio OTC hoy?"}
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  {viewMode !== "professional" && (
                    <button
                      type="button"
                      onClick={() => setShowScanner(true)}
                      className="inline-flex min-h-[32px] items-center gap-1 rounded-md border border-teal-300 bg-teal-50 px-2.5 py-1 text-[11px] font-bold text-teal-950 hover:bg-teal-100"
                    >
                      <ScanBarcode className="h-3.5 w-3.5" aria-hidden="true" />
                      Verificar caja en mano
                    </button>
                  )}
                  {quickTestDrug && (
                    <button
                      type="button"
                      onClick={onClearQuickTest}
                      className="inline-flex min-h-[32px] items-center gap-1 rounded-md bg-white px-2.5 py-1 text-xs font-semibold text-rose-800 ring-1 ring-rose-300 hover:bg-rose-50"
                    >
                      <X className="h-3.5 w-3.5" aria-hidden="true" />
                      Quitar prueba ({quickTestDrug})
                    </button>
                  )}
                </div>
              </div>
              <div className="relative mt-2 flex flex-wrap gap-2">
                <input
                  type="text"
                  maxLength={60}
                  value={quickQuery}
                  onChange={(e) => setQuickQuery(e.target.value)}
                  onFocus={() => quickSuggestions.length > 0 && setQuickOpen(true)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      setQuickOpen(false);
                      handleSubmitQuickTest();
                    }
                  }}
                  placeholder={
                    viewMode === "professional"
                      ? "Evaluar candidato: ej. Claritromicina, Paxlovid, Fluconazol, Apixabán..."
                      : "Probar sin guardar: ej. Ibuprofeno, Tapsin, Frenadol, Almax..."
                  }
                  className="min-h-[42px] min-w-44 flex-1 rounded-lg border border-indigo-300 bg-white px-3 py-1.5 text-base text-slate-900 placeholder:text-slate-500 focus:border-indigo-600 focus:outline-none sm:min-h-0 sm:text-xs"
                />
                <button
                  type="button"
                  disabled={!quickQuery.trim() || loading}
                  onClick={() => {
                    setQuickOpen(false);
                    handleSubmitQuickTest();
                  }}
                  className="inline-flex min-h-[42px] items-center gap-1 rounded-lg bg-indigo-800 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-900 disabled:opacity-40 sm:min-h-0"
                >
                  <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
                  {viewMode === "professional" ? "Simular +1" : "Probar hoy"}
                </button>

                {quickOpen && quickSuggestions.length > 0 && (
                  <div className="absolute left-0 right-0 top-full z-30 mt-1 max-h-52 overflow-y-auto rounded-xl border border-indigo-300 bg-white p-1 shadow-xl">
                    {quickSuggestions.map((item, idx) => {
                      const label = suggestionChipLabel(item);
                      return (
                        <button
                          key={`qt-${item.inn_en}-${idx}`}
                          type="button"
                          onClick={() => {
                            setQuickOpen(false);
                            setQuickQuery("");
                            onQuickTestDrug(label);
                          }}
                          className="flex min-h-[40px] w-full items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-left text-xs hover:bg-indigo-50"
                        >
                          <span className="font-semibold text-slate-900">{item.inn_es}</span>
                          {item.matched_alias && (
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] text-slate-600">
                              {item.matched_alias}
                            </span>
                          )}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
              {quickTestDrug && (
                <p className="mt-1.5 text-xs font-medium text-indigo-900">
                  Simulando sumar <strong>{quickTestDrug}</strong> sobre el esquema actual sin modificar tu lista ni tus botiquines guardados.
                </p>
              )}
            </div>

            {/* Professional Saved Clinical Protocols Strip (Starter + Unlimited local custom protocols in Pascal Pro) */}
            {viewMode === "professional" && onLoadCustomProtocol && (
              <div className="space-y-2 rounded-xl border border-indigo-200 bg-white p-2.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 font-bold text-indigo-950">
                    <Award className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                    Protocolos clínicos rápidos ({STARTER_CLINICAL_PROTOCOLS.length + customProtocols.length})
                  </span>
                  {medications.length > 0 && onSaveCustomProtocol && (
                    <button
                      type="button"
                      onClick={() => {
                        if (!isProActive && !IS_NATIVE_SHELL && customProtocols.length >= 2) {
                          onOpenProModal?.("license");
                          return;
                        }
                        setShowSaveProtocol((s) => !s);
                      }}
                      className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1 text-[11px] font-bold text-indigo-900 ring-1 ring-indigo-200 hover:bg-indigo-100"
                    >
                      {!isProActive && !IS_NATIVE_SHELL && customProtocols.length >= 2 && (
                        <Lock className="h-3 w-3 text-indigo-700" aria-hidden="true" />
                      )}
                      + Guardar esquema como protocolo
                    </button>
                  )}
                </div>

                {showSaveProtocol && onSaveCustomProtocol && (
                  <div className="flex flex-wrap items-center gap-2 rounded-lg bg-indigo-50/70 p-2">
                    <input
                      type="text"
                      maxLength={50}
                      value={protocolNameInput}
                      onChange={(e) => setProtocolNameInput(e.target.value)}
                      placeholder="Nombre del protocolo (ej. Alta IC + FA)"
                      className="min-h-[36px] flex-1 rounded-lg border border-indigo-300 bg-white px-2.5 py-1 text-xs text-slate-900"
                    />
                    <button
                      type="button"
                      disabled={!protocolNameInput.trim()}
                      onClick={() => {
                        onSaveCustomProtocol(protocolNameInput.trim());
                        setProtocolNameInput("");
                        setShowSaveProtocol(false);
                      }}
                      className="min-h-[36px] rounded-lg bg-indigo-800 px-3 py-1 text-xs font-bold text-white hover:bg-indigo-900 disabled:opacity-40"
                    >
                      Guardar protocolo
                    </button>
                  </div>
                )}

                <div className="flex flex-wrap gap-1.5">
                  {STARTER_CLINICAL_PROTOCOLS.map((proto) => (
                    <button
                      key={proto.id}
                      type="button"
                      onClick={() => onLoadCustomProtocol(proto)}
                      className="inline-flex min-h-[34px] items-center gap-1 rounded-lg bg-slate-50 px-2.5 py-1 text-[11px] font-semibold text-slate-800 ring-1 ring-slate-200 hover:bg-indigo-50 hover:text-indigo-950"
                    >
                      <Sparkles className="h-3 w-3 text-indigo-600" aria-hidden="true" />
                      {proto.name}
                    </button>
                  ))}
                  {customProtocols.map((proto) => (
                    <span
                      key={proto.id}
                      className="inline-flex min-h-[34px] items-center rounded-lg bg-indigo-50 text-[11px] font-bold text-indigo-950 ring-1 ring-indigo-300"
                    >
                      <button
                        type="button"
                        onClick={() => onLoadCustomProtocol(proto)}
                        className="px-2.5 py-1 hover:underline"
                      >
                        {proto.name} ({proto.medications.length})
                      </button>
                      {onDeleteCustomProtocol && (
                        <button
                          type="button"
                          onClick={() => onDeleteCustomProtocol(proto.id)}
                          aria-label={`Eliminar protocolo ${proto.name}`}
                          className="px-1.5 py-1 text-indigo-600 hover:text-rose-700"
                        >
                          <X className="h-3 w-3" aria-hidden="true" />
                        </button>
                      )}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Collapsible Examples & Presets Drawer (collapsed by default so main drug input stays the central hero!) */}
      {(presets.length > 0 || (onApplyQuickScenario && viewMode !== "professional")) && (
        <details className="group rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-xs">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-2 font-semibold text-slate-700 hover:text-teal-900">
            <span className="inline-flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              Esquemas frecuentes y consultas de ejemplo para probar en 1 clic
              <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-500 ring-1 ring-slate-200">
                {presets.length + (onApplyQuickScenario && viewMode !== "professional" ? QUICK_EVERYDAY_SCENARIOS.length : 0)} ejemplos
              </span>
            </span>
            <ChevronDown className="h-4 w-4 text-slate-500 transition-transform group-open:rotate-180" aria-hidden="true" />
          </summary>

          <div className="mt-3 space-y-4 border-t border-slate-200/80 pt-3">
            {onApplyQuickScenario && viewMode !== "professional" && (
              <div>
                <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                  <Sparkles className="h-3.5 w-3.5 text-amber-600" aria-hidden="true" />
                  Consultas frecuentes del día a día (1 clic):
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {QUICK_EVERYDAY_SCENARIOS.map((sc) => (
                    <button
                      key={sc.id}
                      type="button"
                      disabled={loading}
                      title={sc.subtitle_es}
                      onClick={() => onApplyQuickScenario(sc)}
                      className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-left text-xs font-semibold text-slate-800 shadow-2xs transition hover:border-teal-500 hover:bg-teal-50/50 hover:text-teal-950 disabled:opacity-50"
                    >
                      {sc.label_es}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {presets.length > 0 && (
              <div>
                <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                  <Sparkles className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  Esquemas clínicos completos de demostración (1 clic):
                </div>
                <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                  {presets.map((preset) => (
                    <button
                      key={preset.id}
                      type="button"
                      disabled={loading}
                      onClick={() => onApplyPreset(preset)}
                      className="group rounded-xl border border-slate-200 bg-white p-3 text-left transition hover:border-teal-500 hover:bg-teal-50/40 disabled:cursor-wait disabled:opacity-60"
                    >
                      <div className="text-xs font-bold text-slate-900 group-hover:text-teal-950">
                        {preset.title_es}
                      </div>
                      <div className="mt-0.5 text-xs font-semibold text-teal-800">{preset.subtitle_es}</div>
                      <p className="mt-1 text-xs leading-snug text-slate-600">
                        {viewMode === "caregiver" && preset.caregiver_focus_es
                          ? preset.caregiver_focus_es
                          : viewMode === "patient" && preset.patient_focus_es
                            ? preset.patient_focus_es
                            : preset.clinical_focus_es}
                      </p>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </details>
      )}
    </div>
  );
}
