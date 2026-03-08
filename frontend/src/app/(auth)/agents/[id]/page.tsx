"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

import { AgentPage } from "@/components/agents/AgentPage";
import type { AgentDetail, AgentStreamEvent } from "@/components/agents/types";
import { useWebSocket } from "@/hooks/use-websocket";
import { ApiError, apiRequest } from "@/lib/api-client";

type AgentDetailPayload = {
  agent?: AgentDetail;
};

type AgentInvokePayload = {
  recommendation_id?: string | null;
  session_id?: string | null;
};

type AgentSessionPayload = {
  session_id: string;
  name?: string;
  conversation_purpose?: string;
};

type AgentSessionItem = {
  session_id: string;
  name: string;
  conversation_purpose?: string | null;
};

type AgentSessionListPayload = {
  sessions: AgentSessionItem[];
};

export default function AgentDetailRoute() {
  const params = useParams<{ id: string }>();
  const agentId = params?.id ?? "";
  const [agent, setAgent] = useState<AgentDetail | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isEngineUnavailable, setIsEngineUnavailable] = useState<boolean>(false);
  const [isCheckingEngine, setIsCheckingEngine] = useState<boolean>(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessions, setSessions] = useState<AgentSessionItem[]>([]);
  const [recommendationId, setRecommendationId] = useState<string | null>(null);
  const [feedbackRating, setFeedbackRating] = useState<number>(5);
  const [feedbackComment, setFeedbackComment] = useState<string>("");
  const [isSubmittingFeedback, setIsSubmittingFeedback] = useState<boolean>(false);
  const [feedbackSuccessMessage, setFeedbackSuccessMessage] = useState<string | null>(null);
  const [feedbackErrorMessage, setFeedbackErrorMessage] = useState<string | null>(null);
  const [streamEvents, setStreamEvents] = useState<AgentStreamEvent[]>([]);

  const { status: streamStatus, error: streamError, sendAgentRequest, reconnect } = useWebSocket({
    agentId,
    enabled: Boolean(agentId),
    onEvent: (event) => {
      setStreamEvents((prev) => [...prev.slice(-39), event]);
      const recommendationIdFromStream = event.payload["recommendation_id"];
      if (event.type === "agent_response" && typeof recommendationIdFromStream === "string") {
        setRecommendationId(recommendationIdFromStream);
      }
    },
  });

  async function checkAgentEngine(id: string, activeSessionId: string | null) {
    if (!id) return;
    setIsCheckingEngine(true);
    try {
      const invokePayload = await apiRequest<AgentInvokePayload>(`/api/v1/agents/${id}/invoke`, {
        method: "POST",
        body: { input: "ping", session_id: activeSessionId },
      });
      setIsEngineUnavailable(false);
      setRecommendationId(invokePayload.recommendation_id ?? null);
    } catch (err) {
      if (err instanceof ApiError && err.status === 503) {
        setIsEngineUnavailable(true);
      } else {
        setIsEngineUnavailable(false);
      }
      setRecommendationId(null);
    } finally {
      setIsCheckingEngine(false);
    }
  }

  async function listAgentSessions(id: string): Promise<AgentSessionItem[]> {
    if (!id) return [];
    const payload = await apiRequest<AgentSessionListPayload>(`/api/v1/agents/${id}/sessions`);
    const list = Array.isArray(payload.sessions) ? payload.sessions : [];
    setSessions(list);
    return list;
  }

  async function createAgentSession(id: string, conversationPurpose?: string) {
    if (!id) return null;
    const payload = await apiRequest<AgentSessionPayload>(`/api/v1/agents/${id}/sessions`, {
      method: "POST",
      body: {
        state: {},
        conversation_purpose: conversationPurpose,
      },
    });
    await listAgentSessions(id);
    setSessionId(payload.session_id);
    return payload.session_id;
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
      setIsEngineUnavailable(false);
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
        const activeSessionId =
          existingSessions[0]?.session_id ?? (await createAgentSession(agentId, "Sentido da conversa"));
        await checkAgentEngine(agentId, activeSessionId);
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
  }, [agentId]);

  return (
    <main className="h-screen overflow-hidden">
      <div className="mx-auto h-full max-w-5xl px-6 py-4">
        <AgentPage
          agent={agent}
          isLoading={isLoading}
          error={error}
          isEngineUnavailable={isEngineUnavailable}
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
          isCheckingEngine={isCheckingEngine}
          onRetryEngineCheck={() => {
            void checkAgentEngine(agentId, sessionId);
          }}
          sessions={sessions}
          activeSessionId={sessionId}
          onSelectSession={(nextSessionId) => {
            setSessionId(nextSessionId);
            setRecommendationId(null);
            setFeedbackComment("");
            setFeedbackSuccessMessage(null);
            setFeedbackErrorMessage(null);
            setStreamEvents([]);
          }}
          onCreateSession={() => {
            const input = window.prompt("Qual o sentido da conversa?", "Sentido da conversa");
            if (input === null) return;
            void createAgentSession(agentId, input.trim() || "Sentido da conversa");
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
