import { Lock, ShieldCheck, Sparkles } from "lucide-react";

export function SecurityBadges() {
  return (
    <div className="flex items-center justify-center gap-10 py-5">
      <div className="flex flex-col items-center gap-2 text-center">
        <div className="flex size-10 items-center justify-center rounded-xl bg-[var(--color-primary-soft)]">
          <Lock className="size-[16px] text-[var(--color-primary)]" />
        </div>
        <span className="text-[11px] leading-tight text-[var(--color-muted-foreground)]">
          Compra<br /><span className="font-semibold text-[var(--color-foreground)]">Segura</span>
        </span>
      </div>

      <div className="flex flex-col items-center gap-2 text-center">
        <div className="flex size-10 items-center justify-center rounded-xl bg-[#EFF6FF]">
          <Sparkles className="size-[16px] text-[#227BFD]" />
        </div>
        <span className="text-[11px] leading-tight text-[var(--color-muted-foreground)]">
          Conteudo<br /><span className="font-semibold text-[var(--color-foreground)]">Exclusivo</span>
        </span>
      </div>

      <div className="flex flex-col items-center gap-2 text-center">
        <div className="flex size-10 items-center justify-center rounded-xl bg-[#FEF3C7]">
          <ShieldCheck className="size-[16px] text-[#D97706]" />
        </div>
        <span className="text-[11px] leading-tight text-[var(--color-muted-foreground)]">
          Dados<br /><span className="font-semibold text-[var(--color-foreground)]">Protegidos</span>
        </span>
      </div>
    </div>
  );
}
