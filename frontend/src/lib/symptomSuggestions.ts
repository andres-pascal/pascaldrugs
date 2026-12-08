/** Everyday Spanish & LATAM symptom suggestions for non-nocebo type-ahead autocomplete.
 *  Strictly shown ONLY after the user begins typing (>=2 characters), never as a scary wall upfront.
 */

export interface SymptomSuggestionItem {
  label: string;
  keywords: string[];
  structuredCode?: string;
}

export const EVERYDAY_SYMPTOM_SUGGESTIONS: SymptomSuggestionItem[] = [
  // Structured observed_symptoms codes (when available, can toggle structured correlation directly)
  { label: "Mareo o sensación de desmayo al levantarme", keywords: ["mareo", "vertigo", "desmayo", "inestabilidad", "hipotension"], structuredCode: "dizziness_falls" },
  { label: "Sueño excesivo o cansancio todo el día", keywords: ["sueno", "somnolencia", "dormido", "resaca", "fatiga", "cansancio"], structuredCode: "excessive_sedation" },
  { label: "Dolor o debilidad muscular (piernas / muslos)", keywords: ["dolor muscular", "musculos", "calambres", "miopatia", "piernas", "debilidad"], structuredCode: "muscle_pain" },
  { label: "Sangrado de encías, nariz o moretones fáciles", keywords: ["sangrado", "moretones", "hematomas", "encias", "nariz", "hemorragia"], structuredCode: "bleeding_bruising" },
  { label: "Ardor, acidez o dolor de estómago", keywords: ["acidez", "ardor", "estomago", "gastritis", "reflujo", "epigastrio", "boca del estomago"], structuredCode: "gi_upset" },
  { label: "Náuseas o vómitos", keywords: ["nauseas", "vomitos", "asco", "revuelto"], structuredCode: "gi_upset" },
  { label: "Diarrea o heces muy blandas", keywords: ["diarrea", "flojera", "deposiciones", "evacuaciones"], structuredCode: "diarrhea" },
  { label: "Estreñimiento (varios días sin ir al baño)", keywords: ["estrenimiento", "constipacion", "trancado", "sin ir al bano", "sin defecar"], structuredCode: "constipation" },
  { label: "Boca seca persistente", keywords: ["boca seca", "sequedad", "saliva", "sed"], structuredCode: "dry_mouth_blurry" },
  { label: "Confusión, olvidos nuevos o desorientación", keywords: ["confusion", "desorientado", "olvidos", "delirio", "raro"], structuredCode: "confusion_delirium" },
  { label: "Palpitaciones o corazón acelerado / irregular", keywords: ["palpitaciones", "taquicardia", "corazon acelerado", "latidos", "arritmia"], structuredCode: "palpitations_syncope" },
  { label: "Erupción en la piel, ronchas o picazón", keywords: ["erupcion", "rash", "ronchas", "picazon", "picor", "alergia", "sarpullido", "manchas"], structuredCode: "rash_allergy" },
  { label: "Hinchazón de pies, tobillos o piernas", keywords: ["hinchazon", "edema", "tobillos", "pies hinchados", "piernas hinchadas"], structuredCode: "swelling_edema" },
  { label: "Tos seca persistente", keywords: ["tos", "tos seca", "carraspera"], structuredCode: "dry_cough" },

  // Expanded everyday passive ADR symptoms (45+ additional terms matching passive_adr_matcher.py)
  { label: "Fiebre con dolor de garganta o llagas en la boca", keywords: ["fiebre", "garganta", "llagas", "aftas", "placas", "amigdalas", "escalofrios"] },
  { label: "Hinchazón de labios, párpados o lengua", keywords: ["labios hinchados", "lengua hinchada", "angioedema", "cara hinchada", "parpados"] },
  { label: "Falta de aire o silbidos en el pecho", keywords: ["falta de aire", "ahogo", "disnea", "silba el pecho", "sibilancias", "asma", "pecho apretado"] },
  { label: "Dolor u opresión en el pecho", keywords: ["dolor de pecho", "opresion", "torax", "angina"] },
  { label: "Heces negras como alquitrán o sangre en las heces", keywords: ["heces negras", "melena", "sangre heces", "popo negro", "caca negra"] },
  { label: "Orina oscura (color té o Coca-Cola) o con sangre", keywords: ["orina oscura", "orina cafe", "orina roja", "pipi oscuro", "hematuria"] },
  { label: "Orina de color naranja o amarillo brillante", keywords: ["orina naranja", "orina anaranjada", "pipi naranja"] },
  { label: "Piel u ojos amarillos (ictericia)", keywords: ["piel amarilla", "ojos amarillos", "ictericia", "higado"] },
  { label: "Pulso muy lento (menos de 50 latidos por minuto)", keywords: ["pulso lento", "bradicardia", "latidos bajos", "corazon lento"] },
  { label: "Sudoración fría, temblor o bajada de azúcar", keywords: ["hipoglucemia", "azucar baja", "sudoracion fria", "temblor", "bajada de azucar"] },
  { label: "Temblor en las manos", keywords: ["temblor", "tiemblan las manos", "temblores", "parkinsonismo"] },
  { label: "Inquietud motora (no puedo quedarme quieto / acatisia)", keywords: ["inquietud", "acatisia", "piernas inquietas", "no puedo quedarme quieto", "desespero"] },
  { label: "Rigidez muscular o movimientos involuntarios", keywords: ["rigidez", "espasmos", "distonia", "movimientos involuntarios", "tieso"] },
  { label: "Insomnio o dificultad para dormir", keywords: ["insomnio", "no puedo dormir", "desvelado", "pesadillas"] },
  { label: "Dolor de cabeza (cefalea)", keywords: ["dolor de cabeza", "cefalea", "jaqueca", "migrana"] },
  { label: "Visión borrosa o ver lucecitas / destellos", keywords: ["vision borrosa", "veo borroso", "lucecitas", "destellos", "vista"] },
  { label: "Dificultad para orinar o retención de orina", keywords: ["no puedo orinar", "retencion urinaria", "chorro debil", "poca orina"] },
  { label: "Orinar con demasiada frecuencia o ardor al orinar", keywords: ["mucho pipi", "orinar seguido", "ardor al orinar", "infeccion urinaria"] },
  { label: "Sabor metálico o amargo en la boca", keywords: ["sabor metalico", "sabor amargo", "boca amarga", "gusto raro"] },
  { label: "Dolor o hinchazón en el tendón de Aquiles / talón", keywords: ["tendon", "aquiles", "talon", "tendinitis"] },
  { label: "Calambres nocturnos en pantorrillas o piernas", keywords: ["calambres", "pantorrillas", "potasio bajo", "magnesio"] },
  { label: "Hormigueo o adormecimiento en manos o pies", keywords: ["hormigueo", "adormecimiento", "neuropatia", "pies dormidos", "manos dormidas"] },
  { label: "Zumbido en los oídos (tinnitus)", keywords: ["zumbido", "oidos", "tinnitus", "pitido"] },
  { label: "Bochornos, calor súbito o enrojecimiento facial", keywords: ["bochornos", "calor", "rubor", "cara roja", "sofocos"] },
  { label: "Nerviosismo, ansiedad o agitación", keywords: ["nerviosismo", "ansiedad", "agitacion", "intranquilidad", "palpitando"] },
  { label: "Subida de presión arterial", keywords: ["presion alta", "tension alta", "hipertension"] },
  { label: "Bajada de presión arterial", keywords: ["presion baja", "tension baja", "hipotension"] },
  { label: "Aumento de peso o apetito marcado", keywords: ["aumento de peso", "subi de peso", "hambre", "apetito"] },
  { label: "Pérdida de apetito o saciedad muy rápida", keywords: ["sin apetito", "no tengo hambre", "saciedad", "lleno rapido"] },
  { label: "Hinchazón de cara o manos en el embarazo", keywords: ["cara hinchada", "manos hinchadas", "embarazo", "preeclampsia"] },
  { label: "Dolor en una sola pierna con hinchazón y calor", keywords: ["trombosis", "pierna hinchada", "pantorrilla hinchada", "coagulo"] },
  { label: "Sensibilidad al sol o quemadura solar fácil", keywords: ["sol", "fotosensibilidad", "quemadura", "manchas por el sol"] },
  { label: "Caída de cabello", keywords: ["cabello", "pelo", "alopecia", "se me cae el pelo"] },
  { label: "Disminución del deseo sexual o disfunción eréctil", keywords: ["deseo sexual", "libido", "ereccion", "sexual", "eyaculacion"] },
  { label: "Dolor articular intenso (gota / dedo gordo del pie)", keywords: ["gota", "dedo gordo", "articulacion", "acido urico"] },
  { label: "Llagas o placas blancas en la boca (candidiasis)", keywords: ["placas blancas", "hongos boca", "candidiasis", "aftas", "llagas"] },
  { label: "Agitación, sudoración intensa y temblor (posible exceso serotoninérgico)", keywords: ["sudoracion intensa", "serotonina", "escalofrios", "agitado"] },
  { label: "Debilidad extrema, náuseas y mareo al suspender corticoide", keywords: ["debilidad extrema", "corticoide", "crisis suprarrenal", "addison"] },
];

