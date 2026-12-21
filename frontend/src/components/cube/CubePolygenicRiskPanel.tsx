"use client";

import { useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Compass,
  HelpCircle,
  Info,
  PlusCircle,
  Scale,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  XCircle,
} from "lucide-react";
import type {
  CubeActionCell,
  CubeQueryRequest,
  CubeSliceResponse,
  PRSInput,
} from "@/lib/cube";

interface CubePolygenicRiskPanelProps {
  request: CubeQueryRequest;
  response: CubeSliceResponse;
  onUpdatePrsInputs: (nextPrs: PRSInput[]) => void;
  onInspectFeatureEvidence?: (domain: string) => void;
}

interface PrsDomainMeta {
  domain: string;
  plainTitle: string;
  shortDesc: string;
  tiebreakerPlain: string;
  doNotPlain: string;
  doYesPlain: string;
  evidenceBadge: string;
  clinicalNote: string;
}

const VALIDATED_PRS_DOMAINS: PrsDomainMeta[] = [
  {
    domain: "CAD",
    plainTitle: "Enfermedad de las arterias del corazón",
    shortDesc: "Combina miles de variantes comunes con tu edad, ancestría, colesterol y Lipoproteína(a).",
    tiebreakerPlain: "Colesterol ApoB, Lipoproteína(a) [1 vez en la vida] y puntaje de calcio coronario (CAC).",
    doNotPlain: "Nunca suspender una estatina recetada por un puntaje bajo, ni asumir que un puntaje alto es un infarto seguro.",
    doYesPlain: "En riesgo intermedio o alto, cuidar presión, colesterol, ejercicio y alimentación produce el mayor beneficio real.",
    evidenceBadge: "Adjunto clínico maduro · Consenso ESC 2025 / ACC-AHA 2026",
    clinicalNote: "Útil sobre todo en zonas limítrofes de PREVENT/SCORE2 y en adultos jóvenes.",
  },
  {
    domain: "BREAST",
    plainTitle: "Cáncer de mama",
    shortDesc: "Se integra con tu edad, densidad mamaria e historia familiar para personalizar imágenes preventivas.",
    tiebreakerPlain: "Densidad mamográfica (BI-RADS), modelo clínico CanRisk/BOADICEA y mamografía/ecografía/resonancia.",
    doNotPlain: "Un puntaje bajo en chip casero JAMÁS descarta mutaciones raras (BRCA1/2, PALB2) ni reemplaza controles por edad.",
    doYesPlain: "Conversar con tu ginecólogo/mastólogo a qué edad empezar y si conviene sumar ecografía o resonancia según densidad mamaria.",
    evidenceBadge: "Adjunto clínico maduro · Ensayo WISDOM 1.0 (JAMA dic. 2025)",
    clinicalNote: "En mujeres de Asia del Este/Sur entre 40 y 55 años se aplica curva de pico a 10 años en lugar de curva vitalicia europea.",
  },
  {
    domain: "PROSTATE_BARCODE1",
    plainTitle: "Cáncer de próstata (ventana validada BARCODE1)",
    shortDesc: "Evalúa riesgo acumulado únicamente en la ventana clínica donde el ensayo demostró beneficio (varones 55–69 años, ancestría europea ≥80 %).",
    tiebreakerPlain: "Análisis de sangre PSA y resonancia magnética prostática multiparamétrica (con urólogo).",
    doNotPlain: "No pedir biopsias prostáticas fuera de la ventana validada (genera sobrediagnóstico); fuera de población europea usar decisión compartida con PSA.",
    doYesPlain: "En varones de 55–69 años con percentil ≥90 dentro de ventana válida, discutir protocolo PSA + resonancia dirigida.",
    evidenceBadge: "Ventana estricta · Ensayo BARCODE1 (NEJM abr. 2025)",
    clinicalNote: "El Cubo bloquea automáticamente este puntaje fuera de 55–69 años o en ancestría no europea para evitar sesgos.",
  },
  {
    domain: "T2D",
    plainTitle: "Diabetes tipo 2",
    shortDesc: "Complementa tu edad, peso/cintura y ancestría para reforzar prevención temprana en prediabetes.",
    tiebreakerPlain: "Glucosa en ayunas, curva de glucosa o hemoglobina glicosilada (fructosamina si tienes G6PD).",
    doNotPlain: "No seguir 'dietas por ADN' comerciales: el beneficio proviene de bajar 5–7 % del peso si hay sobrepeso y caminar con regularidad.",
    doYesPlain: "Actividad física regular (150 min/sem + fuerza), fibra alta y control glucémico periódico (reduce hasta 58 % la progresión).",
    evidenceBadge: "Piloto clínico eMERGE IV · Ensayo DPP (NEJM)",
    clinicalNote: "En ancestría asiática el riesgo metabólico sube desde IMC ≥23.",
  },
  {
    domain: "CKD",
    plainTitle: "Salud de los riñones (enfermedad renal crónica)",
    shortDesc: "Acompaña el control de presión arterial y proteína en orina, especialmente en ancestría africana o mestiza.",
    tiebreakerPlain: "Proteína (albúmina) en orina [UACR], creatinina / cistatina C y presión arterial domiciliaria.",
    doNotPlain: "No automedicarte con antiinflamatorios frecuentes (ibuprofeno, naproxeno, diclofenaco) si tienes riesgo renal o presión alta.",
    doYesPlain: "Mantener presión arterial <120/80 mmHg, hidratación y control anual de orina y sangre.",
    evidenceBadge: "Piloto clínico eMERGE IV · Khan Nat Med",
    clinicalNote: "En insuficiencia renal avanzada ya diagnosticada se priorizan metas médicas directas.",
  },
  {
    domain: "AF",
    plainTitle: "Fibrilación auricular (arritmia cardíaca)",
    shortDesc: "Identifica predisposición acumulada a ritmos cardíacos irregulares junto con edad, presión y sueño.",
    tiebreakerPlain: "Electrocardiograma (ECG) y chequeo de pulso/ritmo si aparecen palpitaciones o fatiga.",
    doNotPlain: "JAMÁS iniciar anticoagulantes solo por un puntaje genético sin un electrocardiograma que confirme arritmia.",
    doYesPlain: "Controlar presión arterial, reducir alcohol, mantener peso saludable y evaluar apnea del sueño si roncas.",
    evidenceBadge: "Piloto clínico eMERGE IV",
    clinicalNote: "El manejo del ritmo y prevención de ACV siempre exige diagnóstico clínico confirmado.",
  },
];

