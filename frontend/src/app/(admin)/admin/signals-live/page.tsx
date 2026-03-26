"use client";

import { useCallback, useEffect, useState } from "react";
import { BarChart3, RefreshCw } from "lucide-react";

import { AdminPageShell } from "@/components/admin/admin-page-shell";
import { LiveSignalsPanel } from "@/components/admin/signals-live/LiveSignalsPanel";
import { LiveValidationPanel } from "@/components/admin/signals-live/LiveValidationPanel";
import { apiRequest } from "@/lib/api-client";
import type { LiveSignalsResponse, ValidationResponse } from "@/components/admin/signals-live/types";

export default function SignalsLivePage() {
  const [signals, setSignals] = useState<LiveSignalsResponse | null>(null);
  const [validation, setValidation] = useState<ValidationResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"signals" | "validation">("signals");

  const loadSignals = useCallback(async () => {
    try {
      const data = await apiRequest<LiveSignalsResponse>("/api/v1/signals");
      setSignals(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao carregar sinais");
    }
  }, []);

  const loadValidation = useCallback(async () => {
    try {
      const data = await apiRequest<ValidationResponse>("/api/v1/signals/validate");
      setValidation(data);
    } catch {
      // Validation may not be available yet
    }
  }, []);

  const handleRefresh = async () => {
    setIsLoading(true);
    setError(null);
    await Promise.all([loadSignals(), loadValidation()]);
    setIsLoading(false);
  };

  useEffect(() => {
    let mounted = true;
    async function init() {
      await Promise.all([loadSignals(), loadValidation()]);
      if (mounted) setIsLoading(false);
    }
    void init();
    const interval = setInterval(() => void loadSignals(), 60_000);
    return () => { mounted = false; clearInterval(interval); };
  }, [loadSignals, loadValidation]);

  return (
    <AdminPageShell
      overline="Sinais em Tempo Real"
      title="Signals"
      titleAccent="Live"
      subtitle="Sinais em tempo real e validacao de performance para todos os ativos monitorados"
      icon={<BarChart3 className="size-5" />}
      error={error}
    >
      {/* Tab selector + refresh */}
      <div className="mb-6 flex items-center justify-between">
        <div className="flex gap-1 rounded-lg border border-border/40 bg-card/60 p-1 backdrop-blur-sm">
          <button
            onClick={() => setActiveTab("signals")}
            className={`rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${
              activeTab === "signals"
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Sinais Ativos
          </button>
          <button
            onClick={() => setActiveTab("validation")}
            className={`rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${
              activeTab === "validation"
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Validacao
          </button>
        </div>

        <button
          onClick={() => void handleRefresh()}
          disabled={isLoading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-border/40 bg-card/60 px-3 py-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground disabled:opacity-50"
        >
          <RefreshCw className={`size-3.5 ${isLoading ? "animate-spin" : ""}`} />
          Atualizar
        </button>
      </div>

      {/* Loading state */}
      {isLoading && !signals && !validation && (
        <div className="flex items-center justify-center py-20">
          <RefreshCw className="size-6 animate-spin text-primary/40" />
        </div>
      )}

      {/* Panels */}
      {activeTab === "signals" && <LiveSignalsPanel data={signals} />}
      {activeTab === "validation" && <LiveValidationPanel data={validation} />}
    </AdminPageShell>
  );
}