function stripAccents(str: string): string {
  return str
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}

/** Return matching symptom suggestions ONLY once the user has typed >=2 characters. */
export function filterSymptomSuggestions(
  query: string,
  limit = 6,
): SymptomSuggestionItem[] {
  const norm = stripAccents(query);
  if (norm.length < 2) return [];
  const tokens = norm.split(/\s+/).filter((t) => t.length >= 2);
  if (tokens.length === 0) return [];

  const scored: { item: SymptomSuggestionItem; score: number }[] = [];
  for (const item of EVERYDAY_SYMPTOM_SUGGESTIONS) {
    const labelNorm = stripAccents(item.label);
    const kwNorm = item.keywords.map(stripAccents);
    let score = 999;

    if (labelNorm.startsWith(norm) || kwNorm.some((k) => k.startsWith(norm))) {
      score = 1;
    } else if (labelNorm.includes(norm) || kwNorm.some((k) => k.includes(norm))) {
      score = 2;
    } else if (tokens.every((t) => labelNorm.includes(t) || kwNorm.some((k) => k.includes(t)))) {
      score = 3;
    }

    if (score < 999) {
      scored.push({ item, score });
    }
  }

  scored.sort((a, b) => a.score - b.score || a.item.label.localeCompare(b.item.label));
  return scored.slice(0, limit).map((s) => s.item);
}
