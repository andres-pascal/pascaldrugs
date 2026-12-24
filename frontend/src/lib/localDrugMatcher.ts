/**
 * 100% On-Device, Zero-Network, Zero-PHI Rx / Medication Box / Pharmacy Receipt Text Matcher (v2.42.0).
 *
 * Matches locally-OCR'd text against the bundled Clean-Room Knowledge Cube lexicon (`localDrugLexicon.json`:
 * 1,171 INNs + 303 FDC combos + 6,800+ LATAM/Spain aliases) completely in browser RAM.
 * ZERO bytes of prescription/receipt/Kardex text ever leave the user's device, and scanning works 100% offline.
 */

import rawLexicon from "@/data/localDrugLexicon.json";
import type { BoxTextMatchItem, BoxTextMatchResponse, ProductCategory, SupplementSubtype } from "./types";

type DrugTuple = [
  string, // 0: inn_en
  string, // 1: display_es
  string, // 2: therapeutic_class_es
  number, // 3: 0=medication, 1=supplement
  string | null, // 4: supplement_subtype
  string[], // 5: normalized aliases
];

type ComboTuple = [
  string, // 0: brand_display
  string[], // 1: ingredients_en
  string[], // 2: ingredients_display_es
  string[], // 3: normalized aliases
];

interface LocalLexiconPayload {
  version: string;
  reviewed_iso: string;
  drug_count: number;
  combo_count: number;
  drugs: DrugTuple[];
  combos: ComboTuple[];
  country_brands: Record<string, Record<string, string[]>>;
}

const DOSE_EXTRACT_RE =
  /\b(\d+(?:[.,]\d+)?\s*\/\s*\d+(?:[.,]\d+)?\s*(?:mcg|µg|ug|mg|g|ui|iu|ml)|\d+(?:[.,]\d+)?\s*(?:mcg|µg|ug|mg|g|ui|iu|ml)(?:\s*\/\s*\d+(?:[.,]\d+)?\s*(?:ml|mg|mcg|g))?)\b/i;

const FREQ_EXTRACT_RE =
  /\b((?:cada|c\/|every|a\s+cada)\s*\d{1,2}\s*(?:h|hs|hrs|horas?|hours?)|(?:1|una|uma|2|dos|duas|3|tres|três|4|cuatro)\s*(?:ve(?:z|ces)|x)\s*(?:al\s*d[íi]a|ao\s*dia|por\s*d[íi]a|por\s*semana|a\s*la\s*semana|daily|weekly)|(?:once|twice|three\s+times)\s+(?:daily|a\s+day|weekly|a\s+week)|(?:q\d{1,2}h|q24h|qd|bid|tid|qid|qod|prn)|(?:en\s+ayunas|em\s+jejum|on\s+empty\s+stomach)|(?:en\s+la\s+noche|por\s+la\s+noche|al\s+acostarse|[àa]\s+noite|at\s+bedtime)|(?:cada\s+ma[ñn]ana|por\s+la\s+ma[ñn]ana|pela\s+manh[ãa]|every\s+morning)|(?:diario|diariamente|todos\s+los\s+d[íi]as|todo\s+dia|semanal|semanalmente|cada\s+semana))\b/i;

const DEFENSIVE_SCRUB_PATTERNS: RegExp[] = [
  /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g,
  /\b\d{1,2}\.\d{3}\.\d{3}-[\dkK]\b/g,
  /\b\d{3}\.\d{3}\.\d{3}-\d{2}\b/g,
  /\b(?:R\$|US\$|S\/|\$|€|£)\s*\d[\d.,]*\b/gi,
  /\b\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{2})?\b/g,
  /\b\d{8,14}\b/g,
  /^\s*\d{1,2}\s*[xX*]\s+/g,
  /\b(?:c\/|x\s*)\d{1,3}\s*(?:comp|tab|caps|un|und|u)?\b/gi,
];

const RECEIPT_SIGNAL_RE =
  /\b(boleta|factura|subtotal|total\s+a\s+pagar|iva\b|igv\b|icms\b|vuelto|efectivo|transbank|redcompra|nf-?e|cfdi|drogasil|cruz\s+verde|salcobrand|ahumada|farmacity|inkafarma|mifarma)\b/i;
