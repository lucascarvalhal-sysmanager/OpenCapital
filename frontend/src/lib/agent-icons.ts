import {
  Activity,
  Bot,
  Brain,
  CandlestickChart,
  type LucideIcon,
  Newspaper,
  PieChart,
  Sparkles,
  Target,
  TrendingUp,
  Zap,
  LineChart,
  MonitorPlay,
} from "lucide-react";

export type AgentIconKey = string;

const ICON_MAP: Record<string, LucideIcon> = {
  bot: Bot,
  brain: Brain,
  "candlestick-chart": CandlestickChart,
  newspaper: Newspaper,
  "pie-chart": PieChart,
  sparkles: Sparkles,
  target: Target,
  "trending-up": TrendingUp,
  activity: Activity,
  zap: Zap,
  "line-chart": LineChart,
  "print-and-trade": MonitorPlay,
};

export const AVAILABLE_ICONS: { value: string; label: string }[] = [
  { value: "bot", label: "Bot" },
  { value: "brain", label: "Cerebro" },
  { value: "candlestick-chart", label: "Candlestick" },
  { value: "newspaper", label: "Jornal" },
  { value: "pie-chart", label: "Pizza" },
  { value: "sparkles", label: "Estrelas" },
  { value: "target", label: "Alvo" },
  { value: "trending-up", label: "Tendencia" },
  { value: "activity", label: "Atividade" },
  { value: "zap", label: "Raio" },
  { value: "line-chart", label: "Linha" },
  { value: "print-and-trade", label: "Print & Trade (Custom Logo)" },
];

export function resolveIcon(key: string | undefined | null): LucideIcon {
  if (!key) return Bot;
  return ICON_MAP[key] ?? Bot;
}

export const AVAILABLE_COLORS: { value: string; label: string; preview: string }[] = [
  { value: "primary", label: "Verde (padrao)", preview: "bg-primary" },
  { value: "profit", label: "Verde claro", preview: "bg-profit" },
  { value: "info", label: "Azul", preview: "bg-info" },
  { value: "caution", label: "Amarelo", preview: "bg-caution" },
  { value: "loss", label: "Vermelho", preview: "bg-loss" },
  { value: "black", label: "Preto", preview: "bg-black" },
];

export function resolveColorClasses(color: string | undefined | null): {
  text: string;
  bg: string;
  border: string;
} {
  switch (color) {
    case "profit":
      return { text: "text-profit", bg: "bg-profit/10", border: "border-profit/30" };
    case "info":
      return { text: "text-info", bg: "bg-info/10", border: "border-info/30" };
    case "caution":
      return { text: "text-caution", bg: "bg-caution/10", border: "border-caution/30" };
    case "loss":
      return { text: "text-loss", bg: "bg-loss/10", border: "border-loss/30" };
    case "black":
      return { text: "text-foreground", bg: "bg-foreground/10", border: "border-foreground/30" };
    case "primary":
    default:
      return { text: "text-primary", bg: "bg-primary/10", border: "border-primary/30" };
  }
}
