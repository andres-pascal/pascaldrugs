"use client";

import { ChangeEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Flashlight,
  Image as ImageIcon,
  Loader2,
  Plus,
  ScanBarcode,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { matchMedicationBoxText, resolveCimaBarcode } from "@/lib/api";
import { CATALOG_METRICS } from "@/lib/brand";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type { BoxTextMatchItem, CimaBarcodeResult } from "@/lib/types";

interface BoxBarcodeScannerProps {
  countryIso2?: string;
  onResolvedIngredients: (ingredients: string[], doseText?: string | null) => void;
  onBulkResolvedItems?: (items: Array<{ name: string; dose: string }>) => void;
  onImportPascalCaseUrl?: (rawCaseUrl: string) => void;
  onClose: () => void;
}

interface DetectedBarcode {
  rawValue: string;
}

interface UnifiedBarcodeDetector {
  detect: (source: ImageBitmapSource) => Promise<DetectedBarcode[]>;
}

interface BarcodeDetectorConstructor {
  new (options?: { formats?: string[] }): UnifiedBarcodeDetector;
  getSupportedFormats?: () => Promise<string[]>;
}

declare global {
  interface Window {
    BarcodeDetector?: BarcodeDetectorConstructor;
  }
}

const WANTED_FORMATS = ["data_matrix", "ean_13", "ean_8", "upc_a", "code_128", "qr_code"] as const;

let cachedWasmDetectorPromise: Promise<UnifiedBarcodeDetector> | null = null;

async function getUniversalBarcodeDetector(): Promise<{
  detector: UnifiedBarcodeDetector;
  engine: "native" | "wasm";
}> {
  // 1. Prefer native browser BarcodeDetector when available and capable of DataMatrix/EAN-13
  const NativeCtor = typeof window !== "undefined" ? window.BarcodeDetector : undefined;
  if (NativeCtor) {
    try {
      let formats: string[] = [...WANTED_FORMATS];
      if (typeof NativeCtor.getSupportedFormats === "function") {
        const supported = await NativeCtor.getSupportedFormats();
        const intersect = WANTED_FORMATS.filter((f) => supported.includes(f));
        if (intersect.includes("ean_13") || intersect.includes("data_matrix")) {
          formats = intersect;
          return { detector: new NativeCtor({ formats }), engine: "native" };
        }
      } else {
        return { detector: new NativeCtor({ formats }), engine: "native" };
      }
    } catch {
      // Fall through cleanly to self-hosted ZXing WASM engine
    }
  }

  // 2. Universal self-hosted ZXing-WASM fallback (works on iPhone/iPad Safari, Firefox & Desktop!)
  if (!cachedWasmDetectorPromise) {
    cachedWasmDetectorPromise = (async () => {
      const mod = await import("barcode-detector/ponyfill");
      mod.prepareZXingModule({
        overrides: {
          locateFile: (path: string) => (path.endsWith(".wasm") ? "/wasm/zxing_reader.wasm" : path),
        },
      });
      return new mod.BarcodeDetector({
        formats: ["data_matrix", "ean_13", "ean_8", "upc_a", "code_128", "qr_code"],
      }) as unknown as UnifiedBarcodeDetector;
    })();
  }
  const wasmDetector = await cachedWasmDetectorPromise;
  return { detector: wasmDetector, engine: "wasm" };
}

/** Preprocess a photo file on an offscreen canvas (max 1280px, contrast-boosted grayscale for OCR or clean RGB for barcodes). */
async function fileToCanvas(file: File, enhanceForOcr: boolean): Promise<HTMLCanvasElement> {
  const objectUrl = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new window.Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error("image_decode_failed"));
      el.src = objectUrl;
    });
    const maxDim = 1280;
    const scale = Math.min(1, maxDim / Math.max(img.naturalWidth || 1, img.naturalHeight || 1));
    const width = Math.max(1, Math.round((img.naturalWidth || 1) * scale));
    const height = Math.max(1, Math.round((img.naturalHeight || 1) * scale));
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d", { willReadFrequently: enhanceForOcr });
    if (!ctx) return canvas;
    ctx.drawImage(img, 0, 0, width, height);

    if (enhanceForOcr) {
      const imgData = ctx.getImageData(0, 0, width, height);
      const d = imgData.data;
      const contrast = 1.28;
      const intercept = 128 * (1 - contrast);
      for (let i = 0; i < d.length; i += 4) {
        const gray = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
        const boosted = Math.max(0, Math.min(255, gray * contrast + intercept));
        d[i] = boosted;
        d[i + 1] = boosted;
        d[i + 2] = boosted;
      }
      ctx.putImageData(imgData, 0, 0);
    }
    return canvas;
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

