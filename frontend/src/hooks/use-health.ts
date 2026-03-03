import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { healthResponseSchema, type HealthResponse } from "@/lib/schemas";

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () =>
      apiClient<HealthResponse>("/api/v1/health", {
        schema: healthResponseSchema,
      }),
  });
}
