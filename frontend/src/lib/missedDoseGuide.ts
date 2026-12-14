/** Bibliographic No-SaMD "What if I missed a dose?" reference rules by therapeutic group (FDA/AEMPS/EMA leaflets). */

export interface MissedDoseAdvice {
  group_label_es: string;
  urgency_tone: "critical" | "caution" | "standard";
  short_rule_es: string;
  never_double_note_es: string;
  when_to_call_md_es: string;
}

const DOAC_INNS = new Set(["apixaban", "rivaroxaban", "dabigatran", "edoxaban"]);
const VKA_INNS = new Set(["warfarin", "acenocoumarol"]);
const RETITRATION_ALERT_INNS = new Set(["clozapine", "lamotrigine"]);
const INSULIN_SULFONYLUREA_INNS = new Set([
  "insulin",
  "insulin glargine",
  "insulin lispro",
  "insulin aspart",
  "glibenclamide",
  "gliclazide",
  "glimepiride",
  "repaglinide",
]);
const CONTRACEPTIVE_INNS = new Set([
  "ethinylestradiol",
  "levonorgestrel",
  "desogestrel",
  "drospirenone",
  "norethisterone",
  "medroxyprogesterone",
]);
const ANTIBIOTIC_INNS = new Set([
  "amoxicillin",
  "clavulanic acid",
  "azithromycin",
  "clarithromycin",
  "erythromycin",
  "cephalexin",
  "cefadroxil",
  "cefuroxime",
  "ciprofloxacin",
  "levofloxacin",
  "moxifloxacin",
  "doxycycline",
  "tetracycline",
  "metronidazole",
  "nitrofurantoin",
  "clindamycin",
  "sulfamethoxazole",
  "trimethoprim",
  "rifampin",
  "isoniazid",
]);
const TRANSPLANT_IMMUNO_INNS = new Set(["tacrolimus", "cyclosporine", "mycophenolate", "sirolimus", "everolimus"]);

