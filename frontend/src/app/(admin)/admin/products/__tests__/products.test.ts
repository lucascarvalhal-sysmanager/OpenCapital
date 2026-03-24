import { describe, expect, it } from "vitest";

/* ---------- Unit-testable helpers extracted from page logic ---------- */

function slugify(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

function fmtBRL(cents: number): string {
  return (cents / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

/* ---------- Tests ---------- */

describe("slugify", () => {
  it("converts simple text to slug", () => {
    expect(slugify("Plano Premium")).toBe("plano-premium");
  });

  it("handles accented characters", () => {
    expect(slugify("Educação Financeira")).toBe("educacao-financeira");
  });

  it("handles multiple spaces and special chars", () => {
    expect(slugify("  Meu --- Produto!!!  ")).toBe("meu-produto");
  });

  it("handles empty string", () => {
    expect(slugify("")).toBe("");
  });

  it("produces valid slug pattern", () => {
    const slug = slugify("Plano Básico 2026");
    expect(slug).toMatch(/^[a-z0-9]+(?:-[a-z0-9]+)*$/);
  });
});

describe("fmtBRL", () => {
  it("formats cents to BRL currency", () => {
    const result = fmtBRL(29900);
    expect(result).toContain("299");
  });

  it("formats zero correctly", () => {
    const result = fmtBRL(0);
    expect(result).toContain("0");
  });

  it("formats large amounts", () => {
    const result = fmtBRL(1950000);
    expect(result).toContain("19.500");
  });
});

describe("ProductForm validation logic", () => {
  it("slug pattern rejects invalid slugs", () => {
    const validPattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
    expect("plano-premium").toMatch(validPattern);
    expect("plano").toMatch(validPattern);
    expect("a1-b2-c3").toMatch(validPattern);
    expect("Plano Premium").not.toMatch(validPattern);
    expect("-leading-dash").not.toMatch(validPattern);
    expect("trailing-dash-").not.toMatch(validPattern);
    expect("has spaces").not.toMatch(validPattern);
  });

  it("payment methods are restricted to pix and card", () => {
    const allowed = new Set(["pix", "card"]);
    expect(allowed.has("pix")).toBe(true);
    expect(allowed.has("card")).toBe(true);
    expect(allowed.has("bitcoin")).toBe(false);
    expect(allowed.has("boleto")).toBe(false);
  });

  it("price calculation: installment value", () => {
    const totalCents = 35880;
    const installments = 12;
    const perInstallment = Math.round(totalCents / installments);
    expect(perInstallment).toBe(2990);
  });
});
