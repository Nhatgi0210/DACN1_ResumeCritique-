import { useState } from "react";
import { useNavigate } from "react-router-dom";

function formatFileSize(size) {
  if (size < 1024) {
    return `${size} B`;
  }
  return `${(size / 1024).toFixed(1)} KB`;
}

export default function UploadPage({ uploadState }) {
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
          Upload CV để phân tích
        </h1>
        <form className="mt-8 space-y-6" onSubmit={handleSubmit}>
          <label className="block">
            <span className="text-sm font-semibold text-slate-800">
              Chọn file CV
            </span>
            <span className="mt-2 flex min-h-44 cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-slate-300 bg-white px-6 py-8 text-center transition hover:border-emerald-500 hover:bg-emerald-50">
              <span className="text-base font-semibold text-slate-900">
                Kéo thả file PDF/DOCX hoặc bấm để chọn
              </span>
              <span className="mt-1 text-sm text-slate-600">
                Tối đa 5MB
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
              Paste Job Description (tùy chọn)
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
                aria-label="Đang upload"
                className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"
              />
            ) : null}
            Phân tích CV
          </button>
        </form>
      </section>
    </main>
  );
}
