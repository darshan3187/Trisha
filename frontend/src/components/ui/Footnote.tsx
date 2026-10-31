import * as React from "react";
import { cn } from "@/lib/utils";

export interface FootnoteProps {
  id: string | number;
  href?: string;
  className?: string;
}

export const Footnote: React.FC<FootnoteProps> = ({ id, href, className }) => {
  return (
    <sup className={cn("ml-0.5 font-mono text-[10px] font-semibold text-accent", className)}>
      {href ? (
        <a
          href={href}
          className="hover:underline focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary rounded"
          title={`View disclosure reference [${id}]`}
        >
          [{id}]
        </a>
      ) : (
        <span>[{id}]</span>
      )}
    </sup>
  );
};
