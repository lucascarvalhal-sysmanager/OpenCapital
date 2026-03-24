import { redirect } from "next/navigation";
import Image from "next/image";
import { ArrowLeft, Clock } from "lucide-react";
import Link from "next/link";

import { apiRequest } from "@/lib/api-client";
import { fmtBRL } from "@/lib/utils";
import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutFooter } from "@/components/CheckoutFooter";
import { WhatsAppFAB } from "@/components/WhatsAppFAB";
import type { Product } from "@/types/product";

type PageProps = {
  params: Promise<{ slug: string }>;
};

export default async function ProductPage({ params }: PageProps) {
  const { slug } = await params;

  let product: Product | null = null;
  try {
    product = await apiRequest<Product>(`/api/v1/checkout/products/${slug}`);
  } catch {
    redirect("/");
  }

  if (!product) {
    redirect("/");
  }

  const installmentValue = product.installments > 0
    ? Math.round(product.price_installment_total_cents / product.installments)
    : product.price_cash_cents;

  return (
    <div className="flex min-h-screen flex-col">
      <CheckoutHeader />

      <main className="flex-1">
        <div className="mx-auto max-w-5xl px-6 py-8">
          {/* Back link */}
          <Link
            href="/"
            className="mb-6 inline-flex items-center gap-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground"
          >
            <ArrowLeft className="size-4" />
            Voltar para produtos
          </Link>

          {/* Split layout */}
          <div className="grid gap-8 lg:grid-cols-[1fr_1.2fr]">
            {/* Left column — Product info */}
            <div className="rounded-2xl border border-border bg-sidebar p-6">
              {product.image_url ? (
                <div className="relative mb-6 aspect-video overflow-hidden rounded-xl">
                  <Image
                    src={product.image_url}
                    alt={product.name}
                    fill
                    className="object-cover"
                    sizes="(max-width: 768px) 100vw, 50vw"
                  />
                </div>
              ) : (
                <div className="mb-6 flex aspect-video items-center justify-center rounded-xl bg-muted">
                  <span className="text-4xl font-bold text-muted-foreground/20">
                    {product.name.charAt(0)}
                  </span>
                </div>
              )}

              <h2 className="text-2xl font-bold text-foreground">{product.name}</h2>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                {product.description}
              </p>

              {/* Price summary */}
              <div className="mt-6 rounded-xl border border-border bg-white p-4">
                <p className="text-sm font-medium text-muted-foreground">Resumo da compra</p>
                <div className="mt-3 space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Parcelado</span>
                    <span className="font-semibold">
                      {product.installments}x de {fmtBRL(installmentValue)}
                    </span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">A vista</span>
                    <span className="font-semibold text-primary">
                      {fmtBRL(product.price_cash_cents)}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Right column — Placeholder for checkout steps */}
            <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-border bg-muted/30 p-12 text-center">
              <Clock className="mb-4 size-12 text-muted-foreground/30" />
              <h3 className="text-xl font-semibold text-foreground">
                Etapas de compra em breve
              </h3>
              <p className="mt-2 max-w-sm text-sm text-muted-foreground">
                O fluxo de cadastro e pagamento estara disponivel em breve.
                Fique atento as novidades!
              </p>
            </div>
          </div>
        </div>
      </main>

      <CheckoutFooter />
      <WhatsAppFAB />
    </div>
  );
}
