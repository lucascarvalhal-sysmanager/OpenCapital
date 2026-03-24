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
    <div className="flex min-h-screen flex-col" style={{ background: "var(--color-background)" }}>
      <CheckoutHeader />
      <CheckoutStepper currentStep={1} />

      <main className="flex-1">
        <div className="mx-auto max-w-[1120px] px-6 py-10 lg:py-12">
          {/* Split: Sidebar left (sticky) | Form right */}
          <div className="grid gap-12 lg:grid-cols-[360px_1fr]">
            {/* Left — Product sidebar */}
            <aside className="order-2 lg:order-1 lg:sticky lg:top-[80px] lg:self-start">
              <ProductSidebar product={product} />
            </aside>

            {/* Right — Form area */}
            <div className="order-1 lg:order-2">
              <div className="rounded-2xl border border-[var(--color-border)] bg-white p-6 shadow-[var(--shadow-card)] sm:p-8">
                <RegistrationForm productSlug={slug} />
              </div>
            </div>
          </div>
        </div>
      </main>

      <CheckoutFooter />
      <WhatsAppFAB />
    </div>
  );
}
