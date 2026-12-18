"use client";

import { useEffect, useRef, useState } from "react";
import { Camera, Image as ImageIcon, Loader2, ShieldCheck, X } from "lucide-react";

interface CubeQrCameraModalProps {
  onDetected: (rawValue: string) => void;
  onClose: () => void;
}

interface UnifiedQrDetector {
  detect: (source: ImageBitmapSource) => Promise<Array<{ rawValue: string }>>;
}

let cachedQrDetector: Promise<UnifiedQrDetector> | null = null;

async function getQrDetector(): Promise<UnifiedQrDetector> {
  if (typeof window !== "undefined") {
    const win = window as unknown as {
      BarcodeDetector?: {
        new (opts: { formats: string[] }): UnifiedQrDetector;
        getSupportedFormats?: () => Promise<string[]>;
      };
    };
    if (win.BarcodeDetector) {
      try {
        const fmts = win.BarcodeDetector.getSupportedFormats
          ? await win.BarcodeDetector.getSupportedFormats()
          : ["qr_code"];
        if (fmts.includes("qr_code")) {
          return new win.BarcodeDetector({ formats: ["qr_code"] });
        }
      } catch {
        // Fallback to self-hosted ZXing WASM
      }
    }
  }

  if (!cachedQrDetector) {
    cachedQrDetector = (async () => {
      const mod = await import("barcode-detector/ponyfill");
      mod.prepareZXingModule({
        overrides: {
          locateFile: (path: string) => (path.endsWith(".wasm") ? "/wasm/zxing_reader.wasm" : path),
        },
      });
      return new mod.BarcodeDetector({
        formats: ["qr_code"],
      }) as unknown as UnifiedQrDetector;
    })();
  }
  return cachedQrDetector;
}

export function CubeQrCameraModal({ onDetected, onClose }: CubeQrCameraModalProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [status, setStatus] = useState<string>("Iniciando cámara local (0 % PHI)…");
  const [error, setError] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let stream: MediaStream | null = null;
    let timerId: number | null = null;

    async function start() {
      try {
        if (!navigator.mediaDevices?.getUserMedia) {
          setError("Tu navegador no expone cámara en este contexto (requiere HTTPS o foto del QR).");
          return;
        }
        const detector = await getQrDetector();
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: false,
        });
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        const video = videoRef.current;
        if (video) {
          video.srcObject = stream;
          await video.play();
          setReady(true);
          setStatus("Apunta al código QR del Pasaporte CUBE31:");

          const tick = async () => {
            if (cancelled || !videoRef.current) return;
            try {
              if (videoRef.current.readyState >= 2) {
                const hits = await detector.detect(videoRef.current);
                if (hits.length > 0 && hits[0].rawValue) {
                  onDetected(hits[0].rawValue);
                  onClose();
                  return;
                }
              }
            } catch {
              // ignore transient frame error
            }
            timerId = window.setTimeout(tick, 240);
          };
          timerId = window.setTimeout(tick, 240);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? `No se pudo abrir la cámara (${err.message}). Puedes subir una foto/captura del QR abajo.`
              : "No se pudo abrir la cámara. Puedes subir una foto del QR abajo.",
          );
        }
      }
    }

    start();
    return () => {
      cancelled = true;
      if (timerId !== null) window.clearTimeout(timerId);
      if (stream) stream.getTracks().forEach((t) => t.stop());
    };
  }, [onClose, onDetected]);

  const handlePhotoUpload = async (file: File | null) => {
    if (!file) return;
    setError(null);
    setStatus("Leyendo código QR de la imagen en local…");
    try {
      const detector = await getQrDetector();
      const bitmap = await createImageBitmap(file);
      try {
        const hits = await detector.detect(bitmap);
        if (hits.length > 0 && hits[0].rawValue) {
          onDetected(hits[0].rawValue);
          onClose();
        } else {
          setError("No se detectó ningún código QR nítido en esa imagen.");
        }
      } finally {
        bitmap.close();
      }
    } catch {
      setError("No fue posible leer la imagen seleccionada.");
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Escáner de cámara para Pasaporte QR CUBE31"
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-xs"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
          <div className="flex items-center gap-2 text-sm font-extrabold text-slate-900">
            <Camera className="h-4 w-4 text-teal-700" />
            Escanear Pasaporte QR (Offline)
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar escáner"
            className="rounded-lg p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="p-4 space-y-3">
          <div className="relative overflow-hidden rounded-xl bg-slate-900 aspect-[4/3]">
            <video ref={videoRef} playsInline muted className="h-full w-full object-cover" />
            {!ready && !error && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-slate-900/90 text-xs font-bold text-white">
                <Loader2 className="h-6 w-6 animate-spin text-teal-400" />
                {status}
              </div>
            )}
            <div className="pointer-events-none absolute inset-6 rounded-xl border-2 border-teal-400/80" />
          </div>

          <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
            <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-700" />
            {error ? error : status}
          </p>

          <label className="flex cursor-pointer items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-bold text-slate-800 hover:bg-slate-100">
            <ImageIcon className="h-4 w-4 text-teal-700" />
            O subir foto / captura de pantalla del QR
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => handlePhotoUpload(e.target.files?.[0] ?? null)}
            />
          </label>
        </div>
      </div>
    </div>
  );
}
