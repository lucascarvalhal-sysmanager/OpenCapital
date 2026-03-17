"use client";

import { useState } from "react";

interface ChartPeriod {
  label: string;
  key: string;
}

const PERIODS: ChartPeriod[] = [
  { label: "1D", key: "1d" },
  { label: "1S", key: "1w" },
  { label: "1M", key: "1m" },
  { label: "3M", key: "3m" },
  { label: "1A", key: "1y" },
  { label: "MAX", key: "max" },
];

// Demo data per period
const CHART_DATA: Record<string, number[]> = {
  "1d": [130100, 130250, 130180, 130400, 130350, 130600, 130500, 130750, 130900, 131000, 130800, 131100, 131050, 131200, 131245],
  "1w": [128500, 129000, 128800, 129500, 130000, 129800, 130500, 131000, 130600, 131245],
  "1m": [126000, 127500, 126800, 128000, 127200, 129000, 128500, 130000, 129500, 131000, 130200, 131245],
  "3m": [122000, 123500, 125000, 124000, 126500, 125500, 128000, 127000, 129500, 130000, 131245],
  "1y": [115000, 118000, 116500, 120000, 122000, 119500, 124000, 126000, 123500, 128000, 130000, 131245],
  "max": [70000, 80000, 75000, 90000, 95000, 85000, 100000, 110000, 105000, 115000, 120000, 125000, 128000, 131245],
};

function renderChartPath(
  data: number[],
  width: number,
  height: number,
  padding: number,
): { line: string; area: string; min: number; max: number; last: number } {
  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const innerW = width - padding * 2;
  const innerH = height - padding * 2;
  const step = innerW / (data.length - 1);

  const points = data.map((v, i) => ({
    x: padding + i * step,
    y: padding + innerH - ((v - min) / range) * innerH,
  }));

  const line = points.map((p, i) => `${i === 0 ? "M" : "L"}${p.x},${p.y}`).join(" ");
  const area = `${line} L${points[points.length - 1].x},${height} L${points[0].x},${height} Z`;

  return { line, area, min, max, last: data[data.length - 1] };
}

export function MarketChart() {
  const [period, setPeriod] = useState("1d");
  const data = CHART_DATA[period] ?? CHART_DATA["1d"];

  const w = 600;
  const h = 200;
  const pad = 8;
  const { line, area, last } = renderChartPath(data, w, h, pad);
  const isUp = data[data.length - 1] >= data[0];
  const color = isUp ? "var(--color-profit)" : "var(--color-loss)";
  const gradId = `chart-grad-${period}`;

  return (
    <div className="rounded-xl border border-border bg-card/30">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border/50 px-4 py-3">
        <div>
          <h3 className="font-mono text-[13px] font-semibold text-foreground">
            IBOV — Ibovespa
          </h3>
          <div className="mt-0.5 flex items-center gap-2">
            <span className="font-mono text-price text-foreground">
              {last.toLocaleString("pt-BR")}
            </span>
            <span
              className={`font-mono text-[12px] font-medium ${isUp ? "text-profit" : "text-loss"}`}
            >
              {isUp ? "▲" : "▼"} {isUp ? "+0,85%" : "-0,85%"}
            </span>
          </div>
        </div>

        {/* Period selector */}
        <div className="flex gap-1">
          {PERIODS.map((p) => (
            <button
              key={p.key}
              type="button"
              onClick={() => setPeriod(p.key)}
              className={`rounded-md px-2.5 py-1 font-mono text-[11px] font-semibold transition-colors ${
                period === p.key
                  ? "bg-primary/15 text-primary"
                  : "text-muted-foreground/30 hover:text-muted-foreground/60"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {/* Chart */}
      <div className="px-2 py-4">
        <svg
          viewBox={`0 0 ${w} ${h}`}
          className="w-full"
          preserveAspectRatio="none"
        >
          <defs>
            <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={color} stopOpacity="0.15" />
              <stop offset="100%" stopColor={color} stopOpacity="0" />
            </linearGradient>
          </defs>
          {/* Grid lines */}
          {[0.25, 0.5, 0.75].map((pct) => (
            <line
              key={pct}
              x1={pad}
              y1={pad + (h - pad * 2) * pct}
              x2={w - pad}
              y2={pad + (h - pad * 2) * pct}
              stroke="rgba(255,255,255,0.04)"
              strokeDasharray="4 4"
            />
          ))}
          {/* Area fill */}
          <path d={area} fill={`url(#${gradId})`} />
          {/* Line */}
          <path d={line} fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round" />
          {/* End dot */}
          <circle
            cx={w - pad}
            cy={pad}
            r="3"
            fill={color}
            className="animate-pulse-green"
          />
        </svg>
      </div>
    </div>
  );
}