const RX_SIGNAL_RE =
  /\b(receta|rx\b|rp\.?|prescripci[óo]n|indicaciones|posolog[íi]a|tomar\s+\d|cada\s+\d{1,2}\s*h|c\/\d{1,2}h|en\s+ayunas|en\s+la\s+noche)\b/i;

const BOX_STOPWORDS = new Set<string>([
  "comprimido", "comprimidos", "comprimido recubierto", "recubiertos", "recubierto", "comp", "comps", "cpr",
  "revestido", "revestidos", "capsula", "capsulas", "caps", "cap", "tableta", "tabletas", "tab", "tabs",
  "tablet", "tablets", "caplet", "caplets", "pill", "pills", "via oral", "oral", "uso oral", "uso adulto",
  "adulto", "adultos", "pediatrico", "solucion", "suspension", "jarabe", "gotas", "crema", "fco", "frasco",
  "gel", "pomada", "inyectable", "inhalador", "spray", "sobres", "blister", "caja", "cajas", "envase",
  "contiene", "contains", "contem", "cada", "each", "lote", "lot", "exp", "cad", "caducidad",
  "venc", "vencimiento", "val", "validade", "registro", "reg", "isp", "anvisa", "invima",
  "cofepris", "aemps", "fda", "receta", "medica", "prescription", "venta", "libre", "bajo",
  "generico", "generic", "bioequivalente", "laboratorio", "laboratorios", "pharma", "farma",
  "bayer", "pfizer", "novartis", "roche", "sanofi", "merck", "msd", "gsk", "astrazeneca",
  "abbott", "sandoz", "teva", "cinfa", "normon", "kern", "stada", "bago", "saval",
  "chile", "eurofarma", "ems", "medley", "ache", "neo quimica", "cimed", "extra strength",
  "rapid release", "extended release", "liberacion prolongada", "accion prolongada",
  "sodica", "sodico", "potasica", "potasico", "clorhidrato", "cloridrato", "maleato",
  "besilato", "tartrato", "fumarato", "succinato", "mesilato", "citrato", "monoidratada",
  "dihidrato", "anidra", "anhidra", "calcio", "magnesio", "hierro", "sodio", "potasio",
  "pain reliever", "fever reducer", "antipiretico", "analgesico", "antiinflamatorio",
  "mantener fuera", "alcance", "ninos", "children", "criancas", "conservar", "temperatura",
  "tomar", "manana", "noche", "desayuno", "almuerzo", "cena", "horas", "dias", "semanas",
  "paciente", "doctor", "medico", "clinica", "hospital", "fecha", "indicaciones", "posologia",
  "boleta", "electronica", "factura", "subtotal", "total", "iva", "igv", "icms", "neto", "exento",
  "descuento", "dcto", "desc", "vuelto", "cambio", "efectivo", "debito", "credito", "tarjeta",
  "visa", "mastercard", "transbank", "redcompra", "cajero", "sucursal", "folio", "unid", "unidad",
  "unidades", "und", "cant", "cantidad", "precio", "valor", "importe", "farmacia", "farmacias",
  "drogaria", "drogueria", "botica", "cruz verde", "salcobrand", "ahumada", "simi", "drogasil",
  "raia", "farmacity", "inkafarma", "mifarma", "guadalajara", "benavides", "fybeca", "cruz azul",
]);

function normalizeLexText(raw: string): string {
  return raw
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9\s/-]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function isWithinOneEdit(a: string, b: string): boolean {
  const la = a.length;
  const lb = b.length;
  if (Math.abs(la - lb) > 1) return false;
  if (a === b) return true;
  let i = 0;
  let j = 0;
  let edits = 0;
  while (i < la && j < lb) {
    if (a[i] === b[j]) {
      i++;
      j++;
    } else {
      edits++;
      if (edits > 1) return false;
      if (la > lb) {
        i++;
      } else if (lb > la) {
        j++;
      } else {
        i++;
        j++;
      }
    }
  }
  if (i < la || j < lb) edits++;
  return edits <= 1;
}

interface LexiconIndexes {
  drugByInn: Map<string, DrugTuple>;
  drugByAlias: Map<string, DrugTuple>;
  comboByAlias: Map<string, ComboTuple>;
  countryBrands: Record<string, Record<string, string[]>>;
  fuzzyKeys: Array<[string, string]>;
}

let cachedIndexes: LexiconIndexes | null = null;

