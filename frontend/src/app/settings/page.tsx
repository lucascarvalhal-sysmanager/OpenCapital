"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  getPrivacyExportDownload,
  getPrivacyStatus,
  requestPrivacyDeletion,
  requestPrivacyExport,
  type PrivacyRequest,
} from "@/lib/auth";

export default function SettingsPage() {
  const [requests, setRequests] = useState<PrivacyRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState<"export" | "delete" | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refreshRequests = useCallback(async (): Promise<void> => {
    const data = await getPrivacyStatus();
    setRequests(data);
  }, []);

  useEffect(() => {
    async function load(): Promise<void> {
      try {
        await refreshRequests();
      } catch (err) {
        const message = err instanceof Error ? err.message : "Falha ao carregar status de privacidade";
        setError(message);
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [refreshRequests]);

  const latestExport = useMemo(
    () => requests.find((item) => item.type === "export"),
    [requests]
  );
  const latestDeletion = useMemo(
    () => requests.find((item) => item.type === "deletion"),
    [requests]
  );

  async function onRequestExport(): Promise<void> {
    setBusyAction("export");
    setError(null);
    setMessage(null);
    try {
      const result = await requestPrivacyExport();
      setMessage(
        result.status === "duplicate"
          ? "Ja existe uma exportacao em andamento."
          : "Exportacao gerada com sucesso. O download fica disponivel por tempo limitado."
      );
      await refreshRequests();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Falha ao solicitar exportacao";
      setError(message);
    } finally {
      setBusyAction(null);
    }
  }

  async function onRequestDeletion(): Promise<void> {
    setBusyAction("delete");
    setError(null);
    setMessage(null);
    try {
      const result = await requestPrivacyDeletion();
      setMessage(
        `Solicitacao registrada. Prazo previsto: ${new Date(result.processingDeadline).toLocaleString("pt-BR")}.`
      );
      await refreshRequests();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Falha ao solicitar exclusao";
      setError(message);
    } finally {
      setBusyAction(null);
    }
  }

  async function onDownloadExport(requestId: number): Promise<void> {
    setError(null);
    setMessage(null);
    try {
      const file = await getPrivacyExportDownload(requestId);
      const content = atob(file.contentBase64);
      const bytes = new Uint8Array(content.length);
      for (let index = 0; index < content.length; index += 1) {
        bytes[index] = content.charCodeAt(index);
      }
      const blob = new Blob([bytes], { type: file.contentType });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.fileName;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      setMessage("Download iniciado.");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Falha ao baixar exportacao";
      setError(message);
    }
  }

  return (
    <main className="mx-auto mt-10 max-w-2xl rounded-lg border border-border bg-card p-6">
      <h1 className="text-2xl font-semibold">Configuracoes</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Revise preferencias da conta, refaca seu assessment e gerencie direitos de privacidade.
      </p>

      <div className="mt-6 flex flex-wrap gap-2">
        <Button asChild variant="outline">
          <Link href="/assessment">Refazer assessment</Link>
        </Button>
      </div>

      <section className="mt-8 rounded border border-border p-4">
        <h2 className="text-lg font-semibold">Privacidade e LGPD</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          Voce pode solicitar exportacao dos seus dados e pedir exclusao da conta.
        </p>

        <div className="mt-4 flex flex-wrap gap-2">
          <Button onClick={() => void onRequestExport()} disabled={busyAction !== null}>
            {busyAction === "export" ? "Solicitando exportacao..." : "Exportar meus dados"}
          </Button>
          <Button
            variant="destructive"
            onClick={() => void onRequestDeletion()}
            disabled={busyAction !== null}
          >
            {busyAction === "delete"
              ? "Solicitando exclusao..."
              : "Solicitar exclusao dos meus dados"}
          </Button>
        </div>

        {loading ? <p className="mt-3 text-sm text-muted-foreground">Carregando status...</p> : null}
        {message ? (
          <p role="status" className="mt-3 text-sm text-muted-foreground">
            {message}
          </p>
        ) : null}
        {error ? (
          <p role="alert" className="mt-3 text-sm text-destructive">
            {error}
          </p>
        ) : null}

        <div className="mt-4 space-y-3 text-sm">
          <div>
            <p className="font-medium">Ultima exportacao</p>
            {latestExport ? (
              <p className="text-muted-foreground">
                Status: {latestExport.status} | Expira em:{" "}
                {latestExport.expiresAt
                  ? new Date(latestExport.expiresAt).toLocaleString("pt-BR")
                  : "-"}
              </p>
            ) : (
              <p className="text-muted-foreground">Nenhuma solicitacao de exportacao ainda.</p>
            )}
            {latestExport?.downloadAvailable ? (
              <Button
                variant="secondary"
                className="mt-2"
                onClick={() => void onDownloadExport(latestExport.id)}
              >
                Baixar exportacao
              </Button>
            ) : null}
          </div>

          <div>
            <p className="font-medium">Ultima solicitacao de exclusao</p>
            {latestDeletion ? (
              <p className="text-muted-foreground">
                Status: {latestDeletion.status} | Solicitada em:{" "}
                {new Date(latestDeletion.requestedAt).toLocaleString("pt-BR")}
              </p>
            ) : (
              <p className="text-muted-foreground">Nenhuma solicitacao de exclusao ainda.</p>
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
