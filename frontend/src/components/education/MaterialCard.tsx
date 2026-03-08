import { FileSpreadsheet, FileText, Loader2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export type EducationMaterial = {
  id: string;
  title: string;
  description: string;
  category: string;
  fileType: string;
  fileSize: number;
  traderLevel: "iniciante" | "intermediario" | "avancado";
  isAvailable: boolean;
};

type MaterialCardProps = {
  item: EducationMaterial;
  isLoading: boolean;
  onDownload: (item: EducationMaterial) => void;
  onPreview: (item: EducationMaterial) => void;
};

function formatFileSize(value: number): string {
  if (!Number.isFinite(value) || value <= 0) {
    return "0 B";
  }
  if (value < 1024) {
    return `${value} B`;
  }
  const kb = Math.round(value / 1024);
  return `${kb} KB`;
}

function normalizeType(value: string): string {
  const normalized = value.trim().toLowerCase();
  if (normalized === "pdf") {
    return "PDF";
  }
  if (normalized === "xlsx" || normalized === "xls" || normalized === "csv") {
    return "PLANILHA";
  }
  return normalized ? normalized.toUpperCase() : "ARQUIVO";
}

export function MaterialCard({ item, isLoading, onDownload, onPreview }: MaterialCardProps) {
  const fileTypeLabel = normalizeType(item.fileType);
  const isPdf = item.fileType.toLowerCase() === "pdf";

  return (
    <article className="space-y-3 rounded-xl border border-border/60 bg-card/40 p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline" className="text-[10px] uppercase tracking-wide text-info">
          {item.category}
        </Badge>
        <Badge variant="outline" className="text-[10px] uppercase tracking-wide">
          {item.traderLevel}
        </Badge>
      </div>

      <div>
        <h3 className="text-data font-semibold leading-tight">{item.title}</h3>
        <p className="mt-1 text-caption text-muted-foreground">{item.description}</p>
      </div>

      <div className="flex items-center gap-2 text-caption text-muted-foreground">
        {isPdf ? <FileText className="size-4" /> : <FileSpreadsheet className="size-4" />}
        <span>{fileTypeLabel}</span>
        <span>•</span>
        <span>{formatFileSize(item.fileSize)}</span>
      </div>

      <div className="flex flex-wrap gap-2">
        {isPdf ? (
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={!item.isAvailable || isLoading}
            onClick={() => onPreview(item)}
          >
            Preview
          </Button>
        ) : null}
        <Button
          type="button"
          size="sm"
          variant="secondary"
          disabled={!item.isAvailable || isLoading}
          onClick={() => onDownload(item)}
        >
          {isLoading ? <Loader2 className="size-4 animate-spin" /> : null}
          Download
        </Button>
      </div>
    </article>
  );
}