export function getMissedDoseAdvice(innEn: string, isWeekly = false): MissedDoseAdvice {
  const key = innEn.toLowerCase().trim();

  if (RETITRATION_ALERT_INNS.has(key)) {
    return {
      group_label_es: "Alerta de retitulación (>48 h)",
      urgency_tone: "critical",
      short_rule_es:
        "Si olvidaste solo 1 toma y faltan varias horas para la siguiente, tómala al recordarlo. Si llevas más de 48 horas (clozapina) o 3–5 días (lamotrigina) sin tomarla, NO reinicies tu dosis habitual sin indicación médica.",
      never_double_note_es: "Nunca dupliques la dosis para compensar.",
      when_to_call_md_es:
        "Contacta a tu médico antes de retomar si pasaron ≥48 h seguidas sin tomas (puede requerir reinicio gradual por seguridad).",
    };
  }

  if (key === "methotrexate") {
    return {
      group_label_es: "Pauta semanal estricta (Metotrexato)",
      urgency_tone: "critical",
      short_rule_es:
        "Si el olvido es de 1 a 2 días respecto a tu día fijo semanal, muchos prospectos permiten tomarla y retomar tu día habitual la semana siguiente; si pasaron ≥3 días, espera a tu próximo día fijo.",
      never_double_note_es: "NUNCA tomes metotrexato dos días seguidos ni dupliques la dosis semanal (riesgo grave).",
      when_to_call_md_es: "Confirma siempre con tu reumatólogo o farmacia ante olvidos repetidos o duda sobre el día.",
    };
  }

  if (key === "semaglutide" || key === "tirzepatide" || key === "dulaglutide") {
    return {
      group_label_es: "Inyectable semanal (GLP-1 / GIP)",
      urgency_tone: "caution",
      short_rule_es:
        "Según ficha técnica habitual de pluma semanal: en semaglutida (Ozempic/Wegovy) suele admitirse aplicar la dosis olvidada dentro de los 5 días siguientes (4 días en tirzepatida); si falta menos para la próxima dosis, omítela y sigue tu día habitual.",
      never_double_note_es: "Nunca apliques dos dosis con menos de 48–72 horas de separación.",
      when_to_call_md_es:
        "Si omitiste 2 o más semanas seguidas, consulta a tu médico antes de reiniciar para evitar náuseas intensas.",
    };
  }

  if (key === "alendronate" || key === "risedronate") {
    return {
      group_label_es: "Bifosfonato semanal en ayunas",
      urgency_tone: "caution",
      short_rule_es:
        "Si olvidaste tu comprimido semanal, tómalo a la mañana siguiente en ayunas solo con agua (esperando 30 min erguido) y luego vuelve a tu día fijo de siempre.",
      never_double_note_es: "Nunca tomes dos comprimidos en el mismo día.",
      when_to_call_md_es: "Consulta si presentas ardor esofágico o dificultad al tragar.",
    };
  }

  if (DOAC_INNS.has(key)) {
    return {
      group_label_es: "Anticoagulante oral directo",
      urgency_tone: "critical",
      short_rule_es:
        "Toma la dosis olvidada apenas lo recuerdes en el mismo día (en esquemas cada 12 h, si ya casi toca la siguiente —p. ej. <6 h—, omite la olvidada y sigue normal).",
      never_double_note_es: "NUNCA tomes dosis doble junta (eleva el riesgo de sangrado).",
      when_to_call_md_es: "Avisa a tu equipo médico si olvidas tomas con frecuencia o notas sangrados inusuales.",
    };
  }

  if (VKA_INNS.has(key)) {
    return {
      group_label_es: "Anticoagulante (Warfarina / Acenocumarol)",
      urgency_tone: "critical",
      short_rule_es:
        "Si lo recuerdas el mismo día, tómala enseguida. Si ya es el día siguiente, omite la dosis olvidada y toma solo la dosis correspondiente a hoy (anota el olvido para tu próximo control de INR).",
      never_double_note_es: "NUNCA dupliques la dosis al día siguiente.",
      when_to_call_md_es: "Informa los días olvidados en tu clínica de anticoagulación o antes del próximo examen de INR.",
    };
  }

  if (key === "levothyroxine") {
    return {
      group_label_es: "Hormona tiroidea (Levotiroxina)",
      urgency_tone: "standard",
      short_rule_es:
        "Si lo recuerdas algunas horas después, puedes tomarla ese mismo día (lejos de calcio/hierro) o simplemente continuar con tu dosis normal a la mañana siguiente.",
      never_double_note_es: "No dupliques la dosis por cuenta propia (especialmente en mayores o cardiopatía).",
      when_to_call_md_es: "Si se olvidan varias dosis en la semana, coméntalo antes de tu control de TSH.",
    };
  }

  if (CONTRACEPTIVE_INNS.has(key)) {
    return {
      group_label_es: "Anticonceptivo hormonal",
      urgency_tone: "caution",
      short_rule_es:
        "Si pasaron menos de 12–24 horas (según tipo de píldora en el prospecto), tómala inmediatamente y sigue con la siguiente a tu hora normal. Si el retraso es mayor o faltaron ≥2 pastillas, revisa el prospecto porque suele requerir método de respaldo (preservativo) por 7 días.",
      never_double_note_es: "Sigue el esquema exacto del prospecto de tu marca (combinada vs solo progestágeno).",
      when_to_call_md_es: "Consulta en farmacia o ginecología si hubo olvido en la primera semana del blíster.",
    };
  }

  if (INSULIN_SULFONYLUREA_INNS.has(key)) {
    return {
      group_label_es: "Insulina o hipoglucemiante",
      urgency_tone: "critical",
      short_rule_es:
        "Si te das cuenta poco después de tu comida/horario habitual, revisa tu pauta escrita o mide tu glucemia antes de decidir; si ya está cerca la siguiente dosis, omite la olvidada.",
      never_double_note_es: "NUNCA dupliques la dosis (riesgo alto de bajón peligroso de azúcar / hipoglucemia).",
      when_to_call_md_es: "Comunícate con tu médico o educador en diabetes si el azúcar sube o baja de tus rangos habituales.",
    };
  }

  if (TRANSPLANT_IMMUNO_INNS.has(key)) {
    return {
      group_label_es: "Inmunosupresor (margen estrecho)",
      urgency_tone: "critical",
      short_rule_es:
        "En pautas cada 12 h suele indicarse tomarla si faltan más de 4–6 h para la siguiente dosis; si falta menos, omitir y retomar el horario exacto siguiente.",
      never_double_note_es: "NUNCA dupliques la dosis ni modifiques el horario antes de un examen de nivel en sangre (valle).",
      when_to_call_md_es: "Avisa siempre a tu equipo de trasplante si olvidaste más de una dosis o tuviste vómitos tras tomarla.",
    };
  }

  if (ANTIBIOTIC_INNS.has(key)) {
    return {
      group_label_es: "Antibiótico (ciclo completo)",
      urgency_tone: "caution",
      short_rule_es:
        "Toma la dosis olvidada apenas lo recuerdes, salvo que falte poco para la siguiente toma (en ese caso omítela y continúa hasta terminar todos los días del ciclo).",
      never_double_note_es: "No tomes dos dosis juntas para recuperar la olvidada.",
      when_to_call_md_es: "Consulta si se omiten varias tomas seguidas o los síntomas de infección no mejoran.",
    };
  }

  if (isWeekly) {
    return {
      group_label_es: "Medicamento semanal",
      urgency_tone: "caution",
      short_rule_es:
        "Si el olvido es reciente (1–2 días), suele tomarse al recordarlo y reanudar el día fijo habitual; si ya está cerca la siguiente toma semanal, omítela.",
      never_double_note_es: "No dupliques la dosis semanal para compensar.",
      when_to_call_md_es: "Confirma en el prospecto oficial o con tu farmacéutico según el medicamento.",
    };
  }

  return {
    group_label_es: "Regla general de prospecto (uso diario)",
    urgency_tone: "standard",
    short_rule_es:
      "Toma la dosis olvidada en cuanto te acuerdes. Si ya está muy cerca la hora de tu siguiente toma, sáltate la olvidada y sigue con tu horario normal.",
    never_double_note_es: "Nunca tomes dosis doble para compensar un olvido.",
    when_to_call_md_es:
      "Si te cuesta recordar esta franja horaria, prueba activar alarmas agrupadas o conversar un horario más cómodo en consulta.",
  };
}
