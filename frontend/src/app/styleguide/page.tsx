"use client";

import * as React from "react";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
} from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Checkbox } from "@/components/ui/Checkbox";
import { FormField } from "@/components/ui/FormField";
import { Dropzone } from "@/components/ui/Dropzone";
import { Accordion, AccordionItem } from "@/components/ui/Accordion";
import { Tabs } from "@/components/ui/Tabs";
import {
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
} from "@/components/ui/Table";
import { Stepper } from "@/components/ui/Stepper";
import { Drawer } from "@/components/ui/Drawer";
import { Tooltip } from "@/components/ui/Tooltip";
import { Toast } from "@/components/ui/Toast";
import { Skeleton } from "@/components/ui/Skeleton";
import { EmptyState } from "@/components/ui/EmptyState";
import { Footnote } from "@/components/ui/Footnote";
import { RiskNote } from "@/components/ui/RiskNote";
import { DisclaimerBanner } from "@/components/layout/DisclaimerBanner";
import {
  CheckCircle2,
  AlertTriangle,
  AlertCircle,
  Info,
  FileSpreadsheet,
} from "lucide-react";

export default function StyleguidePage() {
  const [drawerOpen, setDrawerOpen] = React.useState(false);

  return (
    <div className="min-h-screen bg-background py-10 px-4 sm:px-6 lg:px-8 space-y-12 max-w-6xl mx-auto">
      <header className="border-b border-border pb-6">
        <span className="inline-block rounded bg-primary/10 text-primary px-2.5 py-0.5 text-xs font-semibold mb-2">
          INTERNAL DEVELOPMENT TOOL
        </span>
        <h1 className="text-3xl font-extrabold tracking-tight text-text">
          Design System & Component Showcase
        </h1>
        <p className="text-sm text-text-muted mt-2">
          Living catalog of tokens, color palettes, form inputs, feedback elements, and tabular data tables.
        </p>
      </header>

      {/* 1. Design Tokens: Colors & Concern Scale */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">1. Concern Color Scale (Paired with Text & Icons)</h2>
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
          <div className="p-4 rounded-lg bg-surface border border-border">
            <Badge variant="concern-low" size="md">
              <CheckCircle2 className="h-3.5 w-3.5" />
              <span>LOW CONCERN</span>
            </Badge>
            <p className="text-xs text-text-muted mt-2">Passed verification rule or healthy benchmark.</p>
          </div>
          <div className="p-4 rounded-lg bg-surface border border-border">
            <Badge variant="concern-mod" size="md">
              <AlertTriangle className="h-3.5 w-3.5" />
              <span>MODERATE CONCERN</span>
            </Badge>
            <p className="text-xs text-text-muted mt-2">Metric warrants investor review (e.g. debt spike).</p>
          </div>
          <div className="p-4 rounded-lg bg-surface border border-border">
            <Badge variant="concern-high" size="md">
              <AlertCircle className="h-3.5 w-3.5" />
              <span>HIGH CONCERN</span>
            </Badge>
            <p className="text-xs text-text-muted mt-2">Critical flag (e.g. litigation, promoter pledge).</p>
          </div>
          <div className="p-4 rounded-lg bg-surface border border-border">
            <Badge variant="concern-neutral" size="md">
              <Info className="h-3.5 w-3.5" />
              <span>FACTUAL / INFORMATIONAL</span>
            </Badge>
            <p className="text-xs text-text-muted mt-2">Neutral informational disclosure.</p>
          </div>
        </div>
      </section>

      {/* 2. Buttons */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">2. Buttons (Interactive States)</h2>
        <div className="flex flex-wrap gap-3 items-center">
          <Button variant="primary">Primary Action</Button>
          <Button variant="secondary">Secondary Action</Button>
          <Button variant="outline">Outline</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="danger">Danger</Button>
          <Button variant="primary" isLoading>Loading State</Button>
        </div>
      </section>

      {/* 3. Form Controls */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">3. Form Controls & Inputs</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-2xl">
          <FormField label="Issuer Name or Symbol" hint="As filed on SEBI/BSE" required>
            <Input placeholder="e.g. ACME Technologies Ltd" />
          </FormField>
          <FormField label="DRHP Filing Year" error="Please select a valid fiscal period">
            <Input defaultValue="2026" />
          </FormField>
        </div>
        <div className="space-y-2 max-w-xl">
          <Checkbox label="I confirm that I am at least 18 years of age (Mandatory)" defaultChecked />
          <Checkbox
            label="I accept the Statutory Investment Disclaimer"
            description="I acknowledge that the platform provides factual data and does not provide investment recommendations."
          />
        </div>
      </section>

      {/* 4. Cards & Tooltips */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">4. Cards & Tooltips</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card>
            <CardHeader>
              <CardTitle>Restated Metrics Summary</CardTitle>
              <CardDescription>Audited figures parsed from Section V</CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-xs text-text-muted">
                Valuation multiples are calculated deterministically.{" "}
                <Tooltip content="Price to Earnings ratio computed on diluted post-issue EPS">
                  <span className="font-semibold underline decoration-dotted text-text cursor-help">
                    P/E Multiple
                  </span>
                </Tooltip>{" "}
                stands at 24.8x.
              </p>
            </CardContent>
            <CardFooter>
              <Button size="sm" variant="outline">Inspect Citations</Button>
            </CardFooter>
          </Card>

          <EmptyState
            icon={<FileSpreadsheet className="h-6 w-6 stroke-[1.5]" />}
            title="No Documents Uploaded Yet"
            description="Upload an official DRHP or RHP filing to view extracted financial statements."
            action={<Button size="sm">Upload Document</Button>}
          />
        </div>
      </section>

      {/* 5. Dropzone */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">5. File Upload Dropzone (Visual State)</h2>
        <Dropzone />
      </section>

      {/* 6. Stepper */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">6. Pipeline Stepper</h2>
        <Stepper
          steps={[
            { id: "1", label: "Upload & Parse", status: "complete" },
            { id: "2", label: "Extract Figures", status: "complete" },
            { id: "3", label: "Consistency Checks", status: "current", description: "Verifying V-01..V-10" },
            { id: "4", label: "Risk Evaluation", status: "upcoming" },
          ]}
        />
      </section>

      {/* 7. Tables with Tabular Numerals */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">7. Financial Data Table (Tabular Numerals)</h2>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Metric</TableHead>
              <TableHead>Value (FY24)</TableHead>
              <TableHead>Source Page</TableHead>
              <TableHead>Verification Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow>
              <TableCell className="font-medium">Total Revenue</TableCell>
              <TableCell className="tabular-nums">₹1,420.50 Cr</TableCell>
              <TableCell className="text-xs font-mono text-primary">Page 142 <Footnote id={1} /></TableCell>
              <TableCell><Badge variant="concern-low" size="sm">RECONCILED</Badge></TableCell>
            </TableRow>
            <TableRow>
              <TableCell className="font-medium">Debt to Equity</TableCell>
              <TableCell className="tabular-nums">0.38</TableCell>
              <TableCell className="text-xs font-mono text-primary">Page 168 <Footnote id={2} /></TableCell>
              <TableCell><Badge variant="concern-low" size="sm">RECONCILED</Badge></TableCell>
            </TableRow>
            <TableRow>
              <TableCell className="font-medium">Promoter Share Pledged</TableCell>
              <TableCell className="tabular-nums">78.4%</TableCell>
              <TableCell className="text-xs font-mono text-primary">Page 68 <Footnote id={3} /></TableCell>
              <TableCell><Badge variant="concern-high" size="sm">HIGH CONCERN</Badge></TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </section>

      {/* 8. Accordions & Tabs */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">8. Collapsible Accordions & Tabs</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Accordion>
            <AccordionItem title="Rule R-01: Customer Concentration" defaultOpen>
              <p className="text-xs">Flags any issuer where top 3 customers contribute &gt; 50% of total revenue. Rule threshold is user-auditable.</p>
            </AccordionItem>
            <AccordionItem title="Rule R-03: Promoter Litigation">
              <p className="text-xs">Discloses pending criminal or tax litigation exceeding ₹10 Crore involving key promoters.</p>
            </AccordionItem>
          </Accordion>

          <Tabs
            tabs={[
              { id: "summary", label: "Summary View", content: <p className="text-xs text-text-muted p-4 bg-surface rounded-lg border">Two-minute executive summary of key metrics and red flags.</p> },
              { id: "detailed", label: "Detailed Line Items", content: <p className="text-xs text-text-muted p-4 bg-surface rounded-lg border">Full balance sheet line items, notes, and consistency checks.</p> },
            ]}
          />
        </div>
      </section>

      {/* 9. Feedback & Modals */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">9. Drawer & Notifications</h2>
        <div className="flex gap-3">
          <Button onClick={() => setDrawerOpen(true)}>Open Citation Drawer</Button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-3xl">
          <Toast type="success" title="Document Analyzed" message="Analysis complete in 42.1s with 0 errors." />
          <Toast type="warning" title="Promoter Pledge Detected" message="Rule R-03 raised: promoter pledge exceeds 50% threshold." />
        </div>
        <Drawer
          isOpen={drawerOpen}
          onClose={() => setDrawerOpen(false)}
          title="Prospectus Citation Drawer"
          description="Source page evidence snippet"
        >
          <div className="space-y-3 text-xs text-text">
            <div className="p-3 bg-surface-subtle rounded border border-border font-mono">
              &ldquo;The promoters have pledged 78.4% of total equity share capital as collateral for term loans...&rdquo;
            </div>
            <p className="text-text-muted">Cited in Draft Red Herring Prospectus, Section IV (Risk Factors), Page 68, Paragraph 3.</p>
          </div>
        </Drawer>
      </section>

      {/* 10. Notices & Skeletons */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-text">10. Disclaimers & Skeletons</h2>
        <DisclaimerBanner variant="statutory" />
        <RiskNote />
        <div className="space-y-2 max-w-sm">
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-3/4" />
          <Skeleton className="h-8 w-1/2" />
        </div>
      </section>
    </div>
  );
}
