import { redirect } from "next/navigation";

import { apiRequest } from "@/lib/api-client";
import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutStepper } from "@/components/CheckoutStepper";
import { ProductSidebar } from "@/components/ProductSidebar";
import { PaymentForm } from "@/components/PaymentForm";
import { SecurityBadges } from "@/components/SecurityBadges";
import { CheckoutFooter } from "@/components/CheckoutFooter";
import { WhatsAppFAB } from "@/components/WhatsAppFAB";
import type { Product } from "@/types/product";

type PageProps = {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ uid?: string }>;
};

export default async function PagamentoPage({ params, searchParams }: PageProps) {
  const { slug } = await params;
  const { uid } = await searchParams;

  if (!uid) {
    redirect(`/${slug}`);
  }

  let product: Product | null = null;
  try {
    product = await apiRequest<Product>(`/api/v1/checkout/products/${slug}`);
  } catch {
    redirect("/");
  }

  if (!product) {
    redirect("/");
  }

  return (
    <div className="flex min-h-screen flex-col">
      <CheckoutHeader />
      <CheckoutStepper currentStep={2} />

      <main className="flex-1">
        <div className="mx-auto max-w-5xl px-6 py-8">
          <div className="grid gap-8 lg:grid-cols-[380px_1fr]">
            <div className="order-first">
              <ProductSidebar product={product} />
            </div>

            <div className="space-y-6">
              <PaymentForm product={product} userUid={uid} />
              <SecurityBadges />
            </div>
          </div>
        </div>
      </main>

      <CheckoutFooter />
      <WhatsAppFAB />
    </div>
  );
}
