"use client";

import { useState } from "react";
import { AlertTriangle, GraduationCap, ShieldCheck, Stethoscope, User, X } from "lucide-react";

const STORAGE_KEY = "pascal_pro_attested_v1";
const ROLE_STORAGE_KEY = "pascal_pro_role_v1";

export type ProfessionalAttestedRole = "clinician" | "student_resident";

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

export function getProfessionalAttestedRole(): ProfessionalAttestedRole {
  if (typeof window === "undefined") return "clinician";
  try {
    const raw =
      window.localStorage.getItem(ROLE_STORAGE_KEY) ||
      window.sessionStorage.getItem(ROLE_STORAGE_KEY);
    return raw === "student_resident" ? "student_resident" : "clinician";
  } catch {
    return "clinician";
  }
}

export function markProfessionalAttestedInSession(
  role: ProfessionalAttestedRole = "clinician",
): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(STORAGE_KEY, "yes");
    window.sessionStorage.setItem(STORAGE_KEY, "yes");
    window.localStorage.setItem(ROLE_STORAGE_KEY, role);
    window.sessionStorage.setItem(ROLE_STORAGE_KEY, role);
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
  const [role, setRole] = useState<ProfessionalAttestedRole>("clinician");
  const [checked, setChecked] = useState(false);

  if (!open) return null;

  const handleConfirm = () => {
    if (!checked) return;
    markProfessionalAttestedInSession(role);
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
                Acceso al Módulo Profesional y Formación
              </h2>
              <p className="text-xs text-slate-600">
                Verificación de perfil clínico o académico · Concomitant Pascal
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
          <div className="space-y-2">
            <div className="text-xs font-bold text-slate-800">
              Selecciona tu perfil de uso:
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              <button
                type="button"
                aria-pressed={role === "clinician"}
                onClick={() => setRole("clinician")}
                className={`flex items-start gap-2.5 rounded-xl border p-3 text-left text-xs transition ${
                  role === "clinician"
                    ? "border-indigo-500 bg-indigo-50 text-indigo-950 ring-1 ring-indigo-400"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <Stethoscope className="mt-0.5 h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
                <span>
                  <strong className="block">Profesional habilitado/a</strong>
                  <span className="text-[11px] text-slate-600">
                    Médico/a, químico farmacéutico/a, enfermero/a o prescriptor/a.
                  </span>
                </span>
              </button>
              <button
                type="button"
                aria-pressed={role === "student_resident"}
                onClick={() => setRole("student_resident")}
                className={`flex items-start gap-2.5 rounded-xl border p-3 text-left text-xs transition ${
                  role === "student_resident"
                    ? "border-indigo-500 bg-indigo-50 text-indigo-950 ring-1 ring-indigo-400"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <GraduationCap className="mt-0.5 h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
                <span>
                  <strong className="block">Estudiante / Interno / Residente</strong>
                  <span className="text-[11px] text-slate-600">
                    Uso académico, estudio de casos y práctica clínica supervisada.
                  </span>
                </span>
              </button>
            </div>
          </div>

          <div className="space-y-2 rounded-xl border border-amber-200 bg-amber-50/80 p-3.5 text-xs leading-relaxed text-amber-950">
            <div className="flex items-center gap-1.5 font-bold text-amber-900">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
              Advertencia importante antes de continuar
            </div>
            <p>
              Esta vista habilita herramientas técnicas de referencia farmacológica (fenoconversión
              CYP/PGx, notas HCE/SBAR, comparador de alternativas, rangos posológicos orientativos de
              ficha técnica con alertas deterministas de topes/unidades, edición de pautas horarias y
              envío de indicaciones a cuidadores). No constituye un dispositivo médico (No-SaMD).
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
            {role === "student_resident" ? (
              <span>
                <strong>Declaro</strong> que soy estudiante de ciencias de la salud, interno/a o
                residente en formación, y utilizaré este módulo exclusivamente con fines educativos
                o bajo supervisión clínica directa (<strong>sin indicar cambios terapéuticos autónomos</strong>).
              </span>
            ) : (
              <span>
                <strong>Ratifico y declaro</strong> que soy médico/a, farmacéutico/a o profesional de
                la salud legalmente habilitado/a, y comprendo que Pascal es una herramienta de referencia
                informativa que <strong>no sustituye mi juicio clínico ni emite prescripciones automáticas</strong>.
              </span>
            )}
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
            {role === "student_resident"
              ? "Entrar en modo Formación / Residente"
              : "Confirmar y entrar al módulo Profesional"}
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
  const role = getProfessionalAttestedRole();
  const isTrainee = role === "student_resident";
  return (
    <div className="no-print border-b border-indigo-200 bg-indigo-50/90 px-4 py-2 text-xs text-indigo-950">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          {isTrainee ? (
            <GraduationCap className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
          ) : (
            <Stethoscope className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
          )}
          <span>
            <strong>
              {isTrainee
                ? "Módulo Profesional · Perfil Estudiante / Residente (uso académico y práctica supervisada)"
                : "Módulo para profesionales de la salud habilitados"}
            </strong>{" "}
            · Herramienta de referencia No-SaMD: toda conducta requiere validación médica individual (0 % PHI).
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
