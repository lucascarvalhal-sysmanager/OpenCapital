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
            colorPrimary: "#22C55E",
            colorBackground: "#FFFFFF",
            colorText: "#1A1A1A",
            fontFamily: "Inter, system-ui, sans-serif",
            borderRadius: "8px",
          },
        },
        locale: "pt-BR",
      }}
    >
      {children}
    </Elements>
  );
}
