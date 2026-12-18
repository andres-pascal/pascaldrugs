"use client";

import { useState } from "react";
import {
  Activity,
  Ban,
  Check,
  ClipboardCopy,
  FileText,
  Lock,
  Printer,
  ShieldAlert,
  Stethoscope,
  Users,
} from "lucide-react";
import {
  GP_QUICK_NOISE_SCRIPTS,
  type ChildPughClass,
  type CubeSliceResponse,
} from "@/lib/cube";

interface GpBrief90sViewProps {
  response: CubeSliceResponse;
  egfr: number | null | undefined;
  childPugh: ChildPughClass;
  crpMgL: number | null | undefined;
  onUpdateClinicalLabs: (patch: {
    egfr?: number | null;
    child_pugh?: ChildPughClass;
    crp_mg_l?: number | null;
  }) => void;
}

interface GpZoneItem {
  target: string;
  epistemic_state: string;
  credibility_tier: number;
  qualitative_band: string;
  prov_subtype: string;
  action_1line: string;
  alternatives: string[];
  next_exam?: string | null;
  what_not_to_order: string[];
  cascade_letter: boolean;
  cascade_blocked_reason?: string | null;
  script_15s?: string | null;
  citations: string[];
}

interface CascadeLetterItem {
  gene: string;
  variant_label: string;
  inheritance: string;
  letter_body_es: string;
}

