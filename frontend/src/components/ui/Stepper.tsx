import * as React from "react";
import { Check, RefreshCw, AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";

export interface StepItem {
  id: string;
  label: string;
  description?: string;
  status: "upcoming" | "current" | "complete" | "failed";
  timing?: string;
}

export interface StepperProps {
  steps: StepItem[];
  className?: string;
}

export const Stepper: React.FC<StepperProps> = ({ steps, className }) => {
  const completedCount = steps.filter((s) => s.status === "complete").length;
  const isAllComplete = completedCount === steps.length && steps.length > 0;
  const progressPercent =
    steps.length > 0 ? Math.round((completedCount / steps.length) * 100) : 0;

  // Responsive grid columns based on number of steps
  const gridColsClass =
    steps.length <= 3
      ? "grid-cols-1 sm:grid-cols-3"
      : steps.length === 4
      ? "grid-cols-1 sm:grid-cols-2 lg:grid-cols-4"
      : "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3";

  return (
    <nav aria-label="Pipeline progress" className={cn("w-full space-y-3", className)}>
      {/* Progress Metric & Bar */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs font-medium text-text-muted">
          <span>
            {isAllComplete
              ? "All pipeline stages successfully completed"
              : `Pipeline Progression: Stage ${Math.min(completedCount + 1, steps.length)} of ${steps.length}`}
          </span>
          <span className="font-mono text-xs font-semibold text-text">
            {progressPercent}%
          </span>
        </div>
        <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface-subtle border border-border/80">
          <div
            className={cn(
              "h-full transition-all duration-500 rounded-full",
              isAllComplete ? "bg-concern-low" : "bg-primary"
            )}
            style={{ width: `${progressPercent}%` }}
          />
        </div>
      </div>

      {/* Responsive Grid of Step Cards */}
      <ol className={cn("grid gap-3 w-full", gridColsClass)}>
        {steps.map((step, idx) => {
          const isComplete = step.status === "complete";
          const isCurrent = step.status === "current";
          const isFailed = step.status === "failed";

          return (
            <li key={step.id} className="min-w-0">
              <div
                className={cn(
                  "flex items-start gap-3 rounded-xl border p-3.5 transition-all h-full min-w-0",
                  isComplete && "border-concern-low-border/70 bg-concern-low-surface/60",
                  isCurrent && "border-primary bg-surface shadow-subtle ring-1 ring-primary/20",
                  isFailed && "border-concern-high-border bg-concern-high-surface",
                  !isCurrent && !isComplete && !isFailed && "border-border/80 bg-surface-subtle/30 text-text-muted"
                )}
              >
                <div
                  className={cn(
                    "flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold select-none mt-0.5",
                    isComplete && "bg-concern-low text-white",
                    isCurrent && "bg-primary text-primary-foreground",
                    isFailed && "bg-concern-high text-white",
                    !isCurrent && !isComplete && !isFailed && "bg-surface text-text-subtle border border-border"
                  )}
                >
                  {isComplete ? (
                    <Check className="h-4 w-4" />
                  ) : isFailed ? (
                    <AlertTriangle className="h-3.5 w-3.5" />
                  ) : isCurrent ? (
                    <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    idx + 1
                  )}
                </div>

                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-1">
                    <p className="text-xs sm:text-sm font-semibold text-text truncate">
                      {step.label}
                    </p>
                    {step.timing && (
                      <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-surface border border-border/80 text-text-subtle shrink-0">
                        {step.timing}
                      </span>
                    )}
                  </div>
                  {step.description && (
                    <p className="text-[11px] sm:text-xs text-text-muted mt-0.5 line-clamp-2 leading-relaxed">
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
