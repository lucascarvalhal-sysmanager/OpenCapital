import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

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
    <div className="sticky top-0 z-40 border-b border-border bg-white">
      <div className="mx-auto flex max-w-2xl items-center justify-between px-6 py-4">
        {STEPS.map((step, i) => {
          const isActive = step.num === currentStep;
          const isComplete = step.num < currentStep;

          return (
            <div key={step.num} className="flex items-center" style={{ flex: i < STEPS.length - 1 ? 1 : "none" }}>
              {/* Step indicator */}
              <div className="flex items-center gap-2.5">
                <div
                  className={cn(
                    "flex size-8 shrink-0 items-center justify-center rounded-full text-xs font-bold transition-all",
                    isComplete && "bg-stepper-complete text-white",
                    isActive && "bg-stepper-active text-white",
                    !isActive && !isComplete && "border-2 border-stepper-inactive bg-white text-stepper-inactive",
                  )}
                >
                  {isComplete ? <Check className="size-4" strokeWidth={3} /> : step.num}
                </div>
                <span
                  className={cn(
                    "hidden text-[13px] sm:block",
                    isActive && "font-semibold text-primary",
                    isComplete && "font-medium text-primary",
                    !isActive && !isComplete && "text-muted-foreground",
                  )}
                >
                  {step.label}
                </span>
              </div>

              {/* Connector line */}
              {i < STEPS.length - 1 && (
                <div className="mx-4 h-px flex-1 bg-stepper-line">
                  <div
                    className={cn(
                      "h-full bg-stepper-complete transition-all duration-500",
                      isComplete ? "w-full" : "w-0",
                    )}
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
