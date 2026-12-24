"""Modular Pack v2.10.0 (Ola 2 Completa — 100% Clean-Room Commercial Expansion):
+64 high-impact missing INNs across all 14 WHO ATC chapters (vaulting catalog past 520 curated drugs:
dalteparin, heparin, ferric carboxymaltose, eltrombopag, testosterone, alfuzosin, tolterodine,
medroxyprogesterone, tibolone, raloxifene, carbimazole, octreotide, liothyronine, patiromer,
polystyrene sulfonate, ertapenem, posaconazole, piperacillin/tazobactam, cefixime, dicloxacillin,
flucloxacillin, minocycline, benzathine benzylpenicillin, praziquantel, secnidazole, permethrin,
minoxidil, clobetasol, fusidic acid, bimatoprost, roflumilast, promethazine, bromhexine,
dimenhydrinate, isosorbide dinitrate, trimetazidine, ciprofibrate, lovastatin, riociguat,
bumetanide, acarbose, canagliflozin, pancreatin, bisacodyl, cinitapride, ibandronate, flurbiprofen,
tenoxicam, nortriptyline, rivastigmine, flunarizine, hydromorphone, disulfiram, pyridostigmine,
varenicline, meperidine, anastrozole, abemaciclib, baricitinib, rituximab, infliximab, etanercept,
bicalutamide, ruxolitinib),
+8 high-frequency FDCs (BiDil, Anoro Ellipta, Dymista, Fortasec Plus, Actron Plus, Seglentis,
Ganfort, Combigan), +clean separation of Isosorbide Dinitrate & Combigan FDC,
+full CYP/P-gp/OATP phenoconversion roles, PD tags, ACB/sedative burden, organ/pregnancy/exposure alerts,
and pillbox/transversal schedule metadata.

GOVERNANCE & CLEAN-ROOM NOTICE:
- 100% original bibliographic reference synthesis exclusively from public regulatory sources:
  FDA SPL / DailyMed (U.S. Public Domain), AEMPS CIMA Fichas Técnicas (Spain RISP), EMA EPAR SmPC,
  WHO Essential Medicines List (EML / AWaRe), and CPIC CC0.
- ZERO verbatim copying and ZERO ingestion from copyrighted commercial or NC databases.
- 0% PHI & 100% No-SaMD.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# 1. Alias cleanup (separate Isosorbide Dinitrate from Mononitrate & Combigan from Brimonidine)
# ---------------------------------------------------------------------------
REMOVE_SINGLE_ALIASES_BY_INN_EN_V2100: dict[str, set[str]] = {
    "isosorbide mononitrate": {"dinitrato de isosorbida", "isordil"},
    "brimonidine": {"combigan"},
}

EXTRA_ALIASES_BY_INN_EN_V2100: dict[str, tuple[str, ...]] = {}


# ---------------------------------------------------------------------------
# 2. +64 High-Impact Missing Single INNs (Ola 2 Completa across all 14 ATC chapters)
# ---------------------------------------------------------------------------
def build_extra_drugs_v2100(DrugEntry: type) -> list:
    specs: list[tuple] = [
        # (inn_en, inn_es, rxcui, atc, class_es, aliases, red_flags, common, tips)

        # === ATC B / G / H / V (15) ===
        (
            "dalteparin", "Dalteparina", "67109", "B01AB04",
            "Anticoagulante HBPM subcutáneo (unidades UI · prevención y trombosis asociada a cáncer)",
            ("dalteparina", "dalteparin", "fragmin"),
            ("sangrado activo persistente, orina roja, heces negras o hematomas grandes", "descenso brusco de plaquetas"),
            ("pequeños moretones o molestia en zona de inyección subcutánea",),
            ("Se expresa siempre en Unidades Internacionales (UI, nunca mg); en CrCl <30 mL/min requiere control anti-Xa; evitar AINEs sin supervisión.",),
        ),
        (
            "heparin", "Heparina sódica no fraccionada (HNF)", "5224", "B01AB01",
            "Anticoagulante parenteral de elección en ERC grave/diálisis (ISMP alto riesgo UI)",
            ("heparina", "heparina sodica", "heparina sódica", "heparin", "heparin sodium", "liquemine", "hnf"),
            ("hemorragia activa o caída brusca de plaquetas (TIH)", "debilidad o arritmia (hiperkalemia si se prolonga junto a IECA/ARA-II)"),
            ("moretones en sitio de punción",),
            ("Medicamento de alto riesgo ISMP: verificar siempre concentración exacta del vial (1.000 vs 5.000 vs 25.000 UI) y monitorizar TTPa y plaquetas.",),
        ),
        (
            "ferric carboxymaltose", "Carboximaltosa férrica (Hierro IV)", "1441509", "B03AC06",
            "Hierro intravenoso de alta dosis (vigilar hipofosfatemia FGF-23 en cursos repetidos)",
            ("carboximaltosa ferrica", "carboximaltosa férrica", "ferric carboxymaltose", "ferinject", "injectafer"),
            ("dolor óseo progresivo, debilidad muscular marcada o fracturas (hipofosfatemia persistente en cursos repetidos)", "falta de aire, ronchas o mareo durante la infusión"),
            ("sabor metálico pasajero", "enrojecimiento facial o náuseas leves tras la infusión"),
            ("Tope habitual 1.000 mg por semana; controlar fósforo sérico si se repiten cursos en pocos meses y evitar extravasación (mancha permanente).",),
        ),
        (
            "eltrombopag", "Eltrombopag", "825429", "B02BX05",
            "Agonista del receptor de trombopoyetina oral (separar 2 h antes / 4 h después de calcio, hierro y lácteos)",
            ("eltrombopag", "revolade", "promacta"),
            ("piel u ojos amarillos o transaminasas elevadas (hepatotoxicidad)", "hinchazón/dolor de pierna o falta de aire (trombosis por plaquetas muy altas)"),
            ("dolor de cabeza", "náuseas o fatiga leve"),
            ("REGLA CRÍTICA DE ABSORCIÓN: separar al menos 2 horas ANTES o 4 horas DESPUÉS de lácteos, calcio, hierro, magnesio, zinc o antiácidos (reducen su efecto hasta 70 %).",),
        ),
        (
            "testosterone", "Testosterona (gel / inyectable)", "10379", "G03BA03",
            "Andrógeno hormonal (vigilar hematocrito, INR con warfarina y transferencia secundaria en gel)",
            ("testosterona", "testosterone", "nebido", "reandron", "testogel", "androgel", "sustanon", "testim"),
            ("hinchazón o dolor en pierna, falta de aire o dolor de pecho (policitemia/trombosis)", "signos de virilización en niños o mujeres convivientes por contacto con gel"),
            ("acné o piel grasa", "retención leve de líquidos", "cambios de ánimo o elevación del hematocrito"),
            ("En gel: lavar manos con agua y jabón tras aplicar y cubrir la zona con ropa seca para evitar transferencia accidental a niños o parejas; contraindicada en embarazo.",),
        ),
        (
            "alfuzosin", "Alfuzosina", "17300", "G04CA01",
            "Alfabloqueador urológico para HPB (CONTRAINDICADO con inhibidores fuertes CYP3A4 · vigilar QT)",
            ("alfuzosina", "alfuzosin", "benestan", "xatral", "uroxatral"),
            ("mareo intenso o desmayo al levantarse (hipotensión ortostática)", "palpitaciones o síncope (prolongación QT)"),
            ("mareo leve inicial", "fatiga o dolor de cabeza", "congestión nasal"),
            ("Tomar 10 mg LP inmediatamente DESPUÉS de la cena, tragado entero sin partir; contraindicada con inhibidores potentes CYP3A4 (claritromicina, itraconazol, ritonavir) y en hepatopatía moderada-grave.",),
        ),
        (
            "tolterodine", "Tolterodina", "203150", "G04BD07",
            "Antimuscarínico para vejiga hiperactiva (ACB 3 · sustrato CYP2D6/3A4 · vigilar QT y mayores)",
            ("tolterodina", "tolterodine", "detrusitol", "detrol", "urotrol"),
            ("confusión aguda, delirio o incapacidad para orinar (retención urinaria)", "palpitaciones o mareo (prolongación QT)"),
            ("boca muy seca", "estreñimiento", "visión borrosa o somnolencia"),
            ("Alta carga anticolinérgica (ACB 3): evitar en ≥65 años y con donepezilo; con inhibidores potentes CYP3A4 (claritromicina, itraconazol, ritonavir) reducir tope a 2 mg/día.",),
        ),
        (
            "medroxyprogesterone", "Medroxiprogesterona acetato (MPA)", "6691", "G03DA02",
            "Progestágeno oral o inyectable trimestral (vigilar densidad ósea y uso prolongado a dosis altas)",
            ("medroxiprogesterona", "medroxyprogesterone", "provera", "depo-provera", "depo provera", "sayana"),
            ("dolor o hinchazón en pierna o falta de aire (trombosis)", "cefalea persistente nueva o cambios visuales (alerta EMA meningioma en uso prolongado a dosis altas)"),
            ("cambios o ausencia de sangrado menstrual", "aumento leve de peso o sensibilidad mamaria"),
            ("La presentación inyectable trimestral (DMPA) mantiene su eficacia anticonceptiva incluso con inductores CYP3A4 (carbamazepina/rifampicina); reevaluar densidad ósea si supera 2 años.",),
        ),
        (
            "tibolone", "Tibolona", "38126", "G03CX01",
            "Terapia hormonal sintética para síntomas menopáusicos (potencia warfarina/acenocumarol)",
            ("tibolona", "tibolone", "boltin", "livial", "livifem"),
            ("sangrado vaginal inesperado postmenopáusico", "dolor/hinchazón en pierna, falta de aire o síntomas de ictus (mayor riesgo >60 años)", "sangrado fácil si tomas warfarina/Sintrom"),
            ("molestia mamaria o dolor pélvico leve", "aumento leve de peso"),
            ("Tomar 1 comprimido (2,5 mg) al día a la misma hora; puede aumentar la actividad fibrinolítica y potenciar a warfarina/acenocumarol (controlar INR).",),
        ),
        (
            "raloxifene", "Raloxifeno", "74170", "G03XC01",
            "Modulador selectivo de receptores estrogénicos (osteoporosis · riesgo TEV · evitar colestiramina)",
            ("raloxifeno", "raloxifene", "evista", "optruma"),
            ("dolor o hinchazón en pantorrilla, falta de aire súbita o dolor torácico (trombosis/embolia)", "debilidad súbita facial o de un brazo"),
            ("sofocos", "calambres en las piernas", "hinchazón leve de pies"),
            ("Suspender ≥72 horas antes de inmovilización prolongada o cirugía mayor; EVITAR colestiramina (reduce su absorción ~60 %) y vigilar INR con warfarina.",),
        ),
        (
            "carbimazole", "Carbimazol (Neo-Tomizol)", "2008", "H03BB01",
            "Antitiroideo profármaco de metimazol (vigilar fiebre/odinofagia, pancreatitis y 1.er trimestre embarazo)",
            ("carbimazol", "carbimazole", "neo-tomizol", "neo tomizol", "neotomizol", "neo-mercazole"),
            ("fiebre, dolor de garganta severo o llagas bucales (agranulocitosis — hemograma urgente)", "dolor abdominal superior intenso con vómitos (pancreatitis aguda — alerta EMA)", "piel u ojos amarillos"),
            ("erupción cutánea leve o picor", "molestia articular o gástrica leve"),
            ("Profármaco de metimazol (5 mg carbimazol ≈ 3 mg metimazol): acudir urgente ante fiebre/dolor de garganta o dolor abdominal agudo; evitar en 1.er trimestre de embarazo (preferir propiltiouracilo).",),
        ),
        (
            "octreotide", "Octreotida", "7617", "H01CB02",
            "Análogo de somatostatina (baja niveles de ciclosporina · vigilar glucemia y bradicardia)",
            ("octreotida", "octreotide", "sandostatin", "sandostatina", "sandostatin lar"),
            ("pulso muy lento o mareo/síncope (bradicardia/QT con betabloqueadores o amiodarona)", "hipoglucemia o hiperglucemia marcada en diabetes", "dolor abdominal fuerte en lado derecho (cálculos biliares)"),
            ("diarrea, heces pálidas o cólicos abdominales", "dolor en el sitio de inyección"),
            ("Reduce la absorción intestinal de ciclosporina (riesgo de rechazo) y modifica los requerimientos de insulina/sulfonilureas.",),
        ),
        (
            "liothyronine", "Liotironina (Hormona tiroidea T3)", "10814", "H03AA02",
            "Hormona tiroidea T3 de acción rápida (TRAMPA UNIDAD mcg vs mg · riesgo cardíaco en mayores)",
            ("liotironina", "liothyronine", "t3 tiroidea", "cytomel", "triyotex", "cynomel"),
            ("palpitaciones rápidas, dolor de pecho, temblor intenso o nerviosismo extremo (tirotoxicosis/isquemia cardíaca)",),
            ("sudoración o insomnio si la dosis es alta", "pérdida de peso"),
            ("Atención estricta a la unidad: se prescribe en microgramos (5–25 mcg, NUNCA mg). Separar ≥4 h de calcio, hierro, sucralfato y sevelámero; vigilar INR con warfarina.",),
        ),
        (
            "patiromer", "Patirómero", "1716057", "V03AE09",
            "Quelante de potasio sin sodio (SEPARAR ≥3 HORAS de otros fármacos orales · vigilar magnesio)",
            ("patiromero", "patirómero", "patiromer", "veltassa"),
            ("calambres intensos, palpitaciones o debilidad (hipopotasemia o hipomagnesemia severa)", "estreñimiento severo persistente"),
            ("estreñimiento leve", "hipomagnesemia leve", "molestia abdominal"),
            ("REGLA FDA/EMA: separar al menos 3 HORAS antes o después de otros medicamentos orales (ciprofloxacino, levotiroxina, metformina, micofenolato, telmisartán, betabloqueadores); conservar en refrigerador.",),
        ),
        (
            "polystyrene sulfonate", "Poliestireno sulfonato cálcico / sódico", "9910", "V03AE01",
            "Resina quelante de potasio (ALERTA necrosis colónica con sorbitol · separar ≥3–6 h de fármacos)",
            ("poliestireno sulfonato", "polystyrene sulfonate", "resincalcio", "kayexalate", "sorbisterit", "kalimate"),
            ("dolor abdominal intenso, distensión, sangre en heces o estreñimiento severo (riesgo de necrosis colónica)", "calambres o arritmia (hipopotasemia/hipomagnesemia crítica con digoxina)"),
            ("estreñimiento", "náuseas o mal sabor", "pérdida de apetito"),
            ("NUNCA administrar con sorbitol (riesgo grave de necrosis intestinal); separar ≥3 h (≥6 h si gastroparesia) de levotiroxina, litio, digoxina y antibióticos.",),
        ),

        # === ATC J / P / D / S / R (19) ===
        (
            "ertapenem", "Ertapenem", "325642", "J01DH03",
            "Antibiótico carbapenémico 1×/día IV/IM (CONTRAINDICADO con ácido valproico · ajuste renal)",
            ("ertapenem", "invanz"),
            ("convulsiones o recaída de epilepsia (en especial junto a ácido valproico o en ERC)", "diarrea acuosa grave", "reacción alérgica"),
            ("diarrea o náuseas leves", "molestia en sitio de infusión/inyección", "dolor de cabeza"),
            ("CONTRAINDICADO con ácido valproico: desploma valproato >60–80 % causando estatus epiléptico. Reducir a 500 mg/día si CrCl ≤30 mL/min.",),
        ),
        (
            "imipenem", "Imipenem / Cilastatina", "5690", "J01DH51",
            "Antibiótico carbapenémico IV (CONTRAINDICADO con ácido valproico · mayor riesgo convulsivo en ERC)",
            ("imipenem", "imipenem cilastatina", "imipenem/cilastatina", "imipenem cilastatin", "imipenem/cilastatin", "tienam", "primaxin", "cilastatina imipenem"),
            ("convulsiones o estatus epiléptico (en especial junto a ácido valproico o ERC)", "diarrea acuosa grave", "reacción alérgica"),
            ("náuseas o diarrea leve", "molestia en sitio de infusión"),
            ("CONTRAINDICADO con ácido valproico: desploma niveles de valproato >60–80 % con persistencia 7–14 días post-suspensión. Ajustar dosis en ERC para reducir riesgo de convulsiones.",),
        ),
        (
            "posaconazole", "Posaconazol", "282446", "J02AC04",
            "Antifúngico triazol potente inhibidor CYP3A4/P-gp (comprimidos DR ≠ suspensión oral · vigilar QT)",
            ("posaconazol", "posaconazole", "noxafil"),
            ("piel u ojos amarillos (hepatotoxicidad)", "palpitaciones o mareo súbito (QT prolongado)", "calambres musculares si se combinó con estatinas"),
            ("náuseas o diarrea leve", "dolor de cabeza", "hipopotasemia leve"),
            ("NO intercambiar comprimidos gastrorresistentes (300 mg c/24 h) con suspensión oral (dosis y dependencia del pH distintas). Múltiples interacciones mayores CYP3A4/P-gp (simvastatina, tacrolimus, ciclosporina, ACOD).",),
        ),
        (
            "piperacillin/tazobactam", "Piperacilina / Tazobactam", "152834", "J01CR05",
            "Antibiótico beta-lactámico antipseudomónico IV (riesgo AKI con vancomicina · ajuste renal)",
            ("piperacilina tazobactam", "piperacilina/tazobactam", "piperacillin tazobactam", "piperacillin/tazobactam", "tazocel", "tazocin", "zosyn", "piptazo"),
            ("disminución de orina o subida rápida de creatinina (en especial junto a vancomicina)", "erupción cutánea grave o anafilaxia (alergia a penicilinas)", "sangrado inusual"),
            ("diarrea leve", "náuseas", "exantema leve"),
            ("Vigilar estrechamente función renal si se combina con vancomicina (sinergia nefrotóxica), evitar junto a metotrexato en dosis altas y ajustar si CrCl ≤40 mL/min.",),
        ),
        (
            "cefixime", "Cefixima", "25033", "J01DD08",
            "Antibiótico cefalosporina oral de 3.ª generación (ajuste renal · frasco pediátrico 100 mg/5 mL)",
            ("cefixima", "cefixime", "denvar", "necopen", "longacef", "fixim", "suprax"),
            ("diarrea acuosa persistente con fiebre", "erupción cutánea extensa o hinchazón (alergia)", "subida del INR si tomas warfarina"),
            ("heces blandas o diarrea leve", "dolor abdominal leve o náuseas"),
            ("Completar todos los días indicados; en pediatría confirmar frasco 100 mg/5 mL y usar jeringa oral; ajustar dosis si CrCl <60 mL/min.",),
        ),
        (
            "dicloxacillin", "Dicloxacilina", "3356", "J01CF01",
            "Penicilina antiestafilocócica oral (tomar en ayunas · puede bajar el INR de warfarina)",
            ("dicloxacilina", "dicloxacillin", "posipen", "brispen", "diclocil", "dynapen"),
            ("urticaria, hinchazón de labios o dificultad para respirar (alergia a penicilinas)", "diarrea acuosa grave", "descenso del INR en usuarios de warfarina"),
            ("molestia estomacal o diarrea leve", "náuseas"),
            ("Tomar 1 hora antes o 2 horas después de comidas con agua (el alimento reduce su absorción); confirmar frasco pediátrico (125 vs 250 mg/5 mL) y vigilar INR con warfarina.",),
        ),
        (
            "flucloxacillin", "Flucloxacilina", "4448", "J01CF05",
            "Penicilina antiestafilocócica (ALERTA EMA acidosis con paracetamol crónico · vigilar hígado)",
            ("flucloxacilina", "flucloxacillin", "floxapen"),
            ("respiración rápida y profunda, confusión o malestar severo si tomas paracetamol continuo (acidosis metabólica por 5-oxoprolina — alerta EMA)", "piel u ojos amarillos (hepatitis colestásica incluso semanas después)", "alergia a penicilinas"),
            ("molestia gastrointestinal leve", "erupción leve"),
            ("Tomar en ayunas (1 h antes o 2 h después de comer); evitar dosis altas/prolongadas de paracetamol simultáneas en mayores, ERC o desnutrición; puede bajar niveles de warfarina y voriconazol.",),
        ),
        (
            "minocycline", "Minociclina", "6980", "J01AA08",
            "Antibiótico tetraciclina (CONTRAINDICADA con isotretinoína/acitretina, embarazo y <8 años)",
            ("minociclina", "minocycline", "minocin", "solodyn"),
            ("dolor de cabeza intenso con visión borrosa (pseudotumor cerebri — contraindicada con isotretinoína/acitretina)", "mareo vestibular severo", "piel amarilla o dolor articular/fiebre (lupus medicamentoso)"),
            ("mareo o vértigo leve al inicio", "fotosensibilidad", "pigmentación gris-azulada en uso prolongado"),
            ("Separar ≥2–3 h de lácteos, calcio, hierro, magnesio o antiácidos y no acostarse durante 30 min; contraindicada en embarazo, niños <8 años y junto a retinoides orales.",),
        ),
        (
            "benzathine benzylpenicillin", "Penicilina G benzatina", "7982", "J01CE08",
            "Penicilina de depósito exclusivamente INTRAMUSCULAR profunda (NUNCA vía IV)",
            ("penicilina g benzatina", "penicilina benzatina", "penicilina benzatinica", "benzathine benzylpenicillin", "benzathine penicillin", "benzetacil", "penilevel", "bicillin"),
            ("reacción alérgica inmediata (anafilaxia)", "fiebre y malestar agudo en las primeras 24 h al tratar sífilis (reacción de Jarisch-Herxheimer)", "ALERTA VITAL: jamás inyectar vía intravenosa o intraarterial"),
            ("dolor o endurecimiento temporal en el glúteo",),
            ("Administración EXCLUSIVAMENTE intramuscular profunda (glúteo); tratamiento esencial de elección en sífilis (incluyendo embarazo) y prevención de fiebre reumática.",),
        ),
        (
            "praziquantel", "Praziquantel", "8628", "P02BA01",
            "Antiparasitario esencial OMS (CONTRAINDICADO con rifampicina · pierde eficacia con inductores CYP3A4)",
            ("praziquantel", "biltricide", "cisticid", "cesol"),
            ("convulsiones o cefalea intensa al tratar neurocisticercosis (requiere corticoides y supervisión especializada)", "reacción alérgica o arritmia leve"),
            ("mareo o somnolencia", "dolor abdominal o náuseas", "sabor muy amargo"),
            ("Tomar CON comida tragando los comprimidos rápido sin masticar (sabor extremadamente amargo); CONTRAINDICADO con rifampicina y pierde eficacia con carbamazepina/fenitoína/dexametasona.",),
        ),
        (
            "secnidazole", "Secnidazol", "36236", "P01AB07",
            "Antiparasitario nitroimidazol dosis única de vida media larga (cero alcohol ≥72 h)",
            ("secnidazol", "secnidazole", "secnidal", "flagentyl", "bianos", "solosec"),
            ("vómitos intensos, rubor y taquicardia con alcohol (efecto disulfiram prolongado)", "sangrado fácil con warfarina o temblor con litio"),
            ("sabor metálico", "náuseas o dolor abdominal leve", "dolor de cabeza"),
            ("Dosis única habitual de 2 g en adultos tomada con comida; mantener CERO alcohol durante al menos 72 horas y evitar en 1.er trimestre de embarazo.",),
        ),
        (
            "permethrin", "Permetrina (tópica 1 % / 5 %)", "8089", "P03AC04",
            "Antiparasitario tópico de 1.ª línea (escabiosis 5 % vs piojos 1 % · evitar <2 meses)",
            ("permetrina", "permethrin", "sarcop", "kwell", "elimite", "permetrina crema"),
            ("irritación cutánea intensa o reacción alérgica", "uso accidental en ojos o lactantes <2 meses"),
            ("picor o ardor pasajero (en sarna el picor puede persistir 2–4 semanas tras curar)",),
            ("Confirmar concentración exacta: 5 % crema (todo el cuerpo del cuello a los pies 8–14 h para sarna, repetir al día 7) vs 1 % loción (solo cuero cabelludo para piojos); evitar en <2 meses.",),
        ),
        (
            "minoxidil", "Minoxidil (oral dosis baja / tópico)", "6984", "D11AX01",
            "Vasodilatador / alopecia (diferenciar oral 0,625–5 mg vs tópico 2–5 % · vigilar presión y edema)",
            ("minoxidil", "regaine", "lacovin", "alopexy", "rogaine", "loniten"),
            ("hinchazón rápida de tobillos/cara, aumento súbito de peso o falta de aire / dolor torácico (retención hídrica/derrame pericárdico)", "mareo fuerte al levantarse o taquicardia", "ingestión accidental por niños o mascotas (muy tóxico para gatos)"),
            ("hipertricosis (vello facial/corporal en uso oral)", "irritación local del cuero cabelludo (tópico)", "caída transitoria inicial de cabello (shedding)"),
            ("Confirmar si la pauta es tópica (2–5 %) u oral a dosis baja (0,625–5 mg/día); precaución con antihipertensivos y sildenafilo/tadalafilo por hipotensión aditiva; mantener lejos de niños y gatos.",),
        ),
        (
            "clobetasol", "Clobetasol propionato (tópico)", "2590", "D07AD01",
            "Corticoide tópico de muy alta potencia (máx. 14 días / ≤50 g por semana · evitar rostro y niños)",
            ("clobetasol", "clovate", "decloban", "clobex", "dermovate", "temovate"),
            ("adelgazamiento severo de piel, estrías o signos de absorción sistémica (cara redondeada, fatiga, glucosa alta — agravado con ritonavir/itraconazol)",),
            ("ardor local pasajero o sequedad de piel",),
            ("Usar capa fina máximo 2 semanas y sin superar 50 g/semana; evitar en rostro, pliegues, oclusión y niños pequeños.",),
        ),
        (
            "fusidic acid", "Ácido fusídico (tópico / sistémico)", "4608", "D06AX01",
            "Antibiótico antiestafilocócico (vía sistémica CONTRAINDICADA con estatinas → rabdomiólisis fatal)",
            ("acido fusidico", "ácido fusídico", "fusidic acid", "fucidine", "fucidin", "fusimed"),
            ("dolor muscular intenso generalizado, debilidad u orina oscura tipo té (rabdomiólisis si se toma vía oral/IV junto a cualquier estatina)", "piel amarilla o sangrado si usas warfarina"),
            ("irritación local leve (crema/pomada)", "náuseas o diarrea (vía oral)"),
            ("ALERTA EMA/AEMPS: la vía sistémica (comprimidos/IV) está CONTRAINDICADA con TODAS las estatinas (simvastatina, atorvastatina, rosuvastatina) — pausar la estatina y esperar 7 días tras terminar ácido fusídico. La crema tópica en zonas pequeñas tiene mínima absorción.",),
        ),
        (
            "bimatoprost", "Bimatoprost (gotas oftálmicas)", "284799", "S01EE03",
            "Colirio análogo de prostaglandina para glaucoma (SOLO 1 gota por la noche)",
            ("bimatoprost", "lumigan"),
            ("dolor ocular, disminución visual o inflamación intraocular",),
            ("enrojecimiento ocular leve", "oscurecimiento gradual de iris/párpado y crecimiento de pestañas"),
            ("Aplicar 1 sola gota por la noche (aplicar 2 veces/día empeora la eficacia); retirar lentes de contacto y esperar 15 min antes de volver a ponerlos.",),
        ),
        (
            "roflumilast", "Roflumilast", "1092422", "R03DX07",
            "Inhibidor oral de PDE4 para EPOC grave (vigilar peso, ánimo/insomnio e inductores/inhibidores CYP)",
            ("roflumilast", "daxas", "daliresp"),
            ("tristeza profunda, ansiedad severa, insomnio intenso o pensamientos autolesivos (consultar de inmediato)", "pérdida de peso involuntaria marcada"),
            ("diarrea o náuseas en las primeras semanas", "pérdida de apetito", "dolor de cabeza"),
            ("No es un inhalador de rescate para crisis agudas de ahogo; contraindicado en hepatopatía moderada-grave (Child-Pugh B/C) y pierde eficacia con rifampicina/carbamazepina/fenitoína.",),
        ),
        (
            "promethazine", "Prometazina", "8745", "R06AD02",
            "Antihistamínico fenotiazínico muy sedante (CONTRAINDICADO <2 años · riesgo respiratorio, QT y ACB 3)",
            ("prometazina", "promethazine", "fenergan", "phenergan"),
            ("respiración muy lenta o somnolencia extrema (CONTRAINDICADA en menores de 2 años — alerta FDA Boxed)", "confusión o caídas en ≥65 años", "palpitaciones o desmayo (QT)"),
            ("somnolencia intensa", "boca seca y visión borrosa", "mareo al ponerse de pie"),
            ("ESTRICTAMENTE CONTRAINDICADA en niños menores de 2 años (riesgo fatal de depresión respiratoria); evitar en ≥65 años y junto a opioides, benzodiacepinas o alcohol.",),
        ),
        (
            "bromhexine", "Bromhexina", "1744", "R05CB02",
            "Mucolítico oral (profármaco de ambroxol · contraindicado en menores de 2 años)",
            ("bromhexina", "bromhexine", "bisolvon", "mucosina"),
            ("erupción cutánea extensa con ampollas o lesiones en mucosas (alerta EMA muy rara)", "dificultad respiratoria en lactantes"),
            ("náuseas o molestia estomacal leve",),
            ("Contraindicada en menores de 2 años (AEMPS/EMA); beber abundante agua ayuda a fluidificar secreciones; evitar duplicar con ambroxol.",),
        ),
        (
            "dimenhydrinate", "Dimenhidrinato", "3444", "R06AA11",
            "Antihistamínico antiemético/cinetosis (ACB 3 · muy sedante · evitar duplicar con difenhidramina)",
            ("dimenhidrinato", "dimenhydrinate", "dramamine", "biodramina", "mareol", "gravol"),
            ("confusión aguda, retención urinaria o caídas en adultos mayores", "somnolencia extrema junto a alcohol, benzodiacepinas u opioides"),
            ("somnolencia marcada", "boca seca", "visión borrosa leve"),
            ("Contiene difenhidramina (no duplicar con antigripales nocturnos ni otros sedantes); tomar 30–60 min antes de viajar; evitar conducir si causa sueño y evitar uso rutinario en ≥65 años.",),
        ),

        # === ATC A / C / M (14) ===
        (
            "isosorbide dinitrate", "Dinitrato de isosorbida (Nitrato)", "6058", "C01DA08",
            "Nitrato vasodilatador antianginoso/IC (CONTRAINDICADO con sildenafilo/tadalafilo/riociguat)",
            ("dinitrato de isosorbida", "isosorbide dinitrate", "isordil", "iso-lacer", "isoket", "medocor", "angidil"),
            ("mareo severo, desmayo o caída crítica de presión (NUNCA combinar con sildenafilo, tadalafilo ni riociguat)", "dolor de pecho que no cede tras 5–15 min (urgencias)"),
            ("dolor de cabeza pulsátil inicial", "rubor facial", "mareo leve al levantarse"),
            ("ESTRICTAMENTE CONTRAINDICADO con sildenafilo, tadalafilo y riociguat (hipotensión mortal). En pauta oral crónica dejar ventana libre nocturna (10–14 h) para evitar tolerancia.",),
        ),
        (
            "trimetazidine", "Trimetazidina", "20528", "C01EB15",
            "Antianginoso metabólico (ALERTA EMA parkinsonismo · contraindicada en Parkinson y CrCl <30)",
            ("trimetazidina", "trimetazidine", "idaptan", "vastarel", "vastarel mr", "cardimax"),
            ("temblor nuevo, rigidez, lentitud al caminar o inestabilidad/caídas (parkinsonismo inducido — suspender y consultar)",),
            ("mareo o dolor de cabeza leve", "molestia digestiva leve"),
            ("ALERTA EMA/AEMPS: contraindicada en enfermedad de Parkinson, temblor, piernas inquietas e insuficiencia renal grave (CrCl <30 mL/min); tomar con las comidas.",),
        ),
        (
            "ciprofibrate", "Ciprofibrato", "2548", "C10AB08",
            "Fibrato hipolipemiante para triglicéridos altos (vigilar músculos con estatinas e INR con warfarina)",
            ("ciprofibrato", "ciprofibrate", "hiperlipen", "estaprol", "oroxadin", "lipless"),
            ("dolor muscular intenso, debilidad u orina oscura (miopatía/rabdomiólisis si se suma a estatinas)", "sangrado inusual con warfarina/acenocumarol"),
            ("molestia digestiva o dolor de cabeza leve",),
            ("Dosis habitual 100 mg/día; contraindicado en insuficiencia renal o hepática grave y evitar combinar con estatinas en dosis altas (valorar fenofibrato si se requiere asociación).",),
        ),
        (
            "lovastatin", "Lovastatina", "6472", "C10AA02",
            "Estatina sustrato ultrasensible CYP3A4 (CPIC SLCO1B1 · tomar CON la cena · múltiples DDIs)",
            ("lovastatina", "lovastatin", "mevacor", "nergadan"),
            ("dolor muscular intenso inexplicable, debilidad u orina color té oscuro (rabdomiólisis)", "piel u ojos amarillos"),
            ("dolores musculares leves", "molestia digestiva leve"),
            ("Tomar SIEMPRE CON la cena (el alimento aumenta absorción); CONTRAINDICADA con claritromicina, itraconazol, ritonavir, Paxlovid, ciclosporina y gemfibrozilo; tope ≤20 mg con diltiazem/verapamilo/amiodarona.",),
        ),
        (
            "riociguat", "Riociguat", "1439817", "C02KX05",
            "Estimulador de guanilato ciclasa para HAP/HPTEC (CONTRAINDICADO con nitratos, PDE5i y embarazo)",
            ("riociguat", "adempas"),
            ("desmayo o caída brusca de presión (CONTRAINDICADO con nitratos, sildenafilo y tadalafilo)", "tos con sangre (hemoptisis)", "sospecha de embarazo (teratógeno estricto)"),
            ("dolor de cabeza o mareo", "acidez/reflujo", "hinchazón leve de tobillos"),
            ("CONTRAINDICADO con TODOS los nitratos, nicorandil, sildenafilo/tadalafilo y en embarazo. Fumar reduce sus niveles >50 %; separar ≥1 h de antiácidos con aluminio/magnesio.",),
        ),
        (
            "bumetanide", "Bumetanida", "1808", "C03CA02",
            "Diurético de asa de alta potencia (1 mg ≈ 40 mg de furosemida · vigilar potasio y litio)",
            ("bumetanida", "bumetanide", "fordiuran", "miccil", "bumex"),
            ("calambres intensos, debilidad o palpitaciones (hipopotasemia — peligroso con digoxina o QT)", "mareo severo, deshidratación o zumbido de oídos"),
            ("aumento rápido de la orina", "mareo leve al levantarse"),
            ("ATENCIÓN CONVERSIÓN 40:1: 1 mg de bumetanida equivale aproximadamente a 40 mg de furosemida. Tomar por la mañana (2.ª dosis antes de las 15:00) y vigilar potasio, litio y AINEs.",),
        ),
        (
            "acarbose", "Acarbosa", "16681", "A10BF01",
            "Inhibidor de alfa-glucosidasa para diabetes tipo 2 (en hipoglucemia SOLO sirve glucosa pura, no azúcar común)",
            ("acarbosa", "acarbose", "glucobay", "glumida", "precose", "sincrosa"),
            ("hipoglucemia si se combina con insulina o sulfonilureas (RESCATE EXCLUSIVO CON GLUCOSA/DEXTROSA — el azúcar de mesa/sacarosa NO funciona)", "ictericia en uso crónico a dosis altas"),
            ("gases/flatulencia y distensión abdominal (frecuentes al inicio)", "diarrea leve"),
            ("Tomar justo con el PRIMER BOCADO de cada comida principal; si ocurre hipoglucemia (con insulina/glibenclamida), tratar únicamente con tabletas/gel de glucosa pura (dextrosa) o leche, ya que acarbosa bloquea el azúcar común.",),
        ),
        (
            "canagliflozin", "Canagliflozina", "1373458", "A10BK02",
            "Antidiabético SGLT2 cardioprotector/nefroprotector (regla SADMANS · vigilar digoxina y rifampicina)",
            ("canagliflozina", "canagliflozin", "invokana", "prominad"),
            ("náuseas, vómitos, dolor abdominal o aliento afrutado aun con glucosa normal (cetoacidosis euglucémica)", "heridas, úlceras o dolor nuevo en pies", "mareo intenso por deshidratación"),
            ("aumento de orina", "infecciones genitales por hongos (candidiasis)", "sed leve"),
            ("Tomar antes de la primera comida del día; pausar ante vómitos/diarrea intensos o cirugía (regla SADMANS); revisar pies periódicamente y limitar a 100 mg/día si TFG <60 mL/min.",),
        ),
        (
            "pancreatin", "Pancreatina (Enzimas pancreáticas)", "7828", "A09AA02",
            "Enzimas digestivas para insuficiencia pancreática exocrina (tomar SIEMPRE durante cada comida)",
            ("pancreatina", "pancreatin", "enzimas pancreaticas", "kreon", "creon", "pankreoflat"),
            ("dolor abdominal intenso persistente o estreñimiento severo (dosis excesivas)",),
            ("molestia abdominal leve", "gases o cambio en consistencia de heces"),
            ("Tomar SIEMPRE junto a cada comida y colación, tragando las cápsulas enteras con líquido frío/tibio (nunca masticar las microesferas ni mezclar con comidas muy calientes o alcalinas); separar de acarbosa.",),
        ),
        (
            "bisacodyl", "Bisacodilo", "1598", "A06AB02",
            "Laxante estimulante de uso corto (separar ≥1–2 h de antiácidos, IBP y lácteos · no masticar)",
            ("bisacodilo", "bisacodyl", "dulcolax", "dulco-laxo", "dulco laxo", "anulax", "modaton"),
            ("calambres abdominales severos o debilidad/palpitaciones por abuso crónico (hipopotasemia crítica con digoxina)", "dolor abdominal agudo o sangrado rectal"),
            ("cólicos abdominales leves", "diarrea transitoria"),
            ("Tragar entero sin partir ni masticar y separar ≥1–2 horas de leche, antiácidos o famotidina/IBP (disuelven la cubierta entérica causando irritación gástrica). Uso breve.",),
        ),
        (
            "cinitapride", "Cinitaprida", "21831", "A03FA08",
            "Procinético digestivo (sustrato CYP3A4/CYP2C8 · vigilar QT, macrólidos y síntomas extrapiramidales)",
            ("cinitaprida", "cinitapride", "cidine", "blaston", "pemix"),
            ("temblor, rigidez, movimientos involuntarios o inquietud motora (síntomas extrapiramidales)", "palpitaciones o mareo súbito (QT con claritromicina/azoles/amiodarona)"),
            ("somnolencia leve", "diarrea leve"),
            ("Tomar 15 minutos antes de las comidas en cursos acotados; evitar junto a inhibidores potentes CYP3A4 (claritromicina, itraconazol, ritonavir) y en enfermedad de Parkinson.",),
        ),
        (
            "ibandronate", "Ácido ibandrónico (Ibandronato)", "115264", "M05BA06",
            "Bifosfonato oral para osteoporosis (SOLO 1 vez al MES · ayunas estrictas · contra CrCl <30)",
            ("ibandronato", "acido ibandronico", "ácido ibandrónico", "ibandronate", "ibandronic acid", "bonviva", "boniva", "idena", "femorel"),
            ("dolor intenso al tragar o ardor retroesternal severo (esofagitis)", "dolor persistente en mandíbula o muslo/ingle"),
            ("acidez leve", "síntomas leves tipo gripe tras la 1.ª dosis"),
            ("ALERTA DE FRECUENCIA: 150 mg SOLO 1 VEZ AL MES (el mismo día cada mes — NUNCA diario). Tomar en ayunas con vaso lleno de agua sola, erguido ≥60 min y separado ≥60 min de comida/calcio/hierro.",),
        ),
        (
            "flurbiprofen", "Flurbiprofeno (oral / pastillas garganta)", "4502", "M01AE09",
            "AINE sustrato CYP2C9 (CPIC Nivel A · presente también en pastillas OTC para garganta Strefen)",
            ("flurbiprofeno", "flurbiprofen", "strefen", "strepfen", "froben", "ansaid"),
            ("heces negras, dolor fuerte de estómago o sangrado (en especial con anticoagulantes)", "hinchazón o bajada de orina (riñón)", "broncoespasmo si eres alérgico a AINEs"),
            ("ardor estomacal leve", "irritación bucal leve (pastillas para chupar)"),
            ("OJO AINE OCULTO: las pastillas para garganta Strefen/Strepfen contienen flurbiprofeno (máx. 5/día × 3 días); evitar con anticoagulantes, ERC grave, embarazo avanzado y fluconazol/amiodarona.",),
        ),
        (
            "tenoxicam", "Tenoxicam", "37798", "M01AC02",
            "AINE oxicam de vida media muy larga (~60 h · CPIC CYP2C9 · evitar en ≥65 años y ERC)",
            ("tenoxicam", "tilcotil", "reutenox", "artripan"),
            ("sangrado digestivo (heces negras, dolor fuerte de estómago)", "hinchazón de piernas o caída de función renal", "erupción cutánea grave con ampollas"),
            ("ardor de estómago o náuseas", "mareo leve"),
            ("Vida media muy prolongada (~60 h): alto riesgo de úlcera sangrante y daño renal (evitar en ≥65 años, ERC moderada-grave, anticoagulados, litio, metotrexato y junto a fluconazol/amiodarona).",),
        ),

        # === ATC N / L (16) ===
        (
            "nortriptyline", "Nortriptilina", "7531", "N06AA10",
            "Antidepresivo tricíclico para dolor neuropático/migraña/depresión (CPIC CYP2D6 · ACB 3 · QT)",
            ("nortriptilina", "nortriptyline", "martimil", "norfenazin", "pamelor", "norventyl"),
            ("palpitaciones irregulares o desmayo (QT / conducción cardíaca)", "confusión aguda, retención urinaria o caídas en ≥65 años", "fiebre/rigidez con tramadol o IMAO"),
            ("boca seca y estreñimiento", "somnolencia (tomar de noche)", "mareo leve al levantarse"),
            ("Sustrato CPIC CYP2D6: fluoxetina, paroxetina, bupropión y terbinafina disparan sus niveles. Tomar preferentemente de noche, usar dosis bajas en ≥65 años y nunca suspender bruscamente.",),
        ),
        (
            "rivastigmine", "Rivastigmina (parche transdérmico / oral)", "183379", "N06DA03",
            "Inhibidor de colinesterasa para demencia (ALERTA retirar parche anterior antes de poner uno nuevo)",
            ("rivastigmina", "rivastigmine", "exelon", "prometax"),
            ("náuseas/vómitos profusos, sudoración fría o pulso muy lento (sobredosis si se dejaron DOS parches pegados)", "desmayo o bradicardia con betabloqueadores/digoxina"),
            ("irritación leve en la piel bajo el parche", "náuseas o pérdida de apetito"),
            ("REGLA DE SEGURIDAD CRÍTICA: retirar SIEMPRE el parche de ayer antes de aplicar el nuevo (solo 1 parche cada 24 h en piel limpia/rotada). Evitar anticolinérgicos (biperideno, oxibutinina, amitriptilina).",),
        ),
        (
            "flunarizine", "Flunarizina", "4461", "N07CA03",
            "Bloqueador de calcio para migraña/vértigo (riesgo de parkinsonismo y depresión en ≥65 años)",
            ("flunarizina", "flunarizine", "sibelium", "flurpax", "fluxus"),
            ("temblor nuevo, rigidez, lentitud motora o depresión marcada (suspender y consultar en neurología)", "somnolencia excesiva"),
            ("somnolencia diurna (tomar de noche)", "aumento de apetito y peso"),
            ("Tomar por la noche (5 mg en ≥65 años; máx. 10 mg en <65 años) en cursos acotados; contraindicada en enfermedad de Parkinson y depresión activa.",),
        ),
        (
            "hydromorphone", "Hidromorfona", "3423", "N02AA03",
            "Opioide potente (ISMP #1 LASA con morfina: ~5× más potente · depresión respiratoria)",
            ("hidromorfona", "hydromorphone", "jurnista", "palladone", "dilaudid"),
            ("respiración lenta o superficial, somnolencia extrema o imposibilidad de despertar (sobredosis — usar naloxona y urgencias)", "confusión severa"),
            ("estreñimiento persistente (asociar laxante)", "náuseas iniciales", "somnolencia o boca seca"),
            ("ALERTA ISMP LASA: NO confundir nunca hidromorfona con morfina (hidromorfona es ~5 veces más potente mg a mg). Tragar enteros los comprimidos LP (Jurnista) y evitar benzodiacepinas/alcohol.",),
        ),
        (
            "disulfiram", "Disulfiram", "3554", "N07BB01",
            "Disuasor del consumo de alcohol (CERO alcohol 14 d · CONTRAINDICADO con metronidazol · sube warfarina/fenitoína)",
            ("disulfiram", "antabus", "antabuse"),
            ("rubor intenso, vómitos violentos, dolor de pecho, caída de presión o confusión tras mínimo alcohol (incluyendo jarabes, vinagres o enjuagues)", "psicosis aguda o confusión si se combina con metronidazol", "piel u ojos amarillos (hepatitis)"),
            ("sabor metálico o a ajo", "somnolencia leve inicial", "dolor de cabeza"),
            ("CERO alcohol (bebidas, jarabes, colonias/enjuagues con etanol) durante el tratamiento y hasta 14 días después; CONTRAINDICADO con metronidazol; eleva fuertemente warfarina y fenitoína.",),
        ),
        (
            "pyridostigmine", "Piridostigmina", "9000", "N07AA02",
            "Inhibidor de acetilcolinesterasa vital para miastenia gravis (NUNCA suspender · evitar quinolonas/macrólidos)",
            ("piridostigmina", "pyridostigmine", "mestinon"),
            ("debilidad brusca para tragar, hablar o respirar (crisis miasténica o colinérgica — URGENCIA inmediata)", "salivación excesiva, calambres intensos y pulso muy lento"),
            ("cólicos abdominales leves o diarrea", "salivación o lagrimeo aumentado", "fasciculaciones leves"),
            ("VITAL: respetar horarios exactos y nunca suspender bruscamente. Alertar ante fluoroquinolonas (ciprofloxacino/levofloxacino), macrólidos (azitromicina/claritromicina), magnesio o betabloqueadores (pueden desencadenar crisis miasténica).",),
        ),
        (
            "varenicline", "Vareniclina", "636671", "N07BA03",
            "Tratamiento para cesación tabáquica (dejar de fumar sube clozapina/olanzapina/teofilina/warfarina)",
            ("vareniclina", "varenicline", "champix", "chantix"),
            ("cambios bruscos de ánimo, agitación intensa o ideación autolesiva", "erupción cutánea grave o convulsiones"),
            ("náuseas (tomar CON comida y un vaso lleno de agua)", "sueños vívidos o insomnio leve"),
            ("AVISO CLAVE DE CESACIÓN: al dejar de fumar cigarrillos combustibles, la enzima CYP1A2 se frena en 1–2 semanas y pueden subir peligrosamente niveles de clozapina, olanzapina, teofilina o warfarina — avisar al médico para reajustar dosis.",),
        ),
        (
            "meperidine", "Meperidina (Petidina)", "6754", "N02AB02",
            "Opioide analgésico agudo (CONTRAINDICADO con IMAO y ERC grave · riesgo serotoninérgico y convulsiones)",
            ("meperidina", "meperidine", "petidina", "pethidine", "dolantina", "demerol"),
            ("fiebre alta, rigidez muscular, agitación o coma con IMAO/ISRS (síndrome serotoninérgico fatal)", "temblor, sacudidas o convulsiones (acumulación de normeperidina en ERC o >48 h)", "depresión respiratoria"),
            ("somnolencia y mareo", "náuseas o boca seca"),
            ("Restringir solo a dolor agudo ≤48 h y evitar en ≥65 años, ERC (acumula normeperidina convulsivante) y junto a linezolid, rasagilina o ISRS/IRSN (preferir morfina u hidromorfona).",),
        ),
        (
            "anastrozole", "Anastrozol", "84857", "L02BG03",
            "Inhibidor de aromatasa oral (cáncer de mama HR+ · no combinar con tamoxifeno ni estrógenos)",
            ("anastrozol", "anastrozole", "arimidex"),
            ("dolor óseo o fracturas (vigilar densidad ósea con calcio y vitamina D)", "reacción cutánea grave"),
            ("sofocos", "rigidez o dolor articular", "fatiga leve"),
            ("1 comprimido (1 mg) diario a la misma hora; no combinar con tamoxifeno ni con terapia de estrógenos sistémicos (reducen su eficacia); contraindicado en embarazo.",),
        ),
        (
            "abemaciclib", "Abemaciclib", "1946825", "L01EF03",
            "Inhibidor CDK4/6 continuo cada 12 h (sustrato CYP3A4 con tope obligatorio · control diarrea/TEV)",
            ("abemaciclib", "verzenios", "verzenio"),
            ("diarrea acuosa frecuente (iniciar loperamida y avisar a oncología)", "falta de aire o tos seca persistente (neumonitis)", "dolor/hinchazón en pierna (trombosis)", "fiebre por neutropenia"),
            ("diarrea (muy frecuente al inicio)", "fatiga o náuseas", "neutropenia leve"),
            ("A diferencia de palbociclib/ribociclib, se toma CONTINUO cada 12 h sin semana de descanso; tragar entero, evitar pomelo y recortar dosis ante inhibidores fuertes CYP3A4 (claritromicina, itraconazol, ritonavir).",),
        ),
        (
            "baricitinib", "Baricitinib", "2047232", "L04AF02",
            "Inhibidor JAK1/2 inmunomodulador (ajuste renal estricto · vacunas vivas contraindicadas)",
            ("baricitinib", "olumiant"),
            ("fiebre persistente, tos o herpes zóster doloroso (infecciones graves)", "dolor/hinchazón en pierna o dolor torácico (trombosis/MACE)"),
            ("infecciones respiratorias leves", "elevación de colesterol o CPK", "náuseas leves"),
            ("Reducción obligatoria a 2 mg/día si TFG 30–60 mL/min y CONTRAINDICADO si TFG <30 mL/min; evitar en embarazo, vacunas vivas atenuadas y combinación con biológicos o probenecid.",),
        ),
        (
            "rituximab", "Rituximab", "121191", "L01FA01",
            "Anticuerpo monoclonal anti-CD20 IV (depleción linfocitos B 6–12 meses · vacunas vivas contraindicadas · VHB)",
            ("rituximab", "mabthera", "rituxan", "truxima", "rixathon"),
            ("fiebre, escalofríos o falta de aire durante/tras la infusión", "ictericia o fatiga extrema (reactivación de hepatitis B — cribado VHB obligatorio)", "confusión progresiva o debilidad unilateral (alerta rara LMP)"),
            ("reacción leve en la 1.ª infusión (se premedica)", "fatiga temporal"),
            ("CONTRAINDICADAS vacunas vivas atenuadas y programar vacunas inactivadas ≥4 semanas antes del ciclo (reduce respuesta inmune 6–12 meses); valorar pausar antihipertensivos 12 h antes de la infusión según equipo médico.",),
        ),
        (
            "infliximab", "Infliximab", "191831", "L04AB02",
            "Anticuerpo monoclonal biológico anti-TNFα IV (vacunas vivas contraindicadas · TB/VHB)",
            ("infliximab", "remicade", "remsima", "inflectra", "flixabi", "zessly"),
            ("fiebre persistente, sudoración nocturna o tos prolongada (descartar TB/infección grave)", "reacción alérgica durante la infusión", "empeoramiento de insuficiencia cardíaca"),
            ("dolor de cabeza o fatiga tras la infusión", "infecciones respiratorias leves"),
            ("CONTRAINDICADAS vacunas vivas atenuadas (también en lactantes expuestos en el útero durante los primeros 6–12 meses de vida: evitar BCG/rotavirus!); descartar TB y VHB antes de iniciar; no combinar con otros biológicos o JAKi.",),
        ),
        (
            "etanercept", "Etanercept", "214555", "L04AB01",
            "Biológico anti-TNFα subcutáneo (PAUTA SEMANAL 50 mg · vacunas vivas contraindicadas · contra ciclofosfamida)",
            ("etanercept", "enbrel", "benepali", "erelzi"),
            ("fiebre persistente, tos o infecciones graves", "moretones, palidez o fiebre (citopenias)", "entumecimiento o alteración visual nueva"),
            ("enrojecimiento o picor leve en el sitio de inyección subcutánea", "resfriado leve"),
            ("PAUTA SEMANAL (50 mg 1 vez por semana SC — nunca diario); conservar refrigerado 2–8 °C; CONTRAINDICADAS vacunas vivas y no combinar con ciclofosfamida ni otros biológicos/JAKi.",),
        ),
        (
            "bicalutamide", "Bicalutamida", "83008", "L02BB03",
            "Antiandrógeno oral para cáncer de próstata (eleva INR de warfarina · vigilar QT e hígado)",
            ("bicalutamida", "bicalutamide", "casodex"),
            ("sangrado inusual o subida del INR si tomas warfarina/acenocumarol", "piel u ojos amarillos (hepatotoxicidad)", "palpitaciones o desmayo (QT)"),
            ("sofocos", "sensibilidad o aumento mamario", "fatiga leve"),
            ("1 comprimido al día a la misma hora con o sin comida; monitorizar INR estrechamente al iniciar junto a warfarina/acenocumarol y controlar transaminasas.",),
        ),
        (
            "ruxolitinib", "Ruxolitinib", "1193326", "L01EJ01",
            "Inhibidor JAK1/2 hematológico (NUNCA suspender de golpe · recorte 50 % con fluconazol >200 mg / CYP3A4i)",
            ("ruxolitinib", "jakavi", "jakafi"),
            ("fiebre alta, empeoramiento súbito de esplenomegalia o dificultad respiratoria al suspender de golpe (síndrome de rebote de citocinas)", "moretones/sangrado o infecciones/herpes zóster"),
            ("anemia o plaquetas bajas (control de hemograma)", "mareo o dolor de cabeza leve", "aumento leve de peso"),
            ("NUNCA suspender bruscamente (riesgo de síndrome de rebote severo). Con fluconazol >200 mg/día o inhibidores fuertes CYP3A4 (itraconazol, claritromicina, ritonavir) exige recorte del 50 % de dosis; evitar vacunas vivas.",),
        ),
    ]
    return [
        DrugEntry(
            inn_en=inn_en,
            inn_es=inn_es,
            rxcui=rxcui,
            atc_code=atc,
            therapeutic_class_es=cls,
            aliases=aliases,
            red_flag_symptoms_es=red_flags,
            common_effects_es=common,
            practical_tips_es=tips,
        )
        for (inn_en, inn_es, rxcui, atc, cls, aliases, red_flags, common, tips) in specs
    ]


# ---------------------------------------------------------------------------
# 3. +8 High-Frequency Fixed-Dose Combinations (FDCs — ES / LATAM / Global)
# ---------------------------------------------------------------------------
def build_extra_combos_v2100(ComboProduct: type) -> list:
    return [
        ComboProduct(
            brand_display="BiDil (Hidralazina + Dinitrato de isosorbida)",
            aliases=("bidil", "hidralazina dinitrato de isosorbida", "dinitrato de isosorbida hidralazina"),
            ingredients_en=("hydralazine", "isosorbide dinitrate"),
            note_es="Combinación vasodilatadora para insuficiencia cardíaca expandida a hidralazina + dinitrato de isosorbida (CONTRAINDICADO con sildenafilo, tadalafilo y riociguat por colapso hipotensivo).",
        ),
        ComboProduct(
            brand_display="Anoro Ellipta (Umeclidinio + Vilanterol)",
            aliases=("anoro", "anoro ellipta", "umeclidinio vilanterol", "vilanterol umeclidinio"),
            ingredients_en=("umeclidinium", "vilanterol"),
            note_es="Broncodilatador dual LAMA+LABA para EPOC expandido a umeclidinio + vilanterol (1 inhalación al día; evitar duplicar otros LABA/LAMA o betabloqueadores no selectivos).",
        ),
        ComboProduct(
            brand_display="Dymista (Azelastina + Fluticasona nasal)",
            aliases=("dymista", "azelastina fluticasona", "fluticasona azelastina"),
            ingredients_en=("azelastine", "fluticasone"),
            note_es="Spray nasal combinado para rinitis alérgica expandido a azelastina + fluticasona (evitar inhibidores fuertes CYP3A4 como ritonavir/cobicistat por riesgo de supresión suprarrenal).",
        ),
        ComboProduct(
            brand_display="Fortasec Plus / Imodium Plus (Loperamida + Simeticona)",
            aliases=("fortasec plus", "imodium plus", "loperamida simeticona", "simeticona loperamida"),
            ingredients_en=("loperamide", "simethicone"),
            note_es="Antidiarreico combinado expandido a loperamida (evitar en diarrea con fiebre/sangre y no superar dosis máxima por riesgo cardíaco QT) + simeticona.",
        ),
        ComboProduct(
            brand_display="Actron Plus / Ibupirac Migra (Ibuprofeno + Cafeína)",
            aliases=("actron plus", "ibupirac migra", "ibuprofeno cafeina", "cafeina ibuprofeno"),
            ingredients_en=("ibuprofen", "caffeine"),
            note_es="Analgésico combinado expandido a ibuprofeno (AINE: vigilar estómago, riñón, anticoagulantes y Triple Whammy) + cafeína.",
        ),
        ComboProduct(
            brand_display="Seglentis (Celecoxib + Tramadol)",
            aliases=("seglentis", "celecoxib tramadol", "tramadol celecoxib"),
            ingredients_en=("celecoxib", "tramadol"),
            note_es="Analgésico co-cristal expandido a celecoxib (AINE COX-2: vigilar riñón/cardiovascular/anticoagulantes) + TRAMADOL (opioide serotoninérgico CPIC CYP2D6: evitar IMAO/linezolid/rasagilina y depresores SNC).",
        ),
        ComboProduct(
            brand_display="Ganfort (Bimatoprost + Timolol oftálmico)",
            aliases=("ganfort", "bimatoprost timolol", "timolol bimatoprost"),
            ingredients_en=("bimatoprost", "timolol"),
            note_es="Colirio combinado para glaucoma expandido a bimatoprost + TIMOLOL (betabloqueador con absorción sistémica: precaución en asma/EPOC, bradicardia y autoinyectores de epinefrina).",
        ),
        ComboProduct(
            brand_display="Combigan (Brimonidina + Timolol oftálmico)",
            aliases=("combigan", "brimonidina timolol", "timolol brimonidina"),
            ingredients_en=("brimonidine", "timolol"),
            note_es="Colirio combinado para glaucoma expandido a brimonidina (CONTRAINDICADO en <2 años y con IMAO) + TIMOLOL (betabloqueador sistémico: evitar en asma/EPOC grave y bloqueo AV).",
        ),
    ]


# ---------------------------------------------------------------------------
# 4. CYP / Transporter Roles, PD Risk Tags, ACB/Sedative Burden, Population & Exposure Alerts
# ---------------------------------------------------------------------------
def build_extra_enzyme_roles_v2100(EnzymeRoleSpec: type, slco1b1: str) -> dict[str, list]:
    return {
        "posaconazole": [
            EnzymeRoleSpec("CYP3A4", "inhibitor", "strong", note_es="Inhibidor FUERTE de CYP3A4 y P-gp (contraindicado con simvastatina/lovastatina; dispara tacrolimus, ciclosporina, ACOD y quetiapina)."),
            EnzymeRoleSpec("P-gp", "inhibitor", "strong"),
        ],
        "lovastatin": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato ultrasensible CYP3A4 (CONTRAINDICADA con claritromicina, itraconazol, posaconazol, ritonavir, Paxlovid; tope ≤20 mg con diltiazem/verapamilo/amiodarona)."),
            EnzymeRoleSpec(slco1b1, "substrate", "major", note_es="Sustrato OATP1B1 (CPIC Nivel A SLCO1B1: evitar con ciclosporina y gemfibrozilo)."),
        ],
        "alfuzosin": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato sensible CYP3A4: inhibidores potentes están CONTRAINDICADOS (hipotensión severa y QT)."),
        ],
        "tolterodine": [
            EnzymeRoleSpec("CYP2D6", "substrate", "major", note_es="Metabolismo dual CYP2D6/CYP3A4: con inhibidores fuertes CYP3A4 tope obligatorio 2 mg/día."),
            EnzymeRoleSpec("CYP3A4", "substrate", "major"),
        ],
        "eltrombopag": [
            EnzymeRoleSpec(slco1b1, "inhibitor", "strong", note_es="Inhibidor OATP1B1 y BCRP: eleva rosuvastatina ~55–100 % (reducir dosis de estatina al 50 %)."),
        ],
        "praziquantel": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato ultrasensible CYP3A4: rifampicina (CONTRAINDICADO), carbamazepina, fenitoína y dexametasona desploman su eficacia."),
        ],
        "dicloxacillin": [
            EnzymeRoleSpec("CYP3A4", "inducer", "moderate", note_es="Induce CYP3A4/CYP2C9: puede reducir el INR de warfarina/acenocumarol."),
            EnzymeRoleSpec("CYP2C9", "inducer", "moderate"),
        ],
        "flucloxacillin": [
            EnzymeRoleSpec("CYP3A4", "inducer", "moderate", note_es="Induce CYP3A4/CYP2C9 (puede desplomar voriconazol y reducir INR de warfarina)."),
        ],
        "fusidic acid": [
            EnzymeRoleSpec("CYP3A4", "inhibitor", "strong", note_es="Vía sistémica inhibe CYP3A4/OATP1B1: CONTRAINDICADA con todas las estatinas por rabdomiólisis fatal."),
            EnzymeRoleSpec(slco1b1, "inhibitor", "strong"),
        ],
        "roflumilast": [
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Sustrato CYP3A4/CYP1A2: inductores fuertes anulan eficacia; fluvoxamina/ciprofloxacino/claritromicina elevan toxicidad."),
            EnzymeRoleSpec("CYP1A2", "substrate", "major"),
        ],
        "riociguat": [
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Sustrato CYP1A1/3A4/P-gp: inhibidores fuertes multivía (ketoconazol, itraconazol, ritonavir) no recomendados; tabaco desploma niveles >50 %."),
            EnzymeRoleSpec("P-gp", "substrate", "major"),
        ],
        "cinitapride": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Metabolizada por CYP3A4 y CYP2C8: inhibidores fuertes elevan riesgo de QT y síntomas extrapiramidales."),
            EnzymeRoleSpec("CYP2C8", "substrate", "major"),
        ],
        "canagliflozin": [
            EnzymeRoleSpec("P-gp", "inhibitor", "moderate", note_es="Inhibe ligeramente P-gp (aumenta AUC de digoxina ~20 %); inductores UGT (rifampicina, fenitoína) reducen AUC ~51 %."),
            EnzymeRoleSpec("UGT1A1", "substrate", "major"),
        ],
        "flurbiprofen": [
            EnzymeRoleSpec("CYP2C9", "substrate", "sensitive", note_es="Sustrato CPIC Nivel A CYP2C9: fluconazol/amiodarona elevan exposición y riesgo de sangrado."),
        ],
        "tenoxicam": [
            EnzymeRoleSpec("CYP2C9", "substrate", "sensitive", note_es="Sustrato CPIC Nivel A CYP2C9 de vida media ~60 h: fluconazol/amiodarona provocan acumulación prolongada."),
        ],
        "nortriptyline": [
            EnzymeRoleSpec("CYP2D6", "substrate", "sensitive", note_es="Sustrato CPIC Nivel A CYP2D6: fluoxetina, paroxetina, bupropión y terbinafina disparan cardiotoxicidad/delirio."),
        ],
        "disulfiram": [
            EnzymeRoleSpec("CYP2C9", "inhibitor", "strong", note_es="Inhibe CYP2C9/2E1: eleva marcadamente warfarina/acenocumarol (sangrado) y fenitoína (intoxicación)."),
        ],
        "abemaciclib": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato sensible CYP3A4: inhibidores fuertes obligan a bajar a 50–100 mg c/12 h; inductores fuertes anulan eficacia."),
        ],
        "bicalutamide": [
            EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate", note_es="Inhibe CYP3A4 y desplaza anticoagulantes cumarínicos (eleva INR de warfarina/acenocumarol)."),
        ],
        "ruxolitinib": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato dual CYP3A4 + CYP2C9: inhibidores fuertes CYP3A4 O fluconazol >200 mg/día exigen reducir dosis al 50 %."),
            EnzymeRoleSpec("CYP2C9", "substrate", "major"),
        ],
        "flunarizine": [
            EnzymeRoleSpec("CYP2D6", "substrate", "minor"),
        ],
        "medroxyprogesterone": [
            EnzymeRoleSpec("CYP3A4", "substrate", "major"),
        ],
        "tibolone": [
            EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
        ],
    }


EXTRA_PD_RISK_TAGS_V2100: dict[str, set[str]] = {
    "dalteparin": {"bleeding_risk"},
    "heparin": {"bleeding_risk", "hyperkalemia"},
    "alfuzosin": {"qt_prolongation"},
    "tolterodine": {"anticholinergic", "qt_prolongation"},
    "raloxifene": {"thrombosis_risk"},
    "octreotide": {"qt_prolongation", "bradycardia"},
    "ertapenem": {"seizure_threshold"},
    "posaconazole": {"qt_prolongation", "hepatotoxic"},
    "piperacillin/tazobactam": {"nephrotoxic"},
    "promethazine": {"qt_prolongation", "anticholinergic", "cns_depression"},
    "dimenhydrinate": {"anticholinergic", "cns_depression"},
    "cinitapride": {"qt_prolongation"},
    "bumetanide": {"hypokalemia"},
    "flurbiprofen": {"bleeding_risk", "nephrotoxic", "nsaid"},
    "tenoxicam": {"bleeding_risk", "nephrotoxic", "nsaid"},
    "nortriptyline": {"anticholinergic", "qt_prolongation", "serotonergic", "cns_depression"},
    "rivastigmine": {"bradycardia"},
    "flunarizine": {"cns_depression"},
    "hydromorphone": {"opioid", "cns_depression"},
    "meperidine": {"opioid", "serotonergic", "cns_depression", "seizure_threshold"},
    "bicalutamide": {"qt_prolongation", "hepatotoxic"},
    "abemaciclib": {"myelosuppression", "thrombosis_risk"},
    "baricitinib": {"thrombosis_risk"},
    "ruxolitinib": {"myelosuppression"},
    "rituximab": {"myelosuppression"},
}

EXTRA_ACB_SCORES_V2100: dict[str, int] = {
    "tolterodine": 3,
    "promethazine": 3,
    "dimenhydrinate": 3,
    "nortriptyline": 3,
    "meperidine": 2,
    "hydromorphone": 1,
    "flunarizine": 1,
}

EXTRA_SEDATIVE_INNS_V2100: set[str] = {
    "promethazine",
    "dimenhydrinate",
    "nortriptyline",
    "flunarizine",
    "hydromorphone",
    "meperidine",
    "tolterodine",
}

EXTRA_GERIATRIC_ALERTS_V2100: dict[str, str] = {
    "meperidine": "Seguridad geriátrica AEMPS/FDA (EVITAR en ≥65 años): acumulación del metabolito neurotóxico normeperidina con alto riesgo de delirio, convulsiones y caídas.",
    "promethazine": "Seguridad geriátrica AEMPS/FDA (EVITAR en ≥65 años): anticolinérgico potente (ACB 3) con sedación profunda, confusión, hipotensión ortostática y QT prolongado.",
    "dimenhydrinate": "Seguridad geriátrica AEMPS/FDA (EVITAR uso rutinario en ≥65 años): contiene difenhidramina (ACB 3) con alto riesgo de delirio, retención urinaria y caídas.",
    "tolterodine": "Seguridad geriátrica AEMPS/FDA: antimuscarínico ACB 3 con riesgo de deterioro cognitivo, estreñimiento, retención urinaria y antagonismo directo con donepezilo/rivastigmina.",
    "nortriptyline": "Seguridad geriátrica AEMPS/FDA: antidepresivo tricíclico (ACB 3) con riesgo de hipotensión ortostática, caídas y bloqueo cardíaco; iniciar dosis muy bajas (10–25 mg/noche).",
    "flunarizine": "Seguridad geriátrica AEMPS/FDA: alto riesgo de parkinsonismo inducido por fármacos y depresión en ≥65 años (tope 5 mg/noche y cursos breves).",
    "trimetazidine": "Seguridad geriátrica EMA/AEMPS: puede inducir síntomas parkinsonianos, temblor e inestabilidad de la marcha con caídas en mayores.",
    "tenoxicam": "Seguridad geriátrica AEMPS/FDA (EVITAR en ≥65 años): AINE de vida media ~60 h con riesgo muy elevado de hemorragia digestiva y daño renal agudo.",
    "liothyronine": "Seguridad geriátrica AEMPS/FDA: pico rápido de T3 con alto riesgo de arritmias (fibrilación auricular) e isquemia coronaria en mayores; preferir levotiroxina.",
}

EXTRA_PEDIATRIC_ALERTS_V2100: dict[str, str] = {
    "promethazine": "CONTRAINDICADA en menores de 2 años (alerta FDA Boxed: depresión respiratoria potencialmente mortal); extremar precaución en ≥2 años.",
    "bromhexine": "CONTRAINDICADA en menores de 2 años según AEMPS/EMA por riesgo de obstrucción bronquial por secreciones.",
    "minocycline": "CONTRAINDICADA en menores de 8 años por coloración permanente del esmalte dental e hipoplasia ósea.",
    "permethrin": "Evitar en lactantes menores de 2 meses (valorar valoración dermatológica/pediátrica).",
    "cefixime": "En pediatría confirmar la concentración exacta del frasco (100 mg/5 mL) y medir siempre con jeringa oral en mL.",
    "dicloxacillin": "Confirmar si la suspensión pediátrica es de 125 mg/5 mL o 250 mg/5 mL (doble fuerza) y dar separada de comidas.",
    "minoxidil": "Mantener estrictamente fuera del alcance de niños: la ingestión accidental de solución tópica o comprimidos causa hipotensión severa y taquicardia.",
    "testosterone": "ALERTA FDA BOXED: evitar contacto piel con piel de niños con zonas donde se aplicó gel de testosterona (riesgo de pubertad precoz).",
}

EXTRA_PREGNANCY_ALERTS_V2100: dict[str, str] = {
    "riociguat": "TERATÓGENO ESTRICTO (CONTRAINDICADO): toxicidad embriofetal grave; requiere test de embarazo mensual y doble anticoncepción.",
    "testosterone": "CONTRAINDICADA en embarazo: riesgo de masculinización de fetos femeninos (evitar contacto con gel en embarazadas).",
    "minocycline": "CONTRAINDICADA en embarazo: toxicidad dental/ósea fetal y riesgo de hepatotoxicidad materna.",
    "lovastatin": "CONTRAINDICADA en embarazo: suspender al confirmarse embarazo salvo valoración lipídica excepcional de muy alto riesgo.",
    "raloxifene": "CONTRAINDICADO en embarazo y mujeres con potencial fértil (riesgo fetal y trombótico).",
    "tibolone": "CONTRAINDICADA en embarazo y lactancia.",
    "anastrozole": "CONTRAINDICADO en embarazo: toxicidad embriofetal y teratogenicidad.",
    "abemaciclib": "CONTRAINDICADO en embarazo: toxicidad embriofetal (anticoncepción eficaz durante tratamiento y ≥3 semanas después).",
    "baricitinib": "CONTRAINDICADO en embarazo: teratogenicidad en estudios (anticoncepción eficaz hasta ≥1 semana después).",
    "bicalutamide": "CONTRAINDICADA en mujeres y embarazo (antiandrógeno de uso exclusivo en varones).",
    "carbimazole": "Evitar en el 1.er trimestre de embarazo por riesgo de embriopatía (aplasia cutis/atresia): valorar propiltiouracilo en el 1.er trimestre.",
    "ibandronate": "CONTRAINDICADO en embarazo (permanece en matriz ósea sin datos de seguridad fetal).",
    "tenoxicam": "Evitar en embarazo (especialmente ≥20 semanas: oligohidramnios y cierre prematuro del ductus arterioso).",
    "flurbiprofen": "Evitar en embarazo (especialmente ≥20 semanas: toxicidad renal fetal y cierre del ductus arterioso).",
    "secnidazole": "Evitar durante el primer trimestre de embarazo.",
    "disulfiram": "Evitar en embarazo salvo valoración riesgo/beneficio estricta.",
}

EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V2100: dict[str, str] = {
    "dalteparin": "Anticoagulante parenteral de elección (no cruza la placenta) cuando se requiere profilaxis o tratamiento de TEV durante el embarazo.",
    "heparin": "No atraviesa la placenta; opción parenteral utilizada en embarazo bajo control hospitalario.",
    "infliximab": "Si se mantiene durante el 3.er trimestre cruza la placenta: evitar vacunas vivas (BCG, rotavirus) en el recién nacido durante sus primeros 6–12 meses de vida.",
    "benzathine benzylpenicillin": "Único tratamiento de eficacia probada para prevenir sífilis congénita en embarazadas con sífilis.",
}

EXTRA_LACTATION_ALERTS_V2100: dict[str, str] = {
    "riociguat": "CONTRAINDICADO en lactancia por riesgo de reacciones adversas graves en el lactante.",
    "anastrozole": "CONTRAINDICADO en lactancia.",
    "abemaciclib": "CONTRAINDICADO en lactancia y hasta 3 semanas tras la última dosis.",
    "baricitinib": "CONTRAINDICADO en lactancia.",
    "ruxolitinib": "CONTRAINDICADO en lactancia y hasta 2 semanas tras la última dosis.",
    "rituximab": "Evitar lactancia durante el tratamiento y hasta 6 meses después de la última infusión.",
    "meperidine": "EVITAR en lactancia: la normeperidina se acumula causando sedación y apnea en el lactante.",
    "secnidazole": "Evitar lactancia durante al menos 72–96 horas tras la dosis única de 2 g.",
    "tibolone": "CONTRAINDICADA en lactancia.",
    "raloxifene": "CONTRAINDICADO en lactancia.",
}

EXTRA_RENAL_ALERTS_V2100: dict[str, dict[str, str]] = {
    "baricitinib": {
        "moderate_ckd": "Ajuste obligatorio en CrCl 30–60 mL/min: reducir dosis a 2 mg cada 24 horas.",
        "severe_ckd": "CONTRAINDICADO / no recomendado si CrCl <30 mL/min por acumulación sistémica.",
    },
    "meperidine": {
        "moderate_ckd": "Evitar dosis repetidas: riesgo de acumulación de normeperidina neurotóxica (temblor/convulsiones).",
        "severe_ckd": "CONTRAINDICADA en ERC grave por acumulación grave de normeperidina → convulsiones y mioclonías.",
    },
    "trimetazidine": {
        "moderate_ckd": "Reducir dosis al 50 % (35 mg 1 vez al día por la mañana) si CrCl 30–60 mL/min.",
        "severe_ckd": "CONTRAINDICADA si CrCl <30 mL/min (riesgo de parkinsonismo y acumulación).",
    },
    "ibandronate": {
        "moderate_ckd": "Utilizable con precaución si CrCl ≥30 mL/min manteniendo hidratación.",
        "severe_ckd": "CONTRAINDICADO / no recomendado si CrCl <30 mL/min.",
    },
    "ertapenem": {
        "moderate_ckd": "Sin ajuste habitual si CrCl >30 mL/min.",
        "severe_ckd": "Ajuste obligatorio si CrCl ≤30 mL/min: reducir a 500 mg cada 24 horas (riesgo de convulsiones).",
    },
    "piperacillin/tazobactam": {
        "moderate_ckd": "Reducir dosis e intervalo si CrCl 20–40 mL/min (ej. 2,25 g c/6 h o 4,5 g c/8 h).",
        "severe_ckd": "Ajuste obligatorio si CrCl <20 mL/min (ej. 2,25 g c/8 h) para evitar neurotoxicidad.",
    },
    "cefixime": {
        "moderate_ckd": "Reducir dosis ~25–35 % si CrCl 21–59 mL/min.",
        "severe_ckd": "Reducir al 50 % (200 mg/día) si CrCl ≤20 mL/min.",
    },
    "canagliflozin": {
        "moderate_ckd": "Limitar a 100 mg cada 24 horas si TFG 30–59 mL/min.",
        "severe_ckd": "No iniciar para control glucémico si TFG <30 mL/min (en nefropatía diabética con albuminuria puede mantenerse 100 mg/d bajo nefrología).",
    },
    "varenicline": {
        "moderate_ckd": "Sin ajuste si CrCl >30 mL/min.",
        "severe_ckd": "Con CrCl <30 mL/min iniciar 0,5 mg c/24 h y tope máximo 0,5 mg c/12 h (1 mg/día).",
    },
    "ciprofibrate": {
        "moderate_ckd": "Espaciar a 100 mg cada 48 horas en ERC moderada.",
        "severe_ckd": "CONTRAINDICADO en ERC grave por acumulación y riesgo de rabdomiólisis.",
    },
    "dalteparin": {
        "moderate_ckd": "Vigilar sangrado y función renal.",
        "severe_ckd": "En CrCl <30 mL/min monitorizar niveles pico anti-Xa o preferir heparina no fraccionada.",
    },
    "ruxolitinib": {
        "moderate_ckd": "Vigilar hemograma estrechamente.",
        "severe_ckd": "Con CrCl <30 mL/min reducir dosis inicial un 50 % (riesgo de citopenias por metabolitos activos).",
    },
    "acarbose": {
        "moderate_ckd": "Utilizable con precaución si CrCl ≥25 mL/min.",
        "severe_ckd": "CONTRAINDICADA si CrCl <25 mL/min (acumulación plasmática).",
    },
    "tenoxicam": {
        "moderate_ckd": "Evitar por vida media larga (~60 h) y deterioro agudo de TFG.",
        "severe_ckd": "CONTRAINDICADO en ERC grave (TFG <30 mL/min).",
    },
    "flurbiprofen": {
        "moderate_ckd": "Evitar dosis sistémicas prolongadas por nefrotoxicidad AINE.",
        "severe_ckd": "CONTRAINDICADO en ERC grave (TFG <30 mL/min).",
    },
    "hydromorphone": {
        "moderate_ckd": "Iniciar dosis más bajas y espaciar intervalo (mejor perfil que morfina pero aún requiere cautela).",
        "severe_ckd": "Iniciar con 25–50 % de la dosis habitual y vigilar sedación/neurotoxicidad por metabolitos.",
    },
}

EXTRA_HEPATIC_ALERTS_V2100: dict[str, str] = {
    "alfuzosin": "CONTRAINDICADA en insuficiencia hepática moderada o grave (Child-Pugh B/C).",
    "roflumilast": "CONTRAINDICADO en insuficiencia hepática moderada o grave (Child-Pugh B/C).",
    "disulfiram": "CONTRAINDICADO en cirrosis o insuficiencia hepática grave (riesgo de hepatitis fulminante).",
    "eltrombopag": "Reducir dosis inicial a 25 mg/día en insuficiencia hepática y vigilar trombosis portal y transaminasas.",
    "ciprofibrate": "CONTRAINDICADO en insuficiencia hepática grave o cirrosis biliar.",
    "lovastatin": "CONTRAINDICADA en enfermedad hepática activa o elevación persistente de transaminasas.",
    "ruxolitinib": "Reducir dosis inicial al 50 % en insuficiencia hepática (Child-Pugh A/B/C) y vigilar hemograma.",
    "bicalutamide": "Vigilar transaminasas mensualmente al inicio; usar con extrema precaución en hepatopatía moderada-grave.",
    "riociguat": "CONTRAINDICADO en insuficiencia hepática grave (Child-Pugh C).",
    "flucloxacillin": "Antecedente de ictericia o disfunción hepática asociada a flucloxacilina es CONTRAINDICACIÓN absoluta.",
    "posaconazole": "Vigilar pruebas hepáticas (ALT/AST/bilirrubina) por riesgo de colestasis o hepatitis.",
}

EXTRA_EXPOSURE_RULES_V2100: dict[tuple[str, str], tuple[str, str, str, str, str]] = {
    ("alcohol", "disulfiram"): (
        "major",
        "REACCIÓN ANTABÚS GRAVE: Alcohol + Disulfiram provoca vómitos violentos, colapso y arritmia",
        "Incluso cantidades mínimas de alcohol (una copa, jarabes con etanol, vinagres o enjuagues bucales) desencadenan rubor extremo, vómitos intensos, dolor torácico, bajada severa de presión y taquicardia durante el tratamiento y hasta 14 días después.",
        "Inhibición irreversible de aldehído deshidrogenasa → acumulación aguda de acetaldehído (FDA SPL Antabuse Boxed Warning).",
        "Mantén CERO alcohol en bebidas, alimentos cocinados con licor, jarabes o enjuagues bucales durante todo el tratamiento y al menos 14 días tras la última dosis.",
    ),
    ("alcohol", "secnidazole"): (
        "major",
        "EFECTO DISULFIRAM PROLONGADO: Alcohol + Secnidazol (evitar ≥72 horas)",
        "Secnidazol permanece en el cuerpo más tiempo que metronidazol; beber alcohol en los 3 días posteriores a la dosis única puede provocar náuseas intensas, vómitos, rubor y palpitaciones.",
        "Reacción tipo disulfiram con vida media de eliminación ~17–29 h.",
        "Cero alcohol el día de la toma y durante al menos 72 horas después.",
    ),
    ("alcohol", "hydromorphone"): (
        "major",
        "RIESGO VITAL: Alcohol + Hidromorfona → depresión respiratoria y sobredosis",
        "El alcohol multiplica la sedación y el riesgo de parada respiratoria de hidromorfona (además puede liberar bruscamente la dosis de comprimidos de liberación prolongada).",
        "Sinergia depresora respiratoria opioide + riesgo de dose-dumping en formulaciones de liberación modificada.",
        "Evita completamente el alcohol mientras tomes hidromorfona.",
    ),
    ("alcohol", "promethazine"): (
        "major",
        "SEDACIÓN EXTREMA: Alcohol + Prometazina → depresión respiratoria y caídas",
        "Combinar prometazina con alcohol potencia drásticamente la somnolencia, confusión y lentitud respiratoria.",
        "Sinergia depresora del SNC (fenotiazina + etanol).",
        "No consumas alcohol mientras tomes prometazina ni conduzcas.",
    ),
    ("smoking", "riociguat"): (
        "major",
        "Tabaco + Riociguat: fumar desploma sus niveles más del 50 % (y dejar de fumar los dispara)",
        "El humo del tabaco acelera la eliminación de riociguat reduciendo su eficacia en hipertensión pulmonar; si dejas de fumar bruscamente, sus niveles pueden subir y bajar demasiado la presión.",
        "Inducción CYP1A1 por hidrocarburos del tabaco (↓ concentración plasmática de riociguat 50–60 %; EMA/FDA Adempas SmPC).",
        "Informa siempre a tu especialista de hipertensión pulmonar sobre tu consumo de tabaco y cualquier plan para dejar de fumar para reajustar la dosis.",
    ),
    ("grapefruit", "lovastatin"): (
        "major",
        "Pomelo / Toronja + Lovastatina: dispara riesgo de rabdomiólisis muscular",
        "El jugo de pomelo bloquea la enzima intestinal CYP3A4 que degrada lovastatina, multiplicando sus niveles y el riesgo de daño muscular grave.",
        "Inhibición irreversible CYP3A4 intestinal sobre sustrato ultrasensible (FDA SPL Mevacor: evitar jugo de pomelo).",
        "Evita el pomelo/toronja mientras tomes lovastatina (o valora estatinas sin choque como pravastatina/rosuvastatina).",
    ),
    ("grapefruit", "abemaciclib"): (
        "major",
        "Pomelo / Toronja + Abemaciclib: aumenta exposición y toxicidad (diarrea / neutropenia)",
        "El pomelo frena la eliminación de abemaciclib y eleva el riesgo de efectos adversos hematológicos y digestivos.",
        "Inhibición CYP3A4 intestinal (FDA/EMA Verzenios SmPC indica evitar pomelo y productos derivados).",
        "Evita pomelo y jugo de pomelo durante todo el tratamiento con abemaciclib.",
    ),
    ("dairy_supplements", "eltrombopag"): (
        "major",
        "SEPARAR ≥4 HORAS: Lácteos, calcio, hierro o magnesio bloquean hasta 70 % de Eltrombopag",
        "Tomar eltrombopag cerca de leche, yogur, queso, suplementos de calcio/hierro/magnesio o antiácidos impide que se absorba y hace caer las plaquetas.",
        "Quelación directa por cationes polivalentes (↓ AUC eltrombopag 59–70 %; FDA/EMA Revolade SmPC).",
        "Toma Eltrombopag al menos 2 horas ANTES o 4 horas DESPUÉS de lácteos, calcio, hierro, zinc, magnesio o antiácidos.",
    ),
}


# ---------------------------------------------------------------------------
# 5. Transversal Metadata, NTI Notes & Pillbox Schedule Sets for ALL 64 New INNs
# ---------------------------------------------------------------------------
EXTRA_NTI_NOTES_V2100: dict[str, str] = {
    "liothyronine": "Hormona tiroidea T3 de margen estrecho (dosis en mcg): pequeños errores de unidad o marca pueden desencadenar arritmias o isquemia coronaria.",
    "hydromorphone": "Opioide de alto riesgo ISMP (~5× más potente que morfina): verificar siempre nombre exacto, miligramos y liberación inmediata vs prolongada.",
    "heparin": "Anticoagulante de alto riesgo ISMP (UI): confirmar siempre la concentración exacta del vial y monitorizar TTPa/plaquetas.",
}

EXTRA_SCHEDULE_SETS_V2100: dict[str, set[str]] = {
    "weekly": {"etanercept", "ibandronate"},
    "q12h": {
        "posaconazole", "cefixime", "minocycline", "trimetazidine", "nortriptyline",
        "varenicline", "abemaciclib", "ruxolitinib", "tolterodine", "carbimazole",
        "isosorbide dinitrate", "ciprofibrate",
    },
    "q8h": {
        "acarbose", "pancreatin", "cinitapride", "riociguat", "bromhexine",
        "pyridostigmine", "octreotide", "flurbiprofen", "polystyrene sulfonate",
    },
    "q6h": {"dicloxacillin", "flucloxacillin", "piperacillin/tazobactam", "hydromorphone", "meperidine"},
    "antibiotic": {
        "ertapenem", "piperacillin/tazobactam", "cefixime", "dicloxacillin",
        "flucloxacillin", "minocycline", "benzathine benzylpenicillin", "fusidic acid",
    },
    "antiviral": set(),
    "nsaid": {"flurbiprofen", "tenoxicam"},
    "pregnancy_teratogen": {
        "riociguat", "testosterone", "minocycline", "lovastatin", "raloxifene",
        "tibolone", "anastrozole", "abemaciclib", "baricitinib", "bicalutamide",
        "ibandronate", "tenoxicam", "flurbiprofen",
    },
    "lactation_contra": {
        "riociguat", "anastrozole", "abemaciclib", "baricitinib", "ruxolitinib",
        "rituximab", "meperidine", "secnidazole", "tibolone", "raloxifene",
    },
    "severe_ckd_contra": {
        "baricitinib", "meperidine", "trimetazidine", "ibandronate",
        "ciprofibrate", "acarbose", "tenoxicam", "flurbiprofen",
    },
    "geriatric_hold": {"meperidine", "promethazine", "dimenhydrinate", "tenoxicam", "tolterodine"},
    "pediatric_u6_contra": {"promethazine", "bromhexine"},
    "gi_chelation_agents": {"patiromer", "polystyrene sulfonate"},
    "gi_chelation_targets": {"eltrombopag", "liothyronine", "minocycline", "ibandronate"},
}


def build_extra_transversal_meta_v2100(DrugTransversalMeta: type, DrugScheduleSpec: type) -> dict[str, object]:
    raw: dict[str, tuple] = {
        # inn: (role_es, indications, disc_class, disc_note, slot, food, sep_h, no_crush, swallow_note, consistent)
        "dalteparin": ("Anticoagulante inyectable subcutáneo diario (en unidades UI)", ("anticoagulation",), "never_stop_abruptly", "No omitir inyecciones sin indicación médica; avisar ante sangrado importante.", "with_breakfast", "either", 0, False, "Inyección subcutánea en abdomen a la misma hora cada día (dosis en UI).", True),
        "heparin": ("Anticoagulante parenteral hospitalario (en unidades UI)", ("anticoagulation",), "never_stop_abruptly", "Administración parenteral bajo monitorización médica de TTPa y plaquetas.", "with_breakfast", "either", 0, False, "Confirmar concentración exacta en UI.", True),
        "ferric carboxymaltose": ("Hierro intravenoso de reposición rápida", (), "complete_full_course", "Infusión IV ambulatoria u hospitalaria; vigilar fósforo si se repiten cursos.", "single_dose", "either", 0, False, "Infusión IV máx. 1.000 mg/semana.", False),
        "eltrombopag": ("Estimula producción de plaquetas (SEPARAR ≥4 h de lácteos, calcio y hierro)", (), "never_stop_abruptly", "No suspender bruscamente (riesgo de caída brusca de plaquetas).", "fasting_early", "empty_stomach", 4, True, "Tomar 2 h ANTES o 4 h DESPUÉS de lácteos, calcio, hierro, magnesio o antiácidos.", True),
        "testosterone": ("Terapia hormonal androgénica (gel diario o inyección de depósito)", (), "never_stop_abruptly", "Mantener controles de hematocrito y PSA; en gel lavar manos y cubrir la piel.", "with_breakfast", "either", 0, False, "Aplicar gel por la mañana sobre piel limpia y seca; evitar contacto con niños/parejas.", True),
        "alfuzosin": ("Alivia síntomas urinarios prostáticos (tomar tras la cena)", (), "never_stop_abruptly", "Tomar de noche tras cenar para reducir mareo al levantarse; evitar inhibidores CYP3A4.", "with_dinner", "with_food_required", 0, True, "Tragar el comprimido 10 mg LP entero inmediatamente después de la cena.", True),
        "tolterodine": ("Reduce urgencia urinaria en vejiga hiperactiva (ACB 3)", (), "md_guided_pause_possible", "Reevaluar beneficio/riesgo cognitivo en adultos mayores.", "with_breakfast", "either", 0, True, "Tragar cápsulas LP enteras; tope 2 mg/día con inhibidores potentes CYP3A4.", True),
        "medroxyprogesterone": ("Progestágeno hormonal oral o inyectable trimestral", (), "md_guided_pause_possible", "Respetar los días exactos del ciclo oral o cada 12 semanas en DMPA inyectable.", "with_breakfast", "either", 0, False, "Oral: misma hora diaria; inyectable DMPA cada 12–13 semanas.", True),
        "tibolone": ("Alivia sofocos y síntomas de la menopausia", (), "md_guided_pause_possible", "Reevaluar anualmente en ginecología; vigilar INR con warfarina/acenocumarol.", "with_breakfast", "either", 0, False, "1 comprimido (2,5 mg) al día a hora constante.", True),
        "raloxifene": ("Protege el hueso en posmenopausia (evitar colestiramina · pausar antes de cirugía)", (), "md_guided_pause_possible", "Pausar ≥72 h antes de cirugías o reposo prolongado por riesgo de trombos.", "with_breakfast", "either", 0, False, "1 comprimido (60 mg) diario; evitar colestiramina.", True),
        "carbimazole": ("Controla exceso de hormona tiroidea (Neo-Tomizol)", (), "never_stop_abruptly", "Acudir urgente ante fiebre/dolor de garganta o dolor abdominal intenso.", "with_breakfast", "either", 0, False, "Tomar a horario constante con o sin comida.", True),
        "octreotide": ("Controla hormonas / sangrado digestivo (baja ciclosporina)", (), "never_stop_abruptly", "Seguimiento por especialidad; vigilar glucosa y pulso.", "with_breakfast", "either", 0, False, "Inyección SC o LAR mensual según protocolo especializado.", True),
        "liothyronine": ("Hormona tiroidea rápida T3 (unidad en mcg · NTI)", (), "never_stop_abruptly", "Verificar siempre microgramos (mcg); separar ≥4 h de calcio/hierro.", "fasting_early", "empty_stomach", 4, False, "Tomar en ayunas separado ≥4 h de calcio, hierro, sucralfato y sevelámero.", True),
        "patiromer": ("Elimina potasio sin aportar sodio (SEPARAR ≥3 h de otros fármacos)", (), "never_stop_abruptly", "Mantener controles de potasio y magnesio; conservar en refrigerador.", "with_dinner", "with_food_preferred", 3, False, "Mezclar el sobre en agua/jugo; separar ≥3 horas de otros medicamentos orales.", True),
        "polystyrene sulfonate": ("Resina para bajar potasio (NUNCA con sorbitol · separar ≥3–6 h)", (), "md_guided_pause_possible", "Consultar de inmediato ante dolor abdominal intenso o estreñimiento severo.", "midday", "either", 3, False, "Suspender en agua (NUNCA sorbitol); separar ≥3 h (≥6 h si gastroparesia) de otros fármacos.", True),
        "ertapenem": ("Antibiótico carbapenémico 1×/día IV/IM (contra valproato)", ("infection_acute",), "complete_full_course", "Completar días indicados; contraindicado con ácido valproico.", "with_breakfast", "either", 0, False, "Dosis única diaria IV/IM (reducir a 500 mg si CrCl ≤30).", True),
        "posaconazole": ("Antifúngico sistémico potente (comprimidos DR ≠ suspensión)", ("infection_acute",), "complete_full_course", "Completar tratamiento; avisar en toda consulta por bloqueo CYP3A4.", "with_breakfast", "with_food_preferred", 0, True, "Tragar comprimidos DR enteros sin partir; no sustituir por suspensión sin ajuste.", True),
        "piperacillin/tazobactam": ("Antibiótico IV hospitalario de amplio espectro", ("infection_acute",), "complete_full_course", "Infusión IV supervisada; vigilar creatinina con vancomicina.", "with_breakfast", "either", 0, False, "Infusión IV pautada cada 6–8 h (ajustar si CrCl ≤40).", True),
        "cefixime": ("Antibiótico cefalosporina oral (curso completo)", ("infection_acute",), "complete_full_course", "Completar todos los días indicados sin suspender al mejorar.", "with_breakfast", "either", 0, False, "1–2 veces al día con o sin comida (frasco pediátrico 100 mg/5 mL).", True),
        "dicloxacillin": ("Antibiótico oral para infecciones de piel/tejidos blandos (en ayunas)", ("infection_acute",), "complete_full_course", "Completar el curso completo cada 6 horas en ayunas.", "before_breakfast", "empty_stomach", 0, False, "Tomar 1 h antes o 2 h después de comidas con agua.", True),
        "flucloxacillin": ("Antibiótico antiestafilocócico (alerta acidosis con paracetamol crónico)", ("infection_acute",), "complete_full_course", "Completar el curso en ayunas; evitar uso continuo alto de paracetamol.", "before_breakfast", "empty_stomach", 0, False, "Tomar 1 h antes o 2 h después de comidas con agua.", True),
        "minocycline": ("Antibiótico tetraciclina (separar lácteos/hierro · contra retinoides)", ("infection_acute",), "complete_full_course", "Separar de minerales y no acostarse en 30 min; evitar en embarazo y <8 años.", "with_breakfast", "either", 3, False, "Con vaso lleno de agua erguido; separar ≥2–3 h de calcio, hierro, magnesio y lácteos.", True),
        "benzathine benzylpenicillin": ("Penicilina inyectable de depósito (SOLO intramuscular profunda)", ("infection_acute",), "complete_full_course", "Aplicación intramuscular profunda única o semanal según indicación.", "single_dose", "either", 0, False, "EXCLUSIVAMENTE IM profunda (nunca IV).", False),
        "praziquantel": ("Antiparasitario esencial OMS (tomar CON comida sin masticar)", ("infection_acute",), "complete_full_course", "Completar las dosis exactas indicadas; contraindicado con rifampicina.", "with_breakfast", "with_food_required", 0, False, "Tragar rápido con agua durante la comida (sabor muy amargo).", False),
        "secnidazole": ("Antiparasitario dosis única (cero alcohol ≥72 h)", ("infection_acute",), "complete_full_course", "Toma única con comida; evitar alcohol por al menos 3 días.", "single_dose", "with_food_required", 0, False, "Dosis única habitual 2 g con comida; cero alcohol 72 h.", False),
        "permethrin": ("Antiparasitario tópico (5 % sarna vs 1 % piojos)", ("infection_acute",), "complete_full_course", "Aplicar siguiendo exactamente las horas indicadas y repetir al día 7 si se pauta.", "bedtime", "either", 0, False, "Solo uso externo; lavar ropa de cama y toallas en agua caliente.", False),
        "minoxidil": ("Tratamiento para alopecia (confirmar vía tópica vs oral dosis baja)", (), "md_guided_pause_possible", "Uso constante para mantener efecto; vigilar edema o mareo en vía oral.", "bedtime", "either", 0, False, "Confirmar si es loción tópica o comprimido oral (0,625–5 mg/día); lejos de niños y gatos.", True),
        "clobetasol": ("Corticoide tópico de muy alta potencia (máx. 14 días)", (), "complete_full_course", "Usar en capa fina máximo 2 semanas (≤50 g/sem); evitar rostro y pliegues.", "bedtime", "either", 0, False, "Uso externo localizado breve; lavar manos tras aplicar.", False),
        "fusidic acid": ("Antibiótico antiestafilocócico (vía oral/IV CONTRAINDICADA con estatinas)", ("infection_acute",), "complete_full_course", "Completar el curso; si es vía sistémica pausar estatinas + 7 días tras terminar.", "with_breakfast", "with_food_preferred", 0, False, "Confirmar vía tópica vs sistémica (oral/IV contraindicada con estatinas).", True),
        "bimatoprost": ("Colirio nocturno para glaucoma (SOLO 1 gota/noche)", (), "never_stop_abruptly", "Aplicar todas las noches sin exceder 1 gota/día.", "bedtime", "either", 0, False, "1 gota por la noche; retirar lentes de contacto por 15 min.", True),
        "roflumilast": ("Antiinflamatorio oral para EPOC grave (vigilar peso y ánimo)", ("asthma_copd",), "md_guided_pause_possible", "Consultar de inmediato ante cambios de ánimo o pérdida de peso marcada.", "with_breakfast", "either", 0, False, "1 comprimido al día a la misma hora; no alivia crisis agudas.", True),
        "promethazine": ("Antihistamínico sedante (CONTRAINDICADO <2 años · ACB 3)", ("allergy",), "symptom_driven_prn", "Evitar en niños <2 años, ≥65 años, conducción y junto a alcohol/opioides.", "bedtime", "either", 0, False, "Provoca somnolencia intensa; evitar con depresores SNC.", False),
        "bromhexine": ("Mucolítico para fluidificar flemas (evitar en <2 años)", (), "symptom_driven_prn", "Beber abundante agua; no usar en menores de 2 años ni duplicar con ambroxol.", "with_breakfast", "either", 0, False, "3 veces al día con abundante líquido.", False),
        "dimenhydrinate": ("Previene mareo de viaje / náuseas (ACB 3 · muy sedante)", (), "symptom_driven_prn", "Uso puntual 30–60 min antes de viajar; evitar conducir y evitar uso rutinario en ≥65 años.", "prn_as_needed", "either", 0, False, "No duplicar con difenhidramina ni antigripales sedantes.", False),
        "isosorbide dinitrate": ("Vasodilatador nitrato antianginoso (contra sildenafilo/tadalafilo/riociguat)", ("heart_failure",), "never_stop_abruptly", "No suspender bruscamente en angina crónica; jamás combinar con PDE5i/riociguat.", "with_breakfast", "either", 0, False, "Respetar horario asimétrico con pausa nocturna (10–14 h) para evitar tolerancia.", True),
        "trimetazidine": ("Antianginoso metabólico (vigilar temblor/parkinsonismo · contra CrCl <30)", (), "md_guided_pause_possible", "Suspender y consultar si aparece temblor, rigidez o inestabilidad al caminar.", "with_breakfast", "with_food_required", 0, True, "Tragar entero con desayuno y cena.", True),
        "ciprofibrate": ("Reduce triglicéridos elevados (vigilar músculos con estatinas)", ("dyslipidemia",), "md_guided_pause_possible", "Avisar ante dolor muscular intenso u orina oscura.", "with_breakfast", "either", 0, False, "1 cápsula (100 mg) al día; contraindicado en ERC/hepatopatía grave.", True),
        "lovastatin": ("Reduce el colesterol LDL (tomar SIEMPRE con la cena · CYP3A4)", ("dyslipidemia",), "never_stop_abruptly", "Evitar jugo de pomelo e inhibidores potentes CYP3A4 (claritromicina/Paxlovid).", "with_dinner", "with_food_required", 0, False, "Tomar SIEMPRE junto a la cena; sin pomelo.", True),
        "riociguat": ("Tratamiento especializado de hipertensión pulmonar (contra nitratos y PDE5i)", (), "never_stop_abruptly", "VITAL: jamás combinar con nitratos, sildenafilo o tadalafilo ni suspender sin especialista.", "with_breakfast", "either", 1, False, "Pauta cada 8 h; separar ≥1 h de antiácidos con Al/Mg; avisar cambios de tabaquismo.", True),
        "bumetanide": ("Diurético de asa potente (1 mg ≈ 40 mg furosemida · tomar de mañana)", ("heart_failure",), "never_stop_abruptly", "Tomar en la mañana (2.ª dosis antes de las 15:00) y controlar potasio.", "with_breakfast", "either", 0, False, "Confirmar dosis exacta en mg (40× más potente por mg que furosemida).", True),
        "acarbose": ("Frena la subida de azúcar tras comidas (tomar con el primer bocado)", ("diabetes",), "never_stop_abruptly", "En caso de bajada de azúcar con insulina/sulfonilureas usar SOLO glucosa pura (no azúcar de mesa).", "with_breakfast", "with_food_required", 0, False, "Tragar o masticar justo con el primer bocado de cada comida principal.", True),
        "canagliflozin": ("Controla glucosa y protege corazón/riñón (SGLT2 · regla SADMANS)", ("diabetes",), "never_stop_abruptly", "Pausar ante vómitos/diarrea intensos o cirugía; revisar pies periódicamente.", "before_breakfast", "before_meal_30_60m", 0, False, "Tomar antes de la primera comida del día; mantener hidratación.", True),
        "pancreatin": ("Enzimas digestivas para absorber nutrientes (SIEMPRE durante las comidas)", (), "never_stop_abruptly", "Tomar en cada comida y colación; nunca masticar las microesferas.", "with_breakfast", "with_food_required", 0, True, "Tragar cápsulas enteras con líquido frío/tibio durante cada comida.", True),
        "bisacodyl": ("Laxante estimulante nocturno de uso breve (sin leche ni antiácidos)", (), "symptom_driven_prn", "Uso ocasional breve; evitar uso diario prolongado (baja potasio).", "bedtime", "either", 2, True, "Tragar entero al acostarse; separar ≥1–2 h de leche, antiácidos o IBP.", False),
        "cinitapride": ("Facilita el vaciamiento gástrico (15 min antes de comidas)", (), "md_guided_pause_possible", "Usar en ciclos acotados; evitar macrólidos/azoles y enfermedad de Parkinson.", "before_breakfast", "before_meal_30_60m", 0, False, "Tomar 15 minutos antes de desayuno, almuerzo y cena.", True),
        "ibandronate": ("Fortalece el hueso (SOLO 1 vez al MES en ayunas estrictas)", (), "md_guided_pause_possible", "Respetar 1 sola toma mensual; jamás tomar diario ni con CrCl <30.", "weekly_fixed", "empty_stomach", 2, True, "150 mg el mismo día cada mes en ayunas con vaso lleno de agua sola, erguido ≥60 min.", True),
        "flurbiprofen": ("Antiinflamatorio AINE (también en pastillas de garganta Strefen)", ("pain_inflammation",), "symptom_driven_prn", "Usar la dosis mínima por pocos días (pastillas máx. 3 días); evitar con anticoagulantes.", "with_breakfast", "with_food_preferred", 0, False, "Oral: con comida; pastillas Strefen: máx. 5/día × 3 días sin masticar.", False),
        "tenoxicam": ("Antiinflamatorio AINE de acción muy prolongada (~60 h)", ("pain_inflammation",), "symptom_driven_prn", "Evitar en ≥65 años, ERC y anticoagulados por riesgo GI/renal prolongado.", "with_breakfast", "with_food_required", 0, False, "1 toma diaria con comida por el plazo más corto posible.", False),
        "nortriptyline": ("Alivia dolor neuropático/migraña/depresión (tomar de noche · ACB 3)", ("pain_inflammation",), "never_stop_abruptly", "Nunca suspender bruscamente; precaución en ≥65 años y con inhibidores CYP2D6.", "bedtime", "either", 0, False, "Tomar por la noche para aprovechar el efecto sedante y reducir mareo diurno.", True),
        "rivastigmine": ("Apoya memoria en demencia (RETIRAR parche de ayer antes de poner el nuevo)", (), "never_stop_abruptly", "Nunca dejar dos parches puestos al mismo tiempo; evitar anticolinérgicos.", "with_breakfast", "either", 0, False, "Parche: 1 cada 24 h rotando zona de piel tras retirar el anterior.", True),
        "flunarizine": ("Prevención de migraña / vértigo (tomar de noche · vigilar temblor)", (), "md_guided_pause_possible", "Reevaluar cada pocos meses; suspender y consultar si aparece temblor o tristeza marcada.", "bedtime", "either", 0, False, "Tomar siempre por la noche (5 mg en ≥65 años).", True),
        "hydromorphone": ("Analgésico opioide potente (ISMP LASA con morfina · ~5× más fuerte)", ("pain_inflammation",), "never_stop_abruptly", "Nunca suspender de golpe tras uso crónico ni combinar con alcohol/benzodiacepinas.", "with_breakfast", "either", 0, True, "Tragar enteros los comprimidos LP (Jurnista) sin partir ni triturar.", True),
        "disulfiram": ("Apoyo en abstinencia de alcohol (CERO alcohol 14 d · contra metronidazol)", (), "md_guided_pause_possible", "Evitar por completo alcohol en bebidas, alimentos y jarabes durante y 14 días tras suspender.", "with_breakfast", "either", 0, False, "1 toma diaria matutina; vigilar warfarina y fenitoína.", True),
        "pyridostigmine": ("Mantiene fuerza muscular en miastenia gravis (NUNCA saltar dosis)", (), "never_stop_abruptly", "VITAL: cumplir horario exacto; consultar URGENTE ante dificultad para tragar o respirar.", "with_breakfast", "with_food_preferred", 0, True, "Tomar 30–60 min antes de comidas si hay dificultad para tragar; no partir comprimidos retard.", True),
        "varenicline": ("Ayuda a dejar de fumar (tomar CON comida y agua · vigilar CYP1A2 al dejar tabaco)", (), "complete_full_course", "Completar pauta de 12 semanas; avisar al médico si tomas clozapina/olanzapina/teofilina/warfarina.", "with_breakfast", "with_food_required", 0, False, "Tomar tras comer con un vaso lleno de agua para minimizar náuseas.", True),
        "meperidine": ("Analgésico opioide solo para dolor agudo breve (≤48 h · evitar en ERC y ≥65 años)", ("pain_inflammation",), "symptom_driven_prn", "Uso hospitalario/agudo breve; contraindicada con IMAO y en ERC grave.", "prn_as_needed", "either", 0, False, "No utilizar en dolor crónico ni por más de 48 horas.", False),
        "anastrozole": ("Terapia hormonal diaria para cáncer de mama HR+", (), "never_stop_abruptly", "Mantener adherencia diaria continua; no combinar con tamoxifeno ni estrógenos.", "with_breakfast", "either", 0, False, "1 comprimido (1 mg) diario con o sin comidas.", True),
        "abemaciclib": ("Terapia dirigida CDK4/6 continua cada 12 h (control diarrea · sin pomelo)", (), "never_stop_abruptly", "Toma continua cada 12 h sin semana de pausa; avisar ante diarrea o falta de aire.", "with_breakfast", "either", 0, True, "Tragar entero cada 12 h con o sin comida; sin pomelo.", True),
        "baricitinib": ("Inmunomodulador JAK1/2 diario (ajuste renal · vacunas vivas contraindicadas)", (), "never_stop_abruptly", "Evitar vacunas vivas, biológicos y embarazo; ajustar a 2 mg si TFG 30–60.", "with_breakfast", "either", 0, False, "1 comprimido diario (2 o 4 mg) con o sin comida.", True),
        "rituximab": ("Biológico anti-CD20 IV en ciclos (vacunas vivas contraindicadas 6–12 m)", (), "never_stop_abruptly", "Infusión hospitalaria periódica; cribado VHB obligatorio y coordinación de vacunas.", "single_dose", "either", 0, False, "Infusión IV especializada con premedicación.", False),
        "infliximab": ("Biológico anti-TNFα IV periódico (vacunas vivas contraindicadas · TB/VHB)", (), "never_stop_abruptly", "Cumplir infusiones programadas; avisar ante fiebre o infección antes del ciclo.", "single_dose", "either", 0, False, "Infusión IV periódica cada 6–8 semanas en mantenimiento.", False),
        "etanercept": ("Biológico anti-TNFα subcutáneo (PAUTA SEMANAL · vacunas vivas contraindicadas)", (), "never_stop_abruptly", "Aplicar 1 vez/semana en día fijo; pausar y consultar ante fiebre o infección activa.", "weekly_fixed", "either", 0, False, "Inyección SC 50 mg semanal (refrigerado 2–8 °C; nunca diario).", True),
        "bicalutamide": ("Antiandrógeno oral diario para cáncer de próstata (vigilar INR e hígado)", (), "never_stop_abruptly", "Mantener toma diaria; controlar INR si usas warfarina/acenocumarol.", "with_breakfast", "either", 0, False, "1 comprimido (50 o 150 mg) al día a la misma hora.", True),
        "ruxolitinib": ("Inhibidor JAK1/2 hematológico cada 12 h (NUNCA suspender de golpe)", (), "never_stop_abruptly", "VITAL: nunca suspender bruscamente por riesgo de rebote grave de síntomas; recorte 50 % con fluconazol >200 mg/CYP3A4i.", "with_breakfast", "either", 0, False, "Pauta cada 12 h con o sin comidas; evitar vacunas vivas.", True),
    }
    return {
        inn: DrugTransversalMeta(
            patient_role_es=role,
            default_indications=inds,
            discontinuation_class=disc_cls,
            discontinuation_note_es=disc_note,
            schedule=DrugScheduleSpec(
                slot,
                food,
                separate_cations_h=sep_h,
                do_not_crush=no_crush,
                swallowing_note_es=swallow_note,
                consistent_time_daily=consistent,
            ),
        )
        for inn, (role, inds, disc_cls, disc_note, slot, food, sep_h, no_crush, swallow_note, consistent) in raw.items()
    }
