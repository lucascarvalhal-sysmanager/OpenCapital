import { Lock, ShieldCheck, Star } from "lucide-react";

export function SecurityBadges() {
  return (
    <div className="flex flex-wrap items-center justify-center gap-6 py-4">
      <div className="flex flex-col items-center gap-1.5 text-center">
        <Lock className="size-5 badge-icon-green" />
        <span className="text-xs text-muted-foreground">
          Sua compra<br /><strong className="text-foreground">Segura</strong>
        </span>
      </div>
      <div className="flex flex-col items-center gap-1.5 text-center">
        <Star className="size-5 badge-icon-blue" />
        <span className="text-xs text-muted-foreground">
          Conteudo 100%<br /><strong className="text-foreground">Exclusivo</strong>
        </span>
      </div>
      <div className="flex flex-col items-center gap-1.5 text-center">
        <ShieldCheck className="size-5 badge-icon-red" />
        <span className="text-xs text-muted-foreground">
          Seus dados<br /><strong className="text-foreground">Protegidos</strong>
        </span>
      </div>
    </div>
  );
}
