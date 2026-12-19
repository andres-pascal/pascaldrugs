"use client";

import { useEffect, useState } from "react";
import { CATALOG_METRICS } from "@/lib/brand";
import { useLocale } from "@/lib/i18n/LocaleContext";
import { PascalCompanion, PascalLevelsGuide } from "./PascalCompanion";
import {
  Activity,
  ArrowLeft,
  ArrowRight,
  BellRing,
  CheckCircle2,
  Compass,
  Dna,
  FlaskConical,
  GitCompareArrows,
  Globe,
  Layers,
  Lock,
  Pill,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  X,
} from "lucide-react";

const TOUR_STORAGE_KEY = "pascal_tour_seen_v1";

export function hasSeenOnboardingTour(): boolean {
  if (typeof window === "undefined") return true;
  try {
    return window.localStorage.getItem(TOUR_STORAGE_KEY) === "done";
  } catch {
    return true;
  }
}

export function markOnboardingTourSeen(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(TOUR_STORAGE_KEY, "done");
  } catch {
    // Ignore restricted localStorage environments
  }
}

interface TourStep {
  id: string;
  badge: string;
  title: string;
  subtitle: string;
  accentBg: string;
  accentText: string;
  accentBorder: string;
  highlights: string[];
  proTip: string;
  Icon: typeof Globe;
}

