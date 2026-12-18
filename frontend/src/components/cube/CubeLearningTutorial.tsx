"use client";

import { useState } from "react";
import {
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  GraduationCap,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";

interface CubeLearningTutorialProps {
  onClose: () => void;
}

const TUTORIAL_STEPS = [
  {
    badge: "Paso 1 de 5 · Tu prueba",
    title: "¿Qué tipo de examen tienes y cuánto logra leer de tu ADN?",
    color: "from-teal-600 to-emerald-600",
    analogy: "Imagina que tu ADN es una enciclopedia de 3.000 millones de letras:",
    bullets: [
      "Prueba comercial casera (tellmeGen, 23andMe, Ancestry): lee solo ~1 letra fija por página (son buenas para variantes comunes, pero ciegas a más del 85 % de mutaciones raras y a genes complejos).",
      "Panel clínico acreditado o prueba dirigida (Sanger): lee con lupa y certificación médica los capítulos clave o 1 palabra exacta para confirmar o descartar una sospecha.",
      "Exoma completo: lee únicamente las páginas que fabrican proteínas (muy útil en síndromes raros, pero ciego a varios genes de medicamentos y puntajes acumulados).",
      "Genoma completo (30x): lee casi todo el libro de principio a fin, permitiendo ver medicamentos, genes hereditarios y riesgo acumulado en un solo estudio.",
    ],
    takeaway:
      "Por eso el Cubo siempre te dirá si un hallazgo es comparable o si tu técnica simplemente no pudo leer esa parte del libro.",
  },
  {
    badge: "Paso 2 de 5 · Credibilidad",
    title: "Cómo leer los colores de confianza (sin caer en sustos ni falsa tranquilidad)",
    color: "from-amber-500 to-orange-600",
    analogy: "Un resultado positivo y uno negativo NO valen lo mismo según el tipo de prueba:",
    bullets: [
      "Verde (Confirmado en laboratorio médico acreditado): dato confiable para tomar decisiones junto con tu médico y guardarlo en tus antecedentes.",
      "Ámbar / Naranja (Orientativo pendiente de confirmación): si viene de un chip casero en una variante común sirve para prevenir hoy; si es una variante rara (como BRCA1 en un chip), entre 84 y 96 de cada 100 veces es un error técnico del chip — jamás operes ni cambies un tratamiento grave sin confirmar antes.",
      "Punto ciego (No medido por tu prueba): significa 'mi prueba no tiene ojos para leer esto'. Un negativo en un chip casero NO es luz verde médica.",
      "En pausa científica (variante incierta): la ciencia aún no sabe si esa variante importa; más del 75–85 % terminan siendo inofensivas. Hoy no cambia nada y solo se revisa en 12 meses.",
    ],
    takeaway:
      "Conocer las limitaciones de tu prueba te protege tanto del pánico innecesario como de confiar en un falso negativo.",
  },
  {
    badge: "Paso 3 de 5 · Números claros",
    title: "Cómo entender el gráfico de 100 personas y la banda de incertidumbre",
    color: "from-sky-600 to-indigo-600",
    analogy: "Decir 'tienes el doble de riesgo' asusta pero no explica casi nada. En medicina usamos grupos de 100 personas:",
    bullets: [
      "Puntos grises (la mayoría): personas con tu mismo perfil que NO presentarán el evento.",
      "Puntos verdes: cuántas personas de cada 100 evitan el problema al sostener hábitos comprobados o prevención médica activa.",
      "Puntos ámbar: riesgo que permanece incluso con prevención (y que te ayuda a decidir con tu médico qué controles periódicos hacer).",
      "Banda de incertidumbre (90 %): la ciencia nunca da un número mágico exacto; cuando el rango cruza un umbral médico, el Cubo te sugiere un análisis directo (colesterol, calcio coronario, ecografía o examen de orina) que sí da una respuesta precisa.",
    ],
    takeaway:
      "Tus genes NO son una sentencia: cuanto mayor es el riesgo de partida, mayor es el beneficio real que ganas al cuidar tus hábitos y controles.",
  },
  {
    badge: "Paso 4 de 5 · Evidencia vs. Marketing",
    title: "Por qué descartamos ciertos marcadores y por qué importan tu edad, análisis y ancestría",
    color: "from-violet-600 to-purple-600",
    analogy: "Muchas páginas venden 'dietas por ADN' o listas de 200 rasgos para justificar suscripciones:",
    bullets: [
      "Ruido descartado: marcadores como MTHFR, ACTN3 (deporte), 'dieta baja en grasas vs. carbohidratos por ADN' o puntajes de depresión fueron refutados por ensayos clínicos y sociedades médicas. Los aislamos para que no gastes dinero en suplementos ni repitas pruebas inútiles.",
      "¿Por qué pedimos tu peso, colesterol, Lipoproteína(a), ferritina o historia familiar? Porque el ADN solo es una pieza: un riesgo cardíaco o mamario real solo se calcula bien combinando tu genética con tu edad, tu ancestría y tus exámenes actuales.",
      "¿Tu test puede estimar la ancestría? Un genoma completo o chip casero con cientos de miles de variantes sí estima tu mezcla genética (ej. 55 % latinoamericana, 40 % europea, 5 % africana); un panel clínico pequeño de pocos genes no trae suficientes marcadores, por eso te permitimos ajustar tus porcentajes manualmente.",
    ],
    takeaway:
      "En la pestaña 'Evidencia y Cobertura' puedes ver exactamente de qué guía médica sale cada recomendación.",
  },
  {
    badge: "Paso 5 de 5 · Tu día a día",
    title: "Cómo aprovechar esta información en la farmacia y con tu médico",
    color: "from-emerald-600 to-teal-700",
    analogy: "El ADN no cambia, pero se vuelve valiosísimo en momentos puntuales de tu vida:",
    bullets: [
      "Antes de comprar un remedio o iniciar una receta: usa la sección 'Pregunta antes de comprar o tomar' para revisar analgésicos, antiácidos, estatinas, anticoagulantes o suplementos.",
      "Cuando un médico te pregunte por tus antecedentes: abre 'Mis Antecedentes Genéticos y Preguntas para tu Médico' y lleva la lista clara (separando lo confirmado de lo pendiente).",
      "En consulta de 10 minutos: cambia a la pestaña 'Resumen para tu Médico (90 s)' para que tu doctor vea en 1 página qué revisar hoy, qué examen exacto pedir y qué evitar.",
      "En urgencias o viajes sin internet: guarda el código QR de tu 'Pasaporte Genómico' (funciona 100 % sin conexión y no guarda tu nombre ni documento).",
    ],
    takeaway:
      "Recuerda siempre: nunca suspendas un medicamento recetado por cuenta propia — usa esta herramienta para conversar mejor informado con tu profesional de salud.",
  },
];

export function CubeLearningTutorial({ onClose }: CubeLearningTutorialProps) {
  const [stepIdx, setStepIdx] = useState(0);
  const step = TUTORIAL_STEPS[stepIdx];

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Tutorial interactivo para leer tus datos genéticos y la evidencia"
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-xs"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-3xl bg-white shadow-2xl"
      >
        {/* Vivid Gradient Header */}
        <div className={`bg-gradient-to-r ${step.color} p-5 text-white`}>
          <div className="flex items-start justify-between gap-3">
            <div className="space-y-1">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-0.5 text-xs font-extrabold backdrop-blur-xs">
                <GraduationCap className="h-3.5 w-3.5" />
                {step.badge}
              </span>
              <h2 className="text-lg font-extrabold leading-snug sm:text-xl">{step.title}</h2>
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar tutorial"
              className="rounded-xl bg-white/20 p-1.5 text-white transition hover:bg-white/30"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Step Dots */}
          <div className="mt-4 flex gap-1.5">
            {TUTORIAL_STEPS.map((_, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => setStepIdx(idx)}
                aria-label={`Ir al paso ${idx + 1}`}
                className={`h-2 flex-1 rounded-full transition ${
                  idx === stepIdx ? "bg-white" : idx < stepIdx ? "bg-white/60" : "bg-white/25"
                }`}
              />
            ))}
          </div>
        </div>

        {/* Body */}
        <div className="space-y-4 p-5 text-sm text-slate-800">
          <p className="flex items-center gap-2 rounded-2xl bg-slate-50 p-3.5 font-bold text-slate-900 ring-1 ring-slate-200">
            <BookOpen className="h-5 w-5 shrink-0 text-teal-600" />
            {step.analogy}
          </p>

          <ul className="space-y-2.5">
            {step.bullets.map((b, i) => (
              <li
                key={i}
                className="flex items-start gap-2.5 rounded-xl bg-white p-3 text-xs leading-relaxed text-slate-700 ring-1 ring-slate-200/80 sm:text-sm"
              >
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                <span>{b}</span>
              </li>
            ))}
          </ul>

          <div className="flex items-start gap-2 rounded-2xl bg-emerald-50 p-3.5 text-xs font-semibold text-emerald-950 ring-1 ring-emerald-200">
            <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
            <span>{step.takeaway}</span>
          </div>

          {/* Navigation Footer */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
            <button
              type="button"
              disabled={stepIdx === 0}
              onClick={() => setStepIdx((s) => Math.max(0, s - 1))}
              className="inline-flex items-center gap-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" />
              Anterior
            </button>

            <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
              <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
              Guía educativa basada en ciencia abierta
            </span>

            {stepIdx < TUTORIAL_STEPS.length - 1 ? (
              <button
                type="button"
                onClick={() => setStepIdx((s) => Math.min(TUTORIAL_STEPS.length - 1, s + 1))}
                className="inline-flex items-center gap-1 rounded-xl bg-teal-600 px-4 py-2 text-xs font-extrabold text-white shadow-xs hover:bg-teal-700"
              >
                Siguiente paso
                <ChevronRight className="h-4 w-4" />
              </button>
            ) : (
              <button
                type="button"
                onClick={onClose}
                className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-extrabold text-white shadow-xs hover:bg-emerald-700"
              >
                ¡Entendido, ir a mis resultados!
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
