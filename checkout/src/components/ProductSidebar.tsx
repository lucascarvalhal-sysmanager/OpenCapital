import Image from "next/image";
import { fmtBRL } from "@/lib/utils";
import type { Product } from "@/types/product";

type ProductSidebarProps = {
  product: Product;
};

export function ProductSidebar({ product }: ProductSidebarProps) {
  const installmentValue = product.installments > 0
    ? Math.round(product.price_installment_total_cents / product.installments)
    : product.price_cash_cents;

  const cashDiscount = product.price_installment_total_cents > product.price_cash_cents
    ? Math.round((1 - product.price_cash_cents / product.price_installment_total_cents) * 100)
    : 0;

  return (
    <div className="space-y-6">
      {/* Product header */}
      <div className="flex items-start gap-4">
        {product.image_url ? (
          <div className="relative size-16 shrink-0 overflow-hidden rounded-full">
            <Image
              src={product.image_url}
              alt={product.name}
              fill
              className="object-cover"
              sizes="64px"
            />
          </div>
        ) : (
          <div className="flex size-16 shrink-0 items-center justify-center rounded-full bg-muted text-xl font-bold text-muted-foreground/30">
            {product.name.charAt(0)}
          </div>
        )}
        <div>
          <h2 className="text-xl font-bold text-primary">{product.name}</h2>
          <p className="text-sm text-muted-foreground">Por TheOpenCapital</p>
        </div>
      </div>

      {/* Description */}
      <p className="text-sm leading-relaxed text-muted-foreground">
        {product.description}
      </p>

      {/* Plan selection (radio-style, single plan for now) */}
      <div className="rounded-lg border-2 border-primary bg-primary/5 p-3.5">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full border-2 border-primary">
            <div className="size-2.5 rounded-full bg-primary" />
          </div>
          <div className="text-sm">
            <p className="font-semibold text-foreground">Adquira ja!</p>
            <p className="text-muted-foreground">
              Em ate {product.installments}x de {fmtBRL(installmentValue)} ou {fmtBRL(product.price_cash_cents)} a vista
              {cashDiscount > 0 && (
                <span className="ml-1 text-primary">({cashDiscount}% de desconto)</span>
              )}
            </p>
          </div>
        </div>
      </div>

      {/* Purchase summary */}
      <div>
        <p className="mb-3 text-sm font-semibold text-foreground">Resumo da compra</p>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">(-) Descontos</span>
            <span className="text-muted-foreground">R$ 0,00</span>
          </div>
          <button type="button" className="coupon-link">
            Possui cupom de desconto?
          </button>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Creditos aplicados</span>
            <span className="text-muted-foreground">R$ 0,00</span>
          </div>
          <div className="flex justify-between border-t border-border pt-3">
            <span className="text-base font-bold text-foreground">Total</span>
            <span className="text-base font-bold text-foreground">
              {product.installments}x de {fmtBRL(installmentValue)}
            </span>
          </div>
        </div>
      </div>

      {/* Benefits */}
      <div>
        <p className="mb-3 text-sm font-semibold text-foreground">
          Confira tudo que voce vai receber ao garantir hoje:
        </p>
        <ul className="space-y-2 text-sm text-muted-foreground">
          <li className="flex items-start gap-2">
            <span className="mt-1 text-primary">•</span>
            12 meses de acesso completo
          </li>
          <li className="flex items-start gap-2">
            <span className="mt-1 text-primary">•</span>
            Tutorial completo para configurar seu ambiente
          </li>
          <li className="flex items-start gap-2">
            <span className="mt-1 text-primary">•</span>
            Canal no Telegram exclusivo
          </li>
          <li className="flex items-start gap-2">
            <span className="mt-1 text-primary">•</span>
            Acesso a todos os agentes de IA
          </li>
        </ul>
      </div>

      {/* Legal disclaimer */}
      <p className="text-[11px] leading-relaxed text-muted-foreground/60">
        Este e um conteudo oferecido por THEOPENCAPITAL TECNOLOGIA LTDA, e acessado atraves da plataforma TheOpenCapital.
        A expertise do profissional em sua area de atuacao nao implica necessariamente o sucesso da estrategia vinculada na campanha,
        nao devendo ser interpretada como uma promessa de retorno financeiro.
      </p>
    </div>
  );
}
