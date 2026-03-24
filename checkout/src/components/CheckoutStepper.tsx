import { Check } from "lucide-react";

const STEPS = [
  { num: 1, label: "Identificacao" },
  { num: 2, label: "Pagamento" },
  { num: 3, label: "Compra realizada" },
] as const;

type CheckoutStepperProps = {
  currentStep: 1 | 2 | 3;
};

export function CheckoutStepper({ currentStep }: CheckoutStepperProps) {
  return (
    <div className="sticky top-0 z-40 border-b border-[var(--color-border)] bg-white">
      <div className="mx-auto flex max-w-[640px] items-center px-6 py-4">
        {STEPS.map((step, i) => {
          const isActive = step.num === currentStep;
          const isComplete = step.num < currentStep;
          const isFuture = step.num > currentStep;

          return (
            <div key={step.num} className="flex items-center" style={{ flex: i < STEPS.length - 1 ? 1 : "none" }}>
              <div className="flex items-center gap-2.5">
                {/* Circle */}
                <div
                  className="flex size-[30px] shrink-0 items-center justify-center rounded-full text-xs font-bold transition-all duration-300"
                  style={{
                    background: isComplete || isActive ? "var(--color-stepper-active)" : "transparent",
                    color: isComplete || isActive ? "white" : "var(--color-stepper-inactive)",
                    border: isFuture ? "2px solid var(--color-stepper-inactive)" : "none",
                  }}
                >
                  {isComplete ? <Check className="size-[14px]" strokeWidth={3} /> : step.num}
                </div>

                {/* Label */}
                <span
                  className="hidden text-[13px] sm:block"
                  style={{
                    fontWeight: isActive || isComplete ? 600 : 400,
                    color: isActive ? "var(--color-primary)" : isComplete ? "var(--color-primary)" : "var(--color-muted-foreground)",
                  }}
                >
                  {step.label}
                </span>
              </div>

              {/* Connector */}
              {i < STEPS.length - 1 && (
                <div className="relative mx-5 h-[2px] flex-1 overflow-hidden rounded-full bg-[var(--color-stepper-line)]">
                  <div
                    className="absolute inset-y-0 left-0 rounded-full bg-[var(--color-stepper-complete)] transition-all duration-500 ease-out"
                    style={{ width: isComplete ? "100%" : "0%" }}
                  />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
