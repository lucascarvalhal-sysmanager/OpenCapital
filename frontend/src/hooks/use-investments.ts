"use client";

import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "../lib/api-client";
import type {
  InvestmentData,
  InvestmentPeriod,
  PortfolioSummary,
  TransactionData,
} from "../lib/investments";

type RawInvestment = {
  investment_id: string;
  item_id: string;
  name: string;
  type: string;
  subtype: string | null;
  amount: number;
  balance: number;
  amount_original: number | null;
  amount_profit: number | null;
  currency_code: string;
  value: number | null;
  quantity: number | null;
  rate: number | null;
  rate_type: string | null;
  annual_rate: number | null;
  status: string;
  due_date: string | null;
  issuer: string | null;
  institution_name: string | null;
  last_sync_at: string | null;
};

type RawTransaction = {
  transaction_id: string;
  investment_id: string;
  item_id: string;
  type: string;
  amount: number;
  date: string;
  trade_date: string | null;
  quantity: number | null;
  value: number | null;
  description: string | null;
};

type RawPortfolioSummary = {
  total_balance: number;
  by_type: Array<{
    type: string;
    label: string;
    balance: number;
    count: number;
  }>;
  institutions_count: number;
  investments_count: number;
};

function normalizeInvestment(raw: RawInvestment): InvestmentData {
  return {
    investmentId: raw.investment_id,
    itemId: raw.item_id,
    name: raw.name,
    type: raw.type,
    subtype: raw.subtype,
    amount: raw.amount,
    balance: raw.balance,
    amountOriginal: raw.amount_original,
    amountProfit: raw.amount_profit,
    currencyCode: raw.currency_code,
    value: raw.value,
    quantity: raw.quantity,
    rate: raw.rate,
    rateType: raw.rate_type,
    annualRate: raw.annual_rate,
    status: raw.status,
    dueDate: raw.due_date,
    issuer: raw.issuer,
    institutionName: raw.institution_name,
    lastSyncAt: raw.last_sync_at,
  };
}

function normalizeTransaction(raw: RawTransaction): TransactionData {
  return {
    transactionId: raw.transaction_id,
    investmentId: raw.investment_id,
    itemId: raw.item_id,
    type: raw.type,
    amount: raw.amount,
    date: raw.date,
    tradeDate: raw.trade_date,
    quantity: raw.quantity,
    value: raw.value,
    description: raw.description,
  };
}

function normalizePortfolio(raw: RawPortfolioSummary): PortfolioSummary {
  return {
    totalBalance: raw.total_balance,
    byType: raw.by_type,
    institutionsCount: raw.institutions_count,
    investmentsCount: raw.investments_count,
  };
}

export function useInvestments() {
  const [investments, setInvestments] = useState<InvestmentData[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [transactions, setTransactions] = useState<TransactionData[]>([]);
  const [isTransactionsLoading, setIsTransactionsLoading] = useState(true);
  const [transactionsError, setTransactionsError] = useState<string | null>(
    null,
  );
  const [txnPeriod, setTxnPeriod] = useState<InvestmentPeriod>("30d");
  const [txnItemId, setTxnItemId] = useState<string | null>(null);

  const [summary, setSummary] = useState<PortfolioSummary | null>(null);
  const [isSummaryLoading, setIsSummaryLoading] = useState(true);
  const [summaryError, setSummaryError] = useState<string | null>(null);

  const fetchInvestments = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await apiRequest<{ investments: RawInvestment[] }>(
        "/api/v1/pluggy/investments",
      );
      setInvestments(data.investments.map(normalizeInvestment));
    } catch {
      setError("Falha ao carregar investimentos.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  const fetchTransactions = useCallback(
    async (period: InvestmentPeriod, itemId: string | null) => {
      setIsTransactionsLoading(true);
      setTransactionsError(null);
      try {
        const params = new URLSearchParams({ period });
        if (itemId) params.set("item_id", itemId);
        const data = await apiRequest<{ transactions: RawTransaction[] }>(
          `/api/v1/pluggy/transactions?${params.toString()}`,
        );
        setTransactions(data.transactions.map(normalizeTransaction));
      } catch {
        setTransactionsError("Falha ao carregar transacoes.");
      } finally {
        setIsTransactionsLoading(false);
      }
    },
    [],
  );

  const fetchSummary = useCallback(async () => {
    setIsSummaryLoading(true);
    setSummaryError(null);
    try {
      const data = await apiRequest<RawPortfolioSummary>(
        "/api/v1/pluggy/portfolio/summary",
      );
      setSummary(normalizePortfolio(data));
    } catch {
      setSummaryError("Falha ao carregar resumo.");
    } finally {
      setIsSummaryLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchInvestments();
    void fetchSummary();
  }, [fetchInvestments, fetchSummary]);

  useEffect(() => {
    void fetchTransactions(txnPeriod, txnItemId);
  }, [txnPeriod, txnItemId, fetchTransactions]);

  return {
    investments,
    isLoading,
    error,
    transactions,
    isTransactionsLoading,
    transactionsError,
    txnPeriod,
    txnItemId,
    summary,
    isSummaryLoading,
    summaryError,
    setTxnPeriod,
    setTxnItemId: (id: string | null) => {
      setTxnItemId(id);
    },
    reload: () => {
      void fetchInvestments();
      void fetchSummary();
      void fetchTransactions(txnPeriod, txnItemId);
    },
  };
}
