import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { useUpload } from "./useUpload";

const API_BASE_URL = "http://localhost:8000";

function jsonResponse(payload, init = {}) {
  return Promise.resolve(
    new Response(JSON.stringify(payload), {
      status: 200,
      headers: { "Content-Type": "application/json" },
      ...init,
    }),
  );
}

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((promiseResolve, promiseReject) => {
    resolve = promiseResolve;
    reject = promiseReject;
  });
  return { promise, resolve, reject };
}

describe("useUpload", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    globalThis.fetch = vi.fn();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("uploads multipart data, stores the analysis id, and starts polling automatically", async () => {
    const file = new File(["resume"], "resume.pdf", { type: "application/pdf" });
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({ analysis_id: "analysis-1", status: "processing" }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({
        status: "processing",
        current_step: 1,
        step_label: "Dang trich xuat text tu CV...",
        error_message: null,
      }),
    );

    const { result } = renderHook(() => useUpload());

    await act(async () => {
      await result.current.upload(file, "Backend role");
    });

    expect(globalThis.fetch).toHaveBeenCalledTimes(1);
    expect(globalThis.fetch).toHaveBeenNthCalledWith(
      1,
      `${API_BASE_URL}/api/cv/upload`,
      expect.objectContaining({
        method: "POST",
        body: expect.any(FormData),
      }),
    );
    const uploadBody = globalThis.fetch.mock.calls[0][1].body;
    expect(uploadBody.get("file")).toBe(file);
    expect(uploadBody.get("jd_text")).toBe("Backend role");
    expect(result.current.analysisId).toBe("analysis-1");

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });

    expect(globalThis.fetch).toHaveBeenCalledTimes(2);
    expect(globalThis.fetch).toHaveBeenNthCalledWith(
      2,
      `${API_BASE_URL}/api/cv/analysis-1/status`,
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    );
  });

  it("does not update state or schedule a poll after unmounting while upload is pending", async () => {
    const file = new File(["resume"], "resume.pdf", { type: "application/pdf" });
    const uploadRequest = deferred();
    const renderSnapshots = [];
    globalThis.fetch.mockReturnValueOnce(uploadRequest.promise);

    const { result, unmount } = renderHook(() => {
      const uploadState = useUpload();
      renderSnapshots.push({
        status: uploadState.status,
        currentStep: uploadState.currentStep,
        analysisId: uploadState.analysisId,
        result: uploadState.result,
        error: uploadState.error,
      });
      return uploadState;
    });

    let uploadPromise;
    await act(async () => {
      uploadPromise = result.current.upload(file, "Backend role");
    });

    expect(renderSnapshots.at(-1)).toEqual({
      status: "uploading",
      currentStep: 0,
      analysisId: null,
      result: null,
      error: null,
    });

    const renderCountBeforeUnmount = renderSnapshots.length;
    unmount();

    await act(async () => {
      uploadRequest.resolve(
        await jsonResponse({ analysis_id: "analysis-unmounted" }),
      );
      await uploadPromise;
    });

    expect(renderSnapshots).toHaveLength(renderCountBeforeUnmount);
    expect(result.current.analysisId).toBeNull();
    expect(vi.getTimerCount()).toBe(0);
  });

  it("mirrors step_label/current_step and fetches a VS-1 fallback result when done result is unavailable", async () => {
    const file = new File(["resume"], "resume.pdf", { type: "application/pdf" });
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({ analysis_id: "analysis-2", status: "processing" }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({
        status: "processing",
        current_step: 2,
        step_label: "Dang tinh diem va trich xuat dac trung...",
        error_message: null,
      }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({
        status: "done",
        current_step: 4,
        step_label: "Hoan tat phan tich CV.",
        error_message: null,
      }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse(
        { detail: "Analysis endpoint not implemented yet" },
        { status: 404 },
      ),
    );

    const { result } = renderHook(() => useUpload());

    await act(async () => {
      await result.current.upload(file);
      await vi.advanceTimersByTimeAsync(3000);
    });

    expect(result.current.status).toBe("Dang tinh diem va trich xuat dac trung...");
    expect(result.current.currentStep).toBe(2);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });

    expect(globalThis.fetch).toHaveBeenNthCalledWith(
      4,
      `${API_BASE_URL}/api/cv/analysis-2`,
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    );
    expect(result.current.status).toBe("Hoan tat phan tich CV.");
    expect(result.current.currentStep).toBe(4);
    expect(result.current.result).toEqual({
      analysis_id: "analysis-2",
      status: "done",
    });
  });

  it("sets an error after 20 processing polls and stops polling", async () => {
    const file = new File(["resume"], "resume.pdf", { type: "application/pdf" });
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({ analysis_id: "analysis-timeout", status: "processing" }),
    );
    for (let pollIndex = 0; pollIndex < 20; pollIndex += 1) {
      globalThis.fetch.mockResolvedValueOnce(
        await jsonResponse({
          status: "processing",
          current_step: 1,
          step_label: "Dang xu ly CV...",
          error_message: null,
        }),
      );
    }

    const { result } = renderHook(() => useUpload());

    await act(async () => {
      await result.current.upload(file);
    });

    for (let pollIndex = 0; pollIndex < 20; pollIndex += 1) {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(3000);
      });
    }

    expect(result.current.error).toBe(
      "Qua thoi gian xu ly CV. Vui long thu lai.",
    );
    expect(result.current.result).toBeNull();
    expect(globalThis.fetch).toHaveBeenCalledTimes(21);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });

    expect(globalThis.fetch).toHaveBeenCalledTimes(21);
  });

  it("uses the server error_message when status polling returns error", async () => {
    const file = new File(["resume"], "resume.pdf", { type: "application/pdf" });
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({ analysis_id: "analysis-error", status: "processing" }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({
        status: "error",
        current_step: 1,
        step_label: "Khong the xu ly CV.",
        error_message: "File scan khong co text.",
      }),
    );

    const { result } = renderHook(() => useUpload());

    await act(async () => {
      await result.current.upload(file);
      await vi.advanceTimersByTimeAsync(3000);
    });

    expect(result.current.status).toBe("Khong the xu ly CV.");
    expect(result.current.error).toBe("File scan khong co text.");

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });

    expect(globalThis.fetch).toHaveBeenCalledTimes(2);
  });

  it("retries by uploading the saved file and jd_text without selecting a new file", async () => {
    const file = new File(["resume"], "resume.pdf", { type: "application/pdf" });
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({ analysis_id: "analysis-first", status: "processing" }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({
        status: "error",
        current_step: 1,
        step_label: "Khong the xu ly CV.",
        error_message: "Pipeline failed.",
      }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({ analysis_id: "analysis-retry", status: "processing" }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({
        status: "processing",
        current_step: 1,
        step_label: "Dang trich xuat text tu CV...",
        error_message: null,
      }),
    );

    const { result } = renderHook(() => useUpload());

    await act(async () => {
      await result.current.upload(file, "Backend role");
      await vi.advanceTimersByTimeAsync(3000);
    });

    expect(result.current.error).toBe("Pipeline failed.");

    await act(async () => {
      await result.current.retry();
    });

    expect(result.current.error).toBeNull();
    expect(result.current.analysisId).toBe("analysis-retry");
    expect(globalThis.fetch).toHaveBeenNthCalledWith(
      3,
      `${API_BASE_URL}/api/cv/upload`,
      expect.objectContaining({
        method: "POST",
        body: expect.any(FormData),
      }),
    );
    const retryBody = globalThis.fetch.mock.calls[2][1].body;
    expect(retryBody.get("file")).toBe(file);
    expect(retryBody.get("jd_text")).toBe("Backend role");

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });

    expect(globalThis.fetch).toHaveBeenNthCalledWith(
      4,
      `${API_BASE_URL}/api/cv/analysis-retry/status`,
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    );
  });

  it("returns null and keeps retry available when a retry upload fails", async () => {
    const file = new File(["resume"], "resume.pdf", { type: "application/pdf" });
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({ analysis_id: "analysis-first", status: "processing" }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({
        status: "error",
        current_step: 1,
        step_label: "Khong the xu ly CV.",
        error_message: "Pipeline failed.",
      }),
    );
    globalThis.fetch.mockResolvedValueOnce(
      await jsonResponse({ detail: "Upload failed" }, { status: 400 }),
    );

    const { result } = renderHook(() => useUpload());

    await act(async () => {
      await result.current.upload(file, "Backend role");
      await vi.advanceTimersByTimeAsync(3000);
    });

    let retryResult;
    await act(async () => {
      retryResult = await result.current.retry();
    });

    expect(retryResult).toBeNull();
    expect(result.current.error).toBe("Khong the upload CV.");
    expect(result.current.analysisId).toBe("analysis-first");
    expect(globalThis.fetch).toHaveBeenCalledTimes(3);
  });
});
