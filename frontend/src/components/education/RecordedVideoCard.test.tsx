import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import { RecordedVideoCard, type RecordedVideo } from "./RecordedVideoCard";

const BASE_VIDEO: RecordedVideo = {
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
};

describe("RecordedVideoCard", () => {
  it("renderiza titulo, descricao, categoria e thumbnail", () => {
    const html = renderToStaticMarkup(<RecordedVideoCard item={BASE_VIDEO} onOpen={vi.fn()} />);

    expect(html).toContain("Introducao ao Swing");
    expect(html).toContain("Conteudo on-demand");
    expect(html).toContain("Basico");
    expect(html).toContain("Thumbnail do video Introducao ao Swing");
  });
});
