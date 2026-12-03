"use client";

import { useEffect, useRef, useState } from "react";
import { AlertTriangle, Camera, CheckCircle2, Loader2, ScanBarcode, X } from "lucide-react";
import { resolveCimaBarcode } from "@/lib/api";
import type { CimaBarcodeResult } from "@/lib/types";

interface BoxBarcodeScannerProps {
  onResolvedIngredients: (ingredients: string[], doseText?: string | null) => void;
  onClose: () => void;
}

interface DetectedBarcode {
  rawValue: string;
}

interface BarcodeDetectorLike {
  detect: (source: ImageBitmapSource) => Promise<DetectedBarcode[]>;
}

declare global {
  interface Window {
    BarcodeDetector?: new (options?: { formats?: string[] }) => BarcodeDetectorLike;
  }
}

export function BoxBarcodeScanner({ onResolvedIngredients, onClose }: BoxBarcodeScannerProps) {
  const [manualCode, setManualCode] = useState("");
  const [loading, setLoading] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<CimaBarcodeResult | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const rafRef = useRef<number | null>(null);

  const stopCamera = () => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  useEffect(() => {
    return () => stopCamera();
  }, []);

  const handleLookup = async (raw: string) => {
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
        detail_es: "No se pudo consultar CIMA AEMPS en este momento. Puedes escribir el principio activo manualmente.",
      });
    } finally {
      setLoading(false);
    }
  };

  const startCamera = async () => {
    setCameraError(null);
    if (typeof window === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setCameraError("Tu navegador no permite acceso a la cámara aquí. Escribe el Código Nacional (6 dígitos) de la caja abajo.");
      return;
    }
    if (!window.BarcodeDetector) {
      setCameraError("El lector óptico nativo (BarcodeDetector) no está disponible en este navegador. Ingresa los 6 dígitos del Código Nacional (CN) o el código de barras de la caja.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
      });
      streamRef.current = stream;
      setCameraActive(true);
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      const detector = new window.BarcodeDetector({
        formats: ["data_matrix", "ean_13", "ean_8", "code_128", "qr_code"],
      });

      const scanFrame = async () => {
        if (!videoRef.current || !streamRef.current) return;
        try {
          const hits = await detector.detect(videoRef.current);
          if (hits.length > 0 && hits[0].rawValue) {
            stopCamera();
            setManualCode(hits[0].rawValue);
            await handleLookup(hits[0].rawValue);
            return;
          }
        } catch {
          // Continue scanning next frame
        }
        rafRef.current = requestAnimationFrame(() => void scanFrame());
      };
      rafRef.current = requestAnimationFrame(() => void scanFrame());
    } catch {
      stopCamera();
      setCameraError("No se pudo abrir la cámara (verifica permisos). Puedes escribir el Código Nacional (6 dígitos) manualmente.");
    }
  };

  return (
    <div className="rounded-xl border-2 border-teal-300 bg-teal-50/70 p-3.5 text-xs shadow-xs">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-1.5 font-bold text-teal-950">
          <ScanBarcode className="h-4 w-4 text-teal-800" aria-hidden="true" />
          Lector de cajas por Código Nacional / DataMatrix (CIMA AEMPS · España)
        </div>
        <button
          type="button"
          onClick={() => {
            stopCamera();
            onClose();
          }}
          aria-label="Cerrar lector de cajas"
          className="inline-flex h-6 w-6 items-center justify-center rounded-lg text-slate-600 hover:bg-white hover:text-slate-900"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      <p className="mt-1 text-[11px] text-slate-700">
        Escanea el DataMatrix/código de barras de la caja o escribe el <strong>Código Nacional (6 dígitos, ej. 654321)</strong> impreso en la esquina superior del envase en España.
      </p>

      <div className="mt-2.5 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => (cameraActive ? stopCamera() : void startCamera())}
          className="inline-flex items-center gap-1.5 rounded-lg bg-teal-800 px-3 py-1.5 font-semibold text-white hover:bg-teal-900"
        >
          <Camera className="h-3.5 w-3.5" aria-hidden="true" />
          {cameraActive ? "Detener cámara" : "Usar cámara"}
        </button>

        <input
          type="text"
          maxLength={64}
          value={manualCode}
          onChange={(e) => setManualCode(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && void handleLookup(manualCode)}
          placeholder="Código Nacional (6 dígitos) o EAN-13 847000..."
          className="min-w-48 flex-1 rounded-lg border border-teal-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
        />

        <button
          type="button"
          disabled={loading || manualCode.trim().length < 6}
          onClick={() => void handleLookup(manualCode)}
          className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 font-semibold text-white hover:bg-slate-800 disabled:opacity-40"
        >
          {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" /> : null}
          Buscar en CIMA
        </button>
      </div>

      {cameraActive && (
        <div className="mt-2.5 overflow-hidden rounded-lg border border-teal-300 bg-black">
          <video ref={videoRef} className="max-h-48 w-full object-cover" muted playsInline />
        </div>
      )}

      {cameraError && (
        <p className="mt-2 rounded-lg bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-950 ring-1 ring-amber-200">
          {cameraError}
        </p>
      )}

      {scanResult && (
        <div
          className={`mt-2.5 rounded-lg p-2.5 text-[11px] ${
            scanResult.found
              ? "bg-emerald-50 text-emerald-950 ring-1 ring-emerald-300"
              : "bg-amber-50 text-amber-950 ring-1 ring-amber-300"
          }`}
        >
          {scanResult.found ? (
            <div className="space-y-1">
              <div className="flex items-center gap-1.5 font-bold">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                Agregado desde CIMA (CN {scanResult.cn}): {scanResult.product_name}
              </div>
              {scanResult.active_ingredients_es && (
                <div>Principio(s) activo(s): {scanResult.active_ingredients_es.join(" + ")}</div>
              )}
              {scanResult.has_supply_shortage && (
                <div className="flex items-center gap-1 font-bold text-amber-900">
                  <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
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
