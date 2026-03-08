import Image from "next/image";
import { PlayCircle } from "lucide-react";

import { Badge } from "../ui/badge";
import { Button } from "../ui/button";

export type RecordedVideo = {
  id: string;
  title: string;
  description: string;
  category: string;
  subject: string;
  thumbnailUrl: string;
  pandaVideoId: string;
  embedUrl: string;
  durationSeconds: number;
  traderLevel: "iniciante" | "intermediario" | "avancado";
  isAvailable: boolean;
};

type RecordedVideoCardProps = {
  item: RecordedVideo;
  onOpen: (item: RecordedVideo) => void;
};

export function RecordedVideoCard({ item, onOpen }: RecordedVideoCardProps) {
  return (
    <article className="overflow-hidden rounded-xl border border-border/60 bg-card/40">
      {item.thumbnailUrl ? (
        <div className="aspect-video w-full overflow-hidden bg-muted">
          <Image
            src={item.thumbnailUrl}
            alt={`Thumbnail do video ${item.title}`}
            className="h-full w-full object-cover"
            width={640}
            height={360}
            loading="lazy"
          />
        </div>
      ) : (
        <div className="aspect-video w-full bg-muted" aria-hidden="true" />
      )}

      <div className="space-y-3 p-4">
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

        <div className="flex items-center justify-between gap-2">
          <span className="text-caption text-muted-foreground">{item.subject}</span>
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={!item.isAvailable}
            onClick={() => onOpen(item)}
          >
            <PlayCircle className="size-4" /> Assistir
          </Button>
        </div>
      </div>
    </article>
  );
}
