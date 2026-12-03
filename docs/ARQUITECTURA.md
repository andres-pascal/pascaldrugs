# Arquitectura — Drugs Concomitant Pascal (v1.0.0)

Este proyecto implementa un motor farmacológico transversal **offline-first** de **3 capas + coherencia terapéutica + identificador pasivo anti-nocebo de RAM + horario imprimible precargado** en `backend/` (Python 3.12 + FastAPI + SQLite `WAL`) consumido por una interfaz web de **3 lentes** (`Para mí · Cuidador/a · Profesional`) en `frontend/` (Next.js 15 standalone + TypeScript + Tailwind CSS) mediante un proxy server-side en runtime (`/api/v1/[...path]/route.ts`). Código fuente licenciado bajo **MIT** ([LICENSE](../LICENSE)); datasets externos separados bajo sus licencias de origen (**DDInter 2.0: CC BY-NC-SA 4.0**, uso estrictamente no comercial).

## Arquitectura Offline-First («Cubo de Conocimiento Curado»)

- **Producción 100 % local (`PASCAL_ENABLE_LIVE_APIS=false` por defecto):** las consultas de usuarios se resuelven en ~30–60 ms contra SQLite (`pascal_cache.db`) sin depender de cuotas ni latencia de terceros (`OpenFDA`, `RxNorm`, `CPIC`, `CIMA`).
- **Actualización periódica quincenal/mensual (`backend/scripts/refresh_knowledge_cube.py`):** ingesta en lote con *backoff* de **DDInter 2.0** (`130 422` pares normalizados), perfiles **OpenFDA FAERS/Labels**, **AEMPS CIMA** y **CPIC/ClinPGx**, generando `cube_diff_report.md` para curación médica por excepción.
- **Cola anónima 0 % PHI (`GET /api/v1/cube/status`, `POST /api/v1/cube/suggest-term`):** contabiliza únicamente nombres farmacéuticos limpios (rechaza correos, dígitos y frases) para ampliar marcas locales en el siguiente ciclo.

## Flujo de análisis (`POST /api/v1/analyze`, `POST /api/v1/passive-adr-check`, `GET /api/v1/cima/barcode`, `GET /api/v1/catalog/context`)

1. **Normalización 1→N, Etapa Temporal, Origen de Receta, Dosis y Duplicidades Ocultas (`app/engine/normalizer.py`):**
   - Catálogo empírico ES/LATAM (**232 principios activos y suplementos, 34 FDC, 1 324 alias**), marcas homónimas por país, origen de indicación (`prescribed_md`, `pharmacy_suggested`, `self_or_other`), exclusión de fármacos `paused_md` y resolución de Código Nacional / DataMatrix vía **AEMPS CIMA**.
2. **Capa 1 — Farmacogenómica Poblacional (`app/engine/pgx_engine.py`, `cpic_fallback.py`, `countries.py`):**
   - Cubre los **17 biomarcadores oficiales de la Cartera Común SNS España / AEMPS MUH 16/2024** + contexto subregional **RIBEF-CEIBA / INMEGEN / RELIVAF / Refargen**.
   - Calibración médica `v1.0.0` (`backend/clinical_governance_v100.json`): `CAL-01` (vigilancia técnica `moderate` en consultas originadas en Europa por prevalencia `SLCO1B1`; `standard` fuera de Europa sin DDI) y `CAL-02` (compuerta fatal `HLA`/`DPYD`/`TPMT`/`NUDT15` en `priority` solo ante genotipo positivo conocido o inicio *de novo*, protegiendo fármacos crónicos no suspendibles como clopidogrel).
3. **Capa 2 — DDI/DDGI, Alergias, ACB Cuantitativo, Comparador por Familia y Coherencia (`ddi_engine.py`, `burden_and_allergies.py`, `family_comparator.py`, `regimen_coherence.py`):**
   - **67 reglas DDI curadas de alto impacto** (`Paxlovid`, nitratos+PDE5, claritromicina+ergotamina, isotretinoína+doxiciclina, ciprofloxacino+tizanidina, azatioprina+febuxostat, Triple Whammy, Litio+AINE) + **130 422 pares DDInter 2.0**, alertas de alergias/excipientes, **score ACB/sedación**, comparador por familia y guías de *tapering* SDM.
4. **Capa 3 — Farmacovigilancia Estratificada, Identificación Pasiva Anti-Nocebo de RAM y Puentes Nacionales (`pv_engine.py`, `passive_adr_matcher.py`):**
   - Perfiles OpenFDA FAERS precalculados en Cubo + AEMPS CIMA + enlaces directos a `NotificaRAM`, `SVI ISP`, `WHO-UMC e-Reporting` y `ANMAT`.
   - Módulo pasivo de texto libre **100 % en memoria (0 % persistencia/logs)**: acordeón cerrado por defecto (anti-nocebo), 23 clústeres clínicos ES/LATAM con filtrado de negaciones, separación de efectos benignos esperados vs banderas rojas y resumen anónimo.
5. **Horario Imprimible Precargado, Cierre de Ciclo sin PHI y Páginas Legales (`schedule_engine.py`, `DailyPillboxSchedule.tsx`, `PrintSheetRenderer.tsx`, `/aviso-clinico`, `/privacidad`):**
   - Precarga por medicamento de **duración en días (con fecha fin)**, **frecuencia y horarios exactos (LATAM/España)**, **indicaciones con o sin comidas**, **interacciones clave**, **recomendaciones prácticas** y cuadrícula de control (`D1–D14` o `L–D`), totalmente personalizable en el navegador antes de imprimir/PDF.
   - Fragmento URL `#case=` con **cifrado opcional AES-256-GCM por PIN**, recordatorios `.ics`, 3 hojas exactas de impresión y páginas dedicadas `/aviso-clinico` y `/privacidad`.
