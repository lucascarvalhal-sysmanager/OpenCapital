"use client";

import { useState } from "react";
import { Download, Share, X } from "lucide-react";

import { usePwaInstall } from "@/hooks/use-pwa-install";
import { cn } from "@/lib/utils";

export function PwaInstallButton({ className }: { className?: string }) {
  const { canPrompt, showIosGuide, promptInstall } = usePwaInstall();
  const [showGuide, setShowGuide] = useState(false);

  if (!canPrompt && !showIosGuide) return null;

  if (showIosGuide) {
    return (
      <>
        <button
          type="button"
          onClick={() => setShowGuide(true)}
          className={cn(
            "inline-flex items-center gap-1.5 rounded-lg border border-primary/30 bg-primary/10 px-2.5 py-1.5 text-[12px] font-medium text-primary transition-colors hover:bg-primary/15",
            className,
          )}
        >
          <Download className="size-3.5" />
          Instalar App
        </button>

        {showGuide && (
          <div className="fixed inset-0 z-[300] flex items-end justify-center sm:items-center">
            <div
              className="absolute inset-0 bg-background/80 backdrop-blur-sm"
              onClick={() => setShowGuide(false)}
            />
            <div className="relative mx-4 mb-8 w-full max-w-sm rounded-xl border border-border bg-card p-5 shadow-lg sm:mb-0">
              <button
                type="button"
                onClick={() => setShowGuide(false)}
                className="absolute right-3 top-3 text-muted-foreground/50 hover:text-foreground"
              >
                <X className="size-4" />
              </button>
              <div className="mb-3 flex size-10 items-center justify-center rounded-lg bg-primary/10">
                <Share className="size-5 text-primary" />
              </div>
              <h3 className="text-[15px] font-semibold text-foreground">
                Instalar OpenCapital
              </h3>
              <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground">
                Toque em{" "}
                <span className="inline-flex items-center gap-1 font-medium text-foreground">
                  <Share className="inline size-3" /> Compartilhar
                </span>{" "}
                e depois em{" "}
                <span className="font-medium text-foreground">
                  &quot;Adicionar a Tela de Inicio&quot;
                </span>
              </p>
            </div>
          </div>
        )}
      </>
    );
  }

  return (
    <button
      type="button"
      onClick={promptInstall}
      className={cn(
        "inline-flex items-center gap-1.5 rounded-lg border border-primary/30 bg-primary/10 px-2.5 py-1.5 text-[12px] font-medium text-primary transition-colors hover:bg-primary/15",
        className,
      )}
    >
      <Download className="size-3.5" />
      Instalar App
    </button>
  );
}
