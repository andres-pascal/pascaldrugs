# Frontera Modular Arquitectónica: Núcleo 100 % No-SaMD (`v2.32.0`) vs. Módulo Hospitalario SaMD Futuro (`v3.x`)

**Fecha:** 2026-12-23 · **Alineación Regulatoria:** FDA *Clinical Decision Support Software* (Rev. Ene 2026 · 4 Criterios Non-Device CDS) · EU MDR 2017/745 *MDCG 2019-11 Rev. 1* · IMDRF SaMD N12 · Regulación Sanitaria LATAM (INVIMA / ISP / COFEPRIS / ANVISA / ANMAT).

---

## 1. Principio Rector: Separación Modular Estricta

**Concomitant Pascal (`drugsconcomitant.com`) permanece 100 % No-SaMD, 0 % PHI y Clean-Room Comercial.**

Conforme a la guía **EU MDR MDCG 2019-11 Rev. 1** sobre software modular, una plataforma clínica puede mantener su núcleo público libre de calificación como dispositivo médico (*Non-Device CDS*) siempre y cuando cualquier funcionalidad que cruce hacia **SaMD (Clase IIa / IIb)** —como dosificación bayesiana PK/PD individualizada a partir de laboratorios numéricos continuos (creatinina sérica exacta, K+ exacto, niveles valle de tacrolimus/vancomicina, ECG digital)— se aísle en un **módulo independiente, con contrato API separado, despliegue segregado y sistema de gestión de calidad (ISO 13485 / IEC 62304)**, sin contaminar el núcleo público.

| Dimensión | Núcleo Público No-SaMD (`v2.32.0` — Actual) | Módulo Hospitalario SaMD Futuro (`v3.x` — Aislado) |
|---|---|---|
| **Entradas aceptadas** | Estratos categóricos oficiales (`moderate_ckd`, `child_b`, `hyperkalemia`), lista de fármacos, formulación confirmada (`EC-MPS`), fenotipo PGx categórico. **0 valores numéricos de laboratorio** (bloqueado por Gate 2). | Valores numéricos continuos de laboratorio/TDM (`Cr`, `K+`, `QTc ms`, concentraciones valle, peso/talla) y conexión HL7 FHIR / EHR con consentimiento hospitalario. |
| **Salida al clínico** | Opciones terapéuticas **auditables (Criterio 4 FDA)** respaldadas por guías MBE, ficha técnica, mecanismos PK/PD, capas epistémicas `E1/E2/E3`, umbrales bibliográficos y perfil mecanístico objetivo. **0 probabilidades clínicas individuales inventadas.** | Recomendaciones cuantitativas de dosis individualizadas, simulaciones de curva concentración-tiempo (*PopPK/Bayesian MAP*), alertas en tiempo real integradas a prescripción electrónica (CPOE). |
| **Privacidad (PHI)** | **0 % PHI** (procesamiento efímero sin identificadores de paciente ni historia clínica almacenada). | Gestión HIPAA / GDPR / Ley 1581 / Ley 21.719 en infraestructura hospitalaria dedicada con BAA/DPA y auditoría de accesos. |
| **Revisión independiente (Criterio 4)** | Toda tarjeta del optimizador expone el bloque `OptionAuditProof` (`E1/E2/E3`, mecanismo, guía oficial, ajuste orgánico y acceso en 34 países) para que el clínico verifique cada paso sin depender de una caja negra. | Validación clínica prospectiva, evaluación de desempeño clínico (CER/PER), gestión de riesgos ISO 14971 y marcado CE / registro sanitario nacional antes de uso asistencial. |

---

## 2. Arquitectura Física de Frontera (Zero-Leakage)

```text
┌────────────────────────────────────────────────────────────────────────────┐
│  NÚCLEO PÚBLICO 100 % No-SaMD · 0 % PHI (drugsconcomitant.com · v2.32.0)   │
│                                                                            │
│  [1] DrugMechanisticTensor (1,170 INNs · PK/PD/Guías · E1/E2/E3)           │
│  [2] PharmacologicalEquation (Rowland-Giacomini + 16 Ejes + Noisy-OR)      │
│  [3] GuidelineRescueLadder + DeadEndRescue (5 operadores · 34 países)      │
│  [4] Governance CI Gates 1–12 (Bloqueo OpenAPI 60+ campos numéricos/PHI)   │
└──────────────────────────────────┬─────────────────────────────────────────┘
                                   │  Solo lectura de metadatos bibliográficos
                                   │  inmutables (versión firmada del Cubo)
                                   ▼
┌────────────────────────────────────────────────────────────────────────────┐
│  FUTURO MÓDULO HOSPITALARIO SaMD LICENCIADO (Repo / Contenedor separado)   │
│  • ISO 13485 · IEC 62304 · ISO 14971 · HL7 FHIR R4                         │
│  • Motor PopPK / Bayesiano con laboratorios numéricos y TDM                │
│  • Despliegue on-premise o nube hospitalaria con registro sanitario        │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Controles Automáticos Continuos (Governance CI Gates 1–12)

El cumplimiento No-SaMD y Clean-Room del núcleo público no depende de disciplina manual: está protegido en cada *commit* por **12 compuertas automatizadas**:

1. **Gate 1 — Clean-Room Comercial:** 0 referencias a bases propietarias o licencias no comerciales (`NC`).
2. **Gate 2 — Bloqueo No-SaMD / No-IVDR:** Prohibición estricta de lenguaje imperativo prescriptivo, afirmaciones diagnósticas, probabilidades diagnósticas individuales y **>60 campos prohibidos en el esquema OpenAPI** (`egfr`, `potassium`, `qtc_ms`, `diagnostic_probability`, `confidence_score`, `certainty_pct`, `load_score`, `raw_vcf`, etc.).
3. **Gates 3–9 — Trazabilidad, Integridad y Simetría:** Fuentes HTTPS oficiales, frescura ≤365 días, 0 duplicados RxCUI/INN, 0 huérfanos en catálogos hospitalarios/estratos, simetría posología↔DDI y coherencia bidireccional de 34 países.
4. **Gates 10–12 (`v2.32.0`):**
   - **Gate 10:** 0 fugas de etiquetas cruzadas entre fármacos en las 32 guías, sincronización automática de paquetes declarativos (`pack_00..03`) y mapa exacto `indication_code → guideline_id`.
   - **Gate 11:** Hidratación determinística `1,170/1,170` del tensor mecanístico único, 0 huérfanos en curación Tier-1 y escaleras de rescate, canonización `BCRP ≡ ABCG2` y cobertura *zero-shot* por raíz INN.
   - **Gate 12:** Monotonicidad epistémica (`E1 > E2 > E3`) y bloqueo de campos prohibidos en todos los esquemas nuevos (`OptionAuditProof`, `TargetMechanisticProfile`, `ConflictProblemItem`, `DataConfidenceAssessment`).
