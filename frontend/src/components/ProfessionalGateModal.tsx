"use client";

import { useState } from "react";
import { AlertTriangle, ShieldCheck, Stethoscope, User, X } from "lucide-react";

const STORAGE_KEY = "pascal_pro_attested_v1";

export function isProfessionalAttestedInSession(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return (
      window.localStorage.getItem(STORAGE_KEY) === "yes" ||
      window.sessionStorage.getItem(STORAGE_KEY) === "yes"
    );
  } catch {
    return false;
  }
}

export function markProfessionalAttestedInSession(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(STORAGE_KEY, "yes");
    window.sessionStorage.setItem(STORAGE_KEY, "yes");
  } catch {
    // Ignore restricted storage environments
  }
}

interface ProfessionalGateModalProps {
  open: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ProfessionalGateModal({
  open,
  onConfirm,
  onCancel,
}: ProfessionalGateModalProps) {
  const [checked, setChecked] = useState(false);

  if (!open) return null;

  const handleConfirm = () => {
    if (!checked) return;
    markProfessionalAttestedInSession();
    setChecked(false);
    onConfirm();
  };

  const handleCancel = () => {
    setChecked(false);
    onCancel();
  };

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="pro-gate-title"
    >
      <div className="flex max-h-[90dvh] w-full max-w-lg flex-col overflow-hidden rounded-2xl border border-indigo-200 bg-white shadow-2xl">
        <div className="shrink-0 flex items-start justify-between gap-3 border-b border-slate-100 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-100 text-indigo-800">
              <Stethoscope className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <h2 id="pro-gate-title" className="text-base font-bold text-slate-900">
                Acceso al Módulo Profesional
              </h2>
              <p className="text-xs text-slate-600">
                Verificación de uso clínico habilitado · Drugs Concomitant Pascal
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleCancel}
            aria-label="Cerrar aviso de módulo profesional"
            className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto px-5 py-4">
          <div className="space-y-2.5 rounded-xl border border-amber-200 bg-amber-50/80 p-3.5 text-xs leading-relaxed text-amber-950">
            <div className="flex items-center gap-1.5 font-bold text-amber-900">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
              Advertencia importante antes de continuar
            </div>
            <p>
              Esta vista habilita herramientas técnicas de apoyo a la decisión clínica (fenoconversión
              CYP/PGx, sugerencias orientativas de toma, comparador de alternativas terapéuticas,
              edición de pautas horarias y envío de indicaciones a familiares/cuidadores).
            </p>
            <p className="font-medium">
              Si eres paciente o familiar/cuidador, utiliza las vistas{" "}
              <strong>Para mí</strong> o <strong>Cuidador/a</strong>, diseñadas con lenguaje claro y
              seguro para uso en casa.
            </p>
          </div>

          <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs leading-relaxed text-slate-800 hover:border-indigo-300">
            <input
              type="checkbox"
              checked={checked}
              onChange={(e) => setChecked(e.target.checked)}
              className="mt-0.5 h-5 w-5 shrink-0 rounded border-slate-300 text-indigo-700 focus:ring-indigo-600"
            />
            <span>
              <strong>Ratifico y declaro</strong> que soy médico/a, farmacéutico/a o profesional de
              la salud legalmente habilitado/a, y comprendo que Pascal es una herramienta de apoyo
              informativo que <strong>no sustituye mi juicio clínico ni emite prescripciones automáticas</strong>.
            </span>
          </label>
        </div>

        <div className="shrink-0 flex flex-col gap-2 border-t border-slate-100 bg-slate-50/80 px-5 py-3.5 sm:flex-row sm:items-center sm:justify-end">
          <button
            type="button"
            onClick={handleCancel}
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <User className="h-3.5 w-3.5" aria-hidden="true" />
            Soy paciente o cuidador/a (volver)
          </button>
          <button
            type="button"
            disabled={!checked}
            onClick={handleConfirm}
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-indigo-700 px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-indigo-800 disabled:cursor-not-allowed disabled:opacity-45"
          >
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            Confirmar y entrar al módulo Profesional
          </button>
        </div>
      </div>
    </div>
  );
}

export function ProfessionalPersistentBanner({
  onSwitchToPatient,
}: {
  onSwitchToPatient: () => void;
}) {
  return (
    <div className="no-print border-b border-indigo-200 bg-indigo-50/90 px-4 py-2 text-xs text-indigo-950">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Stethoscope className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
          <span>
            <strong>Módulo de uso exclusivo para profesionales de la salud habilitados</strong> ·
            Herramienta de apoyo informativo: toda sugerencia de toma o alternativa terapéutica
            requiere validación médica individual (0 % PHI).
          </span>
        </div>
        <button
          type="button"
          onClick={onSwitchToPatient}
          className="rounded-lg bg-white px-2.5 py-1 text-[11px] font-semibold text-indigo-900 ring-1 ring-indigo-300 hover:bg-indigo-100"
        >
          Cambiar a vista Paciente
        </button>
      </div>
    </div>
  );
}
