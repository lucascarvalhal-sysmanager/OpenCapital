import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { DataUpdateStatus } from "./DataUpdateStatus";

describe("DataUpdateStatus", () => {
  it("renderiza estado atualizado quando nao ha dados defasados", () => {
    const html = renderToStaticMarkup(
      <DataUpdateStatus lastDataUpdateAt={null} staleData={false} staleThresholdHours={24} />
    );

    expect(html).toContain("Status de Atualizacao");
    expect(html).toContain("Atualizado");
  });

  it("renderiza aviso amarelo quando dados estao defasados", () => {
    const html = renderToStaticMarkup(
      <DataUpdateStatus
        lastDataUpdateAt="2026-03-06T00:00:00+00:00"
        staleData
        staleThresholdHours={24}
      />
    );

    expect(html).toContain("+24h sem atualizar");
    expect(html).toContain("text-caution");
  });
});