function getTourSteps(locale: "es" | "en" | "pt"): TourStep[] {
  if (locale === "en") {
    return [
      {
        id: "lenses_country",
        badge: "Quick start",
        title: "Choose your country and lens",
        subtitle: "One medication list automatically adapts to who is reading it and their country.",
        accentBg: "bg-teal-50",
        accentText: "text-teal-900",
        accentBorder: "border-teal-200",
        Icon: Globe,
        highlights: [
          "Reference country (top bar): adapts local brand names, meal schedules, emergency numbers, and official drug portals.",
          "For me: explains what to check first in calm, everyday language.",
          "Caregiver: organizes home dosing, fall/sedation alerts, and printable checklists.",
          "Professional: unlocks CYP/PGx phenoconversion, dosing guidance, Agreed Action Plan, and HCE notes.",
        ],
        proTip: "Switch lenses at any time without re-entering your medications.",
      },
      {
        id: "intake_search",
        badge: "Medication intake",
        title: "Search, paste, or scan a box, prescription, or receipt",
        subtitle: "Type active ingredients or brands, or load multiple medicines at once from a photo or PDF (100% local Zero-PHI).",
        accentBg: "bg-sky-50",
        accentText: "text-sky-900",
        accentBorder: "border-sky-200",
        Icon: Pill,
        highlights: [
          "Box, medical prescription & pharmacy receipt reader (photo or PDF): automatically strips names, IDs, prescriber details, and prices on your device before matching drugs & strengths.",
          "Expands fixed-dose combinations (e.g. Biktarvy, Exforge, Janumet) to catch hidden ingredient duplicates.",
          "Tag each drug's stage (to start, chronic, as-needed) and who suggested it (doctor, pharmacy, or self).",
        ],
        proTip: "Handwritten prescriptions can be tricky for OCR — always verify checkboxes and strengths against your paper script.",
      },
      {
        id: "summary_by_drug",
        badge: "Pascal levels & Summary",
        title: "Pascal's 3 calm levels, Summary & By-Drug view",
        subtitle: "Pascal's scarf and posture show at a glance whether everything looks routine, needs follow-up, or requires confirmation today.",
        accentBg: "bg-emerald-50",
        accentText: "text-emerald-900",
        accentBorder: "border-emerald-200",
        Icon: Layers,
        highlights: [
          "Summary: surfaces top priorities first (allergies, duplicates, hold-before-first-dose checks, and customizable medication alarms).",
          "By medication: inspect one medicine at a time with its timing, interactions, pharmacogenetics, and practical home tips.",
        ],
        proTip: "Tap 'What does this mean?' next to Pascal anytime to review all 3 levels.",
      },
      {
        id: "pillbox_mobile",
        badge: "Alarms & Pillbox",
        title: "Custom alarms, safe spacing guard, pillbox & calendar sync",
        subtitle: "Turn your regimen into clear daily reminders right from the Summary — with automatic checks against unsafe timing clashes.",
        accentBg: "bg-amber-50",
        accentText: "text-amber-950",
        accentBorder: "border-amber-200",
        Icon: BellRing,
        highlights: [
          "Alarms & Reminders right in the Patient/Caregiver Summary: choose exact clock times, weekdays (M–S, Mon–Fri, M·W·F, or every 2nd day), and treatment duration (5/7/14/30 d, 3/6 mo, custom days, or ongoing), with live spacing guardrails.",
          "How to load .ics alarms without installing extra apps: .ics works with your built-in calendar. On iPhone Safari tap Downloads (↓) → 'Add All' in Apple Calendar; on Android use 1-tap Direct Google Calendar (no file) or 'Import .ics' in Google Calendar Web; on Windows/Mac double-click the file or import in Google Calendar Web.",
          "Visual 5-slot pillbox, 7-day calendar, printable fridge sheet, WhatsApp handoff, and zero-PHI #hash QR codes.",
        ],
        proTip: "Checking off a dose in the Today bar, active alarm toast, or Pillbox keeps all views synced locally on your device.",
      },
      {
        id: "interactions_alternatives",
        badge: "Interactions & pathways",
        title: "Interactions with lower-clash therapeutic alternatives",
        subtitle: "Beyond spotting drug clashes, Pascal suggests safer options filtered against the rest of your regimen.",
        accentBg: "bg-rose-50",
        accentText: "text-rose-950",
        accentBorder: "border-rose-200",
        Icon: GitCompareArrows,
        highlights: [
          `Cross-checks ${CATALOG_METRICS.inns} active ingredients (${CATALOG_METRICS.medications} drugs + ${CATALOG_METRICS.supplements} clearly labeled supplements), ${CATALOG_METRICS.combos} combos, ${CATALOG_METRICS.ddis} FDA/AEMPS/EMA/CPIC rules, CYP phenoconversion, and sedative/ACB burden.`,
          "Family comparison tables (PPIs/P-CABs, statins, antidepressants, antibiotics, antihistamines, and more).",
        ],
        proTip: "Pascal supports shared clinical decisions; never stop chronic essential medications abruptly on your own.",
      },
      {
        id: "pharmacogenetics_pgx",
        badge: "Pharmacogenetics (PGx)",
        title: "How to use & explore Pharmacogenetics (PDF, tellmeGen, VCF & Certainty)",
        subtitle: `Cross-check ${CATALOG_METRICS.cpicDrugs} medications across ${CATALOG_METRICS.cpicGenes} CPIC/FDA/AEMPS pharmacogenes — 100% local in your browser (Zero-PHI).`,
        accentBg: "bg-violet-50",
        accentText: "text-violet-950",
        accentBorder: "border-violet-200",
        Icon: Dna,
        highlights: [
          "4 local Zero-PHI ways to load PGx (Section 2): upload a clinical PGx lab report (PDF/photo/text — PII auto-redacted), drop raw DNA from tellmeGen/23andMe/Ancestry/MyHeritage or WES/WGS .vcf/.vcf.gz (isolated local Web Worker, zero server upload), or enter a known gene/diplotype manually.",
          "Origin certainty (Lane 1 vs. Lane 2): validated clinical lab reports carry high certainty; raw consumer DNA, VCFs, and verbal recall remain strictly exploratory and NEVER clear fatal Pre-Rx gates (e.g. HLA-B*57:01, DPYD) or structural blind spots (CYP2D6 CNV).",
          "Targeted clinical test vs. WGS: every PGx card clearly answers whether current data is adequate, names the exact gold-standard targeted test + turnaround time (e.g. 4-digit HLA typing in 2–5 days or blood G6PD enzyme in females), and explains why full WGS is rarely needed.",
          "Professional closure: document the PGx decision and targeted test order directly inside the Agreed Action Plan, printable sheet, and EHR note (raw DNA never enters QR links).",
        ],
        proTip: "You can open the PGx importer anytime from Section 2 ('Upload PGx report or DNA file') or try it right from this step.",
      },
      {
        id: "guidelines_lines",
        badge: "Guidelines & treatment lines",
        title: "International guidelines, local adaptation & treatment lines",
        subtitle: "See at a glance which condition, line of therapy (1st/2nd/3rd), and evidence grade match each drug.",
        accentBg: "bg-indigo-50",
        accentText: "text-indigo-950",
        accentBorder: "border-indigo-200",
        Icon: Layers,
        highlights: [
          "Drug → Guideline map with international societies (ESC, ADA, KDIGO, GINA, GOLD, WHO, CPIC) plus national formulary context.",
          "Exploratory EBM options when a first-line drug is unavailable or not tolerated (Professional lens).",
        ],
        proTip: "100% bibliographic (Non-SaMD); always individualized by your prescribing clinician.",
      },
      {
        id: "exams_guidelines",
        badge: "Lab exams guide",
        title: "Exam-day preparation without entering lab numbers",
        subtitle: "Understand what each recommended blood test checks and common test-day traps to avoid.",
        accentBg: "bg-emerald-50",
        accentText: "text-emerald-950",
        accentBorder: "border-emerald-200",
        Icon: FlaskConical,
        highlights: [
          "Patient & Caregiver: plain-language purpose, 'What it IS / IS NOT', and exam-day steps (e.g. hold Levothyroxine/Tacrolimus/Lithium until after blood draw, pause biotin).",
          "Professional: Non-SaMD reference matrix of 17 biomarkers and published thresholds.",
        ],
        proTip: "Zero accounts and zero numeric blood lab values ever stored or sent to servers.",
      },
      {
        id: "symptoms_privacy",
        badge: "Symptoms & privacy",
        title: "Calm symptom check & strict Zero-PHI privacy",
        subtitle: "Check new side effects calmly with zero accounts and zero personal records on servers.",
        accentBg: "bg-slate-50",
        accentText: "text-slate-900",
        accentBorder: "border-slate-200",
        Icon: Activity,
        highlights: [
          "Passive symptom checker distinguishes mild expected effects from same-day red flags with your country's emergency number.",
          "Everything stays private on your device (medicines, alarms, PGx files, and photos never create server accounts).",
          "Re-open this tour anytime from the 'Quick guide' button in the top header.",
        ],
        proTip: "All set! You now know every module in Concomitant Pascal.",
      },
    ];
  }

  if (locale === "pt") {
    return [
      {
        id: "lenses_country",
        badge: "Início rápido",
        title: "Escolha seu país e a lente ideal",
        subtitle: "A mesma lista de medicamentos se adapta automaticamente a quem consulta e ao país.",
        accentBg: "bg-teal-50",
        accentText: "text-teal-900",
        accentBorder: "border-teal-200",
        Icon: Globe,
        highlights: [
          "País de referência (barra superior): ajusta marcas comerciais locais, horários de refeição, telefone de emergência e portais oficiais.",
          "Para mim: explica em linguagem simples e calma o que conferir primeiro.",
          "Cuidador(a): organiza o cuidado em casa, alertas de quedas/sedação e folha impressa.",
          "Profissional: libera fenoconversão CYP/PGx, posologia, Plano Acordado e notas clínicas.",
        ],
        proTip: "Você pode trocar de lente a qualquer momento sem redigitar os remédios.",
      },
      {
        id: "intake_search",
        badge: "Entrada de medicamentos",
        title: "Busque, cole ou fotografe caixa, receita médica ou recibo",
        subtitle: "Digite marcas/genéricos ou carregue vários remédios de uma vez a partir de foto ou PDF (100% local · 0% PHI).",
        accentBg: "bg-sky-50",
        accentText: "text-sky-900",
        accentBorder: "border-sky-200",
        Icon: Pill,
        highlights: [
          "Leitor de caixa, receita médica e cupom de farmácia (foto ou PDF): apaga nomes, CPF, médico e preços no seu aparelho antes de identificar cada medicamento e dose.",
          "Expande combinações em 1 comprimido (ex. Dorflex, Exforge, Janumet) para evitar duplicidades ocultas.",
          "Marque a etapa (a iniciar, crônico, eventual) e quem indicou (médico, farmácia ou conta própria).",
        ],
        proTip: "Receitas manuscritas podem dificultar o OCR — revise sempre as caixas de seleção comparando com o papel.",
      },
      {
        id: "summary_by_drug",
        badge: "Níveis do Pascal e Resumo",
        title: "Níveis do Pascal, Resumo e visão Por medicamento",
        subtitle: "O lenço e a postura do Pascal indicam de relance se está tudo esperado, se vale perguntar detalhes ou confirmar hoje.",
        accentBg: "bg-emerald-50",
        accentText: "text-emerald-900",
        accentBorder: "border-emerald-200",
        Icon: Layers,
        highlights: [
          "Resumo: destaca o prioritário primeiro (alergias, duplicidades, confirmações antes da 1.ª dose e módulo de alarmes).",
          "Por medicamento: veja um remédio por vez com horário, interações, farmacogenética e dicas práticas.",
        ],
        proTip: "Toque em «O que significa?» ao lado do Pascal para consultar os 3 níveis quando quiser.",
      },
      {
        id: "pillbox_mobile",
        badge: "Alarmes e Porta-comprimidos",
        title: "Alarmes ajustáveis, guardião de horários e sincronização no celular",
        subtitle: "Ative e ajuste alarmes direto no Resumo — com proteção automática contra choques de horário.",
        accentBg: "bg-amber-50",
        accentText: "text-amber-950",
        accentBorder: "border-amber-200",
        Icon: BellRing,
        highlights: [
          "Módulo de Alarmes no Resumo (Paciente/Cuidador): ajuste hora exata, dias da semana (Seg–Dom, Seg–Sex, S·Q·S ou dia sim/não) e duração (5/7/14/30 d, 3/6 meses, exato ou contínuo), com guardião de separações seguras.",
          "Como carregar o arquivo .ics sem instalar outro app: o .ics funciona na agenda que já vem no aparelho. No iPhone (Safari), toque em Downloads (↓) → «Adicionar Tudo» no Apple Calendar; no Android use Google Agenda direto (sem arquivo) ou «Importar .ics» no Google Agenda web; no Windows/Mac dê duplo clique ou importe no Google Agenda web.",
          "Porta-comprimidos visual, calendário semanal, folha imprimível, WhatsApp e QR sem dados pessoais.",
        ],
        proTip: "Marcar «Tomado» na barra de Hoje, no aviso ativo ou no Porta-comprimidos sincroniza tudo localmente.",
      },
      {
        id: "interactions_alternatives",
        badge: "Interações e alternativas",
        title: "Interações com opções de menor risco de choque",
        subtitle: "Além de detectar interações, o Pascal mostra alternativas filtradas frente ao restante do seu esquema.",
        accentBg: "bg-rose-50",
        accentText: "text-rose-950",
        accentBorder: "border-rose-200",
        Icon: GitCompareArrows,
        highlights: [
          `Cruza ${CATALOG_METRICS.inns} ativos (${CATALOG_METRICS.medications} medicamentos + ${CATALOG_METRICS.supplements} suplementos diferenciados), ${CATALOG_METRICS.combos} combinações, ${CATALOG_METRICS.ddis} regras FDA/AEMPS/EMA/CPIC, CYP450 e carga anticolinérgica.`,
          "Comparador por família terapêutica (IBPs/P-CAB, estatinas, antidepressivos, antibióticos e mais).",
        ],
        proTip: "O Pascal apoia a conversa com médico ou farmacêutico; nunca suspenda tratamentos crônicos por conta própria.",
      },
      {
        id: "pharmacogenetics_pgx",
        badge: "Farmacogenética (PGx)",
        title: "Como usar e explorar Farmacogenética (PDF, tellmeGen, VCF e Certeza)",
        subtitle: `Cruze ${CATALOG_METRICS.cpicDrugs} medicamentos em ${CATALOG_METRICS.cpicGenes} farmacogenes CPIC/FDA/AEMPS — 100% local no navegador (0% PHI).`,
        accentBg: "bg-violet-50",
        accentText: "text-violet-950",
        accentBorder: "border-violet-200",
        Icon: Dna,
        highlights: [
          "4 formas 100% locais na Seção 2: enviar laudo clínico PGx (PDF/foto/texto com borrado local de dados pessoais), carregar DNA bruto (tellmeGen, 23andMe, Ancestry, MyHeritage ou WES/WGS .vcf/.vcf.gz em Web Worker isolado sem upload) ou declarar gene/diótipo manualmente.",
          "Certeza por origem (Faixa 1 vs. Faixa 2): laudos clínicos acreditados têm certeza alta; DNA bruto, VCF e relato verbal ficam estritamente exploratórios e NUNCA descartam riscos graves (HLA-B*57:01, DPYD) nem pontos cegos (CYP2D6 CNV).",
          "Teste dirigido vs. WGS: cada achado responde se o dado atual basta, indica o exame dirigido ideal e o prazo típico (ex. tipagem HLA 4 dígitos em 2–5 dias ou enzima G6PD em mulheres) e explica por que raramente é necessário um WGS.",
          "Fechamento clínico (Profissional): registre a conduta PGx e o pedido de teste dirigido no Plano Acordado, na impressão e na nota de prontuário (DNA bruto nunca vai no QR).",
        ],
        proTip: "Abra o módulo PGx a qualquer hora na Seção 2 ou clique no botão abaixo para explorar agora.",
      },
      {
        id: "guidelines_lines",
        badge: "Diretrizes e linhas",
        title: "Diretrizes clínicas, linha de tratamento e adaptação local",
        subtitle: "Veja em qual condição, linha terapêutica (1.ª/2.ª/3.ª) e grau de evidência cada remédio se encaixa.",
        accentBg: "bg-indigo-50",
        accentText: "text-indigo-950",
        accentBorder: "border-indigo-200",
        Icon: Layers,
        highlights: [
          "Mapa Fármaco → Diretriz internacional (ESC, ADA, KDIGO, GINA, GOLD, OMS, CPIC) com contexto local (CONITEC/SUS, SNS, MINSAL).",
          "Alternativas exploratórias MBE quando a 1.ª linha está indisponível ou não tolerada (lente Profissional).",
        ],
        proTip: "100% bibliográfico (Não-SaMD); sempre individualizado pelo prescritor.",
      },
      {
        id: "exams_guidelines",
        badge: "Guia de exames",
        title: "Preparo do Dia de Exame sem digitar resultados numéricos",
        subtitle: "Entenda para que serve cada exame de sangue e quais erros evitar na manhã da coleta.",
        accentBg: "bg-emerald-50",
        accentText: "text-emerald-950",
        accentBorder: "border-emerald-200",
        Icon: FlaskConical,
        highlights: [
          "Paciente e Cuidador: explicação simples, «O que É / O que NÃO é» e preparo (ex. tomar Levotiroxina/Tacrolimo/Lítio após a coleta).",
          "Profissional: matriz Não-SaMD de 17 biomarcadores e faixas publicadas.",
        ],
        proTip: "Sem cadastro nem envio de valores numéricos de exames de sangue.",
      },
      {
        id: "symptoms_privacy",
        badge: "Sintomas e privacidade",
        title: "Revisão calma de sintomas e privacidade 0% PHI",
        subtitle: "Avalie novos desconfortos sem alarmismo, sem conta e sem deixar dados pessoais em servidores.",
        accentBg: "bg-slate-50",
        accentText: "text-slate-900",
        accentBorder: "border-slate-200",
        Icon: Activity,
        highlights: [
          "Avaliador passivo diferencia efeitos leves esperados de sinais de alerta que pedem avaliação hoje.",
          "Medicamentos, alarmes, fotos de receitas e arquivos PGx ficam no seu aparelho sem registro em banco de dados.",
          "Reabra este tutorial quando quiser pelo botão «Guia rápido» no topo.",
        ],
        proTip: "Pronto! Você já conhece todos os módulos do Concomitant Pascal.",
      },
    ];
  }

  return [
    {
      id: "lenses_country",
      badge: "Inicio rápido",
      title: "Elige tu país y la lente adecuada",
      subtitle:
        "Un mismo esquema de medicamentos se adapta automáticamente a quien lo consulta y al país donde vive.",
      accentBg: "bg-teal-50",
      accentText: "text-teal-900",
      accentBorder: "border-teal-200",
      Icon: Globe,
      highlights: [
        "País de referencia (arriba a la izquierda): ajusta marcas comerciales locales, horarios de comidas (LATAM vs España), números de urgencia y portal sanitario.",
        "Para mí: explica con lenguaje cotidiano, tranquilo y sin tecnicismos qué revisar primero.",
        "Cuidador/a: organiza el cuidado en casa, alertas de caídas/sedación y hoja impresa con registro de horas.",
        "Profesional: desbloquea fenoconversión CYP/PGx, posología, Plan Acordado y notas HCE/SBAR.",
      ],
      proTip: "Puedes cambiar de lente en cualquier momento sin volver a ingresar los medicamentos.",
    },
    {
      id: "intake_search",
      badge: "Ingreso de medicamentos",
      title: "Buscador inteligente, foto/PDF de receta médica o boleta de compra",
      subtitle:
        "Escribe principios activos o marcas, o carga varios remedios a la vez desde una foto o PDF de tu receta o boleta (100 % local · 0 % PHI).",
      accentBg: "bg-sky-50",
      accentText: "text-sky-900",
      accentBorder: "border-sky-200",
      Icon: Pill,
      highlights: [
        "Lector de caja, receta médica y boleta de compra (foto o PDF): borra automáticamente nombres, RUT/DNI, médico y precios en tu dispositivo antes de reconocer cada medicamento y su dosis.",
        "Expande combinaciones fijas (Trinomia, Vimovo, Biktarvy, Exforge, Janumet) para detectar duplicidades ocultas.",
        "Marca la Etapa (por empezar, crónico, puntual) y Quién lo indicó (médico, farmacia o cuenta propia), o cruza síntomas nuevos sin alarmismo.",
      ],
      proTip: "En recetas escritas a mano el OCR puede equivocarse: revisa siempre las casillas y dosis contra tu receta original antes de confirmar.",
    },
    {
      id: "summary_by_drug",
      badge: "Niveles de Pascal y Resumen",
      title: "Niveles de Pascal, Resumen y vista Por medicamento",
      subtitle:
        "Pascal te indica con su postura y color si todo es esperado, si conviene preguntar detalles o si hay que confirmar hoy.",
      accentBg: "bg-emerald-50",
      accentText: "text-emerald-900",
      accentBorder: "border-emerald-200",
      Icon: Layers,
      highlights: [
        "Resumen: prioriza lo más importante primero (confirmación antes de la primera dosis, duplicidades, alergias, calidad de datos y módulo de alarmas).",
        "Por medicamento: selecciona un solo fármaco a la vez y revisa su horario, cruces propios, farmacogenética (CPIC/FDA) y consejos prácticos.",
      ],
      proTip: "Pulsa «¿Qué significa?» junto a Pascal en cualquier resultado para ver sus 3 niveles en detalle.",
    },
    {
      id: "pillbox_mobile",
      badge: "Alarmas y Pastillero",
      title: "Módulo de Alarmas y Recordatorios, guardián de horarios y calendario",
      subtitle:
        "Ajusta tus horas de toma directamente en el Resumen del modo Paciente/Cuidador, con protección en vivo contra choques de horario.",
      accentBg: "bg-amber-50",
      accentText: "text-amber-950",
      accentBorder: "border-amber-200",
      Icon: BellRing,
      highlights: [
        "Alarmas personalizables en el Resumen: elige la hora exacta, qué días de la semana tomar cada remedio (L–D, L–V, L·X·V o día por medio) y por cuánto tiempo (5/7/14/30 días, 3 o 6 meses, exacto o continuo), con guardián de separaciones seguras.",
        "Cómo cargar el archivo .ics (sin instalar apps nuevas): el .ics usa el calendario de tu dispositivo. En iPhone Safari toca Descargas (↓) → «Añadir todo» en Apple Calendar; en Android usa Google Calendar directo (sin archivo) o «Importar .ics» en Google Calendar web; en Windows/Mac haz doble clic al archivo o impórtalo en Google Calendar web.",
        "Pastillero visual en 5 franjas, calendario semanal L–D, hoja imprimible de nevera, QR sin datos personales y envío por WhatsApp o correo.",
      ],
      proTip: "Marcar «Tomada ✓» en la barra de Hoy, en la alerta activa o en el Pastillero mantiene todo sincronizado en tu dispositivo.",
    },
    {
      id: "interactions_alternatives",
      badge: "Módulo Cruces y mapa",
      title: "Interacciones con alternativas terapéuticas validadas",
      subtitle:
        "No solo detecta riesgos entre medicamentos: propone opciones con menor riesgo de cruce a valorar con el prescriptor.",
      accentBg: "bg-rose-50",
      accentText: "text-rose-950",
      accentBorder: "border-rose-200",
      Icon: GitCompareArrows,
      highlights: [
        `Cruza ${CATALOG_METRICS.inns} principios activos (${CATALOG_METRICS.medications} medicamentos + ${CATALOG_METRICS.supplements} suplementos diferenciados), ${CATALOG_METRICS.combos} combinaciones en 1 pastilla, ${CATALOG_METRICS.ddis} reglas curadas FDA/AEMPS/EMA/CPIC, fenoconversión CYP450 y carga sedante (ACB).`,
        "Cada interacción relevante incluye «Opciones con menor riesgo de cruce» filtradas frente al resto de tu esquema y comparadores por familia (IBP/P-CAB, estatinas, antidepresivos, antibióticos y más).",
      ],
      proTip: "Pascal informa para decidir mejor junto a tu médico o farmacéutico; nunca suspendas tratamientos crónicos por tu cuenta.",
    },
    {
      id: "pharmacogenetics_pgx",
      badge: "Farmacogenética (PGx)",
      title: "Cómo usar y explorar Farmacogenética (Informe PDF, tellmeGen, VCF y Certeza)",
      subtitle: `Cruza ${CATALOG_METRICS.cpicDrugs} medicamentos en ${CATALOG_METRICS.cpicGenes} farmacogenes CPIC/FDA/AEMPS con lectura 100 % local en tu navegador (0 % PHI).`,
      accentBg: "bg-violet-50",
      accentText: "text-violet-950",
      accentBorder: "border-violet-200",
      Icon: Dna,
      highlights: [
        "Cómo cargar tus datos (Sección 2 · 0 % PHI): sube un informe clínico PGx (PDF/foto/texto con borrado local de datos personales), arrastra ADN crudo (tellmeGen, 23andMe, AncestryDNA, MyHeritage o WES/WGS .vcf/.vcf.gz en Web Worker local sin subir archivos) o declara un gen/diplotipo (*1/*2) en ingreso guiado.",
        "Cómo interpretar la certeza por origen (Carril 1 vs. Carril 2): los informes clínicos validados tienen certeza alta; el ADN crudo, VCF y recuerdo verbal son exploratorios y JAMÁS descartan riesgos graves (HLA-B*57:01, DPYD) ni puntos ciegos estructurales (CYP2D6 CNV).",
        "Cómo explorarlo: cada tarjeta PGx responde si el dato actual basta, cuál es la prueba clínica dirigida óptima y su tiempo típico (ej. tipificación HLA de 4 dígitos en 2–5 días o enzima G6PD en sangre en mujeres) y por qué en >95 % de los casos NO conviene pedir un WGS.",
        "Cierre clínico (Profesional): registra la constancia PGx y la solicitud de prueba dirigida directamente en el Plan Acordado, hoja impresa y nota HCE (el ADN crudo jamás viaja en el QR).",
      ],
      proTip: "Puedes abrir el módulo PGx en cualquier momento desde la Sección 2 («Subir reporte o archivo ADN») o probarlo directo desde el botón de abajo.",
    },
    {
      id: "guidelines_lines",
      badge: "Módulo Guías y líneas",
      title: "Guías Clínicas, Match por Medicamento y Líneas de Tratamiento",
      subtitle:
        "Identifica al instante en qué enfermedad, línea de tratamiento (1.ª/2.ª/3.ª) y grado de recomendación encaja cada medicamento.",
      accentBg: "bg-indigo-50",
      accentText: "text-indigo-950",
      accentBorder: "border-indigo-200",
      Icon: Layers,
      highlights: [
        "Mapa Fármaco → Guía: enfermedad de referencia, línea terapéutica (1.ª, 2.ª o 3.ª), guía internacional (ESC, ADA, KDIGO, GINA, GOLD, ARIA, Maastricht VI, OMS, CPIC) y grado oficial.",
        "Adaptación local activa por país (MINSAL/GES, GuíaSalud/SNS, CENETEC, MinSalud/PBS, CONITEC/SUS, NICE, FDA) y explorador MBE en lente Profesional.",
      ],
      proTip: "100 % bibliográfico (No-SaMD): orienta la conversación clínica y siempre se individualiza con el médico tratante.",
    },
    {
      id: "exams_guidelines",
      badge: "Módulo Exámenes",
      title: "Exámenes («Día de Examen») sin ingresar cifras personales",
      subtitle:
        "Comprende para qué sirve cada examen de laboratorio y qué trampas evitar la mañana de la extracción.",
      accentBg: "bg-emerald-50",
      accentText: "text-emerald-950",
      accentBorder: "border-emerald-200",
      Icon: FlaskConical,
      highlights: [
        "Pacientes y cuidadores: explica para qué se pide cada examen, «Qué SÍ es y Qué NO es», protocolo Día de Examen (Levotiroxina/Tacrolimus/Litio después del pinchazo, biotina) y 3 preguntas listas.",
        "Profesionales: matriz No-SaMD de 17 biomarcadores y umbrales publicados (TFGe, K+, INR, QTc, Ley de Hy, CPK, RAN).",
      ],
      proTip: "Sin registro ni cifras de sangre: nunca te pediremos teclear tus valores numéricos de exámenes de laboratorio.",
    },
    {
      id: "symptoms_privacy",
      badge: "Módulo Síntomas y privacidad",
      title: "Consulta de molestias sin alarmismo y privacidad 0 % PHI",
      subtitle:
        "Revisa cualquier molestia nueva de forma pasiva y segura, sin crear cuentas ni dejar huella en servidores.",
      accentBg: "bg-indigo-50",
      accentText: "text-indigo-950",
      accentBorder: "border-indigo-200",
      Icon: Activity,
      highlights: [
        "Evaluador pasivo de molestias: distingue efectos esperables y leves de señales de alarma que requieren evaluación hoy, con el teléfono de urgencias de tu país.",
        "Sin registro ni datos personales: tus medicamentos, alarmas, fotos de recetas y archivos PGx se procesan en tu navegador y nunca crean cuentas en servidores.",
        "Puedes volver a abrir este recorrido cuando quieras desde el botón «Guía rápida» en la barra superior.",
      ],
      proTip: "¡Listo! Ya conoces todos los módulos de Pascal y puedes empezar de inmediato.",
    },
  ];
}

