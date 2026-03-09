import { describe, it, expect } from "vitest"
import {
  getAllAgentModules,
  getAgentModuleBySlug,
  isModuleAvailable,
  isSlugSupported,
} from "./agent-catalog"

describe("agent-catalog consistency", () => {
  it("catalog is not empty", () => {
    expect(getAllAgentModules().length).toBeGreaterThan(0)
  })

  it("all modules have required fields", () => {
    for (const m of getAllAgentModules()) {
      expect(m.slug).toBeTruthy()
      expect(m.title).toBeTruthy()
      expect(m.description).toBeTruthy()
      expect(m.route).toBeTruthy()
      expect(m.configKey).toBeTruthy()
      expect(m.backendFlow).toBeTruthy()
    }
  })

  it("slugs are unique", () => {
    const slugs = getAllAgentModules().map((m) => m.slug)
    expect(new Set(slugs).size).toBe(slugs.length)
  })

  it("configKeys are unique", () => {
    const keys = getAllAgentModules().map((m) => m.configKey)
    expect(new Set(keys).size).toBe(keys.length)
  })

  it("routes follow /agents/{slug} pattern", () => {
    for (const m of getAllAgentModules()) {
      expect(m.route).toBe(`/agents/${m.slug}`)
    }
  })
})

describe("slug lookup", () => {
  it("known slug returns module", () => {
    const result = getAgentModuleBySlug("trade-analyzer")
    expect(result).toBeDefined()
    expect(result!.slug).toBe("trade-analyzer")
  })

  it("unknown slug returns undefined", () => {
    expect(getAgentModuleBySlug("does-not-exist")).toBeUndefined()
  })

  it("isSlugSupported returns true for known slug", () => {
    expect(isSlugSupported("trade-analyzer")).toBe(true)
  })

  it("isSlugSupported returns false for unknown slug", () => {
    expect(isSlugSupported("fantasy-agent")).toBe(false)
  })
})

describe("module availability", () => {
  it("returns true when slug supported and key configured", () => {
    expect(
      isModuleAvailable("trade-analyzer", {
        trade_analyzer_endpoint: "https://runtime.example.com",
      }),
    ).toBe(true)
  })

  it("returns false when key is absent", () => {
    expect(isModuleAvailable("trade-analyzer", {})).toBe(false)
  })

  it("returns false when key is empty string", () => {
    expect(
      isModuleAvailable("trade-analyzer", { trade_analyzer_endpoint: "   " }),
    ).toBe(false)
  })

  it("returns false when key is undefined", () => {
    expect(
      isModuleAvailable("trade-analyzer", {
        trade_analyzer_endpoint: undefined,
      }),
    ).toBe(false)
  })

  it("returns false for unsupported slug", () => {
    expect(
      isModuleAvailable("fantasy-agent", {
        trade_analyzer_endpoint: "https://runtime.example.com",
      }),
    ).toBe(false)
  })
})

describe("cross-layer coherence", () => {
  it("slugs match expected backend flows", () => {
    const expectedPairs: [string, string][] = [
      ["trade-analyzer", "trade_analyzer"],
      ["news-digest", "news_digest"],
      ["portfolio-advisor", "portfolio_advisor"],
      ["market-pulse", "market_pulse"],
    ]
    for (const [slug, flow] of expectedPairs) {
      const m = getAgentModuleBySlug(slug)
      expect(m).toBeDefined()
      expect(m!.backendFlow).toBe(flow)
    }
  })

  it("configKeys match expected pattern", () => {
    for (const m of getAllAgentModules()) {
      expect(m.configKey).toBe(`${m.backendFlow}_endpoint`)
    }
  })
})
