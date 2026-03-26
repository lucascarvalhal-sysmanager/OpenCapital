import { createElement, FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AVAILABLE_COLORS, AVAILABLE_ICONS, resolveIcon } from "@/lib/agent-icons";

import type { AdminAgent } from "./types";

type AgentFormData = {
  name: string;
  slug: string;
  tagline: string;
  description: string;
  features: string;
  ctaText: string;
  icon: string;
  color: string;
  status: "active" | "inactive";
  runtimeEndpoint: string;
};

type AgentFormDialogProps = {
  open: boolean;
  mode: "create" | "edit";
  initialAgent?: AdminAgent | null;
  isSaving?: boolean;
  onClose: () => void;
  onSubmit: (data: AgentFormData) => Promise<void> | void;
};

const EMPTY_FORM: AgentFormData = {
  name: "",
  slug: "",
  tagline: "",
  description: "",
  features: "",
  ctaText: "Iniciar conversa",
  icon: "bot",
  color: "primary",
  status: "active",
  runtimeEndpoint: "",
};

function buildInitialForm(mode: "create" | "edit", agent?: AdminAgent | null): AgentFormData {
  if (mode === "edit" && agent) {
    return {
      name: agent.name,
      slug: agent.slug,
      tagline: agent.tagline,
      description: agent.description,
      features: agent.features.join(", "),
      ctaText: agent.ctaText,
      icon: agent.icon || "bot",
      color: agent.color || "primary",
      status: agent.status,
      runtimeEndpoint: agent.runtimeEndpoint,
    };
  }
  return EMPTY_FORM;
}

export function AgentFormDialog({
  open,
  mode,
  initialAgent,
  isSaving,
  onClose,
  onSubmit,
}: AgentFormDialogProps) {
  if (!open) return null;

  return (
    <AgentFormDialogInner
      key={initialAgent?.id ?? "create"}
      mode={mode}
      initialAgent={initialAgent}
      isSaving={isSaving}
      onClose={onClose}
      onSubmit={onSubmit}
    />
  );
}

function AgentFormDialogInner({
  mode,
  initialAgent,
  isSaving,
  onClose,
  onSubmit,
}: Omit<AgentFormDialogProps, "open">) {
  const [form, setForm] = useState<AgentFormData>(() => buildInitialForm(mode, initialAgent));
  const [error, setError] = useState<string | null>(null);

  const iconPreview = form.icon === "print-and-trade" ? (
    <img src="/icons/print-and-trade/logo.svg" alt="Print & Trade Logo" className="size-6 object-contain" />
  ) : (
    createElement(resolveIcon(form.icon), {
      className: "size-5 text-primary",
    })
  );

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!form.name.trim()) {
      setError("Nome e obrigatorio");
      return;
    }
    if (!form.slug.trim()) {
      setError("Slug e obrigatorio");
      return;
    }
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(form.slug.trim())) {
      setError("Slug invalido. Use letras minusculas, numeros e hifens");
      return;
    }
    if (!form.tagline.trim()) {
      setError("Tagline e obrigatoria");
      return;
    }
    if (!form.description.trim()) {
      setError("Descricao e obrigatoria");
      return;
    }
    if (
      form.runtimeEndpoint.trim() &&
      !form.runtimeEndpoint.trim().startsWith("https://") &&
      !form.runtimeEndpoint.trim().startsWith("http://localhost")
    ) {
      setError("URL deve iniciar com https:// (ou http://localhost para dev)");
      return;
    }

    await onSubmit(form);
  }

  const title = mode === "edit" ? "Editar agente" : "Novo agente";

  function updateField(field: keyof AgentFormData, value: string) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/30 p-4">
      <div className="w-full max-w-lg rounded-lg border border-border bg-card p-4 shadow-sm max-h-[90vh] overflow-y-auto">
        <h3 className="text-h3">{title}</h3>
        <p className="mt-1 text-data text-muted-foreground">
          {mode === "edit"
            ? "Atualize os dados do agente."
            : "Preencha os dados do novo agente."}
        </p>

        <form className="mt-4 grid gap-4" onSubmit={handleSubmit}>
          <label className="flex flex-col gap-1 text-data">
            Nome
            <Input
              required
              placeholder="News IA"
              value={form.name}
              onChange={(e) => updateField("name", e.target.value)}
            />
          </label>

          <label className="flex flex-col gap-1 text-data">
            Slug
            <Input
              required
              placeholder="news-ia"
              value={form.slug}
              disabled={mode === "edit"}
              onChange={(e) => updateField("slug", e.target.value)}
            />
            <span className="text-caption text-muted-foreground">
              Identificador unico. Letras minusculas, numeros e hifens.
            </span>
          </label>

          <label className="flex flex-col gap-1 text-data">
            Tagline
            <Input
              required
              placeholder="Analise automatica de noticias financeiras"
              value={form.tagline}
              onChange={(e) => updateField("tagline", e.target.value)}
            />
          </label>

          <label className="flex flex-col gap-1 text-data">
            Descricao
            <textarea
              required
              className="min-h-[80px] rounded-md border border-input bg-background px-3 py-2 text-data"
              placeholder="Descricao completa do agente..."
              value={form.description}
              onChange={(e) => updateField("description", e.target.value)}
            />
          </label>

          <label className="flex flex-col gap-1 text-data">
            Features (separadas por virgula)
            <Input
              placeholder="Analise de sentimento, Resumo automatico"
              value={form.features}
              onChange={(e) => updateField("features", e.target.value)}
            />
          </label>

          <label className="flex flex-col gap-1 text-data">
            Texto do CTA
            <Input
              placeholder="Iniciar conversa"
              value={form.ctaText}
              onChange={(e) => updateField("ctaText", e.target.value)}
            />
          </label>

          <label className="flex flex-col gap-1 text-data">
            Icone
            <div className="flex items-center gap-3">
              <select
                className="h-9 flex-1 rounded-md border border-input bg-background px-3 text-data"
                value={form.icon}
                onChange={(e) => updateField("icon", e.target.value)}
              >
                {AVAILABLE_ICONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
              <div className="flex size-9 items-center justify-center rounded-lg bg-muted">
                {iconPreview}
              </div>
            </div>
          </label>

          <label className="flex flex-col gap-1 text-data">
            Cor
            <div className="flex items-center gap-3">
              <select
                className="h-9 flex-1 rounded-md border border-input bg-background px-3 text-data"
                value={form.color}
                onChange={(e) => updateField("color", e.target.value)}
              >
                {AVAILABLE_COLORS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
              <div
                className={`size-9 rounded-lg ${AVAILABLE_COLORS.find((c) => c.value === form.color)?.preview ?? "bg-primary"}`}
              />
            </div>
          </label>

          <label className="flex flex-col gap-1 text-data">
            Status
            <select
              className="h-9 rounded-md border border-input bg-background px-3 text-data"
              value={form.status}
              onChange={(e) => updateField("status", e.target.value)}
            >
              <option value="active">Ativo</option>
              <option value="inactive">Inativo</option>
            </select>
          </label>

          <label className="flex flex-col gap-1 text-data">
            URL do endpoint (opcional)
            <Input
              placeholder="https://runtime.example.com"
              value={form.runtimeEndpoint}
              onChange={(e) => updateField("runtimeEndpoint", e.target.value)}
            />
            <span className="text-caption text-muted-foreground">
              Deixe vazio se o agente ainda nao esta disponivel.
            </span>
          </label>

          {error ? <p className="text-data text-destructive">{error}</p> : null}

          <div className="flex justify-end gap-2">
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
