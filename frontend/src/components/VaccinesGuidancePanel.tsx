"use client";

import { useMemo, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  ExternalLink,
  Globe2,
  HeartPulse,
  Info,
  PhoneCall,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Syringe,
} from "lucide-react";
import type { VaccineCatalogItem, VaccineGuidancePayload, ViewMode } from "@/lib/types";

interface VaccinesGuidancePanelProps {
  guidance: VaccineGuidancePayload;
  viewMode: ViewMode;
}

type VaccineTab = "all" | "priority" | "avoid_live" | "allergies" | "side_effects";

export function VaccinesGuidancePanel({ guidance, viewMode }: VaccinesGuidancePanelProps) {
  const isPro = viewMode === "professional";
  const [activeTab, setActiveTab] = useState<VaccineTab>("all");
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({});
  const [copiedQuestions, setCopiedQuestions] = useState(false);

  const counts = useMemo(() => {
    const avoidLive = guidance.vaccines.filter((v) => v.relevance_tier === "avoid_live").length;
    const priority = guidance.vaccines.filter((v) => v.relevance_tier === "priority").length;
    return {
      all: guidance.vaccines.length,
      priority,
      avoidLive,
      allergies: guidance.allergy_matrix.length,
      sideEffects: guidance.side_effects_guide.length,
    };
  }, [guidance]);

  const filteredVaccines = useMemo(() => {
    if (activeTab === "priority") {
      return guidance.vaccines.filter((v) => v.relevance_tier === "priority");
    }
    if (activeTab === "avoid_live") {
      return guidance.vaccines.filter(
        (v) => v.relevance_tier === "avoid_live" || v.vaccine_type === "live_attenuated",
      );
    }
    return guidance.vaccines;
  }, [guidance.vaccines, activeTab]);

  function toggleExpanded(id: string) {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  async function handleCopyQuestions() {
    if (!guidance.questions_for_clinic_es.length) return;
    const text = [
      `Preguntas orientativas para mi médico o vacunatorio (${guidance.local_program.program_label_es}):`,
      ...guidance.questions_for_clinic_es.map((q, idx) => `${idx + 1}. ${q}`),
      "",
      "Nota: Lista educativa generada con Concomitant Pascal (0 % datos personales · verificar siempre carné oficial).",
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopiedQuestions(true);
      setTimeout(() => setCopiedQuestions(false), 2600);
    } catch {
      /* ignore clipboard fallback */
    }
  }

  return (
    <section
      aria-label="Vacunas, seguridad con medicamentos, alergias y calendario local"
      className="space-y-4"
    >
      {/* 1. Executive Context Header */}
      <div className="rounded-2xl border border-teal-200 bg-gradient-to-br from-teal-50/90 via-white to-sky-50/60 p-4 shadow-xs sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="inline-flex flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-800 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                <Syringe className="h-3.5 w-3.5" aria-hidden="true" />
                {isPro ? "Vacunas · Evidencia Int. + Programa Local" : "Vacunas por edad, perfil y remedios"}
              </span>
              <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold text-slate-700 ring-1 ring-slate-200">
                {guidance.stage_label_es}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-sky-100 px-2.5 py-0.5 text-[11px] font-bold text-sky-900">
                <Globe2 className="h-3 w-3" aria-hidden="true" />
                {guidance.local_program.country_name_es} · {guidance.local_program.program_label_es}
              </span>
            </div>
            <h2 className="text-base font-extrabold text-slate-900 sm:text-lg">
              {isPro
                ? "Orientación Vacunal Cruzada con Medicación Activa, Alergias y Calendario Nacional"
                : "Qué vacunas corresponden a esta etapa y qué cuidar con tus medicamentos"}
            </h2>
            <p className="max-w-3xl text-xs leading-relaxed text-slate-700">
              {guidance.disclaimer_es}
            </p>
          </div>
          <a
            href={guidance.local_program.official_portal_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-teal-300 bg-white px-3 py-2 text-xs font-bold text-teal-900 shadow-2xs transition hover:bg-teal-50"
          >
            Calendario oficial ({guidance.local_program.country_iso2})
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
        </div>

        {guidance.inferred_risk_labels_es.length > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-teal-100 pt-2.5">
            <span className="text-[11px] font-bold text-slate-600">
              Criterios detectados en el perfil/esquema:
            </span>
            {guidance.inferred_risk_labels_es.map((label) => (
              <span
                key={label}
                className="rounded-lg bg-white px-2 py-0.5 text-[11px] font-semibold text-teal-900 ring-1 ring-teal-200"
              >
                {label}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* 2. Live Drug × Vaccine Safety Alerts (ONLY rendered when active drugs/profile trigger!) */}
      {guidance.safety_alerts.length > 0 && (
        <div className="space-y-2.5" aria-label="Cruces activos entre medicamentos y vacunas">
          <div className="flex items-center gap-2 text-xs font-extrabold uppercase tracking-wide text-slate-700">
            <ShieldAlert className="h-4 w-4 text-rose-700" aria-hidden="true" />
            Cruces detectados entre tu esquema/perfil y las vacunas ({guidance.safety_alerts.length})
          </div>
          {guidance.safety_alerts.map((alert) => {
            const isHigh = alert.severity === "priority";
            const isMod = alert.severity === "moderate";
            const cardCls = isHigh
              ? "border-rose-300 bg-rose-50/90 text-rose-950"
              : isMod
                ? "border-amber-300 bg-amber-50/90 text-amber-950"
                : "border-sky-200 bg-sky-50/80 text-sky-950";
            const badgeCls = isHigh
              ? "bg-rose-700 text-white"
              : isMod
                ? "bg-amber-700 text-white"
                : "bg-sky-700 text-white";
            const Icon = isHigh ? AlertOctagon : isMod ? AlertTriangle : Info;
            return (
              <div
                key={alert.alert_id}
                className={`rounded-2xl border p-4 shadow-2xs ${cardCls}`}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex items-start gap-2.5">
                    <Icon className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold uppercase ${badgeCls}`}>
                          {isHigh ? "Prioridad alta" : isMod ? "Precaución práctica" : "Dato útil"}
                        </span>
                        {alert.trigger_drugs_es.map((drug) => (
                          <span
                            key={`${alert.alert_id}-${drug}`}
                            className="rounded-md bg-white/90 px-2 py-0.5 text-[11px] font-bold text-slate-800 ring-1 ring-slate-300/70"
                          >
                            {drug}
                          </span>
                        ))}
                      </div>
                      <h3 className="text-sm font-extrabold">{alert.headline_es}</h3>
                    </div>
                  </div>
                </div>
                <p className="mt-2 text-xs leading-relaxed sm:text-[13px]">
                  {isPro ? alert.clinical_message_es : alert.patient_message_es}
                </p>
                <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white/80 px-3 py-2 text-xs font-semibold text-slate-800 ring-1 ring-slate-200/70">
                  <span>
                    <strong>Qué hacer:</strong> {alert.action_es}
                  </span>
                  {isPro && (
                    <span className="text-[11px] font-bold text-slate-600">
                      Base: {alert.evidence_basis_es}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* 3. Sub-Navigation Pills */}
      <div
        role="tablist"
        aria-label="Secciones de vacunas"
        className="flex flex-wrap gap-1.5 rounded-2xl border border-slate-200 bg-white p-1.5 shadow-2xs"
      >
        {(
          [
            { id: "all", label: `Todas (${counts.all})` },
            { id: "priority", label: `Prioritarias (${counts.priority})` },
            ...(counts.avoidLive > 0
              ? [{ id: "avoid_live" as const, label: `Evitar / Vivas (${counts.avoidLive})` }]
              : [{ id: "avoid_live" as const, label: "Vacunas vivas" }]),
            { id: "allergies", label: `Alergias: mitos y realidad (${counts.allergies})` },
            { id: "side_effects", label: "Efectos secundarios" },
          ] as Array<{ id: VaccineTab; label: string }>
        ).map((tab) => {
          const active = activeTab === tab.id;
          const isDangerTab = tab.id === "avoid_live" && counts.avoidLive > 0;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setActiveTab(tab.id)}
              className={`min-h-[38px] rounded-xl px-3 py-1.5 text-xs font-bold transition ${
                active
                  ? isDangerTab
                    ? "bg-rose-700 text-white shadow-xs"
                    : "bg-teal-800 text-white shadow-xs"
                  : isDangerTab
                    ? "bg-rose-50 text-rose-900 hover:bg-rose-100"
                    : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* 4A. Vaccine Cards List */}
      {(activeTab === "all" || activeTab === "priority" || activeTab === "avoid_live") && (
        <div className="space-y-3">
          {filteredVaccines.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 text-center text-xs text-slate-600">
              No hay vacunas en esta categoría para el filtro actual. Prueba con «Todas».
            </div>
          ) : (
            filteredVaccines.map((vac) => (
              <VaccineCard
                key={vac.vaccine_id}
                vaccine={vac}
                isPro={isPro}
                countryIso2={guidance.local_program.country_iso2}
                expanded={Boolean(expandedIds[vac.vaccine_id])}
                onToggle={() => toggleExpanded(vac.vaccine_id)}
              />
            ))
          )}
        </div>
      )}

      {/* 4B. Allergies: Real Contraindications vs. Common Myths */}
      {activeTab === "allergies" && (
        <div className="space-y-3">
          <div className="rounded-2xl border border-sky-200 bg-sky-50/70 p-4 text-xs leading-relaxed text-sky-950">
            <strong>Mitos vs. precauciones reales en alergias y vacunas:</strong> muchas personas retrasan vacunas
            importantes por mitos antiguos (como alergia al huevo en gripe o alergia a la penicilina). Aquí
            separamos con claridad lo que <strong>NO</strong> impide vacunarse de lo que <strong>SÍ</strong> exige
            revisión previa.
          </div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {guidance.allergy_matrix.map((item) => (
              <article
                key={item.allergy_id}
                className={`rounded-2xl border p-4 shadow-2xs ${
                  item.matches_user_profile
                    ? "border-2 border-indigo-400 bg-indigo-50/50"
                    : item.is_myth
                      ? "border-emerald-200 bg-white"
                      : "border-amber-200 bg-white"
                }`}
              >
                <div className="flex flex-wrap items-center gap-1.5">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${
                      item.is_myth
                        ? "bg-emerald-100 text-emerald-900"
                        : "bg-rose-100 text-rose-900"
                    }`}
                  >
                    {item.is_myth ? (
                      <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                    ) : (
                      <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                    )}
                    {item.badge_es}
                  </span>
                  {item.matches_user_profile && (
                    <span className="rounded-full bg-indigo-700 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
                      Marcada en tu perfil
                    </span>
                  )}
                </div>
                <h3 className="mt-2 text-sm font-extrabold text-slate-900">{item.title_es}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
                  {isPro ? item.summary_clinical_es : item.summary_patient_es}
                </p>
                <div className="mt-2.5 space-y-1 rounded-xl bg-slate-50 p-2.5 text-[11px] text-slate-700">
                  <div>
                    <strong className="text-slate-900">Vacunas involucradas:</strong> {item.affected_vaccines_es}
                  </div>
                  <div>
                    <strong className="text-slate-900">Conducta orientativa:</strong> {item.action_es}
                  </div>
                </div>
              </article>
            ))}
          </div>
        </div>
      )}

      {/* 4C. Expected Side Effects vs. Real Red Flags */}
      {activeTab === "side_effects" && (
        <div className="space-y-3">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {guidance.side_effects_guide.map((tier) => {
              const isUrgent = tier.tier === "urgent_immediate_or_delayed";
              return (
                <article
                  key={tier.tier}
                  className={`rounded-2xl border p-4 shadow-2xs ${
                    isUrgent
                      ? "border-rose-300 bg-rose-50/70 text-rose-950"
                      : "border-emerald-200 bg-emerald-50/60 text-emerald-950"
                  }`}
                >
                  <div className="flex items-center gap-2">
                    {isUrgent ? (
                      <AlertOctagon className="h-5 w-5 shrink-0 text-rose-700" aria-hidden="true" />
                    ) : (
                      <HeartPulse className="h-5 w-5 shrink-0 text-emerald-700" aria-hidden="true" />
                    )}
                    <h3 className="text-sm font-extrabold">{tier.title_es}</h3>
                  </div>
                  <p className="mt-1 text-[11px] font-semibold opacity-90">{tier.timeframe_es}</p>
                  <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs leading-relaxed">
                    {tier.items_es.map((line) => (
                      <li key={line}>{line}</li>
                    ))}
                  </ul>
                  <div className="mt-3 rounded-xl bg-white/90 p-3 text-xs leading-relaxed text-slate-800 ring-1 ring-slate-200/70">
                    <strong>{isPro ? "Criterio clínico:" : "Qué hacer en casa:"}</strong>{" "}
                    {isPro ? tier.guidance_clinical_es : tier.guidance_patient_es}
                  </div>
                </article>
              );
            })}
          </div>

          {/* Emergency & Pharmacovigilance ESAVI Strip */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 text-xs text-slate-700 shadow-2xs">
            <div className="flex items-center gap-2.5">
              <PhoneCall className="h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
              <div>
                <strong className="text-slate-900">
                  Urgencias ({guidance.local_program.country_name_es}): {guidance.emergency_number_es}
                </strong>
                <p className="text-[11px] text-slate-600">
                  Ante una reacción sospechosa tras vacunarte (ESAVI), puedes notificarla también en el portal oficial de tu país.
                </p>
              </div>
            </div>
            {guidance.adr_portal_url && (
              <a
                href={guidance.adr_portal_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-800"
              >
                {guidance.adr_portal_name_es || "Portal de Farmacovigilancia"}
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            )}
          </div>
        </div>
      )}

      {/* 5. National Immunization Program Overlay Card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="text-[11px] font-bold uppercase tracking-wide text-teal-800">
              Cobertura y programa local ({guidance.local_program.country_name_es})
            </div>
            <h3 className="text-sm font-extrabold text-slate-900">
              {guidance.local_program.authority_name_es}
            </h3>
          </div>
          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
            Revisión: {guidance.local_program.last_reviewed_iso}
          </span>
        </div>
        <p className="mt-2 text-xs leading-relaxed text-slate-700">
          {guidance.local_program.overview_es}
        </p>
        <ul className="mt-2.5 list-disc space-y-1 pl-4 text-xs text-slate-700">
          {guidance.local_program.highlights_es.map((h) => (
            <li key={h}>{h}</li>
          ))}
        </ul>
      </div>

      {/* 6. Copyable Clinic / Vacunatorio Questions */}
      {guidance.questions_for_clinic_es.length > 0 && (
        <div className="rounded-2xl border border-teal-200 bg-teal-50/50 p-4 shadow-2xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-extrabold text-teal-950">
              <Sparkles className="h-4 w-4 text-teal-700" aria-hidden="true" />
              Preguntas listas para llevar al vacunatorio o a tu consulta
            </div>
            <button
              type="button"
              onClick={handleCopyQuestions}
              className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white transition hover:bg-teal-900"
            >
              {copiedQuestions ? (
                <>
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  Copiadas
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                  Copiar preguntas
                </>
              )}
            </button>
          </div>
          <ol className="mt-2.5 list-decimal space-y-1.5 pl-4 text-xs leading-relaxed text-slate-800">
            {guidance.questions_for_clinic_es.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}

function VaccineCard({
  vaccine,
  isPro,
  countryIso2,
  expanded,
  onToggle,
}: {
  vaccine: VaccineCatalogItem;
  isPro: boolean;
  countryIso2: string;
  expanded: boolean;
  onToggle: () => void;
}) {
  const isAvoidLive = vaccine.relevance_tier === "avoid_live";
  const isLive = vaccine.vaccine_type === "live_attenuated";
  const isPriority = vaccine.relevance_tier === "priority";

  const borderCls = isAvoidLive
    ? "border-rose-300 bg-rose-50/40"
    : isPriority
      ? "border-teal-200 bg-white"
      : "border-slate-200 bg-white";

  return (
    <article className={`rounded-2xl border p-4 shadow-2xs transition ${borderCls}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0 flex-1 space-y-1.5">
          <div className="flex flex-wrap items-center gap-1.5">
            {isAvoidLive ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-rose-700 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                <AlertOctagon className="h-3 w-3" aria-hidden="true" />
                Evitar sin especialista (Viva)
              </span>
            ) : isPriority ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-teal-800 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                <ShieldCheck className="h-3 w-3" aria-hidden="true" />
                Prioritaria para tu perfil
              </span>
            ) : vaccine.relevance_tier === "routine_stage" ? (
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-bold text-slate-700">
                Calendario habitual
              </span>
            ) : (
              <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold text-indigo-800">
                Viajeros / según riesgo
              </span>
            )}

            <span
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                isLive
                  ? "bg-rose-100 text-rose-900 ring-1 ring-rose-200"
                  : "bg-emerald-50 text-emerald-900 ring-1 ring-emerald-200"
              }`}
            >
              {isLive ? "Virus vivo atenuado" : "Inactivada / Recombinante / ARNm"}
            </span>
          </div>

          <h3 className="text-sm font-extrabold text-slate-900 sm:text-[15px]">
            {vaccine.name_es}
          </h3>
          <p className="text-[11px] font-medium text-slate-600">
            <strong>Protege contra:</strong> {vaccine.target_diseases_es}
          </p>
        </div>

        <button
          type="button"
          onClick={onToggle}
          aria-expanded={expanded}
          className="inline-flex shrink-0 items-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-bold text-slate-700 hover:bg-slate-50"
        >
          {expanded ? "Ocultar detalles" : "Esquema, alergias y efectos"}
          {expanded ? (
            <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
          )}
        </button>
      </div>

      {/* Why matched */}
      {vaccine.match_reasons_es.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {vaccine.match_reasons_es.map((reason) => (
            <span
              key={reason}
              className={`rounded-lg px-2 py-0.5 text-[11px] font-semibold ${
                isAvoidLive
                  ? "bg-rose-100/80 text-rose-950"
                  : "bg-teal-50 text-teal-900"
              }`}
            >
              {reason}
            </span>
          ))}
        </div>
      )}

      {/* Dual-Lens Primary Summary */}
      <p className="mt-2.5 text-xs leading-relaxed text-slate-800 sm:text-[13px]">
        {isPro ? vaccine.clinical_notes_es : vaccine.patient_summary_es}
      </p>

      {/* Local Country Note Highlight */}
      {vaccine.local_country_note_es && (
        <div className="mt-2.5 rounded-xl border border-sky-200 bg-sky-50/70 px-3 py-2 text-xs text-sky-950">
          <strong className="font-extrabold">En tu país ({countryIso2}):</strong>{" "}
          {vaccine.local_country_note_es}
        </div>
      )}

      {/* Expandable Full Details */}
      {expanded && (
        <div className="mt-3 space-y-2.5 border-t border-slate-200 pt-3 text-xs text-slate-700">
          <div className="rounded-xl bg-slate-50 p-3">
            <div className="font-extrabold text-slate-900">Esquema orientativo</div>
            <p className="mt-1 whitespace-pre-line leading-relaxed">{vaccine.schedule_summary_es}</p>
          </div>

          <div className="rounded-xl bg-slate-50 p-3">
            <div className="font-extrabold text-slate-900">
              {isPro ? "Plataforma y embarazo" : "Embarazo y tipo de vacuna"}
            </div>
            <p className="mt-1 leading-relaxed">
              {isPro && (
                <>
                  <strong>Plataforma:</strong> {vaccine.platform_label_es}.{" "}
                </>
              )}
              <strong>Embarazo:</strong> {vaccine.pregnancy_note_es}
            </p>
          </div>

          <div className="rounded-xl bg-amber-50/70 p-3 text-amber-950 ring-1 ring-amber-200/70">
            <div className="font-extrabold">Alergias y excipientes</div>
            <p className="mt-1 leading-relaxed">{vaccine.allergy_guidance_es}</p>
          </div>

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            <div className="rounded-xl bg-emerald-50/60 p-3 text-emerald-950 ring-1 ring-emerald-200/70">
              <div className="font-extrabold">Esperables (24–48 h)</div>
              <ul className="mt-1 list-disc space-y-1 pl-4">
                {vaccine.expected_side_effects_es.map((eff) => (
                  <li key={eff}>{eff}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl bg-rose-50/70 p-3 text-rose-950 ring-1 ring-rose-200/70">
              <div className="font-extrabold">Señales de alarma (consultar)</div>
              <ul className="mt-1 list-disc space-y-1 pl-4">
                {vaccine.red_flag_side_effects_es.map((rf) => (
                  <li key={rf}>{rf}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-slate-500">
            <span>
              <strong>Evidencia internacional:</strong> {vaccine.evidence_basis_es}
            </span>
            <a
              href={vaccine.official_source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 font-bold text-teal-800 underline hover:text-teal-950"
            >
              Fuente oficial
              <ExternalLink className="h-3 w-3" aria-hidden="true" />
            </a>
          </div>
        </div>
      )}
    </article>
  );
}
