"use client";

import { FormEvent, type ReactNode, useEffect, useMemo, useState } from "react";

import {
  getAgentsRegistry,
  invokeAgentMessage,
  type AgentRegistryItem,
} from "@/lib/agents";

type ChatRole = "user" | "agent" | "system";

type ChatMessage = {
  id: string;
  role: ChatRole;
  content: string;
};

function toText(value: unknown): string {
  if (value == null) return "";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  if (typeof value === "object") {
    const maybe = value as Record<string, unknown>;
    if (typeof maybe.text === "string") return maybe.text;
    if (typeof maybe.message === "string") return maybe.message;
    const content = maybe.content;
    if (content && typeof content === "object") {
      const parts = (content as Record<string, unknown>).parts;
      if (Array.isArray(parts)) {
        const collected = parts
          .map((part) => {
            if (part && typeof part === "object") {
              const text = (part as Record<string, unknown>).text;
              if (typeof text === "string") return text;
            }
            return "";
          })
          .filter(Boolean);
        if (collected.length > 0) return collected.join("\n");
      }
    }
  }
  try {
    return JSON.stringify(value);
  } catch {
    return "Resposta recebida";
  }
}

function splitTableLine(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isTableSeparator(line: string): boolean {
  const cleaned = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return cleaned.length > 0 && cleaned.split("|").every((part) => /^:?-{3,}:?$/.test(part.trim()));
}

function isImageLine(line: string): boolean {
  return /^!\[[^\]]*]\([^)]+\)$/.test(line.trim());
}

