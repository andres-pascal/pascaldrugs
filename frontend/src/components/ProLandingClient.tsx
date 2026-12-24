"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  Award,
  Building2,
  Check,
  CheckCircle2,
  ClipboardCopy,
  FileText,
  GraduationCap,
  KeyRound,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import { verifyProLicense } from "@/lib/api";
import { APP_VERSION, CATALOG_METRICS } from "@/lib/brand";
import { useLocale } from "@/lib/i18n/LocaleContext";
import {
  clearStoredProLicense,
  loadStoredProLicense,
  saveStoredProLicense,
} from "@/lib/proLicense";
import type { StoredProLicense } from "@/lib/types";

export function ProLandingClient() {
  const { t } = useLocale();
  const [region, setRegion] = useState<"latam" | "spain">("latam");
  const [storedLicense, setStoredLicense] = useState<StoredProLicense | null>(null);
  const [tokenInput, setTokenInput] = useState("");
  const [verifying, setVerifying] = useState(false);
  const [feedback, setFeedback] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    setStoredLicense(loadStoredProLicense());
  }, []);

  const isPro = Boolean(storedLicense?.verified?.valid);

  const handleActivate = async () => {
    const cleaned = tokenInput.trim();
    if (!cleaned || verifying) return;
    setVerifying(true);
    setFeedback(null);
    try {
      const res = await verifyProLicense(cleaned);
      if (res.valid) {
        const next: StoredProLicense = {
          token: cleaned,
          verified: res,
          verified_at_iso: new Date().toISOString(),
        };
        saveStoredProLicense(next);
        setStoredLicense(next);
        setTokenInput("");
        setFeedback({ ok: true, text: res.detail_es });
      } else {
        setFeedback({ ok: false, text: res.detail_es || "Llave inválida o expirada." });
      }
    } catch (err) {
      setFeedback({
        ok: false,
        text: err instanceof Error ? err.message : "No se pudo verificar la licencia.",
      });
    } finally {
      setVerifying(false);
    }
  };

  const handleDeactivate = () => {
    clearStoredProLicense();
    setStoredLicense(null);
    setFeedback({ ok: true, text: "Licencia removida de este dispositivo." });
  };

  const pricing =
    region === "latam"
      ? {
          currency: "USD",
          monthly: "$12",
          annual: "$99",
          founder: "$79",
          student: "$39",
          pharmacy: "$39",
          founderMailSubject: "Solicitud cupo Fundador Pascal Pro Clínico (LATAM · USD $79/año)",
        }
      : {
          currency: "EUR",
          monthly: "19 €",
          annual: "149 €",
          founder: "119 €",
          student: "59 €",
          pharmacy: "59 €",
          founderMailSubject: "Solicitud cupo Fundador Pascal Pro Clínico (España/UE · 119 €/año)",
        };

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 sm:py-10">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-2">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-teal-800 shadow-xs transition hover:border-teal-300 hover:bg-teal-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Volver al analizador Pascal
        </Link>
        {isPro && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-950 ring-1 ring-emerald-300">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
            Pascal Pro activo en este dispositivo
          </span>
        )}
      </div>

      {/* Hero */}
      <section className="rounded-3xl border border-indigo-200/80 bg-gradient-to-br from-indigo-950 via-slate-900 to-teal-950 p-6 text-white shadow-lg sm:p-10">
        <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-bold text-amber-200 ring-1 ring-white/20">
          <Award className="h-3.5 w-3.5" aria-hidden="true" />
          Pascal Pro Clínico · Cohorte Fundadora (50 cupos) · 0 % PHI
        </div>
        <h1 className="mt-4 max-w-3xl text-2xl font-extrabold tracking-tight sm:text-4xl">
          Conciliación farmacológica en 30 segundos, con tu propio membrete clínico y cero datos de pacientes en la nube.
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-indigo-100/95 sm:text-base">
          La seguridad clínica base en Pascal es y seguirá siendo <strong>100 % gratuita</strong>.{" "}
          <strong>Pascal Pro Clínico</strong> agrega productividad diaria para médicos, residentes y
          químicos farmacéuticos: membrete y logo propios en todos los PDFs/PNG/correos,{" "}
          <strong>Dossier Clínico de Pase de Visita sin recortes</strong>, plantillas listas para{" "}
          <strong>RAYEN / TrakCare / Selene / Diraya</strong> y protocolos clínicos reutilizables.
        </p>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <a
            href="#activar-licencia"
            className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-amber-400 px-5 py-2.5 text-sm font-extrabold text-slate-950 shadow-sm transition hover:bg-amber-300"
          >
            <KeyRound className="h-4 w-4" aria-hidden="true" />
            {isPro ? "Gestionar mi licencia Pro" : "Ya tengo llave · Activar ahora"}
          </a>
          <a
            href="#planes"
            className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-white/10 px-5 py-2.5 text-sm font-bold text-white ring-1 ring-white/25 transition hover:bg-white/20"
          >
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            Ver precios Fundador
          </a>
        </div>
      </section>

      {/* 4 Core Pro Value Pillars */}
      <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          {
            Icon: Building2,
            title: "Membrete + Logo Local",
            desc: "Tu nombre, especialidad, N° de registro/colegiado, clínica y logotipo se inyectan en PDFs, tarjetas PNG y correos — guardados 100 % en tu navegador.",
          },
          {
            Icon: FileText,
            title: "Dossier Clínico PDF",
            desc: "Informe completo de 1–2 páginas para pase de visita o interconsulta con PRM Dáder, ACB, fenoconversión y todas las DDI Tier 1 y 2 sin recortes.",
          },
          {
            Icon: ClipboardCopy,
            title: "Perfiles HCE en 1 Clic",
            desc: "Copia estructurada adaptada a RAYEN / TrakCare (LATAM APS y hospital), Selene / Diraya (SNS España) y derivación SBAR SEFAC.",
          },
          {
            Icon: Lock,
            title: "Licencia Ed25519 · 0 % PHI",
            desc: "Sin cuentas, sin contraseñas y sin almacenar fichas clínicas. Activación criptográfica offline con llave firmada compatible con RGPD y Ley 21.719.",
          },
        ].map(({ Icon, title, desc }) => (
          <div
            key={title}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs"
          >
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-800 ring-1 ring-indigo-200">
              <Icon className="h-5 w-5" aria-hidden="true" />
            </span>
            <h2 className="mt-3 text-sm font-extrabold text-slate-900">{title}</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{desc}</p>
          </div>
        ))}
      </section>

      {/* Pricing Section with LATAM / Spain Selector */}
      <section id="planes" className="mt-10 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-extrabold text-slate-900 sm:text-2xl">
              Planes transparentes y éticos
            </h2>
            <p className="text-xs text-slate-600 sm:text-sm">
              Nunca bloqueamos alertas de seguridad, alergias ni interacciones graves. Pagas solo por productividad clínica y marca propia.
            </p>
          </div>
          <div
            className="inline-flex rounded-xl border border-slate-300 bg-slate-100 p-1 text-xs font-bold"
            role="group"
            aria-label="Cambiar moneda regional"
          >
            <button
              type="button"
              onClick={() => setRegion("latam")}
              className={`rounded-lg px-3 py-1.5 transition ${
                region === "latam"
                  ? "bg-teal-800 text-white shadow-2xs"
                  : "text-slate-700 hover:text-slate-950"
              }`}
            >
              LATAM (USD)
            </button>
            <button
              type="button"
              onClick={() => setRegion("spain")}
              className={`rounded-lg px-3 py-1.5 transition ${
                region === "spain"
                  ? "bg-teal-800 text-white shadow-2xs"
                  : "text-slate-700 hover:text-slate-950"
              }`}
            >
              España / Europa (EUR)
            </button>
          </div>
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          {/* Free Tier */}
          <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs">
            <div>
              <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-950">
                Gratis para siempre · Full acceso Pacientes
              </span>
              <h3 className="mt-2 text-lg font-extrabold text-slate-900">Pacientes, Cuidadores y Base</h3>
              <p className="mt-1 text-xs text-slate-600">
                Acceso completo sin bloqueos para pacientes y cuidadores, más consulta base para profesionales.
              </p>
              <div className="mt-4 text-3xl font-extrabold text-slate-900">
                0 <span className="text-sm font-semibold text-slate-500">{pricing.currency}</span>
              </div>
              <ul className="mt-5 space-y-2 text-xs text-slate-700">
                {[
                  `Motor completo: ${CATALOG_METRICS.inns} principios activos, ${CATALOG_METRICS.combos} FDC y ${CATALOG_METRICS.ddis} reglas DDI críticas`,
                  "Farmacogenómica poblacional (CPIC CC0 / FDA / AEMPS MUH 16/2024)",
                  "Pastillero virtual, alarmas Google Calendar / .ics y modo discreto",
                  "Chequeo de alergias, duplicidades, carga ACB y embarazo/pediatría",
                  "Copiado HCE estándar, SBAR SEFAC y simulador What-If (+1 fármaco)",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
            <Link
              href="/"
              className="mt-6 inline-flex min-h-[44px] w-full items-center justify-center rounded-xl border border-slate-300 bg-slate-50 px-4 py-2 text-xs font-bold text-slate-800 hover:bg-slate-100"
            >
              Usar gratis ahora
            </Link>
          </div>

          {/* Pro Clinico (Highlighted) */}
          <div className="relative flex flex-col justify-between rounded-2xl border-2 border-indigo-600 bg-gradient-to-b from-indigo-50/50 to-white p-6 shadow-md">
            <span className="absolute -top-3 right-4 rounded-full bg-indigo-700 px-3 py-0.5 text-[11px] font-extrabold text-white shadow-xs">
              Recomendado · Cohorte Fundadora
            </span>
            <div>
              <span className="inline-flex items-center gap-1 rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-bold text-indigo-950">
                <Stethoscope className="h-3 w-3" aria-hidden="true" />
                Uso profesional individual
              </span>
              <h3 className="mt-2 text-lg font-extrabold text-slate-900">Pascal Pro Clínico</h3>
              <p className="mt-1 text-xs text-slate-600">
                Médicos, especialistas, APS, geriatras y químicos farmacéuticos.
              </p>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-3xl font-extrabold text-indigo-950">{pricing.founder}</span>
                <span className="text-xs font-semibold text-slate-600">/ año (Fundador · 50 cupos)</span>
              </div>
              <p className="mt-1 text-[11px] text-slate-600">
                Luego {pricing.monthly}/mes o {pricing.annual}/año ·{" "}
                <span className="inline-flex items-center gap-1 font-semibold text-indigo-900">
                  <GraduationCap className="h-3 w-3" aria-hidden="true" />
                  Residentes / Estudiantes: {pricing.student}/año
                </span>
              </p>
              <ul className="mt-5 space-y-2 text-xs text-slate-800">
                {[
                  "Todo lo incluido en Pascal Abierto (0 % PHI)",
                  "Membrete clínico + logotipo propio en PDFs, tarjeta PNG y correos",
                  "Dossier Clínico PDF / Pase de Visita completo (sin recortes de DDI)",
                  "Perfiles HCE optimizados: RAYEN / TrakCare y Selene / Diraya",
                  "Protocolos clínicos personalizados ilimitados en tu dispositivo",
                  "Actualizaciones mensuales programadas del Cubo Comercial Limpio incluidas",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="mt-6 space-y-2">
              <a
                href={`mailto:soporte@drugsconcomitant.com?subject=${encodeURIComponent(
                  pricing.founderMailSubject,
                )}&body=${encodeURIComponent(
                  "Hola equipo Pascal,\n\nQuiero solicitar acceso a la Cohorte Fundadora de Pascal Pro Clínico.\n\n- País:\n- Especialidad / Rol:\n- Plan deseado (Fundador Anual / Residente):\n\nGracias.",
                )}`}
                className="inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-indigo-700 px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-indigo-800"
              >
                <Mail className="h-4 w-4" aria-hidden="true" />
                Solicitar llave Fundador ({pricing.founder}/año)
              </a>
              <p className="text-center text-[11px] text-slate-500">
                Activación sin crear cuenta con llave Ed25519 · soporte@drugsconcomitant.com
              </p>
            </div>
          </div>

          {/* Pharmacy / Clinic */}
          <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs">
            <div>
              <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-[11px] font-bold text-teal-950">
                Equipos y Farmacias
              </span>
              <h3 className="mt-2 text-lg font-extrabold text-slate-900">
                Farmacia Comunitaria / Clínica
              </h3>
              <p className="mt-1 text-xs text-slate-600">
                Para mostradores de farmacia, servicios de RUM/SPD o centros médicos (hasta 5 puestos).
              </p>
              <div className="mt-4 flex items-baseline gap-1.5">
                <span className="text-3xl font-extrabold text-slate-900">{pricing.pharmacy}</span>
                <span className="text-xs font-semibold text-slate-500">/ mes (hasta 5 puestos)</span>
              </div>
              <ul className="mt-5 space-y-2 text-xs text-slate-700">
                {[
                  "Todo lo incluido en Pascal Pro Clínico para todo el equipo",
                  "Membrete institucional de la farmacia o clínica en pastilleros PDF",
                  "Informes de derivación SBAR SEFAC/Dáder firmados por sede",
                  "Factura comercial y soporte prioritario para catálogo local de marcas",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
            <a
              href={`mailto:soporte@drugsconcomitant.com?subject=${encodeURIComponent(
                "Consulta Plan Farmacia / Clínica — Pascal Pro",
              )}`}
              className="mt-6 inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl border border-teal-300 bg-teal-50 px-4 py-2 text-xs font-bold text-teal-950 hover:bg-teal-100"
            >
              <Building2 className="h-4 w-4" aria-hidden="true" />
              Contactar para equipo / farmacia
            </a>
          </div>
        </div>

        {/* Dedicated Bilingual Hospital & Institutional B2B Banner */}
        <div className="rounded-2xl border-2 border-indigo-300 bg-gradient-to-br from-indigo-950 via-slate-900 to-teal-950 p-6 text-white shadow-md">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-3xl space-y-2.5">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-[11px] font-bold text-amber-200 ring-1 ring-white/25">
                <Building2 className="h-3.5 w-3.5" aria-hidden="true" />
                Entorno Hospitalario &amp; Protocolos Institucionales · Hospital &amp; Stock-Based B2B
              </span>
              <h3 className="text-lg font-extrabold tracking-tight sm:text-xl">
                Sala, Guardia y UCI hasta 40 medicamentos · Abordaje 4-Ejes y Protocolos basados en Stock
              </h3>
              <p className="text-xs leading-relaxed text-indigo-100 sm:text-sm">
                <strong>🇪🇸 Español:</strong> El entorno hospitalario cubre hasta{" "}
                <strong>40 medicamentos simultáneos</strong> con abordaje{" "}
                <strong>nutricional (SNG/PEG/NPT), hepático, metabólico y renal</strong>, además de rondas
                longitudinales (Delta 8 h, SADMANS y Confort/LET).{" "}
                <em>
                  Es posible adecuar protocolos institucionales, incluyendo Pascal Pro o configuraciones basadas en el
                  stock/arsenal real de tu centro.
                </em>
              </p>
              <p className="text-xs leading-relaxed text-teal-100/95">
                <strong>🇬🇧 English:</strong> The hospital environment supports up to{" "}
                <strong>40 concurrent medications</strong> with a 4-axis{" "}
                <strong>nutritional (enteral/PN), hepatic, metabolic, and renal</strong> approach plus longitudinal
                8-hour rounds.{" "}
                <em>
                  Institutional protocols—including Pascal Pro or custom stock/formulary-based setups—can be tailored to
                  your hospital or health network (0% PHI · no EHR lock-in).
                </em>
              </p>
            </div>
            <div className="flex shrink-0 flex-col gap-2">
              <a
                href={`mailto:soporte@drugsconcomitant.com?subject=${encodeURIComponent(
                  "Solicitud Entorno Hospitalario / Protocolos Institucionales basados en Stock — Concomitant Pascal",
                )}&body=${encodeURIComponent(
                  "Hola equipo Pascal,\n\nQuisiera coordinar un piloto o cotización del Entorno Hospitalario (≤40 fármacos · 4 ejes) y protocolos basados en stock.\n\n- Institución / Hospital / Red:\n- Servicio (UCI / Medicina Interna / Farmacia Clínica / Urgencias):\n- País:\n- Número estimado de camas o profesionales:\n\nGracias.",
                )}`}
                className="inline-flex min-h-[46px] items-center justify-center gap-2 rounded-xl bg-amber-400 px-5 py-2.5 text-xs font-extrabold text-slate-950 shadow-sm transition hover:bg-amber-300"
              >
                <Mail className="h-4 w-4 shrink-0" aria-hidden="true" />
                soporte@drugsconcomitant.com
              </a>
              <span className="text-center text-[11px] text-indigo-200">
                Piloto controlado 0 % PHI · Sin integración TI obligatoria
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* Live Zero-PHI Ed25519 Activation Widget */}
      <section
        id="activar-licencia"
        className="mt-10 rounded-2xl border-2 border-indigo-200 bg-white p-6 shadow-sm"
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-lg font-extrabold text-slate-900">
              <KeyRound className="h-5 w-5 text-indigo-700" aria-hidden="true" />
              Activar llave de licencia Pascal Pro (Zero-PHI Ed25519)
            </h2>
            <p className="mt-1 text-xs text-slate-600">
              Pega tu llave <code className="font-mono-code font-semibold">PASCAL-PRO...</code> recibida por correo.
              Se valida criptográficamente sin crear usuario ni enviar datos clínicos.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700">
            <ShieldCheck className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
            100 % local en este navegador
          </span>
        </div>

        {isPro && storedLicense ? (
          <div className="mt-4 rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-xs text-emerald-950">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="font-bold text-emerald-900">
                ✓ {storedLicense.verified.detail_es}
              </div>
              <div className="flex items-center gap-2">
                <Link
                  href="/"
                  className="rounded-lg bg-teal-800 px-3 py-1.5 font-bold text-white hover:bg-teal-900"
                >
                  Ir al analizador Pro →
                </Link>
                <button
                  type="button"
                  onClick={handleDeactivate}
                  className="rounded-lg border border-rose-200 bg-white px-2.5 py-1.5 font-semibold text-rose-800 hover:bg-rose-50"
                >
                  Desactivar
                </button>
              </div>
            </div>
            <p className="mt-1.5 text-[11px] text-emerald-900">
              Titular: <strong>{storedLicense.verified.holder_hint}</strong> · Ahora puedes abrir{" "}
              <strong>Membrete Pro</strong> dentro de la vista Profesional para cargar tu nombre, N° de registro y logotipo.
            </p>
          </div>
        ) : (
          <div className="mt-4 space-y-2.5">
            <textarea
              rows={2}
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              placeholder="PASCAL-PRO.eyJleHAi..."
              aria-label="Llave de licencia Pascal Pro"
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 font-mono-code text-xs text-slate-900 focus:border-indigo-600 focus:bg-white focus:outline-none"
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-[11px] text-slate-500">
                Puedes activar la misma llave en tu PC de consulta y en tu teléfono personal.
              </span>
              <button
                type="button"
                disabled={!tokenInput.trim() || verifying}
                onClick={() => void handleActivate()}
                className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl bg-indigo-700 px-5 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-indigo-800 disabled:opacity-45"
              >
                <KeyRound className="h-4 w-4" aria-hidden="true" />
                {verifying ? "Verificando firma Ed25519..." : "Verificar y activar Pascal Pro"}
              </button>
            </div>
          </div>
        )}

        {feedback && (
          <p
            role="status"
            className={`mt-3 rounded-lg px-3 py-2 text-xs font-semibold ${
              feedback.ok
                ? "bg-emerald-50 text-emerald-900 ring-1 ring-emerald-300"
                : "bg-rose-50 text-rose-900 ring-1 ring-rose-300"
            }`}
          >
            {feedback.text}
          </p>
        )}
      </section>

      {/* Clean-Room Regulatory & Commercial Transparency */}
      <section className="mt-8 rounded-2xl border border-slate-200 bg-slate-50 p-5 text-xs leading-relaxed text-slate-700">
        <h2 className="font-extrabold text-slate-900">
          {t.proLanding.complianceHeading}
        </h2>
        <p className="mt-1.5">
          El <strong>Cubo Comercial Limpio</strong> de <strong>Concomitant Pascal v{APP_VERSION}</strong> (multidioma{" "}
          <strong>ES / EN / PT</strong>) se construye exclusivamente sobre fuentes públicas y regulatorias de libre
          reutilización comercial: <strong>CPIC (CC0)</strong>,{" "}
          <strong>OpenFDA FAERS &amp; Drug Labels (SPL, dominio público EE. UU.)</strong>,{" "}
          <strong>AEMPS CIMA &amp; Base de Biomarcadores MUH 16/2024 (RISP Ley 37/2007)</strong>,{" "}
          <strong>EMA EPAR</strong>, <strong>RxNorm (NLM)</strong>, 13 síntesis editoriales originales de guías clínicas
          internacionales (con capa local bajo demanda) y 17 fichas bibliográficas de laboratorio sin ingreso de cifras
          numéricas del paciente. Concomitant Pascal opera como herramienta de referencia bibliográfica y productividad
          documental (<strong>No-SaMD</strong>, criterios MDCG 2019-11 Rev. 1 Jun 2025 y FDA CDS rev. Ene 2026), sin
          emitir diagnósticos ni prescripciones automáticas.
        </p>
        <div className="mt-3 flex flex-wrap gap-4 font-semibold text-teal-800">
          <Link href="/aviso-clinico" className="underline hover:text-teal-950">
            {t.proLanding.noticeLink}
          </Link>
          <Link href="/privacidad" className="underline hover:text-teal-950">
            {t.proLanding.privacyLink}
          </Link>
        </div>
      </section>
    </main>
  );
}