const SCANNER_COPY = {
  es: {
    title: "Escáner universal de cajas (iPhone, Android y PC)",
    privacyBadge: "100 % en tu teléfono · 0 fotos en servidores",
    tabPhoto: "Foto caja / receta (34 países)",
    tabBarcode: "Código / DataMatrix / QR",
    photoIntro:
      "Toma o elige una foto nítida de una caja (ej. Eutirox 50 mcg, Puran T4, Losartán, Dorflex) o de una receta con varios remedios. Leemos el texto 100 % en tu dispositivo y extraemos cada medicamento con su dosis.",
    takePhotoBtn: "Tomar / elegir foto de caja o receta",
    ocrReading: "Leyendo texto en tu dispositivo…",
    ocrMatching: `Buscando coincidencias línea por línea en ${CATALOG_METRICS.inns} activos y ${CATALOG_METRICS.combos} combos…`,
    ocrMatchesTitle: "Coincidencias detectadas (revisa y confirma):",
    addBtn: "Agregar",
    addedBtn: "Agregado",
    addAllBtn: "Agregar todos los confirmados",
    doseBadge: "Dosis:",
    ocrError: "No se pudo leer la foto en este dispositivo. Intenta con buena luz o escribe el nombre en el buscador.",
    barcodeIntroSpain:
      "Escanea en vivo (también en iPhone/Safari vía WASM local) un DataMatrix/EAN-13 de España o un QR Pascal (#case=) de otro teléfono para abrir el caso en 2 segundos.",
    barcodeIntroGlobal:
      "Escáner óptico universal (compatible iPhone/Safari vía WASM local). Lee QR Pascal (#case=) de pacientes/médicos en 2 s y códigos CIMA (España). Para cajas o recetas de los 34 países, usa «Foto caja / receta».",
    openCamera: "Abrir cámara en vivo",
    stopCamera: "Detener cámara",
    photoBarcodeBtn: "Foto del código",
    torchOn: "Apagar luz",
    torchOff: "Linterna",
    manualPlaceholder: "Código Nacional (6 dígitos) o EAN-13 847000...",
    lookupBtn: "Buscar código",
    engineWasm: "Motor óptico WASM activo (compatible iPhone/Safari y Firefox)",
    engineNative: "Motor óptico nativo activo",
    aimHint: "Enfoca el DataMatrix o código de barras dentro del recuadro…",
    noBarcodeInPhoto: "No se detectó un código de barras/DataMatrix nítido en la foto. Acércalo más o usa «Foto del nombre».",
    cameraPermErr: "No se pudo abrir la cámara en vivo (verifica permisos). Puedes usar «Foto del código» o ingresar los dígitos abajo.",
    closeAria: "Cerrar escáner de cajas",
  },
  en: {
    title: "Universal Medication Box Scanner (iPhone, Android & Desktop)",
    privacyBadge: "100% on-device · Zero photos uploaded",
    tabPhoto: "Box / Rx photo (34 countries)",
    tabBarcode: "Barcode / DataMatrix / QR",
    photoIntro:
      "Snap or choose a clear photo of a medication box (e.g. Synthroid, Lipitor, Tylenol, Eliquis) or a multi-drug prescription list. Text is read 100% on your device line-by-line.",
    takePhotoBtn: "Snap / choose box or Rx photo",
    ocrReading: "Reading label text locally on your device…",
    ocrMatching: `Matching line-by-line against ${CATALOG_METRICS.inns} INNs & ${CATALOG_METRICS.combos} combos…`,
    ocrMatchesTitle: "Detected matches (review & confirm):",
    addBtn: "Add",
    addedBtn: "Added",
    addAllBtn: "Add all confirmed",
    doseBadge: "Strength:",
    ocrError: "Could not read that photo on this device. Try brighter lighting or type the name in the search box.",
    barcodeIntroSpain:
      "Scan DataMatrix/barcodes live (works on iPhone/Safari via self-hosted WASM) or scan a Pascal #case= QR code to open a regimen in 2 seconds.",
    barcodeIntroGlobal:
      "Universal optical scanner (iPhone/Safari ready via self-hosted WASM). Scans Pascal #case= QR handoff codes in 2 s and Spain CIMA barcodes. For boxes or Rx photos across 34 countries, use 'Box / Rx photo'.",
    openCamera: "Open live camera",
    stopCamera: "Stop camera",
    photoBarcodeBtn: "Photo of barcode",
    torchOn: "Torch off",
    torchOff: "Torch",
    manualPlaceholder: "National Code (6 digits) or EAN-13 847000...",
    lookupBtn: "Look up code",
    engineWasm: "Self-hosted WASM optical engine active (iPhone/Safari & Firefox ready)",
    engineNative: "Native optical engine active",
    aimHint: "Center the DataMatrix or barcode inside the frame…",
    noBarcodeInPhoto: "No crisp barcode or DataMatrix was detected in that photo. Move closer or try 'Box label photo'.",
    cameraPermErr: "Could not open live camera (check permissions). You can use 'Photo of barcode' or type the digits below.",
    closeAria: "Close box scanner",
  },
  pt: {
    title: "Leitor Universal de Caixas (iPhone, Android e PC)",
    privacyBadge: "100% no seu aparelho · 0 fotos enviadas",
    tabPhoto: "Foto caixa / receita (34 países)",
    tabBarcode: "Código / DataMatrix / QR",
    photoIntro:
      "Tire ou escolha uma foto nítida da caixa (ex. Puran T4, Glifage, Aradois, Dorflex) ou de uma receita com vários remédios. O texto é lido 100% no seu aparelho linha por linha.",
    takePhotoBtn: "Tirar / escolher foto de caixa ou receita",
    ocrReading: "Lendo texto no seu dispositivo…",
    ocrMatching: `Cruzando linha por linha com ${CATALOG_METRICS.inns} ativos e ${CATALOG_METRICS.combos} combinações…`,
    ocrMatchesTitle: "Correspondências encontradas (revise e confirme):",
    addBtn: "Adicionar",
    addedBtn: "Adicionado",
    addAllBtn: "Adicionar todos os confirmados",
    doseBadge: "Dose:",
    ocrError: "Não foi possível ler a foto neste aparelho. Tente com boa iluminação ou digite o nome no buscador.",
    barcodeIntroSpain:
      "Escaneie ao vivo (também no iPhone/Safari via WASM local) o DataMatrix/código de barras ou um QR Pascal (#case=) para abrir o caso em 2 segundos.",
    barcodeIntroGlobal:
      "Leitor óptico universal (iPhone/Safari via WASM local). Lê QR Pascal (#case=) de pacientes/médicos em 2 s e códigos CIMA (Espanha). Para caixas ou receitas dos 34 países, use «Foto caixa / receita».",
    openCamera: "Abrir câmera ao vivo",
    stopCamera: "Parar câmera",
    photoBarcodeBtn: "Foto do código",
    torchOn: "Desligar luz",
    torchOff: "Lanterna",
    manualPlaceholder: "Código Nacional (6 dígitos) ou EAN-13 847000...",
    lookupBtn: "Buscar código",
    engineWasm: "Motor óptico WASM ativo (compatível com iPhone/Safari e Firefox)",
    engineNative: "Motor óptico nativo ativo",
    aimHint: "Centralize o DataMatrix ou código de barras no quadro…",
    noBarcodeInPhoto: "Nenhum código nítido encontrado na foto. Aproxime mais ou use «Foto do nome».",
    cameraPermErr: "Não foi possível abrir a câmera ao vivo (verifique permissões). Use «Foto do código» ou digite abaixo.",
    closeAria: "Fechar leitor de caixas",
  },
} as const;

