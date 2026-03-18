import { describe, it, expect } from "vitest";
import fs from "fs";
import path from "path";

const FAQ_DIR = path.join(process.cwd(), "content", "faq");

const EXPECTED_SLUGS = [
  "cancelamento-e-reembolso",
  "pagamento-e-cobranca",
  "meu-plano",
  "primeiros-passos",
  "programa-de-indicacao",
  "quem-somos",
  "area-do-assinante",
  "dados-e-seguranca",
  "privacidade-e-lgpd",
];

function parseFrontmatter(raw: string) {
  const match = raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  if (!match) return { meta: {} as Record<string, string>, content: raw };

  const meta: Record<string, string> = {};
  for (const line of match[1].split("\n")) {
    const idx = line.indexOf(":");
    if (idx === -1) continue;
    const key = line.slice(0, idx).trim();
    const value = line
      .slice(idx + 1)
      .trim()
      .replace(/^["']|["']$/g, "");
    meta[key] = value;
  }

  return { meta, content: match[2].trim() };
}

describe("FAQ content integrity", () => {
  it("all 9 expected files exist", () => {
    for (const slug of EXPECTED_SLUGS) {
      const filePath = path.join(FAQ_DIR, `${slug}.md`);
      expect(fs.existsSync(filePath), `${slug}.md should exist`).toBe(true);
    }
  });

  it("each file has required frontmatter fields", () => {
    for (const slug of EXPECTED_SLUGS) {
      const raw = fs.readFileSync(path.join(FAQ_DIR, `${slug}.md`), "utf-8");
      const { meta } = parseFrontmatter(raw);

      expect(meta.title, `${slug}: title missing`).toBeTruthy();
      expect(meta.slug, `${slug}: slug missing`).toBe(slug);
      expect(meta.description, `${slug}: description missing`).toBeTruthy();
      expect(meta.order, `${slug}: order missing`).toBeTruthy();
    }
  });

  it("order values are unique and span 1-9", () => {
    const orders: number[] = [];

    for (const slug of EXPECTED_SLUGS) {
      const raw = fs.readFileSync(path.join(FAQ_DIR, `${slug}.md`), "utf-8");
      const { meta } = parseFrontmatter(raw);
      orders.push(Number(meta.order));
    }

    const sorted = [...orders].sort((a, b) => a - b);
    expect(sorted).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9]);
  });

  it("each file has at least one ## heading", () => {
    for (const slug of EXPECTED_SLUGS) {
      const raw = fs.readFileSync(path.join(FAQ_DIR, `${slug}.md`), "utf-8");
      const { content } = parseFrontmatter(raw);
      const headings = content.match(/^## .+$/gm) ?? [];

      expect(
        headings.length,
        `${slug}: should have at least one ## heading`,
      ).toBeGreaterThanOrEqual(1);
    }
  });
});
