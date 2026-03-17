"use client";

import { useEffect, useRef } from "react";

interface TickerItem {
  symbol: string;
  name: string;
  value: string;
  change: string;
  changePercent: string;
  up: boolean;
}

const DEMO_TICKERS: TickerItem[] = [
  { symbol: "IBOV", name: "Ibovespa", value: "131.245", change: "+1.102", changePercent: "+0,85%", up: true },
  { symbol: "USD/BRL", name: "Dolar", value: "5,6842", change: "-0,0321", changePercent: "-0,56%", up: false },
  { symbol: "EUR/BRL", name: "Euro", value: "6,2015", change: "+0,0147", changePercent: "+0,24%", up: true },
  { symbol: "S&P 500", name: "S&P 500", value: "5.638,94", change: "+23,41", changePercent: "+0,42%", up: true },
  { symbol: "BTC", name: "Bitcoin", value: "US$ 84.230", change: "+1.450", changePercent: "+1,75%", up: true },
  { symbol: "ETH", name: "Ethereum", value: "US$ 1.942", change: "-28,50", changePercent: "-1,45%", up: false },
  { symbol: "PETR4", name: "Petrobras", value: "R$ 36,82", change: "+0,45", changePercent: "+1,24%", up: true },
  { symbol: "VALE3", name: "Vale", value: "R$ 54,10", change: "-0,78", changePercent: "-1,42%", up: false },
  { symbol: "IFIX", name: "IFIX", value: "3.412,50", change: "+12,30", changePercent: "+0,36%", up: true },
  { symbol: "DI FUT", name: "DI Jan/27", value: "14,82%", change: "-0,05", changePercent: "-0,34%", up: false },
];

function TickerItemDisplay({ item }: { item: TickerItem }) {
  return (
    <span className="inline-flex shrink-0 items-center gap-2 px-4">
      <span className="font-mono text-[11px] font-semibold text-foreground/80">
        {item.symbol}
      </span>
      <span className="font-mono text-[11px] text-foreground/50">
        {item.value}
      </span>
      <span
        className={`font-mono text-[11px] font-medium ${
          item.up ? "text-profit" : "text-loss"
        }`}
      >
        {item.up ? "▲" : "▼"} {item.changePercent}
      </span>
      <span className="text-border-hover">│</span>
    </span>
  );
}

export function TickerTape() {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;

    let animationId: number;
    let offset = 0;
    const speed = 0.5;

    function tick() {
      offset += speed;
      // Reset when first copy scrolls completely off
      const halfWidth = el!.scrollWidth / 2;
      if (offset >= halfWidth) {
        offset -= halfWidth;
      }
      el!.style.transform = `translateX(-${offset}px)`;
      animationId = requestAnimationFrame(tick);
    }

    animationId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animationId);
  }, []);

  // Duplicate items for seamless loop
  const items = [...DEMO_TICKERS, ...DEMO_TICKERS];

  return (
    <div className="w-full overflow-hidden border-b border-border bg-graphite/50">
      <div className="relative h-8 overflow-hidden">
        <div ref={scrollRef} className="flex h-full items-center whitespace-nowrap will-change-transform">
          {items.map((item, i) => (
            <TickerItemDisplay key={`${item.symbol}-${i}`} item={item} />
          ))}
        </div>
      </div>
    </div>
  );
}
