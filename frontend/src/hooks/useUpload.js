import { useCallback, useEffect, useRef, useState } from "react";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const POLL_INTERVAL_MS = 3000;
const MAX_POLLS = 20;
const FALLBACK_RESULT_STATUSES = new Set([404, 501]);
const TIMEOUT_ERROR = "Qua thoi gian xu ly CV. Vui long thu lai.";

function isAbortError(error) {
  return error?.name === "AbortError";
}

export function useUpload() {
  const [status, setStatus] = useState("idle");
  const [currentStep, setCurrentStep] = useState(0);
  const [analysisId, setAnalysisId] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [file, setFile] = useState(null);
  const [jdText, setJdText] = useState("");
  const mounted = useRef(true);
  const pollTimerRef = useRef(null);
  const uploadAbortControllerRef = useRef(null);
  const statusAbortControllerRef = useRef(null);

  const clearPollTimer = useCallback(() => {
    if (pollTimerRef.current !== null) {
      clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const abortUpload = useCallback(() => {
    if (uploadAbortControllerRef.current) {
      uploadAbortControllerRef.current.abort();
      uploadAbortControllerRef.current = null;
    }
  }, []);

  const abortStatus = useCallback(() => {
    if (statusAbortControllerRef.current) {
      statusAbortControllerRef.current.abort();
      statusAbortControllerRef.current = null;
    }
  }, []);

  const fetchResult = useCallback(async (nextAnalysisId, signal) => {
    const response = await fetch(`${API_BASE_URL}/api/cv/${nextAnalysisId}`, {
      signal,
    });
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
      if (!mounted.current) {
        return;
      }

      clearPollTimer();
      pollTimerRef.current = setTimeout(() => {
        if (!mounted.current) {
          return;
        }

        void pollStatus(nextAnalysisId, pollAttempt).catch((pollError) => {
          if (!mounted.current || isAbortError(pollError)) {
            return;
          }

          clearPollTimer();
          if (!mounted.current) {
            return;
          }
          setError(pollError.message);
        });
      }, POLL_INTERVAL_MS);
    },
    [clearPollTimer],
  );

  const pollStatus = useCallback(
    async (nextAnalysisId, pollAttempt = 0) => {
      abortStatus();
      const statusAbortController = new AbortController();
      statusAbortControllerRef.current = statusAbortController;

      const response = await fetch(
        `${API_BASE_URL}/api/cv/${nextAnalysisId}/status`,
        { signal: statusAbortController.signal },
      );
      if (!response.ok) {
        throw new Error("Khong the lay trang thai phan tich CV.");
      }

      const payload = await response.json();
      if (!mounted.current) {
        return;
      }
      setStatus(payload.step_label || payload.status);
      setCurrentStep(payload.current_step ?? 0);

      if (payload.status === "done") {
        clearPollTimer();
        const nextResult = await fetchResult(
          nextAnalysisId,
          statusAbortController.signal,
        );
        if (!mounted.current) {
          return;
        }
        setResult(nextResult);
        return;
      }

      if (payload.status === "error") {
        clearPollTimer();
        if (!mounted.current) {
          return;
        }
        setError(payload.error_message || "Khong the xu ly CV.");
        return;
      }

      if (pollAttempt + 1 >= MAX_POLLS) {
        clearPollTimer();
        if (!mounted.current) {
          return;
        }
        setError(TIMEOUT_ERROR);
        return;
      }

      if (!mounted.current) {
        return;
      }
      schedulePoll(nextAnalysisId, pollAttempt + 1);
    },
    [abortStatus, clearPollTimer, fetchResult, schedulePoll],
  );

  const upload = useCallback(
    async (nextFile, nextJdText = "") => {
      if (!mounted.current) {
        return null;
      }

      setFile(nextFile);
      setJdText(nextJdText);
      setError(null);
      setResult(null);
      setStatus("uploading");
      setCurrentStep(0);

      const formData = new FormData();
      formData.append("file", nextFile);
      formData.append("jd_text", nextJdText);

      abortUpload();
      const uploadAbortController = new AbortController();
      uploadAbortControllerRef.current = uploadAbortController;

      try {
        const response = await fetch(`${API_BASE_URL}/api/cv/upload`, {
          method: "POST",
          body: formData,
          signal: uploadAbortController.signal,
        });
        if (!response.ok) {
          throw new Error("Khong the upload CV.");
        }

        const payload = await response.json();
        if (!mounted.current) {
          return null;
        }
        setAnalysisId(payload.analysis_id);
        if (!mounted.current) {
          return null;
        }
        schedulePoll(payload.analysis_id);
        return payload.analysis_id;
      } catch (uploadError) {
        if (!mounted.current || isAbortError(uploadError)) {
          return null;
        }

        clearPollTimer();
        if (!mounted.current) {
          return null;
        }
        setError(uploadError.message || "Khong the upload CV.");
        return null;
      } finally {
        if (uploadAbortControllerRef.current === uploadAbortController) {
          uploadAbortControllerRef.current = null;
        }
      }
    },
    [abortUpload, clearPollTimer, schedulePoll],
  );

  const retry = useCallback(() => {
    if (!file) {
      return Promise.resolve(null);
    }
    return upload(file, jdText);
  }, [file, jdText, upload]);

  useEffect(() => {
    mounted.current = true;

    return () => {
      mounted.current = false;
      clearPollTimer();
      abortUpload();
      abortStatus();
    };
  }, [abortStatus, abortUpload, clearPollTimer]);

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
