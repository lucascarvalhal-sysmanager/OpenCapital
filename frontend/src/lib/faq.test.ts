import { describe, it, expect, vi, beforeEach } from "vitest";
import fs from "fs";

import { getAllFaqCategories, getFaqBySlug } from "./faq";

// Mock fs module
vi.mock("fs", () => ({
  default: {
    readdirSync: vi.fn(),
    readFileSync: vi.fn(),
  },
  readdirSync: vi.fn(),
  readFileSync: vi.fn(),
}));

const SAMPLE_MD = `---
title: "Quem Somos"
slug: "quem-somos"
description: "Sobre a OpenCapital."
order: 6
---

## O que e a OpenCapital?

Uma plataforma de inteligencia financeira.`;

const SAMPLE_MD_2 = `---
title: "Primeiros Passos"
slug: "primeiros-passos"
description: "Guia para comecar."
order: 4
---

## Como comeco?

Realize sua assinatura.`;

describe("getAllFaqCategories", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("returns categories sorted by order", () => {
    vi.mocked(fs.readdirSync).mockReturnValue(
      // readdirSync returns string[] when called without { withFileTypes: true }
      ["quem-somos.md", "primeiros-passos.md"] as unknown as fs.Dirent<Buffer>[],
    );
    vi.mocked(fs.readFileSync)
      .mockReturnValueOnce(SAMPLE_MD)
      .mockReturnValueOnce(SAMPLE_MD_2);

    const cats = getAllFaqCategories();

    expect(cats).toHaveLength(2);
    expect(cats[0].slug).toBe("primeiros-passos");
    expect(cats[0].order).toBe(4);
    expect(cats[1].slug).toBe("quem-somos");
    expect(cats[1].order).toBe(6);
  });
});

describe("getFaqBySlug", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("returns page content for valid slug", () => {
    vi.mocked(fs.readFileSync).mockReturnValue(SAMPLE_MD);

    const page = getFaqBySlug("quem-somos");

    expect(page).not.toBeNull();
    expect(page!.title).toBe("Quem Somos");
    expect(page!.slug).toBe("quem-somos");
    expect(page!.description).toBe("Sobre a OpenCapital.");
    expect(page!.order).toBe(6);
    expect(page!.content).toContain("O que e a OpenCapital?");
  });

  it("returns null for invalid slug", () => {
    vi.mocked(fs.readFileSync).mockImplementation(() => {
      throw new Error("ENOENT: no such file");
    });

    const page = getFaqBySlug("slug-invalido");
    expect(page).toBeNull();
  });
});
