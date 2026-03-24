import { redirect } from "next/navigation";

import { apiRequest } from "@/lib/api-client";
import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutStepper } from "@/components/CheckoutStepper";
import { ProductSidebar } from "@/components/ProductSidebar";
import { RegistrationForm } from "@/components/RegistrationForm";
import { SecurityBadges } from "@/components/SecurityBadges";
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

  return (
    <div className="flex min-h-screen flex-col">
      <CheckoutHeader />
      <CheckoutStepper currentStep={1} />

      <main className="flex-1">
        <div className="mx-auto max-w-5xl px-6 py-8">
          {/* Split layout: product sidebar + registration form */}
          <div className="grid gap-8 lg:grid-cols-[380px_1fr]">
            {/* Left — Product info (visible on desktop, stacked on mobile) */}
            <div className="order-first">
              <ProductSidebar product={product} />
            </div>

            {/* Right — Registration form */}
            <div className="space-y-6">
              <RegistrationForm productSlug={slug} />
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
