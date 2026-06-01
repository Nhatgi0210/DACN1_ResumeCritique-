import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import { useUpload } from "./hooks/useUpload";

vi.mock("./hooks/useUpload", () => ({
  useUpload: vi.fn(),
}));

describe("TICKET-06 upload flow", () => {
  beforeEach(() => {
    window.history.pushState({}, "", "/");
    useUpload.mockReset();
  });

  it("uploads the selected CV with optional JD text and navigates to processing", async () => {
    const upload = vi.fn().mockResolvedValue("analysis-1");
    useUpload.mockReturnValue({
      upload,
      status: "idle",
      currentStep: 0,
      analysisId: null,
      result: null,
      error: null,
      retry: vi.fn(),
    });
    const file = new File(["resume"], "resume.pdf", {
      type: "application/pdf",
    });

    render(<App />);

    fireEvent.change(screen.getByLabelText(/chọn file cv/i), {
      target: { files: [file] },
    });
    fireEvent.change(screen.getByLabelText(/paste job description/i), {
      target: { value: "Backend intern role" },
    });

    expect(screen.getByText("resume.pdf")).toBeInTheDocument();
    expect(screen.getByText("6 B")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /phân tích cv/i }));

    await waitFor(() => {
      expect(upload).toHaveBeenCalledWith(file, "Backend intern role");
    });
    await waitFor(() => {
      expect(window.location.pathname).toBe("/processing/analysis-1");
    });
    expect(screen.getByText("Đang xử lý...")).toBeInTheDocument();
  });

  it("renders a four-step processing progress bar from currentStep and server label", () => {
    useUpload.mockReturnValue({
      upload: vi.fn(),
      status: "Dang phan cum va phan loai CV...",
      currentStep: 3,
      analysisId: "analysis-2",
      result: null,
      error: null,
      retry: vi.fn(),
    });
    window.history.pushState({}, "", "/processing/analysis-2");

    render(<App />);

    expect(screen.getByText("Dang phan cum va phan loai CV...")).toBeInTheDocument();
    expect(screen.getByText("Tiến độ")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "75");
    expect(screen.getByText("75%")).toBeInTheDocument();
    expect(screen.getByText("Parse")).toBeInTheDocument();
    expect(screen.getByText("Score")).toBeInTheDocument();
    expect(screen.getByText("Cluster")).toBeInTheDocument();
    expect(screen.getByText("Feedback")).toBeInTheDocument();
  });

  it("maps processing currentStep 1 to 25% progress", () => {
    useUpload.mockReturnValue({
      upload: vi.fn(),
      status: "Dang parse CV...",
      currentStep: 1,
      analysisId: "analysis-step-1",
      result: null,
      error: null,
      retry: vi.fn(),
    });
    window.history.pushState({}, "", "/processing/analysis-step-1");

    render(<App />);

    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "25");
    expect(screen.getByText("25%")).toBeInTheDocument();
  });

  it("maps processing currentStep 2 to 50% progress", () => {
    useUpload.mockReturnValue({
      upload: vi.fn(),
      status: "Dang cham diem CV...",
      currentStep: 2,
      analysisId: "analysis-step-2",
      result: null,
      error: null,
      retry: vi.fn(),
    });
    window.history.pushState({}, "", "/processing/analysis-step-2");

    render(<App />);

    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "50");
    expect(screen.getByText("50%")).toBeInTheDocument();
  });

  it("navigates to result page when processing is done", async () => {
    useUpload.mockReturnValue({
      upload: vi.fn(),
      status: "Hoan tat phan tich CV.",
      currentStep: 4,
      analysisId: "analysis-3",
      result: { status: "done", analysis_id: "analysis-3" },
      error: null,
      retry: vi.fn(),
    });
    window.history.pushState({}, "", "/processing/analysis-3");

    render(<App />);

    await waitFor(() => {
      expect(window.location.pathname).toBe("/result/analysis-3");
    });
    expect(screen.getByText("Kết quả phân tích CV")).toBeInTheDocument();
    expect(screen.getByText(/analysis-3/)).toBeInTheDocument();
  });

  it("shows a toast-style error with retry action on processing failure", () => {
    const retry = vi.fn();
    useUpload.mockReturnValue({
      upload: vi.fn(),
      status: "Khong the xu ly CV.",
      currentStep: 1,
      analysisId: "analysis-error",
      result: null,
      error: "Pipeline failed.",
      retry,
    });
    window.history.pushState({}, "", "/processing/analysis-error");

    render(<App />);

    expect(screen.getByRole("alert")).toHaveTextContent("Pipeline failed.");
    fireEvent.click(screen.getByRole("button", { name: /thử lại/i }));
    expect(retry).toHaveBeenCalledTimes(1);
  });

  it("covers the VS-1 upload to processing to result flow", async () => {
    const upload = vi.fn().mockResolvedValue("analysis-smoke");
    const uploadState = {
      upload,
      status: "idle",
      currentStep: 0,
      analysisId: null,
      result: null,
      error: null,
      retry: vi.fn(),
    };
    useUpload.mockImplementation(() => uploadState);
    const file = new File(["resume"], "resume.pdf", {
      type: "application/pdf",
    });

    const { rerender } = render(<App />);

    fireEvent.change(screen.getByLabelText(/chọn file cv/i), {
      target: { files: [file] },
    });
    fireEvent.click(screen.getByRole("button", { name: /phân tích cv/i }));

    await waitFor(() => {
      expect(window.location.pathname).toBe("/processing/analysis-smoke");
    });

    uploadState.status = "Dang tao feedback...";
    uploadState.currentStep = 4;
    uploadState.analysisId = "analysis-smoke";
    rerender(<App />);

    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "100");

    uploadState.result = { status: "done", analysis_id: "analysis-smoke" };
    rerender(<App />);

    await waitFor(() => {
      expect(window.location.pathname).toBe("/result/analysis-smoke");
    });
    expect(screen.getByText("Kết quả phân tích CV")).toBeInTheDocument();
    expect(screen.getByText(/analysis-smoke/)).toBeInTheDocument();
  });
});
