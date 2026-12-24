import type {
  AgeBand,
  AgreedActionPlan,
  AgreedDrugPosology,
  AgreedPgxAdjustment,
  AgreedPlanDecision,
  AllergyTag,
  CareContextInput,
  CareSetting,
  ExcipientTag,
  ExposureTag,
  HepaticChildPugh,
  HepaticStatus,
  KnownGenotypeInput,
  MetabolicFlag,
  NutritionalFlag,
  ObservedSymptomInput,
  PatientProfileInput,
  PediatricSubBand,
  PgxCertaintyBand,
  PgxConstancyAction,
  PgxSourceContext,
  PhenotypeCode,
  PlanEvidenceBasisKind,
  PosologyFrequencyCode,
  PosologyStatus,
  PosologyUnit,
  PrescriptionSource,
  PrintableScheduleConfig,
  PrintableScheduleRowOverride,
  RenalContext,
  RenalStatus,
  ScheduleSlotId,
  SexOption,
  TreatmentStage,
  ViewMode,
} from "./types";

export interface CaseSnapshotState {
  medications: string[];
  chronicMedications: string[];
  stages?: Record<string, TreatmentStage>;
  prescriptionSources?: Record<string, PrescriptionSource>;
  purposes: Record<string, string>;
  doses: Record<string, string>;
  prescribers?: Record<string, string>;
  profile: PatientProfileInput;
  careContext: CareContextInput;
  agreedPlan: AgreedActionPlan | null;
  scheduleConfig?: PrintableScheduleConfig | null;
}

type ShortStage = "ts" | "sw" | "cm" | "po" | "pm";
type ShortSource = "ph" | "so";

const SOURCE_TO_SHORT: Partial<Record<PrescriptionSource, ShortSource>> = {
  pharmacy_suggested: "ph",
  self_or_other: "so",
};

const SHORT_TO_SOURCE: Record<string, PrescriptionSource> = {
  ph: "pharmacy_suggested",
  so: "self_or_other",
};

const STAGE_TO_SHORT: Record<TreatmentStage, ShortStage> = {
  to_start: "ts",
  starting_weeks: "sw",
  chronic_months: "cm",
  prn_otc: "po",
  paused_md: "pm",
};

const SHORT_TO_STAGE: Record<string, TreatmentStage> = {
  ts: "to_start",
  sw: "starting_weeks",
  cm: "chronic_months",
  po: "prn_otc",
  pm: "paused_md",
};

interface CompactCaseV1 {
  v: 1;
  // [name, isChronic(0|1), purposeCode?, doseText?, stageCode?, sourceCode?]
  m: [string, 0 | 1, string?, string?, (ShortStage | "")?, ShortSource?][];
  c: string;
  a: AgeBand;
  ps?: PediatricSubBand;
  wt?: number;
  d: "s" | "c";
  dn?: "l" | "s";
  s?: "u" | "f" | "m";
  pr?: 1;
  la?: 1;
  rn?: "m" | "s" | "u";
  hp?: "i" | "u";
  // Hospitalario v2.28.0+ (strictly categorical enums, ZERO numeric labs / 0% PHI)
  cs?: "w" | "i" | "e" | "c";
  cg?: "l";
  hc?: {
    rc?: RenalContext;
    cp?: HepaticChildPugh;
    mf?: MetabolicFlag[];
    nf?: NutritionalFlag[];
  };
  bg?: string;
  ex?: ExposureTag[];
  al?: AllergyTag[];
  ei?: ExcipientTag[];
  fr?: 1;
  gn?: [string, PhenotypeCode, string?, string?][];
  sy?: [string, "n" | "o" | "u", number?][];
  br?: string[];
  pl?: {
    dc: [
      string,
      AgreedPlanDecision["action_type"],
      string,
      string,
      number?,
      string?,
      string?,
      string?,
    ][];
    lb?: string[];
    nt?: string;
    fd?: number;
    dt: string;
    gl?: string[];
    ig?: 1;
    // Compact PGx constancia tuples (v2.21.0 + v2.22.0 modality tag at index 8, NEVER dropped):
    // [gene, phenoOrEmpty, diplotypeOrEmpty, targetDrugEs, action1c, summary90?, repDrugEs?, basis60?, meta3c?]
    pg?: [string, string, string, string, string, string?, string?, string?, string?][];
    // Compact posology tuples (v2.8.0 + v2.40.0 weekdays & time_of_day, 100% backward-compatible):
    // [medIdxOrName, status1c, doseVal?, unit1c?, freq1c?, durDays?, concStr?, note80?, dayOrDaysOrResume?, tod1c?]
    px?: [
      number | string,
      string,
      number?,
      string?,
      string?,
      number?,
      string?,
      string?,
      (string | number)?,
      string?,
    ][];
  };
  prb?: Record<string, string>;
  sc?: {
    dt?: string;
    ft?: string;
    rw?: Record<
      string,
      [
        string,
        string,
        string,
        string,
        string,
        number | null,
        string?,
        string?,
        string?,
        string?,
        string?,
        string?,
      ]
    >;
  };
}

const CADENCE_TO_SHORT: Record<NonNullable<PrintableScheduleRowOverride["cadence_mode"]>, string> = {
  daily: "d",
  alternate_days: "a",
  every_3_days: "3",
  every_14_days: "14",
  monthly: "m",
  every_6_months: "6m",
  specific_weekdays: "w",
  tapering: "t",
};

const SHORT_TO_CADENCE: Record<string, NonNullable<PrintableScheduleRowOverride["cadence_mode"]>> = {
  d: "daily",
  a: "alternate_days",
  "3": "every_3_days",
  "14": "every_14_days",
  m: "monthly",
  "6m": "every_6_months",
  w: "specific_weekdays",
  t: "tapering",
};

const EVIDENCE_KIND_TO_SHORT: Record<PlanEvidenceBasisKind, string> = {
  duplication: "u",
  hospital_4axis: "h4",
  pgx_adjustment: "g",
  ddi_pgx: "d",
  mechanism_function: "f",
  international_guideline: "i",
  local_guideline: "l",
  ebm_exploratory: "m",
  clinical_monitoring: "c",
};

const SHORT_TO_EVIDENCE_KIND: Record<string, PlanEvidenceBasisKind> = {
  u: "duplication",
  h4: "hospital_4axis",
  g: "pgx_adjustment",
  d: "ddi_pgx",
  f: "mechanism_function",
  i: "international_guideline",
  l: "local_guideline",
  m: "ebm_exploratory",
  c: "clinical_monitoring",
};

const PGX_SRC_TO_SHORT: Record<PgxSourceContext, string> = {
  lab_report: "l",
  lab_report_uploaded: "u",
  lab_report_manual: "m",
  clinician_entered: "n",
  clinician_record: "c",
  patient_recalled: "p",
  patient_verbal: "v",
  pending_test: "t",
  dtc_raw_array: "r",
  vcf_wes_local: "e",
  vcf_wgs_local: "w",
  vcf_gvcf_local: "g",
  unknown: "k",
};

const SHORT_TO_PGX_SRC: Record<string, PgxSourceContext> = {
  l: "lab_report",
  u: "lab_report_uploaded",
  m: "lab_report_manual",
  n: "clinician_entered",
  c: "clinician_record",
  p: "patient_recalled",
  v: "patient_verbal",
  t: "pending_test",
  r: "dtc_raw_array",
  e: "vcf_wes_local",
  w: "vcf_wgs_local",
  g: "vcf_gvcf_local",
  k: "unknown",
};

