"use client";

export default function GlobalError({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="es">
      <body className="flex min-h-screen items-center justify-center bg-slate-50 p-6 text-slate-900">
        <div className="max-w-md rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-sm">
          <h1 className="text-lg font-bold">Pascal encontró un error inesperado</h1>
          <p className="mt-2 text-sm text-slate-600">
            Por favor recarga la página para continuar con tu consulta farmacológica.
          </p>
          <button
            type="button"
            onClick={() => reset()}
            className="mt-4 rounded-xl bg-teal-800 px-4 py-2 text-sm font-semibold text-white"
          >
            Recargar aplicación
          </button>
        </div>
      </body>
    </html>
  );
}
