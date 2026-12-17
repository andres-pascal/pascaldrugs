import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  BookOpenCheck,
  ExternalLink,
  FlaskConical,
  Globe2,
  HelpCircle,
  Pill,
  ShieldCheck,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import {
  getGuidelineHref,
  SITE_URL,
  type GuidelineSeoLang,
  type SeoGuidelineItem,
  type SeoGuidelinesData,
} from "@/lib/seoGuidelines";

const COPY: Record<
  GuidelineSeoLang,
  {
    backToIndex: string;
    openAnalyzer: string;
    openInteractive: string;
    proNote: string;
    plainHeading: string;
    examsHeading: string;
    examsIntro: string;
    questionsHeading: string;
    questionsIntro: string;
    monitoringHeading: string;
    drugsHeading: string;
    drugsMoreSuffix: string;
    countriesBannerTitle: string;
    countriesBannerDesc: string;
    officialRef: string;
    reviewedLabel: string;
    noSamdNotice: string;
    relatedHeading: string;
    faqWhatTitle: (t: string) => string;
    faqExamsTitle: (t: string) => string;
    faqExamsAnswer: (exams: string) => string;
  }
> = {
  es: {
    backToIndex: "Todas las guías (32)",
    openAnalyzer: "Revisar mis medicamentos en Pascal",
    openInteractive: "Abrir comparativa en 34 países y vista profesional",
    proNote:
      "Esta página pública ofrece orientación educativa segura para pacientes y cuidadores (No-SaMD). Las líneas terapéuticas, grados de evidencia y el modo exploratorio MBE están disponibles en la vista profesional autenticada.",
    plainHeading: "En palabras sencillas: ¿qué busca cuidar esta guía?",
    examsHeading: "Exámenes de laboratorio y seguimiento vinculados",
    examsIntro:
      "Referencia educativa sobre para qué suelen pedirse estos controles junto a los medicamentos de esta área (nunca reemplaza la interpretación de tu médico).",
    questionsHeading: "3 preguntas útiles para llevar a tu próxima consulta",
    questionsIntro:
      "Anota o comparte estas preguntas con tu médico o farmacéutico para resolver dudas sin suspender ningún tratamiento por tu cuenta.",
    monitoringHeading: "Puntos habituales de seguimiento",
    drugsHeading: "Medicamentos de referencia vinculados en el Cubo Pascal",
    drugsMoreSuffix: "principios activos mapeados",
    countriesBannerTitle: "Adaptación regulatoria y de formularios en 34 países",
    countriesBannerDesc:
      "Compara guías internacionales con programas y formularios oficiales locales (LATAM, España, Brasil, Portugal, EE. UU., Reino Unido y UE) en el explorador interactivo.",
    officialRef: "Consultar fuente oficial internacional",
    reviewedLabel: "Revisión editorial bibliográfica",
    noSamdNotice:
      "Síntesis bibliográfica original sin reproducción textual de guías protegidas · 0 % PHI · No-SaMD (no diagnostica ni sustituye la consulta médica).",
    relatedHeading: "Otras guías clínicas internacionales en Concomitant Pascal",
    faqWhatTitle: (t) => `¿Qué cubre la guía internacional sobre ${t}?`,
    faqExamsTitle: (t) => `¿Qué exámenes de seguimiento suelen revisarse en ${t}?`,
    faqExamsAnswer: (exams) =>
      `Los controles educativos vinculados con mayor frecuencia a esta área incluyen: ${exams}. Tu médico decide cuáles aplican a tu caso.`,
  },
  en: {
    backToIndex: "All guidelines (32)",
    openAnalyzer: "Check my medications in Pascal",
    openInteractive: "Open 34-country comparison & clinician view",
    proNote:
      "This public page provides safe educational guidance for patients and caregivers (No-SaMD). Treatment lines, evidence grades, and EBM exploratory tools are available inside the attested clinician view.",
    plainHeading: "In plain language: what does this guideline focus on?",
    examsHeading: "Linked laboratory & monitoring tests",
    examsIntro:
      "Educational overview explaining why clinicians often order these checks alongside medications in this area (never replaces medical interpretation).",
    questionsHeading: "3 helpful questions for your next appointment",
    questionsIntro:
      "Bring these questions to your doctor or pharmacist to clarify your plan safely without stopping any medication on your own.",
    monitoringHeading: "Common monitoring anchors",
    drugsHeading: "Reference medications linked in the Pascal Cube",
    drugsMoreSuffix: "mapped active ingredients",
    countriesBannerTitle: "Local regulatory & formulary alignment across 34 countries",
    countriesBannerDesc:
      "Compare international anchors against public health programs and formularies across the Americas, Europe, UK, and US inside the interactive explorer.",
    officialRef: "Visit official international source",
    reviewedLabel: "Bibliographic editorial review",
    noSamdNotice:
      "100% original bibliographic synthesis (zero verbatim copying) · 0% PHI · Non-SaMD educational reference (never diagnoses or replaces clinical care).",
    relatedHeading: "More global clinical guidelines on Concomitant Pascal",
    faqWhatTitle: (t) => `What does the international guideline on ${t} cover?`,
    faqExamsTitle: (t) => `Which monitoring tests are commonly linked to ${t}?`,
    faqExamsAnswer: (exams) =>
      `Educational monitoring checks frequently linked to this therapeutic area include: ${exams}. Your clinician determines which tests apply to you.`,
  },
  pt: {
    backToIndex: "Todas as diretrizes (32)",
    openAnalyzer: "Verificar meus medicamentos no Pascal",
    openInteractive: "Abrir comparativo em 34 países e visão profissional",
    proNote:
      "Esta página pública oferece orientação educativa segura para pacientes e cuidadores (No-SaMD). Linhas terapêuticas, graus de evidência e o modo exploratório MBE estão disponíveis na visão profissional autenticada.",
    plainHeading: "Em linguagem simples: o que esta diretriz busca proteger?",
    examsHeading: "Exames de laboratório e acompanhamento vinculados",
    examsIntro:
      "Referência educativa explicando para que costumam ser pedidos estes controles junto aos medicamentos desta área (nunca substitui a avaliação médica).",
    questionsHeading: "3 perguntas úteis para levar à sua próxima consulta",
    questionsIntro:
      "Leve estas perguntas ao seu médico ou farmacêutico para alinhar o tratamento sem suspender nenhum remédio por conta própria.",
    monitoringHeading: "Pontos habituais de acompanhamento",
    drugsHeading: "Medicamentos de referência vinculados no Cubo Pascal",
    drugsMoreSuffix: "princípios ativos mapeados",
    countriesBannerTitle: "Alinhamento regulatório e de formulários em 34 países",
    countriesBannerDesc:
      "Compare referências internacionais com protocolos públicos locais (SUS/CONITEC, INFARMED, LATAM, Espanha, EUA e Reino Unido) no explorador interativo.",
    officialRef: "Consultar fonte oficial internacional",
    reviewedLabel: "Revisão editorial bibliográfica",
    noSamdNotice:
      "Síntese bibliográfica original sem cópia textual de diretrizes protegidas · 0% PHI · Referência educativa No-SaMD (não diagnostica nem substitui consulta médica).",
    relatedHeading: "Outras diretrizes clínicas internacionais no Concomitant Pascal",
    faqWhatTitle: (t) => `O que aborda a diretriz internacional sobre ${t}?`,
    faqExamsTitle: (t) => `Quais exames de acompanhamento costumam estar ligados a ${t}?`,
    faqExamsAnswer: (exams) =>
      `Os exames educativos mais frequentemente vinculados a esta área incluem: ${exams}. Seu médico define quais se aplicam ao seu caso.`,
  },
};

