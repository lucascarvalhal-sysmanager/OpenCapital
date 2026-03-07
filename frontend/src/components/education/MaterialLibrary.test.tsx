import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import type { EducationMaterial } from "./MaterialCard";
import { MaterialLibrary } from "./MaterialLibrary";

const MATERIALS: EducationMaterial[] = [
  {
    id: "material-1",
    title: "Guia PDF",
    description: "Material basico",
    category: "pdf",
    fileType: "pdf",
    fileSize: 1024,
    traderLevel: "iniciante",
    isAvailable: true,
  },
];

describe("MaterialLibrary", () => {
  it("renderiza estado vazio", () => {
    const html = renderToStaticMarkup(
      <MaterialLibrary
        materials={[]}
        isLoading={false}
        error={null}
        loadingMaterialId={null}
        onDownload={vi.fn()}
        onPreview={vi.fn()}
        onRetry={vi.fn()}
      />
    );

    expect(html).toContain("Nenhum material disponivel para seu nivel no momento.");
  });

  it("renderiza material com tipo e tamanho", () => {
    const html = renderToStaticMarkup(
      <MaterialLibrary
        materials={MATERIALS}
        isLoading={false}
        error={null}
        loadingMaterialId={null}
        onDownload={vi.fn()}
        onPreview={vi.fn()}
        onRetry={vi.fn()}
      />
    );

    expect(html).toContain("Guia PDF");
    expect(html).toContain("PDF");
    expect(html).toContain("1 KB");
  });
});
