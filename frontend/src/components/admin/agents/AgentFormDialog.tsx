import { FormEvent, useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import type {
  AdminAgent,
  AdminAgentPayload,
  AgentMarket,
  AgentStatus,
  InteractionMode,
  ResultMode,
  TransportMode,
} from "./types";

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
  runtimeEndpoint: "",
  appName: null,
  interactionMode: "conversation",
  transportMode: "request_response",
  resultMode: "markdown",
  rendererKey: null,
  supportsSession: true,
  inputSchema: null,
  config: {},
};

function deriveFormState(mode: "create" | "edit", initialAgent?: AdminAgent | null): AdminAgentPayload {
  if (mode === "edit" && initialAgent) {
    return {
      name: initialAgent.name ?? "",
      description: initialAgent.description ?? "",
      type: initialAgent.type ?? "",
      markets: initialAgent.markets ?? ["B3"],
      status: initialAgent.status ?? "active",
      runtimeEndpoint: initialAgent.runtimeEndpoint ?? "",
      appName: initialAgent.appName ?? null,
      interactionMode: initialAgent.interactionMode ?? "conversation",
      transportMode: initialAgent.transportMode ?? "request_response",
      resultMode: initialAgent.resultMode ?? "markdown",
      rendererKey: initialAgent.rendererKey ?? null,
      supportsSession: initialAgent.supportsSession ?? true,
      inputSchema: initialAgent.inputSchema ?? null,
      config: initialAgent.config ?? {},
    };
  }
  return DEFAULT_PAYLOAD;
}

export function AgentFormDialog({ open, mode, initialAgent, isSaving, onClose, onSubmit }: AgentFormDialogProps) {
  const [form, setForm] = useState<AdminAgentPayload>(() => deriveFormState(mode, initialAgent));
  const [configText, setConfigText] = useState(() =>
    mode === "edit" && initialAgent ? JSON.stringify(initialAgent.config ?? {}, null, 2) : "{}"
  );
  const [inputSchemaText, setInputSchemaText] = useState(() =>
    mode === "edit" && initialAgent?.inputSchema ? JSON.stringify(initialAgent.inputSchema, null, 2) : ""
  );
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    const derived = deriveFormState(mode, initialAgent);
    setForm(derived);
    setConfigText(mode === "edit" && initialAgent ? JSON.stringify(initialAgent.config ?? {}, null, 2) : "{}");
    setInputSchemaText(mode === "edit" && initialAgent?.inputSchema ? JSON.stringify(initialAgent.inputSchema, null, 2) : "");
    setError(null);
  }, [open, mode, initialAgent]);

  const title = useMemo(() => (mode === "edit" ? "Editar agente" : "Novo agente"), [mode]);

  const isAction = form.interactionMode === "action";

  // When switching to action mode, enforce constraints
  function handleInteractionModeChange(value: InteractionMode) {
    setForm((prev) => ({
      ...prev,
      interactionMode: value,
      ...(value === "action"
        ? { transportMode: "request_response" as TransportMode, supportsSession: false }
        : {}),
    }));
  }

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

    let parsedInputSchema: Record<string, unknown> | null = null;
    if (inputSchemaText.trim()) {
      try {
        parsedInputSchema = JSON.parse(inputSchemaText);
        if (typeof parsedInputSchema !== "object" || Array.isArray(parsedInputSchema) || parsedInputSchema === null) {
          throw new Error("input_schema deve ser um objeto JSON");
        }
      } catch {
        setError("Input Schema invalido. Use JSON valido.");
        return;
      }
    }

    await onSubmit({ ...form, config: parsedConfig, inputSchema: parsedInputSchema });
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
      <div className="w-full max-w-2xl rounded-lg border border-border bg-card p-4 shadow-sm max-h-[90vh] overflow-y-auto">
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
            placeholder="Runtime endpoint"
            value={form.runtimeEndpoint}
            onChange={(event) => setForm((prev) => ({ ...prev, runtimeEndpoint: event.target.value }))}
          />
          <Input
            placeholder="App name ADK (opcional, auto-detectado)"
            value={form.appName ?? ""}
            onChange={(event) =>
              setForm((prev) => ({ ...prev, appName: event.target.value || null }))
            }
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

          <label className="flex flex-col gap-1 text-data">
            Modo de interacao
            <select
              className="h-9 rounded-md border border-input bg-background px-3 text-data"
              value={form.interactionMode}
              onChange={(event) => handleInteractionModeChange(event.target.value as InteractionMode)}
            >
              <option value="conversation">conversation</option>
              <option value="action">action</option>
            </select>
          </label>

          <label className="flex flex-col gap-1 text-data">
            Modo de transporte
            <select
              className="h-9 rounded-md border border-input bg-background px-3 text-data"
              value={form.transportMode}
              disabled={isAction}
              onChange={(event) => setForm((prev) => ({ ...prev, transportMode: event.target.value as TransportMode }))}
            >
              <option value="request_response">request_response</option>
              <option value="stream">stream</option>
            </select>
          </label>

          <label className="flex flex-col gap-1 text-data">
            Modo de resultado
            <select
              className="h-9 rounded-md border border-input bg-background px-3 text-data"
              value={form.resultMode}
              onChange={(event) => setForm((prev) => ({ ...prev, resultMode: event.target.value as ResultMode }))}
            >
              <option value="markdown">markdown</option>
              <option value="structured_json">structured_json</option>
            </select>
          </label>

          {form.resultMode === "structured_json" ? (
            <Input
              placeholder="Renderer key (opcional)"
              value={form.rendererKey ?? ""}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, rendererKey: event.target.value || null }))
              }
            />
          ) : null}

          {!isAction ? (
            <label className="flex items-center gap-2 text-data md:col-span-2">
              <input
                type="checkbox"
                checked={form.supportsSession}
                onChange={(event) => setForm((prev) => ({ ...prev, supportsSession: event.target.checked }))}
              />
              Suporta sessao (historico conversacional)
            </label>
          ) : null}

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
            Input Schema (JSON, opcional)
            <textarea
              className="min-h-20 rounded-md border border-input bg-background px-3 py-2 text-data"
              placeholder='{"type": "object", "properties": {...}}'
              value={inputSchemaText}
              onChange={(event) => setInputSchemaText(event.target.value)}
            />
          </label>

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
