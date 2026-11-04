"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, ApiException, ExitPlanRules, DocumentItem } from "@/lib/api";
import { STRINGS } from "@/lib/strings";
import { calculateScenario, ScenarioResult } from "@/lib/calculator";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { Toast } from "@/components/ui/Toast";
import { Badge } from "@/components/ui/Badge";
import { Calculator, ShieldAlert, ArrowLeft, Trash2 } from "lucide-react";

interface PlannerPlanItem {
  id?: string;
  target_gain_percent?: number | null;
  stop_loss_percent?: number | null;
  sell_quantity_percent?: number;
  strategy_note?: string;
  rules?: {
    target_gain_percent?: number | null;
    stop_loss_percent?: number | null;
    sell_quantity_percent?: number;
    strategy_note?: string;
  };
}

interface MetricValuationData {
  lot_size?: { value?: number | string } | number | string;
  issue_price?: { value?: number | string } | number | string;
}

export default function DocumentPlannerPage() {
  const params = useParams();
  const documentId = params.documentId as string;

  const [document, setDocument] = React.useState<DocumentItem | null>(null);
  const [activePlanId, setActivePlanId] = React.useState<string | null>(null);

  // Form inputs for Rule definition
  const [targetGain, setTargetGain] = React.useState<string>("15");
  const [stopLoss, setStopLoss] = React.useState<string>("");
  const [sellQuantity, setSellQuantity] = React.useState<string>("50");
  const [strategyNote, setStrategyNote] = React.useState<string>("");

  // Calculator inputs
  const [issuePrice, setIssuePrice] = React.useState<string>("320");
  const [lotSize, setLotSize] = React.useState<string>("30");
  const [allottedLots, setAllottedLots] = React.useState<string>("1");
  const [hypotheticalPrice, setHypotheticalPrice] = React.useState<string>("380");
  const [calcResult, setCalcResult] = React.useState<ScenarioResult | null>(null);

  const [isSaving, setIsSaving] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [successMessage, setSuccessMessage] = React.useState<string | null>(null);

  // Load document and existing plans
  React.useEffect(() => {
    api.documents.get(documentId).then(setDocument).catch(() => {});
    api.planner.list().then((res) => {
      const docPlans = (res.results || []).filter(
        (p) => p.document_id === documentId
      );
      if (docPlans.length > 0) {
        const p = docPlans[0] as unknown as PlannerPlanItem;
        setActivePlanId(p.id || null);
        const tg = p.target_gain_percent ?? p.rules?.target_gain_percent;
        const sl = p.stop_loss_percent ?? p.rules?.stop_loss_percent;
        const sq = p.sell_quantity_percent ?? p.rules?.sell_quantity_percent;
        const sn = p.strategy_note ?? p.rules?.strategy_note;
        if (tg != null) setTargetGain(String(tg));
        if (sl != null) setStopLoss(String(sl));
        if (sq != null) setSellQuantity(String(sq));
        if (sn != null) setStrategyNote(sn);
      }
    }).catch(() => {});

    api.reports.list().then((repRes) => {
      const rep = (repRes.results || []).find((r) => r.document_id === documentId);
      if (rep && rep.data) {
        const metrics = (rep.data.metrics || {}) as Record<string, unknown>;
        const val = (metrics.valuation || {}) as MetricValuationData;
        const rawLot = val.lot_size;
        const extractedLot = typeof rawLot === "object" && rawLot !== null ? rawLot.value : rawLot;
        const rawPrice = val.issue_price;
        const extractedPrice = typeof rawPrice === "object" && rawPrice !== null ? rawPrice.value : rawPrice;
        if (extractedLot) setLotSize(String(extractedLot));
        if (extractedPrice) setIssuePrice(String(extractedPrice));
      }
    }).catch(() => {});
  }, [documentId]);

  // Recalculate scenario simulation
  React.useEffect(() => {
    const res = calculateScenario({
      issuePrice,
      lotSize,
      allottedLots,
      hypotheticalListingPrice: hypotheticalPrice,
    });
    setCalcResult(res);
  }, [issuePrice, lotSize, allottedLots, hypotheticalPrice]);

  const handleSavePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setSuccessMessage(null);
    setIsSaving(true);

    const payload: ExitPlanRules = {
      document_id: documentId,
      company_name: document?.company_name || "Prospectus Plan",
      target_gain_percent: targetGain ? parseFloat(targetGain) : null,
      stop_loss_percent: stopLoss ? parseFloat(stopLoss) : null,
      sell_quantity_percent: parseInt(sellQuantity, 10) || 50,
      strategy_note: strategyNote.trim() || undefined,
    };

    try {
      if (activePlanId) {
        await api.planner.update(activePlanId, payload);
      } else {
        const created = await api.planner.create(payload);
        setActivePlanId(created.id || null);
      }
      setSuccessMessage("Pre-listing exit rule saved successfully.");
    } catch (err) {
      if (err instanceof ApiException) {
        setErrorMessage(err.message || "Failed to save rule. Ensure no recommendation terms are used in notes.");
      } else {
        setErrorMessage("Network error while saving plan.");
      }
    } finally {
      setIsSaving(false);
    }
  };

  const handleDeletePlan = async () => {
    if (!activePlanId) return;
    try {
      await api.planner.delete(activePlanId);
      setActivePlanId(null);
      setTargetGain("");
      setStopLoss("");
      setStrategyNote("");
      setSuccessMessage("Rule removed.");
    } catch {
      setErrorMessage("Unable to delete rule.");
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <Link
          href="/planner"
          className="inline-flex items-center gap-1.5 text-xs text-text-muted hover:text-text font-medium"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>All Exit Plans</span>
        </Link>
        <span className="text-xs font-mono text-text-subtle">
          Document ID: {documentId.substring(0, 12)}...
        </span>
      </div>

      <div>
        <h1 className="text-2xl font-bold tracking-tight text-text">
          {STRINGS.planner.title}
        </h1>
        <p className="text-xs sm:text-sm text-text-muted mt-1">
          {document?.company_name
            ? `Formulate personal pre-listing rules for ${document.company_name}.`
            : STRINGS.planner.subtitle}
        </p>
      </div>

      {/* Advisory Wording Disclaimer Banner */}
      <div className="rounded-xl border border-border bg-surface-subtle p-4 flex items-start gap-3 text-xs">
        <ShieldAlert className="h-5 w-5 text-concern-low shrink-0 mt-0.5" />
        <div className="space-y-1">
          <span className="font-bold text-text">User-Authored Rules Contract</span>
          <p className="text-text-muted leading-relaxed">
            {STRINGS.planner.disclaimerBanner}
          </p>
        </div>
      </div>

      {errorMessage && (
        <Toast type="error" title="Plan Error" message={errorMessage} />
      )}
      {successMessage && (
        <Toast type="success" title="Success" message={successMessage} />
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: User-Defined Rules Form */}
        <div className="lg:col-span-6 space-y-6">
          <Card className="shadow-subtle">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base font-bold text-text">
                  Define Listing Criteria
                </CardTitle>
                <Badge variant="subtle">User-Configured</Badge>
              </div>
              <CardDescription className="text-xs">
                Commit to your targets in advance to avoid emotional decisions on listing day.
              </CardDescription>
            </CardHeader>

            <form onSubmit={handleSavePlan}>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <FormField
                    label="Target Gain Scenario (%)"
                    hint="e.g. +15% above issue"
                  >
                    <Input
                      type="number"
                      step="any"
                      value={targetGain}
                      onChange={(e) => setTargetGain(e.target.value)}
                      placeholder="15"
                    />
                  </FormField>

                  <FormField
                    label="Exit Quantity (%)"
                    hint="Percentage of holding"
                    required
                  >
                    <select
                      className="w-full h-10 rounded-md border border-border bg-surface px-3 text-xs font-medium text-text focus:outline-none focus:ring-2 focus:ring-primary"
                      value={sellQuantity}
                      onChange={(e) => setSellQuantity(e.target.value)}
                    >
                      <option value="25">25% of holdings</option>
                      <option value="50">50% of holdings</option>
                      <option value="75">75% of holdings</option>
                      <option value="100">100% of holdings</option>
                    </select>
                  </FormField>
                </div>

                <FormField
                  label="Alternative Lower Boundary (%)"
                  hint="Optional: Trigger if listing price opens below target"
                >
                  <Input
                    type="number"
                    step="any"
                    value={stopLoss}
                    onChange={(e) => setStopLoss(e.target.value)}
                    placeholder="-5"
                  />
                </FormField>

                <FormField
                  label="Personal Discipline Note"
                  hint="Notes are screened against advisory terms (e.g. buy, sell)"
                >
                  <textarea
                    rows={3}
                    className="w-full rounded-md border border-border bg-surface p-2.5 text-xs text-text placeholder:text-text-subtle focus:outline-none focus:ring-2 focus:ring-primary"
                    placeholder="e.g. Re-evaluate fundamentals post quarterly results..."
                    value={strategyNote}
                    onChange={(e) => setStrategyNote(e.target.value)}
                  />
                </FormField>
              </CardContent>

              <CardFooter className="flex items-center justify-between border-t border-border pt-4">
                {activePlanId ? (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={handleDeletePlan}
                    className="text-concern-high hover:bg-concern-high-surface gap-1"
                  >
                    <Trash2 className="h-4 w-4" />
                    <span>Delete Rule</span>
                  </Button>
                ) : (
                  <div />
                )}

                <Button type="submit" isLoading={isSaving}>
                  {activePlanId ? "Update Rule" : "Save Pre-Listing Rule"}
                </Button>
              </CardFooter>
            </form>
          </Card>
        </div>

        {/* Right Column: Scenario Calculator */}
        <div className="lg:col-span-6 space-y-6">
          <Card className="shadow-subtle">
            <CardHeader>
              <div className="flex items-center gap-2">
                <Calculator className="h-5 w-5 text-primary" />
                <CardTitle className="text-base font-bold text-text">
                  {STRINGS.planner.calculatorTitle}
                </CardTitle>
              </div>
              <CardDescription className="text-xs">
                {STRINGS.planner.calculatorSubtitle}
              </CardDescription>
            </CardHeader>

            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <FormField label={STRINGS.planner.issuePriceLabel} required>
                  <Input
                    type="number"
                    value={issuePrice}
                    onChange={(e) => setIssuePrice(e.target.value)}
                  />
                </FormField>

                <FormField label={STRINGS.planner.lotSizeLabel} required>
                  <Input
                    type="number"
                    value={lotSize}
                    onChange={(e) => setLotSize(e.target.value)}
                  />
                </FormField>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <FormField label={STRINGS.planner.allottedLotsLabel} required>
                  <Input
                    type="number"
                    value={allottedLots}
                    onChange={(e) => setAllottedLots(e.target.value)}
                  />
                </FormField>

                <FormField label={STRINGS.planner.hypotheticalPriceLabel} required>
                  <Input
                    type="number"
                    value={hypotheticalPrice}
                    onChange={(e) => setHypotheticalPrice(e.target.value)}
                  />
                </FormField>
              </div>

              {/* Simulation Result Output */}
              {calcResult && (
                <div className="rounded-xl border border-border bg-surface-subtle p-4 space-y-3 text-xs">
                  <div className="flex items-center justify-between border-b border-border pb-2">
                    <span className="font-semibold text-text">Hypothetical Simulation Output</span>
                    <span className="text-[10px] text-text-subtle font-mono">
                      {calcResult.totalShares} Shares Allotted
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <span className="text-text-subtle block">Total Capital Outlay</span>
                      <span className="font-bold text-text text-sm tabular-nums">
                        ₹{calcResult.totalInvestmentINR.toLocaleString("en-IN")}
                      </span>
                    </div>

                    <div>
                      <span className="text-text-subtle block">Hypothetical Gross</span>
                      <span className="font-bold text-text text-sm tabular-nums">
                        ₹{calcResult.hypotheticalGrossProceedsINR.toLocaleString("en-IN")}
                      </span>
                    </div>

                    <div>
                      <span className="text-text-subtle block">Estimated Costs (~0.25%)</span>
                      <span className="font-bold text-text text-sm tabular-nums">
                        ₹{calcResult.estimatedTransactionCostsINR.toFixed(2)}
                      </span>
                    </div>

                    <div>
                      <span className="text-text-subtle block">Hypothetical Net Result</span>
                      <span
                        className={`font-extrabold text-sm tabular-nums ${
                          calcResult.isPositive ? "text-concern-low" : "text-concern-high"
                        }`}
                      >
                        {calcResult.isPositive ? "+" : ""}
                        ₹{calcResult.hypotheticalNetProfitOrLossINR.toLocaleString("en-IN")}{" "}
                        ({calcResult.isPositive ? "+" : ""}
                        {calcResult.hypotheticalGainOrLossPercent}%)
                      </span>
                    </div>
                  </div>

                  <p className="text-[10px] text-text-subtle italic border-t border-border pt-2 leading-relaxed">
                    *{calcResult.disclaimer}
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
