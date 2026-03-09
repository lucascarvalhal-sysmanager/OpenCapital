"use client";

import { type FormEvent, type ReactNode, useRef, useState } from "react";
import { AlertCircle, ImagePlus, Loader2, Send, X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useAgentFlow } from "@/hooks/use-agent-flow";
import type { AgentCatalogEntry } from "@/lib/agent-catalog";

import { ChatMarkdown } from "../ChatMarkdown";
import { StructuredResult } from "../renderers";

type AgentFlowLayoutProps = {
  agent: AgentCatalogEntry;
  children?: ReactNode;
};

export function AgentFlowLayout({ agent }: AgentFlowLayoutProps) {
  const { result, isLoading, error, run, reset } = useAgentFlow(agent.slug);
  const [input, setInput] = useState("");
  const [imageBase64, setImageBase64] = useState<string | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const Icon = agent.Icon;
  const colors = agent.colorClasses;

  function handleImageSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = reader.result as string;
      setImagePreview(dataUrl);
      const base64 = dataUrl.split(",")[1] ?? "";
      setImageBase64(base64);
    };
    reader.readAsDataURL(file);
    e.target.value = "";
  }

  function clearImage() {
    setImageBase64(null);
    setImagePreview(null);
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed && !imageBase64) return;
    void run(trimmed || "Analisar", imageBase64);
  }

  function handleNewAnalysis() {
    reset();
    setInput("");
    clearImage();
  }

  return (
    <div className="mx-auto flex h-full max-w-4xl flex-col gap-6 px-6 py-6">
      {/* Header */}
      <header className="flex items-start gap-4">
        <div className={`flex size-12 shrink-0 items-center justify-center rounded-xl ${colors.bg}`}>
          <Icon className={`size-6 ${colors.text}`} />
        </div>
        <div className="min-w-0 flex-1">
          <h1 className="text-h3 font-semibold">{agent.name}</h1>
          <p className="mt-0.5 text-data text-muted-foreground">{agent.tagline}</p>
        </div>
      </header>

      {/* Features */}
      <div className="flex flex-wrap gap-2">
        {agent.features.map((feature) => (
          <Badge key={feature} variant="secondary" className="font-normal">
            {feature}
          </Badge>
        ))}
      </div>

      {/* Input form */}
      {!result && (
        <Card className="border border-border">
          <CardContent className="pt-6">
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <textarea
                  className="w-full resize-none rounded-lg border border-border bg-background px-4 py-3 text-data placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/30"
                  rows={4}
                  placeholder={agent.inputPlaceholder}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  disabled={isLoading}
                />
              </div>

              {/* Image upload (if supported) */}
              {agent.supportsImage && (
                <div>
                  {imagePreview ? (
                    <div className="relative inline-block">
                      <img
                        src={imagePreview}
                        alt="Preview"
                        className="max-h-40 rounded-lg border border-border"
                      />
                      <Button
                        type="button"
                        variant="destructive"
                        size="icon-xs"
                        className="absolute -right-2 -top-2"
                        onClick={clearImage}
                        disabled={isLoading}
                      >
                        <X className="size-3" />
                      </Button>
                    </div>
                  ) : (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => fileInputRef.current?.click()}
                      disabled={isLoading}
                    >
                      <ImagePlus className="mr-2 size-4" />
                      Anexar imagem
                    </Button>
                  )}
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={handleImageSelect}
                  />
                </div>
              )}

              {/* Error */}
              {error && (
                <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3">
                  <AlertCircle className="size-4 shrink-0 text-destructive" />
                  <p className="text-data text-destructive">{error}</p>
                </div>
              )}

              {/* Submit */}
              <div className="flex justify-end">
                <Button type="submit" disabled={isLoading || (!input.trim() && !imageBase64)}>
                  {isLoading ? (
                    <>
                      <Loader2 className="mr-2 size-4 animate-spin" />
                      Processando...
                    </>
                  ) : (
                    <>
                      <Send className="mr-2 size-4" />
                      {agent.ctaText}
                    </>
                  )}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Loading state */}
      {isLoading && (
        <Card className="border border-border">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Loader2 className="size-8 animate-spin text-primary" />
            <p className="mt-4 text-data text-muted-foreground">Processando sua solicitacao...</p>
          </CardContent>
        </Card>
      )}

      {/* Result */}
      {result && !isLoading && (
        <div className="flex min-h-0 flex-1 flex-col gap-4">
          <Card className="min-h-0 flex-1 overflow-auto border border-border">
            <CardContent className="pt-6">
              <FlowResultView
                kind={result.result.kind}
                data={result.result.data}
                rendererKey={result.result.renderer_key}
              />
            </CardContent>
          </Card>

          <div className="flex items-center justify-between">
            <p className="text-caption text-muted-foreground">
              Processado em {result.duration_ms}ms
            </p>
            <Button variant="outline" onClick={handleNewAnalysis}>
              Nova consulta
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

function FlowResultView({
  kind,
  data,
  rendererKey,
}: {
  kind: string;
  data: unknown;
  rendererKey?: string | null;
}) {
  if (kind === "structured_json" && data) {
    return <StructuredResult kind={kind} data={data} rendererKey={rendererKey} />;
  }

  if (kind === "markdown" && typeof data === "string") {
    return <ChatMarkdown>{data}</ChatMarkdown>;
  }

  if (typeof data === "string") {
    return <ChatMarkdown>{data}</ChatMarkdown>;
  }

  return (
    <pre className="overflow-x-auto whitespace-pre-wrap text-data text-muted-foreground">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}
