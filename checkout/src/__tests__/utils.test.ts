import { describe, expect, it } from "vitest";
import { cn, fmtBRL } from "@/lib/utils";

describe("cn", () => {
  it("merges class names", () => {
    expect(cn("px-2", "py-3")).toBe("px-2 py-3");
  });

  it("handles conditional classes", () => {
    expect(cn("base", false && "hidden", "visible")).toBe("base visible");
  });

  it("deduplicates tailwind classes", () => {
    const result = cn("px-2", "px-4");
    expect(result).toBe("px-4");
  });
});

describe("fmtBRL", () => {
  it("formats cents to BRL", () => {
    const result = fmtBRL(29900);
    expect(result).toContain("299");
  });

  it("formats zero", () => {
    const result = fmtBRL(0);
    expect(result).toContain("0");
  });

  it("formats large amounts", () => {
    const result = fmtBRL(1950000);
    expect(result).toContain("19.500");
  });

  it("formats odd cents", () => {
    const result = fmtBRL(2990);
    expect(result).toContain("29,90");
  });
});
