import { describe, it, expect } from "vitest";
import { toSnakeCase, toCamelCase } from "@/lib/api-client";

describe("API Client - Case Conversion", () => {
  describe("toSnakeCase", () => {
    it("converts camelCase keys to snake_case", () => {
      const input = { userName: "alex", userId: 1 };
      const expected = { user_name: "alex", user_id: 1 };
      expect(toSnakeCase(input)).toEqual(expected);
    });

    it("handles nested objects", () => {
      const input = { userData: { firstName: "Alex", lastName: "G" } };
      const expected = { user_data: { first_name: "Alex", last_name: "G" } };
      expect(toSnakeCase(input)).toEqual(expected);
    });

    it("handles arrays of objects", () => {
      const input = [{ userId: 1 }, { userId: 2 }];
      const expected = [{ user_id: 1 }, { user_id: 2 }];
      expect(toSnakeCase(input)).toEqual(expected);
    });

    it("handles null and primitives", () => {
      expect(toSnakeCase(null)).toBeNull();
      expect(toSnakeCase("hello")).toBe("hello");
      expect(toSnakeCase(42)).toBe(42);
      expect(toSnakeCase(true)).toBe(true);
    });
  });

  describe("toCamelCase", () => {
    it("converts snake_case keys to camelCase", () => {
      const input = { user_name: "alex", user_id: 1 };
      const expected = { userName: "alex", userId: 1 };
      expect(toCamelCase(input)).toEqual(expected);
    });

    it("handles nested objects", () => {
      const input = { user_data: { first_name: "Alex", last_name: "G" } };
      const expected = { userData: { firstName: "Alex", lastName: "G" } };
      expect(toCamelCase(input)).toEqual(expected);
    });

    it("handles arrays of objects", () => {
      const input = [{ user_id: 1 }, { user_id: 2 }];
      const expected = [{ userId: 1 }, { userId: 2 }];
      expect(toCamelCase(input)).toEqual(expected);
    });

    it("handles null and primitives", () => {
      expect(toCamelCase(null)).toBeNull();
      expect(toCamelCase("hello")).toBe("hello");
      expect(toCamelCase(42)).toBe(42);
    });
  });

  describe("bidirectional conversion", () => {
    it("roundtrips correctly", () => {
      const original = {
        userId: 1,
        userName: "alex",
        accountData: {
          riskLevel: "moderate",
          createdAt: "2026-01-01",
        },
      };
      const snake = toSnakeCase(original);
      const back = toCamelCase(snake);
      expect(back).toEqual(original);
    });
  });
});
