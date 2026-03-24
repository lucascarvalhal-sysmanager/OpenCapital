import { Lock, ShieldCheck, Star } from "lucide-react";

const BADGES = [
  { icon: Lock, label: "Compra", accent: "Segura" },
  { icon: Star, label: "Conteudo 100%", accent: "Exclusivo" },
  { icon: ShieldCheck, label: "Seus dados", accent: "Protegidos" },
] as const;

export function SecurityBadges() {
  return (
    <div className="flex flex-wrap items-center justify-center gap-4">
      {BADGES.map((badge) => (
        <div
          key={badge.accent}
          className="flex items-center gap-2 rounded-lg border border-border bg-muted/30 px-3 py-2 text-xs text-muted-foreground"
        >
          <badge.icon className="size-4 text-primary" />
          <span>
            {badge.label} <strong className="text-foreground">{badge.accent}</strong>
          </span>
        </div>
      ))}
    </div>
  );
}
