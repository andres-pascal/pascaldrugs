# Drugs Concomitant Pascal (`drugs_concomitant_Pascal`)

**Pascal** es una herramienta web abierta y no comercial de **vigilancia farmacológica transversal** (farmacogenómica poblacional, interacciones concomitantes con fenoconversión y farmacovigilancia estratificada) diseñada como **un mismo idioma compartido** entre **Paciente, Cuidador/a y Profesional de Salud (médico / farmacéutico)**, con foco inicial en **Latinoamérica y España** y soporte global vía grupos biogeográficos de referencia (ClinPGx / CPIC).

> **Aviso clínico:** Pascal es una herramienta informativa y educativa basada en fuentes científicas abiertas. No reemplaza la evaluación médica ni farmacéutica, no guarda datos personales en servidor y no equivale a un examen farmacogenético individual. Nunca suspendas ni modifiques un medicamento sin consultarlo con un profesional de salud.

---

## Arquitectura Transversal (v1.0.6 — Endurecimiento Clínico Post-Auditoría Multi-Rol · 281 DCI · 61 FDC · 106 DDI Curadas · 0 % PHI)

- **Auditoría Concurrente Multi-Rol y Plan Quirúrgico (`v1.0.6`):** Validado mediante **28 escenarios reales multi-rol** (pacientes, cuidadores, médicos APS/urgencias, subespecialistas y terciarios en `ES`/`CL`/`MX`/`CO`/`AR`/`PE`), cerrando los 10 bloqueos P0/P1 antes del piloto:
  - **ADR pasivo vital y 3ª persona (`passive_adr_matcher.py`):** detección `urgent_er` de agranulocitosis/neutropenia febril (sin bloquear la pausa del culpable), alarma obstétrica/preeclampsia, bradicardia numérica (`<50 lpm`), íleo por clozapina, delirium, retención urinaria en 3ª persona, broncoespasmo por timolol, esofagitis por pastilla y neurotoxicidad por tacrolimus con diarrea; sincronización estricta de severidad y negaciones en Cubo.
  - **`hold_confirm` estructurado y atomicidad FDC (`schedule_engine.py`, `friendly_guide.py`):** retención automática de toda DDI Tier 1 letal o `new_vs_chronic`, teratógenos en embarazo (fuera de *"Mantén hoy"*), contraindicaciones en ERC grave (`TFG <30`) y sedantes Beers en `≥65`; pausa y horario unificados para cajas combinadas (`Xalacom`, `Natecal D`, `Glucovance`, `Seretide`, `Pylera`, `Dioxaflex Plus`, `Frenadol`, `XL-3`); posologías/horizontes corregidos (`Metimazol`, `Repaglinida`, `Metildopa`, `Aciclovir`, `Teriparatida`, `Isotretinoína`, `Optamox Duo`, `Sucralfato`, `Ácido fólico`).
  - **Sincronización HCE/SBAR, supresión DDInter 2.0 y limpieza del Cubo (`analyzer.py`, `ddi_engine.py`, `openfda.py`, `pgx_engine.py`):** alergias críticas, síndrome de Reye, teratógenos y alertas renales inyectadas antes de generar `ehr_copy_text_es`/`SBAR`; +16 reglas DDI curadas críticas (`Capecitabina+Warfarina`, `MMF+IBP`, `Quinolonas+Sulfonilureas`, `Clopidogrel+Repaglinida`, `IECA/ARA-II+AINE`, doble descongestionante, `Cafeína CYP1A2`, `Cerazette` + inductores) + supresión de falsos positivos DDInter 2.0 y sinergia protectora `Metotrexato + Ácido fólico`; corrección `doxylamine` RxCUI `3639` y purga de 7 contaminaciones SPL/CPIC del Cubo; filtro PGx multi-gen (`NUDT15`) y soporte `CYP3A5 RM`; fatiga de alertas reducida en frontend.
