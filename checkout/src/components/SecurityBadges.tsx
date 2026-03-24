import { Lock, ShieldCheck, Sparkles } from "lucide-react";

export function SecurityBadges() {
  return (
    <div className="flex items-center justify-center gap-8 py-5">
      <div className="flex flex-col items-center gap-1.5 text-center">
        <div className="flex size-9 items-center justify-center rounded-full bg-[#ECFDF5]">
          <Lock className="size-[16px] text-[#10B981]" />
        </div>
        <span className="text-[11px] leading-tight text-[var(--color-muted-foreground)]">
          Sua compra<br /><span className="font-semibold text-[var(--color-foreground)]">Segura</span>
        </span>
      </div>

      <div className="flex flex-col items-center gap-1.5 text-center">
        <div className="flex size-9 items-center justify-center rounded-full bg-[#EFF6FF]">
          <Sparkles className="size-[16px] text-[#3B82F6]" />
        </div>
        <span className="text-[11px] leading-tight text-[var(--color-muted-foreground)]">
          Conteudo 100%<br /><span className="font-semibold text-[var(--color-foreground)]">Exclusivo</span>
        </span>
      </div>

      <div className="flex flex-col items-center gap-1.5 text-center">
        <div className="flex size-9 items-center justify-center rounded-full bg-[#FEF2F2]">
          <ShieldCheck className="size-[16px] text-[#EF4444]" />
        </div>
        <span className="text-[11px] leading-tight text-[var(--color-muted-foreground)]">
          Seus dados<br /><span className="font-semibold text-[var(--color-foreground)]">Protegidos</span>
        </span>
      </div>
    </div>
  );
}
