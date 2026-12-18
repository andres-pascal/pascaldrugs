/**
 * Behavioral Daily-Life Helpers (DOM-free · 0% PHI):
 * - Discreet 0%-PHI .ics generator (Orthogonal checkups & 12-month VUS reclassification)
 * - Pharmacy / OTC Counter Quick Interceptor ("Pregunta antes de tomar")
 * - 15-Second Evidence Scripts for Noise (always searchable by GP even without an upload)
 * - 6 Life-Event Triggers + 4 Curated Interactive Demo Slices (Slice 1-3 + Multi-Assay/VUS)
 */

import type { CubeQueryRequest, TriggerType } from "./types";

function formatIcsDate(d: Date): string {
  const y = d.getUTCFullYear();
  const m = String(d.getUTCMonth() + 1).padStart(2, "0");
  const day = String(d.getUTCDate()).padStart(2, "0");
  return `${y}${m}${day}`;
}

/** Generate an RFC 5545 all-day .ics calendar reminder with discreet 0%-PHI title by default. */
export function buildDiscreetIcsEvent(params: {
  titleDiscreet?: string;
  description: string;
  daysFromNow: number;
}): string {
  const start = new Date(Date.now() + params.daysFromNow * 86_400_000);
  const end = new Date(start.getTime() + 86_400_000);
  const stamp = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
  const summary = params.titleDiscreet || "Control preventivo de salud — llevar resumen";
  const safeDesc = params.description.replace(/\r?\n/g, "\\n");
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Concomitant Pascal//Cube v3.1 0-PHI//ES",
    "BEGIN:VEVENT",
    `UID:cube31-${Date.now()}@pascal.local`,
    `DTSTAMP:${stamp}`,
    `DTSTART;VALUE=DATE:${formatIcsDate(start)}`,
    `DTEND;VALUE=DATE:${formatIcsDate(end)}`,
    `SUMMARY:${summary}`,
    `DESCRIPTION:${safeDesc}`,
    "END:VEVENT",
    "END:VCALENDAR",
    "",
  ].join("\r\n");
}

export interface OtcCounterCheckItem {
  id: string;
  categoryLabel: string;
  examples: string;
  triggerGenes: string[];
  /** True when standard DTC chips (tellmeGen / 23andMe) physically cannot read these genes reliably. */
  dtcBlindSpot?: boolean;
  riskVerdict: "STOP_HOLD" | "CAUTION" | "SAFE_MYTH_DEBUNKED";
  headline: string;
  plainMeaning: string;
  doNotList: string[];
  doYesList: string[];
  pharmacyOrDoctorScript: string;
  saferAlternative: string;
  evidenceRef: string;
}