interface PascalOnboardingTourProps {
  open: boolean;
  initialMode: "welcome" | "tour";
  initialStepId?: string | null;
  onOpenPgxModal?: (tab?: "upload" | "raw_dna" | "paste" | "guided") => void;
  onClose: () => void;
}

export function PascalOnboardingTour({
  open,
  initialMode,
  initialStepId = null,
  onOpenPgxModal,
  onClose,
}: PascalOnboardingTourProps) {
  const { locale } = useLocale();
  const steps = getTourSteps(locale);
  const [stage, setStage] = useState<"welcome" | "tour">(initialMode);
  const [stepIdx, setStepIdx] = useState(0);

  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  useEffect(() => {
    if (open) {
      setStage(initialStepId ? "tour" : initialMode);
      if (initialStepId) {
        const foundIdx = steps.findIndex((s) => s.id === initialStepId);
        setStepIdx(foundIdx >= 0 ? foundIdx : 0);
      } else {
        setStepIdx(0);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, initialMode, initialStepId]);

  useEffect(() => {
    if (!open) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        markOnboardingTourSeen();
        onClose();
      } else if (stage === "tour" && e.key === "ArrowRight") {
        setStepIdx((prev) => Math.min(steps.length - 1, prev + 1));
      } else if (stage === "tour" && e.key === "ArrowLeft") {
        setStepIdx((prev) => Math.max(0, prev - 1));
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, stage, onClose, steps.length]);

  if (!open) return null;

  const finishAndClose = () => {
    markOnboardingTourSeen();
    onClose();
  };

  if (stage === "welcome") {
    return (
      <div
        className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-4"
        role="dialog"
        aria-modal="true"
        aria-labelledby="pascal-welcome-title"
      >
        <div className="flex max-h-[90dvh] w-full max-w-xl flex-col overflow-hidden rounded-3xl border border-teal-200 bg-white shadow-2xl">
          <div className="shrink-0 bg-gradient-to-r from-teal-900 via-teal-800 to-slate-900 px-5 py-4 text-white sm:px-6 sm:py-5">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3.5">
                <PascalCompanion mood="calm" size="sm" animated className="ring-white/45" />
                <div>
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] font-semibold text-teal-100">
                    <Sparkles className="h-3 w-3" aria-hidden="true" />
                    {t("Guía abierta y gratuita · 0 % PHI", "Free open guide · Zero-PHI", "Guia gratuito e aberto · 0% PHI")}
                  </span>
                  <h2 id="pascal-welcome-title" className="mt-1 text-lg font-bold tracking-tight sm:text-xl">
                    {t("¡Bienvenido/a a Pascal!", "Welcome to Pascal!", "Boas-vindas ao Pascal!")}
                  </h2>
                </div>
              </div>
              <button
                type="button"
                onClick={finishAndClose}
                aria-label={t("Cerrar bienvenida e ir directo a Pascal", "Close welcome and go directly to Pascal", "Fechar boas-vindas e ir direto ao Pascal")}
                className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl text-teal-100 hover:bg-white/10 hover:text-white"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>
          </div>

          <div className="flex-1 space-y-4 overflow-y-auto p-5 sm:p-6">
            <p className="text-sm leading-relaxed text-slate-800">
              {t(
                "¿Quieres hacer un recorrido rápido de 1 minuto por los módulos (incluyendo recetas, alarmas y farmacogenética) o prefieres pasar directo a usar Pascal?",
                "Would you like a quick 1-minute tour of all modules (including Rx scanning, alarms & pharmacogenetics), or jump straight into Pascal?",
                "Quer fazer um tour rápido de 1 minuto pelos módulos (incluindo receitas, alarmes e farmacogenética) ou ir direto usar o Pascal?",
              )}
            </p>

            <div className="grid gap-2 sm:grid-cols-2">
              {[
                { Icon: Globe, label: t("País y 3 lentes (Paciente, Cuidador, Profesional)", "Country & 3 lenses (Patient, Caregiver, Pro)", "País e 3 lentes (Paciente, Cuidador, Profissional)") },
                { Icon: Pill, label: t("Buscador y foto/PDF de receta o boleta (0 % PHI)", "Search + photo/PDF of Rx or receipt (Zero-PHI)", "Busca + foto/PDF de receita ou recibo (0% PHI)") },
                { Icon: BellRing, label: t("Alarmas ajustables, guardián de horario y calendario", "Custom alarms, spacing guard & calendar sync", "Alarmes ajustáveis, guardião de horários e agenda") },
                { Icon: Dna, label: t("Farmacogenética local (PDF, tellmeGen, VCF y certeza)", "Local Pharmacogenetics (PDF, tellmeGen, VCF & certainty)", "Farmacogenética local (PDF, tellmeGen, VCF e certeza)") },
                { Icon: GitCompareArrows, label: t("Cruces, vías CYP y alternativas validadas", "Interactions, CYP pathways & safer options", "Interações, vias CYP e alternativas validadas") },
                { Icon: ShieldCheck, label: t("Guías, exámenes y privacidad estricta 0 % PHI", "Guidelines, lab prep & strict Zero-PHI privacy", "Diretrizes, exames e privacidade 0% PHI") },
              ].map(({ Icon, label }) => (
                <div
                  key={label}
                  className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2 text-xs font-medium text-slate-800"
                >
                  <Icon className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                  <span>{label}</span>
                </div>
              ))}
            </div>

            <p className="flex items-center gap-1.5 text-[11px] text-slate-500">
              <Lock className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
              {t(
                "Solo te lo preguntaremos la primera vez; siempre podrás reabrirlo desde el botón «Guía rápida» arriba.",
                "We only ask this once; you can reopen the tour anytime via the 'Quick guide' button in the top bar.",
                "Perguntamos apenas na primeira vez; você sempre pode reabrir pelo botão «Guia rápido» no topo.",
              )}
            </p>
          </div>

          <div className="shrink-0 flex flex-col gap-2 border-t border-slate-100 bg-slate-50/80 px-5 py-3.5 sm:flex-row sm:items-center sm:justify-end sm:px-6">
            <button
              type="button"
              onClick={finishAndClose}
              className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-slate-800 transition hover:bg-slate-50"
            >
              <CheckCircle2 className="h-4 w-4 text-slate-600" aria-hidden="true" />
              {t("Ya los conozco, pasar directo a usar Pascal", "Skip and start using Pascal", "Já conheço, ir direto ao Pascal")}
            </button>
            <button
              type="button"
              onClick={() => {
                setStepIdx(0);
                setStage("tour");
              }}
              className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-5 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-teal-900"
            >
              <Compass className="h-4 w-4" aria-hidden="true" />
              {t(
                `Sí, hacer el recorrido rápido (${steps.length} pasos)`,
                `Yes, start quick tour (${steps.length} steps)`,
                `Sim, fazer o tour rápido (${steps.length} passos)`,
              )}
            </button>
          </div>
        </div>
      </div>
    );
  }

  const safeIdx = Math.min(stepIdx, steps.length - 1);
  const current = steps[safeIdx];
  const StepIcon = current.Icon;
  const isFirst = safeIdx === 0;
  const isLast = safeIdx === steps.length - 1;

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="pascal-tour-step-title"
    >
      <div className="flex max-h-[90dvh] w-full max-w-2xl flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-2xl">
        {/* Progress bar & top strip (pinned) */}
        <div className="shrink-0 border-b border-slate-100 bg-slate-50/90 px-4 py-3 sm:px-6 sm:py-3.5">
          <div className="flex items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2">
              <span className="inline-flex items-center gap-1 truncate rounded-full bg-teal-800 px-2.5 py-0.5 text-[11px] font-bold text-white">
                <Compass className="h-3 w-3 shrink-0" aria-hidden="true" />
                {t("Paso", "Step", "Passo")} {safeIdx + 1}/{steps.length} · {current.badge}
              </span>
              <span className="hidden text-[11px] font-medium text-slate-500 sm:inline">
                {t("Recorrido guiado por los módulos de Pascal", "Guided tour of Pascal modules", "Tour guiado pelos módulos do Pascal")}
              </span>
            </div>
            <button
              type="button"
              onClick={finishAndClose}
              className="inline-flex min-h-[40px] shrink-0 items-center gap-1 rounded-xl px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200/70 hover:text-slate-900"
            >
              {t("Saltar", "Skip", "Pular")}
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>

          <div className="mt-2.5 flex gap-1.5" aria-label={t("Progreso del recorrido", "Tour progress", "Progresso do tour")}>
            {steps.map((st, idx) => (
              <button
                key={st.id}
                type="button"
                onClick={() => setStepIdx(idx)}
                aria-label={`${t("Ir al paso", "Go to step", "Ir ao passo")} ${idx + 1}: ${st.title}`}
                className={`h-2.5 flex-1 rounded-full transition-all ${
                  idx === safeIdx
                    ? "bg-teal-700"
                    : idx < safeIdx
                      ? "bg-teal-300"
                      : "bg-slate-200 hover:bg-slate-300"
                }`}
              />
            ))}
          </div>
        </div>

        {/* Scrollable Step body — never pushes footer off-screen on 390px phones */}
        <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          <div className="flex items-start gap-3">
            <span
              className={`inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border sm:h-11 sm:w-11 ${current.accentBg} ${current.accentBorder} ${current.accentText}`}
            >
              <StepIcon className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <h2
                id="pascal-tour-step-title"
                className="text-base font-bold tracking-tight text-slate-900 sm:text-lg"
              >
                {current.title}
              </h2>
              <p className="mt-0.5 text-xs leading-relaxed text-slate-600 sm:text-sm">
                {current.subtitle}
              </p>
            </div>
          </div>

          <div className={`rounded-2xl border p-3.5 sm:p-4 ${current.accentBg} ${current.accentBorder}`}>
            <ul className="space-y-2 text-xs leading-relaxed text-slate-800 sm:text-[13px]">
              {current.highlights.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <CheckCircle2
                    className={`mt-0.5 h-4 w-4 shrink-0 ${current.accentText}`}
                    aria-hidden="true"
                  />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          {current.id === "summary_by_drug" && (
            <div className="space-y-1.5">
              <div className="text-[11px] font-bold tracking-wide text-slate-700 uppercase">
                {t("Los 3 niveles de Pascal:", "Pascal's 3 levels:", "Os 3 níveis do Pascal:")}
              </div>
              <PascalLevelsGuide compact />
            </div>
          )}

          {current.id === "pharmacogenetics_pgx" && (
            <div className="space-y-2.5">
              <div className="grid gap-2 sm:grid-cols-2">
                <div className="rounded-xl border border-emerald-300 bg-emerald-50/70 p-3 text-xs">
                  <div className="flex items-center gap-1.5 font-extrabold text-emerald-950">
                    <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                    {t("Carril 1 · Informe clínico validado", "Lane 1 · Validated clinical report", "Faixa 1 · Laudo clínico validado")}
                  </div>
                  <p className="mt-1 text-[11px] leading-relaxed text-slate-800">
                    {t(
                      "Laboratorio acreditado (PDF/foto/texto): certeza alta, muestra conducta CPIC/FDA y confirma compatibilidad.",
                      "Accredited lab report (PDF/photo/text): high certainty, shows CPIC/FDA guidance and confirms compatibility.",
                      "Laboratório acreditado (PDF/foto/texto): alta certeza, mostra conduta CPIC/FDA e confirma compatibilidade.",
                    )}
                  </p>
                </div>
                <div className="rounded-xl border border-amber-300 bg-amber-50/70 p-3 text-xs">
                  <div className="flex items-center gap-1.5 font-extrabold text-amber-950">
                    <Dna className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                    {t("Carril 2 · ADN crudo / VCF / verbal", "Lane 2 · Raw DNA / VCF / verbal", "Faixa 2 · DNA bruto / VCF / verbal")}
                  </div>
                  <p className="mt-1 text-[11px] leading-relaxed text-slate-800">
                    {t(
                      "tellmeGen, 23andMe, WES/WGS VCF o recuerdo verbal: señal exploratoria solo en RAM; indica la prueba dirigida óptima frente a WGS.",
                      "tellmeGen, 23andMe, WES/WGS VCF or verbal recall: RAM-only exploratory signal; recommends the optimal targeted clinical test vs. WGS.",
                      "tellmeGen, 23andMe, WES/WGS VCF ou relato verbal: sinal exploratório só em RAM; indica o teste clínico dirigido ideal vs. WGS.",
                    )}
                  </p>
                </div>
              </div>
              {onOpenPgxModal && (
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      finishAndClose();
                      onOpenPgxModal("upload");
                    }}
                    className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-violet-700 px-3.5 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-violet-800"
                  >
                    <Dna className="h-3.5 w-3.5" aria-hidden="true" />
                    {t("Abrir módulo de Farmacogenética (PDF / ADN crudo)", "Open Pharmacogenetics tool (PDF / Raw DNA)", "Abrir módulo de Farmacogenética (PDF / DNA bruto)")}
                  </button>
                </div>
              )}
            </div>
          )}

          <div className="flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-700">
            <Stethoscope className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
            <span>
              <strong>{t("Consejo práctico:", "Practical tip:", "Dica prática:")}</strong> {current.proTip}
            </span>
          </div>
        </div>

        {/* Pinned Footer controls — always reachable on mobile! */}
        <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 bg-slate-50/90 px-4 py-3 sm:px-6 sm:py-3.5">
          <button
            type="button"
            disabled={isFirst}
            onClick={() => setStepIdx((prev) => Math.max(0, prev - 1))}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            {t("Anterior", "Back", "Anterior")}
          </button>

          <div className="flex items-center gap-2">
            {!isLast && (
              <button
                type="button"
                onClick={finishAndClose}
                className="hidden min-h-[44px] items-center rounded-xl px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-200/60 hover:text-slate-900 sm:inline-flex"
              >
                {t("Ir directo a usar Pascal", "Go straight to Pascal", "Ir direto ao Pascal")}
              </button>
            )}
            {isLast ? (
              <button
                type="button"
                onClick={finishAndClose}
                className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-teal-800 px-5 py-2 text-xs font-bold text-white shadow-xs hover:bg-teal-900"
              >
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                {t("¡Entendido, empezar!", "Got it, let's start!", "Entendido, começar!")}
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setStepIdx((prev) => Math.min(steps.length - 1, prev + 1))}
                className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-teal-900"
              >
                {t("Siguiente", "Next", "Próximo")}
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
