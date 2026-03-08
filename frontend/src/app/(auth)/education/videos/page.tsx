"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowLeft } from "lucide-react";

import { PandaVideoEmbed } from "@/components/education/PandaVideoEmbed";
import { RecordedVideosGrid } from "@/components/education/RecordedVideosGrid";
import { type RecordedVideo } from "@/components/education/RecordedVideoCard";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiRequest } from "@/lib/api-client";

type RawRecordedVideo = {
  id?: string;
  title?: string;
  description?: string;
  category?: string;
  subject?: string;
  thumbnail_url?: string;
  panda_video_id?: string;
  embed_url?: string;
  duration_seconds?: number;
  trader_level?: "iniciante" | "intermediario" | "avancado";
  is_available?: boolean;
};

type RecordedVideosPayload = {
  videos?: RawRecordedVideo[];
  source_status?: "ok" | "partial" | "unavailable";
  updated_at?: string;
};

function normalizeVideo(item: RawRecordedVideo): RecordedVideo {
  return {
    id: item.id ?? "",
    title: item.title ?? "",
    description: item.description ?? "",
    category: item.category ?? "",
    subject: item.subject ?? "",
    thumbnailUrl: item.thumbnail_url ?? "",
    pandaVideoId: item.panda_video_id ?? "",
    embedUrl: item.embed_url ?? "",
    durationSeconds: item.duration_seconds ?? 0,
    traderLevel: item.trader_level ?? "iniciante",
    isAvailable: Boolean(item.is_available),
  };
}

export default function RecordedVideosPage() {
  const [videos, setVideos] = useState<RecordedVideo[]>([]);
  const [sourceStatus, setSourceStatus] = useState<"ok" | "partial" | "unavailable">("ok");
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedVideo, setSelectedVideo] = useState<RecordedVideo | null>(null);

  const loadVideos = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await apiRequest<RecordedVideosPayload>("/api/v1/education/videos");
      const normalized = (data.videos ?? []).map(normalizeVideo);
      setVideos(normalized);
      setSourceStatus(data.source_status ?? "ok");
      setSelectedVideo((current) => current ?? normalized[0] ?? null);
    } catch (err) {
      setVideos([]);
      setSourceStatus("unavailable");
      setSelectedVideo(null);
      setError(err instanceof Error ? err.message : "Falha ao carregar videos");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadVideos();
  }, [loadVideos]);

  const videosCountLabel = useMemo(() => {
    if (isLoading) {
      return "Carregando...";
    }
    return `${videos.length} video(s)`;
  }, [isLoading, videos.length]);

  return (
    <main className="texture-dot-grid min-h-screen">
      <div className="mx-auto max-w-7xl space-y-6 p-6">
        <div>
          <Link
            href="/education/live"
            className="inline-flex items-center gap-1 text-data text-muted-foreground transition-colors hover:text-foreground"
          >
            <ArrowLeft className="size-4" /> Voltar para aulas ao vivo
          </Link>
        </div>

        <section className="space-y-4">
          <div className="space-y-2">
            <h1 className="text-h1 tracking-tight">Videos Gravados</h1>
            <p className="text-data text-muted-foreground">
              Conteudo sob demanda via Panda Video, organizado por categoria e assunto.
            </p>
            <div className="flex flex-wrap gap-2">
              <Link href="/education/live" className={buttonVariants({ variant: "outline", size: "sm" })}>
                Aulas ao vivo
              </Link>
              <Link href="/education/videos" className={buttonVariants({ size: "sm" })}>
                Gravacoes
              </Link>
              <Link href="/education/library" className={buttonVariants({ variant: "outline", size: "sm" })}>
                Biblioteca
              </Link>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Biblioteca de videos</CardTitle>
                <p className="text-caption text-muted-foreground">{videosCountLabel}</p>
              </CardHeader>
              <CardContent>
                <RecordedVideosGrid
                  videos={videos}
                  isLoading={isLoading}
                  error={error}
                  sourceStatus={sourceStatus}
                  onRetry={loadVideos}
                  onOpenVideo={setSelectedVideo}
                />
              </CardContent>
            </Card>

            <section className="space-y-3">
              <h2 className="text-base font-semibold">Player</h2>
              {selectedVideo ? (
                <>
                  <PandaVideoEmbed title={selectedVideo.title} embedUrl={selectedVideo.embedUrl} />
                  <div className="rounded-xl border border-border/60 bg-card/30 p-4">
                    <h3 className="text-data font-semibold">{selectedVideo.title}</h3>
                    <p className="mt-1 text-caption text-muted-foreground">{selectedVideo.description}</p>
                  </div>
                </>
              ) : (
                <div className="rounded-xl border border-border/60 bg-card/30 p-4">
                  <p className="text-data text-muted-foreground">Selecione um video para assistir.</p>
                </div>
              )}
            </section>
          </div>
        </section>
      </div>
    </main>
  );
}
