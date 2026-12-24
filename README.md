# Concomitant Pascal (`drugsconcomitant.com`)

**Concomitant Pascal** es una plataforma comercial **100 % Clean-Room, 100 % No-SaMD y 0 % PHI** de **seguridad farmacológica transversal y conciliación de medicamentos**, diseñada como un mismo idioma compartido entre **Paciente, Cuidador/a, Profesional de Salud (Box / Farmacia) y Entorno Hospitalario (Sala / Guardia / UCI)**, con cobertura en **34 países** (foco profundo en Latinoamérica y España) y soporte **ES / EN / PT**.

> **Aviso regulatorio y privacidad:** Concomitant Pascal tiene fines estrictamente educativos, bibliográficos y de referencia clínica verificable (Criterio 4 FDA Non-Device CDS / exclusión MDSW). **No es un Producto Sanitario (No-SaMD)**, no diagnostica, no prescribe automáticamente y **no almacena datos personales identificables de pacientes (0 % PHI)** en servidor. Nunca suspendas ni modifiques un tratamiento sin indicación de tu médico o farmacéutico.

---

## Arquitectura y Capacidades Verificadas (`v2.41.0` · Cubo Comercial Limpio)

- **Catálogo Clean-Room Comercial (`0 %` fuentes no comerciales `NC`):** **1.171 principios activos** (`1.093` medicamentos + `78` suplementos/fitoterápicos diferenciados), **303 combinaciones a dosis fija (FDC)** con `1.663` alias FDC, **6.837 alias comerciales** en 34 países, **1.959 reglas DDI curadas de alto impacto**, **25 reglas DDI de clase**, **105 fármacos CPIC** (24 farmacogenes + los 17 biomarcadores de la Cartera Común SNS España / AEMPS MUH 16/2024), **32 guías clínicas internacionales**, **963 posologías curadas**, **29 exámenes de laboratorio** y **16 vacunas núcleo**.
- **Entorno Paciente y Cuidador/a (100 % gratuito):** Pastillero cronobiológico 24 h con guardián de quelación y separación horaria (`scheduleSpacingGuard`), alarmas y exportación de calendario, escáner local 0 % PHI de cajas/recetas/boletas (ZXing + PDF.js + Tesseract WASM), lector farmacogenómico local en Web Worker (PDF y archivos ADN crudo/VCF sin subir datos a internet), vigía pasivo anti-nocebo de síntomas, multi-botiquín local cifrable (AES-256-GCM) y Tarjeta de Urgencias con QR `#case=`.
- **Entorno Profesional (Box / APS / Farmacia):** Resumen Clínico de 30 segundos (PRM Método Dáder), Optimizador de Régimen con Grafo de Conflictos y Transparencia de Descartes (Criterio 4 FDA), Rescate de Callejones sin Salida (QuickXplain MUS + 3 Esquinas Pareto), Petitorio Local (0 % PHI), Plan Acordado con Verificación Pre-Impresión (`printSafetyAudit`), copiado HCE (`Estándar`, `SBAR SEFAC`, `RAYEN/TrakCare`, `Selene/Diraya`) y licencias criptográficas offline **Ed25519** (`Pascal Pro Clínico`).
- **Entorno Hospitalario e Institucional (Sala / Guardia / UCI):** Soporte para **hasta 40 fármacos simultáneos**, seguridad en **4 ejes clínicos simultáneos** (*Nutricional/Vía SNG-PEG-NPT, Hepático Child-Pugh, Metabólico/Electrolitos/QTc y Renal LRA/HD/CRRT/ARC*), **Rondas Longitudinales cada 8 h** (Delta `NEW/ESCALATED/PERSISTENT/RESOLVED`, checklist SADMANS de reinicio al alta y atenuación paliativa Confort/LET), y adecuación de protocolos institucionales (incluyendo PRO o basados en stock/arsenal local). Contacto institucional: **`soporte@drugsconcomitant.com`**.
- **Gobernanza automatizada:** 27 compuertas CI (`Clean-Room`, `No-SaMD`, `0 % PHI`, OpenAPI Zero-Upload Lock, frescura clínica y regresión de motores). Ver [`docs/samd_modular_boundary_v3.md`](docs/samd_modular_boundary_v3.md).

---

## Ejecución local

### 1. Backend (FastAPI + Python 3.12 + SQLite WAL)
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (Next.js 15 + TypeScript + Tailwind CSS)
```powershell
cd frontend
npm run dev
```

### 3. Pruebas automatizadas y Compuertas de Gobernanza
```powershell
backend\.venv\Scripts\python.exe backend\scripts\compile_cube_kb.py --verify
backend\.venv\Scripts\python.exe backend\scripts\guideline_cli.py validate
backend\.venv\Scripts\python.exe backend\scripts\wave_cli.py validate
backend\.venv\Scripts\pytest.exe -c backend\pyproject.toml backend\tests -v
```

---

## Fuentes Científicas Abiertas (100 % Aptas para Uso Comercial) y Licencia

- **Licencia del software:** Propietaria comercial (ver [`LICENSE`](LICENSE)).
- **CPIC Guidelines & API:** dominio público `CC0` ([cpicpgx.org](https://cpicpgx.org)) + evidencia biogeográfica pública **RIBEF-CEIBA / SEFF**.
- **FDA / OpenFDA (FAERS, Drug Labels SPL & CYP/PGx Tables)** y **RxNav / RxNorm (NLM/NIH):** dominio público EE. UU.
- **AEMPS CIMA & Base de Biomarcadores Farmacogenómicos (MUH 16/2024):** reutilización pública bajo Ley 37/2007 RISP ([cima.aemps.es](https://cima.aemps.es)).
- **EMA EPAR:** fichas técnicas públicas oficiales europeas.
- **Contacto y soporte institucional:** `soporte@drugsconcomitant.com` · `contacto@drugsconcomitant.com`.