- **Endurecimiento Pre-Piloto (`v1.0.5`):** Catálogo ampliado a **281 principios activos/suplementos**, **61 combinaciones a dosis fija (FDC)**, **106 DDI curadas de alto impacto** + **130.422 pares DDInter 2.0** con puente automático de sinónimos INN y **0 colisiones de alias**; ranking de búsqueda corregido (monofármaco siempre `#1` sobre combos), bloqueo estricto LASA contra auto-mapeos peligrosos, lectura segura de dosis `mcg` (`Eutirox 75`), ratios (`Augmentine 500/125`) y genéricos EFG/laboratorios (`Omeprazol Cinfa 20 mg`, `Losartán Genfar 50 mg`) sin recortar sufijos de composición (`Plus`, `Duo`, `Forte`, `Compositum`).
- **Experiencia Multi-País 0 % PHI (`v1.0.5`):** Selector de país visible en cabecera con inferencia pasiva 100 % cliente (zona horaria + idioma del navegador, sin geolocalización ni IP) y persistencia local; aislamiento estricto de desabastecimientos CIMA solo para España, portales oficiales nacionales siempre visibles en LATAM, FAERS global en el Cubo Curado, buzón piloto estructurado `POST /api/v1/pilot/feedback` (0 % texto libre), semilla automática Docker (`backend/scripts/bootstrap_cube.py`) y despliegue HTTPS listo en [`docs/DESPLIEGUE_PILOTO.md`](docs/DESPLIEGUE_PILOTO.md).
- **Validación Clínica Médica (`v1.0.0`, 2026-12-03):** 40 viñetas clínicas trazadoras (4 lotes × 10 casos) auditadas y aprobadas por médico ([`backend/clinical_governance_v100.json`](backend/clinical_governance_v100.json)), incluyendo calibración regional europea para `SLCO1B1` y compuerta `priority` en genes fatales (`HLA-B*58:01`, `TPMT/NUDT15`, `DPYD`) acotada a genotipo positivo conocido o inicio *de novo*.
- **Transparencia y Privacidad (`v1.0.0`):** Páginas dedicadas `/aviso-clinico` (no-SaMD, DISCERN, separación MIT vs DDInter `CC BY-NC-SA 4.0`) y `/privacidad` (0 % PHI en servidor, RAM efímera, AES-256-GCM), metadatos SEO/OpenGraph, `robots.txt` y buzón anónimo 0 % PHI para sugerir medicamentos faltantes (`POST /api/v1/cube/suggest-term`).

