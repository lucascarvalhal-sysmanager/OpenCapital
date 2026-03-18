import { describe, it, expect } from "vitest";
import fs from "fs";
import path from "path";

const PUBLIC_DIR = path.join(process.cwd(), "public");

describe("Service Worker integrity", () => {
  it("sw.js exists in public/", () => {
    expect(fs.existsSync(path.join(PUBLIC_DIR, "sw.js"))).toBe(true);
  });

  it("sw.js contains cache strategies", () => {
    const content = fs.readFileSync(path.join(PUBLIC_DIR, "sw.js"), "utf-8");
    expect(content).toContain("CACHE_NAME");
    expect(content).toContain("cacheFirst");
    expect(content).toContain("networkFirst");
    expect(content).toContain("/offline.html");
  });

  it("offline.html exists in public/", () => {
    expect(fs.existsSync(path.join(PUBLIC_DIR, "offline.html"))).toBe(true);
  });

  it("offline.html contains offline message and retry button", () => {
    const content = fs.readFileSync(
      path.join(PUBLIC_DIR, "offline.html"),
      "utf-8",
    );
    expect(content).toContain("Sem conexao");
    expect(content).toContain("Tentar novamente");
    expect(content).toContain("location.reload()");
  });
});
