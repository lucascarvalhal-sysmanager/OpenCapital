"use client";

import { useState, useCallback } from "react";
import dynamic from "next/dynamic";
import { Loader2, Plus } from "lucide-react";

import { apiRequest } from "@/lib/api-client";
import { Button } from "@/components/ui/button";

const PluggyConnect = dynamic(
  () => import("react-pluggy-connect").then((mod) => mod.PluggyConnect),
  { ssr: false },
);

type Props = {
  onItemConnected: () => void;
};

export function PluggyConnectButton({ onItemConnected }: Props) {
  const [connectToken, setConnectToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleOpen = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<{ accessToken: string }>(
        "/api/v1/pluggy/connect-token",
        { method: "POST", body: {} },
      );
      setConnectToken(data.accessToken);
    } catch {
      setError("Erro ao iniciar conexao. Tente novamente.");
    } finally {
      setLoading(false);
    }
  }, []);

  const handleSuccess = useCallback(
    async (data: { item: { id: string } }) => {
      setConnectToken(null);
      try {
        await apiRequest("/api/v1/pluggy/items", {
          method: "POST",
          body: { itemId: data.item.id },
        });
        onItemConnected();
      } catch {
        setError("Conexao realizada, mas houve erro ao registrar. Tente novamente.");
      }
    },
    [onItemConnected],
  );

  const handleError = useCallback((err: { message: string }) => {
    setConnectToken(null);
    setError(err?.message || "Erro ao conectar instituicao.");
  }, []);

  const handleClose = useCallback(() => {
    setConnectToken(null);
  }, []);

  return (
    <>
      <Button onClick={handleOpen} disabled={loading}>
        {loading ? (
          <Loader2 className="size-4 animate-spin" data-icon="inline-start" />
        ) : (
          <Plus className="size-4" data-icon="inline-start" />
        )}
        Conectar instituicao
      </Button>

      {error && (
        <p className="mt-2 text-sm text-destructive">{error}</p>
      )}

      {connectToken && (
        <PluggyConnect
          connectToken={connectToken}
          includeSandbox={process.env.NODE_ENV === "development"}
          onSuccess={handleSuccess}
          onError={handleError}
          onClose={handleClose}
        />
      )}
    </>
  );
}
