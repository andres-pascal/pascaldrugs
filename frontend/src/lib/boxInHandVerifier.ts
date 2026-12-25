/**
 * "Verificador de Caja en Mano" (v2.44.0 · 100 % On-Device · 0 % PHI).
 *
 * Cross-checks any physically scanned medication box (OCR / Barcode) against the
 * patient's active regimen and Agreed Action Plan in <1 ms to catch post-discharge
 * drift: suspended/replaced boxes, temporarily paused medications, and cross-brand
 * duplicates (e.g. "Lipitor" vs "Atorvastatina").
 */

import type { AgreedActionPlan, BoxTextMatchItem } from "@/lib/types";

export type BoxInHandVerdictKind =
  | "suspended_in_plan"
  | "paused_in_plan"
  | "duplicate_active"
  | "safe_to_test_or_add";

export interface BoxInHandVerdict {
  kind: BoxInHandVerdictKind;
  badgeEs: string;
  detailEs: string;
  tone: "rose" | "amber" | "emerald";
  autoUncheck: boolean;
}

function norm(s: string | null | undefined): string {
  return (s || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

export function verifyBoxAgainstCurrentPlan(
  scanned: Pick<BoxTextMatchItem, "inn_en" | "display_name" | "ingredients_display">,
  context: {
    existingMedications: string[];
    resolvedDrugInns?: string[];
    agreedPlan?: AgreedActionPlan | null;
  },
): BoxInHandVerdict {
  const scannedTokens = new Set(
    [
      scanned.inn_en,
      scanned.display_name,
      ...(scanned.ingredients_display || []),
    ]
      .map(norm)
      .filter(Boolean),
  );

  const plan = context.agreedPlan;
  if (plan) {
    // 1. Check explicitly stopped/replaced posologies in Agreed Action Plan
    for (const pos of plan.posologies || []) {
      const posInn = norm(pos.drug_inn_en);
      const posDisp = norm(pos.drug_display_es);
      const matches = (posInn && scannedTokens.has(posInn)) || (posDisp && scannedTokens.has(posDisp));
      if (!matches) continue;
      if (pos.status === "stop") {
        return {
          kind: "suspended_in_plan",
          badgeEs: "CAJA SUSPENDIDA / REEMPLAZADA EN TU PLAN",
          detailEs:
            "Este medicamento figura como suspendido en tu Plan Acordado. No lo mezcles con tu esquema actual sin confirmar con tu médico.",
          tone: "rose",
          autoUncheck: true,
        };
      }
      if (pos.status === "pause") {
        return {
          kind: "paused_in_plan",
          badgeEs: "EN PAUSA TEMPORAL EN TU PLAN",
          detailEs:
            "Figura pausado temporalmente en tu Plan Acordado. Verifica la fecha de reinicio antes de volver a tomarlo.",
          tone: "amber",
          autoUncheck: true,
        };
      }
    }

    // 2. Also check plan decisions that retired/suspended a drug (incl. v2.46.0 non-PPI MBE deprescribing!)
    for (const dec of plan.decisions || []) {
      const target = norm(dec.target_drug_es);
      const isDeprescribeId =
        /^(opt_mbe_deprescribe|rescue_deprescribe)/i.test(dec.option_id || "") ||
        (dec.action_type === "pause_temporary" &&
          dec.resume_days === null &&
          /\bsuspend|retirar|reemplazar|deprescrib|desescal|evitar/i.test(dec.label_es || ""));
      const isStopAction =
        dec.action_type === "switch_drug" ||
        isDeprescribeId ||
        /\bsuspend|retirar|reemplazar|deprescrib/i.test(dec.label_es || "");
      if (isStopAction && target && scannedTokens.has(target)) {
        return {
          kind: "suspended_in_plan",
          badgeEs: "CAJA SUSPENDIDA / REEMPLAZADA EN TU PLAN",
          detailEs: `En tu Plan Acordado consta "${dec.label_es}". Confirma antes de volver a usar esta caja.`,
          tone: "rose",
          autoUncheck: true,
        };
      }
      if (dec.action_type === "pause_temporary" && target && scannedTokens.has(target)) {
        return {
          kind: "paused_in_plan",
          badgeEs: "EN PAUSA TEMPORAL EN TU PLAN",
          detailEs: `En tu Plan Acordado figura pausado: "${dec.label_es}".`,
          tone: "amber",
          autoUncheck: true,
        };
      }
    }
  }

  // 3. Check active medications & resolved INNs for cross-brand duplication (e.g. Lipitor vs Atorvastatina)
  const activeTokens = new Set(
    [...(context.existingMedications || []), ...(context.resolvedDrugInns || [])]
      .map(norm)
      .filter(Boolean),
  );
  for (const tok of scannedTokens) {
    if (activeTokens.has(tok)) {
      return {
        kind: "duplicate_active",
        badgeEs: "YA ESTÁ EN TU BOTIQUÍN · POSIBLE DUPLICIDAD",
        detailEs:
          "Este principio activo ya figura en tu lista actual (puede ser otra marca comercial del mismo remedio). Evita tomarlo doble.",
        tone: "amber",
        autoUncheck: true,
      };
    }
  }

  return {
    kind: "safe_to_test_or_add",
    badgeEs: "NUEVO PARA VERIFICAR",
    detailEs:
      "No aparece suspendido ni repetido en tu botiquín. Puedes probarlo hoy (modo farmacia) o agregarlo a tu lista.",
    tone: "emerald",
    autoUncheck: false,
  };
}
