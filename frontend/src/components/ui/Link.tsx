import * as React from "react";
import NextLink, { type LinkProps as NextLinkProps } from "next/link";
import { cn } from "@/lib/utils";

export interface LinkProps
  extends NextLinkProps,
    Omit<React.AnchorHTMLAttributes<HTMLAnchorElement>, keyof NextLinkProps> {
  variant?: "default" | "muted" | "primary" | "button";
  buttonVariant?: "primary" | "secondary" | "outline";
}

export const Link: React.FC<LinkProps> = ({
  className,
  variant = "default",
  buttonVariant = "primary",
  children,
  ...props
}) => {
  if (variant === "button") {
    const btnVariants = {
      primary: "bg-primary text-primary-foreground hover:bg-primary-hover shadow-subtle",
      secondary: "bg-surface-subtle text-text hover:bg-surface-muted",
      outline: "border border-border bg-surface text-text hover:bg-surface-subtle",
    };
    return (
      <NextLink
        className={cn(
          "inline-flex h-10 items-center justify-center rounded-md px-4 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 select-none active:translate-y-px",
          btnVariants[buttonVariant],
          className
        )}
        {...props}
      >
        {children}
      </NextLink>
    );
  }

  const linkVariants = {
    default: "text-text hover:text-primary underline-offset-4 hover:underline",
    muted: "text-text-muted hover:text-text transition-colors",
    primary: "text-accent hover:underline font-medium",
  };

  return (
    <NextLink
      className={cn(
        "transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-sm",
        linkVariants[variant],
        className
      )}
      {...props}
    >
      {children}
    </NextLink>
  );
};
