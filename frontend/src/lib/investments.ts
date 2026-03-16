export type InvestmentPeriod = "7d" | "30d" | "90d" | "ytd" | "all";

export type InvestmentData = {
  investmentId: string;
  itemId: string;
  name: string;
  type: string;
  subtype: string | null;
  amount: number;
  balance: number;
  amountOriginal: number | null;
  amountProfit: number | null;
  currencyCode: string;
  value: number | null;
  quantity: number | null;
  rate: number | null;
  rateType: string | null;
  annualRate: number | null;
  status: string;
  dueDate: string | null;
  issuer: string | null;
  institutionName: string | null;
  lastSyncAt: string | null;
};

export type TransactionData = {
  transactionId: string;
  investmentId: string;
  itemId: string;
  type: string;
  amount: number;
  date: string;
  tradeDate: string | null;
  quantity: number | null;
  value: number | null;
  description: string | null;
};

export type PortfolioTypeBreakdown = {
  type: string;
  label: string;
  balance: number;
  count: number;
};

export type PortfolioSummary = {
  totalBalance: number;
  byType: PortfolioTypeBreakdown[];
  institutionsCount: number;
  investmentsCount: number;
};

export const INVESTMENT_TYPE_LABELS: Record<string, string> = {
  FIXED_INCOME: "Renda Fixa",
  SECURITY: "Titulos",
  MUTUAL_FUND: "Fundos",
  EQUITY: "Acoes",
  ETF: "ETFs",
  COE: "COE",
};

export const TRANSACTION_TYPE_LABELS: Record<string, string> = {
  BUY: "Compra",
  SELL: "Venda",
  TAX: "Imposto",
  TRANSFER: "Transferencia",
};

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(value);
}

export function formatDate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function formatDateTime(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function getPeriodLabel(period: InvestmentPeriod): string {
  const labels: Record<InvestmentPeriod, string> = {
    "7d": "7 dias",
    "30d": "30 dias",
    "90d": "90 dias",
    ytd: "Este ano",
    all: "Todos",
  };
  return labels[period];
}
