"use client";

import { useCallback, useState } from "react";

import { apiRequest } from "@/lib/api-client";

type FlowResult = {
  agent_id: string;
  slug: string;
  name: string;
  result: {
    kind: string;
    data: unknown;
    renderer_key?: string | null;
  };
  result_id?: string | null;
  session_id?: string | null;
  status: string;
  duration_ms: number;
};

type UseAgentFlowReturn = {
  result: FlowResult | null;
  isLoading: boolean;
  error: string | null;
  run: (input: string, imageBase64?: string | null) => Promise<void>;
  reset: () => void;
};

export function useAgentFlow(slug: string): UseAgentFlowReturn {
  const [result, setResult] = useState<FlowResult | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(
    async (input: string, imageBase64?: string | null) => {
      setIsLoading(true);
      setError(null);
      setResult(null);

      try {
        const data = await apiRequest<FlowResult>(`/api/v1/agents/${slug}/run`, {
          method: "POST",
          body: {
            input,
            ...(imageBase64 ? { image_base64: imageBase64 } : {}),
          },
        });
        setResult(data);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Falha ao executar agente";
        setError(message);
      } finally {
        setIsLoading(false);
      }
    },
    [slug],
  );

  const reset = useCallback(() => {
    setResult(null);
    setError(null);
    setIsLoading(false);
  }, []);

  return { result, isLoading, error, run, reset };
}
