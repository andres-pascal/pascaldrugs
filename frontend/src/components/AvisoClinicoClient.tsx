"use client";

import Link from "next/link";
import { ArrowLeft, BookOpenCheck, Database, Mail, Scale, ShieldCheck, Stethoscope, Users } from "lucide-react";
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
    scopeHcpTitle: "Capa Profesional y Hospitalaria (Médicos, Farmacéuticos y Estudiantes — HCP)",
    scopeHcpBody:
      "Opera como plataforma de referencia bibliográfica y optimización comparativa en 4 capas (Capa 0 Desambiguación contextual VoI sin probabilidades diagnósticas; Nivel 1 Portafolio conjunto de líneas MBE con frontera Pareto 5D sobre 40 escenarios clínicos categóricos; Nivel 2 Aproximación por familia funcional validada τ ≥ 0,60 × disponibilidad local en 34 sistemas, matriz 7 países, CIMA psum y petitorio local del navegador 0 % PHI; Nivel 3 Certificado de callejón irreducible QuickXplain MUS/MCS). Incluye puente bidireccional v2.3 sin PHI con Pascal Clínico para evaluar líneas terapéuticas externas sin duplicar diagnósticos. Diseñada en alineación con los 4 criterios de software Non-Device CDS de la FDA (Sec. 520(o)(1)(E), guía revisada en enero de 2026) y fuera de MDSW bajo EU MDR MDCG 2019-11 Rev. 1 (junio de 2025). No emite diagnósticos, no utiliza puntajes opacos 0–100 ni sustituye el criterio clínico.",
    scopePatientTitle: "Capa Paciente y Cuidador/a (Educación Sanitaria y Organizador Personal)",
    scopePatientBody:
      "Ofrece exclusivamente alfabetización farmacológica basada en prospectos oficiales públicos (AEMPS CIMA, OpenFDA SPL, EMA EPAR) y un organizador personal de horarios/pastillero. No realiza diagnóstico, triaje clínico autónomo ni prescripción; se posiciona fuera del alcance MDSW (MDCG 2019-11 Rev. 1) y como referencia educativa / bienestar personal.",
    scopeLimits: `Alcance ambulatorio y referencia hospitalaria categórica (exclusiva HCP): ${CATALOG_METRICS.inns} principios activos (${CATALOG_METRICS.medications} medicamentos y ${CATALOG_METRICS.supplements} suplementos diferenciados), ${CATALOG_METRICS.combos} combinaciones a dosis fija (FDC), ${CATALOG_METRICS.ddis} reglas DDI curadas de alto impacto, ${CATALOG_METRICS.cpicDrugs} fármacos con farmacogenómica poblacional CPIC, ${CATALOG_METRICS.guidelines} síntesis editoriales originales de guías internacionales (con deltas locales en 10 jurisdicciones), ${CATALOG_METRICS.vaccines} vacunas núcleo con ${CATALOG_METRICS.vaccinePrograms} calendarios nacionales, ${CATALOG_METRICS.labExams} fichas educativas «Día de Examen» y rangos posológicos orientativos de ficha técnica (exclusivos HCP, ${CATALOG_METRICS.posologyCurated} curados + respaldo por clase) con verificación aritmética determinista. El módulo Hospitalario (≤40 fármacos, 4 ejes categóricos: nutricional/vía, hepático, metabólico y renal) opera estrictamente como apoyo bibliográfico de conciliación y revisión de Kardex con ayuda categórica local opcional en RAM (confirmada siempre por el clínico; nunca enviada al servidor). No constituye monitorización fisiológica en tiempo real, cálculo de bombas de infusión, quimioterapia IV individualizada, dosificación PopPK/TDM ni prescripción autónoma.`,
    validationTitle: "2. Validación clínica, separación epistémica y trazabilidad",
    validationBody:
      "El motor determinista es auditado contra 610+ pruebas automatizadas y 27 compuertas CI de gobernanza clínica y regulatoria (Clean-Room, No-SaMD, 0 % PHI, conservación de diana firmada y paridad UI). Cada propuesta separa visualmente el Nivel 1 (Guía MBE directa, Capa E1), el Nivel 2 (aproximación por familia funcional y acceso local, Capa E2 con aviso explícito de que no equivale a guía clínica) y el Nivel 3 (callejón irreducible QuickXplain MUS con vigilancia y derivación a especialista). Las etiquetas sobre molestias en casa reflejan prospectos oficiales y no constituyen diagnóstico ni descartan una urgencia.",
    cubeTitle: "3. Cubo Comercial Limpio (fuentes públicas verificables)",
    cubeItems: [
      {
        label: "CPIC (CC0 1.0 Dominio Público):",
        body: `guías y tablas de farmacogenómica poblacional (${CATALOG_METRICS.cpicDrugs} fármacos) y frecuencias biogeográficas.`,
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
    scopeHcpTitle: "Clinician & Hospital Layer (Physicians, Pharmacists & Trainees — HCP)",
    scopeHcpBody:
      "Operates strictly as a 4-layer bibliographic reference and comparative simulation aid (Layer 0 non-blocking VoI context disambiguation with zero diagnostic probabilities; Level 1 joint EBM therapeutic-line 5D Pareto portfolio across 40 categorical clinical conditions; Level 2 validated functional-family τ ≥ 0.60 × local availability approximation across 34 health systems, 7-country matrix, live Spain CIMA psum shortages, and browser-only zero-PHI local formulary overlay; Level 3 QuickXplain MUS/MCS irreducible dead-end certificates). Supports stateless zero-PHI bidirectional contract v2.3 with Pascal Clínico to evaluate external therapeutic lines without storing patient diagnoses. Aligned with FDA Non-Device CDS Criterion 4 (FD&C Act Sec. 520(o)(1)(E), Jan 2026) and outside EU MDR MDSW scope under MDCG 2019-11 Rev. 1 (June 2025). Never diagnoses, uses no opaque 0–100 clinical scores, and never replaces independent clinical judgment.",
    scopePatientTitle: "Patient & Caregiver Layer (Health Literacy & Personal Schedule Organizer)",
    scopePatientBody:
      "Provides strictly public-leaflet medication education (OpenFDA SPL, AEMPS CIMA, EMA EPAR) and a personal daily pillbox organizer. It does not perform medical diagnosis, autonomous clinical triage, or prescribing, remaining outside MDSW scope (MDCG 2019-11 Rev. 1) and within educational/personal-organization boundaries.",
    scopeLimits: `Outpatient & HCP-only categorical hospital reference scope: ${CATALOG_METRICS.inns} active ingredients (${CATALOG_METRICS.medications} medications and ${CATALOG_METRICS.supplements} differentiated supplements), ${CATALOG_METRICS.combos} fixed-dose combinations (FDCs), ${CATALOG_METRICS.ddis} curated high-impact DDI rules, ${CATALOG_METRICS.cpicDrugs} CPIC population pharmacogenomics drugs, ${CATALOG_METRICS.guidelines} original international guideline syntheses (with local deltas across 10 jurisdictions), ${CATALOG_METRICS.vaccines} core vaccines across ${CATALOG_METRICS.vaccinePrograms} national schedules, ${CATALOG_METRICS.labExams} 'Lab Day' educational guides, and official label posology reference ranges (HCP-only, ${CATALOG_METRICS.posologyCurated} curated + class fallbacks) with deterministic arithmetic checks. The Hospital module (≤40 drugs, 4 categorical axes: nutritional/route, hepatic, metabolic, renal) operates strictly as a bibliographic medication-reconciliation aid with optional browser RAM-only categorical mapping (confirmed by the clinician; never sent to servers). It is not real-time ICU physiological monitoring, infusion-pump dosing, individualized IV chemotherapy, PopPK/TDM software, or autonomous prescribing.`,
    validationTitle: "2. Clinical Validation, Epistemic Separation & Traceability",
    validationBody:
      "The deterministic engine is verified against 610+ automated tests and 27 clinical/regulatory CI gates (Clean-Room, Non-SaMD, Zero-PHI, signed target conservation, and UI parity). Outputs explicitly separate Level 1 (direct EBM guideline line, Layer E1), Level 2 (validated functional family × local access approximation, Layer E2 with mandatory non-guideline notice), and Level 3 (irreducible QuickXplain MUS dead-end with monitoring thresholds and specialist referral). Home symptom cards mirror official drug leaflets and never diagnose or rule out a medical emergency.",
    cubeTitle: "3. Commercial Clean-Room Knowledge Cube (Verifiable Public Sources)",
    cubeItems: [
      {
        label: "CPIC (CC0 1.0 Public Domain):",
        body: `population pharmacogenomics guidelines (${CATALOG_METRICS.cpicDrugs} drugs) and biogeographical allele frequencies.`,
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
    scopeHcpTitle: "Camada Profissional e Hospitalar (Médicos, Farmacêuticos e Estudantes — HCP)",
    scopeHcpBody:
      "Atua como plataforma de referência bibliográfica e simulação comparativa em 4 camadas (Camada 0 desambiguação contextual VoI sem probabilidades diagnósticas; Nível 1 portfólio conjunto de linhas MBE com fronteira Pareto 5D em 40 cenários clínicos categóricos; Nível 2 aproximação por família funcional validada τ ≥ 0,60 × disponibilidade local em 34 sistemas, matriz de 7 países, CIMA psum e petitorio local no navegador 0% PHI; Nível 3 certificado QuickXplain MUS/MCS para becos irredutíveis). Integra contrato bidirecional v2.3 sem PHI com o Pascal Clínico. Alinhada aos 4 critérios Non-Device CDS da FDA (Sec. 520(o)(1)(E), jan/2026) e fora do escopo MDSW segundo EU MDR MDCG 2019-11 Rev. 1 (jun/2025). Não realiza diagnósticos nem substitui o julgamento clínico.",
    scopePatientTitle: "Camada Paciente e Cuidador(a) (Educação em Saúde e Organizador Pessoal)",
    scopePatientBody:
      "Oferece exclusivamente educação farmacológica baseada em bulas e fontes oficiais públicas (OpenFDA SPL, AEMPS CIMA, EMA EPAR) e um organizador pessoal de horários/porta-comprimidos. Não faz diagnóstico, triagem clínica autônoma nem prescrição, mantendo-se fora do escopo MDSW (MDCG 2019-11 Rev. 1).",
    scopeLimits: `Escopo ambulatorial e referência hospitalar categórica (exclusiva HCP): ${CATALOG_METRICS.inns} princípios ativos (${CATALOG_METRICS.medications} medicamentos e ${CATALOG_METRICS.supplements} suplementos diferenciados), ${CATALOG_METRICS.combos} combinações em dose fixa (FDC), ${CATALOG_METRICS.ddis} regras DDI curadas de alto impacto, ${CATALOG_METRICS.cpicDrugs} fármacos com farmacogenômica populacional CPIC, ${CATALOG_METRICS.guidelines} sínteses editoriais originais de diretrizes internacionais (com deltas locais em 10 jurisdições), ${CATALOG_METRICS.vaccines} vacinas núcleo com ${CATALOG_METRICS.vaccinePrograms} calendários nacionais, ${CATALOG_METRICS.labExams} guias educativos «Dia de Exame» e faixas posológicas orientativas de bula (exclusivas HCP, ${CATALOG_METRICS.posologyCurated} curadas + classe) com verificação aritmética determinística. O módulo Hospitalar (≤40 fármacos, 4 eixos categóricos: nutricional/via, hepático, metabólico e renal) atua estritamente como apoio bibliográfico de reconciliação medicamentosa com mapeamento categórico local opcional em RAM (sempre confirmado pelo profissional; nunca enviado ao servidor). Não constitui monitorização em tempo real de UTI, cálculo de bombas de infusão, quimioterapia IV, PopPK/TDM nem prescrição autônoma.`,
    validationTitle: "2. Validação clínica, separação epistêmica e rastreabilidade",
    validationBody:
      "O motor determinístico é auditado por mais de 610 testes automatizados e 27 gates de governança clínica e regulatória (Clean-Room, Não-SaMD, 0% PHI, conservação de alvo assinada e paridade de UI), separando explicitamente Nível 1 (Diretriz MBE direta, Camada E1), Nível 2 (família funcional validada × disponibilidade local, Camada E2 com aviso explícito de que não equivale a diretriz clínica) e Nível 3 (beco irredutível QuickXplain MUS com monitoramento e encaminhamento). Avisos sobre sintomas refletem exclusivamente bulas oficiais.",
    cubeTitle: "3. Cubo Comercial Limpo (fontes públicas verificáveis)",
    cubeItems: [
      {
        label: "CPIC (CC0 1.0 Domínio Público):",
        body: `diretrizes de farmacogenômica populacional (${CATALOG_METRICS.cpicDrugs} fármacos) e frequências biogeográficas.`,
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

        {!IS_NATIVE_SHELL && (
          <section className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4 text-xs leading-relaxed text-indigo-950">
            <div className="font-bold text-indigo-950">
              Contacto oficial, soporte clínico y protocolos institucionales / Official Contact
            </div>
            <p className="mt-1">
              El entorno hospitalario cubre hasta <strong>40 medicamentos</strong> (ejes nutricional, hepático, metabólico y renal) y permite adecuar protocolos institucionales o basados en stock.
            </p>
            <div className="mt-2.5 flex flex-wrap items-center gap-2.5">
              <a
                href="mailto:soporte@drugsconcomitant.com"
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-900 px-3 py-1.5 font-bold text-white hover:bg-indigo-950"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                soporte@drugsconcomitant.com
              </a>
              <a
                href="mailto:contacto@drugsconcomitant.com"
                className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-300 bg-white px-3 py-1.5 font-bold text-indigo-900 hover:bg-indigo-50"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                contacto@drugsconcomitant.com
              </a>
            </div>
          </section>
        )}

        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4 text-xs text-slate-500">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            © 2025–2026 {c.footerLeft} · v{APP_VERSION}
          </span>
          <div className="flex flex-wrap items-center gap-3">
            <Link href="/rapido" className="font-semibold text-teal-800 underline hover:text-teal-950">
              ⚡ Radar Rápido →
            </Link>
            <Link href="/privacidad" className="font-semibold text-teal-800 underline hover:text-teal-950">
              {c.privacyLink}
            </Link>
            <Link href="/terminos" className="font-semibold text-teal-800 underline hover:text-teal-950">
              Términos →
            </Link>
          </div>
        </footer>
      </article>
    </main>
  );
}
