"use client";

import { useState } from "react";
import { BedDouble, Plus, ShieldCheck, Trash2, X } from "lucide-react";
import { MAX_HOSPITAL_BEDS, type AnonymousHospitalBed } from "@/lib/hospitalBedsStore";

interface HospitalBedDeckBarProps {
  beds: AnonymousHospitalBed[];
  activeBedId: string | null;
  currentMedCount: number;
  onSelectBed: (bed: AnonymousHospitalBed) => void;
  onSaveCurrentToBed: (label: string, overwriteBedId?: string) => string | null;
  onDeleteBed: (bedId: string) => void;
  onClearAllBeds: () => void;
}

export function HospitalBedDeckBar({
  beds,
  activeBedId,
  currentMedCount,
  onSelectBed,
  onSaveCurrentToBed,
  onDeleteBed,
  onClearAllBeds,
}: HospitalBedDeckBarProps) {
  const [adding, setAdding] = useState(false);
  const [labelInput, setLabelInput] = useState("");
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const activeBed = beds.find((b) => b.bedId === activeBedId) || null;

  const handleSave = () => {
    const err = onSaveCurrentToBed(labelInput);
    if (err) {
      setErrMsg(err);
      return;
    }
    setErrMsg(null);
    setLabelInput("");
    setAdding(false);
  };

  return (
    <section
      aria-label="Deck de camas hospitalarias anónimas"
      className="no-print space-y-2 rounded-2xl border border-indigo-200 bg-indigo-50/55 px-3.5 py-2.5 text-xs"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="inline-flex items-center gap-1.5 font-extrabold text-indigo-950">
            <BedDouble className="h-4 w-4 text-indigo-700" aria-hidden="true" />
            Deck de Camas de Guardia ({beds.length}/{MAX_HOSPITAL_BEDS})
          </span>
          <span className="inline-flex items-center gap-1 rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-indigo-800 ring-1 ring-indigo-200">
            <ShieldCheck className="h-3 w-3 text-teal-700" aria-hidden="true" />
            Anónimo · TTL 72 h · Delta aislado por cama
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {activeBed && currentMedCount > 0 && (
            <button
              type="button"
              onClick={() => {
                const err = onSaveCurrentToBed(activeBed.label, activeBed.bedId);
                if (err) setErrMsg(err);
              }}
              className="rounded-lg bg-indigo-800 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-indigo-900"
            >
              Actualizar {activeBed.label}
            </button>
          )}
          <button
            type="button"
            disabled={currentMedCount === 0}
            onClick={() => {
              setErrMsg(null);
              setAdding((s) => !s);
            }}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-300 bg-white px-2.5 py-1 text-[11px] font-bold text-indigo-950 hover:bg-indigo-100 disabled:opacity-45"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Guardar cama
          </button>
          {beds.length > 0 && (
            <button
              type="button"
              onClick={onClearAllBeds}
              title="Limpiar todas las camas temporales de este turno"
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-rose-50 hover:text-rose-900"
            >
              <Trash2 className="h-3 w-3" aria-hidden="true" />
              Limpiar turno
            </button>
          )}
        </div>
      </div>

      {adding && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-indigo-300 bg-white p-2">
          <input
            type="text"
            maxLength={36}
            value={labelInput}
            onChange={(e) => {
              setLabelInput(e.target.value);
              if (errMsg) setErrMsg(null);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                handleSave();
              }
            }}
            placeholder="Ej: Cama 04 · UCI / Box 2 · Urgencias (sin nombres ni RUT)"
            aria-label="Etiqueta anónima de cama"
            className="min-h-[36px] min-w-[200px] flex-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-700 focus:outline-none"
          />
          <button
            type="button"
            onClick={handleSave}
            className="min-h-[36px] rounded-lg bg-indigo-800 px-3 py-1 text-xs font-bold text-white hover:bg-indigo-900"
          >
            Guardar
          </button>
          <button
            type="button"
            onClick={() => {
              setAdding(false);
              setErrMsg(null);
            }}
            aria-label="Cancelar guardar cama"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      )}

      {errMsg && (
        <p role="alert" className="rounded-lg bg-rose-50 px-2.5 py-1.5 text-[11px] font-bold text-rose-900 ring-1 ring-rose-300">
          {errMsg}
        </p>
      )}

      {beds.length > 0 && (
        <div className="flex gap-1.5 overflow-x-auto pb-0.5">
          {beds.map((bed) => {
            const isActive = bed.bedId === activeBedId;
            return (
              <div
                key={bed.bedId}
                className={`inline-flex shrink-0 items-center gap-1 rounded-xl border px-2.5 py-1.5 transition ${
                  isActive
                    ? "border-indigo-700 bg-indigo-800 text-white shadow-2xs"
                    : "border-indigo-200 bg-white text-indigo-950 hover:bg-indigo-50"
                }`}
              >
                <button
                  type="button"
                  onClick={() => onSelectBed(bed)}
                  className="inline-flex items-center gap-1.5 text-left text-[11px] font-extrabold"
                >
                  <span>{bed.label}</span>
                  <span
                    className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                      isActive ? "bg-white/20 text-white" : "bg-indigo-100 text-indigo-900"
                    }`}
                  >
                    {bed.medications.length}
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => onDeleteBed(bed.bedId)}
                  aria-label={`Quitar ${bed.label}`}
                  className={`ml-0.5 rounded p-0.5 ${
                    isActive ? "text-indigo-200 hover:bg-white/15 hover:text-white" : "text-slate-400 hover:bg-rose-100 hover:text-rose-800"
                  }`}
                >
                  <X className="h-3 w-3" aria-hidden="true" />
                </button>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
