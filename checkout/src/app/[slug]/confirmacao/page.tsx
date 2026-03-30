import { AlertTriangle, ArrowRight, CheckCircle2, Clock, Copy, ExternalLink, Mail, RotateCcw, Shield, Sparkles } from "lucide-react";
import Link from "next/link";

import { apiRequest } from "@/lib/api-client";
import { fmtBRL } from "@/lib/utils";
import { CheckoutHeader } from "@/components/CheckoutHeader";
import { CheckoutStepper } from "@/components/CheckoutStepper";
import { CheckoutFooter } from "@/components/CheckoutFooter";
import { WhatsAppFAB } from "@/components/WhatsAppFAB";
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

  const paymentLabel =
    order?.payment_method === "pix"
      ? "Pix"
      : order?.payment_method === "card"
        ? "Cartao de Credito"
        : "--";

  const installmentLabel =
    order && order.installments > 1
      ? `${order.installments}x de ${fmtBRL(Math.round(order.amount_cents / order.installments))}`
      : order
        ? fmtBRL(order.amount_cents)
        : "--";

  const totalLabel = order ? fmtBRL(order.amount_cents) : "--";

  const shortOrderId = orderId ? `${orderId.slice(0, 8)}...${orderId.slice(-4)}` : null;

  return (
    <div className="flex min-h-screen flex-col">
      <CheckoutHeader />
      <CheckoutStepper currentStep={3} />

      <main className="flex-1">
        {/* Background decoration */}
        <div className="confirmation-bg" />

        <div className="mx-auto max-w-[560px] px-5 py-10 sm:py-14">

          {/* ─── Paid ─── */}
          {isPaid && (
            <div className="stagger-children flex flex-col items-center">
              {/* Animated success icon */}
              <div className="confirmation-icon-success">
                <div className="confirmation-icon-ring" />
                <div className="confirmation-icon-ring-outer" />
                <CheckCircle2 className="relative z-10 size-8 text-white" strokeWidth={2.5} />
              </div>

              {/* Celebration particles */}
              <div className="confirmation-particles" aria-hidden="true">
                <span /><span /><span /><span /><span /><span />
              </div>

              <h1 className="mt-6 text-center text-[22px] font-bold tracking-tight text-[var(--color-foreground)] sm:text-[26px]">
                Compra realizada com sucesso!
              </h1>
              <p className="mt-2 text-center text-[15px] leading-relaxed text-[var(--color-muted-foreground)]">
                Sua assinatura esta ativa. Bem-vindo a plataforma.
              </p>

              {/* Receipt card */}
              <div className="confirmation-receipt mt-8 w-full">
                {/* Receipt header */}
                <div className="flex items-center gap-3 border-b border-dashed border-[var(--color-border)] pb-4">
                  <div className="flex size-9 items-center justify-center rounded-lg bg-[var(--color-primary-soft)]">
                    <Shield className="size-4 text-[var(--color-primary)]" />
                  </div>
                  <div>
                    <p className="text-[13px] font-semibold text-[var(--color-foreground)]">
                      Comprovante de Pagamento
                    </p>
                    <p className="text-[11px] text-[var(--color-muted-foreground)]">
                      Transacao aprovada e confirmada
                    </p>
                  </div>
                  <div className="ml-auto">
                    <span className="confirmation-status-badge confirmation-status-paid">
                      Aprovado
                    </span>
                  </div>
                </div>

                {/* Receipt body */}
                <div className="mt-4 space-y-3">
                  {product && (
                    <div className="confirmation-receipt-row">
                      <span className="confirmation-receipt-label">Produto</span>
                      <span className="confirmation-receipt-value">{product.name}</span>
                    </div>
                  )}
                  <div className="confirmation-receipt-row">
                    <span className="confirmation-receipt-label">Forma de pagamento</span>
                    <span className="confirmation-receipt-value">{paymentLabel}</span>
                  </div>
                  <div className="confirmation-receipt-row">
                    <span className="confirmation-receipt-label">Parcelas</span>
                    <span className="confirmation-receipt-value">{installmentLabel}</span>
                  </div>

                  {/* Divider */}
                  <div className="h-px bg-[var(--color-border)]" />

                  <div className="confirmation-receipt-row">
                    <span className="confirmation-receipt-label font-semibold">Total</span>
                    <span className="text-[16px] font-bold tabular-nums text-[var(--color-foreground)]">
                      {totalLabel}
                    </span>
                  </div>
                </div>

                {/* Order ID */}
                {shortOrderId && (
                  <div className="mt-4 flex items-center justify-between rounded-lg bg-[var(--color-muted)] px-3 py-2.5">
                    <div>
                      <p className="text-[10px] font-medium uppercase tracking-wider text-[var(--color-muted-foreground)]">
                        ID do pedido
                      </p>
                      <p className="mt-0.5 font-mono text-[12px] font-medium text-[var(--color-foreground)]">
                        {shortOrderId}
                      </p>
                    </div>
                    <button
                      className="flex size-7 items-center justify-center rounded-md text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-border)] hover:text-[var(--color-foreground)]"
                      title="Copiar ID do pedido"
                    >
                      <Copy className="size-3.5" />
                    </button>
                  </div>
                )}
              </div>

              {/* Email notice */}
              <div className="confirmation-email-notice mt-6">
                <Mail className="size-4 shrink-0 text-[var(--color-primary)]" />
                <p className="text-[13px] leading-snug text-[var(--color-muted-foreground)]">
                  Enviamos um email de boas-vindas com suas <strong className="font-semibold text-[var(--color-foreground)]">credenciais de acesso</strong>.
                </p>
              </div>

              {/* CTA */}
              <Link href={`${appUrl}/login`} className="mt-8 w-full">
                <button className="cta-primary w-full" type="button">
                  Acessar a Plataforma
                  <ArrowRight className="size-4" />
                </button>
              </Link>

              {/* Trust footer */}
              <div className="mt-5 flex items-center justify-center gap-1.5 text-[11px] text-[var(--color-muted-foreground)]">
                <Shield className="size-3" />
                Transacao protegida com criptografia de ponta a ponta
              </div>
            </div>
          )}

          {/* ─── Pending ─── */}
          {isPending && (
            <div className="stagger-children flex flex-col items-center">
              {/* Animated pending icon */}
              <div className="confirmation-icon-pending">
                <div className="confirmation-icon-pulse" />
                <Clock className="relative z-10 size-7 text-[var(--color-warning)]" strokeWidth={2} />
              </div>

              <h1 className="mt-6 text-center text-[22px] font-bold tracking-tight text-[var(--color-foreground)] sm:text-[26px]">
                Pagamento em processamento
              </h1>
              <p className="mt-2 max-w-sm text-center text-[15px] leading-relaxed text-[var(--color-muted-foreground)]">
                Seu pagamento esta sendo processado. Apos a confirmacao, seu acesso sera liberado automaticamente.
              </p>

              {/* Pending receipt */}
              <div className="confirmation-receipt mt-8 w-full">
                <div className="flex items-center gap-3 border-b border-dashed border-[var(--color-border)] pb-4">
                  <div className="flex size-9 items-center justify-center rounded-lg bg-[#FEF3C7]">
                    <Clock className="size-4 text-[var(--color-warning)]" />
                  </div>
                  <div>
                    <p className="text-[13px] font-semibold text-[var(--color-foreground)]">
                      Aguardando Confirmacao
                    </p>
                    <p className="text-[11px] text-[var(--color-muted-foreground)]">
                      O pagamento sera confirmado em instantes
                    </p>
                  </div>
                  <div className="ml-auto">
                    <span className="confirmation-status-badge confirmation-status-pending">
                      Processando
                    </span>
                  </div>
                </div>

                {shortOrderId && (
                  <div className="mt-4 flex items-center justify-between rounded-lg bg-[var(--color-muted)] px-3 py-2.5">
                    <div>
                      <p className="text-[10px] font-medium uppercase tracking-wider text-[var(--color-muted-foreground)]">
                        ID do pedido
                      </p>
                      <p className="mt-0.5 font-mono text-[12px] font-medium text-[var(--color-foreground)]">
                        {shortOrderId}
                      </p>
                    </div>
                    <button
                      className="flex size-7 items-center justify-center rounded-md text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-border)] hover:text-[var(--color-foreground)]"
                      title="Copiar ID do pedido"
                    >
                      <Copy className="size-3.5" />
                    </button>
                  </div>
                )}
              </div>

              {/* Email notice */}
              <div className="confirmation-email-notice mt-6">
                <Mail className="size-4 shrink-0 text-[var(--color-primary)]" />
                <p className="text-[13px] leading-snug text-[var(--color-muted-foreground)]">
                  Voce recebera um email assim que o pagamento for <strong className="font-semibold text-[var(--color-foreground)]">confirmado</strong>.
                </p>
              </div>

              {/* CTA */}
              <Link href={`${appUrl}/login`} className="mt-8 w-full">
                <button className="cta-primary w-full" type="button">
                  Ir para o Portal
                  <ArrowRight className="size-4" />
                </button>
              </Link>
            </div>
          )}

          {/* ─── Failed ─── */}
          {isFailed && (
            <div className="stagger-children flex flex-col items-center">
              {/* Failed icon */}
              <div className="confirmation-icon-failed">
                <AlertTriangle className="relative z-10 size-7 text-white" strokeWidth={2.5} />
              </div>

              <h1 className="mt-6 text-center text-[22px] font-bold tracking-tight text-[var(--color-foreground)] sm:text-[26px]">
                Pagamento nao aprovado
              </h1>
              <p className="mt-2 max-w-sm text-center text-[15px] leading-relaxed text-[var(--color-muted-foreground)]">
                Infelizmente seu pagamento nao foi aprovado. Verifique os dados ou tente outra forma de pagamento.
              </p>

              {/* Failed receipt */}
              <div className="confirmation-receipt confirmation-receipt-failed mt-8 w-full">
                <div className="flex items-center gap-3">
                  <div className="flex size-9 items-center justify-center rounded-lg bg-red-50">
                    <AlertTriangle className="size-4 text-[var(--color-error)]" />
                  </div>
                  <div>
                    <p className="text-[13px] font-semibold text-[var(--color-foreground)]">
                      Transacao Recusada
                    </p>
                    <p className="text-[11px] text-[var(--color-muted-foreground)]">
                      O pagamento nao pode ser processado
                    </p>
                  </div>
                  <div className="ml-auto">
                    <span className="confirmation-status-badge confirmation-status-failed">
                      Recusado
                    </span>
                  </div>
                </div>

                {shortOrderId && (
                  <div className="mt-4 rounded-lg bg-[var(--color-muted)] px-3 py-2.5">
                    <p className="text-[10px] font-medium uppercase tracking-wider text-[var(--color-muted-foreground)]">
                      ID do pedido
                    </p>
                    <p className="mt-0.5 font-mono text-[12px] font-medium text-[var(--color-foreground)]">
                      {shortOrderId}
                    </p>
                  </div>
                )}
              </div>

              {/* Suggestions */}
              <div className="mt-6 w-full space-y-2">
                <p className="text-[12px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                  O que voce pode fazer
                </p>
                <div className="space-y-1.5">
                  {[
                    "Verifique se os dados do cartao estao corretos",
                    "Tente com outro cartao de credito",
                    "Use o Pix como alternativa",
                  ].map((tip) => (
                    <div key={tip} className="flex items-start gap-2 text-[13px] text-[var(--color-muted-foreground)]">
                      <Sparkles className="mt-0.5 size-3.5 shrink-0 text-[var(--color-primary)]" />
                      {tip}
                    </div>
                  ))}
                </div>
              </div>

              {/* CTA */}
              <Link href={`/${slug}/pagamento`} className="mt-8 w-full">
                <button className="cta-primary w-full" type="button">
                  <RotateCcw className="size-4" />
                  Tentar novamente
                </button>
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
