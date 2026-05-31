import { useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";

const PROCESSING_STEPS = ["Parse", "Score", "Cluster", "Feedback"];

function getProgressPercent(currentStep) {
  const safeStep = Math.min(Math.max(Number(currentStep) || 0, 0), 4);
  return safeStep * 25;
}

export default function ProcessingPage({ uploadState }) {
  const { analysisId } = useParams();
  const navigate = useNavigate();
  const progressPercent = getProgressPercent(uploadState.currentStep);

  useEffect(() => {
    if (uploadState.result?.status === "done") {
      navigate(`/result/${uploadState.result.analysis_id || analysisId}`);
    }
  }, [analysisId, navigate, uploadState.result]);

  function handleRetry() {
    void uploadState.retry();
  }

  return (
    <main className="min-h-screen bg-slate-50 text-slate-950">
      <section className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center px-6 py-10">
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Resume Critique IT
        </p>
        <h1 className="mt-3 text-3xl font-bold tracking-tight">
          Processing {analysisId}
        </h1>
        <p className="mt-4 text-base text-slate-700">{uploadState.status}</p>

        {uploadState.error ? (
          <div
            className="mt-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-red-900"
            role="alert"
          >
            <p className="font-semibold">Không thể xử lý CV.</p>
            <p className="mt-1 text-sm">{uploadState.error}</p>
            <button
              className="mt-3 inline-flex h-9 items-center justify-center rounded-lg bg-red-700 px-4 text-sm font-semibold text-white transition hover:bg-red-800"
              onClick={handleRetry}
              type="button"
            >
              Thử lại
            </button>
          </div>
        ) : null}

        <div className="mt-8">
          <div className="mb-3 flex items-center justify-between text-sm font-semibold text-slate-700">
            <span>Progress</span>
            <span>{progressPercent}%</span>
          </div>
          <div
            aria-label="Processing progress"
            aria-valuemax={100}
            aria-valuemin={0}
            aria-valuenow={progressPercent}
            className="h-3 overflow-hidden rounded-full bg-slate-200"
            role="progressbar"
          >
            <div
              className="h-full rounded-full bg-emerald-600 transition-all duration-500 ease-out"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
          <ol className="mt-5 grid grid-cols-4 gap-3">
            {PROCESSING_STEPS.map((step, index) => {
              const stepNumber = index + 1;
              const isComplete = uploadState.currentStep >= stepNumber;
              return (
                <li
                  className="flex min-h-20 flex-col items-center justify-center rounded-lg border border-slate-200 bg-white px-2 text-center text-sm"
                  key={step}
                >
                  <span
                    className={`flex h-7 w-7 items-center justify-center rounded-full text-xs font-bold ${
                      isComplete
                        ? "bg-emerald-700 text-white"
                        : "bg-slate-100 text-slate-500"
                    }`}
                  >
                    {stepNumber}
                  </span>
                  <span className="mt-2 font-medium text-slate-800">
                    {step}
                  </span>
                </li>
              );
            })}
          </ol>
        </div>
      </section>
    </main>
  );
}
