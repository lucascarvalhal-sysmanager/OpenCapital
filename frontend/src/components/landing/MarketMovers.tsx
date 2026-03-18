"use client";

import { useState } from "react";

interface Mover {
  symbol: string;
  name: string;
  price: string;
  change: string;
  volume: string;
}

const GAINERS: Mover[] = [
  { symbol: "MGLU3", name: "Magazine Luiza", price: "R$ 12,45", change: "+8,72%", volume: "42,1M" },
  { symbol: "AZUL4", name: "Azul", price: "R$ 4,82", change: "+6,41%", volume: "38,7M" },
  { symbol: "CVCB3", name: "CVC Brasil", price: "R$ 2,35", change: "+5,86%", volume: "22,3M" },
  { symbol: "HAPV3", name: "Hapvida", price: "R$ 3,92", change: "+4,53%", volume: "31,5M" },
  { symbol: "LWSA3", name: "LWSA", price: "R$ 4,18", change: "+3,98%", volume: "15,8M" },
];

const LOSERS: Mover[] = [
  { symbol: "SUZB3", name: "Suzano", price: "R$ 62,30", change: "-4,21%", volume: "28,4M" },
  { symbol: "CSNA3", name: "CSN", price: "R$ 8,95", change: "-3,87%", volume: "19,2M" },
  { symbol: "USIM5", name: "Usiminas", price: "R$ 5,62", change: "-3,44%", volume: "14,7M" },
  { symbol: "GGBR4", name: "Gerdau", price: "R$ 17,85", change: "-2,95%", volume: "21,3M" },
  { symbol: "KLBN11", name: "Klabin", price: "R$ 20,42", change: "-2,58%", volume: "16,9M" },
];

function MoverRow({ mover, isGainer }: { mover: Mover; isGainer: boolean }) {
  return (
    <tr className="border-b border-border/30 transition-colors hover:bg-card/30">
      <td className="py-1.5 pr-3">
        <span className="font-mono text-[13px] font-semibold text-foreground">
          {mover.symbol}
        </span>
        <span className="ml-2 hidden text-[11px] text-muted-foreground/40 sm:inline">
          {mover.name}
        </span>
      </td>
      <td className="py-1.5 pr-3 text-right font-mono text-[13px] text-foreground/70">
        {mover.price}
      </td>
      <td
        className={`py-2.5 pr-3 text-right font-mono text-[13px] font-semibold ${
          isGainer ? "text-profit" : "text-loss"
        }`}
      >
        {mover.change}
      </td>
      <td className="hidden py-1.5 text-right font-mono text-[11px] text-muted-foreground/30 sm:table-cell">
        {mover.volume}
      </td>
    </tr>
  );
}

export function MarketMovers() {
  const [activeTab, setActiveTab] = useState<"gainers" | "losers">("gainers");
  const data = activeTab === "gainers" ? GAINERS : LOSERS;

  return (
    <div className="rounded-xl border border-border bg-card/30">
      {/* Tab header */}
      <div className="flex border-b border-border">
        <button
          type="button"
          onClick={() => setActiveTab("gainers")}
          className={`flex-1 px-3 py-2 text-center font-mono text-[11px] font-semibold uppercase tracking-wider transition-colors ${
            activeTab === "gainers"
              ? "border-b-2 border-profit text-profit"
              : "text-muted-foreground/40 hover:text-muted-foreground/60"
          }`}
        >
          ▲ Maiores Altas
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("losers")}
          className={`flex-1 px-3 py-2 text-center font-mono text-[11px] font-semibold uppercase tracking-wider transition-colors ${
            activeTab === "losers"
              ? "border-b-2 border-loss text-loss"
              : "text-muted-foreground/40 hover:text-muted-foreground/60"
          }`}
        >
          ▼ Maiores Baixas
        </button>
      </div>

      {/* Table */}
      <div className="px-4">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border/50">
              <th className="py-2 text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/30">
                Ativo
              </th>
              <th className="py-2 text-right text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/30">
                Preco
              </th>
              <th className="py-2 text-right text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/30">
                Var %
              </th>
              <th className="hidden py-2 text-right text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/30 sm:table-cell">
                Volume
              </th>
            </tr>
          </thead>
          <tbody>
            {data.map((mover) => (
              <MoverRow
                key={mover.symbol}
                mover={mover}
                isGainer={activeTab === "gainers"}
              />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
