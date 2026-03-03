import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import SettingsPage from "@/app/settings/page";

const getPrivacyStatusMock = vi.fn();
const requestPrivacyExportMock = vi.fn();
const requestPrivacyDeletionMock = vi.fn();

vi.mock("@/lib/auth", () => ({
  getPrivacyStatus: (...args: unknown[]) => getPrivacyStatusMock(...args),
  requestPrivacyExport: (...args: unknown[]) => requestPrivacyExportMock(...args),
  requestPrivacyDeletion: (...args: unknown[]) => requestPrivacyDeletionMock(...args),
  getPrivacyExportDownload: vi.fn(),
}));

describe("settings page", () => {
  it("renders privacy section and current request status", async () => {
    getPrivacyStatusMock.mockResolvedValueOnce([
      {
        id: 10,
        type: "export",
        status: "completed",
        requestedAt: "2026-03-03T10:00:00Z",
        processedAt: "2026-03-03T10:00:10Z",
        expiresAt: "2026-03-04T10:00:00Z",
        downloadAvailable: false,
      },
    ]);

    render(<SettingsPage />);

    expect(screen.getByRole("heading", { name: "Configuracoes" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Privacidade e LGPD" })).toBeInTheDocument();

    await waitFor(() => {
      expect(getPrivacyStatusMock).toHaveBeenCalled();
      expect(screen.getByText(/Status: completed/)).toBeInTheDocument();
    });
  });

  it("requests export and deletion", async () => {
    getPrivacyStatusMock.mockResolvedValue([]);
    requestPrivacyExportMock.mockResolvedValue({
      status: "accepted",
      request: {
        id: 1,
        type: "export",
        status: "completed",
        requestedAt: "2026-03-03T10:00:00Z",
        processedAt: "2026-03-03T10:00:10Z",
        expiresAt: "2026-03-04T10:00:00Z",
        downloadAvailable: true,
      },
    });
    requestPrivacyDeletionMock.mockResolvedValue({
      status: "accepted",
      processingDeadline: "2026-03-10T10:00:00Z",
      request: {
        id: 2,
        type: "deletion",
        status: "processing",
        requestedAt: "2026-03-03T11:00:00Z",
        processedAt: null,
        expiresAt: null,
        downloadAvailable: false,
      },
    });

    render(<SettingsPage />);

    await waitFor(() => {
      expect(getPrivacyStatusMock).toHaveBeenCalled();
    });

    fireEvent.click(screen.getByRole("button", { name: "Exportar meus dados" }));
    await waitFor(() => {
      expect(requestPrivacyExportMock).toHaveBeenCalled();
    });

    fireEvent.click(screen.getByRole("button", { name: "Solicitar exclusao dos meus dados" }));
    await waitFor(() => {
      expect(requestPrivacyDeletionMock).toHaveBeenCalled();
    });
  });
});