const DOMAIN_META_MAP = new Map(VALIDATED_PRS_DOMAINS.map((d) => [d.domain, d]));

function platformPrsCompatibility(platform: CubeQueryRequest["assay"]["platform"]) {
  if (platform === "WGS_30X_SHORT" || platform === "LONG_READ_HIFI") {
    return {
      status: "OPTIMO",
      badge: "Tu prueba ES ÓPTIMA para Riesgo Poligénico",
      badgeCls: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
      cardCls: "border-emerald-200 bg-emerald-50/60",
      explanation:
        "Un genoma completo lee casi los 3.000 millones de letras de tu ADN (tanto zonas codificantes como no codificantes). Permite calcular puntajes poligénicos con mínima pérdida técnica y, al mismo tiempo, revisar mutaciones hereditarias raras (como BRCA1/2 o LDLR) para no caer en falsa tranquilidad.",
      whatToKnow:
        "Aun con genoma completo, el resultado siempre se calibra según tu ancestría y se combina con análisis clínicos directos (colesterol, calcio coronario, imagen).",
    };
  }
  if (platform === "DTC_ARRAY_RAW") {
    return {
      status: "PARCIAL_CAUTELA",
      badge: "Tu prueba (chip comercial) es APTA con imputación y cautela",
      badgeCls: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
      cardCls: "border-amber-200 bg-amber-50/60",
      explanation:
        "Los chips caseros (tellmeGen, 23andMe, Ancestry) leen cientos de miles de variantes comunes en todo el genoma, por lo que pueden estimar puntajes poligénicos tras imputación estadística. Sin embargo, tienen DOS límites críticos: (1) mayor margen de incertidumbre en personas con ancestría mestiza, africana o asiática; y (2) son CIEGOS a más del 85 % de las mutaciones hereditarias raras.",
      whatToKnow:
        "Por eso el Cubo amplía honestamente la banda de incertidumbre (90 %), te sugiere un análisis clínico de desempate cuando cruza el umbral médico y, si tienes menos de 45 años con puntaje muy alto o historia familiar, recomienda un panel médico de genes hereditarios.",
    };
  }
  if (platform === "WES") {
    return {
      status: "NO_APTO",
      badge: "Tu prueba (Exoma Completo) NO sirve para Riesgo Poligénico",
      badgeCls: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
      cardCls: "border-rose-200 bg-rose-50/60",
      explanation:
        "El exoma solo lee ~1–2 % del genoma (las regiones que fabrican proteínas). Más del 90 % de las variantes que componen un puntaje poligénico viven fuera de esas regiones, por lo que un exoma es un PUNTO CIEGO técnico para calcular PRS confiables.",
      whatToKnow:
        "No pagues por cálculos poligénicos derivados de un exoma: usa directamente tus análisis clínicos (colesterol ApoB, Lipoproteína(a), calcio coronario, densidad mamaria, curva de glucosa).",
    };
  }
  if (platform === "NGS_PANEL") {
    return {
      status: "NO_APTO",
      badge: "Tu prueba (Panel dirigido de pocos genes) NO calcula Riesgo Poligénico",
      badgeCls: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
      cardCls: "border-rose-200 bg-rose-50/60",
      explanation:
        "Un panel médico dirigido lee con máxima precisión un grupo específico de genes (por ejemplo, cáncer hereditario o medicamentos), pero no cubre todo el genoma necesario para sumar miles de variantes poligénicas.",
      whatToKnow:
        "Si un laboratorio clínico acreditado te entregó por separado un informe de PRS validado (por ej. CanRisk/PRS313), puedes ingresar su percentil abajo para ver cómo interactúa con tu edad y ancestría.",
    };
  }
  return {
    status: "SIN_PRUEBA",
    badge: "Sin archivo genómico cargado aún",
    badgeCls: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
    cardCls: "border-slate-200 bg-slate-50",
    explanation:
      "Para calcular puntajes poligénicos se necesita un estudio de cobertura amplia (Genoma Completo 30x o chip de genotipaje imputado). Abajo puedes explorar cómo se interpretan y simular cómo cambia un riesgo real al combinarlo con tu edad y ancestría.",
    whatToKnow:
      "Antes de comprar cualquier estudio por PRS, revisa con tu médico tus análisis clínicos directos: suelen aportar la mayor parte del valor preventivo hoy.",
  };
}

