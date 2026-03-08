import { Children, isValidElement, memo } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

import { cn } from "@/lib/utils";

import { ChatChart, parseChartSpec } from "./ChatChart";

type ChatMarkdownProps = {
  children: string;
  className?: string;
};

function extractTextContent(node: React.ReactNode): string {
  if (typeof node === "string") return node;
  if (typeof node === "number") return String(node);
  if (!isValidElement(node)) return "";
  const children = (node.props as { children?: React.ReactNode }).children;
  if (!children) return "";
  return Children.toArray(children).map(extractTextContent).join("");
}

function isNumericish(value: string): boolean {
  const trimmed = value.trim();
  if (!trimmed) return false;
  return /^[R$€£¥]?\s*-?[\d.,]+%?$/.test(trimmed);
}

function detectValueSentiment(value: string): "gain" | "loss" | null {
  const trimmed = value.trim();
  if (/^-/.test(trimmed.replace(/^[R$€£¥]\s*/, ""))) return "loss";
  if (/^\+/.test(trimmed)) return "gain";
  return null;
}

const CHART_LANGUAGES = new Set(["chart", "chart-bar", "chart-line", "chart-area", "chart-pie"]);

function resolveChartType(lang: string): string {
  const parts = lang.split("-");
  return parts[1] ?? "bar";
}

const components: Components = {
  p({ children }) {
    return <p className="mb-2 last:mb-0">{children}</p>;
  },
  strong({ children }) {
    return <strong className="font-semibold text-foreground">{children}</strong>;
  },
  em({ children }) {
    return <em className="italic text-muted-foreground">{children}</em>;
  },
  a({ href, children }) {
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className="font-medium text-primary underline underline-offset-2 hover:text-primary/80"
      >
        {children}
      </a>
    );
  },
  h1({ children }) {
    return <h1 className="mb-2 mt-4 text-lg font-bold first:mt-0">{children}</h1>;
  },
  h2({ children }) {
    return <h2 className="mb-2 mt-3 text-base font-bold first:mt-0">{children}</h2>;
  },
  h3({ children }) {
    return <h3 className="mb-1.5 mt-2.5 text-sm font-bold first:mt-0">{children}</h3>;
  },
  h4({ children }) {
    return <h4 className="mb-1 mt-2 text-sm font-semibold first:mt-0">{children}</h4>;
  },
  ul({ children }) {
    return <ul className="mb-2 ml-4 list-disc space-y-1 last:mb-0 [&_ul]:mb-0 [&_ul]:mt-1">{children}</ul>;
  },
  ol({ children }) {
    return <ol className="mb-2 ml-4 list-decimal space-y-1 last:mb-0 [&_ol]:mb-0 [&_ol]:mt-1">{children}</ol>;
  },
  li({ children }) {
    return <li className="pl-0.5">{children}</li>;
  },
  blockquote({ children }) {
    return (
      <blockquote className="mb-2 border-l-2 border-primary/40 pl-3 italic text-muted-foreground last:mb-0">
        {children}
      </blockquote>
    );
  },
  code({ className, children }) {
    const isBlock = className?.includes("language-");
    if (isBlock) {
      return (
        <code className={cn("text-xs", className)}>
          {children}
        </code>
      );
    }
    return (
      <code className="rounded-md bg-foreground/10 px-1.5 py-0.5 font-mono text-xs text-primary">
        {children}
      </code>
    );
  },
  pre({ children }) {
    // Intercept chart code blocks
    if (isValidElement(children)) {
      const codeProps = children.props as { className?: string; children?: React.ReactNode };
      const lang = (codeProps.className ?? "").replace("language-", "");

      if (CHART_LANGUAGES.has(lang)) {
        const raw = extractTextContent(children).trim();
        // Inject chart type if not specified in JSON
        let jsonWithType = raw;
        try {
          const parsed = JSON.parse(raw) as Record<string, unknown>;
          if (!parsed.type) {
            parsed.type = resolveChartType(lang);
            jsonWithType = JSON.stringify(parsed);
          }
        } catch {
          // keep original
        }
        const spec = parseChartSpec(jsonWithType);
        if (spec) return <ChatChart spec={spec} />;
      }
    }

    return (
      <pre className="mb-2 overflow-x-auto rounded-lg bg-background/80 p-3 font-mono text-xs leading-relaxed last:mb-0 dark:bg-black/30">
        {children}
      </pre>
    );
  },
  table({ children }) {
    return (
      <div className="my-2 overflow-x-auto rounded-xl border border-border last:mb-0">
        <table className="w-full border-collapse text-xs">{children}</table>
      </div>
    );
  },
  thead({ children }) {
    return (
      <thead className="bg-muted/60 dark:bg-muted/40">
        {children}
      </thead>
    );
  },
  tbody({ children }) {
    return <tbody className="divide-y divide-border/50">{children}</tbody>;
  },
  tr({ children }) {
    return (
      <tr className="transition-colors hover:bg-muted/30">
        {children}
      </tr>
    );
  },
  th({ children }) {
    return (
      <th className="whitespace-nowrap px-3 py-2 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">
        {children}
      </th>
    );
  },
  td({ children }) {
    const text = extractTextContent(children as React.ReactNode);
    const isNumeric = isNumericish(text);
    const sentiment = isNumeric ? detectValueSentiment(text) : null;

    return (
      <td
        className={cn(
          "whitespace-nowrap px-3 py-2 text-sm",
          isNumeric ? "text-right font-mono tabular-nums" : "text-left",
          sentiment === "gain" && "text-profit font-medium",
          sentiment === "loss" && "text-loss font-medium",
          !sentiment && "text-foreground",
        )}
      >
        {children}
      </td>
    );
  },
  hr() {
    return <hr className="my-3 border-border" />;
  },
  del({ children }) {
    return <del className="text-muted-foreground line-through">{children}</del>;
  },
};

export const ChatMarkdown = memo(function ChatMarkdown({ children, className }: ChatMarkdownProps) {
  return (
    <div className={cn("text-sm leading-relaxed", className)}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {children}
      </ReactMarkdown>
    </div>
  );
});
