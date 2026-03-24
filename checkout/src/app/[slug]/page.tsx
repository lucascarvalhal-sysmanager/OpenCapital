import { redirect } from "next/navigation";

import { apiRequest } from "@/lib/api-client";
import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutStepper } from "@/components/CheckoutStepper";
import { ProductSidebar } from "@/components/ProductSidebar";
import { RegistrationForm } from "@/components/RegistrationForm";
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
    <div className="flex min-h-screen flex-col bg-white">
      <CheckoutHeader />
      <CheckoutStepper currentStep={1} />

      <main className="flex-1">
        <div className="mx-auto max-w-6xl px-6 py-8">
          {/* Split layout: sidebar (left) | form (right) */}
          <div className="grid gap-10 lg:grid-cols-[380px_1fr]">
            {/* Left — Product info */}
            <aside className="order-2 lg:order-1">
              <ProductSidebar product={product} />
            </aside>

            {/* Right — Registration form */}
            <div className="order-1 lg:order-2">
              <RegistrationForm productSlug={slug} />
            </div>
          </div>
        </div>
      </main>

      <CheckoutFooter />
      <WhatsAppFAB />
    </div>
  );
}
