"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Bot, Brain, CandlestickChart, Newspaper, Sparkles } from "lucide-react";

import { AgentPage } from "@/components/agents/AgentPage";
import type { AgentDetail, AgentStreamEvent, AgentSummary } from "@/components/agents/types";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { useWebSocket } from "@/hooks/use-websocket";
import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";

type AgentsPayload = {
  agents?: AgentSummary[];
};

type AgentDetailPayload = {
  agent?: AgentDetail;
};

type AgentSessionPayload = {
  session_id: string;
  name?: string;
};

type AgentSessionTitlePayload = {
  name: string;
};

type AgentSessionItem = {
  session_id: string;
  name: string;
  user_id?: string;
  last_update_time?: number | null;
  status?: string;
};

type AgentSessionListPayload = {
  sessions: AgentSessionItem[];
};

type AgentSessionDetailPayload = {
  session_id: string;
  events: Array<Record<string, unknown>>;
};

function resolveAgentIcon(type: string) {
  const normalized = type.toLowerCase();
  if (normalized.includes("news")) return Newspaper;
  if (normalized.includes("chart") || normalized.includes("trade") || normalized.includes("analysis")) return CandlestickChart;
  if (normalized.includes("recommend")) return Sparkles;
  if (normalized.includes("ia") || normalized.includes("ai")) return Brain;
  return Bot;
}

