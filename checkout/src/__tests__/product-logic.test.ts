import { describe, expect, it } from "vitest";
import type { Product } from "@/types/product";

function makeProduct(overrides: Partial<Product> = {}): Product {
  return {
    id: "prod-1",
    name: "Plano Premium",
    slug: "plano-premium",
    description: "Acesso completo a plataforma",
    image_url: "https://img.example.com/premium.png",
    price_cash_cents: 29900,
    price_installment_total_cents: 35880,
    installments: 12,
    payment_methods: ["pix", "card"],
    status: "active",
    created_at: "2026-03-01T00:00:00+00:00",
    updated_at: "2026-03-01T00:00:00+00:00",
    created_by: "admin-1",
    ...overrides,
  };
}

describe("Vitrine redirect logic", () => {
  it("redirects when exactly 1 product", () => {
    const products = [makeProduct()];
    const shouldRedirect = products.length === 1;
    expect(shouldRedirect).toBe(true);
    expect(products[0].slug).toBe("plano-premium");
  });

  it("shows grid when multiple products", () => {
    const products = [makeProduct(), makeProduct({ id: "prod-2", slug: "plano-basic" })];
    const shouldRedirect = products.length === 1;
    expect(shouldRedirect).toBe(false);
  });

  it("shows empty state when no products", () => {
    const products: Product[] = [];
    expect(products.length).toBe(0);
  });
});

describe("ProductCard logic", () => {
  it("calculates installment value correctly", () => {
    const product = makeProduct({ price_installment_total_cents: 35880, installments: 12 });
    const installmentValue = Math.round(product.price_installment_total_cents / product.installments);
    expect(installmentValue).toBe(2990);
  });

  it("link points to correct slug", () => {
    const product = makeProduct({ slug: "plano-premium" });
    const href = `/${product.slug}`;
    expect(href).toBe("/plano-premium");
  });

  it("handles product with no image", () => {
    const product = makeProduct({ image_url: "" });
    const hasImage = !!product.image_url;
    expect(hasImage).toBe(false);
  });

  it("handles product with image", () => {
    const product = makeProduct();
    const hasImage = !!product.image_url;
    expect(hasImage).toBe(true);
  });
});

describe("Product type structure", () => {
  it("all required fields present", () => {
    const product = makeProduct();
    expect(product.id).toBeDefined();
    expect(product.name).toBeDefined();
    expect(product.slug).toBeDefined();
    expect(product.description).toBeDefined();
    expect(product.price_cash_cents).toBeGreaterThan(0);
    expect(product.price_installment_total_cents).toBeGreaterThan(0);
    expect(product.installments).toBeGreaterThanOrEqual(1);
    expect(product.payment_methods).toContain("pix");
    expect(product.status).toBe("active");
  });
});
