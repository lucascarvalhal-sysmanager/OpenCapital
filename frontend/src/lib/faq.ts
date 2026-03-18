import fs from "fs";
import path from "path";

export interface FaqCategory {
  title: string;
  slug: string;
  description: string;
  order: number;
}

export interface FaqPage extends FaqCategory {
  content: string;
}

const FAQ_DIR = path.join(process.cwd(), "content", "faq");

function parseFrontmatter(raw: string): { meta: Record<string, string>; content: string } {
  const match = raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  if (!match) return { meta: {}, content: raw };

  const meta: Record<string, string> = {};
  for (const line of match[1].split("\n")) {
    const idx = line.indexOf(":");
    if (idx === -1) continue;
    const key = line.slice(0, idx).trim();
    const value = line.slice(idx + 1).trim().replace(/^["']|["']$/g, "");
    meta[key] = value;
  }

  return { meta, content: match[2].trim() };
}

function toFaqCategory(meta: Record<string, string>): FaqCategory {
  return {
    title: meta.title ?? "",
    slug: meta.slug ?? "",
    description: meta.description ?? "",
    order: Number(meta.order ?? "0"),
  };
}

export function getAllFaqCategories(): FaqCategory[] {
  const files = fs.readdirSync(FAQ_DIR).filter((f) => f.endsWith(".md"));

  const categories: FaqCategory[] = [];
  for (const file of files) {
    const raw = fs.readFileSync(path.join(FAQ_DIR, file), "utf-8");
    const { meta } = parseFrontmatter(raw);
    categories.push(toFaqCategory(meta));
  }

  return categories.sort((a, b) => a.order - b.order);
}

export function getFaqBySlug(slug: string): FaqPage | null {
  const filePath = path.join(FAQ_DIR, `${slug}.md`);

  try {
    const raw = fs.readFileSync(filePath, "utf-8");
    const { meta, content } = parseFrontmatter(raw);
    return { ...toFaqCategory(meta), content };
  } catch {
    return null;
  }
}
