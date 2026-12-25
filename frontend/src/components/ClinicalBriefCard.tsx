"use client";

import { useState } from "react";
import {
  AlertOctagon,
  Award,
  Check,
  ClipboardCopy,
  Dna,
  FileSpreadsheet,
  FileText,
  FlaskConical,
  GitBranch,
  Lock,
  Send,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import {
  formatLocalLabsForClinicalRecord,
  type LocalHospitalLabsRecord,
} from "@/lib/hospitalLocalLabs";
import { copyTextSafe } from "@/lib/mobileUtils";
import { formatHceClinicalNote } from "@/lib/proLicense";
import { GlobalDataConfidencePill } from "./DataConfidenceCard";
import type {
  AgreedActionPlan,
  AnalyzeResponse,
  HceFormatMode,
  ProClinicBranding,
  SymptomJournalEntry,
} from "@/lib/types";

interface ClinicalBriefCardProps {
  data: AnalyzeResponse;
  agreedPlan?: AgreedActionPlan | null;
  journalEntries?: SymptomJournalEntry[];
  localHospitalLabs?: LocalHospitalLabsRecord;
  isProActive?: boolean;
  proBranding?: ProClinicBranding | null;
  onPrintClinicalDossier?: () => void;
  onOpenProModal?: (tab?: "license" | "branding") => void;
  onOpenOptimizer?: () => void;
  optimizerQuotaLabelEs?: string | null;
}

const HCE_FORMAT_OPTIONS: Array<{
  id: HceFormatMode;
  label: string;
  proOnly?: boolean;
}> = [
  { id: "standard", label: "Estándar" },
  { id: "sbar_sefac", label: "SBAR SEFAC" },
  { id: "rayen_trakcare", label: "RAYEN / TrakCare", proOnly: true },
  { id: "selene_diraya", label: "Selene / Diraya", proOnly: true },
];

export function ClinicalBriefCard({
  data,
  agreedPlan = null,
  journalEntries = [],
  localHospitalLabs,
  isProActive = false,
  proBranding = null,
  onPrintClinicalDossier,
  onOpenProModal,
  onOpenOptimizer,
  optimizerQuotaLabelEs = null,
}: ClinicalBriefCardProps) {
  const brief = data.clinical_brief_30s;
  const [copiedMode, setCopiedMode] = useState<"ehr" | "sbar" | null>(null);
  const [hceMode, setHceMode] = useState<HceFormatMode>("standard");

  if (!brief) return null;

  const buildEhrWithJournal = (mode: HceFormatMode) => {
    let note = formatHceClinicalNote(data, mode, isProActive ? proBranding : null, agreedPlan);
    const localLabLine = localHospitalLabs ? formatLocalLabsForClinicalRecord(localHospitalLabs) : "";
    if (localLabLine) {
      note = `${note}\n- Parámetros numéricos registrados localmente (RAM · no enviados al servidor): ${localLabLine}.`;
    }
    if (journalEntries.length === 0) return note;
    const recent = journalEntries
      .slice(0, 4)
      .map((j) => `[${j.dateIso}] (${j.tag}) ${j.note}`)
      .join("; ");
    return `${note}\n- Bitácora domiciliaria del paciente/cuidador: ${recent}.`;
  };

  const prmNeed = brief.prm_need_bullets_es || [];
  const prmEff = brief.prm_effectiveness_bullets_es || [];
  const prmSafety = brief.prm_safety_bullets_es || [];
  const hasPrmDader = prmNeed.length > 0 || prmEff.length > 0 || prmSafety.length > 0;

  const handleCopy = async (text: string, mode: "ehr" | "sbar") => {
    const ok = await copyTextSafe(text);
    if (ok) {
      setCopiedMode(mode);
      setTimeout(() => setCopiedMode(null), 2400);
    }
  };

  return (
    <section className="space-y-4 rounded-2xl border-2 border-teal-700/30 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-3.5">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-lg bg-teal-900 px-2.5 py-1 text-xs font-bold text-white">
              <Stethoscope className="h-3.5 w-3.5" aria-hidden="true" />
              Resumen Clínico 30 segundos
            </span>
            <span className="text-xs font-semibold text-slate-600">
              {data.country_context.country_name_es} · {data.profile_echo.age_band} años · Ref.{" "}
              {data.country_context.primary_biogeographical_group_es}
            </span>
            {data.profile_echo.age_band === "0-17" &&
              (data.profile_echo.pediatric_sub_band || data.profile_echo.weight_kg) && (
                <span className="rounded-full bg-sky-100 px-2 py-0.5 text-[11px] font-bold text-sky-950 ring-1 ring-sky-300">
                  Pediatría
                  {data.profile_echo.pediatric_sub_band ? ` ${data.profile_echo.pediatric_sub_band}a` : ""}
                  {data.profile_echo.weight_kg ? ` · ${data.profile_echo.weight_kg} kg` : ""}
                </span>
              )}
            {(data.profile_echo.renal_status === "moderate_ckd" ||
              data.profile_echo.renal_status === "severe_ckd") && (
              <span
                className={`rounded-full px-2 py-0.5 text-[11px] font-bold ring-1 ${
                  data.profile_echo.renal_status === "severe_ckd"
                    ? "bg-rose-100 text-rose-950 ring-rose-300"
                    : "bg-amber-100 text-amber-950 ring-amber-300"
                }`}
              >
                {data.profile_echo.renal_status === "severe_ckd"
                  ? "ERC grave (TFG <30)"
                  : "ERC moderada (TFG 30–59)"}
              </span>
            )}
            {data.profile_echo.renal_status === "unspecified" && (
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700 ring-1 ring-slate-300">
                Función renal no verificada
              </span>
            )}
            {data.profile_echo.hepatic_status === "impaired" && (
              <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-bold text-amber-950 ring-1 ring-amber-300">
                Insuficiencia hepática
              </span>
            )}
            {data.profile_echo.hepatic_status === "unspecified" && (
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700 ring-1 ring-slate-300">
                Función hepática no verificada
              </span>
            )}
            {data.profile_echo.pregnant && (
              <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-bold text-rose-950 ring-1 ring-rose-300">
                Embarazo activo
              </span>
            )}
            {(data.profile_echo.known_genotypes || []).map((kg) => {
              const isRaw =
                kg.evidence_status === "exploratory_raw_unconfirmed" ||
                (kg.assay_modality != null && kg.assay_modality !== "validated_pgx_report");
              return (
                <span
                  key={`brief-pgx-${kg.gene}`}
                  className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-mono-code text-[11px] font-bold ring-1 ${
                    isRaw
                      ? "bg-amber-100 text-amber-950 ring-amber-400"
                      : "bg-indigo-100 text-indigo-950 ring-indigo-300"
                  }`}
                >
                  <Dna
                    className={`h-3 w-3 ${isRaw ? "text-amber-700" : "text-indigo-700"}`}
                    aria-hidden="true"
                  />
                  {kg.gene}
                  {kg.diplotype ? ` ${kg.diplotype}` : ""} ({kg.phenotype})
                  {isRaw ? " · SIN CONFIRMAR" : ""}
                </span>
              );
            })}
            {data.unresolved_inputs.length > 0 && (
              <span className="rounded-full bg-amber-200 px-2 py-0.5 text-[11px] font-bold text-amber-950 ring-1 ring-amber-400">
                Sin resolver ({data.unresolved_inputs.length}): {data.unresolved_inputs.join(", ")}
              </span>
            )}
          </div>
          <p className="mt-1.5 text-xs text-slate-700">{brief.reconciliation_summary_es}</p>
          {data.data_confidence && (
            <GlobalDataConfidencePill
              assessment={data.data_confidence}
              viewMode="professional"
              compactInline
            />
          )}
          {data.combo_expansions_es.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {data.combo_expansions_es.map((note, idx) => (
                <span
                  key={idx}
                  className="rounded-lg bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-950 ring-1 ring-teal-200"
                >
                  FDC: {note}
                </span>
              ))}
            </div>
          )}
          {(() => {
            const exploratoryHits = data.drugs.flatMap((d) =>
              d.pgx_findings.filter(
                (p) =>
                  p.evidence_status === "exploratory_raw_unconfirmed" &&
                  p.recommended_action_code === "exploratory_confirm_in_clinical_lab",
              ),
            );
            if (exploratoryHits.length === 0) return null;
            return (
              <div className="mt-2.5 space-y-2 rounded-xl border border-amber-300 bg-amber-50/90 p-3 text-xs text-amber-950">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-extrabold">
                    <Dna className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                    <span>
                      Señal PGx en datos crudos — SIN CONFIRMAR ({exploratoryHits.length})
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      document
                        .getElementById("pgx-constancia-section")
                        ?.scrollIntoView({ behavior: "smooth", block: "center" });
                    }}
                    className="no-print rounded-lg bg-amber-700 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-amber-800"
                  >
                    Cerrar en Constructor de Plan Acordado ↓
                  </button>
                </div>
                <ul className="space-y-1.5">
                  {exploratoryHits.map((ep) => (
                    <li
                      key={`brief-exp-${ep.drug_inn_en}-${ep.gene}`}
                      className="rounded-lg bg-white/90 px-2.5 py-1.5 text-[11px] ring-1 ring-amber-200"
                    >
                      <div className="flex flex-wrap items-center gap-1.5 font-bold text-slate-900">
                        <span>
                          {ep.drug_inn_es} · {ep.gene} ({ep.known_phenotype})
                        </span>
                        {ep.confidence_profile && (
                          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-950 ring-1 ring-amber-300">
                            {ep.confidence_profile.certainty_label_pro_es}
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 leading-relaxed text-slate-800">
                        {ep.dose_guidance_summary_es || ep.clinical_detail_es}
                      </p>
                      {ep.confidence_profile && (
                        <p className="mt-1 text-[10.5px] font-semibold text-indigo-950">
                          Confirmación dirigida óptima: {ep.confidence_profile.targeted_test_name_es} (TAT:{" "}
                          {ep.confidence_profile.typical_tat_es}) — no se requiere WGS.
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            );
          })()}
        </div>

        {/* 1-click Copy for EHR (Estándar / SBAR / RAYEN-TrakCare / Selene-Diraya) + Pro Dossier & Branding */}
        <div className="no-print flex w-full flex-col items-stretch gap-2 sm:w-auto sm:items-end">
          <div className="flex flex-wrap items-center gap-1" role="group" aria-label="Formato de copia para HCE">
            <span className="mr-1 text-[11px] font-semibold text-slate-500">Formato HCE:</span>
            {HCE_FORMAT_OPTIONS.map((opt) => {
              const effectivePro = Boolean(isProActive || IS_NATIVE_SHELL);
              const locked = Boolean(opt.proOnly && !effectivePro);
              const active = hceMode === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => {
                    if (locked) {
                      onOpenProModal?.("license");
                      return;
                    }
                    setHceMode(opt.id);
                  }}
                  className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-bold transition ${
                    active
                      ? "bg-teal-900 text-white shadow-2xs"
                      : locked
                        ? "bg-indigo-50 text-indigo-900 ring-1 ring-indigo-200 hover:bg-indigo-100"
                        : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  {locked && <Lock className="h-2.5 w-2.5 text-indigo-700" aria-hidden="true" />}
                  {opt.label}
                </button>
              );
            })}
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void handleCopy(buildEhrWithJournal(hceMode), "ehr")}
              className="inline-flex min-h-[42px] flex-1 items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-semibold text-white shadow-2xs transition hover:bg-teal-900 sm:flex-none"
            >
              {copiedMode === "ehr" ? (
                <Check className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <ClipboardCopy className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {copiedMode === "ehr"
                ? "¡Copiado para HCE!"
                : `Copiar ${HCE_FORMAT_OPTIONS.find((o) => o.id === hceMode)?.label || "HCE"}`}
            </button>
            <button
              type="button"
              onClick={() => void handleCopy(buildEhrWithJournal("sbar_sefac"), "sbar")}
              className="inline-flex min-h-[42px] flex-1 items-center justify-center gap-1.5 rounded-xl border border-teal-300 bg-teal-50 px-3 py-2 text-xs font-semibold text-teal-950 transition hover:bg-teal-100 sm:flex-none"
            >
              {copiedMode === "sbar" ? (
                <Check className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <Send className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {copiedMode === "sbar" ? "¡SBAR copiada!" : "Nota SBAR"}
            </button>
            {onPrintClinicalDossier && (
              <button
                type="button"
                onClick={() => {
                  if (isProActive || IS_NATIVE_SHELL) {
                    onPrintClinicalDossier();
                  } else {
                    onOpenProModal?.("license");
                  }
                }}
                className={`inline-flex min-h-[42px] flex-1 items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold transition sm:flex-none ${
                  isProActive || IS_NATIVE_SHELL
                    ? "bg-indigo-800 text-white shadow-2xs hover:bg-indigo-900"
                    : "border border-indigo-300 bg-indigo-50 text-indigo-950 hover:bg-indigo-100"
                }`}
              >
                {isProActive || IS_NATIVE_SHELL ? (
                  <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <Lock className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                )}
                Dossier Clínico PDF
                {!isProActive && !IS_NATIVE_SHELL && (
                  <span className="rounded bg-indigo-200 px-1.5 py-0.5 text-[10px] font-extrabold text-indigo-950">
                    PRO
                  </span>
                )}
              </button>
            )}
            {!IS_NATIVE_SHELL && onOpenProModal && (
              <button
                type="button"
                onClick={() => onOpenProModal(isProActive ? "branding" : "license")}
                className={`inline-flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold transition ${
                  isProActive
                    ? "border border-emerald-300 bg-emerald-50 text-emerald-950 hover:bg-emerald-100"
                    : "border border-amber-300 bg-amber-50 text-amber-950 hover:bg-amber-100"
                }`}
              >
                <Award className="h-3.5 w-3.5" aria-hidden="true" />
                {isProActive ? "Membrete Pro" : "Activar Pro"}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Critical Red Allergy & Therapeutic Duplicate Strip in Professional View */}
      {((data.allergy_alerts?.length || 0) > 0 || (data.duplicate_alerts?.length || 0) > 0) && (
        <div className="space-y-2 rounded-xl border-2 border-rose-400 bg-rose-50/90 p-3.5 text-xs text-rose-950">
          <div className="flex items-center gap-1.5 font-extrabold text-rose-900">
            <AlertOctagon className="h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
            Alertas críticas de conciliación (Alergia / Duplicidad terapéutica)
          </div>
          {(data.allergy_alerts || []).map((al, idx) => (
            <div key={`pro-al-${idx}`} className="rounded-lg bg-white p-2.5 ring-1 ring-rose-300">
              <div className="font-bold text-rose-950">
                {al.label_es}: {al.drug_inn_es}
              </div>
              <p className="mt-0.5 text-slate-800">{al.clinical_detail_es}</p>
            </div>
          ))}
          {(data.duplicate_alerts || []).map((dup, idx) => (
            <div key={`pro-dup-${idx}`} className="rounded-lg bg-white p-2.5 ring-1 ring-rose-300">
              <div className="font-bold text-rose-950">
                {dup.title_es}: {dup.inn_es} ({dup.source_inputs.join(" + ")})
              </div>
              <p className="mt-0.5 text-slate-800">{dup.clinical_detail_es}</p>
            </div>
          ))}
        </div>
      )}

      {/* 4-Tier Actionability Counters & Scope Split */}
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
        <div className="rounded-xl bg-rose-50 p-3 ring-1 ring-rose-200">
          <div className="text-[11px] font-semibold text-rose-900">Tier 1 · Evitar/Modif.</div>
          <div className="mt-0.5 font-mono-code text-xl font-extrabold text-rose-950">
            {brief.tier1_count}
          </div>
        </div>
        <div className="rounded-xl bg-amber-50 p-3 ring-1 ring-amber-200">
          <div className="text-[11px] font-semibold text-amber-900">Tier 2 · Ajustar/Vigilar</div>
          <div className="mt-0.5 font-mono-code text-xl font-extrabold text-amber-950">
            {brief.tier2_count}
          </div>
        </div>
        <div className="rounded-xl bg-teal-50 p-3 ring-1 ring-teal-200">
          <div className="text-[11px] font-semibold text-teal-900">Tier 3 · Contexto PGx</div>
          <div className="mt-0.5 font-mono-code text-xl font-extrabold text-teal-950">
            {brief.tier3_pgx_count}
          </div>
        </div>
        <div className="rounded-xl bg-emerald-50 p-3 ring-1 ring-emerald-200">
          <div className="text-[11px] font-semibold text-emerald-900">Resolvible en Farmacia</div>
          <div className="mt-0.5 font-mono-code text-xl font-extrabold text-emerald-950">
            {brief.pharmacist_resolvable_count}
          </div>
        </div>
        <div className="rounded-xl bg-slate-100 p-3 ring-1 ring-slate-200">
          <div className="text-[11px] font-semibold text-slate-700">Requiere Prescriptor</div>
          <div className="mt-0.5 font-mono-code text-xl font-extrabold text-slate-900">
            {brief.prescriber_required_count}
          </div>
        </div>
      </div>

      {/* Above-the-fold "¡Wow!" CTA: Resolver conflictos + Grafo directly inside 30s brief (Modelo E) */}
      {onOpenOptimizer &&
        (brief.tier1_count > 0 ||
          brief.tier2_count > 0 ||
          (data.duplicate_alerts?.length || 0) > 0 ||
          (data.allergy_alerts?.length || 0) > 0) && (
          <div className="no-print flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-300 bg-gradient-to-r from-indigo-950 via-indigo-900 to-teal-900 px-4 py-3 text-white shadow-xs">
            <div className="min-w-0 flex-1 space-y-0.5">
              <div className="flex flex-wrap items-center gap-2 text-xs font-extrabold">
                <GitBranch className="h-4 w-4 shrink-0 text-amber-300" aria-hidden="true" />
                <span>Resolver conflictos + Grafo de alternativas MBE</span>
                {optimizerQuotaLabelEs && (
                  <span className="rounded-full bg-white/15 px-2 py-0.5 text-[10px] font-bold text-amber-200 ring-1 ring-white/20">
                    {optimizerQuotaLabelEs}
                  </span>
                )}
              </div>
              <p className="text-[11px] leading-snug text-indigo-100">
                Simula reemplazos por fármaco, evalúa interacciones cruzadas y traslada la solución verificada al Plan Acordado. 100 % de las alertas permanecen abiertas gratis.
              </p>
            </div>
            <button
              type="button"
              onClick={onOpenOptimizer}
              className="inline-flex min-h-[40px] shrink-0 items-center gap-1.5 rounded-xl bg-amber-400 px-4 py-2 text-xs font-extrabold text-indigo-950 shadow-xs transition hover:bg-amber-300"
            >
              <Sparkles className="h-4 w-4 shrink-0" aria-hidden="true" />
              Resolver conflictos + Grafo
            </button>
          </div>
        )}

      {/* Telegraphic Key Bullets */}
      <div className="rounded-xl bg-slate-50 p-3.5 ring-1 ring-slate-200">
        <div className="mb-1.5 flex items-center gap-1.5 text-xs font-bold text-slate-900">
          <FileSpreadsheet className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
          Puntos accionables prioritarios:
        </div>
        <ul className="space-y-1 text-xs leading-relaxed text-slate-800">
          {brief.key_bullets_es.map((b, idx) => (
            <li key={idx}>• {b}</li>
          ))}
        </ul>
      </div>

      {/* PRM Método Dáder / SEFAC 3-Column Categorization */}
      {hasPrmDader && (
        <div className="grid gap-2.5 md:grid-cols-3">
          <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-3">
            <div className="mb-1 text-[11px] font-bold uppercase tracking-wide text-indigo-950">
              PRM Necesidad ({prmNeed.length})
            </div>
            {prmNeed.length > 0 ? (
              <ul className="space-y-1 text-xs leading-snug text-slate-800">
                {prmNeed.map((b, idx) => (
                  <li key={idx}>• {b}</li>
                ))}
              </ul>
            ) : (
              <p className="text-[11px] text-slate-500">Sin hallazgos de necesidad/duplicidad.</p>
            )}
          </div>
          <div className="rounded-xl border border-sky-200 bg-sky-50/50 p-3">
            <div className="mb-1 text-[11px] font-bold uppercase tracking-wide text-sky-950">
              PRM Efectividad ({prmEff.length})
            </div>
            {prmEff.length > 0 ? (
              <ul className="space-y-1 text-xs leading-snug text-slate-800">
                {prmEff.map((b, idx) => (
                  <li key={idx}>• {b}</li>
                ))}
              </ul>
            ) : (
              <p className="text-[11px] text-slate-500">Sin alertas de pérdida de eficacia.</p>
            )}
          </div>
          <div className="rounded-xl border border-rose-200 bg-rose-50/50 p-3">
            <div className="mb-1 text-[11px] font-bold uppercase tracking-wide text-rose-950">
              PRM Seguridad ({prmSafety.length})
            </div>
            {prmSafety.length > 0 ? (
              <ul className="space-y-1 text-xs leading-snug text-slate-800">
                {prmSafety.map((b, idx) => (
                  <li key={idx}>• {b}</li>
                ))}
              </ul>
            ) : (
              <p className="text-[11px] text-slate-500">Sin alertas mayores de seguridad.</p>
            )}
          </div>
        </div>
      )}

      {/* Mobile Stacked Reconciliation Cards (< 640px — zero horizontal overflow!) */}
      <div className="space-y-2 sm:hidden">
        {data.drugs.map((ds) => (
          <div
            key={`mob-rec-${ds.drug.inn_en}`}
            className="rounded-xl border border-slate-200 bg-white p-3 text-xs shadow-2xs"
          >
            <div className="flex flex-wrap items-center justify-between gap-1.5">
              <div>
                <span className="text-sm font-bold text-slate-900">{ds.drug.inn_es}</span>
                {ds.drug.raw_dose_text && (
                  <span className="ml-1.5 rounded bg-slate-100 px-1.5 py-0.5 font-mono-code text-[11px] text-slate-800">
                    {ds.drug.raw_dose_text}
                  </span>
                )}
              </div>
              <span
                className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                  ds.drug.is_paused_by_md
                    ? "bg-rose-100 text-rose-900"
                    : ds.drug.treatment_stage === "prn_otc"
                      ? "bg-amber-100 text-amber-900"
                      : ds.drug.is_chronic
                        ? "bg-slate-200 text-slate-800"
                        : "bg-teal-100 text-teal-900"
                }`}
              >
                {ds.drug.is_paused_by_md
                  ? "Pausado (MD)"
                  : ds.drug.treatment_stage === "prn_otc"
                    ? "Puntual/OTC"
                    : ds.drug.treatment_stage === "starting_weeks"
                      ? "Inicio reciente"
                      : ds.drug.is_chronic
                        ? "Habitual"
                        : "Nuevo/Actual"}
              </span>
            </div>
            <div className="mt-1.5 text-slate-700">
              <strong className="text-slate-900">Indicación:</strong>{" "}
              {ds.drug.purpose_clinical_es || ds.drug.therapeutic_class_es}
            </div>
            <div className="mt-1 flex flex-wrap items-center justify-between gap-1 text-[11px]">
              <span>
                <strong className="text-slate-800">Suspensión:</strong>{" "}
                {ds.drug.discontinuation_class === "never_stop_abruptly" ? (
                  <span className="font-bold text-rose-800">No suspender abruptamente</span>
                ) : ds.drug.discontinuation_class === "complete_full_course" ? (
                  <span className="font-semibold text-amber-900">Completar ciclo</span>
                ) : (
                  <span className="text-slate-600">Pausa/ajuste evaluable</span>
                )}
              </span>
              {ds.drug.rxcui && (
                <span className="font-mono-code text-[10px] text-slate-500">
                  RxCUI {ds.drug.rxcui}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Compact Med Reconciliation Table (sm+) */}
      <div className="hidden overflow-x-auto rounded-xl border border-slate-200 sm:block">
        <table className="w-full border-collapse text-left text-xs">
          <thead className="bg-slate-100 text-[11px] font-bold uppercase text-slate-700">
            <tr>
              <th className="px-3 py-2">Principio activo (DCI)</th>
              <th className="px-3 py-2">Estado</th>
              <th className="px-3 py-2">Dosis</th>
              <th className="px-3 py-2">Indicación / Rol</th>
              <th className="px-3 py-2">Suspensión</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 bg-white">
            {data.drugs.map((ds) => (
              <tr key={ds.drug.inn_en}>
                <td className="px-3 py-2 font-bold text-slate-900">
                  {ds.drug.inn_es}
                  {ds.drug.rxcui && (
                    <span className="ml-1.5 font-mono-code text-[10px] font-normal text-slate-500">
                      RxCUI {ds.drug.rxcui}
                    </span>
                  )}
                </td>
                <td className="px-3 py-2">
                  <span
                    className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${
                      ds.drug.is_paused_by_md
                        ? "bg-rose-100 text-rose-900"
                        : ds.drug.treatment_stage === "prn_otc"
                          ? "bg-amber-100 text-amber-900"
                          : ds.drug.is_chronic
                            ? "bg-slate-200 text-slate-800"
                            : "bg-teal-100 text-teal-900"
                    }`}
                  >
                    {ds.drug.is_paused_by_md
                      ? "Pausado (MD)"
                      : ds.drug.treatment_stage === "prn_otc"
                        ? "Puntual/OTC"
                        : ds.drug.treatment_stage === "starting_weeks"
                          ? "Inicio reciente"
                          : ds.drug.is_chronic
                            ? "Habitual"
                            : "Nuevo/Actual"}
                  </span>
                  {ds.drug.prescriber_tag && (
                    <div className="mt-0.5 text-[10px] text-slate-500">{ds.drug.prescriber_tag}</div>
                  )}
                </td>
                <td className="px-3 py-2 font-mono-code text-slate-700">
                  {ds.drug.raw_dose_text || "—"}
                </td>
                <td className="px-3 py-2 text-slate-700">
                  {ds.drug.purpose_clinical_es || ds.drug.therapeutic_class_es}
                </td>
                <td className="px-3 py-2 text-[11px] text-slate-700">
                  {ds.drug.discontinuation_class === "never_stop_abruptly" ? (
                    <span className="font-bold text-rose-800">No suspender abruptamente</span>
                  ) : ds.drug.discontinuation_class === "complete_full_course" ? (
                    <span className="font-semibold text-amber-900">Completar ciclo</span>
                  ) : (
                    <span>Pausa/ajuste evaluable</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Consolidated Monitoring & Lab Orders Strip */}
      {data.monitoring_orders.length > 0 && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-3.5">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-indigo-950">
            <FlaskConical className="h-4 w-4 text-indigo-800" aria-hidden="true" />
            Exámenes / Controles de laboratorio sugeridos ({data.monitoring_orders.length})
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {data.monitoring_orders.map((ord) => (
              <div key={ord.test_name_es} className="rounded-lg bg-white p-2.5 text-xs ring-1 ring-indigo-200">
                <div className="flex flex-wrap items-center justify-between gap-1">
                  <span className="font-bold text-indigo-950">{ord.test_name_es}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                      ord.order_purpose === "efficacy"
                        ? "bg-emerald-100 text-emerald-900"
                        : "bg-rose-100 text-rose-900"
                    }`}
                  >
                    {ord.order_purpose === "efficacy" ? "Meta de eficacia" : "Seguridad"}
                  </span>
                </div>
                <div className="mt-0.5 text-[11px] font-semibold text-teal-800">{ord.timing_es}</div>
                <div className="mt-0.5 text-[11px] text-slate-600">{ord.rationale_es}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
