"use client";

import { useEffect, useState } from "react";
import {
  Activity,
  AlertOctagon,
  CalendarPlus,
  Check,
  CheckCircle2,
  Clock,
  ExternalLink,
  Flag,
  PhoneCall,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { copyTextSafe } from "@/lib/mobileUtils";
import { extractPrimaryEmergencyTel } from "./EmergencyWalletModal";
import type {
  SymptomCorrelation,
  SymptomJournalEntry,
  SymptomTriageItem,
  ViewMode,
} from "@/lib/types";

interface HomeSymptomTriageProps {
  correlations: SymptomCorrelation[];
  triageItems: SymptomTriageItem[];
  emergencyNumber: string;
  adrPortalName?: string;
  adrPortalUrl?: string;
  medicationsList?: string[];
  viewMode: ViewMode;
  profileKey?: string;
  onJournalChange?: (entries: SymptomJournalEntry[]) => void;
}

const LEGACY_JOURNAL_STORAGE_KEY = "pascal_symptom_journal_v1";

export function HomeSymptomTriage({
  correlations,
  triageItems,
  emergencyNumber,
  adrPortalName,
  adrPortalUrl,
  medicationsList = [],
  viewMode,
  profileKey = "default",
  onJournalChange,
}: HomeSymptomTriageProps) {
  const [journal, setJournal] = useState<SymptomJournalEntry[]>([]);
  const [noteInput, setNoteInput] = useState("");
  const [selectedSymptomForLog, setSelectedSymptomForLog] = useState("");
  const [copiedAdr, setCopiedAdr] = useState(false);

  const storageKey =
    profileKey === "default"
      ? LEGACY_JOURNAL_STORAGE_KEY
      : `${LEGACY_JOURNAL_STORAGE_KEY}_${profileKey}`;
  const emergencyTel = extractPrimaryEmergencyTel(emergencyNumber);

  const handleCopyAndOpenAdr = async () => {
    const lines = [
      "Resumen anónimo para notificación de sospecha de RAM (sin datos personales):",
      `• Medicamentos en uso: ${medicationsList.join(", ") || "Ver receta"}`,
    ];
    if (correlations.length > 0) {
      lines.push(
        `• Síntomas reportados: ${correlations.map((c) => c.symptom_label_es).join("; ")}`,
      );
    }
    if (journal.length > 0) {
      lines.push(
        `• Bitácora domiciliaria: ${journal
          .slice(0, 4)
          .map((j) => `[${j.dateIso}] ${j.tag}: ${j.note}`)
          .join(" | ")}`,
      );
    }
    const ok = await copyTextSafe(lines.join("\n"));
    if (ok) {
      setCopiedAdr(true);
      setTimeout(() => setCopiedAdr(false), 3000);
    }
    if (adrPortalUrl) {
      window.open(adrPortalUrl, "_blank", "noopener,noreferrer");
    }
  };

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(storageKey);
      if (raw) {
        const parsed = JSON.parse(raw) as Array<
          Partial<SymptomJournalEntry> & { dateLabel?: string; symptomTitle?: string }
        >;
        if (Array.isArray(parsed)) {
          const normalized: SymptomJournalEntry[] = parsed
            .filter((p) => Boolean(p && (p.note || p.tag || p.symptomTitle)))
            .map((p, idx) => ({
              id: String(p.id || `j-${idx}`),
              dateIso: String(p.dateIso || p.dateLabel || new Date().toISOString().slice(0, 10)),
              tag: String(p.tag || p.symptomTitle || "Observación en casa"),
              note: String(p.note || ""),
            }))
            .slice(0, 14);
          setJournal(normalized);
          onJournalChange?.(normalized);
          return;
        }
      }
      setJournal([]);
      onJournalChange?.([]);
    } catch {
      // Ignore localStorage failures
    }
  }, [storageKey, onJournalChange]);

  const persistJournal = (next: SymptomJournalEntry[]) => {
    setJournal(next);
    onJournalChange?.(next);
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(next));
    } catch {
      // Ignore storage quota errors
    }
  };

  const addJournalEntry = () => {
    const title = selectedSymptomForLog || noteInput.trim();
    if (!title) return;
    const now = new Date();
    const entry: SymptomJournalEntry = {
      id: `${now.getTime()}`,
      dateIso: now.toLocaleDateString("es", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }),
      tag: selectedSymptomForLog || "Observación en casa",
      note: noteInput.trim() || "Registrado desde guía de señales del prospecto",
    };
    persistJournal([entry, ...journal].slice(0, 14));
    setNoteInput("");
    setSelectedSymptomForLog("");
  };

  if (correlations.length === 0 && triageItems.length === 0) return null;

  const urgentItems = triageItems.filter((t) => t.tier === "urgent_er");
  const clinicItems = triageItems.filter((t) => t.tier === "call_clinic_48h");
  const expectedItems = triageItems.filter((t) => t.tier === "expected_home");

  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Activity className="h-5 w-5 text-rose-700" aria-hidden="true" />
            {viewMode === "caregiver"
              ? "Guía de señales del prospecto oficial en casa: alertas descritas y efectos frecuentes"
              : "Guía de señales del prospecto oficial: alertas descritas y efectos documentados"}
          </h2>
          <p className="mt-0.5 text-xs text-slate-600">
            Referencia bibliográfica basada en fichas técnicas y prospectos públicos (<strong>AEMPS CIMA · OpenFDA SPL · EMA EPAR</strong>).{" "}
            <strong>Pascal no diagnostica, no realiza triaje clínico ni descarta urgencias</strong>: ante cualquier molestia nueva, intensa o que te preocupe, consulta con un profesional.
          </p>
        </div>
        <a
          href={`tel:${emergencyTel}`}
          className="inline-flex min-h-[42px] items-center gap-1.5 rounded-full bg-rose-700 px-3.5 py-1.5 text-xs font-extrabold text-white shadow-xs transition hover:bg-rose-800"
        >
          <PhoneCall className="h-4 w-4 shrink-0" aria-hidden="true" />
          Llamar Emergencias: {emergencyNumber}
        </a>
      </div>

      {/* Active Observed-Symptom Correlations (when user ticked symptoms in form!) */}
      {correlations.length > 0 && (
        <div className="space-y-2 rounded-xl border-2 border-amber-400 bg-amber-50/90 p-4">
          <div className="text-xs font-bold uppercase tracking-wide text-amber-950">
            Cruce con los síntomas que reportaste hoy
          </div>
          {correlations.map((corr) => (
            <div
              key={corr.symptom_code}
              className="rounded-xl bg-white p-3 ring-1 ring-amber-200"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-bold text-slate-900">{corr.symptom_label_es}</span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                    corr.urgency_tier === "urgent_er"
                      ? "bg-rose-800 text-white"
                      : corr.urgency_tier === "call_clinic_48h"
                        ? "bg-amber-700 text-white"
                        : "bg-emerald-700 text-white"
                  }`}
                >
                  {corr.urgency_tier === "urgent_er"
                    ? "Señal de alerta en prospecto · atención médica"
                    : corr.urgency_tier === "call_clinic_48h"
                      ? "Descrito en ficha técnica · comentar en consulta"
                      : "Efecto frecuente documentado en prospecto"}
                </span>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-800">
                {viewMode === "professional"
                  ? corr.clinical_note_es
                  : viewMode === "caregiver"
                    ? corr.caregiver_guidance_es
                    : corr.patient_guidance_es}
              </p>
              {corr.linked_findings_es && corr.linked_findings_es.length > 0 && (
                <ul className="mt-2 space-y-1 rounded-lg bg-amber-50/80 px-2.5 py-2 text-[11px] font-medium text-amber-950 ring-1 ring-amber-200">
                  {corr.linked_findings_es.map((finding, idx) => (
                    <li key={idx}>• {finding}</li>
                  ))}
                </ul>
              )}
              {corr.suspected_drugs_es.length > 0 && (
                <div className="mt-1.5 flex flex-wrap gap-1 text-[11px] text-slate-600">
                  <span className="font-semibold">Fármacos relacionados:</span>
                  {corr.suspected_drugs_es.map((d) => (
                    <span key={d} className="rounded bg-slate-100 px-1.5 py-0.5 font-medium text-slate-800">
                      {d}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* 3-Tier Triage Grid */}
      <div className="grid gap-3 lg:grid-cols-3">
        {/* Tier 1: Urgent ER */}
        <div className="rounded-xl border border-rose-300 bg-rose-50/70 p-3.5">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-rose-950">
            <AlertOctagon className="h-4 w-4 text-rose-800" aria-hidden="true" />
            Urgencias HOY ({urgentItems.length})
          </div>
          {urgentItems.length === 0 ? (
            <p className="text-xs text-slate-600">
              Ante dificultad para respirar, hinchazón de cara/lengua o desmayo, acude siempre a urgencias ({emergencyNumber}).
            </p>
          ) : (
            <div className="space-y-2">
              {urgentItems.map((it) => (
                <div key={it.symptom_code} className="rounded-lg bg-white p-2.5 text-xs ring-1 ring-rose-200">
                  <div className="font-bold text-rose-950">{it.title_es}</div>
                  <p className="mt-1 text-slate-700">{it.what_to_do_es}</p>
                  {it.differentiation_tip_es && (
                    <p className="mt-1.5 rounded bg-rose-50 p-2 text-[11px] font-medium text-rose-950">
                      {it.differentiation_tip_es}
                    </p>
                  )}
                  <div className="mt-1.5 text-[11px] text-slate-500">
                    Por: {it.linked_drugs_es.join(", ")}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Tier 2: Call Clinic 24-48h */}
        <div className="rounded-xl border border-amber-300 bg-amber-50/70 p-3.5">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-amber-950">
            <Clock className="h-4 w-4 text-amber-800" aria-hidden="true" />
            Llamar o consultar en 24–48 h ({clinicItems.length})
          </div>
          {clinicItems.length === 0 ? (
            <p className="text-xs text-slate-600">Sin señales específicas de consulta intermedia para este listado.</p>
          ) : (
            <div className="space-y-2">
              {clinicItems.map((it) => (
                <div key={it.symptom_code} className="rounded-lg bg-white p-2.5 text-xs ring-1 ring-amber-200">
                  <div className="font-bold text-amber-950">{it.title_es}</div>
                  <p className="mt-1 text-slate-700">{it.what_to_do_es}</p>
                  {it.differentiation_tip_es && (
                    <p className="mt-1.5 rounded bg-amber-50 p-2 text-[11px] font-medium text-amber-950">
                      {it.differentiation_tip_es}
                    </p>
                  )}
                  <div className="mt-1.5 text-[11px] text-slate-500">
                    Por: {it.linked_drugs_es.join(", ")}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Tier 3: Expected Harmless */}
        <div className="rounded-xl border border-emerald-300 bg-emerald-50/70 p-3.5">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-emerald-950">
            <CheckCircle2 className="h-4 w-4 text-emerald-800" aria-hidden="true" />
            Descritos en prospecto (referencia — confirmar ante duda) ({expectedItems.length})
          </div>
          {expectedItems.length === 0 ? (
            <p className="text-xs text-slate-600">
              Molestias leves pasajeras (ej. leve náusea inicial) suelen ceder al tomar el remedio con comida si corresponde.
            </p>
          ) : (
            <div className="space-y-2">
              {expectedItems.map((it) => (
                <div key={it.symptom_code} className="rounded-lg bg-white p-2.5 text-xs ring-1 ring-emerald-200">
                  <div className="flex items-start gap-1.5 font-bold text-emerald-950">
                    <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
                    <span>{it.title_es}</span>
                  </div>
                  <p className="mt-1 text-slate-700">{it.what_to_do_es}</p>
                  {it.differentiation_tip_es && (
                    <p className="mt-1.5 rounded bg-emerald-50 p-2 text-[11px] font-medium text-emerald-950">
                      {it.differentiation_tip_es}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* 14-day local observation journal for Caregiver / Patient (stored ONLY in localStorage!) */}
      {viewMode !== "professional" && (
        <div className="no-print rounded-xl border border-slate-200 bg-slate-50/80 p-3.5">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
              <CalendarPlus className="h-4 w-4 text-teal-800" aria-hidden="true" />
              Bitácora rápida en casa (solo en este dispositivo · para llevar a tu control)
            </div>
            {journal.length > 0 && (
              <button
                type="button"
                onClick={() => persistJournal([])}
                className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-600 hover:text-rose-800"
              >
                <Trash2 className="h-3 w-3" aria-hidden="true" />
                Borrar bitácora
              </button>
            )}
          </div>

          <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
            <select
              aria-label="Seleccionar señal para registrar"
              value={selectedSymptomForLog}
              onChange={(e) => setSelectedSymptomForLog(e.target.value)}
              className="min-h-[42px] rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-base text-slate-900 sm:min-h-0 sm:text-xs"
            >
              <option value="">Elegir síntoma o nota libre…</option>
              {triageItems.map((it) => (
                <option key={it.symptom_code} value={it.title_es}>
                  {it.title_es}
                </option>
              ))}
            </select>
            <input
              type="text"
              maxLength={120}
              value={noteInput}
              onChange={(e) => setNoteInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && addJournalEntry()}
              placeholder="Ej: Dolor leve en muslos al 3° día · presión 115/70"
              className="min-h-[42px] min-w-48 flex-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-base text-slate-900 sm:min-h-0 sm:text-xs"
            />
            <button
              type="button"
              onClick={addJournalEntry}
              disabled={!selectedSymptomForLog && !noteInput.trim()}
              className="min-h-[42px] rounded-lg bg-teal-800 px-4 py-1.5 text-xs font-semibold text-white hover:bg-teal-900 disabled:opacity-40 sm:min-h-0"
            >
              Anotar hoy
            </button>
          </div>

          {journal.length > 0 && (
            <ul className="mt-2.5 space-y-1.5 text-xs text-slate-700">
              {journal.slice(0, 6).map((j) => (
                <li
                  key={j.id}
                  className="flex items-center justify-between gap-2 rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-slate-200"
                >
                  <span className="min-w-0 flex-1">
                    <strong className="text-slate-900">{j.dateIso}:</strong> {j.tag} — {j.note}
                  </span>
                  <button
                    type="button"
                    aria-label={`Eliminar registro ${j.tag}`}
                    onClick={() => persistJournal(journal.filter((x) => x.id !== j.id))}
                    className="inline-flex min-h-[34px] min-w-[34px] shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-rose-50 hover:text-rose-700"
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* 1-Click National Pharmacovigilance ADR Reporting Bridge (NotificaRAM / SVI ISP / WHO-UMC / ANMAT) */}
      {adrPortalUrl && adrPortalName && (
        <div className="no-print flex flex-wrap items-center justify-between gap-3 rounded-xl border border-teal-200 bg-teal-50/60 p-3 text-xs">
          <div className="flex items-start gap-2">
            <Flag className="mt-0.5 h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
            <div>
              <div className="font-bold text-teal-950">
                ¿Sospechas un efecto adverso real? Puedes notificarlo oficialmente
              </div>
              <p className="text-[11px] text-slate-700">
                Copia un resumen anónimo de tus medicamentos y bitácora y abre el portal oficial de farmacovigilancia de tu país (<strong>{adrPortalName}</strong>).
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => void handleCopyAndOpenAdr()}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-teal-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-900"
          >
            {copiedAdr ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />}
            {copiedAdr ? "Resumen copiado · Abriendo portal" : `Notificar en ${adrPortalName.split("(")[0].trim()}`}
          </button>
        </div>
      )}
    </section>
  );
}
