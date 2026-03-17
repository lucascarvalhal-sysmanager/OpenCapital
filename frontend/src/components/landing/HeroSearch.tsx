"use client";

import { useState, useRef, useEffect } from "react";
import { Search } from "lucide-react";

interface SearchSuggestion {
  symbol: string;
  name: string;
  type: string;
}

const SUGGESTIONS: SearchSuggestion[] = [
  { symbol: "PETR4", name: "Petrobras PN", type: "Acao" },
  { symbol: "VALE3", name: "Vale ON", type: "Acao" },
  { symbol: "ITUB4", name: "Itau Unibanco PN", type: "Acao" },
  { symbol: "BBDC4", name: "Bradesco PN", type: "Acao" },
  { symbol: "HGLG11", name: "CSHG Logistica", type: "FII" },
  { symbol: "IVVB11", name: "iShares S&P 500", type: "BDR/ETF" },
  { symbol: "BTC", name: "Bitcoin", type: "Crypto" },
  { symbol: "ETH", name: "Ethereum", type: "Crypto" },
];

export function HeroSearch() {
  const [query, setQuery] = useState("");
  const [focused, setFocused] = useState(false);
  const wrapperRef = useRef<HTMLDivElement>(null);

  const filtered = query.length > 0
    ? SUGGESTIONS.filter(
        (s) =>
          s.symbol.toLowerCase().includes(query.toLowerCase()) ||
          s.name.toLowerCase().includes(query.toLowerCase()),
      ).slice(0, 5)
    : [];

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setFocused(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const showDropdown = focused && filtered.length > 0;

  return (
    <div ref={wrapperRef} className="relative mx-auto w-full max-w-xl">
      <div
        className={`flex items-center gap-3 rounded-xl border bg-card/50 px-4 py-3 backdrop-blur-sm transition-all duration-200 ${
          focused
            ? "border-primary/40 shadow-glow"
            : "border-border hover:border-border-hover"
        }`}
      >
        <Search className="size-4 shrink-0 text-muted-foreground/40" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => setFocused(true)}
          placeholder="Busque por uma acao, FII, BDR ou criptoativo..."
          className="flex-1 bg-transparent font-mono text-[13px] text-foreground placeholder:text-muted-foreground/25 focus:outline-none"
        />
        {query && (
          <button
            type="button"
            onClick={() => setQuery("")}
            className="text-[11px] text-muted-foreground/30 transition-colors hover:text-foreground/60"
          >
            Limpar
          </button>
        )}
      </div>

      {/* Dropdown */}
      {showDropdown && (
        <div className="absolute top-full z-50 mt-1 w-full rounded-xl border border-border bg-card shadow-lg">
          {filtered.map((s) => (
            <button
              key={s.symbol}
              type="button"
              className="flex w-full items-center justify-between px-4 py-2.5 text-left transition-colors first:rounded-t-xl last:rounded-b-xl hover:bg-muted/30"
              onClick={() => {
                setQuery(s.symbol);
                setFocused(false);
              }}
            >
              <div className="flex items-center gap-3">
                <span className="font-mono text-[13px] font-semibold text-foreground">
                  {s.symbol}
                </span>
                <span className="text-[12px] text-muted-foreground/50">
                  {s.name}
                </span>
              </div>
              <span className="rounded bg-muted/40 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wider text-muted-foreground/40">
                {s.type}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
