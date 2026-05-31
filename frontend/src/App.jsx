import { useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useNavigate,
  useParams,
} from "react-router-dom";

import { useUpload } from "./hooks/useUpload";

function formatFileSize(size) {
  if (size < 1024) {
    return `${size} B`;
  }
  return `${(size / 1024).toFixed(1)} KB`;
}

function UploadPage({ uploadState }) {
  const navigate = useNavigate();
  const [selectedFile, setSelectedFile] = useState(null);
  const [jdText, setJdText] = useState("");
  const isUploading = uploadState.status === "uploading";

  async function handleSubmit(event) {
    event.preventDefault();
    if (!selectedFile || isUploading) {
      return;
    }

    const nextAnalysisId = await uploadState.upload(selectedFile, jdText);
    if (nextAnalysisId) {
      navigate(`/processing/${nextAnalysisId}`);
    }
  }

  return (
    <main className="min-h-screen bg-slate-50 text-slate-950">
      <section className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center px-6 py-10">
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Resume Critique IT
        </p>
        <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-950">
          Upload CV de phan tich
        </h1>
        <form className="mt-8 space-y-6" onSubmit={handleSubmit}>
          <label className="block">
            <span className="text-sm font-semibold text-slate-800">
              Chon file CV
            </span>
            <span className="mt-2 flex min-h-44 cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-slate-300 bg-white px-6 py-8 text-center transition hover:border-emerald-500 hover:bg-emerald-50">
              <span className="text-base font-semibold text-slate-900">
                Keo tha file PDF/DOCX hoac bam de chon
              </span>
              <span className="mt-1 text-sm text-slate-600">
                Toi da 5MB
              </span>
              <input
                className="sr-only"
                type="file"
                accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                onChange={(event) => {
                  setSelectedFile(event.target.files?.[0] ?? null);
                }}
              />
            </span>
          </label>

          {selectedFile ? (
            <div className="rounded-lg border border-slate-200 bg-white px-4 py-3">
              <p className="font-medium text-slate-950">{selectedFile.name}</p>
              <p className="text-sm text-slate-600">
                {formatFileSize(selectedFile.size)}
              </p>
            </div>
          ) : null}

          <label className="block">
            <span className="text-sm font-semibold text-slate-800">
              Paste Job Description (tuy chon)
            </span>
            <textarea
              className="mt-2 min-h-32 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-950 shadow-sm outline-none transition focus:border-emerald-600 focus:ring-2 focus:ring-emerald-100"
              value={jdText}
              onChange={(event) => setJdText(event.target.value)}
            />
          </label>

          <button
            className="inline-flex h-11 items-center justify-center rounded-lg bg-emerald-700 px-5 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:bg-slate-400"
            type="submit"
            disabled={!selectedFile || isUploading}
          >
            {isUploading ? (
              <span
                aria-label="Dang upload"
                className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"
              />
            ) : null}
            Phan tich CV
          </button>
        </form>
      </section>
    </main>
  );
}

const PROCESSING_STEPS = ["Parse", "Score", "Cluster", "Feedback"];

function getProgressPercent(currentStep) {
  const safeStep = Math.min(Math.max(Number(currentStep) || 0, 0), 4);
  return safeStep * 25;
}

function ProcessingPage({ uploadState }) {
  const { analysisId } = useParams();
  const navigate = useNavigate();
  const progressPercent = getProgressPercent(uploadState.currentStep);

  useEffect(() => {
    if (uploadState.result?.status === "done") {
      navigate(`/result/${uploadState.result.analysis_id || analysisId}`);
    }
  }, [analysisId, navigate, uploadState.result]);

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

function ResultPage({ uploadState }) {
  const { analysisId } = useParams();
  const stubResult = {
    status: "done",
    analysis_id: uploadState.result?.analysis_id || analysisId,
  };

  return (
    <main className="min-h-screen bg-slate-950 p-6 text-slate-50">
      <pre className="whitespace-pre-wrap text-sm">
        {JSON.stringify(stubResult, null, 2)}
      </pre>
    </main>
  );
}

function AppRoutes() {
  const uploadState = useUpload();

  return (
    <Routes>
      <Route path="/" element={<UploadPage uploadState={uploadState} />} />
      <Route
        path="/processing/:analysisId"
        element={<ProcessingPage uploadState={uploadState} />}
      />
      <Route
        path="/result/:analysisId"
        element={<ResultPage uploadState={uploadState} />}
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