export const OTC_PHARMACY_GUARDRAILS: OtcCounterCheckItem[] = [
  {
    id: "clopidogrel_heart",
    categoryLabel: "Corazón y coágulos (Clopidogrel / Plavix)",
    examples: "Clopidogrel (Plavix, Iscover) tras stent cardíaco, angioplastia o infarto",
    triggerGenes: ["CYP2C19"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Con una variante lenta en CYP2C19, el clopidogrel (Plavix) se activa menos o casi no se activa y protege poco tus arterias.",
    plainMeaning:
      "El clopidogrel entra 'dormido' al cuerpo y necesita la enzima del hígado CYP2C19 para encenderse. Si esa enzima trabaja lento, hay mayor riesgo de que se forme un coágulo en un stent.",
    doNotList: [
      "NO iniciar clopidogrel (Plavix) ante un stent o infarto sin que tu médico revise esta alerta.",
      "JAMÁS suspender el clopidogrel por tu cuenta si ya lo estás tomando: dejarlo de golpe es peligroso; el cambio debe hacerlo tu médico.",
    ],
    doYesList: [
      "Mostrar este resultado al cardiólogo o en urgencias antes de recibir un antiplaquetario.",
      "Preguntar por alternativas directas que NO dependen de esta enzima (como ticagrelor o prasugrel).",
      "Si el dato vino de un chip casero, pedir confirmación en laboratorio médico acreditado.",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: en mi prueba genética salió una variante en CYP2C19 que reduce la activación del clopidogrel (Plavix). ¿Podemos evaluar una alternativa directa como ticagrelor o prasugrel y dejarlo anotado en mi historia clínica?",
    saferAlternative:
      "Alternativas directas que ya entran activas: ticagrelor o prasugrel (según evaluación de tu cardiólogo).",
    evidenceRef: "Guía internacional CPIC Clopidogrel 2022 · Advertencia FDA",
  },
  {
    id: "statins_muscle",
    categoryLabel: "Colesterol (Estatinas y dolor muscular)",
    examples: "Simvastatina (Zocor) 40 mg, rosuvastatina (Crestor) 40 mg, atorvastatina (Lipitor)",
    triggerGenes: ["SLCO1B1", "ABCG2"],
    riskVerdict: "CAUTION",
    headline:
      "Variantes en SLCO1B1 (simvastatina) o ABCG2 (rosuvastatina) hacen que el medicamento se acumule más en sangre y aumenten los dolores musculares.",
    plainMeaning:
      "Tus proteínas transportadoras meten o limpian más lento ciertas estatinas. Eso no impide bajar tu colesterol: solo orienta a elegir la estatina y dosis que mejor toleran tus músculos.",
    doNotList: [
      "NO suspender por tu cuenta una estatina recetada por riesgo cardíaco o tras un infarto.",
      "Evitar dosis altas de simvastatina (40 mg) si tienes SLCO1B1, o de rosuvastatina (40 mg) si tienes ABCG2, sin revisión médica.",
    ],
    doYesList: [
      "Avisar a tu médico si sientes dolores, debilidad o calambres musculares nuevos.",
      "Consultar cambiar a atorvastatina o usar dosis moderadas combinadas con ezetimiba.",
      "Acudir a urgencias solo si hay dolor muscular muy fuerte acompañado de orina oscura color té o cola.",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: tengo una variante que afecta cómo tolero dosis altas de simvastatina/rosuvastatina. ¿Qué estatina y dosis es la más cómoda y segura para proteger mi colesterol sin dolor muscular?",
    saferAlternative:
      "Atorvastatina en dosis adecuada o rosuvastatina en dosis moderada combinada con ezetimiba.",
    evidenceRef: "Guía CPIC Estatinas 2022",
  },
  {
    id: "warfarin_anticoag",
    categoryLabel: "Anticoagulantes clásicos (Warfarina / Sintrom)",
    examples: "Warfarina (Coumadin), acenocumarol (Sintrom) en arritmias o coágulos",
    triggerGenes: ["VKORC1", "CYP2C9"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Con variantes en VKORC1 o CYP2C9, una dosis inicial habitual de warfarina o Sintrom puede adelgazar demasiado la sangre y causar sangrados.",
    plainMeaning:
      "Tu cuerpo es mucho más sensible o limpia más lento estos anticoagulantes clásicos, por lo que los primeros días de tratamiento requieren especial cuidado o elegir un anticoagulante moderno.",
    doNotList: [
      "NO empezar warfarina con dosis estándar (5 mg/día) sin que tu médico revise esta sensibilidad genética.",
      "NO combinar con antiinflamatorios de venta libre (ibuprofeno, naproxeno) ni suspender tu anticoagulante por tu cuenta.",
    ],
    doYesList: [
      "Si tienes una arritmia común sin válvula artificial, preguntar a tu médico por anticoagulantes modernos (apixabán, edoxabán, rivaroxabán) que causan menos sangrado cerebral.",
      "Si necesitas warfarina obligatoriamente, pedir inicio con dosis baja guiada y control temprano de coagulación (INR).",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: mi test genético indica alta sensibilidad a la warfarina/Sintrom (VKORC1/CYP2C9). ¿Soy candidato/a a un anticoagulante moderno oral o conviene iniciar con dosis reducida y control temprano?",
    saferAlternative:
      "Anticoagulantes modernos orales (apixabán / edoxabán ajustados a función renal) o dosis inicial reducida guiada.",
    evidenceRef: "Guía CPIC Warfarina · Algoritmo IWPC · Estudios ARISTOTLE/RE-LY",
  },
  {
    id: "nsaids_otc",
    categoryLabel: "Antiinflamatorios comunes y antigripales (Ibuprofeno / Naproxeno)",
    examples: "Ibuprofeno (Advil, Actron), naproxeno (Apronax), celecoxib (Celebrex), diclofenaco, ketorolaco y antigripales combinados",
    triggerGenes: ["CYP2C9", "APOL1"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Los antiinflamatorios comunes se acumulan más si tu enzima CYP2C9 es lenta, y sobrecargan el riñón si tienes perfil renal APOL1.",
    plainMeaning:
      "Muchos medicamentos de venta libre para fiebre, dolor de cabeza o resfrío esconden ibuprofeno o naproxeno. En tu perfil pueden irritar más el estómago, facilitar sangrados o dañar los riñones.",
    doNotList: [
      "NO automedicarte con ibuprofeno, naproxeno, diclofenaco, ketorolaco ni celecoxib de venta libre.",
      "NO comprar sobres antigripales sin leer antes los ingredientes en la caja.",
    ],
    doYesList: [
      "Pedir en la farmacia que revisen la etiqueta para confirmar que el analgésico o antigripal NO contiene antiinflamatorios.",
      "Consultar con tu médico o farmacéutico opciones más suaves como paracetamol en dosis segura o geles locales para golpes.",
    ],
    pharmacyOrDoctorScript:
      "Hola, necesito algo para el dolor/fiebre que NO contenga ibuprofeno, naproxeno, diclofenaco ni otros antiinflamatorios (por mi perfil genético CYP2C9/renal). ¿Me confirmas si este producto tiene solo paracetamol o cuál es más seguro?",
    saferAlternative:
      "Paracetamol en dosis segura (si tu hígado está sano) o geles tópicos locales según indicación médica.",
    evidenceRef: "CPIC Antiinflamatorios 2020 · Guías renales KDIGO",
  },
  {
    id: "opioids_pain",
    categoryLabel: "Analgésicos fuertes (Codeína / Tramadol)",
    examples: "Codeína (jarabes para la tos o combinada con paracetamol) y tramadol (Tramal, Zaldiar)",
    triggerGenes: ["CYP2D6", "CYP2D6_DDI_PHENOCONVERSION"],
    dtcBlindSpot: true,
    riskVerdict: "STOP_HOLD",
    headline:
      "La codeína y el tramadol necesitan la enzima CYP2D6 para funcionar: si trabaja lento (o está bloqueada por otro remedio) no calman el dolor; si es ultrarrápida pueden causar sobredosis.",
    plainMeaning:
      "Tu hígado convierte la codeína y el tramadol en su forma activa mediante CYP2D6. Además, medicamentos actuales como bupropión o fluoxetina bloquean esa enzima aunque tus genes sean normales.",
    doNotList: [
      "NO aceptar codeína ni tramadol para dolor agudo, postoperatorio o dental si tienes alerta en CYP2D6 o tomas un bloqueador como bupropión/fluoxetina.",
      "NO tomar jarabes para la tos con codeína sin verificar antes.",
    ],
    doYesList: [
      "Avisar al médico, odontólogo o en urgencias antes de recibir analgésicos fuertes.",
      "Pedir un analgésico directo que no necesite activarse por la vía CYP2D6.",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: tengo una alerta (o bloqueo por medicación actual) en la enzima CYP2D6, por lo que codeína y tramadol pueden no aliviarme o ser inseguros. ¿Podemos elegir un analgésico directo que no dependa de esa vía?",
    saferAlternative:
      "Analgésicos directos independientes de CYP2D6 elegidos según tu tipo de dolor y función renal.",
    evidenceRef: "Guía CPIC Opioides 2021 · Advertencia FDA",
  },
  {
    id: "estrogens_aco",
    categoryLabel: "Anticonceptivos con estrógenos y terapia hormonal",
    examples: "Pastillas anticonceptivas combinadas, parche, anillo vaginal y terapia hormonal oral para la menopausia",
    triggerGenes: ["F5", "F2"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Si tienes Factor V Leiden (F5) o variante F2, usar hormonas con estrógenos multiplica mucho el riesgo de coágulos en piernas o pulmón.",
    plainMeaning:
      "Sin hormonas con estrógenos esta variante casi nunca da problemas en la vida diaria; el riesgo elevado aparece específicamente al combinarla con estrógenos orales, parches o anillos.",
    doNotList: [
      "NO iniciar pastillas combinadas, parches, anillos vaginales ni terapia hormonal oral con estrógenos si tienes Factor V Leiden o F2.",
      "NO ignorar hinchazón, calor o dolor en una sola pantorrilla ni falta de aire súbita.",
    ],
    doYesList: [
      "Consultar con tu ginecólogo o médico de cabecera opciones igual de eficaces sin estrógenos (DIU de cobre o hormonal, implante o pastilla de solo progestágeno).",
      "Si el resultado salió en un chip casero, confirmarlo con un análisis médico de sangre (PCR).",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: en mi estudio genético salió Factor V Leiden (o variante F2). ¿Podemos revisar un método anticonceptivo o terapia hormonal completamente libre de estrógenos y confirmarlo en laboratorio?",
    saferAlternative:
      "DIU (de cobre o levonorgestrel), implante o pastillas de solo progestágeno (sin estrógenos).",
    evidenceRef: "Criterios OMS / CDC MEC Categoría 4 · ASH Trombofilia 2023",
  },
  {
    id: "ppi_stomach",
    categoryLabel: "Protectores del estómago (Omeprazol / Pantoprazol)",
    examples: "Omeprazol, esomeprazol, pantoprazol, lansoprazol para acidez, gastritis o reflujo",
    triggerGenes: ["CYP2C19"],
    riskVerdict: "CAUTION",
    headline:
      "La enzima CYP2C19 elimina estos protectores gástricos: si es lenta duran más en tu sangre; si es muy rápida pueden quedarse cortos.",
    plainMeaning:
      "A diferencia del clopidogrel, estos medicamentos ya entran activos. Si tu enzima es lenta suelen aliviar muy bien, pero tomarlos a dosis plena por meses puede acumularlos de más (y el omeprazol además bloquea al clopidogrel).",
    doNotList: [
      "NO tomar omeprazol o esomeprazol a diario durante meses sin revisar la dosis con tu médico.",
      "NO mezclar omeprazol/esomeprazol si estás tomando clopidogrel (lo bloquean aún más).",
    ],
    doYesList: [
      "Si usas protector gástrico crónico y tienes enzima lenta, preguntar a tu médico si conviene bajar a la mitad la dosis de mantenimiento.",
      "Si tu enzima es muy rápida y la acidez persiste, preguntar por ajuste de dosis o por rabeprazol.",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: tengo una variante en CYP2C19 que cambia cómo elimino omeprazol y pantoprazol. ¿Qué dosis o protector gástrico (como rabeprazol o famotidina) me conviene más?",
    saferAlternative:
      "Ajuste de dosis de mantenimiento o alternativas menos dependientes de CYP2C19 (rabeprazol o famotidina).",
    evidenceRef: "Guía CPIC Inhibidores de Bomba de Protones 2020",
  },
  {
    id: "antidepressants_mood",
    categoryLabel: "Antidepresivos y ansiedad (Escitalopram / Sertralina)",
    examples: "Escitalopram, citalopram, sertralina, fluoxetina, paroxetina, amitriptilina, bupropión",
    triggerGenes: ["CYP2C19", "CYP2D6", "CYP2D6_DDI_PHENOCONVERSION"],
    riskVerdict: "CAUTION",
    headline:
      "Las enzimas CYP2C19 y CYP2D6 regulan si estos medicamentos se acumulan (más efectos secundarios) o se eliminan muy rápido (menos efecto).",
    plainMeaning:
      "Conocer tu velocidad enzimática evita probar dosis a ciegas. Además, medicamentos como bupropión o fluoxetina bloquean CYP2D6 y pueden interferir con analgésicos u otras recetas.",
    doNotList: [
      "JAMÁS suspender ni cambiar de golpe un antidepresivo o ansiolítico por tu cuenta (puede causar síntomas de retirada).",
      "NO sumar analgésicos como tramadol/codeína si tomas bupropión o fluoxetina sin avisar al médico.",
    ],
    doYesList: [
      "Comentar este perfil a tu médico o psiquiatra si inicias tratamiento o si sientes que la dosis actual te cae fuerte o no hace efecto.",
      "Preguntar por opciones con eliminación independiente de estas vías (como desvenlafaxina) si hay conflicto en ambas enzimas.",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: tengo una variante en CYP2C19/CYP2D6 que modifica cómo proceso escitalopram, citalopram o sertralina. ¿Conviene ajustar la dosis o valorar una opción independiente de estas vías como desvenlafaxina?",
    saferAlternative:
      "Ajuste gradual de dosis o alternativas independientes de CYP2C19/CYP2D6 (como desvenlafaxina).",
    evidenceRef: "Guía CPIC Antidepresivos 2023",
  },
  {
    id: "gout_allopurinol",
    categoryLabel: "Ácido úrico y gota (Alopurinol)",
    examples: "Alopurinol (Zyloprim) para prevenir ataques de gota",
    triggerGenes: ["HLA-B*58:01"],
    dtcBlindSpot: true,
    riskVerdict: "STOP_HOLD",
    headline:
      "Con el marcador inmune HLA-B*58:01, el alopurinol puede causar una reacción alérgica muy grave en la piel y mucosas.",
    plainMeaning:
      "Es una reacción del sistema inmune que puede evitarse por completo eligiendo otro medicamento para el ácido úrico. Los chips caseros NO logran descartar este marcador con seguridad.",
    doNotList: [
      "NO iniciar alopurinol si tienes confirmado HLA-B*58:01 positivo.",
      "NO usar un chip comercial casero para 'dar luz verde' al alopurinol.",
    ],
    doYesList: [
      "Antes de iniciar alopurinol (especialmente en ancestría asiática o africana), consultar a tu médico por la prueba clínica de HLA-B*58:01.",
      "Acudir de inmediato a urgencias ante cualquier sarpullido doloroso, ampollas o fiebre tras empezar un medicamento nuevo.",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: antes de empezar alopurinol, ¿revisamos mi estado de HLA-B*58:01 en laboratorio clínico o elegimos una alternativa segura para bajar el ácido úrico?",
    saferAlternative:
      "Alternativas seguras evaluadas por tu médico según tu corazón y riñones (febuxostat o manejo uricosúrico).",
    evidenceRef: "CPIC Alopurinol · Colegio Americano de Reumatología 2020",
  },
  {
    id: "epilepsy_cbz",
    categoryLabel: "Epilepsia o dolor nervioso (Carbamazepina / Fenitoína)",
    examples: "Carbamazepina (Tegretol), oxcarbazepina (Trileptal), fenitoína (Epamin), lamotrigina",
    triggerGenes: ["HLA-B*15:02", "HLA-A*31:01"],
    dtcBlindSpot: true,
    riskVerdict: "STOP_HOLD",
    headline:
      "Los marcadores inmunes HLA-B*15:02 y HLA-A*31:01 elevan mucho el riesgo de alergias graves en piel ante carbamazepina y fármacos emparentados.",
    plainMeaning:
      "Existen alternativas neurológicas modernas igual de efectivas que evitan por completo ese riesgo. Un chip comercial casero no sirve para descartar estos marcadores.",
    doNotList: [
      "NO iniciar carbamazepina, oxcarbazepina ni fenitoína si tienes alerta en HLA-B*15:02 o HLA-A*31:01.",
      "JAMÁS suspender de golpe un anticonvulsivo que ya tomas hace meses sin supervisión del neurólogo.",
    ],
    doYesList: [
      "Llevar tu pasaporte genético al neurólogo antes de elegir un medicamento para epilepsia o neuralgia.",
      "Preguntar por alternativas seguras como levetiracetam (epilepsia) o pregabalina/gabapentina (dolor nervioso).",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: tengo una alerta (o necesito confirmar) marcadores HLA antes de usar carbamazepina u otros anticonvulsivos aromáticos. ¿Podemos usar levetiracetam o pregabalina/gabapentina?",
    saferAlternative:
      "Levetiracetam o lacosamida (en epilepsia) y pregabalina o gabapentina (en dolor nervioso).",
    evidenceRef: "CPIC Carbamazepina · Advertencia FDA",
  },
  {
    id: "anesthesia_surgery",
    categoryLabel: "Cirugías y anestesia general (Quirófano)",
    examples: "Gases anestésicos inhalados (sevoflurano, desflurano, isoflurano) y relajante succinilcolina",
    triggerGenes: ["RYR1", "CACNA1S"],
    dtcBlindSpot: true,
    riskVerdict: "STOP_HOLD",
    headline:
      "Con variantes en RYR1 o CACNA1S ciertos gases de quirófano pueden disparar una crisis grave (hipertermia maligna), 100 % evitable con anestesia intravenosa.",
    plainMeaning:
      "No afecta tu vida diaria ni impide operarte: simplemente exige avisar antes al anestesiólogo para que use anestesia intravenosa segura (propofol).",
    doNotList: [
      "NO entrar a una cirugía con anestesia general sin avisar previamente al anestesiólogo de esta alerta.",
      "NO asumir que una prueba comercial casera descartó RYR1 (los chips caseros son ciegos a este gen).",
    ],
    doYesList: [
      "Entregar tu Pasaporte Genómico impreso o en QR en la consulta preanestésica.",
      "Avisar a tus padres, hermanos e hijos si el hallazgo está confirmado en laboratorio médico (herencia 50 %).",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a (Anestesiología): tengo una alerta en RYR1/CACNA1S con riesgo de hipertermia maligna. Necesito plan de anestesia intravenosa total libre de gases volátiles y succinilcolina.",
    saferAlternative:
      "Anestesia intravenosa total segura (propofol) y relajantes musculares no disparadores.",
    evidenceRef: "CPIC RYR1/CACNA1S · MHAUS",
  },
  {
    id: "h2_alcohol_aldh2",
    categoryLabel: "Alcohol y antiácidos para 'tapar' el rubor facial",
    examples: "Famotidina (Pepcid), cetirizina u otros antihistamínicos antes de beber alcohol",
    triggerGenes: ["ALDH2"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Si tu cara se enrojece por ALDH2, NUNCA tomes antiácidos ni antihistamínicos para disimular el rubor: multiplican el riesgo de cáncer de esófago.",
    plainMeaning:
      "El rubor es el aviso de que tu cuerpo está acumulando acetaldehído (una toxina cancerígena). Tapar el rubor con pastillas te deja beber más toxina sin notarlo.",
    doNotList: [
      "NO tomar famotidina ni antihistamínicos antes de beber alcohol para evitar ponerte rojo/a.",
      "Evitar el consumo habitual o intenso de alcohol y el tabaco.",
    ],
    doYesList: [
      "Elegir bebidas sin alcohol en reuniones sociales.",
      "Avisar a tu médico si alguna vez te indican nitroglicerina sublingual para el pecho (puede tener menor efecto).",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: tengo la variante ALDH2*2; además de evitar el alcohol, ¿podemos dejar anotado en mis antecedentes que la nitroglicerina sublingual podría responder con menor eficacia?",
    saferAlternative:
      "Bebidas sin alcohol (hábito de riesgo cero que elimina ese exceso de riesgo esofágico).",
    evidenceRef: "Brooks et al., PLoS Med 2009 · China Kadoorie Biobank",
  },
  {
    id: "iron_vitc_hfe",
    categoryLabel: "Suplementos con hierro, Vitamina C alta y mariscos crudos",
    examples: "Multivitamínicos con hierro, vitamina C >500 mg con las comidas, ostras o mariscos crudos",
    triggerGenes: ["HFE"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Con predisposición HFE a absorber más hierro, evita suplementos con hierro extra y mariscos crudos (especialmente si tu ferritina está alta).",
    plainMeaning:
      "Tener la variante no significa estar enfermo hoy, pero tomar hierro extra sin anemia o comer ostras crudas con hierro elevado puede dañar el hígado o facilitar infecciones graves.",
    doNotList: [
      "NO comprar multivitamínicos con hierro ni megadosis de vitamina C junto a las comidas salvo anemia confirmada por médico.",
      "NO comer mariscos ni ostras crudas si tienes ferritina o saturación de hierro elevadas.",
    ],
    doYesList: [
      "En la farmacia, elegir siempre multivitamínicos etiquetados 'sin hierro añadido'.",
      "Pedir control periódico de ferritina y saturación de transferrina en ayunas con tu médico.",
    ],
    pharmacyOrDoctorScript:
      "Hola, busco un multivitamínico completamente SIN hierro añadido (por mi perfil genético HFE). ¿Me ayudas a verificar la etiqueta?",
    saferAlternative:
      "Multivitamínicos sin hierro, mariscos siempre bien cocidos y control periódico de ferritina.",
    evidenceRef: "Guía Europea EASL Hemocromatosis 2022",
  },
  {
    id: "aminoglycoside_drops",
    categoryLabel: "Antibióticos hospitalarios y gotas de oído (Gentamicina / Amikacina)",
    examples: "Gentamicina, amikacina, tobramicina, neomicina (inyectables o gotas óticas si hay perforación de tímpano)",
    triggerGenes: ["MT-RNR1"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Con la variante mitocondrial MT-RNR1, incluso una sola dosis de estos antibióticos puede causar sordera permanente.",
    plainMeaning:
      "El resto de los antibióticos comunes (penicilinas, amoxicilina, cefalosporinas, azitromicina) son seguros; solo debes evitar esta familia puntual llamada aminoglucósidos.",
    doNotList: [
      "NO recibir gentamicina, amikacina, tobramicina ni gotas de oído con neomicina/gentamicina sin avisar de esta alerta.",
      "NO retrasar nunca un antibiótico alternativo seguro ante una infección grave.",
    ],
    doYesList: [
      "Mostrar esta alerta permanente en urgencias, internaciones y al comprar gotas para el oído.",
      "Si está confirmada en laboratorio médico, avisar a familiares por línea materna (madre, hermanos, hijos de mujeres portadoras).",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a o farmacéutico: tengo alerta en MT-RNR1 (riesgo de sordera permanente por antibióticos aminoglucósidos). ¿Me confirmas que este antibiótico o gota de oído NO contiene gentamicina, amikacina, tobramicina ni neomicina?",
    saferAlternative:
      "Antibióticos alternativos seguros (penicilinas, cefalosporinas, macrólidos o gotas óticas sin aminoglucósidos).",
    evidenceRef: "CPIC Aminoglucósidos 2022 · Estudio PALOH (JAMA Pediatr)",
  },
  {
    id: "g6pd_everyday",
    categoryLabel: "Habas, naftalina y cuidado de glóbulos rojos (G6PD)",
    examples: "Habas, bolitas de naftalina, henna tópica, primaquina, dapsona, rasburicasa (Nota: aspirina baja dosis del corazón SÍ es segura)",
    triggerGenes: ["G6PD"],
    riskVerdict: "CAUTION",
    headline:
      "Con deficiencia de G6PD evita habas, naftalina y fármacos oxidativos específicos — y recuerda que la prueba habitual de diabetes (HbA1c) puede dar falsamente baja.",
    plainMeaning:
      "Sin estos pocos disparadores llevas una vida completamente normal. Dato tranquilizador: la aspirina en dosis bajas para el corazón y el paracetamol habitual suelen ser seguros cuando los indica tu médico.",
    doNotList: [
      "NO comer habas ni exponerte a bolitas de naftalina o henna química.",
      "NO tomar primaquina, tafenoquina, dapsona, rasburicasa ni azul de metileno.",
      "NO confiar únicamente en la hemoglobina glicosilada (HbA1c) para descartar diabetes.",
    ],
    doYesList: [
      "Avisar en consulta y antes de viajar (antipalúdicos) sobre tu deficiencia de G6PD.",
      "Pedir glucosa en ayunas, curva de glucosa o fructosamina para controlar tu azúcar en sangre.",
      "Consultar rápido si tras una infección o medicamento notas orina oscura o color amarillo en los ojos.",
    ],
    pharmacyOrDoctorScript:
      "Doctor/a: tengo deficiencia de G6PD. ¿Me confirmas que este medicamento no es oxidativo de alto riesgo y que controlaremos mi azúcar con glucosa en ayunas o fructosamina en lugar de HbA1c?",
    saferAlternative:
      "Paracetamol habitual y aspirina en dosis cardioprotectora (≤1 g/día) son generalmente seguros según CPIC 2022.",
    evidenceRef: "CPIC G6PD 2022 (Gammal et al.)",
  },
];

export interface CubeEvidenceSourceSummary {
  id: string;
  tableName: string;
  plainTitle: string;
  whatItEvaluates: string;
  scientificSources: string;
  limitationNote: string;
}

export const CUBE_EVIDENCE_CATALOG: CubeEvidenceSourceSummary[] = [
  {
    id: "pgx",
    tableName: "cpic_pharmvar_v31",
    plainTitle: "Respuesta a Medicamentos (Farmacogenética)",
    whatItEvaluates: "18 genes pan-étnicos (CYP2C19, CYP2D6, CYP2C9, VKORC1, SLCO1B1, ABCG2, DPYD, NUDT15, TPMT, UGT1A1, HLA, G6PD, MT-RNR1, RYR1, APOE).",
    scientificSources: "Consorcio CPIC Nivel A, DPWG (Países Bajos), PharmVar, PMDA Japón, FDA & AEMPS.",
    limitationNote: "Los chips caseros no pueden leer copias de CYP2D6, tipos HLA ni repeticiones largas (UGT1A1*28).",
  },
  {
    id: "pheno",
    tableName: "phenoconversion_v31",
    plainTitle: "Interacciones y Órganos (Fenoconversión Dinámica)",
    whatItEvaluates: "Cómo tus medicamentos actuales, la función del hígado (Child-Pugh), el riñón (eGFR) y la inflamación (PCR) cambian tu metabolismo real hoy.",
    scientificSources: "Tabla FDA de Inhibidores CYP, Klomp/Swen, Lenoir CPT 2021, base Concomitant Pascal.",
    limitationNote: "Requiere mantener al día tu lista de medicación y análisis básicos de riñón/hígado.",
  },
  {
    id: "acmg",
    tableName: "acmg_monogenic_v31",
    plainTitle: "Genes Hereditarios Accionables y Modificadores",
    whatItEvaluates: "Genes de alto impacto (BRCA1/2, MLH1, LDLR, RYR1, HFE), penetrancia moderada (ATM/CHEK2) y modificadores (F5×estrógenos, APOL1+p.N264K, ALDH2).",
    scientificSources: "ACMG SF v3.3, ClinGen, NCCN, EASL 2022, Hung JASN 2023 (rescate APOL1).",
    limitationNote: "En chips caseros la sensibilidad para variantes raras es baja (<35 %) y los positivos raros tienen 84–96 % de falsos positivos (Weedon BMJ 2021).",
  },
  {
    id: "prs",
    tableName: "prs_calpred_v31",
    plainTitle: "Puntajes de Riesgo Acumulado Calibrados por Ancestría",
    whatItEvaluates: "Riesgo cardiovascular, mama, próstata (ventana 55–69 EUR), diabetes tipo 2 y riñón con banda de incertidumbre al 90 %.",
    scientificSources: "BOADICEA v7 / CanRisk 2025, CalPred (Nat Genet 2024), GAUDI/PROSPER/GPSMult, BARCODE1 (NEJM 2025), ESC/ACC-AHA.",
    limitationNote: "Un puntaje acumulado nunca diagnostica ni sustituye análisis clínicos (colesterol, calcio coronario, mamografía) y se desactiva si la enfermedad ya existe.",
  },
  {
    id: "qc",
    tableName: "assay_manifests_qc_v31",
    plainTitle: "Credibilidad Técnica y Siguiente Examen Exacto",
    whatItEvaluates: "Compara qué lee cada tecnología (Microarray DTC, Panel NGS, Exoma, Genoma 30x, Long-Read) y enruta al examen confirmatorio exacto (+ qué NO pedir).",
    scientificSources: "Weedon BMJ 2021, Tandy-Connor Genet Med 2018, AMP PGx Tier 1/2.",
    limitationNote: "Sin validación en laboratorio clínico acreditado (CLIA/CAP/ISO 15189) ninguna decisión irreversible está permitida.",
  },
  {
    id: "lifestyle",
    tableName: "lifestyle_redflags_v31",
    plainTitle: "Hábitos Cotidianos Comprobados y Señales de Alarma",
    whatItEvaluates: "Solo hábitos y evitaciones con reducción real demostrada en ensayos clínicos (sin dietas ni suplementos pseudocientíficos por ADN).",
    scientificSources: "DPP (NEJM), Khera (NEJM), Life's Essential 8, PREDIMED, U.S. POINTER (JAMA 2025), Lancet Dementia 2024, PREPARE (Lancet 2023).",
    limitationNote: "Los hábitos potencian tu prevención, pero nunca reemplazan medicamentos ni tamizajes indicados por tu médico.",
  },
  {
    id: "blacklist",
    tableName: "blacklists_noise_v31",
    plainTitle: "Filtro de Ruido y Marcadores Refutados",
    whatItEvaluates: "Excluye antes de analizar marcadores sin utilidad clínica (MTHFR, ACTN3, ACE, SLC6A4, COMT, dietas por ADN, SNPs de Vit D, PRS psiquiátrico).",
    scientificSources: "ACMG (MTHFR), DIETFITS (JAMA 2018), COI/BJSM (ACTN3), CPIC Nivel C/D, ISPG.",
    limitationNote: "Filtrar estos marcadores te protege de gastos inútiles, suplementos sin prueba y ansiedad injustificada.",
  },
];

export interface QuickNoiseScript {
  marker: string;
  label: string;
  script15s: string;
  clinicalAlternative: string;
  citation: string;
}

export const GP_QUICK_NOISE_SCRIPTS: QuickNoiseScript[] = [
  {
    marker: "MTHFR",
    label: "MTHFR (C677T / A1298C)",
    script15s:
      "Más del 40 % de las personas sanas tienen estas variantes comunes de MTHFR. ACMG y ACOG demostraron que no causan trombosis ni justifican metilfolato caro ni repetir ADN. Si sospechamos déficit nutricional, medimos folato y B12 en sangre.",
    clinicalAlternative: "Folato sérico / B12 solo si indicación clínica (0 ADN extra)",
    citation: "ACMG Practice Guideline; ACOG; AHA/ACC",
  },
  {
    marker: "ACTN3",
    label: "ACTN3 / ACE (Deporte)",
    script15s:
      "El Comité Olímpico Internacional y la medicina del deporte confirman que ACTN3/ACE no sirven para elegir rutinas de fuerza vs. resistencia ni predecir lesiones; el beneficio real proviene de combinar aeróbico y fuerza.",
    clinicalAlternative: "Plan combinado >=150 min/sem aeróbico + 2x/sem fuerza",
    citation: "Consensos COI / AIS (BJSM)",
  },
  {
    marker: "SLC6A4",
    label: "SLC6A4 / HTR2A / COMT / OPRM1",
    script15s:
      "El consorcio internacional CPIC clasificó estos genes sin evidencia accionable (Nivel C/D). Para ajustar antidepresivos o analgésicos nos basamos en tu clínica, tus interacciones farmacológicas y solo enzimas validadas (CYP2C19/CYP2D6).",
    clinicalAlternative: "Evaluación clínica + fenoconversión DDI + CYP2C19/CYP2D6 CLIA si indicado",
    citation: "CPIC SSRI 2023; CPIC Opioids 2021",
  },
  {
    marker: "NUTRIGENETICS_MACROS",
    label: "Dieta por ADN (Carbs vs Grasas)",
    script15s:
      "El ensayo clínico DIETFITS (JAMA 2018) demostró que elegir dieta baja en grasas o baja en carbohidratos según el ADN no mejora los resultados. La calidad del patrón (Mediterráneo/DASH) y la sostenibilidad mandan.",
    clinicalAlternative: "Patrón Mediterráneo / DASH + LDL/ApoB y HbA1c",
    citation: "DIETFITS RCT (Gardner et al., JAMA 2018)",
  },
  {
    marker: "VITD_GC_CYP2R1",
    label: "SNPs de Vitamina D (GC/CYP2R1)",
    script15s:
      "Estos SNPs predicen muy poco tus niveles reales (dependen del sol y la dieta). Si existe indicación clínica, medimos directamente 25(OH)D en sangre, nunca repetimos ADN.",
    clinicalAlternative: "25(OH)D sérica solo si indicación clínica",
    citation: "Endocrine Society 2024",
  },
  {
    marker: "PRS_MDD",
    label: "PRS Psiquiátrico / Alzheimer no-APOE",
    script15s:
      "Los puntajes poligénicos psiquiátricos y de Alzheimer no-APOE no diagnostican ni eligen tratamientos y pueden provocar efecto nocebo. Los excluimos por seguridad clínica y nos enfocamos en tus metas reales y factores modificables.",
    clinicalAlternative: "Evaluación clínica + 14 factores modificables Lancet 2024",
    citation: "ISPG; eMERGE IV; Lancet Commission 2024",
  },
];

export interface LifeEventTriggerSpec {
  id: string;
  label: string;
  shortDesc: string;
  triggerType: TriggerType;
  patchPatient?: Partial<CubeQueryRequest["patient"]>;
  suggestedDrug?: string;
}

export const LIFE_EVENT_TRIGGERS: LifeEventTriggerSpec[] = [
  {
    id: "new_rx",
    label: "Nueva receta / farmacia",
    shortDesc: "Activa PGx + fenoconversión DDI hoy",
    triggerType: "NEW_RX",
  },
  {
    id: "reproductive",
    label: "Anticoncepción / embarazo",
    shortDesc: "Despierta F5 Leiden / F2 ante estrógenos",
    triggerType: "REPRODUCTIVE",
    suggestedDrug: "aco_estrogenos",
  },
  {
    id: "surgery",
    label: "Cirugía / urgencias",
    shortDesc: "Despliega RYR1 TIVA, MT-RNR1 y QR",
    triggerType: "PLANNED_SURGERY_CHEMO",
    patchPatient: { planned_surgery: true },
  },
  {
    id: "cascade",
    label: "Diagnóstico familiar joven",
    shortDesc: "Recalibra tamizaje y cascada AD 50 %",
    triggerType: "CASCADE",
  },
  {
    id: "menopause",
    label: "Menopausia",
    shortDesc: "Reactiva vigilancia HFE (hierro) y CV",
    triggerType: "PREEMPTIVE",
    patchPatient: { postmenopausal: true },
  },
  {
    id: "oncology",
    label: "Inicio oncológico",
    shortDesc: "Orden consolidada CLIA STAT (DPYD/UGT1A1/MLH1)",
    triggerType: "PLANNED_SURGERY_CHEMO",
    patchPatient: { active_oncology: true },
  },
];

export interface DemoSlicePreset {
  id: string;
  badge: string;
  title: string;
  subtitle: string;
  request: CubeQueryRequest;
}

export const DEMO_SLICE_PRESETS: DemoSlicePreset[] = [
  {
    id: "slice1_brca_dtc",
    badge: "Corte 1 · DTC Anti-Pánico",
    title: "Mujer 42 a. EUR + tellmeGen (BRCA1 rara + CAD p94 + MTHFR)",
    subtitle: "Demuestra Escudo Anti-Pánico Tier 4 (Sanger dirigido), calibración CAD y supresión MTHFR con guion 15 s.",
    request: {
      case_id: "DEMO_SLICE_1",
      assay: {
        platform: "DTC_ARRAY_RAW",
        lab_grade: "DTC_OR_RESEARCH",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
      },
      patient: {
        age: 42,
        sex: "F",
        postmenopausal: false,
        ancestry_weights: { EUR: 1.0 },
        prior_stroke: false,
        family_history_premature: [],
        established_diagnoses: [],
        preclinical_early_states: [],
        competing_mortality_tier: "STANDARD",
        child_pugh: "NONE",
        labs: {},
        planned_surgery: false,
        active_oncology: false,
        valvular_af: false,
      },
      exposures: {
        trigger_type: "PREEMPTIVE",
        active_drugs: [],
        planned_drugs: [],
        chronic_tolerated_drugs: [],
        alcohol_use: "NONE",
      },
      variants: [
        {
          gene: "BRCA1",
          variant: "c.5266dupC",
          hgvs_c: "NM_007294.4:c.5266dupC",
          rsid: "rs80357906",
          af_pop_matched: 0.00018,
          probed_directly: true,
          source_label: "tellmeGen GSA v3 (raw)",
        },
        {
          gene: "MTHFR",
          variant: "C677T",
          genotype: "TT",
          rsid: "rs1801133",
          source_label: "tellmeGen GSA v3 (raw)",
        },
      ],
      prs_inputs: [{ domain: "CAD", percentile: 94.0 }],
      audience: "PATIENT_PLAIN",
    },
  },
  {
    id: "slice2_asn6_warfarin",
    badge: "Corte 2 · Geriatría EAS STAT",
    title: "Hombre 75 a. EAS (ASN-6) + tellmeGen (Warfarina -> DOAC + BARCODE1)",
    subtitle: "Compuerta FA no valvular -> DOAC hoy (reduce HIC 50 %), pantoprazol CYP2C19 PM y descarte BARCODE1 fuera de ventana.",
    request: {
      case_id: "DEMO_SLICE_2_ASN6",
      assay: {
        platform: "DTC_ARRAY_RAW",
        lab_grade: "DTC_OR_RESEARCH",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
      },
      patient: {
        age: 75,
        sex: "M",
        ancestry_weights: { EAS: 1.0 },
        prior_stroke: true,
        family_history_premature: [],
        established_diagnoses: ["FA_NO_VALVULAR", "AF"],
        preclinical_early_states: [],
        competing_mortality_tier: "MODERATE_COMORBID",
        child_pugh: "NONE",
        egfr: 58,
        labs: {},
        planned_surgery: false,
        active_oncology: false,
        valvular_af: false,
      },
      exposures: {
        trigger_type: "NEW_RX",
        active_drugs: ["pantoprazol"],
        planned_drugs: ["warfarina"],
        chronic_tolerated_drugs: ["pantoprazol"],
        alcohol_use: "NONE",
      },
      variants: [
        { gene: "VKORC1", variant: "-1639G>A", genotype: "A/A", rsid: "rs9923231", probed_directly: true, af_pop_matched: 0.89 },
        { gene: "CYP2C9", diplotype: "*1/*3", rsid: "rs1057910", probed_directly: true, af_pop_matched: 0.04 },
        { gene: "CYP2C19", diplotype: "*2/*3", rsid: "rs4244285", probed_directly: true, af_pop_matched: 0.35 },
        { gene: "HLA-B*15:02", genotype: "NEG", is_negative_report: true },
      ],
      prs_inputs: [{ domain: "PROSTATE_BARCODE1", percentile: 93.0 }],
      audience: "GP_PRIMARY_CARE_1PAGE",
    },
  },
  {
    id: "slice3_asn2_wgs",
    badge: "Corte 3 · WGS CLIA SAS",
    title: "Hombre 37 a. SAS (ASN-2) + WGS 30x CLIA (Lp(a) 190 + G6PD×HbA1c + APOE Bóveda)",
    subtitle: "Anula PREVENT 2,8 % con SAS+Lp(a)+CAD p96, reemplaza HbA1c por OGTT (G6PD XY) y protege APOE ε4/ε4 en bóveda PIN.",
    request: {
      case_id: "DEMO_SLICE_3_ASN2",
      assay: {
        platform: "WGS_30X_SHORT",
        lab_grade: "CLIA_CAP_CLINICAL",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
      },
      patient: {
        age: 37,
        sex: "M",
        ancestry_weights: { SAS: 1.0 },
        bmi: 26.5,
        prior_stroke: false,
        family_history_premature: ["CAD_PREMATURE"],
        established_diagnoses: [],
        preclinical_early_states: ["PREDIABETES"],
        competing_mortality_tier: "STANDARD",
        child_pugh: "NONE",
        labs: { prevent_10y_pct: 2.8, lpa_mg_dl: 190.0 },
        planned_surgery: false,
        active_oncology: false,
        valvular_af: false,
      },
      exposures: {
        trigger_type: "PREEMPTIVE",
        active_drugs: [],
        planned_drugs: [],
        chronic_tolerated_drugs: [],
        alcohol_use: "NONE",
      },
      variants: [
        { gene: "G6PD", variant: "G6PD_Med_rs5030868", genotype: "Med", rsid: "rs5030868", dp: 34, gq: 99, build: "GRCh38" },
        { gene: "CYP2C19", diplotype: "*2/*2", rsid: "rs4244285", dp: 41, gq: 99, build: "GRCh38" },
        { gene: "APOE", genotype: "e4/e4", rsid: "rs429358", dp: 36, gq: 99, build: "GRCh38" },
        { gene: "LDLR", is_negative_report: true, dp: 38, gq: 99, build: "GRCh38" },
      ],
      prs_inputs: [{ domain: "CAD", percentile: 96.0 }],
      audience: "PATIENT_PLAIN",
    },
  },
  {
    id: "slice4_multi_vus_ddi",
    badge: "Corte 4 · Multi-Prueba + VUS + DDI",
    title: "Fusión DTC + Sanger 1-Sitio + Panel CLIA (VUS PALB2 + MLH1 + Bupropión DDI)",
    subtitle: "Muestra reconciliación multi-fuente (Sanger 1-sitio sin falso-verde), carril VUS con .ics 12m, cascada CLIA y fenoconversión DDI.",
    request: {
      case_id: "DEMO_SLICE_4_MULTI",
      assay: {
        platform: "DTC_ARRAY_RAW",
        lab_grade: "DTC_OR_RESEARCH",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
      },
      patient: {
        age: 44,
        sex: "F",
        postmenopausal: false,
        ancestry_weights: { EUR: 0.72, AMR: 0.24, AFR: 0.04 },
        prior_stroke: false,
        family_history_premature: ["HBOC"],
        established_diagnoses: ["MDD"],
        preclinical_early_states: [],
        competing_mortality_tier: "STANDARD",
        child_pugh: "NONE",
        egfr: 82,
        crp_mg_l: 4,
        labs: {},
        planned_surgery: false,
        active_oncology: false,
        valvular_af: false,
      },
      exposures: {
        trigger_type: "CHRONIC_RX",
        active_drugs: ["bupropión", "escitalopram"],
        planned_drugs: [],
        chronic_tolerated_drugs: ["bupropión"],
        alcohol_use: "NONE",
      },
      variants: [
        {
          gene: "BRCA1",
          variant: "c.5266dupC",
          hgvs_c: "NM_007294.4:c.5266dupC",
          is_negative_report: true,
          assay_scope: "single_site_sanger",
          assay_override: { platform: "NGS_PANEL", lab_grade: "CLIA_CAP_CLINICAL", acquisition_mode: "PREEXISTING_IN_HAND", manifest_custom_probes: [] },
          source_label: "Sanger CLIA 1-sitio (2025)",
        },
        {
          gene: "MLH1",
          variant: "c.350C>T",
          hgvs_c: "NM_000249.4:c.350C>T",
          assay_override: { platform: "WGS_30X_SHORT", lab_grade: "CLIA_CAP_CLINICAL", acquisition_mode: "PREEXISTING_IN_HAND", manifest_custom_probes: [] },
          dp: 42,
          gq: 99,
          build: "GRCh38",
          source_label: "Panel/WGS CLIA (2025)",
        },
        {
          gene: "PALB2",
          variant: "c.1234G>A",
          hgvs_c: "NM_024675.4:c.1234G>A",
          clinical_classification: "VUS",
          clinvar_id: "VCV000123456",
          assay_override: { platform: "NGS_PANEL", lab_grade: "CLIA_CAP_CLINICAL", acquisition_mode: "PREEXISTING_IN_HAND", manifest_custom_probes: [] },
          source_label: "Panel CLIA (2025)",
        },
        {
          gene: "CYP2C19",
          diplotype: "*17/*17",
          probed_directly: true,
          af_pop_matched: 0.21,
          source_label: "tellmeGen GSA v3 (raw)",
        },
      ],
      prs_inputs: [
        { domain: "CAD", percentile: 88.0 },
        { domain: "PRS_MDD", percentile: 97.0 },
      ],
      audience: "GP_PRIMARY_CARE_1PAGE",
    },
  },
];