export default function AgentsListPage() {
  const [agents, setAgents] = useState<AgentSummary[]>([]);
  const [isAgentsLoading, setIsAgentsLoading] = useState<boolean>(true);
  const [agentsError, setAgentsError] = useState<string | null>(null);

  const [selectedAgentId, setSelectedAgentId] = useState<string>("");
  const [agent, setAgent] = useState<AgentDetail | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessions, setSessions] = useState<AgentSessionItem[]>([]);

  const [recommendationId, setRecommendationId] = useState<string | null>(null);
  const [feedbackRating, setFeedbackRating] = useState<number>(5);
  const [feedbackComment, setFeedbackComment] = useState<string>("");
  const [isSubmittingFeedback, setIsSubmittingFeedback] = useState<boolean>(false);
  const [feedbackSuccessMessage, setFeedbackSuccessMessage] = useState<string | null>(null);
  const [feedbackErrorMessage, setFeedbackErrorMessage] = useState<string | null>(null);

  const [streamEvents, setStreamEvents] = useState<AgentStreamEvent[]>([]);
  const firstUserMessageRef = useRef<string | null>(null);
  const titleGeneratedRef = useRef<Set<string>>(new Set());
  const loadTokenRef = useRef<number>(0);

  const { status: streamStatus, error: streamError, sendAgentRequest, reconnect } = useWebSocket({
    agentId: selectedAgentId,
    enabled: Boolean(selectedAgentId),
    onEvent: (event) => {
      setStreamEvents((prev) => [...prev.slice(-39), event]);
      const recommendationIdFromStream = event.payload["recommendation_id"];
      if (event.type === "agent_response" && typeof recommendationIdFromStream === "string") {
        setRecommendationId(recommendationIdFromStream);
      }
      if (event.type === "agent_response" && firstUserMessageRef.current && sessionId && selectedAgentId) {
        const currentSessionId = sessionId;
        if (!titleGeneratedRef.current.has(currentSessionId)) {
          titleGeneratedRef.current.add(currentSessionId);
          const agentText = String(event.payload["output"] ?? event.payload["detail"] ?? "");
          void generateSessionTitle(selectedAgentId, currentSessionId, firstUserMessageRef.current, agentText);
          firstUserMessageRef.current = null;
        }
      }
    },
  });

  async function listAgentSessions(agentId: string): Promise<AgentSessionItem[]> {
    if (!agentId) return [];
    const payload = await apiRequest<AgentSessionListPayload>(`/api/v1/agents/${agentId}/sessions`);
    const list = Array.isArray(payload.sessions) ? payload.sessions : [];
    setSessions(list);
    for (const s of list) {
      if (s.name && s.name !== "Nova conversa") {
        titleGeneratedRef.current.add(s.session_id);
      }
    }
    return list;
  }

  async function createAgentSession(agentId: string) {
    if (!agentId) return null;
    const payload = await apiRequest<AgentSessionPayload>(`/api/v1/agents/${agentId}/sessions`, {
      method: "POST",
      body: { state: {} },
    });
    await listAgentSessions(agentId);
    setSessionId(payload.session_id);
    firstUserMessageRef.current = null;
    return payload.session_id;
  }

  async function generateSessionTitle(agentId: string, targetSessionId: string, userMessage: string, agentResponse: string) {
    try {
      const result = await apiRequest<AgentSessionTitlePayload>(
        `/api/v1/agents/${agentId}/sessions/${targetSessionId}/generate-title`,
        {
          method: "POST",
          body: { user_message: userMessage, agent_response: agentResponse },
        },
      );
      setSessions((prev) =>
        prev.map((s) => (s.session_id === targetSessionId ? { ...s, name: result.name } : s)),
      );
    } catch {
      // fallback silencioso - titulo nao e critico
    }
  }

  async function loadSession(agentId: string, targetSessionId: string) {
    if (!agentId || !targetSessionId) return;
    try {
      const payload = await apiRequest<AgentSessionDetailPayload>(
        `/api/v1/agents/${agentId}/sessions/${targetSessionId}`,
      );

      const events: AgentStreamEvent[] = [];
      if (Array.isArray(payload.events)) {
        for (const engineEvent of payload.events) {
          if (!engineEvent || typeof engineEvent !== "object") continue;
          const evt = engineEvent as Record<string, unknown>;
          const author = typeof evt.author === "string" ? evt.author : null;
          const content = evt.content as Record<string, unknown> | null | undefined;
          const contentRole = content && typeof content.role === "string" ? content.role : null;
          const parts = content && Array.isArray(content.parts) ? (content.parts as Array<Record<string, unknown>>) : null;

          const isUser = author === "user" || contentRole === "user";

          if (!parts || parts.length === 0) {
            const message = typeof evt.message === "string" ? evt.message.trim() : null;
            if (message) {
              events.push({
                type: "agent_response",
                payload: isUser
                  ? { _user_message: message }
                  : { result: { events: [evt] } },
              });
            }
            continue;
          }

          const textParts = parts
            .filter((p) => typeof p.text === "string" && p.text.trim() && p.thought !== true)
            .map((p) => (p.text as string).trim());

          let imageBase64: string | null = null;
          let imageMimeType: string | null = null;
          for (const p of parts) {
            const inlineData =
              (p.inlineData as Record<string, unknown> | undefined) ??
              (p.inline_data as Record<string, unknown> | undefined);
            if (inlineData && typeof inlineData.data === "string") {
              imageBase64 = inlineData.data as string;
              imageMimeType =
                typeof inlineData.mimeType === "string"
                  ? inlineData.mimeType
                  : typeof inlineData.mime_type === "string"
                    ? inlineData.mime_type
                    : null;
              break;
            }
          }

          let joinedText = textParts.join("\n\n");

          if (isUser) {
            joinedText = joinedText.replace(/^\[SESSION_STATE\][\s\S]*?\[\/SESSION_STATE\]\s*/i, "").trim();
            if (/^\(imagem( anexada)?\)$/i.test(joinedText)) {
              joinedText = "";
            }
            if (!joinedText && !imageBase64) continue;
            events.push({
              type: "agent_response",
              payload: {
                _user_message: joinedText,
                ...(imageBase64 ? { _user_image: imageBase64 } : {}),
                ...(imageMimeType ? { _user_image_mime_type: imageMimeType } : {}),
              },
            });
          } else {
            const filteredParts = parts.filter((p) => p.thought !== true);
            if (filteredParts.length === 0 && textParts.length === 0) continue;
            const cleanEvent = {
              ...evt,
              content: { ...content, parts: filteredParts.length > 0 ? filteredParts : parts },
            };
            events.push({
              type: "agent_response",
              payload: { result: { events: [cleanEvent] } },
            });
          }
        }
      }
      setStreamEvents(events);
    } catch {
      setStreamEvents([]);
    }
  }

  async function deleteAgentSession(agentId: string, targetSessionId: string) {
    if (!agentId || !targetSessionId) return;
    await apiRequest(`/api/v1/agents/${agentId}/sessions/${targetSessionId}`, {
      method: "DELETE",
    });
    const list = await listAgentSessions(agentId);
    if (targetSessionId === sessionId) {
      const nextSession = list.find((item) => item.session_id !== targetSessionId) ?? null;
      if (nextSession) {
        setSessionId(nextSession.session_id);
      } else {
        const created = await createAgentSession(agentId);
        setSessionId(created);
      }
      setStreamEvents([]);
    }
  }

  async function submitFeedback() {
    if (!selectedAgentId || !recommendationId) return;
    setIsSubmittingFeedback(true);
    setFeedbackSuccessMessage(null);
    setFeedbackErrorMessage(null);
    try {
      await apiRequest(`/api/v1/agents/${selectedAgentId}/feedback`, {
        method: "POST",
        body: {
          recommendation_id: recommendationId,
          rating: feedbackRating,
          comment: feedbackComment,
        },
      });
      setFeedbackSuccessMessage("Feedback enviado com sucesso.");
      setFeedbackComment("");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Falha ao enviar feedback";
      setFeedbackErrorMessage(message);
    } finally {
      setIsSubmittingFeedback(false);
    }
  }

  useEffect(() => {
    let cancelled = false;

    async function loadAgents() {
      setIsAgentsLoading(true);
      setAgentsError(null);
      try {
        const payload = await apiRequest<AgentsPayload>("/api/v1/agents");
        if (cancelled) return;
        const list = payload.agents ?? [];
        setAgents(list);

        if (!selectedAgentId && list.length > 0) {
          const firstActive = list.find((item) => item.status === "active") ?? list[0];
          setSelectedAgentId(firstActive.id);
        }
      } catch (err) {
        if (cancelled) return;
        setAgentsError(err instanceof Error ? err.message : "Falha ao carregar agentes");
        setAgents([]);
      } finally {
        if (!cancelled) setIsAgentsLoading(false);
      }
    }

    void loadAgents();

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!selectedAgentId) {
      setAgent(null);
      setIsLoading(false);
      return;
    }

    let cancelled = false;
    const loadToken = loadTokenRef.current + 1;
    loadTokenRef.current = loadToken;

    async function loadAgentWorkspace() {
      setIsLoading(true);
      setError(null);
      setSessionId(null);
      setSessions([]);
      setRecommendationId(null);
      setFeedbackComment("");
      setFeedbackSuccessMessage(null);
      setFeedbackErrorMessage(null);
      setStreamEvents([]);
      firstUserMessageRef.current = null;

      try {
        const payload = await apiRequest<AgentDetailPayload>(`/api/v1/agents/${selectedAgentId}`);
        if (cancelled || loadTokenRef.current !== loadToken) return;
        setAgent(payload.agent ?? null);

        const existingSessions = await listAgentSessions(selectedAgentId);
        if (cancelled || loadTokenRef.current !== loadToken) return;

        let activeSessionId: string | null = existingSessions[0]?.session_id ?? null;
        if (!activeSessionId) {
          activeSessionId = (await createAgentSession(selectedAgentId)) ?? null;
          if (cancelled || loadTokenRef.current !== loadToken) return;
        } else {
          setSessionId(activeSessionId);
          await loadSession(selectedAgentId, activeSessionId);
          if (cancelled || loadTokenRef.current !== loadToken) return;
        }
      } catch (err) {
        if (cancelled || loadTokenRef.current !== loadToken) return;
        const message = err instanceof Error ? err.message : "Falha ao carregar agente";
        if (message.toLowerCase().includes("nao encontrado")) {
          setAgent(null);
          setError(null);
        } else {
          setError(message);
        }
      } finally {
        if (!cancelled && loadTokenRef.current === loadToken) {
          setIsLoading(false);
        }
      }
    }

    void loadAgentWorkspace();

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedAgentId]);

  const selectedAgentSummary = useMemo(
    () => agents.find((item) => item.id === selectedAgentId) ?? null,
    [agents, selectedAgentId],
  );

  return (
    <main className="h-screen overflow-hidden">
      <div className="mx-auto flex h-full gap-4 px-6 py-4">
        <aside className="flex w-80 shrink-0 flex-col">
          <div className="px-2 py-1">
            <h1 className="text-data font-semibold">Agentes</h1>
            <p className="mt-1 text-caption text-muted-foreground">Escolha um agente para conversar</p>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto p-2">
            {isAgentsLoading ? (
              <div className="space-y-2 p-1">
                <Skeleton className="h-16 w-full" />
                <Skeleton className="h-16 w-full" />
                <Skeleton className="h-16 w-full" />
              </div>
            ) : null}

            {!isAgentsLoading && agentsError ? (
              <p className="p-3 text-caption text-loss">{agentsError}</p>
            ) : null}

            {!isAgentsLoading && !agentsError && agents.length === 0 ? (
              <p className="p-3 text-caption text-muted-foreground">Nenhum agente disponivel.</p>
            ) : null}

            {!isAgentsLoading && !agentsError && agents.length > 0 ? (
              <div className="space-y-1">
                {agents.map((item) => {
                  const Icon = resolveAgentIcon(item.type);
                  const isSelected = item.id === selectedAgentId;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      className={cn(
                        "w-full rounded-xl border px-3 py-2 text-left transition-colors",
                        isSelected
                          ? "border-primary/30 bg-primary/10"
                          : "border-transparent hover:border-border hover:bg-muted/50",
                      )}
                      onClick={() => setSelectedAgentId(item.id)}
                    >
                      <div className="flex items-start gap-2.5">
                        <div className="flex shrink-0 flex-col items-center gap-1">
                          <div className="mt-0.5 flex size-8 items-center justify-center rounded-lg bg-muted">
                            <Icon className="size-4 text-primary" />
                          </div>
                          <Badge variant={item.status === "active" ? "default" : "secondary"} className="px-1.5 text-[10px]">
                            {item.status === "active" ? "Ativo" : "Inativo"}
                          </Badge>
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-data font-medium">{item.name}</p>
                          <p className="line-clamp-2 text-caption text-muted-foreground">{item.description}</p>
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            ) : null}
          </div>
        </aside>

        <div className="min-w-0 flex-1">
          <AgentPage
            agent={agent}
            isLoading={isLoading}
            error={error}
            recommendationId={recommendationId}
            feedbackRating={feedbackRating}
            feedbackComment={feedbackComment}
            onFeedbackRatingChange={setFeedbackRating}
            onFeedbackCommentChange={setFeedbackComment}
            onSubmitFeedback={() => {
              void submitFeedback();
            }}
            isSubmittingFeedback={isSubmittingFeedback}
            feedbackSuccessMessage={feedbackSuccessMessage}
            feedbackErrorMessage={feedbackErrorMessage}
            sessions={sessions}
            activeSessionId={sessionId}
            onSelectSession={(nextSessionId) => {
              if (!selectedAgentId) return;
              setStreamEvents([]);
              setSessionId(nextSessionId);
              setRecommendationId(null);
              setFeedbackComment("");
              setFeedbackSuccessMessage(null);
              setFeedbackErrorMessage(null);
              firstUserMessageRef.current = null;
              void loadSession(selectedAgentId, nextSessionId);
            }}
            onCreateSession={() => {
              if (!selectedAgentId) return;
              void createAgentSession(selectedAgentId);
            }}
            onDeleteSession={(targetSessionId) => {
              if (!selectedAgentId) return;
              void deleteAgentSession(selectedAgentId, targetSessionId);
            }}
            streamEvents={streamEvents}
            streamStatus={streamStatus}
            streamError={streamError}
            onStreamReconnect={reconnect}
            chatKey={`${selectedAgentSummary?.id ?? "no-agent"}-${sessionId ?? "no-session"}`}
            onSendStreamMessage={(input, imageBase64) => {
              if (sessionId && !titleGeneratedRef.current.has(sessionId) && !firstUserMessageRef.current) {
                firstUserMessageRef.current = input;
              }
              const sent = sendAgentRequest({ input, session_id: sessionId, image_base64: imageBase64 });
              if (!sent) {
                setStreamEvents((prev) => [
                  ...prev.slice(-39),
                  {
                    type: "agent_error",
                    payload: {
                      code: "STREAM_NOT_CONNECTED",
                      detail: "Conexao em tempo real indisponivel. Tente reconectar.",
                    },
                  },
                ]);
              }
            }}
            showSessionsSidebar={false}
          />
        </div>
      </div>
    </main>
  );
}
