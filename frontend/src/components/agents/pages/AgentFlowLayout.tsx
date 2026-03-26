"use client";

import { type FormEvent, type ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, Check, ImagePlus, Loader2, Send, Upload, X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useAgentFlow } from "@/hooks/use-agent-flow";
import type { AgentCatalogEntry } from "@/lib/agent-catalog";
import { cn } from "@/lib/utils";

import { ChatMarkdown } from "../ChatMarkdown";
import { FlowHistorySection } from "../history/FlowHistorySection";
import { StructuredResult } from "../renderers";

type AgentFlowLayoutProps = {
  agent: AgentCatalogEntry;
  children?: ReactNode;
};

const PROCESSING_STAGES = [
  { label: "Enviando arquivo", durationMs: 4000 },
  { label: "Extraindo dados", durationMs: 2500 },
  { label: "Analisando contexto", durationMs: 5000 },
  { label: "Determinando a melhor posicao", durationMs: 3000 },
  { label: "Preparando relatorio", durationMs: 2500 },
];

function ProcessingDialog({ agentName }: { agentName: string }) {
  const [activeStage, setActiveStage] = useState(0);

  useEffect(() => {
    let cancelled = false;
    let timeout: ReturnType<typeof setTimeout>;

    function scheduleNext(current: number) {
      if (cancelled || current >= PROCESSING_STAGES.length - 1) return;
      timeout = setTimeout(() => {
        if (cancelled) return;
        setActiveStage(current + 1);
        scheduleNext(current + 1);
      }, PROCESSING_STAGES[current].durationMs);
    }

    scheduleNext(0);

    return () => {
      cancelled = true;
      clearTimeout(timeout);
    };
  }, []);

  return (
    <Dialog open>
      <DialogContent className="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle className="text-center">{agentName}</DialogTitle>
        </DialogHeader>
        <div className="space-y-3 py-4">
          {PROCESSING_STAGES.map((stage, i) => {
            const isDone = i < activeStage;
            const isActive = i === activeStage;
            const isPending = i > activeStage;

            return (
              <div
                key={stage.label}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 transition-all",
                  isActive && "bg-primary/5",
                  isPending && "opacity-40",
                )}
              >
                {isDone ? (
                  <Check className="size-4 shrink-0 text-profit" />
                ) : isActive ? (
                  <Loader2 className="size-4 shrink-0 animate-spin text-primary" />
                ) : (
                  <div className="size-4 shrink-0 rounded-full border border-muted-foreground/30" />
                )}
                <span
                  className={cn(
                    "text-data",
                    isDone && "text-muted-foreground",
                    isActive && "font-medium text-foreground",
                    isPending && "text-muted-foreground",
                  )}
                >
                  {stage.label}
                </span>
              </div>
            );
          })}
        </div>
      </DialogContent>
    </Dialog>
  );
}

