import { z } from "zod/v4";

export const healthResponseSchema = z.object({
  data: z.object({
    status: z.string(),
    db: z.string(),
    redis: z.string(),
    agentEngine: z.string(),
  }).optional(),
  error: z.object({
    code: z.string(),
    detail: z.string(),
    field: z.string().optional(),
  }).nullable().optional(),
  meta: z.object({
    timestamp: z.string(),
    requestId: z.string(),
  }),
});

export type HealthResponse = z.infer<typeof healthResponseSchema>;
