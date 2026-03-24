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

  return (
    <div className="rounded-2xl border border-border bg-[var(--color-sidebar)] p-6">
      {/* Image */}
      {product.image_url ? (
        <div className="relative mb-5 aspect-video overflow-hidden rounded-xl">
          <Image
            src={product.image_url}
            alt={product.name}
            fill
            className="object-cover"
            sizes="(max-width: 768px) 100vw, 40vw"
          />
        </div>
      ) : (
        <div className="mb-5 flex aspect-video items-center justify-center rounded-xl bg-muted">
          <span className="text-4xl font-bold text-muted-foreground/20">
            {product.name.charAt(0)}
          </span>
        </div>
      )}

      {/* Product info */}
      <h2 className="text-xl font-bold text-foreground">{product.name}</h2>
      <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
        {product.description}
      </p>

      {/* Price summary */}
      <div className="mt-5 rounded-xl border border-border bg-white p-4">
        <p className="text-sm font-medium text-muted-foreground">Resumo da compra</p>
        <div className="mt-3 space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Parcelado</span>
            <span className="font-semibold">
              {product.installments}x de {fmtBRL(installmentValue)}
            </span>
          </div>
          <div className="border-t border-border pt-2">
            <div className="flex justify-between text-sm">
              <span className="font-medium text-foreground">Total a vista</span>
              <span className="text-lg font-bold text-primary">
                {fmtBRL(product.price_cash_cents)}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
