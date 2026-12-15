"use client";

import Link from "next/link";
import { ArrowLeft, BookOpenCheck, Database, Scale, ShieldCheck, Stethoscope, Users } from "lucide-react";
import { APP_VERSION, CATALOG_METRICS, IS_NATIVE_SHELL } from "@/lib/brand";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type { SupportedLocale } from "@/lib/i18n/types";

const NOTICE_COPY: Record<
  SupportedLocale,
  {
    back: string;
    badge: string;
    h1: string;
    introPrefix: string;
    introPro: string;
    scopeTitle: string;
    scopeHcpTitle: string;
    scopeHcpBody: string;
    scopePatientTitle: string;
    scopePatientBody: string;
    scopeLimits: string;
    validationTitle: string;
    validationBody: string;
    cubeTitle: string;
    cubeItems: { label: string; body: string }[];
    footerLeft: string;
    privacyLink: string;
  }
> = {
  es: {
    back: "Volver a Concomitant Pascal",
    badge: `Gobernanza Clínica · Versión ${APP_VERSION} · Multidioma ES / EN / PT · Cubo Comercial Limpio (2026-12)`,
    h1: "Aviso Clínico, Alcance Regulatorio y Fuentes Científicas",
    introPrefix:
      "Concomitant Pascal es una plataforma de referencia farmacológica de acceso gratuito en seguridad clínica para pacientes, cuidadores y profesionales en 34 países",
    introPro: "con herramientas opcionales de productividad documental (Pascal Pro Clínico).",
    scopeTitle: "1. Arquitectura regulatoria separada por rol (No-SaMD)",
    scopeHcpTitle: "Capa Profesional (Médicos, Farmacéuticos y Estudiantes — HCP)",
    scopeHcpBody:
      "Opera como herramienta de referencia bibliográfica y productividad documental que cita y enlaza sus fuentes primarias para revisión clínica independiente. Se diseña en alineación con los 4 criterios de software Non-Device CDS de la FDA (Sec. 520(o)(1)(E), guía revisada en enero de 2026) y fuera de la calificación de Medical Device Software (MDSW) bajo EU MDR MDCG 2019-11 Rev. 1 (junio de 2025). No emite diagnósticos ni sustituye el juicio clínico.",
    scopePatientTitle: "Capa Paciente y Cuidador/a (Educación Sanitaria y Organizador Personal)",
    scopePatientBody:
      "Ofrece exclusivamente alfabetización farmacológica basada en prospectos oficiales públicos (AEMPS CIMA, OpenFDA SPL, EMA EPAR) y un organizador personal de horarios/pastillero. No realiza diagnóstico, triaje clínico autónomo ni prescripción; se posiciona fuera del alcance MDSW (MDCG 2019-11 Rev. 1) y como referencia educativa / bienestar personal.",
    scopeLimits: `Alcance ambulatorio: ${CATALOG_METRICS.inns} principios activos (${CATALOG_METRICS.medications} medicamentos y ${CATALOG_METRICS.supplements} suplementos diferenciados), ${CATALOG_METRICS.combos} combinaciones a dosis fija (FDC), ${CATALOG_METRICS.ddis} reglas DDI curadas de alto impacto, ${CATALOG_METRICS.cpicDrugs} fármacos con farmacogenómica poblacional CPIC, ${CATALOG_METRICS.guidelines} síntesis editoriales originales de guías internacionales (con deltas locales en 10 jurisdicciones), ${CATALOG_METRICS.vaccines} vacunas núcleo con ${CATALOG_METRICS.vaccinePrograms} calendarios nacionales, ${CATALOG_METRICS.labExams} fichas educativas «Día de Examen» sin ingreso de cifras numéricas de laboratorio y rangos posológicos orientativos de ficha técnica (exclusivos HCP, ${CATALOG_METRICS.posologyCurated} curados + respaldo por clase) con verificación aritmética determinista. No cubre protocolos de UCI, quimioterapia intravenosa, trasplante complejo ni prescripción autónoma o cálculo prescritivo pediátrico mg/kg.`,
    validationTitle: "2. Validación clínica, revisión editorial y trazabilidad",
    validationBody:
      "El motor determinista es auditado contra 40 casos clínicos trazadores (28 corridas multi-rol + 20 escenarios del ciclo vital) y más de 100 pruebas automatizadas de regresión clínica y regulatoria. Las etiquetas orientativas sobre molestias reportadas en casa reflejan señales documentadas en prospectos oficiales y no constituyen diagnóstico ni descartan una urgencia.",
    cubeTitle: "3. Cubo Comercial Limpio (fuentes públicas verificables)",
    cubeItems: [
      {
        label: "CPIC (CC0 1.0 Dominio Público):",
        body: "guías y tablas de farmacogenómica poblacional (54 fármacos) y frecuencias biogeográficas.",
      },
      {
        label: "OpenFDA SPL & FAERS (Dominio Público EE. UU.):",
        body: "etiquetas oficiales de medicamentos y respaldo de farmacovigilancia (datos no avalados ni certificados por la FDA).",
      },
      {
        label: "AEMPS CIMA y Base de Biomarcadores MUH 16/2024 (RISP Ley 37/2007 España):",
        body: "prospectos, fichas técnicas, biomarcadores del SNS y resolución de Código Nacional / DataMatrix.",
      },
      {
        label: "EMA EPAR, RxNorm (NLM) y Guías OMS:",
        body: "nomenclatura internacional (DCI/INN), tablas de referencia y síntesis editoriales originales con atribución abierta.",
      },
    ],
    footerLeft: `Concomitant Pascal · v${APP_VERSION} · ES / EN / PT · Cubo Comercial Limpio · 0 % PHI`,
    privacyLink: "Ver Política de Privacidad (0 % PHI) →",
  },
  en: {
    back: "Back to Concomitant Pascal",
    badge: `Clinical Governance · Version ${APP_VERSION} · Multilingual ES / EN / PT · Clean-Room Cube (2026-12)`,
    h1: "Clinical Notice, Regulatory Scope & Scientific Sources",
    introPrefix:
      "Concomitant Pascal is a pharmacological reference platform with 100% free core clinical safety for patients, caregivers, and clinicians across 34 countries",
    introPro: "with optional clinical documentation productivity tools (Pascal Pro Clinical).",
    scopeTitle: "1. Role-Separated Regulatory Architecture (Non-SaMD)",
    scopeHcpTitle: "Clinician Layer (Physicians, Pharmacists & Trainees — HCP)",
    scopeHcpBody:
      "Operates strictly as a bibliographic reference and documentation productivity aid displaying primary regulatory citations for independent clinical review. Designed in alignment with FDA Non-Device CDS criteria (FD&C Act Sec. 520(o)(1)(E), revised Jan 2026) and outside EU MDR Medical Device Software (MDSW) qualification under MDCG 2019-11 Rev. 1 (June 2025). Never diagnoses or replaces professional clinical judgment.",
    scopePatientTitle: "Patient & Caregiver Layer (Health Literacy & Personal Schedule Organizer)",
    scopePatientBody:
      "Provides strictly public-leaflet medication education (OpenFDA SPL, AEMPS CIMA, EMA EPAR) and a personal daily pillbox organizer. It does not perform medical diagnosis, autonomous clinical triage, or prescribing, remaining outside MDSW scope (MDCG 2019-11 Rev. 1) and within educational/personal-organization boundaries.",
    scopeLimits: `Outpatient scope: ${CATALOG_METRICS.inns} active ingredients (${CATALOG_METRICS.medications} medications and ${CATALOG_METRICS.supplements} differentiated supplements), ${CATALOG_METRICS.combos} fixed-dose combinations (FDCs), ${CATALOG_METRICS.ddis} curated high-impact DDI rules, ${CATALOG_METRICS.cpicDrugs} CPIC population pharmacogenomics drugs, ${CATALOG_METRICS.guidelines} original international guideline syntheses (with local deltas across 10 jurisdictions), ${CATALOG_METRICS.vaccines} core vaccines across ${CATALOG_METRICS.vaccinePrograms} national schedules, ${CATALOG_METRICS.labExams} 'Lab Day' educational guides with zero numeric patient lab inputs, and official label posology reference ranges (HCP-only, ${CATALOG_METRICS.posologyCurated} curated + class fallbacks) with deterministic arithmetic checks. Does not cover ICU infusions, IV oncology chemotherapy, complex transplant regimens, or autonomous mg/kg pediatric prescribing.`,
    validationTitle: "2. Clinical Validation, Editorial Review & Traceability",
    validationBody:
      "The deterministic engine is verified against 40 clinical tracer vignettes (28 multi-role runs + 20 lifecycle scenarios) and 100+ automated regression and guardrail tests. Symptom reference cards mirror official drug-leaflet warning/adverse-reaction sections and never diagnose or rule out a medical emergency.",
    cubeTitle: "3. Commercial Clean-Room Knowledge Cube (Verifiable Public Sources)",
    cubeItems: [
      {
        label: "CPIC (CC0 1.0 Public Domain):",
        body: "population pharmacogenomics guidelines (54 drugs) and biogeographical allele frequencies.",
      },
      {
        label: "OpenFDA SPL & FAERS (U.S. Public Domain):",
        body: "official U.S. Structured Product Labeling and pharmacovigilance data (not endorsed or certified by the FDA).",
      },
      {
        label: "AEMPS CIMA & Biomarkers Database MUH 16/2024 (Spain Law 37/2007 RISP):",
        body: "official leaflets, SmPC summaries, NHS biomarkers, and National Code / DataMatrix lookup.",
      },
      {
        label: "EMA EPAR, RxNorm (NLM) & WHO References:",
        body: "international INN nomenclature and original editorial summaries with transparent official links.",
      },
    ],
    footerLeft: `Concomitant Pascal · v${APP_VERSION} · ES / EN / PT · Clean-Room Cube · Zero-PHI`,
    privacyLink: "View Zero-PHI Privacy Policy →",
  },
  pt: {
    back: "Voltar ao Concomitant Pascal",
    badge: `Governança Clínica · Versão ${APP_VERSION} · Multilíngue ES / EN / PT · Cubo Comercial Limpo (2026-12)`,
    h1: "Aviso Clínico, Escopo Regulatório e Fontes Científicas",
    introPrefix:
      "O Concomitant Pascal é uma plataforma de referência farmacológica com segurança clínica essencial 100% gratuita para pacientes, cuidadores e profissionais em 34 países",
    introPro: "com ferramentas opcionais de produtividade documental (Pascal Pro Clínico).",
    scopeTitle: "1. Arquitetura regulatória separada por perfil (Não-SaMD)",
    scopeHcpTitle: "Camada Profissional (Médicos, Farmacêuticos e Estudantes — HCP)",
    scopeHcpBody:
      "Atua como ferramenta de referência bibliográfica e produtividade documental com citações primárias verificáveis para revisão clínica independente. Projetada em alinhamento com os 4 critérios de software Non-Device CDS da FDA (Sec. 520(o)(1)(E), revisão de jan/2026) e fora da qualificação de Medical Device Software (MDSW) segundo EU MDR MDCG 2019-11 Rev. 1 (jun/2025). Não realiza diagnósticos nem substitui o julgamento clínico.",
    scopePatientTitle: "Camada Paciente e Cuidador(a) (Educação em Saúde e Organizador Pessoal)",
    scopePatientBody:
      "Oferece exclusivamente educação farmacológica baseada em bulas e fontes oficiais públicas (OpenFDA SPL, AEMPS CIMA, EMA EPAR) e um organizador pessoal de horários/porta-comprimidos. Não faz diagnóstico, triagem clínica autônoma nem prescrição, mantendo-se fora do escopo MDSW (MDCG 2019-11 Rev. 1).",
    scopeLimits: `Escopo ambulatorial: ${CATALOG_METRICS.inns} princípios ativos (${CATALOG_METRICS.medications} medicamentos e ${CATALOG_METRICS.supplements} suplementos diferenciados), ${CATALOG_METRICS.combos} combinações em dose fixa (FDC), ${CATALOG_METRICS.ddis} regras DDI curadas de alto impacto, ${CATALOG_METRICS.cpicDrugs} fármacos com farmacogenômica populacional CPIC, ${CATALOG_METRICS.guidelines} sínteses editoriais originais de diretrizes internacionais (com deltas locais em 10 jurisdições), ${CATALOG_METRICS.vaccines} vacinas núcleo com ${CATALOG_METRICS.vaccinePrograms} calendários nacionais, ${CATALOG_METRICS.labExams} guias educativos «Dia de Exame» sem entrada de valores numéricos de exames e faixas posológicas orientativas de bula (exclusivas HCP, ${CATALOG_METRICS.posologyCurated} curadas + classe) com verificação aritmética determinística. Não cobre protocolos de UTI, quimioterapia IV, transplante complexo ou prescrição autônoma pediátrica em mg/kg.`,
    validationTitle: "2. Validação clínica, revisão editorial e rastreabilidade",
    validationBody:
      "O motor determinístico é auditado contra 40 casos clínicos rastreadores (28 rodadas multi-perfil + 20 cenários do ciclo de vida) e mais de 100 testes automatizados de regressão clínica e regulatória. Os avisos sobre sintomas refletem exclusivamente sinais descritos em bulas oficiais e não substituem avaliação médica de urgência.",
    cubeTitle: "3. Cubo Comercial Limpo (fontes públicas verificáveis)",
    cubeItems: [
      {
        label: "CPIC (CC0 1.0 Domínio Público):",
        body: "diretrizes de farmacogenômica populacional (54 fármacos) e frequências biogeográficas.",
      },
      {
        label: "OpenFDA SPL & FAERS (Domínio Público EUA):",
        body: "bulas oficiais norte-americanas e farmacovigilância (dados não endossados nem certificados pela FDA).",
      },
      {
        label: "AEMPS CIMA e Base de Biomarcadores MUH 16/2024 (Lei 37/2007 RISP Espanha):",
        body: "bulas oficiais, resumos de características do medicamento e consulta de Código Nacional / DataMatrix.",
      },
      {
        label: "EMA EPAR, RxNorm (NLM) e Referências OMS:",
        body: "nomenclatura internacional (INN) e sínteses editoriais originais com links oficiais verificáveis.",
      },
    ],
    footerLeft: `Concomitant Pascal · v${APP_VERSION} · ES / EN / PT · Cubo Comercial Limpo · 0% PHI`,
    privacyLink: "Ver Política de Privacidade (0% PHI) →",
  },
};

