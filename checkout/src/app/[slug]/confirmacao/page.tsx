import { CheckCircle } from "lucide-react";
import Link from "next/link";

import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutStepper } from "@/components/CheckoutStepper";
import { CheckoutFooter } from "@/components/CheckoutFooter";
import { WhatsAppFAB } from "@/components/WhatsAppFAB";
import { Button } from "@/components/ui/button";

type PageProps = {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ order?: string }>;
};

export default async function ConfirmacaoPage({ params, searchParams }: PageProps) {
  const { slug } = await params;
  const { order } = await searchParams;

  const appUrl = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";

  return (
    <div className="flex min-h-screen flex-col">
      <CheckoutHeader />
      <CheckoutStepper currentStep={3} />

      <main className="flex-1">
        <div className="mx-auto flex max-w-2xl flex-col items-center justify-center px-6 py-16 text-center">
          <div className="mb-6 flex size-20 items-center justify-center rounded-full bg-primary/10">
            <CheckCircle className="size-10 text-primary" />
          </div>

          <h2 className="text-2xl font-bold text-foreground">
            Compra realizada com sucesso!
          </h2>
          <p className="mt-2 text-base text-muted-foreground">
            Sua assinatura ja esta ativa.
          </p>

          {order && (
            <p className="mt-4 rounded-lg bg-muted/50 px-4 py-2 text-sm text-muted-foreground">
              Pedido: <span className="font-mono font-medium text-foreground">{order}</span>
            </p>
          )}

          <p className="mt-6 text-sm text-muted-foreground">
            Enviamos um email de boas-vindas com suas credenciais de acesso.
          </p>

          <Link href={`${appUrl}/login`} className="mt-8">
            <Button size="lg" className="gap-2 px-8">
              Acessar a Plataforma
            </Button>
          </Link>
        </div>
      </main>

      <CheckoutFooter />
      <WhatsAppFAB />
    </div>
  );
}
