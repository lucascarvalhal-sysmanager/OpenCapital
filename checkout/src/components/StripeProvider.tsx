"use client";

import { Elements } from "@stripe/react-stripe-js";
import { stripePromise } from "@/lib/stripe";

type StripeProviderProps = {
  clientSecret: string;
  children: React.ReactNode;
};

export function StripeProvider({ clientSecret, children }: StripeProviderProps) {
  if (!stripePromise || !clientSecret) return null;

  return (
    <Elements
      stripe={stripePromise}
      options={{
        clientSecret,
        appearance: {
          theme: "flat",
          variables: {
            colorPrimary: "#10B981",
            colorBackground: "#FFFFFF",
            colorText: "#111827",
            colorTextSecondary: "#6B7280",
            colorTextPlaceholder: "#9CA3AF",
            colorDanger: "#EF4444",
            fontFamily: "'DM Sans', system-ui, sans-serif",
            fontSizeBase: "15px",
            fontWeightNormal: "400",
            fontWeightMedium: "500",
            fontWeightBold: "600",
            borderRadius: "10px",
            spacingUnit: "4px",
            spacingGridRow: "16px",
            spacingGridColumn: "16px",
            focusBoxShadow: "0 0 0 3px rgba(16, 185, 129, 0.1)",
            focusOutline: "none",
          },
          rules: {
            ".Input": {
              border: "1.5px solid #E5E7EB",
              padding: "11px 14px",
              fontSize: "15px",
              transition: "border-color 0.2s, box-shadow 0.2s",
              boxShadow: "none",
            },
            ".Input:focus": {
              border: "1.5px solid #10B981",
              boxShadow: "0 0 0 3px rgba(16, 185, 129, 0.1)",
            },
            ".Input:hover": {
              border: "1.5px solid #D1D5DB",
            },
            ".Input--invalid": {
              border: "1.5px solid #EF4444",
              boxShadow: "0 0 0 3px rgba(239, 68, 68, 0.1)",
            },
            ".Label": {
              fontSize: "13px",
              fontWeight: "500",
              color: "#111827",
              marginBottom: "6px",
            },
            ".Tab": {
              border: "1.5px solid #E5E7EB",
              borderRadius: "10px",
              padding: "10px 16px",
              fontSize: "14px",
              fontWeight: "500",
              transition: "all 0.2s",
            },
            ".Tab:hover": {
              border: "1.5px solid #D1D5DB",
              color: "#111827",
            },
            ".Tab--selected": {
              border: "1.5px solid #10B981",
              backgroundColor: "#ECFDF5",
              color: "#059669",
              boxShadow: "none",
            },
            ".Error": {
              fontSize: "12px",
              color: "#EF4444",
              marginTop: "4px",
            },
          },
        },
        locale: "pt-BR",
      }}
    >
      {children}
    </Elements>
  );
}
