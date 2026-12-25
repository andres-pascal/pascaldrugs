"use client";

import { FormEvent, useState } from "react";
import {
  Activity,
  AlertCircle,
  AlertOctagon,
  ArrowLeft,
  Building2,
  Eye,
  EyeOff,
  FlaskConical,
  Loader2,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { verifyHospitalAccessCode, verifyProLicense } from "@/lib/api";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import { saveHospitalAccessKeyInSession } from "@/lib/hospitalAccess";
import { saveStoredProLicense } from "@/lib/proLicense";

interface HospitalAccessModalProps {
  open: boolean;
  onUnlocked: () => void;
  onCancel: () => void;
}

interface HospitalSandboxCase {
  id: "uci_sepsis" | "sala_cirrosis";
  badge: string;
  title: string;
  subtitle: string;
  drugsCount: number;
  drugsList: string[];
  axes: Array<{ axis: string; status: string; tone: "rose" | "amber" | "sky"; summary: string }>;
  highlights: Array<{ severity: "CRÍTICO" | "MAYOR"; pair: string; finding: string; adjustment: string }>;
}

const HOSPITAL_SANDBOX_CASES: HospitalSandboxCase[] = [
  {
    id: "uci_sepsis",
    badge: "Sandbox UCI · 4 Ejes",
    title: "Shock Séptico + LRA (TFG 22) + SNG",
    subtitle: "Adulto 71a · UCI · Noradrenalina BIC + Vancomicina + Piperacilina/Tazobactam · 12 fármacos",
    drugsCount: 12,
    drugsList: [
      "Noradrenalina BIC",
      "Vancomicina IV",
      "Piperacilina/Tazobactam IV",
      "Furosemida IV",
      "Enoxaparina SC",
      "Amiodarona IV",
      "Haloperidol IV",
      "Omeprazol IV",
      "Propofol BIC",
      "Fentanilo BIC",
      "Levotiroxina SNG",
      "Nutrición Enteral Continua",
    ],
    axes: [
      {
        axis: "Eje Renal (LRA · TFG 22)",
        status: "Crítico",
        tone: "rose",
        summary: "Nefrotoxicidad sinérgica Vancomicina + Piperacilina/Tazobactam y acumulación de Enoxaparina.",
      },
      {
        axis: "Eje Metabólico / QTc",
        status: "Crítico",
        tone: "rose",
        summary: "Carga QTc aditiva (Amiodarona + Haloperidol) con riesgo de Torsades bajo hipomagnesemia.",
      },
      {
        axis: "Eje Nutricional (SNG)",
        status: "Alerta",
        tone: "amber",
        summary: "Levotiroxina por SNG secuestrada por nutrición enteral continua (requiere pausa ±1 h o vía IV).",
      },
      {
        axis: "Eje Hepático / Sedación",
        status: "Vigilar",
        tone: "sky",
        summary: "Infusión prolongada de Propofol: vigilar triglicéridos, lactato y pH (PRIS) cada 24 h.",
      },
    ],
    highlights: [
      {
        severity: "CRÍTICO",
        pair: "Vancomicina + Piperacilina/Tazobactam",
        finding: "Riesgo ~3× mayor de lesión renal aguda (LRA) comparada con cefepima o meropenem.",
        adjustment: "Evaluar cambio de espectro a Cefepima o Meropenem ajustado a TFG + niveles valle/AUC de Vancomicina.",
      },
      {
        severity: "CRÍTICO",
        pair: "Amiodarona + Haloperidol IV",
        finding: "Prolongación aditiva severa del intervalo QTc (riesgo de arritmia ventricular).",
        adjustment: "Evitar Haloperidol IV; valorar dexmedetomidina o ajuste de analgesia-sedación + monitor ECG/K+/Mg2+.",
      },
      {
        severity: "MAYOR",
        pair: "Enoxaparina en TFG <30 mL/min",
        finding: "Depuración renal reducida con acumulación de factor anti-Xa y riesgo de sangrado mayor.",
        adjustment: "Reducir a pauta renal (o cambiar a Heparina No Fraccionada en UCI inestable).",
      },
    ],
  },
  {
    id: "sala_cirrosis",
    badge: "Sandbox Sala · 4 Ejes",
    title: "Cirrosis Child-C + Hipokalemia + FA",
    subtitle: "Adulto 64a · Sala Medicina Interna · Ascitis + Encefalopatía + Anticoagulación · 10 fármacos",
    drugsCount: 10,
    drugsList: [
      "Espironolactona 100 mg",
      "Furosemida 40 mg",
      "Propranolol 40 mg",
      "Lactulosa",
      "Rifaximina 550 mg",
      "Rivaroxabán 20 mg",
      "Naproxeno 500 mg",
      "Lorazepam 1 mg",
      "Omeprazol 40 mg",
      "Claritromicina 500 mg",
    ],
    axes: [
      {
        axis: "Eje Hepático (Child-Pugh C)",
        status: "Crítico",
        tone: "rose",
        summary: "Rivaroxabán contraindicado en Child-C; Lorazepam precipita encefalopatía hepática.",
      },
      {
        axis: "Eje Renal / Hemodinámico",
        status: "Crítico",
        tone: "rose",
        summary: "Naproxeno (AINE) en cirrosis con ascitis precipita síndrome hepatorrenal y sangrado variceal.",
      },
      {
        axis: "Eje Metabólico / K+",
        status: "Alerta",
        tone: "amber",
        summary: "Hipokalemia + Claritromicina eleva riesgo de QTc y encefalopatía (amoniogénesis renal).",
      },
      {
        axis: "Eje Nutricional / Gastro",
        status: "Vigilar",
        tone: "sky",
        summary: "IBP sin indicación estricta en cirrosis aumenta riesgo de PBE (peritonitis bacteriana espontánea).",
      },
    ],
    highlights: [
      {
        severity: "CRÍTICO",
        pair: "Rivaroxabán + Claritromicina en Child-C",
        finding: "Doble riesgo: inhibición CYP3A4/P-gp + contraindicación formal de Rivaroxabán en Child-Pugh C.",
        adjustment: "Suspender Rivaroxabán/Claritromicina; evaluar HBPM o antagonista K con hematología + antibiótico alternativo.",
      },
      {
        severity: "CRÍTICO",
        pair: "Naproxeno en Cirrosis con Ascitis",
        finding: "Inhibición de prostaglandinas renales: desencadena LRA, retención hidrosalina y hemorragia digestiva.",
        adjustment: "Suspender AINE; usar paracetamol ≤2 g/día como analgesia de rescate vigilada.",
      },
      {
        severity: "MAYOR",
        pair: "Lorazepam + Encefalopatía Hepática",
        finding: "Potenciación GABAérgica en falla hepática precipita deterioro neurológico y caídas.",
        adjustment: "Retirar benzodiacepina y corregir desencadenante electrolítico (K+ ≥ 4,0 mEq/L).",
      },
    ],
  },
];

export function HospitalAccessModal({ open, onUnlocked, onCancel }: HospitalAccessModalProps) {
  const [code, setCode] = useState("");
  const [showCode, setShowCode] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [activeSandboxId, setActiveSandboxId] = useState<HospitalSandboxCase["id"] | null>(null);

  if (!open || IS_NATIVE_SHELL) return null;

  const activeSandbox = activeSandboxId
    ? HOSPITAL_SANDBOX_CASES.find((c) => c.id === activeSandboxId) || null
    : null;

  const handleClose = () => {
    setCode("");
    setShowCode(false);
    setErrorMsg(null);
    setActiveSandboxId(null);
    onCancel();
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = code.trim();
    if (!trimmed || submitting) return;
    setSubmitting(true);
    setErrorMsg(null);
    try {
      // Support institutional Ed25519 keys (`PASCAL-PRO...` with hospital_enabled=true) directly!
      if (trimmed.toUpperCase().startsWith("PASCAL-PRO")) {
        const licRes = await verifyProLicense(trimmed);
        if (licRes.valid && licRes.hospital_enabled) {
          saveStoredProLicense({
            token: trimmed,
            verified: licRes,
            verified_at_iso: new Date().toISOString(),
          });
          setCode("");
          setShowCode(false);
          setErrorMsg(null);
          setActiveSandboxId(null);
          onUnlocked();
          return;
        }
        if (licRes.valid && !licRes.hospital_enabled) {
          setErrorMsg(
            "Tu llave Pascal Pro es válida para uso clínico ambulatorio, pero no incluye alcance Hospitalario (Sala/UCI ≤40 fármacos).",
          );
          return;
        }
        setErrorMsg(licRes.detail_es || "Llave institucional inválida o expirada.");
        return;
      }

      const res = await verifyHospitalAccessCode(trimmed);
      if (res.unlocked) {
        saveHospitalAccessKeyInSession(trimmed);
        setCode("");
        setShowCode(false);
        setErrorMsg(null);
        setActiveSandboxId(null);
        onUnlocked();
      } else {
        setErrorMsg(res.detail_es || "Clave de acceso incorrecta.");
      }
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Clave incorrecta. Verifica tu llave institucional o contraseña de piloto hospitalario.",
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
      <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-indigo-200 bg-white shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-100 text-indigo-800">
              {activeSandbox ? (
                <Activity className="h-5 w-5" aria-hidden="true" />
              ) : (
                <Lock className="h-5 w-5" aria-hidden="true" />
              )}
            </span>
            <div>
              <h2 id="hospital-lock-title" className="text-base font-bold text-slate-900">
                {activeSandbox ? activeSandbox.title : "Módulo Hospitalario · Acceso institucional"}
              </h2>
              <p className="text-xs text-slate-600">
                {activeSandbox
                  ? activeSandbox.subtitle
                  : "Sala / UCI / Urgencias (≤40 fármacos · Seguridad 4-Ejes + Stock institucional)"}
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

        {activeSandbox ? (
          <div className="space-y-4 px-5 py-4">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-[11px] font-semibold text-amber-950">
              <span className="inline-flex items-center gap-1.5">
                <Sparkles className="h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
                Vista previa Sandbox interactiva (solo lectura · 0 % PHI · ejemplo real del motor 4-Ejes)
              </span>
              <button
                type="button"
                onClick={() => setActiveSandboxId(null)}
                className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-indigo-900 ring-1 ring-amber-300 hover:bg-amber-100"
              >
                <ArrowLeft className="h-3 w-3" aria-hidden="true" />
                Volver al acceso
              </button>
            </div>

            <div className="space-y-1.5">
              <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                Kardex simulado ({activeSandbox.drugsCount} fármacos activos)
              </div>
              <div className="flex flex-wrap gap-1.5">
                {activeSandbox.drugsList.map((med) => (
                  <span
                    key={med}
                    className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-800 ring-1 ring-slate-200"
                  >
                    {med}
                  </span>
                ))}
              </div>
            </div>

            <div className="grid gap-2 sm:grid-cols-2">
              {activeSandbox.axes.map((ax) => (
                <div
                  key={ax.axis}
                  className={`rounded-xl border p-2.5 text-xs ${
                    ax.tone === "rose"
                      ? "border-rose-200 bg-rose-50/70 text-rose-950"
                      : ax.tone === "amber"
                        ? "border-amber-200 bg-amber-50/70 text-amber-950"
                        : "border-sky-200 bg-sky-50/70 text-sky-950"
                  }`}
                >
                  <div className="flex items-center justify-between gap-1 font-extrabold">
                    <span>{ax.axis}</span>
                    <span className="rounded-full bg-white/80 px-1.5 py-0.5 text-[10px]">
                      {ax.status}
                    </span>
                  </div>
                  <p className="mt-1 text-[11px] leading-snug opacity-95">{ax.summary}</p>
                </div>
              ))}
            </div>

            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-rose-900">
                <AlertOctagon className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
                Conflictos priorizados + conducta 4-Ejes sugerida
              </div>
              {activeSandbox.highlights.map((h) => (
                <div
                  key={h.pair}
                  className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-xs"
                >
                  <div className="flex flex-wrap items-center gap-1.5 font-extrabold text-slate-900">
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-extrabold text-white ${
                        h.severity === "CRÍTICO" ? "bg-rose-700" : "bg-amber-700"
                      }`}
                    >
                      {h.severity}
                    </span>
                    <span>{h.pair}</span>
                  </div>
                  <p className="mt-1 text-[11px] text-slate-700">{h.finding}</p>
                  <p className="mt-1 rounded-lg bg-emerald-50 px-2.5 py-1.5 text-[11px] font-semibold text-emerald-950 ring-1 ring-emerald-200">
                    → {h.adjustment}
                  </p>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
              <div className="flex items-center gap-1.5">
                {HOSPITAL_SANDBOX_CASES.filter((c) => c.id !== activeSandbox.id).map((other) => (
                  <button
                    key={other.id}
                    type="button"
                    onClick={() => setActiveSandboxId(other.id)}
                    className="rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-950 hover:bg-indigo-100"
                  >
                    Ver {other.badge} →
                  </button>
                ))}
              </div>
              <button
                type="button"
                onClick={() => setActiveSandboxId(null)}
                className="rounded-xl bg-indigo-800 px-3.5 py-2 text-xs font-bold text-white hover:bg-indigo-900"
              >
                Ingresar clave institucional
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4 px-5 py-4">
            <p className="text-xs leading-relaxed text-slate-700">
              El entorno <strong>Hospitalario</strong> está habilitado mediante{" "}
              <strong>llave institucional (`PASCAL-PRO-...`)</strong> o contraseña de piloto controlado.
              También puedes explorar <strong>2 casos interactivos 4-Ejes</strong> antes de solicitar acceso.
            </p>

            {/* 2 one-click Interactive Hospitalario Sandbox Demos (0% PHI · read-only preview) */}
            <div className="space-y-2 rounded-xl border border-teal-200 bg-teal-50/55 p-3">
              <div className="flex items-center gap-1.5 text-[11px] font-extrabold text-teal-950">
                <FlaskConical className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Probar Sandbox Hospitalario 4-Ejes (sin clave · 2 casos reales):
              </div>
              <div className="grid gap-2 sm:grid-cols-2">
                {HOSPITAL_SANDBOX_CASES.map((sc) => (
                  <button
                    key={sc.id}
                    type="button"
                    onClick={() => setActiveSandboxId(sc.id)}
                    className="flex flex-col items-start rounded-xl border border-teal-300 bg-white p-2.5 text-left transition hover:border-indigo-400 hover:bg-indigo-50/40"
                  >
                    <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-extrabold text-teal-950">
                      {sc.badge}
                    </span>
                    <span className="mt-1 text-xs font-extrabold text-slate-900">{sc.title}</span>
                    <span className="mt-0.5 text-[10.5px] font-medium text-slate-600">
                      {sc.drugsCount} fármacos · Ver evaluación 4-Ejes →
                    </span>
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="hospital-access-password" className="block text-xs font-bold text-slate-800">
                Llave institucional (`PASCAL-PRO-...`) o contraseña de piloto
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
                  placeholder="Pega PASCAL-PRO-... o contraseña piloto"
                  className="min-h-[44px] w-full rounded-xl border border-slate-300 bg-white py-2 pl-3.5 pr-11 text-base font-semibold tracking-wider text-slate-900 placeholder:font-normal placeholder:tracking-normal placeholder:text-slate-400 focus:border-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-600/20 sm:text-sm"
                />
                <button
                  type="button"
                  onClick={() => setShowCode((s) => !s)}
                  aria-label={showCode ? "Ocultar clave" : "Mostrar clave"}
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
                Validación criptográfica Ed25519 · 0 % PHI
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
        )}
      </div>
    </div>
  );
}