function ancestryPortabilityNote(dominant: string): { label: string; detail: string; cls: string } {
  if (dominant === "EUR") {
    return {
      label: "Ancestría Europea (referencia histórica de mayor tamaño)",
      detail:
        "La mayoría de los estudios GWAS se entrenaron en población europea (retención ~100 %). Aun así, la banda de incertidumbre 90 % y tus análisis clínicos siguen siendo obligatorios.",
      cls: "bg-emerald-50 text-emerald-950 ring-emerald-200",
    };
  }
  if (dominant === "AMR") {
    return {
      label: "Ancestría Latinoamericana / Mestiza (~1,6× menos precisión en modelos clásicos)",
      detail:
        "Los puntajes clásicos entrenados solo en Europa pierden precisión en mezclas latinoamericanas. Por eso el Cubo activa calibración de ancestría local (GAUDI/HAUDI), atenúa el efecto para evitar sustos falsos y amplía la banda de incertidumbre.",
      cls: "bg-amber-50 text-amber-950 ring-amber-200",
    };
  }
  if (dominant === "AFR") {
    return {
      label: "Ancestría Africana (~4,9× menos precisión en modelos clásicos)",
      detail:
        "La mayor diversidad genética africana hace que muchos puntajes clásicos se descalibren fuertemente (especialmente sobre chips caseros). El Cubo aplica abstención honesta cuando la incertidumbre cruza el umbral y prioriza análisis clínicos directos (colesterol, calcio coronario, albúmina en orina).",
      cls: "bg-orange-50 text-orange-950 ring-orange-200",
    };
  }
  if (dominant === "EAS" || dominant === "SAS") {
    return {
      label:
        dominant === "EAS"
          ? "Ancestría Asia del Este (~2,5× menos precisión en modelos clásicos)"
          : "Ancestría Asia del Sur (riesgo coronario y metabólico basal más alto)",
      detail:
        dominant === "EAS"
          ? "El Cubo separa tu riesgo de infarto (~0,6× basal) del riesgo de sangrado cerebral (~2,6×) y usa curvas de mama a 10 años (pico 45–55 años) en lugar de fórmulas europeas."
          : "El Cubo aplica el multiplicador coronario del sur de Asia (~1,55×), considera el corte de IMC ≥23 y combina el puntaje con Lipoproteína(a) para no subestimar tu riesgo real.",
      cls: "bg-sky-50 text-sky-950 ring-sky-200",
    };
  }
  return {
    label: "Ancestría Medio Oriente / Norte África (calibración multi-ancestría)",
    detail:
      "Se aplica calibración multi-ancestría con banda de incertidumbre explícita y prioridad en biomarcadores clínicos directos.",
    cls: "bg-indigo-50 text-indigo-950 ring-indigo-200",
  };
}

