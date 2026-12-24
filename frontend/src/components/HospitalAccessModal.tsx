"use client";

import { FormEvent, useState } from "react";
import { AlertCircle, Building2, Eye, EyeOff, Loader2, Lock, Mail, ShieldCheck, X } from "lucide-react";
import { verifyHospitalAccessCode } from "@/lib/api";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import { saveHospitalAccessKeyInSession } from "@/lib/hospitalAccess";

interface HospitalAccessModalProps {
  open: boolean;
  onUnlocked: () => void;
  onCancel: () => void;
}

export function HospitalAccessModal({ open, onUnlocked, onCancel }: HospitalAccessModalProps) {
  const [code, setCode] = useState("");
  const [showCode, setShowCode] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!open) return null;

  const handleClose = () => {
    setCode("");
    setShowCode(false);
    setErrorMsg(null);
    onCancel();
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = code.trim();
    if (!trimmed || submitting) return;
    setSubmitting(true);
    setErrorMsg(null);
    try {
      const res = await verifyHospitalAccessCode(trimmed);
      if (res.unlocked) {
        saveHospitalAccessKeyInSession(trimmed);
        setCode("");
        setShowCode(false);
        setErrorMsg(null);
        onUnlocked();
      } else {
        setErrorMsg(res.detail_es || "Contraseña incorrecta.");
      }
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Contraseña incorrecta. Verifica la clave de acceso del módulo Hospitalario.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="hospital-lock-title"
    >
      <div className="w-full max-w-md overflow-hidden rounded-2xl border border-indigo-200 bg-white shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-100 text-indigo-800">
              <Lock className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <h2 id="hospital-lock-title" className="text-base font-bold text-slate-900">
                Módulo Hospitalario · Acceso bloqueado
              </h2>
              <p className="text-xs text-slate-600">
                Sala / UCI (≤40 fármacos · Seguridad 4-Ejes) · Piloto controlado
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleClose}
            aria-label="Cerrar ventana de acceso hospitalario"
            className="inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-xl text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4 px-5 py-4">
          <p className="text-xs leading-relaxed text-slate-700">
            Por el momento el entorno <strong>Hospitalario</strong> está restringido con contraseña durante su validación clínica interna. Ingresa la contraseña para trabajar en este módulo durante esta sesión.
          </p>

          <div className="space-y-1.5">
            <label htmlFor="hospital-access-password" className="block text-xs font-bold text-slate-800">
              Contraseña de acceso
            </label>
            <div className="relative">
              <input
                id="hospital-access-password"
                type={showCode ? "text" : "password"}
                autoFocus
                autoComplete="off"
                spellCheck={false}
                value={code}
                onChange={(e) => {
                  setCode(e.target.value);
                  if (errorMsg) setErrorMsg(null);
                }}
                placeholder="Ingresa la contraseña"
                className="min-h-[44px] w-full rounded-xl border border-slate-300 bg-white py-2 pl-3.5 pr-11 text-base font-semibold tracking-wider text-slate-900 placeholder:font-normal placeholder:tracking-normal placeholder:text-slate-400 focus:border-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-600/20 sm:text-sm"
              />
              <button
                type="button"
                onClick={() => setShowCode((s) => !s)}
                aria-label={showCode ? "Ocultar contraseña" : "Mostrar contraseña"}
                className="absolute right-2 top-1/2 inline-flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800"
              >
                {showCode ? (
                  <EyeOff className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <Eye className="h-4 w-4" aria-hidden="true" />
                )}
              </button>
            </div>
          </div>

          {errorMsg && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-xl border border-rose-300 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-950"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
              <span>{errorMsg}</span>
            </div>
          )}

          {!IS_NATIVE_SHELL && (
            <div className="space-y-2 rounded-xl border border-indigo-200 bg-indigo-50/70 p-3 text-[11px] leading-relaxed text-indigo-950">
              <p>
                <strong>🇪🇸 Entorno Hospitalario e Institucional:</strong> cubre hasta{" "}
                <strong>40 medicamentos</strong> con abordaje{" "}
                <strong>nutricional, hepático, metabólico y renal</strong>.{" "}
                <em>
                  Es posible adecuar protocolos institucionales, incluyendo Pascal Pro o basados en stock.
                </em>
              </p>
              <p className="border-t border-indigo-200/80 pt-1.5 text-indigo-900/95">
                <strong>🇬🇧 Hospital &amp; Institutional Environment:</strong> covers up to{" "}
                <strong>40 medications</strong> with a{" "}
                <strong>nutritional, hepatic, metabolic, and renal</strong> approach.{" "}
                <em>
                  Institutional protocols—including Pascal Pro or stock-based formularies—can be tailored to your center.
                </em>
              </p>
              <a
                href={`mailto:soporte@drugsconcomitant.com?subject=${encodeURIComponent(
                  "Solicitud Entorno Hospitalario / Protocolos Institucionales — Concomitant Pascal",
                )}&body=${encodeURIComponent(
                  "Hola equipo Pascal,\n\nSolicito información o piloto para el Entorno Hospitalario (≤40 fármacos · 4 ejes) / protocolos basados en stock.\n\n- Institución / Servicio:\n- País:\n- Rol:\n\nGracias.",
                )}`}
                className="inline-flex min-h-[36px] w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-900 px-3 py-1.5 text-xs font-bold text-white transition hover:bg-indigo-950"
              >
                <Mail className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                Escribir a soporte@drugsconcomitant.com
              </a>
            </div>
          )}

          <div className="flex items-center justify-between gap-2 pt-1">
            <span className="inline-flex items-center gap-1 text-[11px] text-slate-500">
              <ShieldCheck className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              Se bloquea al cerrar la pestaña · 0 % PHI
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleClose}
                className="min-h-[40px] rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Cancelar
              </button>
              <button
                type="submit"
                disabled={submitting || !code.trim()}
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-indigo-800 px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-indigo-900 disabled:cursor-not-allowed disabled:opacity-45"
              >
                {submitting ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Building2 className="h-4 w-4" aria-hidden="true" />
                )}
                {submitting ? "Verificando…" : "Desbloquear"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
