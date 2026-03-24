import { AlertTriangle, CheckCircle, Clock, ExternalLink, Mail, RotateCcw } from "lucide-react";
import Link from "next/link";

import { apiRequest } from "@/lib/api-client";
import { fmtBRL } from "@/lib/utils";
import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutStepper } from "@/components/CheckoutStepper";
import { CheckoutFooter } from "@/components/CheckoutFooter";
import { WhatsAppFAB } from "@/components/WhatsAppFAB";
import { Button } from "@/components/ui/button";
import type { Product } from "@/types/product";

type Order = {
  order_id: string;
  status: string;
  amount_cents: number;
  payment_method: string;
  installments: number;
};

type PageProps = {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ order?: string }>;
};

export default async function ConfirmacaoPage({ params, searchParams }: PageProps) {
  const { slug } = await params;
  const { order: orderId } = await searchParams;
  const appUrl = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";

  let product: Product | null = null;
  try {
    product = await apiRequest<Product>(`/api/v1/checkout/products/${slug}`);
  } catch {
    // Product may have been deactivated — continue anyway
  }

  let order: Order | null = null;
  if (orderId) {
    try {
      order = await apiRequest<Order>(`/api/v1/checkout/order/${orderId}`);
    } catch {
      // Order fetch failed — show generic success
    }
  }

  const isPaid = order?.status === "paid";
  const isPending = !order || order.status === "pending";
  const isFailed = order?.status === "failed";

  const paymentLabel = order?.payment_method === "pix" ? "Pix" : order?.payment_method === "card" ? "Cartao de Credito" : "—";
  const installmentLabel = order && order.installments > 1
    ? `${order.installments}x de ${fmtBRL(Math.round(order.amount_cents / order.installments))}`
    : order ? fmtBRL(order.amount_cents) : "—";

  return (
    <div className="flex min-h-screen flex-col">
      <CheckoutHeader />
      <CheckoutStepper currentStep={3} />

      <main className="flex-1">
        <div className="mx-auto max-w-2xl px-6 py-16">

          {/* ─── Paid ─── */}
          {isPaid && (
            <div className="flex flex-col items-center text-center">
              <div className="mb-6 flex size-20 items-center justify-center rounded-full bg-primary/10">
                <CheckCircle className="size-10 text-primary" />
              </div>

              <h2 className="text-2xl font-bold text-foreground">
                Compra realizada com sucesso!
              </h2>
              <p className="mt-2 text-base text-muted-foreground">
                Sua assinatura ja esta ativa.
              </p>

              {/* Order details */}
              <div className="mt-8 w-full max-w-sm rounded-xl border border-border bg-muted/30 p-5 text-left">
                <p className="mb-3 text-sm font-semibold uppercase tracking-wider text-muted-foreground">
                  Detalhes do pedido
                </p>
                <div className="space-y-2.5 text-sm">
                  {product && (
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Produto</span>
                      <span className="font-medium text-foreground">{product.name}</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Valor</span>
                    <span className="font-medium text-foreground">{installmentLabel}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Pagamento</span>
                    <span className="font-medium text-foreground">{paymentLabel}</span>
                  </div>
                  {orderId && (
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Pedido</span>
                      <span className="font-mono text-xs font-medium text-foreground">{orderId}</span>
                    </div>
                  )}
                </div>
              </div>

              {/* Email notice */}
              <div className="mt-6 flex items-center gap-2 text-sm text-muted-foreground">
                <Mail className="size-4" />
                Enviamos um email de boas-vindas com suas credenciais de acesso.
              </div>

              {/* CTA */}
              <Link href={`${appUrl}/login`} className="mt-8">
                <Button size="lg" className="gap-2 px-8">
                  Acessar a Plataforma
                  <ExternalLink className="size-4" />
                </Button>
              </Link>
            </div>
          )}

          {/* ─── Pending ─── */}
          {isPending && (
            <div className="flex flex-col items-center text-center">
              <div className="mb-6 flex size-20 items-center justify-center rounded-full bg-[var(--color-primary-soft)]">
                <Clock className="size-10 text-[var(--color-primary)]" />
              </div>

              <h2 className="text-2xl font-bold text-foreground">
                Pagamento em processamento
              </h2>
              <p className="mt-3 max-w-md text-base leading-relaxed text-muted-foreground">
                Seu pagamento esta sendo processado. Apos a confirmacao, seu acesso sera liberado automaticamente no portal.
              </p>

              {orderId && (
                <p className="mt-5 rounded-lg bg-muted/50 px-4 py-2 text-sm text-muted-foreground">
                  Pedido: <span className="font-mono font-medium text-foreground">{orderId}</span>
                </p>
              )}

              <p className="mt-6 text-sm text-muted-foreground">
                Voce recebera um email de confirmacao assim que o pagamento for aprovado.
              </p>

              <Link href={`${appUrl}/login`} className="mt-8">
                <Button size="lg" className="gap-2 px-8">
                  Ir para o Portal
                  <ExternalLink className="size-4" />
                </Button>
              </Link>
            </div>
          )}

          {/* ─── Failed ─── */}
          {isFailed && (
            <div className="flex flex-col items-center text-center">
              <div className="mb-6 flex size-20 items-center justify-center rounded-full bg-error/10">
                <AlertTriangle className="size-10 text-error" />
              </div>

              <h2 className="text-2xl font-bold text-foreground">
                Pagamento nao aprovado
              </h2>
              <p className="mt-2 max-w-md text-base text-muted-foreground">
                Infelizmente seu pagamento nao foi aprovado. Verifique os dados do cartao ou tente outra forma de pagamento.
              </p>

              {orderId && (
                <p className="mt-4 rounded-lg bg-muted/50 px-4 py-2 text-sm text-muted-foreground">
                  Pedido: <span className="font-mono font-medium text-foreground">{orderId}</span>
                </p>
              )}

              <Link href={`/${slug}/pagamento`} className="mt-8">
                <Button size="lg" className="gap-2">
                  <RotateCcw className="size-4" />
                  Tentar novamente
                </Button>
              </Link>
            </div>
          )}

        </div>
      </main>

      <CheckoutFooter />
      <WhatsAppFAB />
    </div>
  );
}
