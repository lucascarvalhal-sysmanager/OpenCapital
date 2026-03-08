import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { PandaVideoEmbed } from "./PandaVideoEmbed";

describe("PandaVideoEmbed", () => {
  it("renderiza iframe para URL valida da Panda", () => {
    const html = renderToStaticMarkup(
      <PandaVideoEmbed
        title="Introducao ao Swing"
        embedUrl="https://player.pandavideo.com.br/embed/?v=pv-1"
      />
    );

    expect(html).toContain("iframe");
    expect(html).toContain("Player Panda Video - Introducao ao Swing");
  });

  it("renderiza fallback para URL invalida", () => {
    const html = renderToStaticMarkup(
      <PandaVideoEmbed title="Introducao ao Swing" embedUrl="http://inseguro.local/embed" />
    );

    expect(html).toContain("Player indisponivel para este video no momento.");
  });
});
