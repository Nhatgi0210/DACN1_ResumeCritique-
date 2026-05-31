import { useParams } from "react-router-dom";

export default function ResultPage({ uploadState }) {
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
