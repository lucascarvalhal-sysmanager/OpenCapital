"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";

import { AgentPage } from "@/components/agents/AgentPage";
import type { AgentDetail, AgentStreamEvent } from "@/components/agents/types";
import { useWebSocket } from "@/hooks/use-websocket";
import { apiRequest } from "@/lib/api-client";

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

export default function AgentDetailRoute() {
  const params = useParams<{ id: string }>();
  const agentId = params?.id ?? "";
  const [agent, setAgent] = useState<AgentDetail | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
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

  const { status: streamStatus, error: streamError, sendAgentRequest, reconnect } = useWebSocket({
    agentId,
    enabled: Boolean(agentId),
    onEvent: (event) => {
      setStreamEvents((prev) => [...prev.slice(-39), event]);
      const recommendationIdFromStream = event.payload["recommendation_id"];
      if (event.type === "agent_response" && typeof recommendationIdFromStream === "string") {
        setRecommendationId(recommendationIdFromStream);
      }
      if (event.type === "agent_response" && firstUserMessageRef.current && sessionId) {
        const currentSessionId = sessionId;
        if (!titleGeneratedRef.current.has(currentSessionId)) {
          titleGeneratedRef.current.add(currentSessionId);
          const agentText = String(event.payload["output"] ?? event.payload["detail"] ?? "");
          void generateSessionTitle(agentId, currentSessionId, firstUserMessageRef.current, agentText);
          firstUserMessageRef.current = null;
        }
      }
    },
  });


  async function listAgentSessions(id: string): Promise<AgentSessionItem[]> {
    if (!id) return [];
    const payload = await apiRequest<AgentSessionListPayload>(`/api/v1/agents/${id}/sessions`);
    const list = Array.isArray(payload.sessions) ? payload.sessions : [];
    setSessions(list);
    for (const s of list) {
      if (s.name && s.name !== "Nova conversa") {
        titleGeneratedRef.current.add(s.session_id);
      }
    }
    return list;
  }

  async function createAgentSession(id: string) {
    if (!id) return null;
    const payload = await apiRequest<AgentSessionPayload>(`/api/v1/agents/${id}/sessions`, {
      method: "POST",
      body: { state: {} },
    });
    await listAgentSessions(id);
    setSessionId(payload.session_id);
    firstUserMessageRef.current = null;
    return payload.session_id;
  }

  async function generateSessionTitle(id: string, targetSessionId: string, userMessage: string, agentResponse: string) {
    try {
      const result = await apiRequest<AgentSessionTitlePayload>(
        `/api/v1/agents/${id}/sessions/${targetSessionId}/generate-title`,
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

  async function loadSession(id: string, targetSessionId: string) {
    if (!id || !targetSessionId) return;
    try {
      const payload = await apiRequest<AgentSessionDetailPayload>(
        `/api/v1/agents/${id}/sessions/${targetSessionId}`,
      );
      // Debug: log raw engine events to understand their structure
      console.log("[loadSession] raw payload.events:", JSON.stringify(payload.events, null, 2));

      const events: AgentStreamEvent[] = [];
      if (Array.isArray(payload.events)) {
        for (const engineEvent of payload.events) {
          if (!engineEvent || typeof engineEvent !== "object") continue;
          const evt = engineEvent as Record<string, unknown>;
          const author = typeof evt.author === "string" ? evt.author : null;
          const content = evt.content as Record<string, unknown> | null | undefined;
          const contentRole = content && typeof content.role === "string" ? content.role : null;
          const parts = content && Array.isArray(content.parts) ? (content.parts as Array<Record<string, unknown>>) : null;

          // Detect user events: author === "user" OR content.role === "user"
          const isUser = author === "user" || contentRole === "user";

          // If no parts, try to extract text from other fields (defensive)
          if (!parts || parts.length === 0) {
            // Some events may carry text at the event level (e.g., message field)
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

          // Extract inlineData/inline_data (images) from parts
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
            // Strip [SESSION_STATE]...[/SESSION_STATE] prefix injected by backend
            joinedText = joinedText.replace(/^\[SESSION_STATE\][\s\S]*?\[\/SESSION_STATE\]\s*/i, "").trim();
            // Strip image placeholder texts from old messages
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
            // For agent events, filter out thought parts before passing through
            const filteredParts = parts.filter((p) => p.thought !== true);
            if (filteredParts.length === 0 && textParts.length === 0) continue;

            // Try to detect structured JSON in the assistant's text.
            // This mirrors the backend's _normalize_adk_events which parses JSON
            // and wraps it in the canonical envelope {kind, data, renderer_key}.
            const fullText = textParts.join("\n\n");
            let parsedJson: unknown = null;
            if (fullText) {
              try {
                parsedJson = JSON.parse(fullText);
              } catch {
                // Not JSON — render as markdown
              }
            }

            if (parsedJson && typeof parsedJson === "object") {
              events.push({
                type: "agent_response",
                payload: {
                  result: {
                    kind: "structured_json",
                    data: parsedJson,
                    ...(agent?.rendererKey ? { renderer_key: agent.rendererKey } : {}),
                  },
                },
              });
            } else {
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
      }
      console.log("[loadSession] parsed events count:", events.length);
      setStreamEvents(events);
    } catch (err) {
      console.error("[loadSession] error:", err);
      setStreamEvents([]);
    }
  }

  async function deleteAgentSession(id: string, targetSessionId: string) {
    if (!id || !targetSessionId) return;
    await apiRequest(`/api/v1/agents/${id}/sessions/${targetSessionId}`, {
      method: "DELETE",
    });
    const list = await listAgentSessions(id);
    if (targetSessionId === sessionId) {
      const nextSession = list.find((item) => item.session_id !== targetSessionId) ?? null;
      if (nextSession) {
        setSessionId(nextSession.session_id);
      } else {
        const created = await createAgentSession(id);
        setSessionId(created);
      }
      setStreamEvents([]);
    }
  }

  async function submitFeedback() {
    if (!agentId || !recommendationId) return;
    setIsSubmittingFeedback(true);
    setFeedbackSuccessMessage(null);
    setFeedbackErrorMessage(null);
    try {
      await apiRequest(`/api/v1/agents/${agentId}/feedback`, {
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
    if (!agentId) {
      setAgent(null);
      setIsLoading(false);
      return;
    }

    let cancelled = false;

    async function load() {
      setIsLoading(true);
      setError(null);
      setSessionId(null);
      setSessions([]);
      setRecommendationId(null);
      setFeedbackComment("");
      setFeedbackSuccessMessage(null);
      setFeedbackErrorMessage(null);
      setStreamEvents([]);
      try {
        const payload = await apiRequest<AgentDetailPayload>(`/api/v1/agents/${agentId}`);
        if (cancelled) return;
        setAgent(payload.agent ?? null);
        const existingSessions = await listAgentSessions(agentId);
        let activeSessionId: string | null = existingSessions[0]?.session_id ?? null;
        if (!activeSessionId) {
          activeSessionId = (await createAgentSession(agentId)) ?? null;
        } else {
          setSessionId(activeSessionId);
          await loadSession(agentId, activeSessionId);
        }
      } catch (err) {
        if (cancelled) return;
        const message = err instanceof Error ? err.message : "Falha ao carregar agente";
        if (message.toLowerCase().includes("nao encontrado")) {
          setAgent(null);
          setError(null);
        } else {
          setError(message);
        }
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void load();

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [agentId]);

  return (
    <main className="h-screen overflow-hidden">
      <div className="mx-auto h-full px-6 py-4">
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
            setStreamEvents([]);
            setSessionId(nextSessionId);
            setRecommendationId(null);
            setFeedbackComment("");
            setFeedbackSuccessMessage(null);
            setFeedbackErrorMessage(null);
            firstUserMessageRef.current = null;
            void loadSession(agentId, nextSessionId);
          }}
          onCreateSession={() => {
            void createAgentSession(agentId);
          }}
          onDeleteSession={(targetSessionId) => {
            void deleteAgentSession(agentId, targetSessionId);
          }}
          streamEvents={streamEvents}
          streamStatus={streamStatus}
          streamError={streamError}
          onStreamReconnect={reconnect}
          chatKey={sessionId ?? "no-session"}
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
        />
      </div>
    </main>
  );
}