function getIndexes(): LexiconIndexes {
  if (cachedIndexes) return cachedIndexes;
  const lex = rawLexicon as unknown as LocalLexiconPayload;
  const drugByInn = new Map<string, DrugTuple>();
  const drugByAlias = new Map<string, DrugTuple>();
  const comboByAlias = new Map<string, ComboTuple>();
  const fuzzyKeys: Array<[string, string]> = [];
  const seenFuzzy = new Set<string>();

  for (const d of lex.drugs) {
    const inn = d[0];
    drugByInn.set(inn, d);
    for (const al of d[5]) {
      if (!drugByAlias.has(al)) {
        drugByAlias.set(al, d);
      }
      if (al.length >= 6 && !al.includes(" ") && !BOX_STOPWORDS.has(al)) {
        const fk = `${al}|${inn}`;
        if (!seenFuzzy.has(fk)) {
          seenFuzzy.add(fk);
          fuzzyKeys.push([al, inn]);
        }
      }
    }
  }

  for (const c of lex.combos) {
    for (const al of c[3]) {
      if (!comboByAlias.has(al)) {
        comboByAlias.set(al, c);
      }
    }
  }

  cachedIndexes = {
    drugByInn,
    drugByAlias,
    comboByAlias,
    countryBrands: lex.country_brands || {},
    fuzzyKeys,
  };
  return cachedIndexes;
}

function scrubLineNoise(line: string): string {
  let cleaned = line;
  for (const pat of DEFENSIVE_SCRUB_PATTERNS) {
    cleaned = cleaned.replace(pat, " ");
  }
  return cleaned.replace(/\s+/g, " ").trim();
}

function extractFirstDose(text: string): string | null {
  const m = DOSE_EXTRACT_RE.exec(text);
  if (!m) return null;
  return m[1].replace(/\s+/g, " ").replace(/\bug\b/gi, "mcg").trim().slice(0, 28);
}

function extractLineFrequency(line: string): string | null {
  const m = FREQ_EXTRACT_RE.exec(line);
  if (!m) return null;
  return m[1].replace(/\s+/g, " ").trim().slice(0, 32);
}

function extractLinePhrases(line: string): string[] {
  const phrases: string[] = [];
  const seen = new Set<string>();
  const add = (p: string) => {
    const clean = p.trim();
    if (clean.length < 3 || seen.has(clean) || BOX_STOPWORDS.has(clean) || /^\d+$/.test(clean)) return;
    seen.add(clean);
    phrases.push(clean);
  };

  const stripped = normalizeLexText(
    line.replace(new RegExp(DOSE_EXTRACT_RE.source, "gi"), " ").replace(new RegExp(FREQ_EXTRACT_RE.source, "gi"), " "),
  );
  if (!stripped) return phrases;
  add(stripped);
  const words = stripped.split(" ").filter((w) => w.length >= 2 && !/^\d+$/.test(w));
  for (const n of [3, 2, 1]) {
    for (let i = 0; i <= words.length - n; i++) {
      const gram = words.slice(i, i + n).join(" ");
      if (gram.length >= 3) add(gram);
    }
  }
  return phrases.slice(0, 40);
}

function toTitleCase(s: string): string {
  return s.replace(/\b\w/g, (ch) => ch.toUpperCase());
}

/**
 * Match locally-OCR'd medication box, prescription, Kardex, or pharmacy receipt text 100% on-device.
 * Never transmits raw OCR text over the network (0% PHI & offline-capable).
 */