- **Cubo de Conocimiento Curado Offline-First (`v0.8.0`):** `PASCAL_ENABLE_LIVE_APIS=false` por defecto en producción para eliminar latencia externa y bloqueos por cuotas (`OpenFDA 429`, `RxNorm`, `CPIC`). Cada consulta se resuelve en **~30–60 ms** 100 % local contra SQLite (`130.422` pares **DDInter 2.0** + snapshots periódicos quincenales/mensuales de **OpenFDA FAERS**, **AEMPS CIMA** y **CPIC/ClinPGx** actualizados con `backend/scripts/refresh_knowledge_cube.py` e informe de diferencias `cube_diff_report.md`, más cola anónima 0 % PHI de términos no hallados).
- **Identificación Pasiva Anti-Nocebo de Posibles Efectos Adversos (`v0.9.0`):** Acordeón discreto y cerrado por defecto (*«¿Sientes alguna molestia nueva...?»*) sin listas sugestivas de entrada; analiza texto libre en español/LATAM **100 % en memoria (0 % persistencia/logs)** mediante 23 clústeres clínicos con filtrado de negaciones (*«no tengo dolor de pecho»*), distinción entre señales benignas esperadas (bismuto, hierro, fenazopiridina, sabor metálico por Paxlovid) y banderas rojas de urgencia (`POST /api/v1/passive-adr-check`), cruce con el Cubo FAERS y resumen anónimo para consulta o portal nacional RAM.
- **Acompañante Pascal (Fila Brasileiro negro) y Tarjeta Maestra Unificada (`friendly_guide`):** Un único punto de entrada claro en `Para mí` y `Cuidador/a` sin banners contradictorios, con **compuerta anti-falsa-tranquilidad** cuando algún medicamento no se reconoce, alerta prioritaria de **alergias**, **genotipos conocidos de alto riesgo (`HLA-B*58:01`, `CYP2C19`, `TPMT/NUDT15`, `DPYD`)** protegiendo fármacos crónicos no suspendibles, **duplicidades ocultas**, separación explícita entre **«Mantén hoy tus crónicos»** vs **«NO inicies / detén hoy (sin receta)»**, **alternativas más seguras inline**, modo **pediátrico (`0–2`, `3–5`, `6–11`, `12–17` + peso kg)** sin textos de adulto/alcohol, y modo **embarazo** con cero alcohol/tabaco.
- **Origen de indicación sin juicios (`Receta` · `Farmacia` · `Otra persona`) + Micro-chequeos privados:** Píldoras táctiles en cada medicamento, **8 consultas frecuentes del día a día en 1 clic** (gripe+HTA, fiebre infantil, lumbalgia, Semaglutida/Ozempic, cistitis+anticonceptivo, ansiedad+naturales/CBD, consulta discreta corazón+sildenafilo, gota+alcohol) y chequeos privados inline (nitratos/próstata con PDE5, pluma semanal vs Rybelsus oral).
- **Pastillero y Horario Imprimible Personalizable (`DailyPillboxSchedule` + `PrintSheetRenderer`):** Precarga automática por medicamento de **duración en días (con fecha de término)**, **frecuencia y horarios exactos (LATAM/España)**, **indicaciones con o sin comidas**, **interacciones clave** y **recomendaciones prácticas**; personalizable en el navegador (0 % PHI) con cuadrícula de control (`D1–D14` o `L–D`) y caja roja de **exclusión segura (`hold_confirm`)** para impedir que alergias, contraindicaciones (nitratos+PDE5, claritromicina+ergotamina, isotretinoína+doxiciclina, ciprofloxacino+tizanidina, azatioprina+febuxostat), genotipos conocidos en fármacos nuevos, duplicidades de IBP, aspirina pediátrica o automedicación de alto riesgo entren al horario activo, junto a carriles dedicados para tratamientos **semanales (Ozempic/Mounjaro/Alendronato)**, **dosis única (Fosfomicina/Fluconazol)** y **rescate puntual (PRN)**, además de separación automática **Levotiroxina / Hierro / Calcio**.

1. **Capa 1 — Farmacogenómica Poblacional (PGx):** Normalización por catálogo curado + `RxNorm` offline-first, guías **ClinPGx / CPIC** y **DPWG/SEFF** con los **17 biomarcadores oficiales de la Cartera Común SNS España / AEMPS MUH 16/2024** (`DPYD`, `TPMT`, `NUDT15`, `CYP2C19`, `CYP2D6`, `CYP2C9`, `VKORC1`, `SLCO1B1`, `ABCG2`, `CYP3A5`, `HLA-B*58:01`, `HLA-B*15:02`, `HLA-A*31:01`, `HLA-B*57:01`, `UGT1A1`, `CYP2B6`, `G6PD`, `MT-RNR1`), contexto subregional **RIBEF-CEIBA / INMEGEN / RELIVAF** para LATAM, frecuencias naturales en matriz de 10 personas y guía de seguimiento sin test genético.
2. **Capa 2 — Concomitantes, Fenoconversión Capa 1×2, Alergias, ACB y Comparador por Familia (DDI / DDGI):** **280 principios activos y suplementos, 60 combinaciones fijas (FDC) y 90 reglas DDI curadas de alto impacto + 130.422 pares DDInter 2.0** de España y LATAM (incluyendo `Paxlovid`, `Combodart`, `Combogesic`, `Skudexa`, `Dolo-Neurobion`, `Glucovance`, `Vytorin`, `Symbicort`, `Seretide`, `Tapsin`/`Frenadol`/`Couldina`/`Nastizol`, nitratos+PDE5, clopidogrel+repaglinida, fluvoxamina+tizanidina/clozapina, ciprofloxacino+tizanidina, isotretinoína+doxiciclina, febuxostat+azatioprina, anticolinérgicos urológicos), detección de duplicidades ocultas y de clase, alergias medicamentosas siempre visibles, **score cuantitativo ACB/sedación**, **comparador orientativo de alternativas seguras dentro de la misma familia**, y **Mapa de Coherencia Terapéutica** (sinergias, cascadas, START, SADMANS y *tapering* Bruyère/Deprescribing.org).
3. **Capa 3 — Farmacovigilancia Estratificada, AEMPS CIMA y Puentes RAM Nacionales:** Perfiles **OpenFDA FAERS** precalculados en Cubo Curado con comparador ROR 2×2 disjunto, aviso de conducción offline/CIMA, perfiles **AEMPS CIMA** (prospectos, conducción y suministro + escáner DataMatrix/CN para España), puente 1-clic a portales oficiales de notificación de RAM (`NotificaRAM`, `SVI ISP`, `e-Reporting WHO-UMC`, `ANMAT`), brújula de síntomas + identificador pasivo en texto libre y hoja de horarios de 1 página.

