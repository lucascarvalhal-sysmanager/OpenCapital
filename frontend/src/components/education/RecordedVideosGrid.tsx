import { RecordedVideoCard, type RecordedVideo } from "./RecordedVideoCard";
import { Button } from "../ui/button";
import { Skeleton } from "../ui/skeleton";

type RecordedVideosGridProps = {
  videos: RecordedVideo[];
  isLoading: boolean;
  error: string | null;
  sourceStatus: "ok" | "partial" | "unavailable";
  onRetry: () => void;
  onOpenVideo: (item: RecordedVideo) => void;
};

function RecordedVideosGridSkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      <Skeleton className="h-64 w-full" />
      <Skeleton className="h-64 w-full" />
      <Skeleton className="h-64 w-full" />
    </div>
  );
}

export function RecordedVideosGrid({
  videos,
  isLoading,
  error,
  sourceStatus,
  onRetry,
  onOpenVideo,
}: RecordedVideosGridProps) {
  if (isLoading) {
    return <RecordedVideosGridSkeleton />;
  }

  if (error) {
    return (
      <section className="space-y-3">
        <p className="text-data text-muted-foreground">{error}</p>
        <Button onClick={onRetry}>Tentar novamente</Button>
      </section>
    );
  }

  if (sourceStatus === "unavailable") {
    return <p className="text-data text-muted-foreground">Videos temporariamente indisponiveis</p>;
  }

  if (videos.length === 0) {
    return <p className="text-data text-muted-foreground">Nenhum video disponivel para seu nivel no momento.</p>;
  }

  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {videos.map((item) => (
        <RecordedVideoCard key={item.id} item={item} onOpen={onOpenVideo} />
      ))}
    </div>
  );
}
