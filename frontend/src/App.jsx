export default function App() {
  return (
    <main className="min-h-screen bg-slate-50 text-slate-950">
      <section className="mx-auto flex min-h-screen max-w-4xl flex-col justify-center px-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Resume Critique IT
        </p>
        <h1 className="mt-3 text-4xl font-bold tracking-tight">
          Local development environment is ready.
        </h1>
        <p className="mt-4 max-w-2xl text-base leading-7 text-slate-700">
          FastAPI, React, PostgreSQL, and MinIO run together through Docker
          Compose for the Phase 1 setup slice.
        </p>
      </section>
    </main>
  );
}
