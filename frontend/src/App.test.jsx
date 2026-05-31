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
});
