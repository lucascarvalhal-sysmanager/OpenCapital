import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { MaterialPreviewDialog } from "./MaterialPreviewDialog";

describe("MaterialPreviewDialog", () => {
  it("renderiza iframe para PDF com URL https", () => {
    const html = renderToStaticMarkup(
      <MaterialPreviewDialog
        open
        title="Guia PDF"
        fileType="pdf"
        previewUrl="https://storage.googleapis.com/materials/guide.pdf"
        onOpenChange={() => undefined}
      />
    );

    expect(html).toContain("iframe");
    expect(html).toContain("Preview - Guia PDF");
  });

  it("renderiza fallback quando tipo nao e pdf", () => {
    const html = renderToStaticMarkup(
      <MaterialPreviewDialog
        open
        title="Planilha"
        fileType="xlsx"
        previewUrl="https://storage.googleapis.com/materials/sheet.xlsx"
        onOpenChange={() => undefined}
      />
    );

    expect(html).toContain("Preview disponivel apenas para arquivos PDF.");
  });
});