export function AvisoClinicoClient() {
  const { locale, setLocale } = useLocale();
  const c = NOTICE_COPY[locale] || NOTICE_COPY.es;

  return (
    <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-2">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-teal-800 shadow-xs transition hover:border-teal-300 hover:bg-teal-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          {c.back}
        </Link>
        <div className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white p-1 text-[11px] font-bold">
          {(["es", "en", "pt"] as SupportedLocale[]).map((code) => (
            <button
              key={code}
              type="button"
              onClick={() => setLocale(code)}
              className={`rounded-full px-2.5 py-1 uppercase transition ${
                locale === code ? "bg-teal-800 text-white" : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {code}
            </button>
          ))}
        </div>
      </div>

      <article className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <header className="space-y-2 border-b border-slate-100 pb-5">
          <div className="inline-flex items-center gap-2 rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
            <Stethoscope className="h-3.5 w-3.5" aria-hidden="true" />
            {c.badge}
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">{c.h1}</h1>
          <p className="text-sm leading-relaxed text-slate-600">
            <strong>{c.introPrefix}</strong>
            {!IS_NATIVE_SHELL ? (
              <>
                {", "}
                <Link href="/profesionales" className="font-semibold text-indigo-800 underline">
                  {c.introPro}
                </Link>
              </>
            ) : (
              "."
            )}
          </p>
        </header>

        <section className="space-y-3">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Scale className="h-4 w-4 text-teal-700" aria-hidden="true" />
            {c.scopeTitle}
          </h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-4 text-xs leading-relaxed text-slate-800">
              <h3 className="flex items-center gap-1.5 font-bold text-indigo-950">
                <Stethoscope className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                {c.scopeHcpTitle}
              </h3>
              <p className="mt-1.5">{c.scopeHcpBody}</p>
            </div>
            <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-4 text-xs leading-relaxed text-slate-800">
              <h3 className="flex items-center gap-1.5 font-bold text-teal-950">
                <Users className="h-4 w-4 text-teal-700" aria-hidden="true" />
                {c.scopePatientTitle}
              </h3>
              <p className="mt-1.5">{c.scopePatientBody}</p>
            </div>
          </div>
          <p className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs leading-relaxed text-slate-700">
            {c.scopeLimits}
          </p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed text-slate-700">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <BookOpenCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            {c.validationTitle}
          </h2>
          <p>{c.validationBody}</p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed text-slate-700">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Database className="h-4 w-4 text-teal-700" aria-hidden="true" />
            {c.cubeTitle}
          </h2>
          <ul className="list-disc space-y-1.5 pl-5">
            {c.cubeItems.map((item) => (
              <li key={item.label}>
                <strong>{item.label}</strong> {item.body}
              </li>
            ))}
          </ul>
        </section>

        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4 text-xs text-slate-500">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            {c.footerLeft}
          </span>
          <Link href="/privacidad" className="font-semibold text-teal-800 underline hover:text-teal-950">
            {c.privacyLink}
          </Link>
        </footer>
      </article>
    </main>
  );
}