### 3 Lentes sobre un Mismo Caso Compartido (sin registro ni PHI en servidor)
- **Para mí (Paciente):** Portada móvil limpia sin tecnicismos, escáner de cajas CIMA, etapa temporal, modo rápido *"¿Puedo sumar 1 remedio puntual hoy?"*, alertas de alergia, mapa *"Así trabajan tus medicamentos"*, comparador orientativo de opciones y temas de control.
- **Cuidador/a:** Multi-botiquín familiar local (`localStorage`), pastillero 24h (`LATAM 19:30` vs `España 21:30`), medidor ACB/sedación, bitácora local conectada a impresión y HCE, fechas exactas de reanudación con descarga `.ics` y relevo por WhatsApp con **cifrado opcional AES-256-GCM por PIN**.
- **Profesional (Médico / Farmacéutico):** **Resumen Clínico de 30 segundos** en **PRM Método Dáder (Necesidad · Efectividad · Seguridad)**, controles separados (*Seguridad* vs *Meta de eficacia*), citas clicables por hallazgo, copiado HCE y nota SBAR SEFAC/Dáder, **Plan Acordado** con QR sin PHI y **3 plantillas exactas de impresión de 1 página**.

### Variables de entorno, Cubo Curado Offline-First y Validación Clínica
- Copia `backend/.env.example` a `backend/.env`. En producción `PASCAL_ENABLE_LIVE_APIS=false` viene activo por defecto para operar 100 % contra el **Cubo Curado** local sin depender de cuotas externas.
- Para ejecutar una actualización periódica (quincenal/mensual) de **DDInter 2.0** (`CC BY-NC-SA 4.0`, uso estrictamente no comercial), **OpenFDA**, **AEMPS CIMA** y **CPIC** con informe de diferencias (`backend/cube_diff_report.md`), ejecuta `backend\.venv\Scripts\python.exe backend\scripts\refresh_knowledge_cube.py`.
- Para generar el Cuaderno de Validación Clínica Médica de 40 viñetas trazadoras (`backend/clinical_review_pack_v095.md`), ejecuta `backend\.venv\Scripts\python.exe backend\scripts\generate_clinical_review_pack.py`.

---

## Ejecución local

### 1. Backend (FastAPI + Python 3.12 + SQLite)
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```
Documentación interactiva OpenAPI: `http://localhost:8000/docs`

### 2. Frontend (Next.js 15 + TypeScript + Tailwind CSS)
```powershell
cd frontend
npm run dev
```
Aplicación web: `http://localhost:3000`

### 3. Pruebas automatizadas del motor clínico
```powershell
backend\.venv\Scripts\pytest.exe -c backend\pyproject.toml backend\tests -v
```

---

## Fuentes abiertas y licencias
- **RxNav / RxNorm** (NLM/NIH — dominio público)
- **CPIC API & Guidelines** (`CC BY 4.0` / `CC0`)
- **ClinPGx / PharmGKB / DPWG** (grupos biogeográficos y guías estándar)
- **OpenFDA FAERS & Drug Labels** (FDA — dominio público / CC0)
- **FDA Table of Substrates, Inhibitors and Inducers** (dominio público)
- **DDInter 2.0** (`CC BY-NC-SA 4.0` — uso abierto no comercial)
