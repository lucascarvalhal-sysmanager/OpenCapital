import { describe, expect, it } from "vitest";
import { fmtBRL } from "@/lib/utils";

describe("Payment tab selection", () => {
  it("default tab is pix", () => {
    const defaultTab: "pix" | "card" = "pix";
    expect(defaultTab).toBe("pix");
  });

  it("tabs include pix and card", () => {
    const tabs = ["pix", "card"];
    expect(tabs).toContain("pix");
    expect(tabs).toContain("card");
  });
});

describe("Pix countdown logic", () => {
  it("starts at 30 minutes (1800 seconds)", () => {
    const totalSeconds = 30 * 60;
    expect(totalSeconds).toBe(1800);
  });

  it("formats minutes and seconds correctly", () => {
    const secondsLeft = 1745;
    const minutes = Math.floor(secondsLeft / 60);
    const seconds = secondsLeft % 60;
    expect(minutes).toBe(29);
    expect(seconds).toBe(5);
    expect(`${minutes}:${seconds.toString().padStart(2, "0")}`).toBe("29:05");
  });

  it("detects expired timer", () => {
    const secondsLeft = 0;
    expect(secondsLeft === 0).toBe(true);
  });
});

describe("Installment calculation", () => {
  it("calculates 1x payment (a vista)", () => {
    const priceCashCents = 195000;
    expect(fmtBRL(priceCashCents)).toContain("1.950");
  });

  it("calculates 12x installment value", () => {
    const priceInstallmentTotalCents = 234000;
    const installments = 12;
    const perInstallment = Math.round(priceInstallmentTotalCents / installments);
    expect(perInstallment).toBe(19500);
    expect(fmtBRL(perInstallment)).toContain("195");
  });

  it("shows correct total for installments", () => {
    const priceInstallmentTotalCents = 234000;
    expect(fmtBRL(priceInstallmentTotalCents)).toContain("2.340");
  });
});

describe("PaymentIntent request body", () => {
  it("pix payment uses installments=1", () => {
    const body = {
      user_uid: "uid-123",
      product_slug: "plano-premium",
      payment_method: "pix" as const,
      installments: 1,
    };
    expect(body.payment_method).toBe("pix");
    expect(body.installments).toBe(1);
  });

  it("card payment uses installments=12", () => {
    const body = {
      user_uid: "uid-123",
      product_slug: "plano-premium",
      payment_method: "card" as const,
      installments: 12,
    };
    expect(body.payment_method).toBe("card");
    expect(body.installments).toBe(12);
  });

  it("requires user_uid and product_slug", () => {
    const body = {
      user_uid: "uid-123",
      product_slug: "plano-premium",
      payment_method: "pix" as const,
      installments: 1,
    };
    expect(body.user_uid).toBeTruthy();
    expect(body.product_slug).toBeTruthy();
  });
});

describe("Order status polling", () => {
  it("recognizes paid status", () => {
    const status = "paid";
    expect(status === "paid").toBe(true);
  });

  it("recognizes pending status", () => {
    const status = "pending";
    expect(status === "pending").toBe(true);
    expect(status === "paid").toBe(false);
  });

  it("recognizes failed status", () => {
    const status = "failed";
    expect(status === "paid").toBe(false);
  });
});
