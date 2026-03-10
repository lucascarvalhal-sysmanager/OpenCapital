"use client";

import { useCallback, useEffect, useState } from "react";
import { ChevronDown, Clock } from "lucide-react";

import { Button } from "@/components/ui/button";
import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";

import type { FlowFeedback } from "../feedback/FlowFeedbackForm";
import { StructuredResult } from "../renderers";

import { FlowHistoryCard } from "./FlowHistoryCard";
import type { FlowHistoryItem, FlowHistoryResponse } from "./types";

type FlowHistorySectionProps = {
  slug: string;
  refreshKey?: number;
  agentColor?: string;
};

export function FlowHistorySection({ slug, refreshKey, agentColor = "text-primary" }: FlowHistorySectionProps) {
  const [items, setItems] = useState<FlowHistoryItem[]>([]);
  const [hasNext, setHasNext] = useState(false);
  const [page, setPage] = useState(1);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedItem, setSelectedItem] = useState<FlowHistoryItem | null>(null);

  const loadHistory = useCallback(
    async (pageNum: number, append: boolean) => {
      setIsLoading(true);
      try {
        const data = await apiRequest<FlowHistoryResponse>(
          `/api/v1/agents/${slug}/results?page=${pageNum}&page_size=5`,
        );
        if (append) {
          setItems((prev) => [...prev, ...data.items]);
        } else {
          setItems(data.items);
        }
        setHasNext(data.has_next);
        setPage(pageNum);
      } catch {
        // silently ignore — history is non-critical
      } finally {
        setIsLoading(false);
      }
    },
    [slug],
  );

  useEffect(() => {
    void loadHistory(1, false);
  }, [loadHistory, refreshKey]);

  function handleLoadMore() {
    void loadHistory(page + 1, true);
  }

  function handleFeedbackSubmit(resultId: string, feedback: FlowFeedback) {
    setItems((prev) =>
      prev.map((item) =>
        item.id === resultId ? { ...item, feedback } : item,
      ),
    );
    // Also update selectedItem so the modal reflects the change
    setSelectedItem((prev) =>
      prev && prev.id === resultId ? { ...prev, feedback } : prev,
    );
  }

  if (items.length === 0 && !isLoading) return null;

  const accentBg = agentColor.replace("text-", "bg-");

  return (
    <div className="space-y-4">
      {/* Section header */}
      <div className="flex items-center gap-3">
        <div className={cn("flex size-7 items-center justify-center rounded-lg", accentBg + "/10")}>
          <Clock className={cn("size-3.5", agentColor)} />
        </div>
        <div className="flex items-center gap-2">
          <h3 className="text-data font-semibold text-foreground">Historico</h3>
          <span className="rounded-full bg-muted px-2 py-0.5 text-[10px] font-medium tabular-nums text-muted-foreground">
            {items.length}{hasNext ? "+" : ""}
          </span>
        </div>
        <div className={cn("h-px flex-1", accentBg + "/15")} />
      </div>

      {/* History cards */}
      <div className="grid gap-1.5">
        {items.map((item: FlowHistoryItem) => (
          <FlowHistoryCard
            key={item.id}
            item={item}
            isSelected={selectedItem?.id === item.id}
            agentColor={agentColor}
            onClick={() => setSelectedItem(item)}
          />
        ))}
      </div>

      {hasNext && (
        <div className="flex justify-center">
          <Button
            variant="ghost"
            size="sm"
            onClick={handleLoadMore}
            disabled={isLoading}
            className="text-muted-foreground"
          >
            <ChevronDown className="mr-1 size-3.5" />
            Carregar mais
          </Button>
        </div>
      )}

      {/* Render selected item's trade card with dialog auto-opened */}
      {selectedItem && selectedItem.resultKind === "structured_json" && selectedItem.resultData && (
        <div className="hidden">
          <StructuredResult
            key={selectedItem.id}
            kind={selectedItem.resultKind}
            data={selectedItem.resultData}
            rendererKey={selectedItem.rendererKey}
            imageUrl={selectedItem.imageUrl}
            defaultOpen
            onClose={() => setSelectedItem(null)}
            resultId={selectedItem.id}
            slug={slug}
            existingFeedback={selectedItem.feedback}
            onFeedbackSubmit={handleFeedbackSubmit}
          />
        </div>
      )}
    </div>
  );
}
