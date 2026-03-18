"use client";

interface IndexCard {
  symbol: string;
  name: string;
  value: string;
  change: string;
  changePercent: string;
  up: boolean;
  sparkline: number[];
}

const INDICES: IndexCard[] = [
  {
    symbol: "IBOV",
    name: "Ibovespa",
    value: "131.245",
    change: "+1.102,30",
    changePercent: "+0,85%",
    up: true,
    sparkline: [126, 127, 126.5, 128, 129, 128.5, 130, 129, 131, 131.2],
  },
  {
    symbol: "S&P 500",
    name: "Standard & Poor's",
    value: "5.638,94",
    change: "+23,41",
    changePercent: "+0,42%",
    up: true,
    sparkline: [5600, 5610, 5605, 5620, 5615, 5630, 5625, 5635, 5640, 5639],
  },
  {
    symbol: "USD/BRL",
    name: "Dolar Comercial",
    value: "5,6842",
    change: "-0,0321",
    changePercent: "-0,56%",
    up: false,
    sparkline: [5.72, 5.71, 5.73, 5.70, 5.71, 5.69, 5.70, 5.68, 5.69, 5.68],
  },
  {
    symbol: "BTC/USD",
    name: "Bitcoin",
    value: "84.230",
    change: "+1.450,00",
    changePercent: "+1,75%",
    up: true,
    sparkline: [82000, 82500, 82200, 83000, 82800, 83500, 83200, 84000, 83800, 84230],
  },
];

function MiniSparkline({ data, up }: { data: number[]; up: boolean }) {
  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const h = 32;
  const w = 80;
  const step = w / (data.length - 1);

  const points = data
    .map((v, i) => `${i * step},${h - ((v - min) / range) * h}`)
    .join(" ");

  const color = up ? "var(--color-profit)" : "var(--color-loss)";

  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="shrink-0">
      <polyline
        points={points}
        fill="none"
        stroke={color}
        strokeWidth="1.5"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function MarketIndices() {
  return (
    <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
      {INDICES.map((idx) => (
        <div
          key={idx.symbol}
          className="group rounded-lg border border-border bg-card/40 px-3 py-2.5 transition-all duration-200 hover:border-border-hover hover:shadow-glow"
        >
          <div className="flex items-center justify-between">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <p className="font-mono text-[11px] font-bold text-foreground/80">
                  {idx.symbol}
                </p>
                <span
                  className={`font-mono text-[11px] font-semibold ${
                    idx.up ? "text-profit" : "text-loss"
                  }`}
                >
                  {idx.up ? "▲" : "▼"} {idx.changePercent}
                </span>
              </div>
              <p className="font-mono text-[14px] font-semibold text-foreground">
                {idx.value}
              </p>
            </div>
            <MiniSparkline data={idx.sparkline} up={idx.up} />
          </div>
        </div>
      ))}
    </div>
  );
}
