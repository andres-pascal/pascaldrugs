"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { IS_NATIVE_SHELL, LICENSE_ISSUER_URL } from "@/lib/brand";
import {
  Award,
  Building2,
  CheckCircle2,
  KeyRound,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import { requestProTrialLicense, verifyProLicense } from "@/lib/api";
import {
  clearStoredProLicense,
  compressLogoFileToDataUrl,
  EMPTY_PRO_BRANDING,
  FREE_ANON_OPTIMIZER_RUNS,
  loadProBranding,
  saveProBranding,
  saveStoredProLicense,
} from "@/lib/proLicense";
import type { ProClinicBranding, StoredProLicense } from "@/lib/types";

interface ProBrandingModalProps {
  open: boolean;
  initialTab?: "license" | "branding";
  proLicense: StoredProLicense | null;
  onLicenseChange: (next: StoredProLicense | null) => void;
  onBrandingChange: (next: ProClinicBranding) => void;
  onClose: () => void;
}

export function ProBrandingModal({
  open,
  initialTab = "license",
  proLicense,
  onLicenseChange,
  onBrandingChange,
  onClose,
}: ProBrandingModalProps) {
  const [tab, setTab] = useState<"license" | "branding">(initialTab);
  const [tokenInput, setTokenInput] = useState("");
  const [verifying, setVerifying] = useState(false);
  const [verifyMsg, setVerifyMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [trialEmail, setTrialEmail] = useState("");
  const [trialRole, setTrialRole] = useState("Médico / Químico Farmacéutico");
  const [requestingTrial, setRequestingTrial] = useState(false);

  const [branding, setBranding] = useState<ProClinicBranding>(() => loadProBranding());
  const [brandingSaved, setBrandingSaved] = useState(false);
  const [logoError, setLogoError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setTab(IS_NATIVE_SHELL ? "branding" : proLicense?.verified.valid ? initialTab : "license");
      setBranding(loadProBranding());
      setVerifyMsg(null);
      setBrandingSaved(false);
      setLogoError(null);
    }
  }, [open, initialTab, proLicense?.verified.valid]);

  if (!open) return null;

  const isPro = Boolean(proLicense?.verified?.valid);

  const handleActivate = async () => {
    const cleaned = tokenInput.trim();
    if (!cleaned || verifying) return;
    setVerifying(true);
    setVerifyMsg(null);
    try {
      const res = await verifyProLicense(cleaned);
      if (res.valid) {
        const stored: StoredProLicense = {
          token: cleaned,
          verified: res,
          verified_at_iso: new Date().toISOString(),
        };
        saveStoredProLicense(stored);
        onLicenseChange(stored);
        setTokenInput("");
        setVerifyMsg({ ok: true, text: res.detail_es });
      } else {
        setVerifyMsg({ ok: false, text: res.detail_es || "Llave inválida o expirada." });
      }
    } catch (err) {
      setVerifyMsg({
        ok: false,
        text: err instanceof Error ? err.message : "No se pudo verificar la llave en este momento.",
      });
    } finally {
      setVerifying(false);
    }
  };

  const handleDeactivate = () => {
    clearStoredProLicense();
    onLicenseChange(null);
    setVerifyMsg({ ok: true, text: "Licencia removida de este dispositivo." });
  };

  const handleRequestTrial = async () => {
    const email = trialEmail.trim();
    if (!email || requestingTrial) return;
    setRequestingTrial(true);
    setVerifyMsg(null);
    try {
      const issued = await requestProTrialLicense(email, trialRole);
      if (issued.token) {
        const verified = await verifyProLicense(issued.token);
        if (verified.valid) {
          const stored: StoredProLicense = {
            token: issued.token,
            verified,
            verified_at_iso: new Date().toISOString(),
          };
          saveStoredProLicense(stored);
          onLicenseChange(stored);
          setTrialEmail("");
          setVerifyMsg({
            ok: true,
            text: issued.detail_es || "Prueba Pro de 14 días activada automáticamente en este dispositivo.",
          });
          return;
        }
      }
      setVerifyMsg({ ok: true, text: issued.detail_es });
    } catch (err) {
      setVerifyMsg({
        ok: false,
        text:
          err instanceof Error
            ? err.message
            : "No se pudo emitir la prueba automática. Puedes solicitarla a soporte@drugsconcomitant.com.",
      });
    } finally {
      setRequestingTrial(false);
    }
  };

  const handleLogoUpload = async (file: File | undefined) => {
    if (!file) return;
    setLogoError(null);
    try {
      const dataUrl = await compressLogoFileToDataUrl(file);
      const next = { ...branding, logo_data_url: dataUrl };
      setBranding(next);
    } catch (err) {
      setLogoError(err instanceof Error ? err.message : "No se pudo cargar el logotipo.");
    }
  };

  const handleSaveBranding = () => {
    saveProBranding(branding);
    onBrandingChange(branding);
    setBrandingSaved(true);
    setTimeout(() => setBrandingSaved(false), 2600);
  };

  const handleClearBranding = () => {
    const empty = { ...EMPTY_PRO_BRANDING };
    setBranding(empty);
    saveProBranding(empty);
    onBrandingChange(empty);
  };

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-900/65 p-3 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="pro-branding-modal-title"
    >
      <div className="flex max-h-[92dvh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-indigo-200 bg-white shadow-2xl">
        {/* Header */}
        <div className="flex shrink-0 items-start justify-between gap-3 border-b border-slate-100 bg-gradient-to-r from-indigo-950 via-indigo-900 to-teal-900 px-5 py-4 text-white">
          <div className="flex items-center gap-3">
            <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/15 text-amber-300 ring-1 ring-white/20">
              <Award className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 id="pro-branding-modal-title" className="text-base font-bold">
                  {IS_NATIVE_SHELL ? "Membrete Clínico Local" : "Pascal Pro Clínico"}
                </h2>
                {IS_NATIVE_SHELL ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-400/20 px-2 py-0.5 text-[11px] font-bold text-emerald-200 ring-1 ring-emerald-300/40">
                    <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                    100 % Gratuita · v1.0
                  </span>
                ) : isPro ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-400/20 px-2 py-0.5 text-[11px] font-bold text-emerald-200 ring-1 ring-emerald-300/40">
                    <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                    Activo
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-400/20 px-2 py-0.5 text-[11px] font-bold text-amber-200 ring-1 ring-amber-300/40">
                    Plan Free
                  </span>
                )}
              </div>
              <p className="text-xs text-indigo-100/90">
                Membrete clínico 100 % local, Dossier PDF, perfiles HCE y protocolos · 0 % PHI
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar configuración Pascal Pro"
            className="inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-xl text-indigo-100 hover:bg-white/10 hover:text-white"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {/* Tabs */}
        <div className="flex shrink-0 border-b border-slate-200 bg-slate-50 px-5 pt-2">
          {!IS_NATIVE_SHELL && (
            <button
              type="button"
              onClick={() => setTab("license")}
              className={`inline-flex items-center gap-1.5 border-b-2 px-3 py-2 text-xs font-bold transition ${
                tab === "license"
                  ? "border-indigo-700 text-indigo-900"
                  : "border-transparent text-slate-600 hover:text-slate-900"
              }`}
            >
              <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
              Licencia Ed25519
            </button>
          )}
          <button
            type="button"
            onClick={() => setTab("branding")}
            className={`inline-flex items-center gap-1.5 border-b-2 px-3 py-2 text-xs font-bold transition ${
              tab === "branding"
                ? "border-indigo-700 text-indigo-900"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <Building2 className="h-3.5 w-3.5" aria-hidden="true" />
            Membrete y Logo Local
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-4 overflow-y-auto px-5 py-4">
          {tab === "license" ? (
            <div className="space-y-4">
              {isPro && proLicense ? (
                <div className="rounded-xl border border-emerald-300 bg-emerald-50/80 p-4 text-xs text-emerald-950">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 font-bold text-emerald-900">
                      <ShieldCheck className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                      Licencia verificada criptográficamente (Ed25519 · Zero-PHI)
                    </div>
                    <button
                      type="button"
                      onClick={handleDeactivate}
                      className="rounded-lg border border-rose-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-rose-800 hover:bg-rose-50"
                    >
                      Desactivar en este equipo
                    </button>
                  </div>
                  <div className="mt-2 grid gap-1.5 sm:grid-cols-2">
                    <div>
                      <span className="text-slate-600">Titular / Etiqueta:</span>{" "}
                      <strong>{proLicense.verified.holder_hint}</strong>
                    </div>
                    <div>
                      <span className="text-slate-600">Vence:</span>{" "}
                      <strong>{proLicense.verified.expires_at_iso}</strong> (
                      {proLicense.verified.days_remaining} días restantes)
                    </div>
                  </div>
                  <p className="mt-2 text-[11px] text-emerald-900">
                    Desbloqueado: <strong>Membrete + Logo en PDF/PNG/Correo</strong>,{" "}
                    <strong>Dossier Clínico / Pase de Visita</strong>,{" "}
                    <strong>Perfiles HCE (RAYEN / TrakCare / Selene / Diraya)</strong> y{" "}
                    <strong>Protocolos Clínicos locales ilimitados</strong>.
                  </p>
                </div>
              ) : (
                <div className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-4 text-xs leading-relaxed text-indigo-950">
                  <div className="flex items-center gap-1.5 font-bold text-indigo-900">
                    <Sparkles className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                    ¿Qué incluye Pascal Pro Clínico?
                  </div>
                  <ul className="mt-2 grid gap-1 sm:grid-cols-2">
                    <li>• Optimizador con Grafo MBE ilimitado (sin tope de {FREE_ANON_OPTIMIZER_RUNS}/mes)</li>
                    <li>• Petitorio local basado en stock hasta 1.500 fármacos (JSON 0 % PHI)</li>
                    <li>• Membrete propio + logo en PDFs, tarjeta PNG y correos</li>
                    <li>• Dossier Clínico PDF completo y plantillas RAYEN/TrakCare/Selene/Diraya</li>
                  </ul>
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-indigo-200/80 pt-2.5">
                    <span className="text-[11px] text-indigo-900">
                      <strong>Nota ética:</strong> toda la seguridad clínica (interacciones, alergias, PGx y pastillero) sigue siendo 100 % gratuita.
                    </span>
                    {!IS_NATIVE_SHELL && (
                      <Link
                        href="/profesionales"
                        onClick={onClose}
                        className="inline-flex items-center gap-1 rounded-lg bg-indigo-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-900"
                      >
                        Ver planes Fundador →
                      </Link>
                    )}
                  </div>
                </div>
              )}

              {!IS_NATIVE_SHELL ? (
                <div className="space-y-3">
                  {!isPro && (
                    <div className="space-y-2 rounded-xl border border-emerald-300 bg-emerald-50/75 p-3.5 text-xs text-emerald-950">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1.5 font-extrabold text-emerald-900">
                          <Sparkles className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                          Prueba Pro 14 días gratis (sin tarjeta · 0 % PHI)
                        </span>
                        <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-emerald-800 ring-1 ring-emerald-300">
                          Grafo ilimitado + HCE + Petitorio
                        </span>
                      </div>
                      {LICENSE_ISSUER_URL ? (
                        <div className="grid gap-2 sm:grid-cols-[1fr_auto]">
                          <div className="grid gap-2 sm:grid-cols-2">
                            <input
                              type="email"
                              value={trialEmail}
                              onChange={(e) => setTrialEmail(e.target.value)}
                              placeholder="tu.correo@clinica.cl"
                              aria-label="Correo profesional para Prueba Pro 14 días"
                              className="min-h-[40px] rounded-lg border border-emerald-300 bg-white px-3 py-1.5 text-xs text-slate-900 placeholder:text-slate-400 focus:border-emerald-700 focus:outline-none"
                            />
                            <input
                              type="text"
                              maxLength={48}
                              value={trialRole}
                              onChange={(e) => setTrialRole(e.target.value)}
                              placeholder="Especialidad o rol"
                              aria-label="Especialidad o rol clínico"
                              className="min-h-[40px] rounded-lg border border-emerald-300 bg-white px-3 py-1.5 text-xs text-slate-900 placeholder:text-slate-400 focus:border-emerald-700 focus:outline-none"
                            />
                          </div>
                          <button
                            type="button"
                            disabled={!trialEmail.trim() || requestingTrial}
                            onClick={() => void handleRequestTrial()}
                            className="inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-lg bg-emerald-800 px-3.5 py-1.5 text-xs font-extrabold text-white shadow-xs transition hover:bg-emerald-900 disabled:opacity-45"
                          >
                            {requestingTrial ? "Activando…" : "Activar 14 días gratis"}
                          </button>
                        </div>
                      ) : (
                        <a
                          href={`mailto:soporte@drugsconcomitant.com?subject=${encodeURIComponent(
                            "Solicitud Prueba Pro 14 días gratis (sin tarjeta) — Concomitant Pascal",
                          )}&body=${encodeURIComponent(
                            "Hola equipo Pascal,\n\nSolicito mi llave de Prueba Pro gratuita por 14 días (sin tarjeta).\n\n- Especialidad / Rol:\n- Institución / País:\n\nGracias.",
                          )}`}
                          className="inline-flex min-h-[38px] w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-800 px-3.5 py-1.5 text-xs font-extrabold text-white transition hover:bg-emerald-900"
                        >
                          <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                          Solicitar llave Prueba Pro 14 días gratis (sin tarjeta)
                        </a>
                      )}
                      <p className="text-[10.5px] leading-snug text-emerald-900/90">
                        Solo verificamos unicidad mediante hash criptográfico sin almacenar datos de pacientes. Al vencer, sigues con 100 % de alertas y {FREE_ANON_OPTIMIZER_RUNS} resoluciones complejas/mes gratis.
                      </p>
                    </div>
                  )}
                  <label
                    htmlFor="pascal-pro-key-input"
                    className="block text-xs font-bold text-slate-800"
                  >
                    Pegar llave de licencia <span className="font-mono-code text-indigo-800">PASCAL-PRO...</span>
                  </label>
                  <textarea
                    id="pascal-pro-key-input"
                    rows={3}
                    value={tokenInput}
                    onChange={(e) => setTokenInput(e.target.value)}
                    placeholder="PASCAL-PRO.eyJleHAi..."
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 font-mono-code text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-600 focus:bg-white focus:outline-none"
                  />
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1 text-[11px] text-slate-600">
                      <Lock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                      Sin crear cuenta · Verificación criptográfica Ed25519 · 0 % PHI
                    </span>
                    <button
                      type="button"
                      disabled={!tokenInput.trim() || verifying}
                      onClick={() => void handleActivate()}
                      className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-indigo-700 px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-indigo-800 disabled:opacity-45"
                    >
                      <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
                      {verifying ? "Verificando firma..." : "Activar licencia en este dispositivo"}
                    </button>
                  </div>
                  {verifyMsg && (
                    <p
                      role="status"
                      className={`rounded-lg px-3 py-2 text-xs font-semibold ${
                        verifyMsg.ok
                          ? "bg-emerald-50 text-emerald-900 ring-1 ring-emerald-300"
                          : "bg-rose-50 text-rose-900 ring-1 ring-rose-300"
                      }`}
                    >
                      {verifyMsg.text}
                    </p>
                  )}
                  <p className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] text-slate-700">
                    <strong>Instituciones / Hospitales (≤40 fármacos · 4 ejes · protocolos basados en stock):</strong>{" "}
                    escríbenos a{" "}
                    <a
                      href="mailto:soporte@drugsconcomitant.com"
                      className="font-bold text-indigo-800 underline"
                    >
                      soporte@drugsconcomitant.com
                    </a>{" "}
                    (ES / EN).
                  </p>
                </div>
              ) : (
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5 text-xs leading-relaxed text-emerald-950">
                  En la aplicación móvil v1.0, todas las herramientas clínicas, alertas de seguridad, optimizador y
                  pastillero local son <strong>100 % gratuitos</strong>, sin cuentas, sin anuncios y sin compras ni
                  suscripciones dentro de la aplicación (0 % PHI).
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-4">
              {!isPro && !IS_NATIVE_SHELL && (
                <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
                  Puedes previsualizar y guardar tu membrete localmente aquí. Al activar una licencia{" "}
                  <strong>Pascal Pro Clínico</strong>, se inyectará automáticamente en todos los PDFs,
                  Dossier Clínico, tarjetas PNG y correos a cuidadores.
                </div>
              )}

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    Nombre profesional
                  </label>
                  <input
                    type="text"
                    maxLength={80}
                    value={branding.clinician_name}
                    onChange={(e) => setBranding({ ...branding, clinician_name: e.target.value })}
                    placeholder="Ej: Dra. Camila Rojas M."
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    Especialidad o cargo
                  </label>
                  <input
                    type="text"
                    maxLength={80}
                    value={branding.specialty_or_role}
                    onChange={(e) => setBranding({ ...branding, specialty_or_role: e.target.value })}
                    placeholder="Ej: Medicina Interna · Geriatría / Químico Farmacéutico"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    N° Colegiado / Registro SIS / Cédula
                  </label>
                  <input
                    type="text"
                    maxLength={50}
                    value={branding.registration_number}
                    onChange={(e) => setBranding({ ...branding, registration_number: e.target.value })}
                    placeholder="Ej: Reg. SIS 142890 / Col. 28-44102"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    Clínica, consulta o farmacia
                  </label>
                  <input
                    type="text"
                    maxLength={90}
                    value={branding.clinic_or_pharmacy}
                    onChange={(e) => setBranding({ ...branding, clinic_or_pharmacy: e.target.value })}
                    placeholder="Ej: Centro Médico Salud Integral / Farmacia Comunitaria"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    Teléfono, correo o web (opcional)
                  </label>
                  <input
                    type="text"
                    maxLength={90}
                    value={branding.contact_line}
                    onChange={(e) => setBranding({ ...branding, contact_line: e.target.value })}
                    placeholder="Ej: +56 9 5555 0100 · consulta@ejemplo.cl"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    Logotipo local (PNG/JPG · nunca se sube al servidor)
                  </label>
                  <div className="flex items-center gap-2">
                    <label className="inline-flex min-h-[38px] cursor-pointer items-center gap-1.5 rounded-lg border border-indigo-300 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-900 hover:bg-indigo-100">
                      <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                      {branding.logo_data_url ? "Cambiar logo" : "Subir logo"}
                      <input
                        type="file"
                        accept="image/png,image/jpeg,image/webp"
                        className="sr-only"
                        onChange={(e) => void handleLogoUpload(e.target.files?.[0])}
                      />
                    </label>
                    {branding.logo_data_url && (
                      <button
                        type="button"
                        onClick={() => setBranding({ ...branding, logo_data_url: null })}
                        className="rounded-lg border border-rose-200 px-2 py-1.5 text-xs text-rose-700 hover:bg-rose-50"
                      >
                        Quitar
                      </button>
                    )}
                  </div>
                  {logoError && <p className="mt-1 text-[11px] text-rose-700">{logoError}</p>}
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-bold text-slate-700">
                  Nota o firma fija al pie del PDF y correo (opcional)
                </label>
                <input
                  type="text"
                  maxLength={180}
                  value={branding.footer_signature}
                  onChange={(e) => setBranding({ ...branding, footer_signature: e.target.value })}
                  placeholder="Ej: Ante señales de alarma acudir a urgencias · Control presencial en 30 días."
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                />
              </div>

              {/* Live Letterhead Preview */}
              <div className="rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-3">
                <div className="mb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-500">
                  Vista previa del membrete en PDF y Dossier
                </div>
                <div className="flex items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white p-3">
                  <div className="flex items-center gap-3">
                    {branding.logo_data_url && (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img
                        src={branding.logo_data_url}
                        alt="Logo clínica"
                        className="h-11 w-11 rounded-md object-contain ring-1 ring-slate-200"
                      />
                    )}
                    <div>
                      <div className="text-xs font-extrabold text-slate-950">
                        {branding.clinic_or_pharmacy.trim() || "Nombre de tu consulta, clínica o farmacia"}
                      </div>
                      <div className="text-[11px] font-semibold text-teal-900">
                        {branding.clinician_name.trim() || "Dr./Dra. Nombre Profesional"}
                        {branding.specialty_or_role.trim() ? ` · ${branding.specialty_or_role.trim()}` : ""}
                        {branding.registration_number.trim() ? ` · ${branding.registration_number.trim()}` : ""}
                      </div>
                      {branding.contact_line.trim() && (
                        <div className="text-[10px] text-slate-600">{branding.contact_line.trim()}</div>
                      )}
                    </div>
                  </div>
                  <span className="rounded bg-indigo-100 px-2 py-0.5 text-[10px] font-bold text-indigo-900">
                    Pascal Pro
                  </span>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                <button
                  type="button"
                  onClick={handleClearBranding}
                  className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-rose-50 hover:text-rose-800"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Limpiar membrete
                </button>
                <div className="flex items-center gap-2">
                  {brandingSaved && (
                    <span className="text-xs font-bold text-emerald-800">
                      ¡Membrete guardado localmente!
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={handleSaveBranding}
                    className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-teal-900"
                  >
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    Guardar membrete (solo en este equipo)
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