const PGX_ACT_TO_SHORT: Record<PgxConstancyAction, string> = {
  switch: "s",
  dose_adjust: "d",
  avoid: "a",
  keep_confirmed: "k",
  order_test: "t",
  confirm_exploratory_lab: "x",
};

const SHORT_TO_PGX_ACT: Record<string, PgxConstancyAction> = {
  s: "switch",
  d: "dose_adjust",
  a: "avoid",
  k: "keep_confirmed",
  t: "order_test",
  x: "confirm_exploratory_lab",
};

const PGX_MOD_TO_SHORT: Record<string, string> = {
  validated_pgx_report: "lab",
  dtc_genotyping_array: "dtc",
  clinical_wes_vcf: "wes",
  clinical_wgs_vcf: "wgs",
  clinical_gvcf: "gvf",
  verbal_or_unknown: "vrb",
};

const SHORT_TO_PGX_MOD: Record<string, NonNullable<AgreedPgxAdjustment["assay_modality"]>> = {
  lab: "validated_pgx_report",
  dtc: "dtc_genotyping_array",
  wes: "clinical_wes_vcf",
  wgs: "clinical_wgs_vcf",
  gvf: "clinical_gvcf",
  vrb: "verbal_or_unknown",
};

const PGX_BAND_TO_SHORT: Record<PgxCertaintyBand, string> = {
  high_clinical_validated: "h",
  moderate_technical_unconfirmed: "m",
  low_exploratory_marker: "l",
  not_evaluable_for_gene: "x",
  population_baseline_only: "p",
};

const SHORT_TO_PGX_BAND: Record<string, PgxCertaintyBand> = {
  h: "high_clinical_validated",
  m: "moderate_technical_unconfirmed",
  l: "low_exploratory_marker",
  x: "not_evaluable_for_gene",
  p: "population_baseline_only",
};

const POS_STATUS_TO_SHORT: Record<PosologyStatus, string> = {
  keep: "k",
  adjust: "a",
  start: "n",
  pause: "p",
  stop: "x",
};
const SHORT_TO_POS_STATUS: Record<string, PosologyStatus> = {
  k: "keep",
  a: "adjust",
  n: "start",
  p: "pause",
  x: "stop",
};

const POS_UNIT_TO_SHORT: Record<string, string> = {
  mg: "m",
  mcg: "u",
  g: "g",
  mL: "l",
  unidades: "U",
  UI: "i",
  gotas: "d",
  puff: "p",
  gota_oft: "o",
  "mcg/h": "h",
  "comp.": "c",
  "cáps.": "k",
  sobre: "s",
  parche: "t",
  "aplicación": "a",
};
const SHORT_TO_POS_UNIT: Record<string, PosologyUnit> = Object.fromEntries(
  Object.entries(POS_UNIT_TO_SHORT).map(([k, v]) => [v, k as PosologyUnit]),
);

const POS_FREQ_TO_SHORT: Record<string, string> = {
  q24h_am: "1",
  q24h_pm: "n",
  q24h_fasting: "a",
  q12h: "2",
  q8h: "3",
  q6h: "4",
  q48h: "e",
  q72h: "t",
  specific_weekdays: "d",
  weekly: "w",
  q14d: "b",
  monthly: "m",
  q6m: "6",
  patch_q72h: "7",
  patch_q7d: "y",
  single_dose: "u",
  prn: "r",
  non_mtx_days: "f",
};
const SHORT_TO_POS_FREQ: Record<string, PosologyFrequencyCode> = Object.fromEntries(
  Object.entries(POS_FREQ_TO_SHORT).map(([k, v]) => [v, k as PosologyFrequencyCode]),
);

const POS_TOD_TO_SHORT: Record<string, string> = {
  fasting: "f",
  am: "a",
  midday: "d",
  pm: "p",
};
const SHORT_TO_POS_TOD: Record<string, NonNullable<AgreedDrugPosology["time_of_day"]>> = {
  f: "fasting",
  a: "am",
  d: "midday",
  p: "pm",
};

const VALID_AGES: AgeBand[] = ["0-17", "18-39", "40-64", "65-79", "80+"];
const VALID_PED_BANDS: PediatricSubBand[] = ["0-2", "3-5", "6-11", "12-17"];
const MAX_QR_PAYLOAD_CHARS = 900;

function bytesToBase64Url(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function base64UrlToBytes(b64url: string): Uint8Array {
  const padded = b64url.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (b64url.length % 4)) % 4);
  const binary = atob(padded);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