function prsCellStatusBadge(cell: CubeActionCell) {
  const ep = cell.credibility_verdict.epistemic_state;
  if (ep === "MODIFIER_CALIBRATED") {
    return {
      text: "Calibrado y utilizable como apoyo",
      cls: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
      icon: CheckCircle2,
    };
  }
  if (ep === "ABSTAIN_DEFER_ORTHOGONAL") {
    return {
      text: "Incertidumbre alta · Desempate clínico directo",
      cls: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
      icon: SlidersHorizontal,
    };
  }
  if (ep === "INDETERMINATE_BLIND_SPOT") {
    return {
      text: "No medible / Excluido por técnica o ancestría",
      cls: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
      icon: AlertTriangle,
    };
  }
  return {
    text: "Desactivado por regla clínica de seguridad",
    cls: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
    icon: ShieldCheck,
  };
}

export function CubePolygenicRiskPanel({
  request,
  response,
  onUpdatePrsInputs,
  onInspectFeatureEvidence,
}: CubePolygenicRiskPanelProps) {
  const [newDomain, setNewDomain] = useState<string>("CAD");
  const [newPercentile, setNewPercentile] = useState<number>(85);

  const compat = platformPrsCompatibility(request.assay.platform);
  const ancNote = ancestryPortabilityNote(response.dominant_ancestry);

  const prsCells = useMemo(
    () => response.cells.filter((c) => c.branch === "PRS_CALIBRATED"),
    [response.cells],
  );

  const handleAddOrUpdatePrs = () => {
    const filtered = request.prs_inputs.filter(
      (p) => p.domain.toUpperCase() !== newDomain.toUpperCase(),
    );
    onUpdatePrsInputs([
      ...filtered,
      {
        domain: newDomain,
        percentile: newPercentile,
      },
    ]);
  };

  const handleRemovePrs = (domain: string) => {
    onUpdatePrsInputs(
      request.prs_inputs.filter((p) => p.domain.toUpperCase() !== domain.toUpperCase()),
    );
  };

  const missingClinicalComplements: string[] = [];
  if (!request.patient.labs?.lpa_mg_dl) missingClinicalComplements.push("Lipoproteína(a)");
  if (!request.patient.labs?.prevent_10y_pct)
    missingClinicalComplements.push("Riesgo cardiovascular clínico (PREVENT %)");
  if (!request.patient.bmi && !request.patient.weight_kg)
    missingClinicalComplements.push("Peso / IMC");
  if (!request.patient.egfr) missingClinicalComplements.push("Función renal (eGFR)");

  return (
    <div className="space-y-5">
      {/* Vivid Educational Hero Banner */}
      <div className="rounded-3xl bg-gradient-to-r from-cyan-600 via-teal-600 to-indigo-600 p-5 text-white shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1.5">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-0.5 text-xs font-extrabold">
              <Activity className="h-3.5 w-3.5" />
              Módulo de Riesgo Poligénico (Acumulado)
            </span>
            <h2 className="text-lg font-extrabold sm:text-xl">
              ¿Qué es el Riesgo Poligénico y cómo usarlo según los datos genéticos que tienes hoy?
            </h2>
            <p className="max-w-3xl text-xs leading-relaxed text-white/95 sm:text-sm">
              A diferencia de una <strong>mutación rara única</strong> (un gran interruptor como
              BRCA1 o LDLR), el <strong>riesgo poligénico</strong> suma{" "}
              <strong>miles de pequeños empujones genéticos cotidianos</strong> repartidos por todo
              tu ADN. <strong>No es un diagnóstico ni una sentencia</strong>: es un modificador
              preventivo que solo cobra sentido cuando se combina con tu edad, tu ancestría y tus
              exámenes médicos actuales.
            </p>
          </div>
          <div className="rounded-2xl bg-white/15 px-3.5 py-2.5 text-xs backdrop-blur-xs">
            <p className="font-extrabold">Motor calibrado activo</p>
            <p className="text-[11px] text-white/90">{response.prs_engine_selected}</p>
            <p className="text-[10px] text-white/80">
              Ancestría dominante: {response.dominant_ancestry} · Margen honesto 90 %
            </p>
          </div>
        </div>
      </div>

      {/* Block 1: Can YOUR current genomic data compute Polygenic Risk? */}
      <section className="rounded-3xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5 space-y-4">
        <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
          <Scale className="h-5 w-5 text-cyan-600" />
          1. Según los datos genéticos que tienes cargados hoy: ¿se puede usar el Riesgo Poligénico?
        </h3>

        <div className="grid gap-3 md:grid-cols-2">
          {/* Technical Platform Compatibility */}
          <div className={`rounded-2xl border p-4 text-xs space-y-2 ${compat.cardCls}`}>
            <span
              className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${compat.badgeCls}`}
            >
              {compat.badge}
            </span>
            <p className="leading-relaxed text-slate-800">{compat.explanation}</p>
            <p className="rounded-xl bg-white/90 p-2.5 text-[11px] font-semibold text-slate-800 ring-1 ring-slate-200/80">
              <strong>En la práctica:</strong> {compat.whatToKnow}
            </p>
          </div>

          {/* Ancestry + Complementary Clinical Data Readiness */}
          <div className="space-y-2.5 text-xs">
            <div className={`rounded-2xl p-4 ring-1 ${ancNote.cls}`}>
              <p className="flex items-center gap-1.5 font-extrabold">
                <Compass className="h-4 w-4 shrink-0" />
                Cómo influye tu ancestría: {ancNote.label}
              </p>
              <p className="mt-1 leading-relaxed">{ancNote.detail}</p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-slate-50/80 p-3.5">
              <p className="font-extrabold text-slate-900">
                Datos clínicos necesarios para convertir el puntaje en un número real:
              </p>
              <p className="mt-1 text-[11px] text-slate-700">
                Edad actual: <strong>{request.patient.age} años</strong> · Sexo:{" "}
                <strong>{request.patient.sex === "F" ? "Femenino" : "Masculino"}</strong>
                {request.patient.labs?.prevent_10y_pct
                  ? ` · PREVENT 10a: ${request.patient.labs.prevent_10y_pct} %`
                  : ""}
                {request.patient.labs?.lpa_mg_dl
                  ? ` · Lp(a): ${request.patient.labs.lpa_mg_dl} mg/dL`
                  : ""}
                {request.patient.bmi ? ` · IMC: ${request.patient.bmi}` : ""}
              </p>
              {missingClinicalComplements.length > 0 && (
                <p className="mt-1.5 text-[11px] font-semibold text-amber-900">
                  Para máxima precisión puedes agregar arriba en{" "}
                  <em>«Tus Datos Clínicos y Ancestría»</em>:{" "}
                  {missingClinicalComplements.join(" · ")}.
                </p>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Block 2: Live Evaluated PRS Results + Interactive Percentile Explorer */}
      <section className="rounded-3xl border border-cyan-200 bg-white p-4 shadow-2xs sm:p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
            <Sparkles className="h-5 w-5 text-teal-600" />
            2. Tus Puntajes Poligénicos evaluados hoy ({prsCells.length})
          </h3>
          <span className="rounded-full bg-cyan-50 px-3 py-0.5 text-[11px] font-bold text-cyan-900 ring-1 ring-cyan-200">
            Calibrados con riesgo absoluto + banda de incertidumbre 90 %
          </span>
        </div>

        {prsCells.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
            <p className="font-extrabold text-slate-900">
              No hay puntajes poligénicos cargados en esta consulta todavía.
            </p>
            <p className="mt-1">
              Los archivos de texto crudo sin imputación no traen el percentil calculado
              automáticamente; si ya cuentas con un percentil de un estudio validado (o quieres ver
              cómo se interpreta en tu edad y ancestría), agrégalo abajo con el simulador.
            </p>
          </div>
        ) : (
          <div className="space-y-3.5">
            {prsCells.map((cell) => {
              const meta = DOMAIN_META_MAP.get(cell.gene_or_domain.toUpperCase());
              const badge = prsCellStatusBadge(cell);
              const BadgeIcon = badge.icon;
              const absRisk = cell.meaning_block.absolute_risk_pct;
              const withAction = cell.meaning_block.with_action_risk_pct;
              const ci = cell.meaning_block.uncertainty_ci_90_pct;
              const matchedInput = request.prs_inputs.find(
                (p) => p.domain.toUpperCase() === cell.gene_or_domain.toUpperCase(),
              );

              return (
                <article
                  key={cell.cell_id}
                  className="rounded-2xl border border-slate-200 bg-gradient-to-br from-white via-cyan-50/20 to-slate-50/70 p-4 space-y-3 text-xs"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h4 className="text-sm font-extrabold text-slate-900 sm:text-base">
                          {meta?.plainTitle || cell.gene_or_domain}
                        </h4>
                        {matchedInput && (
                          <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-extrabold text-indigo-950">
                            Percentil {Math.round(matchedInput.percentile)}
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        {meta?.evidenceBadge || "Dominio poligénico evaluado por el Cubo v3.2"}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${badge.cls}`}
                      >
                        <BadgeIcon className="h-3.5 w-3.5" />
                        {badge.text}
                      </span>
                      {matchedInput && (
                        <button
                          type="button"
                          onClick={() => handleRemovePrs(cell.gene_or_domain)}
                          aria-label={`Quitar puntaje ${cell.gene_or_domain}`}
                          className="rounded-lg p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Absolute Risk + 90% CI + Action Benefit Visual Bar */}
                  {absRisk !== null && absRisk !== undefined && (
                    <div className="grid gap-2.5 sm:grid-cols-3 rounded-xl bg-white p-3 ring-1 ring-cyan-200/80">
                      <div>
                        <p className="text-[10px] font-extrabold uppercase text-slate-500">
                          Riesgo absoluto estimado
                        </p>
                        <p className="mt-0.5 text-xl font-black text-slate-900">{absRisk} %</p>
                        {ci && ci.length === 2 && (
                          <p className="text-[11px] text-slate-600">
                            Margen honesto 90 %: <strong>{ci[0]} % – {ci[1]} %</strong>
                          </p>
                        )}
                      </div>
                      <div>
                        <p className="text-[10px] font-extrabold uppercase text-emerald-700">
                          Con prevención y hábitos activos
                        </p>
                        <p className="mt-0.5 text-xl font-black text-emerald-700">
                          {withAction !== null && withAction !== undefined ? `${withAction} %` : "—"}
                        </p>
                        {withAction !== null && withAction !== undefined && (
                          <p className="text-[11px] text-emerald-900">
                            Baja aprox. <strong>{Math.max(0, Number((absRisk - withAction).toFixed(1)))} puntos</strong> de riesgo real
                          </p>
                        )}
                      </div>
                      <div>
                        <p className="text-[10px] font-extrabold uppercase text-teal-800">
                          En 100 personas como tú
                        </p>
                        <p className="mt-1 font-semibold leading-snug text-slate-800">
                          Unas <strong>{Math.max(1, 100 - Math.round(absRisk))}</strong> de cada 100{" "}
                          <strong>NO</strong> presentarán este evento.
                        </p>
                      </div>
                    </div>
                  )}

                  {/* Plain Explanation of Current Verdict */}
                  <p className="leading-relaxed text-slate-800">
                    {cell.meaning_block.what_it_means_yes}
                  </p>

                  {/* Unmistakable DO vs DO NOT + Direct Clinical Tiebreaker */}
                  <div className="grid gap-2.5 md:grid-cols-2">
                    <div className="rounded-xl bg-emerald-50/70 p-3 ring-1 ring-emerald-200">
                      <p className="flex items-center gap-1.5 font-extrabold text-emerald-950">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                        Cómo usarlo a tu favor hoy
                      </p>
                      <p className="mt-1 leading-relaxed text-slate-800">
                        {meta?.doYesPlain || cell.meaning_block.relevance_now_vs_future}
                      </p>
                      <p className="mt-1.5 text-[11px] font-bold text-teal-900">
                        Análisis clínico directo que desempata:{" "}
                        {meta?.tiebreakerPlain || cell.next_exam_recommendation.title}
                      </p>
                    </div>
                    <div className="rounded-xl bg-rose-50/60 p-3 ring-1 ring-rose-200">
                      <p className="flex items-center gap-1.5 font-extrabold text-rose-950">
                        <XCircle className="h-3.5 w-3.5 text-rose-600" />
                        Qué NO significa ni debes hacer
                      </p>
                      <p className="mt-1 leading-relaxed text-slate-800">
                        {cell.meaning_block.what_it_does_not_mean_no}
                      </p>
                      {meta?.doNotPlain && (
                        <p className="mt-1 text-[11px] font-semibold text-rose-900">
                          {meta.doNotPlain}
                        </p>
                      )}
                    </div>
                  </div>

                  {onInspectFeatureEvidence && (
                    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/70 pt-2.5">
                      <span className="text-[10px] font-semibold text-slate-500">
                        Ubicación en la Jerarquía del Cubo: Grado B · Modificador Calibrado
                      </span>
                      <button
                        type="button"
                        onClick={() => onInspectFeatureEvidence(cell.gene_or_domain)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-50 px-3 py-1.5 text-[11px] font-extrabold text-indigo-900 ring-1 ring-indigo-200 transition hover:bg-indigo-100"
                      >
                        <BookOpen className="h-3.5 w-3.5 text-indigo-600" />
                        Ver evidencia y jerarquía de este puntaje →
                      </button>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}

        {/* Interactive PRS Percentile Adder / Simulator */}
        <div className="rounded-2xl border border-indigo-200 bg-indigo-50/50 p-4 space-y-2.5 text-xs">
          <p className="flex items-center gap-1.5 font-extrabold text-indigo-950">
            <PlusCircle className="h-4 w-4 text-indigo-600" />
            ¿Tienes un percentil poligénico de un reporte o quieres explorar cómo cambia con tu edad y ancestría?
          </p>
          <div className="grid gap-2.5 sm:grid-cols-[1.4fr_1fr_auto] sm:items-end">
            <label className="block">
              <span className="font-bold text-slate-700">Enfermedad con evidencia poligénica</span>
              <select
                value={newDomain}
                onChange={(e) => setNewDomain(e.target.value)}
                className="mt-1 w-full rounded-xl border border-indigo-200 bg-white px-2.5 py-2 text-xs font-semibold text-slate-900"
              >
                {VALIDATED_PRS_DOMAINS.map((d) => (
                  <option key={d.domain} value={d.domain}>
                    {d.plainTitle} ({d.domain})
                  </option>
                ))}
              </select>
            </label>
            <label className="block">
              <span className="font-bold text-slate-700">
                Percentil del reporte: <strong>p{newPercentile}</strong>{" "}
                <span className="font-normal text-slate-500">
                  ({newPercentile >= 90 ? "alto" : newPercentile <= 20 ? "bajo" : "intermedio"})
                </span>
              </span>
              <input
                type="range"
                min={5}
                max={99}
                value={newPercentile}
                onChange={(e) => setNewPercentile(Number(e.target.value))}
                className="mt-2 w-full accent-indigo-600"
              />
            </label>
            <button
              type="button"
              onClick={handleAddOrUpdatePrs}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-extrabold text-white shadow-2xs hover:bg-indigo-700"
            >
              Calcular en el Cubo
            </button>
          </div>
          <p className="text-[11px] text-slate-600">
            El Cubo aplicará automáticamente tu edad ({request.patient.age} a.), tu sexo (
            {request.patient.sex === "F" ? "Femenino" : "Masculino"}), tu ancestría (
            {response.dominant_ancestry}), tus diagnósticos y los límites de tu prueba actual.
          </p>
        </div>
      </section>

      {/* Block 3: The 4 Golden Rules for Using Polygenic Risk Safely */}
      <section className="rounded-3xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5 space-y-3">
        <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
          <HelpCircle className="h-5 w-5 text-indigo-600" />
          3. Las 4 Reglas de Oro para entender y usar el Riesgo Poligénico sin errores
        </h3>
        <div className="grid gap-3 sm:grid-cols-2 text-xs">
          <div className="rounded-2xl border border-teal-200 bg-teal-50/50 p-3.5 space-y-1">
            <p className="font-extrabold text-teal-950">
              1. El ADN solo NO decide — siempre se suma a tu clínica
            </p>
            <p className="leading-relaxed text-slate-700">
              Un puntaje poligénico aislado dice poco. Combinado con tu edad, colesterol,
              Lipoproteína(a), densidad mamaria o calcio coronario ayuda a decidir cuándo adelantar
              un chequeo o reforzar prevención.
            </p>
          </div>
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-3.5 space-y-1">
            <p className="font-extrabold text-emerald-950">
              2. Riesgo poligénico alto = mayor recompensa al cuidarte
            </p>
            <p className="leading-relaxed text-slate-700">
              Cuanto más alto es tu riesgo de partida, más eventos reales evitas al sostener
              hábitos comprobados (ejercicio, presión arterial, cero tabaco, alimentación) y los
              controles médicos adecuados.
            </p>
          </div>
          <div className="rounded-2xl border border-amber-200 bg-amber-50/50 p-3.5 space-y-1">
            <p className="font-extrabold text-amber-950">
              3. Puntaje bajo NO es escudo ni reemplaza mutaciones raras
            </p>
            <p className="leading-relaxed text-slate-700">
              Cerca del 30 % de las personas con mutaciones hereditarias graves (como BRCA1/2 o
              LDLR) tienen un puntaje poligénico bajo o normal. Nunca dejes mamografías, colonoscopías
              ni medicamentos recetados por un percentil bajo.
            </p>
          </div>
          <div className="rounded-2xl border border-rose-200 bg-rose-50/50 p-3.5 space-y-1">
            <p className="font-extrabold text-rose-950">
              4. Si ya tienes la enfermedad diagnosticada, el PRS deja de aplicar
            </p>
            <p className="leading-relaxed text-slate-700">
              Estos puntajes estiman probabilidad antes de enfermar. Si ya tienes diagnóstico
              confirmado (por ej. infarto previo o diabetes), el cuidado se guía por metas clínicas
              y farmacogenética, no por un puntaje inicial.
            </p>
          </div>
        </div>
      </section>

      {/* Block 4: Evidence Map — What PRS ARE Valid vs Pilot vs Blocked */}
      <section className="rounded-3xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5 space-y-3">
        <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 sm:text-base">
          <Info className="h-5 w-5 text-cyan-600" />
          4. Qué enfermedades SÍ tienen respaldo poligénico hoy (y cuáles bloqueamos)
        </h3>
        <div className="grid gap-3 md:grid-cols-3 text-xs">
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-3.5 space-y-1.5">
            <span className="inline-block rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-extrabold text-emerald-950">
              Activos en el Cubo (6 dominios)
            </span>
            <ul className="space-y-1 text-slate-800">
              {VALIDATED_PRS_DOMAINS.map((d) => (
                <li key={d.domain} className="flex items-start gap-1.5">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  <span>
                    <strong>{d.plainTitle}</strong>
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-2xl border border-sky-200 bg-sky-50/50 p-3.5 space-y-1.5">
            <span className="inline-block rounded-full bg-sky-100 px-2.5 py-0.5 text-[10px] font-extrabold text-sky-950">
              En piloto clínico / validación (eMERGE IV)
            </span>
            <ul className="space-y-1 text-slate-700">
              <li>• <strong>Cáncer colorrectal:</strong> prometedor, esperando validación multi-ancestría completa.</li>
              <li>• <strong>Diabetes tipo 1:</strong> útil solo en niños/familiares junto a autoanticuerpos.</li>
              <li>• <strong>Asma, hipercolesterolemia poligénica y obesidad:</strong> en estudio piloto (hoy la clínica y el perfil lipídico directo los superan).</li>
            </ul>
          </div>

          <div className="rounded-2xl border border-rose-200 bg-rose-50/60 p-3.5 space-y-1.5">
            <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-0.5 text-[10px] font-extrabold text-rose-950">
              <ShieldAlert className="h-3 w-3" />
              Bloqueados por falta de validez clínica
            </span>
            <ul className="space-y-1 text-rose-950">
              <li>✕ <strong>Depresión y esquizofrenia:</strong> poder predictivo individual bajísimo (rechazado por ISPG).</li>
              <li>✕ <strong>Alzheimer poligénico (no-APOE):</strong> solo investigación.</li>
              <li>✕ <strong>Personalidad, inteligencia o peso por dieta ADN:</strong> sin utilidad clínica.</li>
              <li>✕ <strong>Selección de embriones por PRS (PGT-P):</strong> rechazado expresamente por ACMG e ISPG.</li>
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}
