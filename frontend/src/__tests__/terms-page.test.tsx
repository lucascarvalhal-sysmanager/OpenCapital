import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import TermsPage from "@/app/terms/page";

const pushMock = vi.fn();
const acceptTermsMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
  }),
}));

vi.mock("@/lib/auth", () => ({
  acceptTerms: (...args: unknown[]) => acceptTermsMock(...args),
}));

describe("terms page", () => {
  it("renders terms sections and acceptance checkboxes", () => {
    render(<TermsPage />);
    expect(screen.getByRole("heading", { name: "Aceite de Termos" })).toBeInTheDocument();
    expect(screen.getByLabelText("Li e aceito os Termos de Uso.")).toBeInTheDocument();
    expect(
      screen.getByLabelText("Li e consinto com a Politica de Privacidade (LGPD).")
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Aceitar e continuar" })).toBeInTheDocument();
  });

  it("shows validation error when checkboxes are not accepted", async () => {
    render(<TermsPage />);
    fireEvent.click(screen.getByRole("button", { name: "Aceitar e continuar" }));

    expect(
      await screen.findByText("Voce precisa aceitar os termos e a politica de privacidade.")
    ).toBeInTheDocument();
    expect(acceptTermsMock).not.toHaveBeenCalled();
  });

  it("submits accepted consent and redirects", async () => {
    acceptTermsMock.mockResolvedValueOnce(undefined);
    render(<TermsPage />);

    fireEvent.click(screen.getByLabelText("Li e aceito os Termos de Uso."));
    fireEvent.click(
      screen.getByLabelText("Li e consinto com a Politica de Privacidade (LGPD).")
    );
    fireEvent.click(screen.getByRole("button", { name: "Aceitar e continuar" }));

    await waitFor(() => {
      expect(acceptTermsMock).toHaveBeenCalledWith(true, true);
      expect(pushMock).toHaveBeenCalledWith("/");
    });
  });
});
