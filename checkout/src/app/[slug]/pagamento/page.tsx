import Link from "next/link";
import { ArrowLeft, CreditCard } from "lucide-react";

import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutStepper } from "@/components/CheckoutStepper";
import { CheckoutFooter } from "@/components/CheckoutFooter";
import { WhatsAppFAB } from "@/components/WhatsAppFAB";

type PageProps = {
  params: Promise<{ slug: string }>;
};

export default async function PagamentoPage({ params }: PageProps) {
  const { slug } = await params;

  return (
    <div className="flex min-h-screen flex-col">
      <CheckoutHeader />
      <CheckoutStepper currentStep={2} />

      <main className="flex-1">
        <div className="mx-auto flex max-w-5xl flex-col items-center justify-center px-6 py-20 text-center">
          <CreditCard className="mb-4 size-12 text-muted-foreground/30" />
          <h2 className="text-2xl font-bold text-foreground">Pagamento em breve</h2>
          <p className="mt-2 max-w-md text-sm text-muted-foreground">
            A etapa de pagamento estara disponivel em breve. Voce podera pagar via Pix ou cartao de credito.
          </p>
          <Link
            href={`/${slug}`}
            className="mt-6 inline-flex items-center gap-1.5 text-sm font-medium text-primary transition-colors hover:text-primary-hover"
          >
            <ArrowLeft className="size-4" />
            Voltar para cadastro
          </Link>
        </div>
      </main>

      <CheckoutFooter />
      <WhatsAppFAB />
    </div>
  );
}
