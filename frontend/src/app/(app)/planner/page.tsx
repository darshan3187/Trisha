"use client";

import * as React from "react";
import Link from "next/link";
import { api, ExitPlanRules, DocumentItem } from "@/lib/api";
import { STRINGS } from "@/lib/strings";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Clock, ArrowRight, ShieldAlert, PlusCircle } from "lucide-react";

export default function PlannerIndexPage() {
  const [plans, setPlans] = React.useState<ExitPlanRules[]>([]);
  const [documents, setDocuments] = React.useState<DocumentItem[]>([]);
  const [isLoading, setIsLoading] = React.useState(true);

  React.useEffect(() => {
    Promise.all([
      api.planner.list().catch(() => ({ results: [] })),
      api.documents.list().catch(() => ({ results: [] })),
    ])
      .then(([plansRes, docsRes]) => {
        setPlans(plansRes.results || []);
        setDocuments(docsRes.results || []);
        setIsLoading(false);
      })
      .catch(() => {
        setIsLoading(false);
      });
  }, []);

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-text">
          {STRINGS.planner.title}
        </h1>
        <p className="text-xs sm:text-sm text-text-muted mt-1">
          {STRINGS.planner.subtitle}
        </p>
      </div>

      <div className="rounded-xl border border-border bg-surface-subtle p-4 flex items-start gap-3 text-xs">
        <ShieldAlert className="h-5 w-5 text-concern-low shrink-0 mt-0.5" />
        <p className="text-text-muted leading-relaxed">
          {STRINGS.planner.disclaimerBanner}
        </p>
      </div>

      {/* Existing Rules List */}
      <section className="space-y-4">
        <h2 className="text-base font-bold text-text">Your Pre-Listing Rules</h2>

        {isLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card className="h-32 animate-pulse bg-surface-subtle" />
            <Card className="h-32 animate-pulse bg-surface-subtle" />
          </div>
        ) : plans.length === 0 ? (
          <Card className="p-8 text-center space-y-3">
            <Clock className="h-8 w-8 text-text-subtle mx-auto" />
            <h3 className="text-sm font-semibold text-text">No Pre-Listing Rules Yet</h3>
            <p className="text-xs text-text-muted max-w-sm mx-auto">
              Select an analyzed offer document below to formulate disciplined pre-listing criteria.
            </p>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {plans.map((p) => (
              <Card key={p.id} className="p-4 flex flex-col justify-between shadow-subtle">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-sm text-text">
                      {p.company_name || "Prospectus Plan"}
                    </span>
                    <Badge variant="subtle">Target: +{p.target_gain_percent || 0}%</Badge>
                  </div>
                  <div className="text-xs text-text-muted space-y-1">
                    <p>Planned Exit Quantity: {p.sell_quantity_percent || 50}% of holdings</p>
                    {p.stop_loss_percent && (
                      <p>Lower Boundary: {p.stop_loss_percent}%</p>
                    )}
                    {p.strategy_note && (
                      <p className="italic text-text-subtle line-clamp-2">
                        &ldquo;{p.strategy_note}&rdquo;
                      </p>
                    )}
                  </div>
                </div>

                <div className="pt-3 border-t border-border mt-3 flex justify-end">
                  <Link href={`/planner/${p.document_id}`}>
                    <Button size="sm" variant="outline" className="gap-1">
                      <span>Edit Rule</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  </Link>
                </div>
              </Card>
            ))}
          </div>
        )}
      </section>

      {/* Select an Analyzed Document to Create a Rule */}
      <section className="space-y-4">
        <h2 className="text-base font-bold text-text">
          Select an Offer Document to Plan Rules
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {documents.map((doc) => (
            <Link
              key={doc.id}
              href={`/planner/${doc.id}`}
              className="block group focus:outline-none"
            >
              <Card className="p-4 transition-all group-hover:border-primary group-hover:shadow-card flex items-center justify-between">
                <div>
                  <Badge variant="outline" size="sm" className="mb-1">
                    {doc.document_type}
                  </Badge>
                  <h4 className="font-semibold text-xs text-text group-hover:text-primary truncate max-w-[180px]">
                    {doc.company_name || doc.original_filename}
                  </h4>
                </div>
                <PlusCircle className="h-5 w-5 text-text-subtle group-hover:text-primary transition-colors" />
              </Card>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
