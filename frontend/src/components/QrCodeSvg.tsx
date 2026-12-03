"use client";

import { useMemo } from "react";
import { encode } from "uqr";

interface QrCodeSvgProps {
  value: string;
  size?: number;
  label?: string;
}

export function QrCodeSvg({ value, size = 128, label = "Código QR de caso Pascal" }: QrCodeSvgProps) {
  const matrix = useMemo(() => {
    try {
      return encode(value, { ecc: "M", border: 2 });
    } catch {
      return null;
    }
  }, [value]);

  if (!matrix) return null;

  const paths: string[] = [];
  for (let y = 0; y < matrix.size; y += 1) {
    for (let x = 0; x < matrix.size; x += 1) {
      if (matrix.data[y][x]) {
        paths.push(`M${x},${y}h1v1h-1z`);
      }
    }
  }

  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${matrix.size} ${matrix.size}`}
      role="img"
      aria-label={label}
      shapeRendering="crispEdges"
      className="rounded-lg bg-white p-1 ring-1 ring-slate-300"
    >
      <rect width={matrix.size} height={matrix.size} fill="#ffffff" />
      <path d={paths.join("")} fill="#0f172a" />
    </svg>
  );
}
