import * as React from "react";
import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

export interface StepItem {
  id: string;
  label: string;
  description?: string;
  status: "upcoming" | "current" | "complete" | "failed";
}

export interface StepperProps {
  steps: StepItem[];
  className?: string;
}

export const Stepper: React.FC<StepperProps> = ({ steps, className }) => {
  return (
    <nav aria-label="Progress" className={cn("w-full", className)}>
      <ol className="flex flex-col space-y-4 md:flex-row md:space-x-8 md:space-y-0">
        {steps.map((step, idx) => {
          const isComplete = step.status === "complete";
          const isCurrent = step.status === "current";
          const isFailed = step.status === "failed";

          return (
            <li key={step.id} className="md:flex-1">
              <div
                className={cn(
                  "flex items-center space-x-3 rounded-lg border p-3 transition-colors",
                  isCurrent && "border-primary bg-surface shadow-subtle",
                  isComplete && "border-concern-low-border bg-concern-low-surface",
                  isFailed && "border-concern-high-border bg-concern-high-surface",
                  !isCurrent && !isComplete && !isFailed && "border-border bg-surface-subtle/50 text-text-subtle"
                )}
              >
                <div
                  className={cn(
                    "flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-semibold select-none",
                    isComplete && "bg-concern-low text-white",
                    isCurrent && "bg-primary text-primary-foreground animate-pulse",
                    isFailed && "bg-concern-high text-white",
                    !isCurrent && !isComplete && !isFailed && "bg-surface text-text-subtle border border-border"
                  )}
                >
                  {isComplete ? <Check className="h-4 w-4" /> : idx + 1}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium text-text truncate">
                    {step.label}
                  </p>
                  {step.description && (
                    <p className="text-xs text-text-muted truncate">
                      {step.description}
                    </p>
                  )}
                </div>
              </div>
            </li>
          );
        })}
      </ol>
    </nav>
  );
};
