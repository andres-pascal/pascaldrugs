"use client";

import { useMemo, useState } from "react";
import { Maximize2, X } from "lucide-react";
import { encode } from "uqr";

interface QrCodeSvgProps {
  value: string;
  size?: number;
  label?: string;
  expandable?: boolean;
  fullscreenCaption?: string;
}

export function QrCodeSvg({
  value,
  size = 128,
  label = "Código QR de caso Pascal",
  expandable = false,
  fullscreenCaption = "Escanea este código con la cámara de otro celular",
}: QrCodeSvgProps) {
  const [expanded, setExpanded] = useState(false);

  const matrix = useMemo(() => {
    if (!value || value.length > 2300) return null;
    try {
      // ISO quiet zone of 4 modules + ECC L for dense hashes so phone-to-phone scanning stays sharp
      const ecc = value.length > 650 ? "L" : "M";
      return encode(value, { ecc, border: 4 });
    } catch {
      return null;
    }
  }, [value]);

  if (!matrix) {
    return (
      <div
        role="note"
        className="flex max-w-[170px] flex-col items-center justify-center rounded-lg border border-dashed border-amber-300 bg-amber-50 p-2.5 text-center text-[11px] text-amber-900"
      >
        Esquema muy extenso para QR: usa <strong>Copiar enlace</strong> o <strong>Compartir</strong>.
      </div>
    );
  }

  const paths: string[] = [];
  for (let y = 0; y < matrix.size; y += 1) {
    for (let x = 0; x < matrix.size; x += 1) {
      if (matrix.data[y][x]) {
        paths.push(`M${x},${y}h1v1h-1z`);
      }
    }
  }
  const pathStr = paths.join("");

  const renderSvg = (px: number, extraClass = "") => (
    <svg
      width={px}
      height={px}
      viewBox={`0 0 ${matrix.size} ${matrix.size}`}
      role="img"
      aria-label={label}
      shapeRendering="crispEdges"
      className={`rounded-lg bg-white ring-1 ring-slate-300 ${extraClass}`}
    >
      <rect width={matrix.size} height={matrix.size} fill="#ffffff" />
      <path d={pathStr} fill="#000000" />
    </svg>
  );

  if (!expandable) {
    return renderSvg(size);
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setExpanded(true)}
        title="Ampliar QR a pantalla completa para escanear desde otro celular"
        className="group relative inline-flex shrink-0 flex-col items-center gap-1 rounded-xl bg-white p-1.5 ring-1 ring-slate-300 transition hover:ring-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-600"
      >
        {renderSvg(size, "ring-0")}
        <span className="inline-flex items-center gap-1 text-[11px] font-bold text-teal-800 group-hover:text-teal-950">
          <Maximize2 className="h-3 w-3" aria-hidden="true" />
          Ampliar QR
        </span>
      </button>

      {expanded && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={label}
          onClick={() => setExpanded(false)}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/85 p-4 backdrop-blur-xs"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="flex max-h-[92dvh] w-full max-w-sm flex-col items-center gap-4 overflow-y-auto rounded-2xl bg-white p-5 text-center shadow-2xl"
          >
            <div className="flex w-full items-center justify-between gap-2">
              <span className="text-sm font-extrabold text-slate-900">{label}</span>
              <button
                type="button"
                onClick={() => setExpanded(false)}
                aria-label="Cerrar código QR"
                className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-slate-100 text-slate-800 hover:bg-slate-200"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>
            <div className="rounded-2xl bg-white p-2 ring-2 ring-slate-900/10">
              {renderSvg(288, "ring-0 max-w-full h-auto")}
            </div>
            <p className="text-sm leading-snug text-slate-700">{fullscreenCaption}</p>
            <button
              type="button"
              onClick={() => setExpanded(false)}
              className="min-h-[44px] w-full rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-bold text-white hover:bg-teal-900"
            >
              Cerrar QR
            </button>
          </div>
        </div>
      )}
    </>
  );
}