export function matchMedicationBoxTextLocal(
  rawText: string,
  countryIso2 = "CL",
  lang: "es" | "en" | "pt" = "es",
  documentKind: "auto" | "box" | "prescription" | "receipt" = "auto",
  maxMatches = 40,
): BoxTextMatchResponse {
  const idx = getIndexes();
  const iso = (countryIso2 || "CL").trim().toUpperCase();
  const rawLines = rawText
    .split(/[\r\n|;]+/)
    .map((ln) => scrubLineNoise(ln.trim()))
    .filter(Boolean)
    .slice(0, 180);

  const scrubbedAll = rawLines.join("\n");
  const globalDose = extractFirstDose(scrubbedAll) || extractFirstDose(rawText);

  type ScoredHit = {
    lineIdx: number;
    priority: number;
    negLen: number;
    key: string;
    item: BoxTextMatchItem;
    coveredInns: string[];
  };

  const scored: ScoredHit[] = [];
  const seenKeys = new Set<string>();
  const comboCoveredByLine = new Map<number, Set<string>>();
  const allComboCovered = new Set<string>();

  const comboPrefix =
    lang === "en" ? "Fixed-dose combination" : lang === "pt" ? "Combinação fixa" : "Combinación fija";

  for (let lineIdx = 0; lineIdx < rawLines.length; lineIdx++) {
    const line = rawLines[lineIdx];
    const lineDose = extractFirstDose(line);
    const lineFreq = extractLineFrequency(line);
    const phrases = extractLinePhrases(line);
    let lineHadExact = false;

    for (const phrase of phrases) {
      // 1. Country-scoped brands (prevents LATAM/Spain brand collisions like Tavor / Plidan)
      const scoped = idx.countryBrands[phrase];
      if (scoped && scoped[iso]) {
        const ingList = scoped[iso];
        const key = `scoped:${ingList.join("+")}`;
        if (!seenKeys.has(key)) {
          seenKeys.add(key);
          lineHadExact = true;
          const ingDisp = ingList.map((inn) => {
            const d = idx.drugByInn.get(inn);
            return d ? d[1].split("(")[0].trim() : toTitleCase(inn);
          });
          const isCombo = ingDisp.length > 1;
          if (isCombo) {
            const set = comboCoveredByLine.get(lineIdx) || new Set<string>();
            for (const inn of ingList) {
              set.add(inn);
              allComboCovered.add(inn);
            }
            comboCoveredByLine.set(lineIdx, set);
          }
          const firstDrug = idx.drugByInn.get(ingList[0]);
          const cat: ProductCategory = !isCombo && firstDrug && firstDrug[3] === 1 ? "supplement" : "medication";
          const sub = (!isCombo && firstDrug ? (firstDrug[4] as SupplementSubtype | null) : null) ?? null;
          scored.push({
            lineIdx,
            priority: 1,
            negLen: -phrase.length,
            key,
            item: {
              display_name: isCombo ? toTitleCase(phrase) : ingDisp[0] || toTitleCase(phrase),
              inn_en: isCombo ? phrase : ingList[0],
              product_category: cat,
              supplement_subtype: sub,
              is_combo: isCombo,
              ingredients_display: ingDisp,
              matched_text_token: phrase,
              detected_dose_text: lineDose,
              detected_frequency_text: lineFreq,
              therapeutic_class: isCombo
                ? `${comboPrefix} (${ingDisp.join(" + ")})`
                : firstDrug?.[2] || (lang === "en" ? "Medication" : "Medicamento"),
              confidence: "high",
            },
            coveredInns: ingList,
          });
        }
        continue;
      }

      // 2. Exact FDC combo brand
      const combo = idx.comboByAlias.get(phrase);
      if (combo) {
        const key = `combo:${combo[0].toLowerCase()}`;
        if (!seenKeys.has(key)) {
          seenKeys.add(key);
          lineHadExact = true;
          const set = comboCoveredByLine.get(lineIdx) || new Set<string>();
          for (const inn of combo[1]) {
            set.add(inn);
            allComboCovered.add(inn);
          }
          comboCoveredByLine.set(lineIdx, set);
          scored.push({
            lineIdx,
            priority: 0,
            negLen: -phrase.length,
            key,
            item: {
              display_name: combo[0],
              inn_en: combo[0].toLowerCase(),
              product_category: "medication",
              supplement_subtype: null,
              is_combo: true,
              ingredients_display: combo[2],
              matched_text_token: phrase,
              detected_dose_text: lineDose,
              detected_frequency_text: lineFreq,
              therapeutic_class: `${comboPrefix} (${combo[2].join(" + ")})`,
              confidence: "high",
            },
            coveredInns: combo[1],
          });
        }
        continue;
      }

      // 3. Exact INN or global/regional brand alias
      const drug = idx.drugByAlias.get(phrase);
      if (drug) {
        const inn = drug[0];
        const key = `drug:${inn}`;
        if (!seenKeys.has(key)) {
          seenKeys.add(key);
          lineHadExact = true;
          const display = drug[1].split("(")[0].trim();
          scored.push({
            lineIdx,
            priority: 2,
            negLen: -phrase.length,
            key,
            item: {
              display_name: display,
              inn_en: inn,
              product_category: drug[3] === 1 ? "supplement" : "medication",
              supplement_subtype: (drug[4] as SupplementSubtype | null) ?? null,
              is_combo: false,
              ingredients_display: [display],
              matched_text_token: phrase,
              detected_dose_text: lineDose,
              detected_frequency_text: lineFreq,
              therapeutic_class: drug[2],
              confidence: "high",
            },
            coveredInns: [inn],
          });
        }
      }
    }

    // 4. Bounded 1-edit OCR typo rescue on single words >= 6 chars if no exact hit on this line
    if (!lineHadExact) {
      const words = normalizeLexText(line)
        .split(" ")
        .filter((w) => w.length >= 6 && !/^\d+$/.test(w) && !BOX_STOPWORDS.has(w));
      for (const word of words) {
        for (const [aliasKey, inn] of idx.fuzzyKeys) {
          if (Math.abs(aliasKey.length - word.length) > 1) continue;
          if (aliasKey[0] !== word[0]) continue;
          if (isWithinOneEdit(word, aliasKey)) {
            const key = `drug:${inn}`;
            if (!seenKeys.has(key)) {
              const drug = idx.drugByInn.get(inn);
              if (drug) {
                seenKeys.add(key);
                const display = drug[1].split("(")[0].trim();
                scored.push({
                  lineIdx,
                  priority: 3,
                  negLen: -word.length,
                  key,
                  item: {
                    display_name: display,
                    inn_en: inn,
                    product_category: drug[3] === 1 ? "supplement" : "medication",
                    supplement_subtype: (drug[4] as SupplementSubtype | null) ?? null,
                    is_combo: false,
                    ingredients_display: [display],
                    matched_text_token: word,
                    detected_dose_text: lineDose,
                    detected_frequency_text: lineFreq,
                    therapeutic_class: drug[2],
                    confidence: "medium",
                  },
                  coveredInns: [inn],
                });
              }
            }
            break;
          }
        }
      }
    }
  }

  // Suppress single-drug hits already covered by a combo on the same line (or single-box combo scan)
  const filtered = scored.filter((hit) => {
    if (hit.item.is_combo) return true;
    const inn = hit.coveredInns[0];
    if (comboCoveredByLine.get(hit.lineIdx)?.has(inn)) return false;
    if (rawLines.length <= 4 && allComboCovered.has(inn)) return false;
    return true;
  });

  filtered.sort((a, b) => a.lineIdx - b.lineIdx || a.priority - b.priority || a.negLen - b.negLen);
  const matches = filtered.slice(0, maxMatches).map((h) => h.item);

  let detectedKind: "box" | "prescription" | "receipt" = "box";
  if (documentKind === "receipt" || documentKind === "prescription" || documentKind === "box") {
    detectedKind = documentKind;
  } else if (RECEIPT_SIGNAL_RE.test(rawText)) {
    detectedKind = "receipt";
  } else if (RX_SIGNAL_RE.test(rawText) || matches.length >= 2) {
    detectedKind = "prescription";
  }

  const noteEs =
    matches.length > 0
      ? lang === "en"
        ? `Matched ${matches.length} medication(s) 100% locally on your device (0 text sent to servers · works offline). Verify doses before confirming.`
        : lang === "pt"
          ? `${matches.length} medicamento(s) identificado(s) 100% localmente no dispositivo (0 texto enviado a servidores · funciona offline). Confirme as doses antes de adicionar.`
          : `${matches.length} medicamento(s) identificado(s) 100 % en tu dispositivo (0 texto de receta enviado a servidores · funciona sin internet). Revisa y confirma cada dosis antes de agregar.`
      : lang === "en"
        ? "No catalog medication names were matched locally. Try better lighting or enter the active ingredient manually."
        : lang === "pt"
          ? "Nenhum medicamento do catálogo foi identificado localmente. Tente outra foto com mais luz ou digite o princípio ativo."
          : "No se identificaron medicamentos del catálogo localmente. Prueba con mejor iluminación o escribe el principio activo manualmente.";

  return {
    lang,
    document_kind_detected: detectedKind,
    detected_dose_text: globalDose,
    matches,
    note_es: noteEs,
  };
}
