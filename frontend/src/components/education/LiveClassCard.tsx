import { Clock3 } from "lucide-react";

import { Badge } from "../ui/badge";
import { cn } from "../../lib/utils";

export type LiveClass = {
  id: string;
  title: string;
  professor: string;
  category: string;
  zoomLink?: string;
  sessionType?: "ao-vivo" | "gravada";
  scheduledAt: string;
  durationMinutes: number;
};

function formatClassDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "-";
  }
  return date.toLocaleString("pt-BR", {
    weekday: "long",
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  });
}

export function LiveClassCard({ item }: { item: LiveClass }) {
  const sessionType = item.sessionType ?? "ao-vivo";
  return (
    <article
      className={cn(
        "space-y-2 border-r border-b border-border/60 px-3 pb-3"
      )}
    >
      <div className="flex items-center gap-2">
        <Badge variant="outline" className="text-[10px] uppercase tracking-wide text-info">
          {item.category}
        </Badge>
        <Badge
          variant="outline"
          className={cn(
            "text-[10px] uppercase tracking-wide",
            sessionType === "ao-vivo"
              ? "border-caution/40 text-caution"
              : "border-muted-foreground/40 text-muted-foreground"
          )}
        >
          {sessionType}
        </Badge>
      </div>

      <h3 className="text-data font-semibold leading-tight">{item.title}</h3>
      <p className="text-caption text-muted-foreground">Prof. {item.professor}</p>
      <p className="inline-flex items-center gap-1 text-caption text-muted-foreground">
        <Clock3 className="size-3.5" />
        {formatClassDate(item.scheduledAt)} • {item.durationMinutes} min
      </p>
    </article>
  );
}
