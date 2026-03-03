import { describe, it, expect } from "vitest";
import { z } from "zod/v4";
import { apiClient } from "@/lib/api-client";
import { healthResponseSchema } from "@/lib/schemas";

describe("apiClient schema validation", () => {
  it("passes when data matches schema", () => {
    const validData = {
      data: { status: "healthy", db: "connected", redis: "connected", agentEngine: "reachable" },
      error: null,
      meta: { timestamp: "2026-03-03T10:00:00Z", requestId: "abc-123" },
    };
    const result = healthResponseSchema.parse(validData);
    expect(result.data?.status).toBe("healthy");
  });

  it("throws when data does not match schema", () => {
    const invalidData = {
      data: { status: 123 },
      meta: { timestamp: "2026-03-03T10:00:00Z" },
    };
    expect(() => healthResponseSchema.parse(invalidData)).toThrow();
  });

  it("validates degraded status correctly", () => {
    const degradedData = {
      data: { status: "degraded", db: "connected", redis: "disconnected", agentEngine: "unreachable" },
      error: null,
      meta: { timestamp: "2026-03-03T10:00:00Z", requestId: "def-456" },
    };
    const result = healthResponseSchema.parse(degradedData);
    expect(result.data?.status).toBe("degraded");
    expect(result.data?.redis).toBe("disconnected");
  });
});
