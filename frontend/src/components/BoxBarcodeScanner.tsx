"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Flashlight,
  Loader2,
  ScanBarcode,
  X,
} from "lucide-react";
import { resolveCimaBarcode } from "@/lib/api";
import type { CimaBarcodeResult } from "@/lib/types";

interface BoxBarcodeScannerProps {
  countryIso2?: string;
  onResolvedIngredients: (ingredients: string[], doseText?: string | null) => void;
  onClose: () => void;
}

interface DetectedBarcode {
  rawValue: string;
}

interface BarcodeDetectorConstructor {
  new (options?: { formats?: string[] }): {
    detect: (source: ImageBitmapSource) => Promise<DetectedBarcode[]>;
  };
  getSupportedFormats?: () => Promise<string[]>;
}

declare global {
  interface Window {
    BarcodeDetector?: BarcodeDetectorConstructor;
  }
}

export function BoxBarcodeScanner({
  countryIso2 = "ES",
  onResolvedIngredients,
  onClose,
}: BoxBarcodeScannerProps) {
  const [manualCode, setManualCode] = useState("");
  const [loading, setLoading] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [torchSupported, setTorchSupported] = useState(false);
  const [torchOn, setTorchOn] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<CimaBarcodeResult | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const scanTimerRef = useRef<number | null>(null);
  const isSpain = countryIso2.toUpperCase() === "ES";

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
            "No se pudo consultar el registro CIMA AEMPS en este momento. Puedes escribir la marca o principio activo directamente en el buscador.",
        });
      } finally {
        setLoading(false);
      }
    },
    [onResolvedIngredients],
  );

  // Attach MediaStream to <video> AFTER cameraActive mounts the <video> element (fixes black screen race!)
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
          setCameraError(
            "No se pudo iniciar la vista previa de cámara. Verifica permisos o ingresa el código manualmente.",
          );
        }
        return;
      }

      const Ctor = window.BarcodeDetector;
      if (!Ctor) return;

      const wanted = ["data_matrix", "ean_13", "ean_8", "code_128", "qr_code"];
      let formats = wanted;
      try {
        if (typeof Ctor.getSupportedFormats === "function") {
          const supported = await Ctor.getSupportedFormats();
          const intersect = wanted.filter((f) => supported.includes(f));
          if (intersect.length > 0) formats = intersect;
        }
      } catch {
        // Fallback to default wanted formats
      }

      let detector: { detect: (source: ImageBitmapSource) => Promise<DetectedBarcode[]> };
      try {
        detector = new Ctor({ formats });
      } catch {
        if (!cancelled) {
          stopCamera();
          setCameraError(
            "Este navegador no admite decodificación óptica nativa para estos códigos. Escribe los dígitos de la caja abajo.",
          );
        }
        return;
      }

      const scanTick = async () => {
        if (cancelled || !videoRef.current || !streamRef.current) return;
        if (videoRef.current.readyState >= 2) {
          try {
            const hits = await detector.detect(videoRef.current);
            if (hits.length > 0 && hits[0].rawValue) {
              const foundVal = hits[0].rawValue;
              stopCamera();
              setManualCode(foundVal);
              await handleLookup(foundVal);
              return;
            }
          } catch {
            // Continue next frame
          }
        }
        scanTimerRef.current = window.setTimeout(() => void scanTick(), 220);
      };

      scanTimerRef.current = window.setTimeout(() => void scanTick(), 250);
    };

    void attachAndScan();
    return () => {
      cancelled = true;
      if (scanTimerRef.current !== null) {
        window.clearTimeout(scanTimerRef.current);
        scanTimerRef.current = null;
      }
    };
  }, [cameraActive, handleLookup, stopCamera]);

  const startCamera = async () => {
    setCameraError(null);
    if (typeof window === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setCameraError(
        isSpain
          ? "Tu navegador no permite acceso a la cámara aquí. Escribe el Código Nacional (6 dígitos) de la caja abajo."
          : "Tu navegador no permite acceso a la cámara aquí. Escribe la marca comercial o principio activo de la caja en el buscador.",
      );
      return;
    }
    if (!window.BarcodeDetector) {
      setCameraError(
        "iPhone/Safari o este navegador aún no incluye lector óptico nativo (BarcodeDetector). Puedes escribir los 6 dígitos del Código Nacional (España) abajo, o el nombre comercial/principio activo directamente en el buscador.",
      );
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
      setCameraError(
        "No se pudo abrir la cámara (verifica permisos en el navegador). Puedes ingresar el código manualmente.",
      );
    }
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
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-1.5 font-bold text-teal-950">
          <ScanBarcode className="h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
          <span>
            {isSpain
              ? "Lector de cajas por Código Nacional / DataMatrix (CIMA AEMPS · España)"
              : `Escáner de cajas / código de barras (${countryIso2.toUpperCase()} + CIMA)`}
          </span>
        </div>
        <button
          type="button"
          onClick={() => {
            stopCamera();
            onClose();
          }}
          aria-label="Cerrar lector de cajas"
          className="inline-flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-slate-600 hover:bg-white hover:text-slate-900"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      <p className="mt-1 text-xs leading-relaxed text-slate-700">
        {isSpain ? (
          <>
            Escanea el DataMatrix/código de barras de la caja o escribe el{" "}
            <strong>Código Nacional (6 dígitos, ej. 654321)</strong> impreso en la esquina superior del envase en España.
          </>
        ) : (
          <>
            La resolución automática por código de barras consulta hoy el registro oficial español (CIMA AEMPS · EAN 847000 / CN). Para cajas locales de Latinoamérica, si el código no figura en CIMA, escribe directamente la <strong>marca o principio activo</strong> en el buscador superior.
          </>
        )}
      </p>

      <div className="mt-2.5 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => (cameraActive ? stopCamera() : void startCamera())}
          className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-semibold text-white hover:bg-teal-900"
        >
          <Camera className="h-4 w-4" aria-hidden="true" />
          {cameraActive ? "Detener cámara" : "Usar cámara"}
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
            {torchOn ? "Apagar luz" : "Linterna"}
          </button>
        )}

        <input
          type="text"
          inputMode="numeric"
          maxLength={64}
          value={manualCode}
          onChange={(e) => setManualCode(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && void handleLookup(manualCode)}
          placeholder="Código Nacional (6 dígitos) o EAN-13 847000..."
          className="min-h-[44px] min-w-44 flex-1 rounded-xl border border-teal-300 bg-white px-3 py-2 text-base text-slate-900 sm:text-xs"
        />

        <button
          type="button"
          disabled={loading || manualCode.trim().length < 6}
          onClick={() => void handleLookup(manualCode)}
          className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-40"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : null}
          Buscar código
        </button>
      </div>

      {cameraActive && (
        <div className="relative mt-2.5 overflow-hidden rounded-xl border border-teal-400 bg-black">
          <video ref={videoRef} className="max-h-56 w-full object-cover" muted playsInline autoPlay />
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
            <div className="h-24 w-48 rounded-xl border-2 border-teal-300/90 shadow-[0_0_0_999px_rgba(0,0,0,0.3)]" />
          </div>
          <div className="bg-slate-950/80 px-3 py-1.5 text-center text-[11px] font-medium text-teal-100">
            Enfoca el DataMatrix o código de barras dentro del recuadro…
          </div>
        </div>
      )}

      {cameraError && (
        <p className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-950 ring-1 ring-amber-200">
          {cameraError}
        </p>
      )}

      {scanResult && (
        <div
          className={`mt-2.5 rounded-lg p-3 text-xs ${
            scanResult.found
              ? "bg-emerald-50 text-emerald-950 ring-1 ring-emerald-300"
              : "bg-amber-50 text-amber-950 ring-1 ring-amber-300"
          }`}
        >
          {scanResult.found ? (
            <div className="space-y-1">
              <div className="flex items-center gap-1.5 font-bold">
                <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                Agregado desde CIMA (CN {scanResult.cn}): {scanResult.product_name}
              </div>
              {scanResult.active_ingredients_es && (
                <div>Principio(s) activo(s): {scanResult.active_ingredients_es.join(" + ")}</div>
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
  );
}
