"use client";

import { useMemo } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type ChartType = "bar" | "line" | "area" | "pie";

type ChartSpec = {
  type: ChartType;
  title?: string;
  data: Record<string, unknown>[];
  xKey?: string;
  yKeys?: string[];
};

const CHART_COLORS = [
  "var(--color-signal-green)",
  "var(--color-info)",
  "var(--color-profit)",
  "var(--color-caution)",
  "var(--color-loss)",
  "var(--color-mint-glow)",
  "var(--color-steel)",
];

const TOOLTIP_STYLE = {
  contentStyle: {
    background: "var(--bg-secondary)",
    border: "1px solid var(--border-default)",
    borderRadius: 8,
    fontSize: 12,
    color: "var(--text-primary)",
  },
  itemStyle: { color: "var(--text-secondary)" },
  labelStyle: { color: "var(--text-primary)", fontWeight: 600, marginBottom: 2 },
};

const AXIS_STYLE = {
  tick: { fill: "var(--text-tertiary)", fontSize: 11 },
  axisLine: { stroke: "var(--border-default)" },
  tickLine: false as const,
};

const GRID_STYLE = {
  strokeDasharray: "3 3",
  stroke: "var(--border-default)",
};

export function parseChartSpec(raw: string): ChartSpec | null {
  try {
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    if (!Array.isArray(parsed.data) || parsed.data.length === 0) return null;

    const type = (typeof parsed.type === "string" ? parsed.type : "bar") as ChartType;
    if (!["bar", "line", "area", "pie"].includes(type)) return null;

    const data = parsed.data as Record<string, unknown>[];
    const firstRow = data[0];
    const allKeys = Object.keys(firstRow);

    const xKey = typeof parsed.xKey === "string" ? parsed.xKey : allKeys[0];
    const yKeys = Array.isArray(parsed.yKeys)
      ? (parsed.yKeys as string[])
      : allKeys.filter((k) => k !== xKey && typeof firstRow[k] === "number");

    if (yKeys.length === 0 && type !== "pie") return null;

    return {
      type,
      title: typeof parsed.title === "string" ? parsed.title : undefined,
      data,
      xKey,
      yKeys,
    };
  } catch {
    return null;
  }
}

function BarChartView({ spec }: { spec: ChartSpec }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={spec.data} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
        <CartesianGrid {...GRID_STYLE} />
        <XAxis dataKey={spec.xKey} {...AXIS_STYLE} />
        <YAxis {...AXIS_STYLE} />
        <Tooltip {...TOOLTIP_STYLE} />
        {(spec.yKeys ?? []).length > 1 && (
          <Legend
            wrapperStyle={{ fontSize: 11, color: "var(--text-secondary)" }}
          />
        )}
        {(spec.yKeys ?? []).map((key, i) => (
          <Bar
            key={key}
            dataKey={key}
            fill={CHART_COLORS[i % CHART_COLORS.length]}
            radius={[4, 4, 0, 0]}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

function LineChartView({ spec }: { spec: ChartSpec }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <LineChart data={spec.data} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
        <CartesianGrid {...GRID_STYLE} />
        <XAxis dataKey={spec.xKey} {...AXIS_STYLE} />
        <YAxis {...AXIS_STYLE} />
        <Tooltip {...TOOLTIP_STYLE} />
        {(spec.yKeys ?? []).length > 1 && (
          <Legend wrapperStyle={{ fontSize: 11, color: "var(--text-secondary)" }} />
        )}
        {(spec.yKeys ?? []).map((key, i) => (
          <Line
            key={key}
            dataKey={key}
            stroke={CHART_COLORS[i % CHART_COLORS.length]}
            strokeWidth={2}
            dot={{ r: 3, fill: CHART_COLORS[i % CHART_COLORS.length] }}
            activeDot={{ r: 5 }}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

function AreaChartView({ spec }: { spec: ChartSpec }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <AreaChart data={spec.data} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
        <defs>
          {(spec.yKeys ?? []).map((key, i) => (
            <linearGradient key={key} id={`gradient-${key}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={CHART_COLORS[i % CHART_COLORS.length]} stopOpacity={0.3} />
              <stop offset="95%" stopColor={CHART_COLORS[i % CHART_COLORS.length]} stopOpacity={0} />
            </linearGradient>
          ))}
        </defs>
        <CartesianGrid {...GRID_STYLE} />
        <XAxis dataKey={spec.xKey} {...AXIS_STYLE} />
        <YAxis {...AXIS_STYLE} />
        <Tooltip {...TOOLTIP_STYLE} />
        {(spec.yKeys ?? []).length > 1 && (
          <Legend wrapperStyle={{ fontSize: 11, color: "var(--text-secondary)" }} />
        )}
        {(spec.yKeys ?? []).map((key, i) => (
          <Area
            key={key}
            dataKey={key}
            type="monotone"
            stroke={CHART_COLORS[i % CHART_COLORS.length]}
            strokeWidth={2}
            fill={`url(#gradient-${key})`}
          />
        ))}
      </AreaChart>
    </ResponsiveContainer>
  );
}

function PieChartView({ spec }: { spec: ChartSpec }) {
  const valueKey = spec.yKeys?.[0] ?? "value";
  const nameKey = spec.xKey ?? "name";
  return (
    <ResponsiveContainer width="100%" height={240}>
      <PieChart>
        <Tooltip {...TOOLTIP_STYLE} />
        <Legend wrapperStyle={{ fontSize: 11, color: "var(--text-secondary)" }} />
        <Pie
          data={spec.data}
          dataKey={valueKey}
          nameKey={nameKey}
          cx="50%"
          cy="50%"
          outerRadius={80}
          innerRadius={40}
          strokeWidth={0}
          label={({ name, percent }) =>
            `${name} ${((percent ?? 0) * 100).toFixed(0)}%`
          }
          labelLine={{ stroke: "var(--text-tertiary)" }}
        >
          {spec.data.map((_, i) => (
            <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
          ))}
        </Pie>
      </PieChart>
    </ResponsiveContainer>
  );
}

const CHART_VIEWS: Record<ChartType, React.ComponentType<{ spec: ChartSpec }>> = {
  bar: BarChartView,
  line: LineChartView,
  area: AreaChartView,
  pie: PieChartView,
};

export function ChatChart({ spec }: { spec: ChartSpec }) {
  const ChartView = useMemo(() => CHART_VIEWS[spec.type] ?? BarChartView, [spec.type]);

  return (
    <div className="my-2 overflow-hidden rounded-xl border border-border bg-background/60 last:mb-0 dark:bg-black/20">
      {spec.title && (
        <div className="border-b border-border px-3 py-2">
          <p className="text-caption font-semibold text-foreground">{spec.title}</p>
        </div>
      )}
      <div className="px-2 py-3">
        <ChartView spec={spec} />
      </div>
    </div>
  );
}
