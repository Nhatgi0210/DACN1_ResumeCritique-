import { useCallback, useEffect, useRef, useState } from "react";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const POLL_INTERVAL_MS = 3000;
const MAX_POLLS = 20;
const FALLBACK_RESULT_STATUSES = new Set([404, 501]);
const TIMEOUT_ERROR = "Qua thoi gian xu ly CV. Vui long thu lai.";

export function useUpload() {
  const [status, setStatus] = useState("idle");
  const [currentStep, setCurrentStep] = useState(0);
  const [analysisId, setAnalysisId] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [file, setFile] = useState(null);
  const [jdText, setJdText] = useState("");
  const pollTimerRef = useRef(null);

  const clearPollTimer = useCallback(() => {
    if (pollTimerRef.current !== null) {
      clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const fetchResult = useCallback(async (nextAnalysisId) => {
    const response = await fetch(`${API_BASE_URL}/api/cv/${nextAnalysisId}`);
    if (response.ok) {
      return response.json();
    }
    if (FALLBACK_RESULT_STATUSES.has(response.status)) {
      return { analysis_id: nextAnalysisId, status: "done" };
    }
    throw new Error("Khong the lay ket qua phan tich CV.");
  }, []);

  const schedulePoll = useCallback(
    (nextAnalysisId, pollAttempt = 0) => {
      clearPollTimer();
      pollTimerRef.current = setTimeout(() => {
        void pollStatus(nextAnalysisId, pollAttempt).catch((pollError) => {
          clearPollTimer();
          setError(pollError.message);
        });
      }, POLL_INTERVAL_MS);
    },
    [clearPollTimer],
  );

  const pollStatus = useCallback(
    async (nextAnalysisId, pollAttempt = 0) => {
      const response = await fetch(
        `${API_BASE_URL}/api/cv/${nextAnalysisId}/status`,
      );
      if (!response.ok) {
        throw new Error("Khong the lay trang thai phan tich CV.");
      }

      const payload = await response.json();
      setStatus(payload.step_label || payload.status);
      setCurrentStep(payload.current_step ?? 0);

      if (payload.status === "done") {
        clearPollTimer();
        setResult(await fetchResult(nextAnalysisId));
        return;
      }

      if (payload.status === "error") {
        clearPollTimer();
        setError(payload.error_message || "Khong the xu ly CV.");
        return;
      }

      if (pollAttempt + 1 >= MAX_POLLS) {
        clearPollTimer();
        setError(TIMEOUT_ERROR);
        return;
      }

      schedulePoll(nextAnalysisId, pollAttempt + 1);
    },
    [clearPollTimer, fetchResult, schedulePoll],
  );

  const upload = useCallback(
    async (nextFile, nextJdText = "") => {
      setFile(nextFile);
      setJdText(nextJdText);
      setError(null);
      setResult(null);
      setStatus("uploading");
      setCurrentStep(0);

      const formData = new FormData();
      formData.append("file", nextFile);
      formData.append("jd_text", nextJdText);

      try {
        const response = await fetch(`${API_BASE_URL}/api/cv/upload`, {
          method: "POST",
          body: formData,
        });
        if (!response.ok) {
          throw new Error("Khong the upload CV.");
        }

        const payload = await response.json();
        setAnalysisId(payload.analysis_id);
        schedulePoll(payload.analysis_id);
        return payload.analysis_id;
      } catch (uploadError) {
        clearPollTimer();
        setError(uploadError.message || "Khong the upload CV.");
        return null;
      }
    },
    [clearPollTimer, schedulePoll],
  );

  const retry = useCallback(() => {
    if (!file) {
      return Promise.resolve(null);
    }
    return upload(file, jdText);
  }, [file, jdText, upload]);

  useEffect(() => clearPollTimer, [clearPollTimer]);

  return {
    upload,
    status,
    currentStep,
    analysisId,
    result,
    error,
    retry,
  };
}