function renderInlineMarkdown(text: string): ReactNode {
  const out: ReactNode[] = [];
  const pattern = /(!\[[^\]]*]\([^)]+\)|\[[^\]]+]\([^)]+\)|\*\*[^*]+\*\*|`[^`]+`)/g;
  let cursor = 0;
  let match: RegExpExecArray | null = pattern.exec(text);
  let key = 0;

  while (match) {
    if (match.index > cursor) {
      out.push(<span key={`txt-${key++}`}>{text.slice(cursor, match.index)}</span>);
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      out.push(<strong key={`b-${key++}`}>{token.slice(2, -2)}</strong>);
    } else if (token.startsWith("`") && token.endsWith("`")) {
      out.push(
        <code key={`c-${key++}`} className="rounded bg-black/10 px-1 py-0.5">
          {token.slice(1, -1)}
        </code>
      );
    } else if (token.startsWith("[")) {
      const link = token.match(/^\[([^\]]+)]\(([^)]+)\)$/);
      if (link) {
        out.push(
          <a
            key={`a-${key++}`}
            href={link[2]}
            target="_blank"
            rel="noreferrer"
            className="underline"
          >
            {link[1]}
          </a>
        );
      } else {
        out.push(<span key={`raw-${key++}`}>{token}</span>);
      }
    } else {
      out.push(<span key={`raw-${key++}`}>{token}</span>);
    }
    cursor = match.index + token.length;
    match = pattern.exec(text);
  }

  if (cursor < text.length) {
    out.push(<span key={`tail-${key++}`}>{text.slice(cursor)}</span>);
  }

  return out;
}

function renderChartBlock(raw: string) {
  try {
    const parsed = JSON.parse(raw) as { labels?: string[]; values?: number[]; title?: string };
    const labels = Array.isArray(parsed.labels) ? parsed.labels : [];
    const values = Array.isArray(parsed.values) ? parsed.values : [];
    if (labels.length === 0 || labels.length !== values.length) {
      return (
        <pre className="overflow-x-auto rounded border border-border bg-black/5 p-2 text-xs">{raw}</pre>
      );
    }
    const max = Math.max(...values, 1);
    return (
      <div className="space-y-2 rounded border border-border bg-black/5 p-3">
        {parsed.title ? <p className="text-xs font-semibold">{parsed.title}</p> : null}
        {labels.map((label, idx) => (
          <div key={`${label}-${idx}`} className="space-y-1">
            <div className="flex items-center justify-between text-xs">
              <span>{label}</span>
              <span>{values[idx]}</span>
            </div>
            <div className="h-2 rounded bg-muted">
              <div className="h-2 rounded bg-primary" style={{ width: `${(values[idx] / max) * 100}%` }} />
            </div>
          </div>
        ))}
      </div>
    );
  } catch {
    return <pre className="overflow-x-auto rounded border border-border bg-black/5 p-2 text-xs">{raw}</pre>;
  }
}

function renderMarkdown(text: string) {
  const lines = text.split("\n");
  const blocks: ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const raw = lines[i];
    const line = raw.trim();
    if (!line) {
      i += 1;
      continue;
    }

    if (line.startsWith("```")) {
      const lang = line.slice(3).trim().toLowerCase();
      const codeLines: string[] = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i += 1;
      }
      if (i < lines.length) i += 1;
      const code = codeLines.join("\n");
      blocks.push(
        <div key={`code-${i}`} className="space-y-1">
          {lang ? <p className="text-xs uppercase text-muted-foreground">{lang}</p> : null}
          {lang === "chart" ? (
            renderChartBlock(code)
          ) : (
            <pre className="overflow-x-auto rounded border border-border bg-black/5 p-2 text-xs">{code}</pre>
          )}
        </div>
      );
      continue;
    }

    if (isImageLine(line)) {
      const img = line.match(/^!\[([^\]]*)]\(([^)]+)\)$/);
      if (img) {
        blocks.push(
          <figure key={`img-${i}`} className="space-y-1">
            <img src={img[2]} alt={img[1] || "Imagem do agente"} className="max-h-80 rounded border border-border" />
            {img[1] ? <figcaption className="text-xs text-muted-foreground">{img[1]}</figcaption> : null}
          </figure>
        );
      }
      i += 1;
      continue;
    }

    if (line.includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
      const header = splitTableLine(line);
      const rows: string[][] = [];
      i += 2;
      while (i < lines.length && lines[i].includes("|")) {
        rows.push(splitTableLine(lines[i]));
        i += 1;
      }
      blocks.push(
        <div key={`tbl-${i}`} className="overflow-x-auto">
          <table className="min-w-full border-collapse text-xs">
            <thead>
              <tr>
                {header.map((cell, idx) => (
                  <th key={`th-${idx}`} className="border border-border bg-black/5 px-2 py-1 text-left">
                    {renderInlineMarkdown(cell)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, ridx) => (
                <tr key={`tr-${ridx}`}>
                  {header.map((_, cidx) => (
                    <td key={`td-${ridx}-${cidx}`} className="border border-border px-2 py-1 align-top">
                      {renderInlineMarkdown(row[cidx] ?? "")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    if (/^#{1,3}\s+/.test(line)) {
      const level = line.match(/^#+/)?.[0].length ?? 1;
      const content = line.replace(/^#{1,3}\s+/, "");
      if (level === 1) blocks.push(<h2 key={`h-${i}`} className="text-base font-semibold">{renderInlineMarkdown(content)}</h2>);
      else if (level === 2) blocks.push(<h3 key={`h-${i}`} className="text-sm font-semibold">{renderInlineMarkdown(content)}</h3>);
      else blocks.push(<h4 key={`h-${i}`} className="text-sm font-medium">{renderInlineMarkdown(content)}</h4>);
      i += 1;
      continue;
    }

    if (line.startsWith("* ") || line.startsWith("- ")) {
      const items: string[] = [];
      while (i < lines.length) {
        const current = lines[i].trim();
        if (current.startsWith("* ") || current.startsWith("- ")) {
          items.push(current.slice(2));
          i += 1;
          continue;
        }
        break;
      }
      blocks.push(
        <ul key={`ul-${i}`} className="list-disc space-y-1 pl-5">
          {items.map((item, idx) => (
            <li key={`li-${idx}`}>{renderInlineMarkdown(item)}</li>
          ))}
        </ul>
      );
      continue;
    }

    if (line.startsWith(">")) {
      blocks.push(
        <blockquote key={`q-${i}`} className="border-l-2 border-border pl-3 text-muted-foreground">
          {renderInlineMarkdown(line.replace(/^>\s?/, ""))}
        </blockquote>
      );
      i += 1;
      continue;
    }

    blocks.push(
      <p key={`p-${i}`} className="whitespace-pre-wrap">
        {renderInlineMarkdown(raw)}
      </p>
    );
    i += 1;
  }
  return <div className="space-y-2">{blocks}</div>;
}

type AgentChatProps = {
  initialAgentName?: string;
};

export function AgentChat({ initialAgentName }: AgentChatProps) {
  const [agents, setAgents] = useState<AgentRegistryItem[]>([]);
  const [loadingAgents, setLoadingAgents] = useState(true);
  const [selectedAgent, setSelectedAgent] = useState(initialAgentName ?? "");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getAgentsRegistry()
      .then((response) => {
        if (!active) return;
        const activeAgents = response.items.filter((item) => item.status === "active");
        setAgents(activeAgents);
        if (!selectedAgent && activeAgents.length > 0) {
          setSelectedAgent(activeAgents[0].name);
        }
      })
      .catch(() => {
        if (!active) return;
        setError("Nao foi possivel carregar os agentes.");
      })
      .finally(() => {
        if (active) setLoadingAgents(false);
      });
    return () => {
      active = false;
    };
  }, [selectedAgent]);

  const canSend = useMemo(
    () => !isSending && selectedAgent.length > 0 && input.trim().length > 0,
    [input, isSending, selectedAgent]
  );

  async function ensureSession(agentName: string): Promise<string> {
    if (sessionId) return sessionId;
    if (agentName.toLowerCase().includes("recomendacao")) {
      return "";
    }
    return "";
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSend) return;
    const prompt = input.trim();
    const agentName = selectedAgent;
    setInput("");
    setError(null);
    setIsSending(true);
    setMessages((prev) => [
      ...prev,
      {
        id: `user-${Date.now()}`,
        role: "user",
        content: prompt,
      },
    ]);

    try {
      const currentSessionId = await ensureSession(agentName);
      const response = await invokeAgentMessage({
        agentName,
        sessionId: currentSessionId || undefined,
        message: prompt,
      });
      setSessionId(response.sessionId ?? currentSessionId);
      if (response.status === "degraded") {
        setMessages((prev) => [
          ...prev,
          {
            id: `agent-${Date.now()}`,
            role: "system",
            content: response.message ?? "Agente indisponivel no momento.",
          },
        ]);
      } else {
        setMessages((prev) => [
          ...prev,
          {
            id: `agent-${Date.now()}`,
            role: "agent",
            content: toText(response.result) || "Sem conteudo na resposta.",
          },
        ]);
      }
    } catch {
      setError("Falha ao conversar com o agente.");
    } finally {
      setIsSending(false);
    }
  }

  function resetConversation(nextAgentName: string) {
    setSelectedAgent(nextAgentName);
    setSessionId(null);
    setMessages([]);
    setError(null);
  }

  if (loadingAgents) {
    return (
      <section className="rounded-lg border border-border bg-card p-4">
        <h1 className="text-xl font-semibold">Chat com Agente</h1>
        <p className="mt-2 text-sm text-muted-foreground">Carregando agentes...</p>
      </section>
    );
  }

  return (
    <section className="rounded-lg border border-border bg-card p-4">
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className="text-xl font-semibold">Chat com Agente</h1>
          <p className="text-sm text-muted-foreground">
            Conversa com memoria por sessao usando o Agent Engine.
          </p>
        </div>
        <label className="text-sm">
          <span className="mb-1 block text-muted-foreground">Agente</span>
          <select
            value={selectedAgent}
            onChange={(e) => resetConversation(e.target.value)}
            className="min-w-64 rounded border border-border bg-background px-3 py-2"
          >
            {agents.map((agent) => (
              <option key={agent.id} value={agent.name}>
                {agent.name}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="mt-4 rounded border border-border bg-background p-3 text-xs text-muted-foreground">
        Sessao atual: {sessionId ?? "nao iniciada"}
      </div>

      <div role="log" className="mt-4 min-h-72 space-y-2 rounded border border-border bg-background p-3">
        {messages.length === 0 ? (
          <p className="text-sm text-muted-foreground">Envie uma mensagem para iniciar.</p>
        ) : (
          messages.map((item) => (
            <div
              key={item.id}
              className={`rounded p-2 text-sm ${
                item.role === "user"
                  ? "ml-auto max-w-[85%] bg-primary/10"
                  : item.role === "agent"
                    ? "max-w-[85%] bg-muted"
                    : "max-w-full border border-dashed border-border text-muted-foreground"
              }`}
            >
              {item.role === "agent" ? renderMarkdown(item.content) : item.content}
            </div>
          ))
        )}
      </div>

      <form onSubmit={handleSubmit} className="mt-4 space-y-2">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Digite sua pergunta..."
          className="h-24 w-full rounded border border-border bg-background px-3 py-2 text-sm"
        />
        <div className="flex items-center justify-between">
          <button
            type="submit"
            disabled={!canSend}
            className="rounded bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground disabled:opacity-60"
          >
            {isSending ? "Enviando..." : "Enviar mensagem"}
          </button>
          {error ? <p className="text-sm text-destructive">{error}</p> : null}
        </div>
      </form>
    </section>
  );
}
