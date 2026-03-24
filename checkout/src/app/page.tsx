import { redirect } from "next/navigation";
import type { Metadata } from "next";
import { ShoppingBag } from "lucide-react";

import { apiRequest } from "@/lib/api-client";
import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutFooter } from "@/components/CheckoutFooter";
import { WhatsAppFAB } from "@/components/WhatsAppFAB";
import { ProductCard } from "@/components/ProductCard";
import type { ProductsResponse } from "@/types/product";

export const metadata: Metadata = {
  title: "TheOpenCapital — Checkout",
  description: "Escolha seu plano e adquira acesso a plataforma TheOpenCapital.",
};

export default async function VitrinePage() {
  let data: ProductsResponse | null = null;

  try {
    data = await apiRequest<ProductsResponse>("/api/v1/checkout/products");
  } catch {
    // API unavailable — show empty state
  }

  const products = data?.products ?? [];

  // AC #6: If only 1 active product, redirect directly
  if (products.length === 1) {
    redirect(`/${products[0].slug}`);
  }

  return (
    <div className="flex min-h-screen flex-col">
      <CheckoutHeader />

      <main className="flex-1">
        <div className="mx-auto max-w-5xl px-6 py-12">
          {/* Header */}
          <div className="mb-10 text-center">
            <h1 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
              Nossos Planos
            </h1>
            <p className="mx-auto mt-3 max-w-lg text-base text-muted-foreground">
              Escolha o plano ideal para voce e comece a investir com inteligencia.
            </p>
          </div>

          {/* Products grid */}
          {products.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20 text-center">
              <ShoppingBag className="mb-4 size-12 text-muted-foreground/30" />
              <p className="text-lg font-medium text-muted-foreground">
                Nenhum produto disponivel no momento
              </p>
              <p className="mt-1 text-sm text-muted-foreground/60">
                Volte em breve para conferir nossas ofertas.
              </p>
            </div>
          ) : (
            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {products.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          )}
        </div>
      </main>

      <CheckoutFooter />
      <WhatsAppFAB />
    </div>
  );
}