export function GpBrief90sView({
  response,
  egfr,
  childPugh,
  crpMgL,
  onUpdateClinicalLabs,
}: GpBrief90sViewProps) {
  const [hceFormat, setHceFormat] = useState<
    "standard_soap" | "sbar_sefac" | "rayen_trakcare" | "selene_diraya"
  >("standard_soap");
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [activeNoiseMarker, setActiveNoiseMarker] = useState<string>("MTHFR");
  const [selectedCascade, setSelectedCascade] = useState<CascadeLetterItem | null>(null);

  const view = response.rendered_view as Record<string, unknown>;
  const zone1 = (view.zone_1_act_today_stat as GpZoneItem[] | undefined) || [];
  const zone3 = (view.zone_3_risk_calendar_cascade as GpZoneItem[] | undefined) || [];
  const zone4 = (view.zone_4_no_action_15sec_scripts as GpZoneItem[] | undefined) || [];
  const cascadeLetters = (view.cascade_family_letters as CascadeLetterItem[] | undefined) || [];
  const hceNotes = (view.hce_notes as Record<string, string> | undefined) || {};

  const copyText = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 2200);
    } catch {
      // ignore clipboard restrictions
    }
  };

  const quickScript =
    GP_QUICK_NOISE_SCRIPTS.find((s) => s.marker === activeNoiseMarker) ||
    GP_QUICK_NOISE_SCRIPTS[0];

  return (
    <div className="space-y-4">
      {/* Top 5-sec Trust & Inline Organ-Function Strip */}
      <div className="rounded-2xl border border-slate-300 bg-white p-4 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-extrabold text-indigo-950">
                <Stethoscope className="h-3.5 w-3.5" /> Brief Clínico APS (Lectura &lt;90 s)
              </span>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-bold text-slate-800">
                Ancestría: {response.dominant_ancestry} · {response.prs_engine_selected}
              </span>
              <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-[11px] font-bold text-teal-950">
                Utilidad: {response.overall_utility_grade}
              </span>
            </div>
            <p className="text-xs text-slate-600">
              Motor Cubo v{response.engine_version} · KB SHA-256{" "}
              <code className="rounded bg-slate-100 px-1 py-0.5 font-mono text-[11px]">
                {response.kb_bundle_sha256.slice(0, 12)}
              </code>{" "}
              · Apoyo informativo No-SaMD (0 % PHI)
            </p>
          </div>

          <div className="no-print flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-slate-50"
            >
              <Printer className="h-3.5 w-3.5" />
              Imprimir 1 Pág
            </button>
          </div>
        </div>

        {/* Live Editable Inline Clinical Modifiers -> Recalculate AS_eff dynamically! */}
        <div className="no-print mt-3 flex flex-wrap items-center gap-3 rounded-xl bg-slate-50 px-3 py-2 text-xs ring-1 ring-slate-200">
          <span className="inline-flex items-center gap-1 font-extrabold text-slate-800">
            <Activity className="h-3.5 w-3.5 text-teal-700" />
            Fenoconversión en vivo:
          </span>
          <label className="inline-flex items-center gap-1.5 font-semibold text-slate-700">
            eGFR:
            <input
              type="number"
              min={5}
              max={150}
              value={egfr ?? ""}
              placeholder=">60"
              onChange={(e) =>
                onUpdateClinicalLabs({
                  egfr: e.target.value ? Number(e.target.value) : null,
                })
              }
              className="w-16 rounded-lg border border-slate-300 bg-white px-2 py-0.5 text-xs font-bold text-slate-900"
            />
          </label>
          <label className="inline-flex items-center gap-1.5 font-semibold text-slate-700">
            Child-Pugh:
            <select
              value={childPugh}
              onChange={(e) =>
                onUpdateClinicalLabs({ child_pugh: e.target.value as ChildPughClass })
              }
              className="rounded-lg border border-slate-300 bg-white px-2 py-0.5 text-xs font-bold text-slate-900"
            >
              <option value="NONE">Normal</option>
              <option value="A">CP-A</option>
              <option value="B">CP-B</option>
              <option value="C">CP-C</option>
            </select>
          </label>
          <label className="inline-flex items-center gap-1.5 font-semibold text-slate-700">
            PCR (mg/L):
            <input
              type="number"
              min={0}
              max={400}
              value={crpMgL ?? ""}
              placeholder="<50"
              onChange={(e) =>
                onUpdateClinicalLabs({
                  crp_mg_l: e.target.value ? Number(e.target.value) : null,
                })
              }
              className="w-16 rounded-lg border border-slate-300 bg-white px-2 py-0.5 text-xs font-bold text-slate-900"
            />
          </label>
        </div>
      </div>

      {/* ZONA 1: STAT */}
      <section className="rounded-2xl border-l-4 border-rose-600 bg-white p-4 shadow-2xs ring-1 ring-slate-200">
        <h3 className="flex items-center gap-2 text-sm font-extrabold text-rose-900">
          <ShieldAlert className="h-4 w-4" /> ZONA 1 · REVISIÓN PRIORITARIA HOY (STAT)
        </h3>
        {zone1.length === 0 && response.active_hard_stops.length === 0 ? (
          <p className="mt-2 text-xs text-slate-600">
            Sin conflictos farmacológicos ni procedimentales STAT activos hoy.
          </p>
        ) : (
          <div className="mt-2.5 space-y-2">
            {response.active_hard_stops.map((hs, i) => (
              <div
                key={`hs-${i}`}
                className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-bold text-rose-950 ring-1 ring-rose-200"
              >
                {hs}
              </div>
            ))}
            {zone1.map((z, i) => (
              <div key={i} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-xs">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-extrabold text-slate-900">{z.target}</span>
                  <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-slate-700 ring-1 ring-slate-300">
                    {z.qualitative_band}
                  </span>
                  {z.prov_subtype !== "NONE" && (
                    <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-950">
                      {z.prov_subtype}
                    </span>
                  )}
                </div>
                <p className="mt-1 text-slate-800">{z.action_1line}</p>
                {z.alternatives.length > 0 && (
                  <p className="mt-1 font-semibold text-teal-900">
                    Opciones de guía: {z.alternatives.join(" · ")}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* ZONA 2: Consolidated CLIA Order + WHAT NOT TO ORDER */}
      <section className="rounded-2xl border-l-4 border-amber-500 bg-white p-4 shadow-2xs ring-1 ring-slate-200">
        <h3 className="text-sm font-extrabold text-amber-950">
          ZONA 2 · ORDEN CONFIRMATORIA CONSOLIDADA (+ QUÉ NO PEDIR)
        </h3>
        {response.consolidated_clia_order.recommended ? (
          <div className="mt-2.5 space-y-2.5 text-xs">
            <div className="rounded-xl bg-amber-50/80 p-3 ring-1 ring-amber-200">
              <p className="font-extrabold text-slate-900">
                Modalidad ({response.consolidated_clia_order.urgency}):{" "}
                <code>{response.consolidated_clia_order.modalities.join(", ")}</code> →{" "}
                {response.consolidated_clia_order.targets.join(" · ")}
              </p>
              <p className="mt-1 text-slate-700">{response.consolidated_clia_order.rationale}</p>
              {response.consolidated_clia_order.empirical_safe_bridge.length > 0 && (
                <p className="mt-1.5 font-semibold text-teal-900">
                  Puente clínico reversible mientras llega CLIA:{" "}
                  {response.consolidated_clia_order.empirical_safe_bridge.join(" | ")}
                </p>
              )}
            </div>

            {response.consolidated_clia_order.what_not_to_order.length > 0 && (
              <div className="rounded-xl border border-rose-200 bg-rose-50/60 p-3 text-rose-950">
                <p className="flex items-center gap-1.5 font-extrabold text-rose-900">
                  <Ban className="h-3.5 w-3.5" /> QUÉ NO PEDIR (Evitar desperdicio / falsos negativos)
                </p>
                <ul className="mt-1 list-disc space-y-0.5 pl-4">
                  {response.consolidated_clia_order.what_not_to_order.map((a, i) => (
                    <li key={i}>{a}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <p className="mt-2 text-xs text-slate-600">
            No se requieren pruebas genéticas confirmatorias adicionales.
          </p>
        )}

        {response.orthogonal_overrides.length > 0 && (
          <div className="mt-2.5 rounded-xl bg-teal-50 p-3 text-xs text-teal-950 ring-1 ring-teal-200">
            <p className="font-extrabold">Desempate ortogonal directo (0 ADN extra):</p>
            <ul className="mt-1 list-disc pl-4">
              {response.orthogonal_overrides.map((ov, i) => (
                <li key={i}>{ov}</li>
              ))}
            </ul>
          </div>
        )}
      </section>

      {/* Prescriber Phenoconversion Matrix Table */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <h3 className="text-sm font-extrabold text-slate-900">
          Matriz Dinámica de Fenoconversión (Prescriptor / Farmacia Clínica: AS_eff = AS_geno × φ)
        </h3>
        <div className="mt-2.5 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] uppercase text-slate-600">
              <tr>
                <th className="px-2.5 py-2">Enzima</th>
                <th className="px-2.5 py-2">φ DDI</th>
                <th className="px-2.5 py-2">φ Hígado ({childPugh})</th>
                <th className="px-2.5 py-2">φ Riñón</th>
                <th className="px-2.5 py-2">φ PCR</th>
                <th className="px-2.5 py-2">φ Total</th>
                <th className="px-2.5 py-2">Modificadores Activos</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {response.phenoconversion_matrix.map((row) => (
                <tr
                  key={row.enzyme}
                  className={row.phi_total < 0.75 ? "bg-amber-50/70 font-semibold" : ""}
                >
                  <td className="px-2.5 py-1.5 font-bold text-slate-900">{row.enzyme}</td>
                  <td className="px-2.5 py-1.5">{row.phi_ddi}</td>
                  <td className="px-2.5 py-1.5">{row.phi_hepatic}</td>
                  <td className="px-2.5 py-1.5">{row.phi_renal}</td>
                  <td className="px-2.5 py-1.5">{row.phi_inflam}</td>
                  <td className="px-2.5 py-1.5 font-extrabold text-teal-900">{row.phi_total}</td>
                  <td className="px-2.5 py-1.5 text-slate-600">
                    {row.ddi_sources.length > 0 ? row.ddi_sources.join(", ") : "Basal"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* ZONA 3: Risk, Calendar & CLIA-Locked Cascade Family Letter */}
      <section className="rounded-2xl border-l-4 border-sky-600 bg-white p-4 shadow-2xs ring-1 ring-slate-200">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-extrabold text-sky-950">
            ZONA 3 · CONTEXTO DE RIESGO, CALENDARIO Y CASCADA FAMILIAR
          </h3>
          {cascadeLetters.length > 0 ? (
            <button
              type="button"
              onClick={() => setSelectedCascade(cascadeLetters[0])}
              className="inline-flex items-center gap-1.5 rounded-xl bg-sky-700 px-3 py-1.5 text-xs font-bold text-white hover:bg-sky-800"
            >
              <Users className="h-3.5 w-3.5" />
              Carta Familiar en Cascada (CLIA Tier 1)
            </button>
          ) : (
            <span
              title="Candado CLIA: la carta familiar solo se habilita para variantes patogénicas confirmadas en laboratorio clínico CLIA."
              className="inline-flex items-center gap-1 rounded-xl bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600"
            >
              <Lock className="h-3 w-3" /> Cascada bloqueada sin CLIA Tier 1
            </span>
          )}
        </div>

        <div className="mt-2.5 space-y-2 text-xs">
          {zone3.length === 0 ? (
            <p className="text-slate-600">Seguir calendario preventivo estándar por edad y sexo.</p>
          ) : (
            zone3.map((z, i) => (
              <div key={i} className="rounded-xl bg-slate-50 p-3 ring-1 ring-slate-200">
                <span className="font-extrabold text-slate-900">{z.target}:</span>{" "}
                <span className="text-slate-700">{z.action_1line}</span>
              </div>
            ))
          )}
          {response.blind_spots_summary.length > 0 && (
            <p className="text-[11px] font-semibold text-amber-900">
              Puntos ciegos declarados ({response.blind_spots_summary.length}):{" "}
              {response.blind_spots_summary.join(" · ")}
            </p>
          )}
        </div>
      </section>

      {/* ZONA 4: 15-Second Noise Scripts (Detected + Always-Searchable Picker) */}
      <section className="rounded-2xl border-l-4 border-slate-400 bg-white p-4 shadow-2xs ring-1 ring-slate-200">
        <h3 className="text-sm font-extrabold text-slate-900">
          ZONA 4 · NO ACTUAR / GUIONES DE 15 SEGUNDOS PARA RUIDO
        </h3>
        {zone4.length > 0 && (
          <div className="mt-2 space-y-1.5 text-xs">
            {zone4.map((z, i) => (
              <div key={i} className="rounded-lg bg-slate-50 p-2.5 ring-1 ring-slate-200">
                <p className="font-extrabold text-slate-900">{z.target}</p>
                <p className="mt-0.5 italic text-slate-700">“{z.script_15s || z.action_1line}”</p>
              </div>
            ))}
          </div>
        )}

        {/* Quick 15-second GP library (usable even when the patient asks verbally without an upload) */}
        <div className="no-print mt-3 border-t border-slate-100 pt-3">
          <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
            Selector rápido de guiones de 15 s para consulta:
          </p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {GP_QUICK_NOISE_SCRIPTS.map((s) => (
              <button
                key={s.marker}
                type="button"
                onClick={() => setActiveNoiseMarker(s.marker)}
                className={`rounded-lg border px-2 py-1 text-[11px] font-bold ${
                  activeNoiseMarker === s.marker
                    ? "border-slate-800 bg-slate-900 text-white"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                {s.label}
              </button>
            ))}
          </div>
          <div className="mt-2 rounded-xl bg-slate-50 p-3 text-xs ring-1 ring-slate-200">
            <p className="italic text-slate-800">“{quickScript.script15s}”</p>
            <p className="mt-1 text-[11px] font-semibold text-teal-900">
              Alternativa clínica real: {quickScript.clinicalAlternative} · Ref: {quickScript.citation}
            </p>
          </div>
        </div>
      </section>

      {/* 1-Click Copyable HCE Notes (4 EHR Formats) */}
      <section className="no-print rounded-2xl border border-indigo-200 bg-indigo-50/40 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-indigo-700" />
            <h3 className="text-sm font-extrabold text-indigo-950">
              Nota lista para pegar en HCE (0 % PHI · Blindaje de procedencia y puntos ciegos)
            </h3>
          </div>
          <button
            type="button"
            onClick={() => copyText("hce", hceNotes[hceFormat] || "")}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-700 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-800"
          >
            {copiedKey === "hce" ? <Check className="h-3.5 w-3.5" /> : <ClipboardCopy className="h-3.5 w-3.5" />}
            {copiedKey === "hce" ? "Copiado a portapapeles" : "Copiar Nota HCE"}
          </button>
        </div>

        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {(
            [
              ["standard_soap", "Estándar / SOAP"],
              ["sbar_sefac", "SBAR Farmacia (SEFAC)"],
              ["rayen_trakcare", "RAYEN / TrakCare"],
              ["selene_diraya", "Selene / Diraya (SNS)"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setHceFormat(key)}
              className={`rounded-lg border px-2.5 py-1 text-xs font-bold ${
                hceFormat === key
                  ? "border-indigo-700 bg-indigo-700 text-white"
                  : "border-indigo-200 bg-white text-indigo-900 hover:bg-indigo-50"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <pre className="mt-2.5 max-h-48 overflow-auto whitespace-pre-wrap rounded-xl bg-white p-3 font-mono text-[11px] text-slate-800 ring-1 ring-indigo-200">
          {hceNotes[hceFormat] || "Nota HCE no disponible."}
        </pre>
      </section>

      {/* Cascade Family Letter Modal (Only rendered for Tier 1 CLIA) */}
      {selectedCascade && (
        <div
          role="dialog"
          aria-modal="true"
          onClick={() => setSelectedCascade(null)}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl bg-white p-5 shadow-2xl space-y-3"
          >
            <div className="flex items-center justify-between">
              <h4 className="text-base font-extrabold text-slate-900">
                Carta Familiar en Cascada — {selectedCascade.gene} (CLIA Tier 1)
              </h4>
              <button
                type="button"
                onClick={() => setSelectedCascade(null)}
                className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-bold text-slate-700"
              >
                Cerrar
              </button>
            </div>
            <p className="text-xs text-slate-600">
              0 % PHI en servidor: puedes copiar este texto y añadir tu firma localmente antes de entregarlo o enviarlo a familiares directos.
            </p>
            <pre className="whitespace-pre-wrap rounded-xl bg-slate-50 p-3.5 text-xs leading-relaxed text-slate-800 ring-1 ring-slate-200">
              {selectedCascade.letter_body_es}
            </pre>
            <button
              type="button"
              onClick={() => copyText("cascade", selectedCascade.letter_body_es)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-teal-700 px-4 py-2 text-xs font-bold text-white hover:bg-teal-800"
            >
              {copiedKey === "cascade" ? <Check className="h-3.5 w-3.5" /> : <ClipboardCopy className="h-3.5 w-3.5" />}
              {copiedKey === "cascade" ? "Carta copiada" : "Copiar Carta Familiar"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