export function GuidelineSeoDetailView({
  lang,
  item,
  catalog,
}: {
  lang: GuidelineSeoLang;
  item: SeoGuidelineItem;
  catalog: SeoGuidelinesData;
}) {
  const c = COPY[lang];
  const canonicalPath = getGuidelineHref(lang, item.slug);
  const canonicalUrl = `${SITE_URL}${canonicalPath}`;
  const indexHref = getGuidelineHref(lang);
  const siblingGuidelines = catalog.guidelines
    .filter((g) => g.guideline_id !== item.guideline_id)
    .slice(0, 6);

  const examNamesJoined = item.related_exams.map((e) => e.title_patient).join(", ");
  const faqEntities = [
    {
      "@type": "Question",
      name: c.faqWhatTitle(item.title),
      acceptedAnswer: {
        "@type": "Answer",
        text: item.patient_plain_summary,
      },
    },
    ...(item.related_exams.length > 0
      ? [
          {
            "@type": "Question",
            name: c.faqExamsTitle(item.title),
            acceptedAnswer: {
              "@type": "Answer",
              text: c.faqExamsAnswer(examNamesJoined),
            },
          },
        ]
      : []),
  ];

  const jsonLd = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "MedicalWebPage",
        "@id": `${canonicalUrl}#webpage`,
        url: canonicalUrl,
        name: item.title,
        description: item.patient_plain_summary,
        inLanguage: lang,
        lastReviewed: item.last_clinical_review_iso || catalog.reviewed_iso,
        medicalAudience: [
          { "@type": "MedicalAudience", audienceType: "Patients" },
          { "@type": "MedicalAudience", audienceType: "Clinicians" },
        ],
        citation: item.organization,
      },
      {
        "@type": "FAQPage",
        mainEntity: faqEntities,
      },
    ],
  };

  return (
    <div className="min-h-screen bg-[#F7F9F8] text-slate-900">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              href={indexHref}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-slate-50"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              {c.backToIndex}
            </Link>
            <div className="flex items-center gap-1.5 text-sm font-extrabold text-indigo-950">
              <BookOpenCheck className="h-4 w-4 text-indigo-700" aria-hidden="true" />
              <span>Concomitant Pascal</span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <nav
              aria-label="Language switcher"
              className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5 text-[11px] font-extrabold uppercase"
            >
              {(["es", "en", "pt"] as const).map((code) => {
                const targetSlug =
                  code === "es"
                    ? item.slug_es
                    : code === "en"
                      ? item.slug_en
                      : item.slug_pt;
                return (
                  <Link
                    key={code}
                    href={getGuidelineHref(code, targetSlug)}
                    className={`rounded-lg px-2.5 py-1 transition ${
                      lang === code
                        ? "bg-teal-800 text-white"
                        : "text-slate-600 hover:bg-white"
                    }`}
                  >
                    {code}
                  </Link>
                );
              })}
            </nav>

            <Link
              href={`/?meds=${encodeURIComponent(item.analyze_sample_meds)}`}
              className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-teal-900"
            >
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">{c.openAnalyzer}</span>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
        {/* Hero */}
        <section className="rounded-2xl border border-indigo-200/80 bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center gap-2 text-xs font-bold">
            <span className="rounded-full bg-indigo-50 px-3 py-1 text-indigo-900">
              {item.domain_label}
            </span>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-slate-700">
              {item.organization}
            </span>
            <span className="rounded-full bg-teal-50 px-3 py-1 text-teal-900">
              {item.evidence_year}
            </span>
          </div>

          <h1 className="mt-3 text-2xl font-black tracking-tight text-slate-950 sm:text-3xl">
            {item.title}
          </h1>

          <div className="mt-4 rounded-xl border border-teal-200 bg-teal-50/60 p-4">
            <h2 className="text-sm font-extrabold text-teal-950">{c.plainHeading}</h2>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-800">
              {item.patient_plain_summary}
            </p>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3">
            <Link
              href={`/?meds=${encodeURIComponent(item.analyze_sample_meds)}`}
              className="inline-flex items-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-bold text-white hover:bg-teal-900"
            >
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              {c.openAnalyzer}
            </Link>
            <Link
              href="/guias"
              className="inline-flex items-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-2.5 text-sm font-bold text-indigo-950 hover:bg-indigo-100"
            >
              <Stethoscope className="h-4 w-4" aria-hidden="true" />
              {c.openInteractive}
            </Link>
            <a
              href={item.official_source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-bold text-slate-700 hover:bg-slate-50"
            >
              {c.officialRef}
              <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          </div>

          <p className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
            <span>{c.proNote}</span>
          </p>
        </section>

        {/* Linked Lab Exams */}
        {item.related_exams.length > 0 && (
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <div className="flex items-center gap-2">
              <FlaskConical className="h-5 w-5 text-indigo-700" aria-hidden="true" />
              <h2 className="text-lg font-extrabold text-slate-950">{c.examsHeading}</h2>
            </div>
            <p className="mt-1 text-xs text-slate-600">{c.examsIntro}</p>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {item.related_exams.map((ex) => (
                <div
                  key={ex.exam_id}
                  className="rounded-xl border border-slate-200 bg-slate-50/70 p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded-md bg-indigo-100 px-2 py-0.5 text-[11px] font-extrabold text-indigo-900">
                      {ex.short_code}
                    </span>
                  </div>
                  <h3 className="mt-2 text-sm font-bold text-slate-900">{ex.title_patient}</h3>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700">{ex.one_sentence}</p>
                  <p className="mt-2 text-[11px] font-semibold text-slate-500">{ex.typical_timing}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* 3 Questions for Doctor */}
        {item.patient_questions.length > 0 && (
          <section className="rounded-2xl border border-amber-200/80 bg-white p-6 shadow-xs">
            <div className="flex items-center gap-2">
              <HelpCircle className="h-5 w-5 text-amber-700" aria-hidden="true" />
              <h2 className="text-lg font-extrabold text-slate-950">{c.questionsHeading}</h2>
            </div>
            <p className="mt-1 text-xs text-slate-600">{c.questionsIntro}</p>
            <ol className="mt-4 space-y-2.5">
              {item.patient_questions.map((q, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-3 rounded-xl border border-amber-100 bg-amber-50/50 p-3.5 text-sm font-medium text-slate-900"
                >
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-amber-600 text-xs font-extrabold text-white">
                    {idx + 1}
                  </span>
                  <span>{q}</span>
                </li>
              ))}
            </ol>
          </section>
        )}

        {/* Reference Drugs + 34-Country Banner */}
        <section className="grid gap-4 md:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex items-center gap-2">
              <Pill className="h-4 w-4 text-teal-700" aria-hidden="true" />
              <h2 className="text-sm font-extrabold text-slate-950">{c.drugsHeading}</h2>
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {item.example_drugs.map((d) => (
                <span
                  key={d}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold text-slate-800"
                >
                  {d}
                </span>
              ))}
              {item.total_linked_drugs > item.example_drugs.length && (
                <span className="rounded-lg bg-teal-50 px-2.5 py-1 text-xs font-bold text-teal-900">
                  +{item.total_linked_drugs - item.example_drugs.length} ({item.total_linked_drugs}{" "}
                  {c.drugsMoreSuffix})
                </span>
              )}
            </div>
            {item.monitoring_anchors.length > 0 && (
              <div className="mt-4 border-t border-slate-100 pt-3">
                <h3 className="text-xs font-extrabold uppercase tracking-wide text-slate-500">
                  {c.monitoringHeading}
                </h3>
                <ul className="mt-1.5 space-y-1 text-xs text-slate-700">
                  {item.monitoring_anchors.map((m, i) => (
                    <li key={i}>• {m}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div className="flex flex-col justify-between rounded-2xl border border-indigo-200 bg-indigo-50/50 p-5 shadow-xs">
            <div>
              <div className="flex items-center gap-2">
                <Globe2 className="h-5 w-5 text-indigo-700" aria-hidden="true" />
                <h2 className="text-sm font-extrabold text-indigo-950">{c.countriesBannerTitle}</h2>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-700">
                {c.countriesBannerDesc}
              </p>
            </div>
            <div className="mt-4">
              <Link
                href="/guias"
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-900 px-4 py-2 text-xs font-bold text-white hover:bg-indigo-950"
              >
                {c.openInteractive}
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </div>
          </div>
        </section>

        {/* Related Guidelines */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-extrabold text-slate-950">{c.relatedHeading}</h2>
          <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {siblingGuidelines.map((sib) => (
              <Link
                key={sib.guideline_id}
                href={getGuidelineHref(lang, sib.slug)}
                className="group rounded-xl border border-slate-200 p-3.5 transition hover:border-teal-300 hover:bg-teal-50/30"
              >
                <p className="text-[11px] font-bold text-indigo-800">{sib.domain_label}</p>
                <p className="mt-1 text-xs font-extrabold text-slate-900 group-hover:text-teal-900">
                  {sib.title}
                </p>
                <p className="mt-1 text-[11px] text-slate-500">{sib.organization}</p>
              </Link>
            ))}
          </div>
        </section>

        {/* Clean-Room / No-SaMD Footer Bar */}
        <footer className="rounded-2xl border border-slate-200 bg-white p-4 text-xs text-slate-500">
          <p className="font-semibold text-slate-700">
            {c.reviewedLabel}: {item.last_clinical_review_iso || catalog.reviewed_iso} · Concomitant
            Pascal v{catalog.version}
          </p>
          <p className="mt-1">{c.noSamdNotice}</p>
        </footer>
      </main>
    </div>
  );
}
