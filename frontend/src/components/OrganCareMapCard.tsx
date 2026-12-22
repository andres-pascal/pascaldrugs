"use client";

import { useState } from "react";
import {
  Activity,
  Brain,
  ChevronDown,
  ChevronUp,
  Droplets,
  FlaskConical,
  HeartPulse,
  ShieldCheck,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import type {
  OrganConvergenceBand,
  OrganLoadProfile,
  OrganSystemConvergenceItem,
  OrganSystemId,
  ViewMode,
} from "@/lib/types";

interface OrganCareMapCardProps {
  profile: OrganLoadProfile;
  viewMode: ViewMode;
  hideElevatedCnsCard?: boolean;
  onJumpToExam?: (examId: string) => void;
  onSelectDrug?: (innEn: string) => void;
}

const ORGAN_ICON: Record<OrganSystemId, typeof HeartPulse> = {
  renal: Droplets,
  hepatic: Activity,
  cardiac_qtc: HeartPulse,
  gi_bleeding: Stethoscope,
  cns_acb: Brain,
  hematologic_immune: ShieldCheck,
};

const BAND_UI: Record<
  OrganConvergenceBand,
  { card: string; badge: string; barCount: number; barColor: string }
> = {
  habitual: {
    card: "border-emerald-200 bg-emerald-50/40",
    badge: "bg-emerald-100 text-emerald-950 ring-emerald-300",
    barCount: 1,
    barColor: "bg-emerald-500",
  },
  vigilar: {
    card: "border-amber-200 bg-amber-50/55",
    badge: "bg-amber-100 text-amber-950 ring-amber-300",
    barCount: 2,
    barColor: "bg-amber-500",
  },
  atencion: {
    card: "border-rose-200 bg-rose-50/60",
    badge: "bg-rose-100 text-rose-950 ring-rose-300",
    barCount: 3,
    barColor: "bg-rose-600",
  },
};

function OrganMeter3Segments({ band }: { band: OrganConvergenceBand }) {
  const { barCount, barColor } = BAND_UI[band];
  return (
    <span className="inline-flex items-center gap-0.5" aria-hidden="true">
      {[1, 2, 3].map((seg) => (
        <span
          key={seg}
          className={`h-2 w-3.5 rounded-sm ${seg <= barCount ? barColor : "bg-slate-200"}`}
        />
      ))}
    </span>
  );
}

function OrganRowCard({
  item,
  viewMode,
  onJumpToExam,
  onSelectDrug,
}: {
  item: OrganSystemConvergenceItem;
  viewMode: ViewMode;
  onJumpToExam?: (examId: string) => void;
  onSelectDrug?: (innEn: string) => void;
}) {
  const Icon = ORGAN_ICON[item.organ_id] || Activity;
  const ui = BAND_UI[item.band];
  const protective = item.contributors.filter((c) => c.role_kind === "protective_routine_check");
  const clearance = item.contributors.filter((c) => c.role_kind === "clearance_pathway");
  const caution = item.contributors.filter((c) => c.role_kind === "additive_caution");
  const tips =
    viewMode === "caregiver" && item.caregiver_watch_signs_es.length > 0
      ? item.caregiver_watch_signs_es
      : item.patient_care_habits_es;

  return (
    <div className={`space-y-2 rounded-xl border p-3.5 ${ui.card}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-white text-slate-800 shadow-2xs ring-1 ring-slate-200">
            <Icon className="h-4 w-4 text-teal-800" aria-hidden="true" />
          </span>
          <div>
            <h4 className="text-xs font-extrabold text-slate-950">{item.label_patient_es}</h4>
            {item.vulnerability_label_es && (
              <span className="text-[10.5px] font-semibold text-slate-600">
                Tu contexto actual: {item.vulnerability_label_es}
              </span>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2">
          <OrganMeter3Segments band={item.band} />
          <span className={`rounded-full px-2.5 py-0.5 text-[10.5px] font-extrabold ring-1 ${ui.badge}`}>
            {item.band_label_patient_es}
          </span>
        </div>
      </div>

      {/* Explicit 3-Role Separation so protective medicines are NEVER confused with risk! */}
      <div className="space-y-1.5 text-[11px]">
        {protective.length > 0 && (
          <div className="flex flex-wrap items-center gap-1">
            <span className="font-bold text-emerald-900">Protegen (control rutinario):</span>
            {protective.map((c) => (
              <button
                key={`p:${c.inn_en}`}
                type="button"
                onClick={() => onSelectDrug?.(c.inn_en)}
                className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-0.5 font-bold text-emerald-950 ring-1 ring-emerald-300 hover:bg-emerald-50"
              >
                {c.inn_es}
                {c.is_never_stop && <span title="No suspender sin indicación médica">🛡️</span>}
              </button>
            ))}
          </div>
        )}

        {clearance.length > 0 && (
          <div className="flex flex-wrap items-center gap-1">
            <span className="font-bold text-sky-950">Se procesan o eliminan aquí:</span>
            {clearance.map((c) => (
              <button
                key={`cl:${c.inn_en}`}
                type="button"
                onClick={() => onSelectDrug?.(c.inn_en)}
                className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-0.5 font-bold text-sky-950 ring-1 ring-sky-200 hover:bg-sky-50"
              >
                {c.inn_es}
                {c.is_never_stop && <span title="No suspender sin indicación médica">🛡️</span>}
              </button>
            ))}
          </div>
        )}

        {caution.length > 0 && (
          <div className="flex flex-wrap items-center gap-1">
            <span className="font-bold text-rose-950">Piden cuidado adicional:</span>
            {caution.map((c) => (
              <button
                key={`ca:${c.inn_en}`}
                type="button"
                onClick={() => onSelectDrug?.(c.inn_en)}
                className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-0.5 font-bold text-rose-950 ring-1 ring-rose-300 hover:bg-rose-50"
              >
                {c.inn_es}
                {c.is_never_stop && <span title="No suspender sin indicación médica">🛡️</span>}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Calm Practical Habits (Patient) or Watch Signs (Caregiver) */}
      {tips.length > 0 && (
        <ul className="space-y-0.5 border-t border-slate-200/70 pt-2 text-[11px] leading-snug text-slate-700">
          {tips.slice(0, 2).map((tip) => (
            <li key={tip} className="flex items-start gap-1.5">
              <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-teal-600" aria-hidden="true" />
              <span>{tip}</span>
            </li>
          ))}
        </ul>
      )}

      {/* Footer: Never-Stop Reassurance + 1-Tap Exam Reference Link */}
      <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
        {item.has_never_stop_drug ? (
          <span className="inline-flex items-center gap-1 text-[10.5px] font-bold text-amber-900">
            🛡️ Incluye tratamientos que no se deben suspender por tu cuenta.
          </span>
        ) : (
          <span />
        )}
        {item.linked_lab_exam_id && onJumpToExam && (
          <button
            type="button"
            onClick={() => onJumpToExam(item.linked_lab_exam_id!)}
            className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-extrabold text-teal-900 ring-1 ring-teal-300 transition hover:bg-teal-50"
          >
            <FlaskConical className="h-3 w-3 shrink-0" aria-hidden="true" />
            Ver examen relacionado
          </button>
        )}
      </div>
    </div>
  );
}

export function OrganCareMapCard({
  profile,
  viewMode,
  hideElevatedCnsCard = false,
  onJumpToExam,
  onSelectDrug,
}: OrganCareMapCardProps) {
  const [showHabitual, setShowHabitual] = useState(false);

  const visibleOrgans = profile.organs.filter(
    (o) => !(hideElevatedCnsCard && o.organ_id === "cns_acb" && o.band !== "habitual"),
  );
  const elevated = visibleOrgans.filter((o) => o.band !== "habitual");
  const habitual = visibleOrgans.filter((o) => o.band === "habitual");

  if (visibleOrgans.length === 0) return null;

  const headline =
    viewMode === "caregiver" ? profile.caregiver_headline_es : profile.patient_headline_es;

  return (
    <section
      aria-label="Mapa de cuidado por órgano"
      className="space-y-3 rounded-2xl border border-teal-200 bg-white p-4 shadow-xs"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-0.5">
          <h3 className="flex items-center gap-2 text-sm font-extrabold text-teal-950">
            <Sparkles className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
            Dónde trabajan y cómo cuidar tus órganos con este esquema
          </h3>
          <p className="text-xs text-slate-700">{headline}</p>
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold text-slate-600">
          Referencia orientativa · No mide daño
        </span>
      </div>

      {/* Expanded Cards for Vigilar / Atención Organs */}
      {elevated.length > 0 ? (
        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
          {elevated.map((item) => (
            <OrganRowCard
              key={item.organ_id}
              item={item}
              viewMode={viewMode}
              onJumpToExam={onJumpToExam}
              onSelectDrug={onSelectDrug}
            />
          ))}
        </div>
      ) : (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 px-3.5 py-2.5 text-xs font-semibold text-emerald-950">
          Ningún órgano presenta sobrecarga acumulada en las fichas técnicas de este esquema. Mantén tus controles médicos habituales.
        </div>
      )}

      {/* Calm Collapsible Footer for Habitual Organs */}
      {habitual.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-slate-50/75 px-3 py-2">
          <button
            type="button"
            onClick={() => setShowHabitual((v) => !v)}
            className="flex w-full flex-wrap items-center justify-between gap-2 text-left text-[11px] font-bold text-slate-700 hover:text-teal-900"
          >
            <span>
              <strong className="text-emerald-800">En trabajo habitual:</strong>{" "}
              {habitual.map((h) => h.label_patient_es).join(" · ")}
            </span>
            <span className="inline-flex items-center gap-1 text-teal-800">
              {showHabitual ? "Ocultar" : "Ver detalle"}
              {showHabitual ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
            </span>
          </button>
          {showHabitual && (
            <div className="mt-2.5 grid grid-cols-1 gap-2 md:grid-cols-2">
              {habitual.map((item) => (
                <OrganRowCard
                  key={item.organ_id}
                  item={item}
                  viewMode={viewMode}
                  onJumpToExam={onJumpToExam}
                  onSelectDrug={onSelectDrug}
                />
              ))}
            </div>
          )}
        </div>
      )}

      <p className="text-[10.5px] leading-snug text-slate-500">
        {profile.no_samd_notice_es}
      </p>
    </section>
  );
}
