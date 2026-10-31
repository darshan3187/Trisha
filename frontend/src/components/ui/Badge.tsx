import * as React from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?:
    | "concern-low"
    | "concern-mod"
    | "concern-high"
    | "concern-neutral"
    | "outline"
    | "subtle";
  size?: "sm" | "md" | "lg";
  icon?: React.ReactNode;
}

export const Badge: React.FC<BadgeProps> = ({
  className,
  variant = "subtle",
  size = "md",
  icon,
  children,
  ...props
}) => {
  const sizeStyles = {
    sm: "px-2 py-0.5 text-[10px]",
    md: "px-2.5 py-0.5 text-xs",
    lg: "px-3 py-1 text-sm font-semibold",
  };

  const baseStyles =
    "inline-flex items-center gap-1.5 rounded-full font-medium tracking-wide";

  const variants = {
    "concern-low":
      "bg-concern-low-surface text-concern-low-text border border-concern-low-border",
    "concern-mod":
      "bg-concern-mod-surface text-concern-mod-text border border-concern-mod-border",
    "concern-high":
      "bg-concern-high-surface text-concern-high-text border border-concern-high-border",
    "concern-neutral":
      "bg-concern-neutral-surface text-concern-neutral-text border border-concern-neutral-border",
    outline: "border border-border text-text-muted bg-surface",
    subtle: "bg-surface-subtle text-text border border-transparent",
  };

  return (
    <span className={cn(baseStyles, sizeStyles[size], variants[variant], className)} {...props}>
      {icon && <span className="inline-block shrink-0">{icon}</span>}
      {children}
    </span>
  );
};
