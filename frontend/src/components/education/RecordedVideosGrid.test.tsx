import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import { RecordedVideosGrid } from "./RecordedVideosGrid";

describe("RecordedVideosGrid", () => {
  it("renderiza fallback literal quando source_status e unavailable", () => {
    const html = renderToStaticMarkup(
      <RecordedVideosGrid
        videos={[]}
        isLoading={false}
        error={null}
        sourceStatus="unavailable"
        onRetry={vi.fn()}
        onOpenVideo={vi.fn()}
      />
    );

    expect(html).toContain("Videos temporariamente indisponiveis");
  });

  it("renderiza cards quando ha videos", () => {
    const html = renderToStaticMarkup(
      <RecordedVideosGrid
        videos={[
          {
            id: "video-1",
            title: "Introducao ao Swing",
            description: "Conteudo on-demand",
            category: "Basico",
            subject: "Swing Trade",
            thumbnailUrl: "https://img/video-1.jpg",
            pandaVideoId: "pv-1",
            embedUrl: "https://player.pandavideo.com.br/embed/?v=pv-1",
            durationSeconds: 600,
            traderLevel: "iniciante",
            isAvailable: true,
          },
        ]}
        isLoading={false}
        error={null}
        sourceStatus="ok"
        onRetry={vi.fn()}
        onOpenVideo={vi.fn()}
      />
    );

    expect(html).toContain("Introducao ao Swing");
    expect(html).toContain("Assistir");
  });
});