export function BoxBarcodeScanner({
  countryIso2 = "CL",
  onResolvedIngredients,
  onBulkResolvedItems,
  onImportPascalCaseUrl,
  onClose,
}: BoxBarcodeScannerProps) {
  const { locale } = useLocale();
  const copy = SCANNER_COPY[locale] || SCANNER_COPY.es;
  const isSpain = countryIso2.toUpperCase() === "ES";

  // Default to Box Label Photo OCR for LATAM/BR/US/Global, and Barcode/DataMatrix for Spain
  const [scanTab, setScanTab] = useState<"photo_ocr" | "barcode">(isSpain ? "barcode" : "photo_ocr");

  // Barcode state
  const [manualCode, setManualCode] = useState("");
  const [loading, setLoading] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [opticalEngine, setOpticalEngine] = useState<"native" | "wasm" | null>(null);
  const [torchSupported, setTorchSupported] = useState(false);
  const [torchOn, setTorchOn] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<CimaBarcodeResult | null>(null);

  // On-device Photo OCR state (0% PHI: image never leaves browser!)
  const [ocrStatus, setOcrStatus] = useState<"idle" | "reading" | "matching">("idle");
  const [ocrProgress, setOcrProgress] = useState<number>(0);
  const [ocrError, setOcrError] = useState<string | null>(null);
  const [ocrMatches, setOcrMatches] = useState<BoxTextMatchItem[]>([]);
  const [ocrNote, setOcrNote] = useState<string | null>(null);
  const [addedKeys, setAddedKeys] = useState<Record<string, boolean>>({});

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const scanTimerRef = useRef<number | null>(null);
  const frameCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const ocrInputRef = useRef<HTMLInputElement | null>(null);
  const barcodePhotoInputRef = useRef<HTMLInputElement | null>(null);

  const stopCamera = useCallback(() => {
    if (scanTimerRef.current !== null) {
      window.clearTimeout(scanTimerRef.current);
      scanTimerRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setTorchSupported(false);
    setTorchOn(false);
    setCameraActive(false);
  }, []);

  useEffect(() => {
    return () => stopCamera();
  }, [stopCamera]);

  const handleLookup = useCallback(
    async (raw: string) => {
      const clean = raw.trim();
      if (!clean) return;
      // 2-second Bidirectional QR Handoff: intercept Concomitant Pascal `#case=` QR codes before CIMA lookup!
      if (onImportPascalCaseUrl && /#case=[A-Za-z0-9._~%-]+/i.test(clean)) {
        stopCamera();
        onImportPascalCaseUrl(clean);
        onClose();
        return;
      }
      setLoading(true);
      setScanResult(null);
      try {
        const res = await resolveCimaBarcode(clean);
        setScanResult(res);
        if (res.found && res.active_ingredients_es && res.active_ingredients_es.length > 0) {
          onResolvedIngredients(res.active_ingredients_es, res.dose_text);
        }
      } catch {
        setScanResult({
          found: false,
          cn: null,
          detail_es:
            "No se pudo consultar el registro CIMA AEMPS en este momento. Puedes usar «Foto caja / receta» o escribir el medicamento en el buscador.",
        });
      } finally {
        setLoading(false);
      }
    },
    [onClose, onImportPascalCaseUrl, onResolvedIngredients, stopCamera],
  );

  // Attach MediaStream to <video> and run universal native-or-WASM detector on offscreen canvas frames (works on iOS Safari!)
  useEffect(() => {
    if (!cameraActive || !streamRef.current) return;
    let cancelled = false;

    const attachAndScan = async () => {
      const videoEl = videoRef.current;
      const stream = streamRef.current;
      if (!videoEl || !stream) return;

      try {
        videoEl.srcObject = stream;
        await videoEl.play();
      } catch {
        if (!cancelled) {
          stopCamera();
          setCameraError(copy.cameraPermErr);
        }
        return;
      }

      let detector: UnifiedBarcodeDetector;
      try {
        const resolved = await getUniversalBarcodeDetector();
        if (cancelled) return;
        detector = resolved.detector;
        setOpticalEngine(resolved.engine);
      } catch {
        if (!cancelled) {
          stopCamera();
          setCameraError(copy.cameraPermErr);
        }
        return;
      }

      if (!frameCanvasRef.current) {
        frameCanvasRef.current = document.createElement("canvas");
      }

      const scanTick = async () => {
        if (cancelled || !videoRef.current || !streamRef.current) return;
        const vid = videoRef.current;
        if (vid.readyState >= 2 && vid.videoWidth > 0 && vid.videoHeight > 0) {
          try {
            // Drawing to canvas ensures 100% WebKit/iOS Safari + Firefox compatibility for WASM decoding
            const canvas = frameCanvasRef.current!;
            const maxW = 960;
            const ratio = Math.min(1, maxW / vid.videoWidth);
            canvas.width = Math.round(vid.videoWidth * ratio);
            canvas.height = Math.round(vid.videoHeight * ratio);
            const ctx = canvas.getContext("2d");
            if (ctx) {
              ctx.drawImage(vid, 0, 0, canvas.width, canvas.height);
              const hits = await detector.detect(canvas);
              if (hits.length > 0 && hits[0].rawValue) {
                const foundVal = hits[0].rawValue;
                stopCamera();
                setManualCode(foundVal);
                await handleLookup(foundVal);
                return;
              }
            }
          } catch {
            // Continue next frame
          }
        }
        scanTimerRef.current = window.setTimeout(() => void scanTick(), 240);
      };

      scanTimerRef.current = window.setTimeout(() => void scanTick(), 260);
    };

    void attachAndScan();
    return () => {
      cancelled = true;
      if (scanTimerRef.current !== null) {
        window.clearTimeout(scanTimerRef.current);
        scanTimerRef.current = null;
      }
    };
  }, [cameraActive, copy.cameraPermErr, handleLookup, stopCamera]);

  const startCamera = async () => {
    setCameraError(null);
    setScanResult(null);
    if (typeof window === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setCameraError(copy.cameraPermErr);
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: "environment" },
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
        audio: false,
      });
      streamRef.current = stream;
      const track = stream.getVideoTracks()[0];
      if (track && typeof track.getCapabilities === "function") {
        const caps = track.getCapabilities() as MediaTrackCapabilities & { torch?: boolean };
        setTorchSupported(Boolean(caps.torch));
      }
      setCameraActive(true);
    } catch {
      stopCamera();
      setCameraError(copy.cameraPermErr);
    }
  };

  const handleBarcodePhotoChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    stopCamera();
    setCameraError(null);
    setScanResult(null);
    setLoading(true);
    try {
      const canvas = await fileToCanvas(file, false);
      const { detector, engine } = await getUniversalBarcodeDetector();
      setOpticalEngine(engine);
      const hits = await detector.detect(canvas);
      if (hits.length > 0 && hits[0].rawValue) {
        const val = hits[0].rawValue;
        setManualCode(val);
        await handleLookup(val);
      } else {
        setCameraError(copy.noBarcodeInPhoto);
      }
    } catch {
      setCameraError(copy.noBarcodeInPhoto);
    } finally {
      setLoading(false);
    }
  };

  const handleBoxPhotoOcrChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    stopCamera();
    setOcrError(null);
    setOcrMatches([]);
    setOcrNote(null);
    setOcrStatus("reading");
    setOcrProgress(8);

    try {
      const canvas = await fileToCanvas(file, true);
      const { createWorker } = await import("tesseract.js");
      const tessLang = locale === "pt" ? "por" : locale === "en" ? "eng" : "spa";
      const worker = await createWorker(tessLang, 1, {
        workerPath: "/tesseract/worker.min.js",
        corePath: "/tesseract/tesseract-core-lstm.wasm.js",
        langPath: "/tesseract/lang",
        workerBlobURL: false,
        logger: (m) => {
          if (typeof m?.progress === "number") {
            setOcrProgress(Math.max(10, Math.min(95, Math.round(m.progress * 100))));
          }
        },
      });
      let extractedText = "";
      try {
        const result = await worker.recognize(canvas);
        extractedText = (result?.data?.text || "").trim();
      } finally {
        await worker.terminate();
      }

      if (extractedText.length < 2) {
        setOcrError(copy.ocrError);
        setOcrStatus("idle");
        return;
      }

      setOcrStatus("matching");
      setOcrProgress(98);
      const matched = await matchMedicationBoxText(extractedText, countryIso2, locale);
      setOcrMatches(matched.matches);
      setOcrNote(matched.note_es);
    } catch {
      setOcrError(copy.ocrError);
    } finally {
      setOcrStatus("idle");
      setOcrProgress(0);
    }
  };

  const handleConfirmOcrItem = (item: BoxTextMatchItem) => {
    const labelToAdd = item.is_combo ? item.display_name : item.ingredients_display[0] || item.display_name;
    onResolvedIngredients([labelToAdd], item.detected_dose_text || null);
    setAddedKeys((prev) => ({ ...prev, [item.inn_en]: true }));
  };

  const handleConfirmAllOcrItems = () => {
    const pending = ocrMatches.filter((m) => !addedKeys[m.inn_en]);
    if (pending.length === 0) return;
    if (onBulkResolvedItems) {
      onBulkResolvedItems(
        pending.map((m) => ({
          name: m.is_combo ? m.display_name : m.ingredients_display[0] || m.display_name,
          dose: m.detected_dose_text || "",
        })),
      );
    } else {
      for (const m of pending) {
        const labelToAdd = m.is_combo ? m.display_name : m.ingredients_display[0] || m.display_name;
        onResolvedIngredients([labelToAdd], m.detected_dose_text || null);
      }
    }
    const nextAdded: Record<string, boolean> = { ...addedKeys };
    for (const m of pending) nextAdded[m.inn_en] = true;
    setAddedKeys(nextAdded);
  };

  const toggleTorch = async () => {
    const track = streamRef.current?.getVideoTracks()[0];
    if (!track || !torchSupported) return;
    const next = !torchOn;
    try {
      await track.applyConstraints({
        advanced: [{ torch: next } as MediaTrackConstraintSet],
      });
      setTorchOn(next);
    } catch {
      setTorchSupported(false);
    }
  };

  return (
    <div className="rounded-xl border-2 border-teal-300 bg-teal-50/75 p-3.5 text-xs shadow-xs">
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-1.5 font-bold text-teal-950">
            <ScanBarcode className="h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
            <span>{copy.title}</span>
          </div>
          <div className="inline-flex items-center gap-1 rounded-full bg-white/90 px-2 py-0.5 text-[10px] font-bold text-teal-900 ring-1 ring-teal-200">
            <ShieldCheck className="h-3 w-3 text-teal-700" aria-hidden="true" />
            {copy.privacyBadge}
          </div>
        </div>
        <button
          type="button"
          onClick={() => {
            stopCamera();
            onClose();
          }}
          aria-label={copy.closeAria}
          className="inline-flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-slate-600 hover:bg-white hover:text-slate-900"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      {/* Mode Switcher: Box Photo OCR (34 countries) vs Optical Barcode/DataMatrix (WASM iOS + Native) */}
      <div className="mt-2.5 grid grid-cols-2 gap-1 rounded-xl border border-teal-200 bg-white/80 p-1" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={scanTab === "photo_ocr"}
          onClick={() => {
            stopCamera();
            setScanTab("photo_ocr");
          }}
          className={`inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-lg px-2 py-1.5 text-center text-[11px] font-bold leading-tight transition ${
            scanTab === "photo_ocr"
              ? "bg-teal-800 text-white shadow-xs"
              : "text-slate-700 hover:bg-teal-50"
          }`}
        >
          <Sparkles className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>{copy.tabPhoto}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={scanTab === "barcode"}
          onClick={() => setScanTab("barcode")}
          className={`inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-lg px-2 py-1.5 text-center text-[11px] font-bold leading-tight transition ${
            scanTab === "barcode"
              ? "bg-teal-800 text-white shadow-xs"
              : "text-slate-700 hover:bg-teal-50"
          }`}
        >
          <ScanBarcode className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>{copy.tabBarcode}</span>
        </button>
      </div>

      {/* ==================== TAB 1: UNIVERSAL ON-DEVICE BOX LABEL PHOTO OCR (34 COUNTRIES) ==================== */}
      {scanTab === "photo_ocr" && (
        <div className="mt-2.5 space-y-2.5">
          <p className="text-xs leading-relaxed text-slate-700">{copy.photoIntro}</p>

          <input
            ref={ocrInputRef}
            type="file"
            accept="image/*"
            capture="environment"
            onChange={(e) => void handleBoxPhotoOcrChange(e)}
            className="hidden"
            aria-label={copy.takePhotoBtn}
          />

          <button
            type="button"
            disabled={ocrStatus !== "idle"}
            onClick={() => ocrInputRef.current?.click()}
            className="inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-xs font-bold text-white shadow-xs transition hover:bg-teal-900 disabled:opacity-60 sm:w-auto"
          >
            {ocrStatus !== "idle" ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            ) : (
              <Camera className="h-4 w-4" aria-hidden="true" />
            )}
            {ocrStatus === "reading"
              ? `${copy.ocrReading} (${ocrProgress}%)`
              : ocrStatus === "matching"
                ? copy.ocrMatching
                : copy.takePhotoBtn}
          </button>

          {ocrStatus !== "idle" && (
            <div className="h-2 w-full overflow-hidden rounded-full bg-teal-100">
              <div
                className="h-full rounded-full bg-teal-700 transition-all duration-200"
                style={{ width: `${Math.max(10, ocrProgress)}%` }}
              />
            </div>
          )}

          {ocrError && (
            <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-950 ring-1 ring-amber-200">
              {ocrError}
            </p>
          )}

          {ocrMatches.length > 0 && (
            <div className="space-y-2 rounded-xl border border-emerald-200 bg-white p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-xs font-extrabold text-emerald-950">{copy.ocrMatchesTitle}</div>
                {ocrMatches.length >= 2 && ocrMatches.some((m) => !addedKeys[m.inn_en]) && (
                  <button
                    type="button"
                    onClick={handleConfirmAllOcrItems}
                    className="inline-flex min-h-[34px] items-center gap-1 rounded-lg bg-emerald-800 px-3 py-1 text-[11px] font-bold text-white shadow-xs transition hover:bg-emerald-900"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    {copy.addAllBtn} ({ocrMatches.filter((m) => !addedKeys[m.inn_en]).length})
                  </button>
                )}
              </div>
              <div className="space-y-1.5">
                {ocrMatches.map((m) => {
                  const isAdded = Boolean(addedKeys[m.inn_en]);
                  return (
                    <div
                      key={`ocr-${m.inn_en}`}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2"
                    >
                      <div className="min-w-0">
                        <div className="font-bold text-slate-900">{m.display_name}</div>
                        <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-600">
                          <span>{m.therapeutic_class}</span>
                          {m.detected_dose_text && (
                            <span className="rounded-full bg-teal-100 px-2 py-0.5 font-bold text-teal-950">
                              {copy.doseBadge} {m.detected_dose_text}
                            </span>
                          )}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleConfirmOcrItem(m)}
                        className={`inline-flex min-h-[36px] shrink-0 items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                          isAdded
                            ? "bg-emerald-100 text-emerald-900 ring-1 ring-emerald-300"
                            : "bg-teal-800 text-white hover:bg-teal-900"
                        }`}
                      >
                        {isAdded ? (
                          <>
                            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                            {copy.addedBtn}
                          </>
                        ) : (
                          <>
                            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                            {copy.addBtn}
                          </>
                        )}
                      </button>
                    </div>
                  );
                })}
              </div>
              {ocrNote && <p className="text-[11px] text-slate-500">{ocrNote}</p>}
            </div>
          )}

          {ocrMatches.length === 0 && ocrNote && !ocrError && (
            <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-950 ring-1 ring-amber-200">
              {ocrNote}
            </p>
          )}
        </div>
      )}

      {/* ==================== TAB 2: UNIVERSAL BARCODE / DATAMATRIX (NATIVE + SELF-HOSTED WASM FOR iOS SAFARI) ==================== */}
      {scanTab === "barcode" && (
        <div className="mt-2.5 space-y-2.5">
          <p className="text-xs leading-relaxed text-slate-700">
            {isSpain ? copy.barcodeIntroSpain : copy.barcodeIntroGlobal}
          </p>

          <input
            ref={barcodePhotoInputRef}
            type="file"
            accept="image/*"
            capture="environment"
            onChange={(e) => void handleBarcodePhotoChange(e)}
            className="hidden"
            aria-label={copy.photoBarcodeBtn}
          />

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => (cameraActive ? stopCamera() : void startCamera())}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-semibold text-white hover:bg-teal-900"
            >
              <Camera className="h-4 w-4" aria-hidden="true" />
              {cameraActive ? copy.stopCamera : copy.openCamera}
            </button>

            <button
              type="button"
              disabled={loading}
              onClick={() => barcodePhotoInputRef.current?.click()}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-teal-300 bg-white px-3 py-2 text-xs font-semibold text-teal-950 hover:bg-teal-50 disabled:opacity-50"
            >
              <ImageIcon className="h-4 w-4 text-teal-700" aria-hidden="true" />
              {copy.photoBarcodeBtn}
            </button>

            {cameraActive && torchSupported && (
              <button
                type="button"
                onClick={() => void toggleTorch()}
                className={`inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold ${
                  torchOn
                    ? "border-amber-500 bg-amber-100 text-amber-950"
                    : "border-teal-300 bg-white text-teal-950"
                }`}
              >
                <Flashlight className="h-4 w-4" aria-hidden="true" />
                {torchOn ? copy.torchOn : copy.torchOff}
              </button>
            )}
          </div>

          <div className="flex flex-wrap gap-2">
            <input
              type="text"
              inputMode="numeric"
              maxLength={64}
              value={manualCode}
              onChange={(e) => setManualCode(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && void handleLookup(manualCode)}
              placeholder={copy.manualPlaceholder}
              className="min-h-[44px] min-w-44 flex-1 rounded-xl border border-teal-300 bg-white px-3 py-2 text-base text-slate-900 sm:text-xs"
            />

            <button
              type="button"
              disabled={loading || manualCode.trim().length < 6}
              onClick={() => void handleLookup(manualCode)}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-40"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : null}
              {copy.lookupBtn}
            </button>
          </div>

          {opticalEngine && (
            <div className="inline-flex items-center gap-1.5 rounded-full bg-white/90 px-2.5 py-0.5 text-[11px] font-semibold text-teal-900 ring-1 ring-teal-200">
              <CheckCircle2 className="h-3 w-3 text-emerald-700" aria-hidden="true" />
              {opticalEngine === "wasm" ? copy.engineWasm : copy.engineNative}
            </div>
          )}

          {cameraActive && (
            <div className="relative overflow-hidden rounded-xl border border-teal-400 bg-black">
              <video ref={videoRef} className="max-h-56 w-full object-cover" muted playsInline autoPlay />
              <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
                <div className="h-24 w-48 rounded-xl border-2 border-teal-300/90 shadow-[0_0_0_999px_rgba(0,0,0,0.3)]" />
              </div>
              <div className="bg-slate-950/80 px-3 py-1.5 text-center text-[11px] font-medium text-teal-100">
                {copy.aimHint}
              </div>
            </div>
          )}

          {cameraError && (
            <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-950 ring-1 ring-amber-200">
              {cameraError}
            </p>
          )}

          {scanResult && (
            <div
              className={`rounded-lg p-3 text-xs ${
                scanResult.found
                  ? "bg-emerald-50 text-emerald-950 ring-1 ring-emerald-300"
                  : "bg-amber-50 text-amber-950 ring-1 ring-amber-300"
              }`}
            >
              {scanResult.found ? (
                <div className="space-y-1">
                  <div className="flex items-center gap-1.5 font-bold">
                    <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                    CIMA (CN {scanResult.cn}): {scanResult.product_name}
                  </div>
                  {scanResult.active_ingredients_es && (
                    <div>{scanResult.active_ingredients_es.join(" + ")}</div>
                  )}
                  {scanResult.has_supply_shortage && (
                    <div className="flex items-center gap-1 font-bold text-amber-900">
                      <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                      Aviso AEMPS: esta presentación presenta problemas de suministro activos en España.
                    </div>
                  )}
                </div>
              ) : (
                <div>{scanResult.detail_es}</div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
