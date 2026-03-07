import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { DataUpdateStatus } from "./DataUpdateStatus";

describe("DataUpdateStatus", () => {
  it("renderiza estado sem atualizacao", () => {
    const html = renderToStaticMarkup(
      <DataUpdateStatus lastDataUpdateAt={null} staleData={false} staleThresholdHours={24} />
    );

    expect(html).toContain("Sem atualizacao registrada");
    expect(html).toContain("Dados atualizados");
  });

  it("renderiza aviso amarelo quando dados estao defasados", () => {
    const html = renderToStaticMarkup(
      <DataUpdateStatus
        lastDataUpdateAt="2026-03-06T00:00:00+00:00"
        staleData
        staleThresholdHours={24}
      />
    );

    expect(html).toContain("Ultima atualizacao");
    expect(html).toContain("Dados sem atualizacao ha mais de 24h");
    expect(html).toContain("text-caution");
  });
});
