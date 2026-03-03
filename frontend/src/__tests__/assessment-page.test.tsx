import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import AssessmentPage from "@/app/assessment/page";

const pushMock = vi.fn();
const submitAssessmentMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
  }),
}));

vi.mock("@/lib/auth", () => ({
  submitAssessment: (...args: unknown[]) => submitAssessmentMock(...args),
}));

describe("assessment page", () => {
  it("renders assessment fields", () => {
    render(<AssessmentPage />);
    expect(screen.getByRole("heading", { name: "Assessment Inicial" })).toBeInTheDocument();
    expect(screen.getByLabelText("Anos de experiencia em trading")).toBeInTheDocument();
    expect(screen.getByLabelText("Conhecimento de mercado (1-5)")).toBeInTheDocument();
    expect(screen.getByLabelText("Tolerancia a risco (1-5)")).toBeInTheDocument();
  });

  it("submits and redirects to dashboard", async () => {
    submitAssessmentMock.mockResolvedValueOnce({ level: "intermediario" });
    render(<AssessmentPage />);

    fireEvent.change(screen.getByLabelText("Anos de experiencia em trading"), {
      target: { value: "2" },
    });
    fireEvent.change(screen.getByLabelText("Conhecimento de mercado (1-5)"), {
      target: { value: "3" },
    });
    fireEvent.change(screen.getByLabelText("Tolerancia a risco (1-5)"), {
      target: { value: "4" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Finalizar assessment" }));

    await waitFor(() => {
      expect(submitAssessmentMock).toHaveBeenCalledWith(2, 3, 4);
    });
    expect(screen.getByRole("status")).toHaveTextContent("Nivel identificado: intermediario");
    await waitFor(() => {
      expect(pushMock).toHaveBeenCalledWith("/");
    }, { timeout: 3000 });
  });
});
