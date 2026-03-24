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
    <div className="sticky top-14 z-40 border-b border-border bg-white">
      <div className="mx-auto flex max-w-5xl items-center justify-center gap-2 px-6 py-3 sm:gap-4">
        {STEPS.map((step, i) => {
          const isActive = step.num === currentStep;
          const isComplete = step.num < currentStep;

          return (
            <div key={step.num} className="flex items-center gap-2 sm:gap-4">
              {i > 0 && (
                <div
                  className={cn(
                    "hidden h-px w-8 sm:block",
                    isComplete ? "bg-primary" : "bg-border",
                  )}
                />
              )}

              <div className="flex items-center gap-2">
                {/* Circle */}
                <div
                  className={cn(
                    "flex size-7 shrink-0 items-center justify-center rounded-full text-xs font-bold transition-colors",
                    isComplete && "bg-primary text-white",
                    isActive && "bg-primary text-white",
                    !isActive && !isComplete && "bg-muted text-muted-foreground",
                  )}
                >
                  {isComplete ? <Check className="size-4" /> : step.num}
                </div>

                {/* Label */}
                <span
                  className={cn(
                    "hidden text-sm sm:block",
                    isActive && "font-semibold text-foreground",
                    isComplete && "font-medium text-primary",
                    !isActive && !isComplete && "text-muted-foreground",
                  )}
                >
                  {step.label}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
