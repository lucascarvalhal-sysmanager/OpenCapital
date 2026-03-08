import { FormEvent, useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import type { AdminAgent, AdminAgentPayload, AgentMarket, AgentStatus } from "./types";

type AgentFormDialogProps = {
  open: boolean;
  mode: "create" | "edit";
  initialAgent?: AdminAgent | null;
  isSaving?: boolean;
  onClose: () => void;
  onSubmit: (payload: AdminAgentPayload) => Promise<void> | void;
};

const DEFAULT_PAYLOAD: AdminAgentPayload = {
  name: "",
  description: "",
  type: "",
  markets: ["B3"],
  status: "active",
  engine_endpoint: "",
  config: {},
};

export function AgentFormDialog({ open, mode, initialAgent, isSaving, onClose, onSubmit }: AgentFormDialogProps) {
  const [form, setForm] = useState<AdminAgentPayload>(DEFAULT_PAYLOAD);
  const [configText, setConfigText] = useState("{}");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;

    if (mode === "edit" && initialAgent) {
      setForm({
        name: initialAgent.name,
        description: initialAgent.description,
        type: initialAgent.type,
        markets: initialAgent.markets,
        status: initialAgent.status,
        engine_endpoint: initialAgent.engine_endpoint,
        config: initialAgent.config ?? {},
      });
      setConfigText(JSON.stringify(initialAgent.config ?? {}, null, 2));
      setError(null);
      return;
    }

    setForm(DEFAULT_PAYLOAD);
    setConfigText("{}");
    setError(null);
  }, [open, mode, initialAgent]);

  const title = useMemo(() => (mode === "edit" ? "Editar agente" : "Novo agente"), [mode]);

  if (!open) return null;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    let parsedConfig: Record<string, unknown> = {};
    try {
      parsedConfig = JSON.parse(configText || "{}");
      if (typeof parsedConfig !== "object" || Array.isArray(parsedConfig) || parsedConfig === null) {
        throw new Error("Config deve ser um objeto JSON");
      }
    } catch {
      setError("Config invalida. Use JSON valido.");
      return;
    }

    await onSubmit({ ...form, config: parsedConfig });
  }

  function toggleMarket(market: AgentMarket, checked: boolean) {
    setForm((prev) => {
      if (checked && !prev.markets.includes(market)) {
        return { ...prev, markets: [...prev.markets, market] };
      }
      if (!checked) {
        return { ...prev, markets: prev.markets.filter((item) => item !== market) };
      }
      return prev;
    });
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/30 p-4">
      <div className="w-full max-w-2xl rounded-lg border border-border bg-card p-4 shadow-sm">
        <h3 className="text-h3">{title}</h3>
        <p className="mt-1 text-data text-muted-foreground">Preencha os dados do agente do registry.</p>

        <form className="mt-4 grid gap-3 md:grid-cols-2" onSubmit={handleSubmit}>
          <Input
            required
            placeholder="Nome"
            value={form.name}
            onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))}
          />
          <Input
            required
            placeholder="Tipo"
            value={form.type}
            onChange={(event) => setForm((prev) => ({ ...prev, type: event.target.value }))}
          />
          <Input
            required
            placeholder="Engine endpoint"
            value={form.engine_endpoint}
            onChange={(event) => setForm((prev) => ({ ...prev, engine_endpoint: event.target.value }))}
          />
          <label className="flex flex-col gap-1 text-data">
            Status
            <select
              className="h-9 rounded-md border border-input bg-background px-3 text-data"
              value={form.status}
              onChange={(event) => setForm((prev) => ({ ...prev, status: event.target.value as AgentStatus }))}
            >
              <option value="active">active</option>
              <option value="inactive">inactive</option>
            </select>
          </label>

          <label className="md:col-span-2 flex flex-col gap-1 text-data">
            Descricao
            <textarea
              required
              className="min-h-24 rounded-md border border-input bg-background px-3 py-2 text-data"
              value={form.description}
              onChange={(event) => setForm((prev) => ({ ...prev, description: event.target.value }))}
            />
          </label>

          <div className="md:col-span-2 grid gap-2">
            <span className="text-data">Mercados</span>
            <label className="flex items-center gap-2 text-data">
              <input
                type="checkbox"
                checked={form.markets.includes("B3")}
                onChange={(event) => toggleMarket("B3", event.target.checked)}
              />
              B3
            </label>
            <label className="flex items-center gap-2 text-data">
              <input
                type="checkbox"
                checked={form.markets.includes("indice")}
                onChange={(event) => toggleMarket("indice", event.target.checked)}
              />
              indice
            </label>
            <label className="flex items-center gap-2 text-data">
              <input
                type="checkbox"
                checked={form.markets.includes("cripto")}
                onChange={(event) => toggleMarket("cripto", event.target.checked)}
              />
              cripto
            </label>
          </div>

          <label className="md:col-span-2 flex flex-col gap-1 text-data">
            Config (JSON)
            <textarea
              className="min-h-28 rounded-md border border-input bg-background px-3 py-2 text-data"
              value={configText}
              onChange={(event) => setConfigText(event.target.value)}
            />
          </label>

          {error ? <p className="md:col-span-2 text-data text-destructive">{error}</p> : null}

          <div className="md:col-span-2 flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={onClose}>
              Cancelar
            </Button>
            <Button type="submit" disabled={isSaving}>
              {isSaving ? "Salvando..." : "Salvar agente"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