/** Strip obvious PII/PHI tokens (emails, phones, RUT/DNI/CPF/CURP/SSN, DOB, MRN/NHC) from shared notes. */
export function sanitizeNoteNoPhi(raw: string): string {
  return raw
    .replace(/\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/gi, "[correo-omitido]")
    .replace(/\b(?:MRN|NHC|HC|HISTORIA\s*CL[IÍ]NICA)\s*[:#-]?\s*[A-Z0-9-]{4,16}\b/gi, "[id-omitido]")
    .replace(/\b(?:DOB|F\.?\s*NAC\.?|NACIMIENTO)\s*[:#-]?\s*\d{1,4}[-/]\d{1,2}[-/]\d{2,4}\b/gi, "[fecha-omitida]")
    .replace(/\b(?:19|20)\d{2}[-/]\d{1,2}[-/]\d{1,2}\b/g, "[fecha-omitida]")
    .replace(/\b\d{1,2}[-/]\d{1,2}[-/](?:19|20)\d{2}\b/g, "[fecha-omitida]")
    .replace(/\b\d{3}\.\d{3}\.\d{3}-\d{2}\b/g, "[id-omitido]")
    .replace(/\b[A-Z]{4}\d{6}[HM][A-Z]{5}[0-9A-Z]\d\b/gi, "[id-omitido]")
    .replace(/\b\d{3}-\d{2}-\d{4}\b/g, "[id-omitido]")
    .replace(/\b\d{1,2}\.?\d{3}\.?\d{3}-?[0-9kK]\b/g, "[id-omitido]")
    .replace(/\b\d{8}[A-Za-z]\b/g, "[id-omitido]")
    .replace(/\+?\d[\d\s-]{7,13}\d/g, "[tel-omitido]")
    .trim()
    .slice(0, 140);
}

export interface QrCapacityAssessment {
  status: "optimal" | "dense" | "too_large_for_qr";
  charCount: number;
  message_es: string;
}

export function assessQrPayloadCapacity(url: string, medCount = 0): QrCapacityAssessment {
  const charCount = url.length;
  if (charCount > 2200 || medCount > 24) {
    return {
      status: "too_large_for_qr",
      charCount,
      message_es:
        "Esquema extenso (>2.200 caracteres): usa «Copiar enlace (#case=)» o imprimir/PDF en lugar de QR para evitar fallos de lectura con cámara.",
    };
  }
  if (charCount > 1300 || medCount > 14) {
    return {
      status: "dense",
      charCount,
      message_es:
        "QR denso por cantidad de medicamentos: toca el código para ampliarlo a pantalla completa o usa «Copiar enlace».",
    };
  }
  return {
    status: "optimal",
    charCount,
    message_es: "Tamaño óptimo para escaneo rápido.",
  };
}

function toCompactPayload(state: CaseSnapshotState, includePlanNote = true): CompactCaseV1 {
  const isHospital =
    state.profile.care_setting === "hospital_ward" ||
    state.profile.care_setting === "icu" ||
    state.profile.care_setting === "emergency_ed";
  const maxMedsCap = isHospital
    ? 40
    : state.profile.care_setting === "outpatient_complex"
      ? 28
      : 18;
  const chronicSet = new Set(state.chronicMedications.map((c) => c.toLowerCase()));
  const meds: CompactCaseV1["m"] = state.medications.slice(0, maxMedsCap).map((name) => {
    const key = name.toLowerCase();
    const stage = state.stages?.[key];
    const isChr: 0 | 1 =
      stage === "chronic_months" || (!stage && chronicSet.has(key)) ? 1 : 0;
    const p = state.purposes[key] || undefined;
    const d = state.doses[key]?.trim() || undefined;
    const st: ShortStage | undefined =
      stage && stage !== (isChr === 1 ? "chronic_months" : "to_start")
        ? STAGE_TO_SHORT[stage]
        : undefined;
    const src = state.prescriptionSources?.[key];
    const sc: ShortSource | undefined = src ? SOURCE_TO_SHORT[src] : undefined;
    if (sc) return [name, isChr, p || "", d || "", st || "", sc];
    if (st) return [name, isChr, p || "", d || "", st];
    if (d) return [name, isChr, p || "", d];
    if (p) return [name, isChr, p];
    return [name, isChr];
  });

  const payload: CompactCaseV1 = {
    v: 1,
    m: meds,
    c: state.profile.country_iso2.toUpperCase(),
    a: state.profile.age_band,
    d: state.profile.treatment_duration === "chronic" ? "c" : "s",
  };

  if (state.profile.age_band === "0-17") {
    if (state.profile.pediatric_sub_band) payload.ps = state.profile.pediatric_sub_band;
    if (typeof state.profile.weight_kg === "number" && state.profile.weight_kg > 0) {
      payload.wt = Math.round(state.profile.weight_kg * 10) / 10;
    }
  }
  if (state.careContext.dinner_style === "spain") payload.dn = "s";
  if (state.profile.sex === "female") payload.s = "f";
  else if (state.profile.sex === "male") payload.s = "m";
  if (state.profile.pregnant) payload.pr = 1;
  if (state.profile.lactating) payload.la = 1;
  if (state.profile.renal_status === "moderate_ckd") payload.rn = "m";
  else if (state.profile.renal_status === "severe_ckd") payload.rn = "s";
  else if (state.profile.renal_status === "unspecified") payload.rn = "u";
  if (state.profile.hepatic_status === "impaired") payload.hp = "i";
  else if (state.profile.hepatic_status === "unspecified") payload.hp = "u";
  if (state.profile.care_setting === "hospital_ward") payload.cs = "w";
  else if (state.profile.care_setting === "icu") payload.cs = "i";
  else if (state.profile.care_setting === "emergency_ed") payload.cs = "e";
  else if (state.profile.care_setting === "outpatient_complex") payload.cs = "c";
  if (state.profile.care_goal === "comfort_palliative_let") payload.cg = "l";
  const rc = state.profile.renal_context;
  const cp = state.profile.hepatic_child_pugh;
  const mf = state.profile.metabolic_flags;
  const nf = state.profile.nutritional_flags;
  if (
    (rc && rc !== "none") ||
    (cp && cp !== "none") ||
    (mf && mf.length > 0) ||
    (nf && nf.length > 0)
  ) {
    payload.hc = {
      ...(rc && rc !== "none" ? { rc } : {}),
      ...(cp && cp !== "none" ? { cp } : {}),
      ...(mf && mf.length > 0 ? { mf: mf.slice(0, 9) } : {}),
      ...(nf && nf.length > 0 ? { nf: nf.slice(0, 6) } : {}),
    };
  }
  if (state.profile.biogeographical_group) payload.bg = state.profile.biogeographical_group;
  if (state.profile.exposures.length > 0) payload.ex = state.profile.exposures;
  if (state.profile.allergies && state.profile.allergies.length > 0) payload.al = state.profile.allergies;
  if (state.profile.excipient_intolerances && state.profile.excipient_intolerances.length > 0) {
    payload.ei = state.profile.excipient_intolerances;
  }
  if (state.profile.is_frail_older_adult) payload.fr = 1;
  const hasAgreedPlan = Boolean(
    state.agreedPlan &&
      (state.agreedPlan.decisions.length > 0 ||
        (state.agreedPlan.posologies && state.agreedPlan.posologies.length > 0) ||
        (state.agreedPlan.pgx_adjustments && state.agreedPlan.pgx_adjustments.length > 0) ||
        state.agreedPlan.follow_up_labs.length > 0 ||
        (state.agreedPlan.guideline_references_es && state.agreedPlan.guideline_references_es.length > 0) ||
        state.agreedPlan.clinician_note_es.trim().length > 0),
  );
  // Privacy & IVDR Guardrail:
  // 1) Lane 2 raw genomic files (exploratory_raw_unconfirmed) are RAM-only and MUST NEVER enter `#case=` `payload.gn`!
  // 2) In Return QR carrying an Agreed Plan, even confirmed genotypes require explicit opt-in (`include_genotypes_in_qr`).
  const confirmedOnlyGenotypes = state.profile.known_genotypes.filter(
    (g) =>
      g.evidence_status !== "exploratory_raw_unconfirmed" &&
      !(
        g.source_context === "dtc_raw_array" ||
        g.source_context === "vcf_wes_local" ||
        g.source_context === "vcf_wgs_local" ||
        g.source_context === "vcf_gvcf_local" ||
        g.source_context === "patient_verbal" ||
        g.source_context === "patient_recalled" ||
        g.source_context === "pending_test" ||
        g.source_context === "unknown"
      ) &&
      (!g.assay_modality || g.assay_modality === "validated_pgx_report"),
  );
  const shouldEncodeRawGenotypes =
    confirmedOnlyGenotypes.length > 0 &&
    (!hasAgreedPlan || Boolean(state.agreedPlan?.include_genotypes_in_qr));
  if (shouldEncodeRawGenotypes) {
    payload.gn = confirmedOnlyGenotypes.map((g) => {
      const dip = g.diplotype?.trim().slice(0, 24) || "";
      const src = g.source_context ? PGX_SRC_TO_SHORT[g.source_context] || "" : "";
      if (src) return [g.gene, g.phenotype, dip, src];
      if (dip) return [g.gene, g.phenotype, dip];
      return [g.gene, g.phenotype];
    });
  }
  if (state.careContext.observed_symptoms.length > 0) {
    payload.sy = state.careContext.observed_symptoms.map((sym) =>
      sym.onset_days != null
        ? [sym.code, sym.onset === "ongoing" ? "o" : sym.onset === "unclear" ? "u" : "n", sym.onset_days]
        : [sym.code, sym.onset === "ongoing" ? "o" : sym.onset === "unclear" ? "u" : "n"],
    );
  }
  if (state.careContext.adherence_barriers.length > 0) {
    payload.br = state.careContext.adherence_barriers.slice(0, 6);
  }
  if (hasAgreedPlan && state.agreedPlan) {
    const cleanGuidelines = includePlanNote
      ? (state.agreedPlan.guideline_references_es || [])
          .map((g) => g.trim().slice(0, 72))
          .filter(Boolean)
          .slice(0, 4)
      : [];
    const medLowerList = state.medications.slice(0, maxMedsCap).map((nm) => nm.toLowerCase());
    const compactPx: NonNullable<NonNullable<CompactCaseV1["pl"]>["px"]> = (
      state.agreedPlan.posologies || []
    )
      .slice(0, maxMedsCap)
      .map((px) => {
        const idx = medLowerList.findIndex(
          (nm) => nm === px.drug_display_es.toLowerCase() || nm === px.drug_inn_en.toLowerCase(),
        );
        const refId: number | string = idx >= 0 ? idx : px.drug_display_es.slice(0, 32);
        const st = POS_STATUS_TO_SHORT[px.status] || "k";
        if (px.status === "stop") {
          return px.timing_note_es?.trim()
            ? [refId, st, 0, "", "", 0, "", sanitizeNoteNoPhi(px.timing_note_es).slice(0, 48)]
            : [refId, st];
        }
        if (px.status === "pause") {
          return px.resume_days && px.resume_days > 0
            ? [refId, st, 0, "", "", 0, "", "", px.resume_days]
            : [refId, st];
        }
        const val = typeof px.dose_value === "number" && px.dose_value > 0 ? px.dose_value : 0;
        const uCode = px.dose_unit ? POS_UNIT_TO_SHORT[px.dose_unit] || px.dose_unit : "";
        const fCode = px.frequency_code ? POS_FREQ_TO_SHORT[px.frequency_code] || px.frequency_code : "";
        const dur = typeof px.duration_days === "number" && px.duration_days > 0 ? px.duration_days : 0;
        const conc =
          px.conc_mg && px.conc_ml && px.conc_mg > 0 && px.conc_ml > 0
            ? `${px.conc_mg}/${px.conc_ml}`
            : "";
        const note =
          includePlanNote && px.timing_note_es?.trim()
            ? sanitizeNoteNoPhi(px.timing_note_es).slice(0, 80)
            : "";
        const dayOrRes =
          px.frequency_code === "specific_weekdays" && px.weekdays?.length
            ? px.weekdays.join("")
            : px.weekly_day || "";
        const todShort = px.time_of_day ? POS_TOD_TO_SHORT[px.time_of_day] || "" : "";
        const tuple: [
          number | string,
          string,
          number?,
          string?,
          string?,
          number?,
          string?,
          string?,
          (string | number)?,
          string?,
        ] = [refId, st, val, uCode, fCode, dur, conc, note, dayOrRes, todShort];
        while (
          tuple.length > 2 &&
          (tuple[tuple.length - 1] === "" || tuple[tuple.length - 1] === 0 || tuple[tuple.length - 1] === undefined)
        ) {
          tuple.pop();
        }
        return tuple;
      });

    const compactPgx: NonNullable<NonNullable<CompactCaseV1["pl"]>["pg"]> = (
      state.agreedPlan.pgx_adjustments || []
    )
      .slice(0, 6)
      .map((adj) => {
        const act1c = PGX_ACT_TO_SHORT[adj.action] || "k";
        const cleanSum = sanitizeNoteNoPhi(adj.summary_es).slice(0, 90);
        const cleanRep = adj.replacement_drug_es ? adj.replacement_drug_es.slice(0, 28) : "";
        const cleanBasis = includePlanNote ? sanitizeNoteNoPhi(adj.evidence_basis_es).slice(0, 60) : "";
        const modShort =
          adj.evidence_status === "exploratory_raw_unconfirmed"
            ? (adj.assay_modality && PGX_MOD_TO_SHORT[adj.assay_modality]) || "dtc"
            : adj.certainty_band
              ? "lab"
              : "";
        const band1c = adj.certainty_band ? PGX_BAND_TO_SHORT[adj.certainty_band] || "" : "";
        const meta3c = modShort && band1c ? `${modShort}:${band1c}` : modShort;
        const tup: [string, string, string, string, string, string?, string?, string?, string?] = [
          adj.gene.slice(0, 16),
          adj.phenotype || "",
          (adj.diplotype || "").slice(0, 20),
          adj.target_drug_es.slice(0, 32),
          act1c,
          cleanSum,
          cleanRep,
          cleanBasis,
          meta3c,
        ];
        while (tup.length > 5 && !tup[tup.length - 1]) tup.pop();
        return tup;
      });

    payload.pl = {
      dc: state.agreedPlan.decisions.slice(0, 6).map((dec) => {
        const cleanLabel = sanitizeNoteNoPhi(dec.label_es).slice(0, 95);
        const basis = dec.evidence_basis_es ? sanitizeNoteNoPhi(dec.evidence_basis_es).slice(0, 72) : "";
        const kind = dec.evidence_kind ? EVIDENCE_KIND_TO_SHORT[dec.evidence_kind] || "" : "";
        const grade = includePlanNote ? dec.evidence_grade_es?.trim().slice(0, 42) || "" : "";
        if (grade) {
          return [
            dec.option_id,
            dec.action_type,
            dec.target_drug_es,
            cleanLabel,
            dec.resume_days || 0,
            basis,
            kind,
            grade,
          ];
        }
        if (kind) {
          return [
            dec.option_id,
            dec.action_type,
            dec.target_drug_es,
            cleanLabel,
            dec.resume_days || 0,
            basis,
            kind,
          ];
        }
        if (basis) {
          return [
            dec.option_id,
            dec.action_type,
            dec.target_drug_es,
            cleanLabel,
            dec.resume_days || 0,
            basis,
          ];
        }
        return dec.resume_days
          ? [dec.option_id, dec.action_type, dec.target_drug_es, cleanLabel, dec.resume_days]
          : [dec.option_id, dec.action_type, dec.target_drug_es, cleanLabel];
      }),
      lb: state.agreedPlan.follow_up_labs.length > 0 ? state.agreedPlan.follow_up_labs.slice(0, 5) : undefined,
      nt: includePlanNote && state.agreedPlan.clinician_note_es.trim()
        ? sanitizeNoteNoPhi(state.agreedPlan.clinician_note_es)
        : undefined,
      fd: state.agreedPlan.follow_up_days || undefined,
      dt: state.agreedPlan.created_date_iso,
      gl: cleanGuidelines.length > 0 ? cleanGuidelines : undefined,
      ig: state.agreedPlan.include_genotypes_in_qr ? 1 : undefined,
      pg: compactPgx.length > 0 ? compactPgx : undefined,
      px: compactPx.length > 0 ? compactPx : undefined,
    };
  }
  if (state.prescribers) {
    const cleanPrb: Record<string, string> = {};
    for (const [k, v] of Object.entries(state.prescribers)) {
      if (v && v.trim()) cleanPrb[k] = sanitizeNoteNoPhi(v).slice(0, 32);
    }
    if (Object.keys(cleanPrb).length > 0) payload.prb = cleanPrb;
  }
  if (state.scheduleConfig && !(payload.pl?.px && payload.pl.px.length > 0 && !includePlanNote)) {
    const rw: NonNullable<NonNullable<CompactCaseV1["sc"]>["rw"]> = {};
    for (const [inn, row] of Object.entries(state.scheduleConfig.rowOverrides || {})) {
      if (!row) continue;
      // When agreed posologies are present, avoid duplicating untouched verbose schedule rows into QR budget
      if (payload.pl?.px && payload.pl.px.length > 0 && !includePlanNote) continue;
      const cadCode = row.cadence_mode ? CADENCE_TO_SHORT[row.cadence_mode] || "" : "";
      const wdsStr =
        Array.isArray(row.weekdays) && row.weekdays.length > 0
          ? row.weekdays.map((w) => w.trim().toUpperCase()).filter(Boolean).join("")
          : "";
      const wkTime = row.weekly_time_hhmm?.trim() || "";
      const taperNote =
        includePlanNote && row.taper_note_es?.trim()
          ? sanitizeNoteNoPhi(row.taper_note_es).slice(0, 80)
          : "";
      const tup: [
        string,
        string,
        string,
        string,
        string,
        number | null,
        string?,
        string?,
        string?,
        string?,
        string?,
        string?,
      ] = [
        row.dose_text || "",
        row.frequency_label_es || "",
        row.times_text || "",
        row.food_instruction_es || "",
        includePlanNote && row.recommendation_es ? sanitizeNoteNoPhi(row.recommendation_es) : "",
        typeof row.duration_days === "number" ? row.duration_days : null,
        row.slot_override || "",
        row.weekly_day_es || "",
      ];
      if (cadCode || wdsStr || wkTime || taperNote) {
        tup[8] = cadCode;
        if (wdsStr || wkTime || taperNote) tup[9] = wdsStr;
        if (wkTime || taperNote) tup[10] = wkTime;
        if (taperNote) tup[11] = taperNote;
      }
      rw[inn] = tup;
    }
    const cleanFooter =
      includePlanNote && state.scheduleConfig.customFooterNote.trim()
        ? sanitizeNoteNoPhi(state.scheduleConfig.customFooterNote)
        : "";
    if (Object.keys(rw).length > 0 || cleanFooter || state.scheduleConfig.startDateIso) {
      payload.sc = {
        ...(state.scheduleConfig.startDateIso ? { dt: state.scheduleConfig.startDateIso } : {}),
        ...(cleanFooter ? { ft: cleanFooter } : {}),
        ...(Object.keys(rw).length > 0 ? { rw } : {}),
      };
    }
  }
  return payload;
}

/** Synchronous, zero-PHI base64url hash fragment encoder (RFC 3986 fragment never hits server logs). */
export function encodeCaseHashSync(state: CaseSnapshotState): string {
  const encoder = new TextEncoder();
  let compact = toCompactPayload(state, true);
  let encoded = `j.${bytesToBase64Url(encoder.encode(JSON.stringify(compact)))}`;

  if (encoded.length > MAX_QR_PAYLOAD_CHARS) {
    // Keep QR reliably scannable by trimming optional free-text notes first
    compact = toCompactPayload(state, false);
    encoded = `j.${bytesToBase64Url(encoder.encode(JSON.stringify(compact)))}`;
  }
  return encoded;
}

/** Optional deflate-raw compression when payload is large and browser supports CompressionStream. */
export async function encodeCaseHashAsync(state: CaseSnapshotState): Promise<string> {
  const syncVal = encodeCaseHashSync(state);
  if (syncVal.length <= 420 || typeof CompressionStream === "undefined") {
    return syncVal;
  }
  const compressCompact = async (includePlanNote: boolean): Promise<string> => {
    const jsonBytes = new TextEncoder().encode(JSON.stringify(toCompactPayload(state, includePlanNote)));
    const stream = new Blob([jsonBytes]).stream().pipeThrough(new CompressionStream("deflate-raw"));
    const buf = await new Response(stream).arrayBuffer();
    return `z.${bytesToBase64Url(new Uint8Array(buf))}`;
  };
  try {
    let compressed = await compressCompact(true);
    if (compressed.length > MAX_QR_PAYLOAD_CHARS) {
      // Progressive QR budget protection: trim optional notes & untouched schedule overrides, NEVER stripping pl.px doses!
      compressed = await compressCompact(false);
    }
    return compressed.length < syncVal.length ? compressed : syncVal;
  } catch {
    return syncVal;
  }
}

export function roleToShortParam(role: ViewMode): "pat" | "cg" | "pro" {
  if (role === "caregiver") return "cg";
  if (role === "professional") return "pro";
  return "pat";
}

export function shortParamToRole(raw: string | null): ViewMode | null {
  if (raw === "pro" || raw === "professional") return "professional";
  if (raw === "cg" || raw === "caregiver") return "caregiver";
  if (raw === "pat" || raw === "patient") return "patient";
  return null;
}

export function buildCaseShareUrl(
  baseHref: string,
  state: CaseSnapshotState,
  targetRole: ViewMode,
  preEncodedToken?: string,
  targetTab?: "summary" | "pillbox" | "symptoms",
): string {
  const token = preEncodedToken || encodeCaseHashSync(state);
  const tabSuffix = targetTab && targetTab !== "summary" ? `&t=${targetTab}` : "";
  try {
    const u = new URL(baseHref);
    u.search = "";
    u.hash = `case=${token}&r=${roleToShortParam(targetRole)}${tabSuffix}`;
    return u.toString();
  } catch {
    return `#case=${token}&r=${roleToShortParam(targetRole)}${tabSuffix}`;
  }
}

async function deriveAesKeyFromPin(pin: string, salt: Uint8Array): Promise<CryptoKey> {
  const keyMat = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(pin),
    "PBKDF2",
    false,
    ["deriveKey"],
  );
  const saltBuf = new Uint8Array(salt.byteLength);
  saltBuf.set(salt);
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", salt: saltBuf.buffer, iterations: 100_000, hash: "SHA-256" },
    keyMat,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
}

/** Optional Web Crypto AES-256-GCM authenticated encryption (with pre-compression deflate-raw for compact mobile URLs/QRs). */
export async function encodeCaseHashWithPin(state: CaseSnapshotState, pin: string): Promise<string> {
  const cleanPin = pin.trim();
  if (!cleanPin || typeof crypto === "undefined" || !crypto.subtle) {
    return encodeCaseHashAsync(state);
  }
  const salt = crypto.getRandomValues(new Uint8Array(12));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await deriveAesKeyFromPin(cleanPin, salt);
  const encryptPayload = async (includePlanNote: boolean): Promise<string> => {
    const rawBytes = new TextEncoder().encode(JSON.stringify(toCompactPayload(state, includePlanNote)));
    let prefix = "e";
    let payloadToEncrypt: Uint8Array = rawBytes;
    if (typeof CompressionStream !== "undefined") {
      try {
        const stream = new Blob([rawBytes]).stream().pipeThrough(new CompressionStream("deflate-raw"));
        const compBuf = new Uint8Array(await new Response(stream).arrayBuffer());
        if (compBuf.byteLength < rawBytes.byteLength) {
          payloadToEncrypt = compBuf;
          prefix = "ez";
        }
      } catch {
        // Fallback to uncompressed encryption
      }
    }
    const encBuf = new Uint8Array(payloadToEncrypt.byteLength);
    encBuf.set(payloadToEncrypt);
    const cipherBuf = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, encBuf.buffer);
    return `${prefix}.${bytesToBase64Url(salt)}.${bytesToBase64Url(iv)}.${bytesToBase64Url(new Uint8Array(cipherBuf))}`;
  };

  const fullEnc = await encryptPayload(true);
  if (fullEnc.length > MAX_QR_PAYLOAD_CHARS) {
    return encryptPayload(false);
  }
  return fullEnc;
}

export function isEncryptedCaseHash(hashString: string): boolean {
  const cleanHash = hashString.replace(/^#/, "");
  if (!cleanHash || !cleanHash.includes("case=")) return false;
  const params = new URLSearchParams(cleanHash);
  const rawToken = params.get("case") || "";
  return rawToken.startsWith("e.") || rawToken.startsWith("ez.");
}

export async function decodeCaseHash(
  hashString: string,
  pin?: string,
): Promise<{
  state: CaseSnapshotState;
  role: ViewMode | null;
  targetTab?: "summary" | "pillbox" | "symptoms" | null;
  needsPin?: boolean;
  pinError?: boolean;
  cryptoUnavailable?: boolean;
} | null> {
  const cleanHash = hashString.replace(/^#/, "");
  if (!cleanHash || !cleanHash.includes("case=")) return null;

  const params = new URLSearchParams(cleanHash);
  const rawToken = params.get("case");
  const role = shortParamToRole(params.get("r"));
  const rawTab = params.get("t");
  const targetTab =
    rawTab === "pillbox" || rawTab === "symptoms" || rawTab === "summary" ? rawTab : null;
  if (!rawToken || rawToken.length < 4) return null;

  try {
    let jsonStr = "";
    const isEncCompressed = rawToken.startsWith("ez.");
    if (rawToken.startsWith("e.") || isEncCompressed) {
      if (typeof crypto === "undefined" || !crypto.subtle) {
        return {
          role,
          targetTab,
          needsPin: true,
          cryptoUnavailable: true,
          state: {
            medications: [],
            chronicMedications: [],
            purposes: {},
            doses: {},
            profile: {
              age_band: "40-64",
              country_iso2: "CL",
              sex: "unspecified",
              pregnant: false,
              lactating: false,
              renal_status: "normal",
              hepatic_status: "normal",
              treatment_duration: "short_course",
              exposures: [],
              known_genotypes: [],
            },
            careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
            agreedPlan: null,
          },
        };
      }
      if (!pin || !pin.trim()) {
        return {
          role,
          targetTab,
          needsPin: true,
          state: {
            medications: [],
            chronicMedications: [],
            purposes: {},
            doses: {},
            profile: {
              age_band: "40-64",
              country_iso2: "CL",
              sex: "unspecified",
              pregnant: false,
              lactating: false,
              renal_status: "normal",
              hepatic_status: "normal",
              treatment_duration: "short_course",
              exposures: [],
              known_genotypes: [],
            },
            careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
            agreedPlan: null,
          },
        };
      }
      const parts = rawToken.split(".");
      if (parts.length !== 4) return null;
      const salt = base64UrlToBytes(parts[1]);
      const ivRaw = base64UrlToBytes(parts[2]);
      const cipherRaw = base64UrlToBytes(parts[3]);
      const ivCopy = new Uint8Array(ivRaw.byteLength);
      ivCopy.set(ivRaw);
      const cipherCopy = new Uint8Array(cipherRaw.byteLength);
      cipherCopy.set(cipherRaw);
      try {
        const key = await deriveAesKeyFromPin(pin.trim(), salt);
        const plainBuf = await crypto.subtle.decrypt(
          { name: "AES-GCM", iv: ivCopy.buffer },
          key,
          cipherCopy.buffer,
        );
        if (isEncCompressed && typeof DecompressionStream !== "undefined") {
          const stream = new Blob([plainBuf]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
          const decomp = await new Response(stream).arrayBuffer();
          jsonStr = new TextDecoder().decode(new Uint8Array(decomp));
        } else {
          jsonStr = new TextDecoder().decode(new Uint8Array(plainBuf));
        }
      } catch {
        return {
          role,
          targetTab,
          needsPin: true,
          pinError: true,
          state: {
            medications: [],
            chronicMedications: [],
            purposes: {},
            doses: {},
            profile: {
              age_band: "40-64",
              country_iso2: "CL",
              sex: "unspecified",
              pregnant: false,
              lactating: false,
              renal_status: "normal",
              hepatic_status: "normal",
              treatment_duration: "short_course",
              exposures: [],
              known_genotypes: [],
            },
            careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
            agreedPlan: null,
          },
        };
      }
    } else if (rawToken.startsWith("j.")) {
      const bytes = base64UrlToBytes(rawToken.slice(2));
      jsonStr = new TextDecoder().decode(bytes);
    } else if (rawToken.startsWith("z.") && typeof DecompressionStream !== "undefined") {
      const bytes = base64UrlToBytes(rawToken.slice(2));
      const copy = new Uint8Array(bytes.byteLength);
      copy.set(bytes);
      const stream = new Blob([copy.buffer]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
      const buf = await new Response(stream).arrayBuffer();
      jsonStr = new TextDecoder().decode(new Uint8Array(buf));
    } else {
      return null;
    }

    const parsed = JSON.parse(jsonStr) as Partial<CompactCaseV1>;
    if (parsed.v !== 1 || !Array.isArray(parsed.m) || parsed.m.length === 0) return null;

    const medications: string[] = [];
    const chronicMedications: string[] = [];
    const stages: Record<string, TreatmentStage> = {};
    const prescriptionSources: Record<string, PrescriptionSource> = {};
    const purposes: Record<string, string> = {};
    const doses: Record<string, string> = {};

    const decodedCareSetting: CareSetting =
      parsed.cs === "i"
        ? "icu"
        : parsed.cs === "w"
          ? "hospital_ward"
          : parsed.cs === "e"
            ? "emergency_ed"
            : parsed.cs === "c"
              ? "outpatient_complex"
              : "outpatient";
    const maxDecodeMeds = decodedCareSetting === "outpatient" && parsed.m.length <= 18 ? 18 : 40;
    for (const tuple of parsed.m.slice(0, maxDecodeMeds)) {
      if (!Array.isArray(tuple) || typeof tuple[0] !== "string") continue;
      const name = tuple[0].trim();
      if (!name) continue;
      medications.push(name);
      const key = name.toLowerCase();
      if (tuple[1] === 1) chronicMedications.push(name);
      if (typeof tuple[2] === "string" && tuple[2].trim()) purposes[key] = tuple[2].trim();
      if (typeof tuple[3] === "string" && tuple[3].trim()) doses[key] = tuple[3].trim();
      if (typeof tuple[4] === "string" && SHORT_TO_STAGE[tuple[4]]) {
        stages[key] = SHORT_TO_STAGE[tuple[4]];
      } else {
        stages[key] = tuple[1] === 1 ? "chronic_months" : "to_start";
      }
      if (typeof tuple[5] === "string" && SHORT_TO_SOURCE[tuple[5]]) {
        prescriptionSources[key] = SHORT_TO_SOURCE[tuple[5]];
      }
    }

    if (medications.length === 0) return null;

    const sex: SexOption = parsed.s === "f" ? "female" : parsed.s === "m" ? "male" : "unspecified";
    const renal_status: RenalStatus =
      parsed.rn === "s"
        ? "severe_ckd"
        : parsed.rn === "m"
          ? "moderate_ckd"
          : parsed.rn === "u"
            ? "unspecified"
            : "normal";
    const hepatic_status: HepaticStatus =
      parsed.hp === "i" ? "impaired" : parsed.hp === "u" ? "unspecified" : "normal";
    const age_band: AgeBand =
      parsed.a && VALID_AGES.includes(parsed.a) ? parsed.a : "40-64";
    const country_iso2 =
      typeof parsed.c === "string" && /^[A-Za-z]{2}$/.test(parsed.c) ? parsed.c.toUpperCase() : "CL";

    const known_genotypes: KnownGenotypeInput[] = Array.isArray(parsed.gn)
      ? parsed.gn
          .filter((g) => Array.isArray(g) && typeof g[0] === "string" && typeof g[1] === "string")
          .map((g) => ({
            gene: g[0],
            phenotype: g[1] as PhenotypeCode,
            ...(typeof g[2] === "string" && g[2].trim() ? { diplotype: g[2].trim() } : {}),
            ...(typeof g[3] === "string" && SHORT_TO_PGX_SRC[g[3]]
              ? { source_context: SHORT_TO_PGX_SRC[g[3]] }
              : {}),
          }))
      : [];

    const observed_symptoms: ObservedSymptomInput[] = Array.isArray(parsed.sy)
      ? parsed.sy
          .filter((s) => Array.isArray(s) && typeof s[0] === "string")
          .map((s) => ({
            code: s[0],
            onset: s[1] === "o" ? "ongoing" : s[1] === "u" ? "unclear" : "new_after_med",
            onset_days: typeof s[2] === "number" ? s[2] : null,
          }))
      : [];

    let agreedPlan: AgreedActionPlan | null = null;
    if (parsed.pl && typeof parsed.pl === "object") {
      agreedPlan = {
        decisions: Array.isArray(parsed.pl.dc)
          ? parsed.pl.dc.map((d) => ({
              option_id: String(d[0] || ""),
              action_type: (d[1] || "monitor_keep") as AgreedPlanDecision["action_type"],
              target_drug_es: String(d[2] || ""),
              label_es: String(d[3] || ""),
              resume_days: typeof d[4] === "number" && d[4] > 0 ? d[4] : null,
              evidence_basis_es: typeof d[5] === "string" && d[5].trim() ? d[5].trim() : undefined,
              evidence_kind:
                typeof d[6] === "string" && SHORT_TO_EVIDENCE_KIND[d[6]]
                  ? SHORT_TO_EVIDENCE_KIND[d[6]]
                  : undefined,
              evidence_grade_es: typeof d[7] === "string" && d[7].trim() ? d[7].trim() : undefined,
            }))
          : [],
        follow_up_labs: Array.isArray(parsed.pl.lb) ? parsed.pl.lb.map(String) : [],
        clinician_note_es: typeof parsed.pl.nt === "string" ? parsed.pl.nt : "",
        follow_up_days: typeof parsed.pl.fd === "number" ? parsed.pl.fd : null,
        created_date_iso:
          typeof parsed.pl.dt === "string" ? parsed.pl.dt : new Date().toISOString().slice(0, 10),
        guideline_references_es: Array.isArray(parsed.pl.gl) ? parsed.pl.gl.map(String).filter(Boolean) : undefined,
        include_genotypes_in_qr: parsed.pl.ig === 1 ? true : undefined,
        pgx_adjustments: Array.isArray(parsed.pl.pg)
          ? parsed.pl.pg
              .filter((row) => Array.isArray(row) && row.length >= 5)
              .map((row, idx): AgreedPgxAdjustment => {
                const gene = String(row[0] || "");
                const pheno = typeof row[1] === "string" && row[1].trim() ? (row[1].trim() as PhenotypeCode) : null;
                const dip = typeof row[2] === "string" && row[2].trim() ? row[2].trim() : null;
                const targetEs = String(row[3] || "");
                const action = SHORT_TO_PGX_ACT[String(row[4] || "k")] || "keep_confirmed";
                const summary = typeof row[5] === "string" && row[5].trim() ? row[5].trim() : `${targetEs} (${gene})`;
                const repEs = typeof row[6] === "string" && row[6].trim() ? row[6].trim() : null;
                const basis = typeof row[7] === "string" && row[7].trim() ? row[7].trim() : `CPIC / FDA PGx (${gene})`;
                const metaTag = typeof row[8] === "string" ? row[8].trim() : "";
                const [modPart, bandPart] = metaTag.includes(":") ? metaTag.split(":", 2) : [metaTag, ""];
                const decodedModality = modPart && SHORT_TO_PGX_MOD[modPart] ? SHORT_TO_PGX_MOD[modPart] : null;
                const decodedBand = bandPart && SHORT_TO_PGX_BAND[bandPart] ? SHORT_TO_PGX_BAND[bandPart] : null;
                const isExpDecoded = Boolean(
                  (decodedModality && decodedModality !== "validated_pgx_report") ||
                    action === "confirm_exploratory_lab",
                );
                return {
                  id: `pgx_qr_${idx}_${gene}`,
                  gene,
                  phenotype: pheno,
                  diplotype: dip,
                  evidence_status: isExpDecoded ? "exploratory_raw_unconfirmed" : "clinical_confirmed",
                  assay_modality: decodedModality || (isExpDecoded ? "dtc_genotyping_array" : "validated_pgx_report"),
                  certainty_band: decodedBand,
                  target_drug_en: targetEs.toLowerCase(),
                  target_drug_es: targetEs,
                  action,
                  replacement_drug_es: repEs,
                  evidence_basis_es: basis,
                  summary_es: summary,
                };
              })
          : undefined,
        posologies: Array.isArray(parsed.pl.px)
          ? parsed.pl.px
              .filter((row) => Array.isArray(row) && row.length >= 2)
              .map((row): AgreedDrugPosology => {
                const rawRef = row[0];
                const drugName =
                  typeof rawRef === "number" && medications[rawRef]
                    ? medications[rawRef]
                    : String(rawRef || "");
                const status = SHORT_TO_POS_STATUS[String(row[1] || "k")] || "keep";
                const doseVal = typeof row[2] === "number" && row[2] > 0 ? row[2] : null;
                const rawUnit = typeof row[3] === "string" ? row[3] : "";
                const doseUnit = rawUnit ? SHORT_TO_POS_UNIT[rawUnit] || rawUnit : null;
                const rawFreq = typeof row[4] === "string" ? row[4] : "";
                const freqCode = rawFreq ? SHORT_TO_POS_FREQ[rawFreq] || rawFreq : null;
                const durDays = typeof row[5] === "number" && row[5] > 0 ? row[5] : null;
                const rawConc = typeof row[6] === "string" ? row[6] : "";
                let concMg: number | null = null;
                let concMl: number | null = null;
                if (rawConc.includes("/")) {
                  const [mPart, vPart] = rawConc.split("/");
                  const mNum = Number(mPart);
                  const vNum = Number(vPart);
                  if (Number.isFinite(mNum) && Number.isFinite(vNum) && mNum > 0 && vNum > 0) {
                    concMg = mNum;
                    concMl = vNum;
                  }
                }
                const note = typeof row[7] === "string" && row[7].trim() ? row[7].trim() : null;
                const dayOrRes = row[8];
                const VALID_WDS = ["L", "M", "X", "J", "V", "S", "D"] as const;
                const weeklyDay =
                  freqCode !== "specific_weekdays" &&
                  typeof dayOrRes === "string" &&
                  VALID_WDS.includes(dayOrRes as (typeof VALID_WDS)[number])
                    ? (dayOrRes as AgreedDrugPosology["weekly_day"])
                    : null;
                const weekdays =
                  freqCode === "specific_weekdays" && typeof dayOrRes === "string" && dayOrRes.length >= 1
                    ? (dayOrRes
                        .split("")
                        .filter((c) => VALID_WDS.includes(c as (typeof VALID_WDS)[number])) as NonNullable<
                        AgreedDrugPosology["weekdays"]
                      >)
                    : null;
                const rawTod = typeof row[9] === "string" ? row[9] : "";
                const timeOfDay = rawTod && SHORT_TO_POS_TOD[rawTod] ? SHORT_TO_POS_TOD[rawTod] : null;
                const resumeDays =
                  status === "pause" && typeof dayOrRes === "number" && dayOrRes > 0 ? dayOrRes : null;
                return {
                  drug_inn_en: drugName.toLowerCase(),
                  drug_display_es: drugName,
                  status,
                  dose_value: doseVal,
                  dose_unit: doseUnit,
                  frequency_code: freqCode,
                  duration_days: durDays,
                  conc_mg: concMg,
                  conc_ml: concMl,
                  weekly_day: weeklyDay,
                  weekdays: weekdays && weekdays.length > 0 ? weekdays : null,
                  time_of_day: timeOfDay,
                  resume_days: resumeDays,
                  timing_note_es: note,
                };
              })
          : undefined,
      };
    }

    const effectiveCareSetting: CareSetting =
      decodedCareSetting !== "outpatient"
        ? decodedCareSetting
        : medications.length > 18
          ? "hospital_ward"
          : "outpatient";
    const validRenalContexts: RenalContext[] = [
      "none",
      "aki_unstable",
      "hemodialysis",
      "peritoneal_dialysis",
      "crrt",
      "arc_hyperfiltration",
    ];
    const validChildPugh: HepaticChildPugh[] = [
      "none",
      "child_a",
      "child_b",
      "child_c",
      "acute_cholestatic",
    ];
    const renal_context: RenalContext =
      parsed.hc?.rc && validRenalContexts.includes(parsed.hc.rc) ? parsed.hc.rc : "none";
    const hepatic_child_pugh: HepaticChildPugh =
      parsed.hc?.cp && validChildPugh.includes(parsed.hc.cp) ? parsed.hc.cp : "none";
    const metabolic_flags: MetabolicFlag[] = Array.isArray(parsed.hc?.mf)
      ? (parsed.hc.mf.slice(0, 9) as MetabolicFlag[])
      : [];
    const nutritional_flags: NutritionalFlag[] = Array.isArray(parsed.hc?.nf)
      ? (parsed.hc.nf.slice(0, 6) as NutritionalFlag[])
      : [];
    const effectiveRole: ViewMode | null =
      effectiveCareSetting !== "outpatient" ? "professional" : role;

    const profile: PatientProfileInput = {
      age_band,
      pediatric_sub_band:
        age_band === "0-17" && parsed.ps && VALID_PED_BANDS.includes(parsed.ps) ? parsed.ps : null,
      weight_kg:
        age_band === "0-17" && typeof parsed.wt === "number" && parsed.wt > 0 && parsed.wt <= 150
          ? parsed.wt
          : null,
      country_iso2,
      biogeographical_group: typeof parsed.bg === "string" ? parsed.bg : null,
      sex,
      pregnant: sex !== "male" && parsed.pr === 1,
      lactating: sex !== "male" && parsed.la === 1,
      pregnant_or_lactating: sex !== "male" && (parsed.pr === 1 || parsed.la === 1),
      renal_status,
      hepatic_status,
      care_setting: effectiveCareSetting,
      care_goal: parsed.cg === "l" ? "comfort_palliative_let" : "standard",
      renal_context,
      hepatic_child_pugh,
      metabolic_flags,
      nutritional_flags,
      treatment_duration: parsed.d === "c" ? "chronic" : "short_course",
      exposures: Array.isArray(parsed.ex) ? (parsed.ex as ExposureTag[]) : [],
      allergies: Array.isArray(parsed.al) ? (parsed.al as AllergyTag[]) : [],
      excipient_intolerances: Array.isArray(parsed.ei) ? (parsed.ei as ExcipientTag[]) : [],
      is_frail_older_adult: parsed.fr === 1,
      known_genotypes,
    };

    const careContext: CareContextInput = {
      observed_symptoms,
      adherence_barriers: Array.isArray(parsed.br) ? parsed.br.map(String).slice(0, 6) : [],
      dinner_style: parsed.dn === "s" ? "spain" : "latam",
    };

    const prescribers: Record<string, string> = {};
    if (parsed.prb && typeof parsed.prb === "object") {
      for (const [k, v] of Object.entries(parsed.prb)) {
        if (typeof v === "string" && v.trim()) prescribers[k] = v.trim();
      }
    }

    let scheduleConfig: PrintableScheduleConfig | null = null;
    if (parsed.sc && typeof parsed.sc === "object") {
      const rowOverrides: Record<string, PrintableScheduleRowOverride> = {};
      if (parsed.sc.rw && typeof parsed.sc.rw === "object") {
        for (const [inn, tup] of Object.entries(parsed.sc.rw)) {
          if (!Array.isArray(tup)) continue;
          const durNum = typeof tup[5] === "number" ? tup[5] : null;
          const rawCad = typeof tup[8] === "string" ? tup[8].trim() : "";
          const decodedCadence = rawCad && SHORT_TO_CADENCE[rawCad] ? SHORT_TO_CADENCE[rawCad] : undefined;
          const rawWds = typeof tup[9] === "string" ? tup[9].trim() : "";
          const VALID_ROW_WDS = ["L", "M", "X", "J", "V", "S", "D"];
          const decodedWds = rawWds
            ? rawWds
                .split("")
                .map((c) => c.toUpperCase())
                .filter((c) => VALID_ROW_WDS.includes(c))
            : undefined;
          const decodedWkTime = typeof tup[10] === "string" && tup[10].trim() ? tup[10].trim() : undefined;
          const decodedTaper = typeof tup[11] === "string" && tup[11].trim() ? tup[11].trim() : undefined;
          rowOverrides[inn] = {
            drug_inn_en: inn,
            dose_text: String(tup[0] || ""),
            frequency_label_es: String(tup[1] || ""),
            times_text: String(tup[2] || ""),
            food_instruction_es: String(tup[3] || ""),
            interaction_note_es: "",
            recommendation_es: String(tup[4] || ""),
            duration_days: durNum,
            duration_label_es: durNum ? `${durNum} días` : "Uso continuo (crónico)",
            slot_override: (tup[6] ? String(tup[6]) : undefined) as ScheduleSlotId | undefined,
            weekly_day_es: tup[7] ? String(tup[7]) : undefined,
            ...(decodedCadence ? { cadence_mode: decodedCadence } : {}),
            ...(decodedWds && decodedWds.length > 0 ? { weekdays: decodedWds } : {}),
            ...(decodedWkTime ? { weekly_time_hhmm: decodedWkTime } : {}),
            ...(decodedTaper ? { taper_note_es: decodedTaper } : {}),
          };
        }
      }
      scheduleConfig = {
        startDateIso: typeof parsed.sc.dt === "string" ? parsed.sc.dt : new Date().toISOString().slice(0, 10),
        checklistMode: "weekdays",
        includeInteractions: true,
        includeRecommendations: true,
        includeUrgentAlarms: true,
        customFooterNote: typeof parsed.sc.ft === "string" ? parsed.sc.ft : "",
        rowOverrides,
      };
    }

    return {
      role: effectiveRole,
      targetTab,
      state: {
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
        scheduleConfig,
      },
    };
  } catch {
    return null;
  }
}
