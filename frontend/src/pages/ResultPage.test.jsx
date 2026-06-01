import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import ResultPage from "./ResultPage";

const parsedCvResult = {
  analysis_id: "analysis-raw-parse",
  status: "done",
  cv_json: {
    contact: {
      name: "Nguyen Van A",
      email: "nguyenvana@example.com",
    },
    skills: {
      languages: ["JavaScript"],
      frameworks: ["React"],
      databases: ["PostgreSQL"],
      cloud_devops: ["Docker"],
      tools: ["Git"],
      other: ["ROS"],
    },
    experience: [
      {
        title: "Frontend Intern",
        company: "Công ty ABC",
        tech_stack: ["React", "Tailwind CSS"],
        bullet_points: ["Xây dựng dashboard React"],
      },
    ],
    projects: [
      {
        name: "Hệ thống quản lý CV",
        description: "Ứng dụng phân tích CV cho sinh viên IT",
        tech_stack: ["FastAPI", "React"],
        github_url: "https://github.com/example/cv-manager",
        live_url: "https://cv.example.com",
      },
    ],
  },
};

function renderResultPage(uploadStateOverrides = {}) {
  const uploadState = {
    result: parsedCvResult,
    error: null,
    retry: vi.fn(),
    ...uploadStateOverrides,
  };

  render(
    <MemoryRouter initialEntries={["/result/analysis-raw-parse"]}>
      <Routes>
        <Route
          element={<ResultPage uploadState={uploadState} />}
          path="/result/:analysisId"
        />
      </Routes>
    </MemoryRouter>,
  );

  return uploadState;
}

describe("ResultPage", () => {
  it("renders parsed cv_json skills, experience, and projects", () => {
    renderResultPage();

    expect(screen.getByText("Nguyen Van A")).toBeInTheDocument();
    expect(screen.getByText("nguyenvana@example.com")).toBeInTheDocument();

    expect(screen.getByText("Ngôn ngữ")).toBeInTheDocument();
    expect(screen.getByText("JavaScript")).toBeInTheDocument();
    expect(screen.getByText("Frameworks")).toBeInTheDocument();
    expect(screen.getAllByText("React")).toHaveLength(3);
    expect(screen.getByText("Cơ sở dữ liệu")).toBeInTheDocument();
    expect(screen.getByText("PostgreSQL")).toBeInTheDocument();
    expect(screen.getByText("Cloud / DevOps")).toBeInTheDocument();
    expect(screen.queryByText("Cloud/DevOps")).not.toBeInTheDocument();
    expect(screen.getByText("Docker")).toBeInTheDocument();
    expect(screen.getByText("Công cụ")).toBeInTheDocument();
    expect(screen.getByText("Git")).toBeInTheDocument();
    expect(screen.getByText("Khác")).toBeInTheDocument();
    expect(screen.getByText("ROS")).toBeInTheDocument();

    expect(screen.getByText("Frontend Intern")).toBeInTheDocument();
    expect(screen.getByText("Công ty ABC")).toBeInTheDocument();
    expect(screen.getByText("Xây dựng dashboard React")).toBeInTheDocument();

    expect(screen.getByText("Hệ thống quản lý CV")).toBeInTheDocument();
    expect(
      screen.getByText("Ứng dụng phân tích CV cho sinh viên IT"),
    ).toBeInTheDocument();
    expect(screen.getByText("FastAPI")).toBeInTheDocument();
    expect(screen.queryByText(/"analysis_id"/)).not.toBeInTheDocument();
  });

  it("shows the result error state with a retry button when analysis status is error", () => {
    const retry = vi.fn();
    renderResultPage({
      result: {
        analysis_id: "analysis-error",
        status: "error",
      },
      error: null,
      retry,
    });

    expect(screen.getByRole("alert")).toHaveTextContent(
      "Không thể hiển thị kết quả phân tích CV.",
    );
    expect(
      screen.getByText("Đã xảy ra lỗi khi phân tích CV."),
    ).toBeInTheDocument();

    const retryButton = screen.getByRole("button", { name: "Thử lại" });
    fireEvent.click(retryButton);

    expect(retry).toHaveBeenCalledTimes(1);
  });

  it("shows the upload error state with a retry button when upload state has an error", () => {
    const retry = vi.fn();
    renderResultPage({
      result: null,
      error: "lỗi mạng",
      retry,
    });

    expect(screen.getByRole("alert")).toHaveTextContent(
      "Không thể hiển thị kết quả phân tích CV.",
    );
    expect(screen.getByText("lỗi mạng")).toBeInTheDocument();

    const retryButton = screen.getByRole("button", { name: "Thử lại" });
    fireEvent.click(retryButton);

    expect(retry).toHaveBeenCalledTimes(1);
  });

  it("shows score and feedback placeholder sections", () => {
    renderResultPage();

    expect(
      screen.getByRole("heading", { name: "Điểm số" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Phản hồi" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Sắp ra mắt...")).toBeInTheDocument();
    expect(
      screen.getByText("Phần phản hồi sẽ được bổ sung ở giai đoạn sau."),
    ).toBeInTheDocument();
  });
});
