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
    <div className="stagger-children space-y-7">
      {/* ── Product identity ── */}
      <div className="flex items-start gap-4">
        {product.image_url ? (
          <div className="relative size-[60px] shrink-0 overflow-hidden rounded-full shadow-[var(--shadow-md)]">
            <Image src={product.image_url} alt={product.name} fill className="object-cover" sizes="60px" />
          </div>
        ) : (
          <div className="flex size-[60px] shrink-0 items-center justify-center rounded-full bg-[var(--color-primary-muted)] text-xl font-bold text-[var(--color-primary)]">
            {product.name.charAt(0)}
          </div>
        )}
        <div>
          <h2 className="text-[20px] font-bold leading-tight text-[var(--color-primary)]">
            {product.name}
          </h2>
          <p className="mt-0.5 text-[13px] text-[var(--color-muted-foreground)]">Por TheOpenCapital</p>
        </div>
      </div>

      {/* ── Description ── */}
      <p className="text-[14px] leading-relaxed text-[var(--color-muted-foreground)]">
        {product.description}
      </p>

      {/* ── Plan selector ── */}
      <div
        className="rounded-xl border-[2px] border-[var(--color-primary)] p-4"
        style={{ background: "var(--color-primary-soft)" }}
      >
        <div className="flex items-start gap-3">
          <div className="mt-[3px] flex size-[20px] shrink-0 items-center justify-center rounded-full border-[2px] border-[var(--color-primary)]">
            <div className="size-[10px] rounded-full bg-[var(--color-primary)]" />
          </div>
          <div>
            <p className="text-[14px] font-semibold text-[var(--color-foreground)]">Adquira ja!</p>
            <p className="mt-0.5 text-[13px] text-[var(--color-muted-foreground)]">
              Em ate {product.installments}x de {fmtBRL(installmentValue)} ou {fmtBRL(product.price_cash_cents)} a vista
              {cashDiscount > 0 && (
                <span className="ml-1 font-medium text-[var(--color-primary)]">({cashDiscount}% off)</span>
              )}
            </p>
          </div>
        </div>
      </div>

      {/* ── Purchase summary ── */}
      <div>
        <p className="mb-3 text-[14px] font-semibold text-[var(--color-foreground)]">Resumo da compra</p>
        <div className="space-y-2.5 text-[13px]">
          <div className="flex justify-between">
            <span className="text-[var(--color-muted-foreground)]">(-) Descontos</span>
            <span className="text-[var(--color-muted-foreground)]">R$ 0,00</span>
          </div>

          <button type="button" className="coupon-link">
            Possui cupom de desconto?
          </button>

          <div className="flex justify-between">
            <span className="text-[var(--color-muted-foreground)]">Creditos aplicados</span>
            <span className="text-[var(--color-muted-foreground)]">R$ 0,00</span>
          </div>

          <div className="flex items-baseline justify-between border-t border-[var(--color-border)] pt-3">
            <span className="text-[15px] font-bold text-[var(--color-foreground)]">Total</span>
            <span className="text-[16px] font-bold text-[var(--color-foreground)]">
              {product.installments}x de {fmtBRL(installmentValue)}
            </span>
          </div>
        </div>
      </div>

      {/* ── Benefits ── */}
      <div>
        <p className="mb-3 text-[14px] font-semibold text-[var(--color-foreground)]">
          Confira tudo que voce vai receber ao garantir hoje:
        </p>
        <ul className="space-y-2.5 text-[13px] text-[var(--color-muted-foreground)]">
          {[
            "12 meses de acesso completo a plataforma",
            "Tutorial completo para configurar seu ambiente",
            "Canal exclusivo no Telegram",
            "Acesso a todos os agentes de IA",
          ].map((item) => (
            <li key={item} className="flex items-start gap-2.5">
              <span className="mt-[2px] text-[var(--color-primary)]">•</span>
              {item}
            </li>
          ))}
        </ul>
      </div>

      {/* ── Legal disclaimer ── */}
      <p className="text-[11px] leading-[1.6] text-[var(--color-muted-foreground)]/50">
        Este e um conteudo oferecido por THEOPENCAPITAL TECNOLOGIA LTDA, e acessado atraves da plataforma TheOpenCapital.
        A expertise do profissional em sua area de atuacao nao implica necessariamente o sucesso da estrategia vinculada na campanha,
        nao devendo ser interpretada como uma promessa de retorno financeiro.
      </p>
    </div>
  );
}
