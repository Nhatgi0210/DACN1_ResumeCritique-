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

    fireEvent.change(screen.getByLabelText(/chon file cv/i), {
      target: { files: [file] },
    });
    fireEvent.change(screen.getByLabelText(/paste job description/i), {
      target: { value: "Backend intern role" },
    });

    expect(screen.getByText("resume.pdf")).toBeInTheDocument();
    expect(screen.getByText("6 B")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /phan tich cv/i }));

    await waitFor(() => {
      expect(upload).toHaveBeenCalledWith(file, "Backend intern role");
    });
    await waitFor(() => {
      expect(window.location.pathname).toBe("/processing/analysis-1");
    });
    expect(screen.getByText(/processing analysis-1/i)).toBeInTheDocument();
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
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "75");
    expect(screen.getByText("75%")).toBeInTheDocument();
    expect(screen.getByText("Parse")).toBeInTheDocument();
    expect(screen.getByText("Score")).toBeInTheDocument();
    expect(screen.getByText("Cluster")).toBeInTheDocument();
    expect(screen.getByText("Feedback")).toBeInTheDocument();
  });

  it("navigates to result stub JSON when processing is done", async () => {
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
    expect(screen.getByText(/"status": "done"/)).toBeInTheDocument();
    expect(screen.getByText(/"analysis_id": "analysis-3"/)).toBeInTheDocument();
  });
});