export function AgentFlowLayout({ agent }: AgentFlowLayoutProps) {
  const { result, isLoading, error, run, reset } = useAgentFlow(agent.slug);
  const [input, setInput] = useState("");
  const [imageBase64, setImageBase64] = useState<string | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [historyRefreshKey, setHistoryRefreshKey] = useState(0);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const Icon = agent.Icon;
  const colors = agent.colorClasses;

  const handleImageSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;

      const reader = new FileReader();
      reader.onload = () => {
        const dataUrl = reader.result as string;
        setImagePreview(dataUrl);
        const base64 = dataUrl.split(",")[1] ?? "";
        setImageBase64(base64);

        if (agent.imageOnly) {
          void run("Analisar", base64);
        }
      };
      reader.readAsDataURL(file);
      e.target.value = "";
    },
    [agent.imageOnly, run],
  );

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
    setHistoryRefreshKey((k) => k + 1);
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-4xl flex-col gap-6 px-6 py-6">
      {/* Header */}
      <header className="flex items-center gap-4">
        {agent.slug === "print-and-trade" ? (
          <img 
            src="/icons/print-and-trade/logo.svg" 
            alt={agent.name} 
            className="size-14 shrink-0" 
            width={56}
            height={56}
          />
        ) : (
          <div className={`flex size-12 shrink-0 items-center justify-center rounded-xl ${colors.bg}`}>
            <Icon className={`size-6 ${colors.text}`} />
          </div>
        )}
        <div className="min-w-0 flex-1">
          <h1 className="text-h2 font-bold leading-tight">{agent.name}</h1>
          <p className="mt-0.5 text-data text-muted-foreground">{agent.tagline}</p>
        </div>
      </header>

      {/* Features */}
      <div className="flex flex-wrap gap-2">
        {agent.features.map((feature) => (
          <Badge 
            key={feature} 
            variant="secondary" 
            className="font-normal"
            style={agent.slug === "print-and-trade" ? {
              backgroundColor: "#e3e6ea",
              color: "#82848a",
              border: "none"
            } : undefined}
          >
            {feature}
          </Badge>
        ))}
      </div>

      {/* Input: image-only mode */}
      {!result && agent.imageOnly && (
        <Card className="border border-border">
          <CardContent className="flex flex-col items-center justify-center p-6 sm:p-12">
            <div
              className="group flex w-full flex-col items-center justify-center gap-6 py-16 px-4 transition-all hover:bg-[#f8f7f9] active:bg-[#f8f7f9] active:scale-[0.98] cursor-pointer"
              style={{
                border: "2px dashed rgba(var(--muted-foreground-rgb, 100, 116, 139), 0.3)",
                borderRadius: "1.5rem",
              }}
              onClick={() => fileInputRef.current?.click()}
              aria-disabled={isLoading}
            >
              {agent.slug === "print-and-trade" ? (
                <>
                  <img 
                    src="/icons/print-and-trade/upload-arrow.svg" 
                    alt="Upload" 
                    className="w-16 sm:w-20 object-contain transition-opacity group-hover:opacity-60 group-active:opacity-60" 
                    style={{ 
                      filter: "brightness(0) saturate(100%) invert(46%) sepia(10%) saturate(1005%) hue-rotate(178deg) brightness(95%) contrast(87%)",
                      opacity: 0.3 
                    }}
                  />
                  <div 
                    className="flex items-center justify-center bg-[#2279fc] px-8 py-3.5 text-[15px] font-medium text-white transition-all hover:bg-[#2279fc]/90 active:bg-[#2279fc]/90 whitespace-nowrap" 
                    style={{ 
                      borderRadius: "0.75rem",
                      boxShadow: "0 2px 40px rgba(34, 121, 252, 0.24)"
                    }}
                  >
                    Suba o print e opere
                  </div>
                </>
              ) : (
                <>
                  <Upload className={`size-8 ${colors.text}`} />
                  <span className="text-data font-medium text-foreground">Carregar imagem</span>
                  <span className="text-caption text-muted-foreground">
                    Clique para selecionar o print do grafico
                  </span>
                </>
              )}
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleImageSelect}
            />
            {error && (
              <div className="mt-4 flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3">
                <AlertCircle className="size-4 shrink-0 text-destructive" />
                <p className="text-data text-destructive">{error}</p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Input: standard form */}
      {!result && !agent.imageOnly && (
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

      {/* Processing modal */}
      {isLoading && <ProcessingDialog agentName={agent.name} />}

      {/* Result */}
      {result && !isLoading && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-caption text-muted-foreground">
              Processado em {(result.duration_ms / 1000).toFixed(1)}s
            </p>
            <Button variant="outline" onClick={handleNewAnalysis}>
              Nova analise
            </Button>
          </div>

          <FlowResultView
            kind={result.result.kind}
            data={result.result.data}
            rendererKey={result.result.renderer_key}
            imageUrl={imagePreview}
            resultId={result.result_id}
            slug={result.slug}
          />
        </div>
      )}

      {/* History */}
      {!isLoading && (
        <FlowHistorySection slug={agent.slug} refreshKey={historyRefreshKey} agentColor={colors.text} />
      )}
    </div>
  );
}

function FlowResultView({
  kind,
  data,
  rendererKey,
  imageUrl,
  resultId,
  slug,
}: {
  kind: string;
  data: unknown;
  rendererKey?: string | null;
  imageUrl?: string | null;
  resultId?: string | null;
  slug?: string | null;
}) {
  if (kind === "structured_json" && data) {
    return <StructuredResult kind={kind} data={data} rendererKey={rendererKey} imageUrl={imageUrl} resultId={resultId} slug={slug} />;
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
