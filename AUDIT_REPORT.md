# Independent Engineering Audit Report: IPO Prospectus Analyzer

**Audit Date:** October 31, 2026
**Auditor Role:** Senior Full-Stack Engineer / Financial Systems Auditor
**Scope:** Architecture, UI/UX, Data Provenance, Frontend–Backend Integration, Financial Correctness, Security & Reliability
**Target Codebase:** IPO Analyzer (`pipeline/`, `backend/`, `frontend/`)

---

## Executive Summary

The IPO Prospectus Analyzer is designed as an educational, SEBI-compliant analysis platform for Indian IPO Draft Red Herring Prospectuses (DRHP) and Red Herring Prospectuses (RHP).

The underlying data processing engine (`pipeline/`) and Django backend services (`backend/`) demonstrate sound architectural fundamentals in isolation:
- The **108-test pipeline suite** passes cleanly, executing deterministic mathematical validations, Pydantic schema parsing, and automated compliance wording guards.
- The **58-test backend Django suite** passes cleanly, confirming model constraints, permission classes, throttling rules, and data access controls.

However, **the application as an integrated whole is currently non-functional for end-to-end user workflows**. The frontend (`frontend/src/`) was developed against an offline synthetic mock layer (`frontend/src/lib/mockData.ts`), resulting in:
1. **Critical CORS Blocker:** The Django backend does not have `django-cors-headers` installed or configured in middleware. Browser cross-origin requests from `http://localhost:3000` to `http://127.0.0.1:8000` are blocked by browser CORS policy.
2. **Silent Mock Fallback Masking Failures:** The frontend API client silently catches network fetch errors in development and returns mock data, creating the illusion of a working application while completely hiding backend connectivity failures.
3. **Hardcoded Financial Data in JSX:** Critical report sections (the 3-year Restated Financial Statements table, performance trajectory progress bars, ratio calculation inputs, peer comparison issuer figures, and citation page numbers) are **statically hardcoded directly in JSX**, rather than rendered from extracted document data.
4. **Pervasive Schema & Contract Mismatches:** The backend `ipo_pipeline` serializes standardized metrics as rich nested `MetricResult` objects (`{ metric_id, name, value, unit, inputs_used }`), whereas the frontend report view and comparison matrix expect flattened primitive fields (`pe_diluted`, `debt_to_equity`). If real backend data were supplied, multiple fields would display `undefined` or `"[object Object]"`.
5. **Report Assembly Data Omission:** The pipeline orchestrator (`pipeline/src/ipo_pipeline/run.py`) successfully extracts multi-year statements (`financial_years`) and objects of the issue (`objects_of_issue.breakdown`), but **drops both blocks when assembling the final `report.json`**.
6. **Zero Database Records:** The active SQLite database (`data/db.sqlite3`) contains **0 users, 0 documents, and 0 reports**.

Below is the exhaustive, evidence-backed audit across all six requested areas.

---

## 1. UI Audit by Page and Severity

### 1.1 Page-by-Page Findings

| Page / Route | Component / File | Severity | Issues Identified |
|---|---|---|---|
| **Report View**<br>`/reports/[id]` | `frontend/src/app/(app)/reports/[id]/page.tsx` | **CRITICAL** | **Hardcoded Financial Data in JSX:** All financial statements (Revenue, PAT, Net Worth, Operating Cash Flow for FY22–FY24), progress bar percentages (`95%`, `78%`, `66%`), ratio formula inputs, and peer table issuer metrics are static JSX strings. They do not react to the active document. |
| **Report View**<br>`/reports/[id]` | `frontend/src/app/(app)/reports/[id]/page.tsx` | **HIGH** | **Static Citation Page Numbers:** Citation drawer buttons pass hardcoded page numbers (`88`, `168`, `54`, `145`, `142`, `144`, `92`, `112`) to `openCitation` rather than dynamic page references extracted from the document. |
| **Report View**<br>`/reports/[id]` | `frontend/src/app/(app)/reports/[id]/page.tsx` | **MEDIUM** | **Duplicate Disclaimers & Print Styling:** The page contains a full disclaimer card at the bottom, while the layout already renders both a top statutory banner and a bottom disclaimer footer. The "Print Report" action invokes `window.print()` without `@media print` CSS, printing navigation, buttons, and tab controls without print formatting. |
| **Document Status**<br>`/documents/[id]` | `frontend/src/app/(app)/documents/[id]/page.tsx` | **CRITICAL** | **Broken Polling URL Parameter:** Polling triggers `api.analysis.getJob("job_" + documentId)`. The backend Django endpoint `path("jobs/<uuid:pk>/")` expects a valid UUID. A string starting with `"job_"` returns HTTP 404 or fails validation. |
| **Comparison Matrix**<br>`/compare` | `frontend/src/app/(app)/compare/page.tsx` | **HIGH** | **Contract Mismatch & Object Stringification:** Backend returns `{"comparison": [doc_items]}`. Frontend expects an array of `{ metric, values: { doc_id: val } }`. In the fallback renderer, `getMetricValue` on `debt_to_equity` returns an object, which JavaScript renders as `"[object Object]"`. |
| **Comparison Matrix**<br>`/compare` | `frontend/src/app/(app)/compare/page.tsx` | **MEDIUM** | **Mobile Horizontal Overflow:** Selecting 3 prospectuses creates a 4-column table ($>900\text{px}$ minimum width). On mobile screens ($375\text{px}$), the table triggers horizontal overflow and truncates column headers. |
| **Exit Planner**<br>`/planner/[docId]` | `frontend/src/app/(app)/planner/[documentId]/page.tsx` | **HIGH** | **Payload Schema Rejection:** Submitting a rule sends `{ document_id, target_gain_percent, stop_loss_percent, ... }` as flat top-level keys. Backend `ExitPlanSerializer` strictly requires `{ document_id, rules: { ... } }`, causing HTTP 400 validation rejection. |
| **Exit Planner**<br>`/planner/[docId]` | `frontend/src/app/(app)/planner/[documentId]/page.tsx` | **MEDIUM** | **Hardcoded Default Inputs:** Inputs default to hardcoded values (`₹320.00`, `30` shares, `1` lot, `₹380.00`) instead of populating from the document's extracted price band and lot size. |
| **Upload Flow**<br>`/upload` | `frontend/src/app/(app)/upload/page.tsx` | **LOW** | **Static Daily Quota Display:** The badge displays static text *"Daily upload quota: 1 of 5 used today"* instead of reading real user usage from the backend. |
| **Account View**<br>`/account` | `frontend/src/app/(app)/account/page.tsx` | **HIGH** | **Client-Side Export Workaround:** "Download Data (JSON)" constructs a client-side bundle from `api.auth.me()`, `api.documents.list()`, and `api.planner.list()`, bypassing the official backend DPDP endpoint `POST /api/v1/data-rights/export/`. |
| **Citation Drawer** | `frontend/src/components/report/CitationDrawer.tsx` | **CRITICAL** | **Iframe Download Disposition & Auth Failure:** Backend `DocumentDownloadView` returns `Content-Disposition: attachment`, which forces a browser file download instead of inline iframe rendering. Furthermore, browsers do not attach `Authorization: Token` headers to `<iframe>` requests, causing HTTP 401 when token authentication is used. |

---

### 1.2 Proposed Professional Financial Research Dashboard Design

To transform the interface from a collection of isolated cards into an institutional-grade financial analysis terminal:

1. **Information Architecture & Workspace Density:**
   - Implement an institutional split-pane layout: Left navigation/meta rail (Filing SHA, Issue Details, Verification Confidence), Center analytical canvas (Restated Financials, Variance Analysis, Risk Flags), Right interactive drawer/context inspector (Page Citation, Verbatim Text, Extraction Confidence).
   - Use compact, high-density financial typography with tabular figures (`tnum`) and explicit units in table column headers (`₹ in Crore, except per-share data`).
2. **Unified Data State Machine:**
   - Replace manual per-component `useState` with a unified data fetching state: `IDLE | LOADING | ERROR | READY`.
   - Never render mock values as fallbacks when a network request fails; display an explicit, helpful error state with a retry button.
3. **Responsive Visualizations:**
   - Replace static HTML progress bars with SVG/Canvas-based financial charts that dynamically scale to container width.
   - Include data tables below every chart for screen-reader accessibility and precision auditing.

---

## 2. Hardcoded and Mock Data Inventory

Every instance of hardcoded entities, financial metrics, and synthetic data in the codebase has been identified below:

### 2.1 Frontend Hardcoded Data in Production Components

```
File: frontend/src/app/(app)/reports/[id]/page.tsx
---------------------------------------------------------------------------------------------------------------------
Line 382:  "₹1,420.50 Cr (+22.5%)"                                 [Hardcoded FY24 Revenue string]
Line 385:  style={{ width: "95%" }}                                 [Hardcoded progress bar width]
Line 392:  "₹1,159.80 Cr (+17.2%)"                                 [Hardcoded FY23 Revenue string]
Line 395:  style={{ width: "78%" }}                                 [Hardcoded progress bar width]
Line 402:  "₹989.40 Cr"                                            [Hardcoded FY22 Revenue string]
Line 405:  style={{ width: "66%" }}                                 [Hardcoded progress bar width]
Line 425:  "₹1,420.50 Cr", "₹1,159.80 Cr", "₹989.40 Cr"            [Hardcoded Revenue table cells]
Line 431:  openCitation(142, "Revenue from Operations", ...)        [Hardcoded Page 142 citation]
Line 440:  "₹201.70 Cr", "₹148.20 Cr", "₹112.50 Cr"                [Hardcoded PAT table cells]
Line 446:  openCitation(142, "PAT", ...)                           [Hardcoded Page 142 citation]
Line 455:  "₹765.82 Cr", "₹584.10 Cr", "₹435.90 Cr"                [Hardcoded Net Worth table cells]
Line 461:  openCitation(144, "Net Worth", ...)                     [Hardcoded Page 144 citation]
Line 470:  "₹128.40 Cr", "₹94.20 Cr", "₹71.80 Cr"                  [Hardcoded Operating Cash Flow cells]
Line 476:  openCitation(145, "Operating Cash Flow", ...)           [Hardcoded Page 145 citation]
Line 505:  "Hypothetical issue price anchor: ₹320.00"              [Hardcoded formula input string]
Line 506:  "Diluted Post-Issue EPS: ₹12.90 per equity share"       [Hardcoded formula input string]
Line 510:  openCitation(88, "Diluted EPS", ...)                    [Hardcoded Page 88 citation]
Line 524:  "Total Borrowings: ₹2,450.80 Million"                   [Hardcoded formula input string]
Line 525:  "Net Worth: ₹7,658.20 Million"                          [Hardcoded formula input string]
Line 529:  openCitation(168, "Debt to Equity", ...)                [Hardcoded Page 168 citation]
Line 544:  openCitation(142, "ROE", "18.4%", ...)                  [Hardcoded Page 142 citation]
Line 570:  openCitation(92, "Peer Comparison", "Table 5.4", ...)   [Hardcoded Page 92 citation]
Line 586:  "24.8x", "18.4%", "0.32"                                [Hardcoded issuer row in Peer Table]
Line 628:  ((Number(f.amount_crore) / 650) * 100).toFixed(1)       [Hardcoded 650 Cr total issue divisor]
Line 226:  openCitation(88, "P/E Diluted", ...)                    [Hardcoded Page 88 card citation]
Line 248:  openCitation(168, "Debt to Equity", ...)                [Hardcoded Page 168 card citation]
Line 270:  openCitation(54, "Fresh Issue %", ...)                  [Hardcoded Page 54 card citation]
Line 290:  openCitation(145, "Operating Cash Flow", ...)           [Hardcoded Page 145 card citation]
```

```
File: frontend/src/app/(app)/planner/[documentId]/page.tsx
---------------------------------------------------------------------------------------------------------------------
Line 27:   useState<string>("15")                                  [Hardcoded target gain % default]
Line 29:   useState<string>("50")                                  [Hardcoded exit allocation quantity % default]
Line 33:   useState<string>("320")                                 [Hardcoded issue price default]
Line 34:   useState<string>("30")                                  [Hardcoded lot size default]
Line 35:   useState<string>("1")                                   [Hardcoded allotted lots default]
Line 36:   useState<string>("380")                                 [Hardcoded hypothetical listing price]
```

### 2.2 Mock Data Layer & Interception Logic

```
File: frontend/src/lib/mockData.ts
---------------------------------------------------------------------------------------------------------------------
Lines 9-15:    mockUser: "analyst@example.com", "usr_01j7sample0000000000000001"
Lines 17-51:   mockDocuments: 3 synthetic documents ("Alpha Technologies", "Bharat Logistics", "NexGen Energy")
               Note: mockDocuments[0].sha256 ("72480c2e...") matches the real hash of data/raw/jio_ipo.pdf,
               but the company name was renamed to "Alpha Technologies Solutions Ltd".
Lines 53-74:   mockJobs: Synthetic running Celery job with hardcoded timings (12.4s, 18.2s, 4.1s).
Lines 76-240:  mockReportFactsOnly: Synthetic report data replacing real extracted values with fixed ratios
               (P/E 24.8x, D/E 0.32, ROE 18.4%, Fresh Issue 65.0%).
Lines 242-270: mockReportFull: Synthetic 5-factor scorecard with hardcoded categorical bands.
Lines 272-290: mockCitationsPage142: Hardcoded page 142 citation results.
```

```
File: frontend/src/lib/api.ts
---------------------------------------------------------------------------------------------------------------------
Line 20:       const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK === "true";
Lines 103-112: Silent Fallback:
               if (err instanceof TypeError && err.message.includes("fetch") && process.env.NODE_ENV !== "production") {
                 console.warn(`[API] Backend unreachable at ${url}. Serving mock data.`);
                 return handleMockRequest<T>(endpoint, options);
               }
Lines 116-250: handleMockRequest: Comprehensive router intercepting all 14 API endpoints and returning mock objects.
```

---

## 3. Frontend–Backend Integration Verification

### 3.1 Trace of Complete User Flow

```
[ User PDF Upload ]
        │
        ▼ (POST /api/v1/documents/upload/)
[ Frontend Next.js Client ]
        │ ❌ FAILS: Cross-Origin Request Blocked (CORS headers missing on Django)
        │ ⚠️ SILENT FALLBACK: Intercepted by api.ts; returns mockDocuments[0]
        ▼
[ Backend Django /api/v1/documents/upload/ ]
        │ (Never reached from browser)
        ▼
[ Celery Background Worker ]
        │ (Never dispatched from browser)
        ▼
[ Pipeline run_pipeline() ]
        │ (Never executed from browser upload)
        ▼
[ Database Persistence ]
        │ Current status: 0 records in data/db.sqlite3
        ▼
[ Frontend Report View ]
        │ ⚠️ Renders hardcoded JSX strings and mockReportFactsOnly
```

### 3.2 Evidence of Integration Blockers

1. **CORS Headers Missing (`backend/config/settings/base.py`):**
   - `CORS_ALLOWED_ORIGINS` is parsed in `env`, but `django-cors-headers` is **not installed in `backend/requirements.txt`**, not listed in `INSTALLED_APPS`, and `corsheaders.middleware.CorsMiddleware` is not in `MIDDLEWARE`.
   - *Result:* When `fetch("http://127.0.0.1:8000/api/v1/...")` is called from `http://localhost:3000`, the browser rejects the response due to missing `Access-Control-Allow-Origin`.
2. **Silent Mock Fallback Masking Network Errors (`frontend/src/lib/api.ts`):**
   - Lines 103–112 catch `TypeError: Failed to fetch` and route to `handleMockRequest`.
   - *Result:* The developer and user see a successful UI transition, completely masking that the backend was never reached.
3. **Invalid Job Polling Key (`frontend/src/app/(app)/documents/[id]/page.tsx`):**
   - Line 101 executes `api.analysis.getJob("job_" + documentId)`.
   - *Result:* Backend URL pattern is `path("jobs/<uuid:pk>/", ...)`. Passing `"job_<id>"` fails Django's UUID converter with HTTP 404.
4. **Download Endpoint Disposition (`backend/apps/documents/views.py`):**
   - Line 126 sets `response["Content-Disposition"] = f'attachment; filename="{doc.original_filename}"'`.
   - *Result:* When embedded inside `<iframe src="/documents/<id>/download/#page=142">`, browsers trigger a file download prompt rather than rendering the document inline.
5. **Database Evidence:**
   - Direct query of `data/db.sqlite3`:
     ```sql
     SELECT COUNT(*) FROM users;     -- Output: 0
     SELECT COUNT(*) FROM documents; -- Output: 0
     SELECT COUNT(*) FROM reports;   -- Output: 0
     ```

---

## 4. Financial Calculation and Extraction Defects

### 4.1 Schema Divergence Between Backend and Frontend

The pipeline calculator (`pipeline/src/ipo_pipeline/metrics/calculator.py`) produces mathematically grounded metrics wrapped in `MetricResult` models:

```json
// Backend Pipeline Output (metrics.valuation.pe_ratio_diluted)
{
  "metric_id": "M-PE-DILUTED",
  "name": "Price-to-Earnings (Diluted EPS)",
  "value": "24.81",
  "unit": "x",
  "formula_id": "F-PE-01",
  "inputs_used": [
    {
      "field_name": "issue_price",
      "raw_value": 320.0,
      "normalized_value": "320.00",
      "unit": "INR",
      "page": 88
    },
    {
      "field_name": "diluted_eps",
      "raw_value": 12.9,
      "normalized_value": "12.90",
      "unit": "INR",
      "page": 88
    }
  ],
  "note": null
}
```

However, the frontend component (`frontend/src/app/(app)/reports/[id]/page.tsx`) was coded against the synthetic mock, expecting:
```javascript
// Frontend Expectation
valuation.pe_diluted // Expects flat primitive string: "24.8"
```
Because `valuation.pe_diluted` does not exist on the backend model (where the key is `pe_ratio_diluted.value`), loading real data causes the UI to render `STRINGS.common.notAvailable` ("Not available in this document").

### 4.2 Report Assembly Data Dropping

In `pipeline/src/ipo_pipeline/run.py` (lines 214–250), `report: dict[str, Any]` is assembled.
- The pipeline extractor successfully produces `extraction.financial_years` (containing 3-year restated Revenue, PAT, Net Worth, Borrowings, Cash Flow from Operations, and EPS).
- The pipeline extractor successfully produces `extraction.objects_of_issue.breakdown` (itemized utilization schedule with amounts and page numbers).
- **Defect:** `run.py` **omits both blocks from `report`**. Consequently, `report.json` contains no financial statement rows or objects of issue items, which led directly to the frontend hardcoding these tables in JSX.

### 4.3 DRHP Undetermined Price Handling

In `data/raw/jio_ipo.pdf` (a real DRHP), the price band is unstated: `₹[●] to ₹[●]`.
- The backend pipeline correctly identifies this and sets `valuation.pe_ratio_diluted.value = null` with note *"Price not available (DRHP or unstated price band)"*.
- **Defect in Mock:** The frontend mock replaces this with a hardcoded `24.8x` multiple, misrepresenting a DRHP as having a determined valuation multiple.

---

## 5. Security and Reliability Audit

| Area | Status | Audit Assessment |
|---|---|---|
| **Upload Validation** | **COMPLIANT** | Backend validates PDF magic bytes (`%PDF-`), enforces 50 MB limit, and rejects non-PDF files safely. |
| **Storage Sandboxing** | **COMPLIANT** | Uploaded files are stored in `data/uploads/<uuid>.pdf` outside public web roots; file paths are never exposed in download URLs. |
| **Secrets Management** | **ATTENTION** | `SECRET_KEY` in `backend/config/settings/base.py` falls back to an insecure default if unset. Production settings (`config.settings.prod`) properly refuse to start without `SECRET_KEY`. |
| **IDOR Protection** | **COMPLIANT** | Object-level permissions (`IsOwnerOrPublic`) verify user ownership on documents, reports, and jobs before serving data. |
| **Error Handling** | **COMPLIANT** | Production settings and API exception handlers scrub raw Python tracebacks, returning structured error codes (`ERR_FILE_NOT_FOUND`, `ERR_VALIDATION`). |
| **Authentication in Iframes** | **DEFECT** | `CitationDrawer` embeds an `<iframe>` targeting `/documents/<id>/download/`. If token authentication is used, the iframe cannot pass the `Authorization` header, failing with HTTP 401. |

---

## 6. Test Suite Execution Results

All available automated test suites were executed directly during this audit:

| Test Suite | Command Run | Tests Executed | Passed | Failed | Duration | Notes |
|---|---|---|---|---|---|---|
| **Backend API** | `.\.venv\Scripts\pytest backend` | 58 | **58** | 0 | 2.87s | Model constraints, auth, permissions, throttling passed. |
| **Pipeline Core** | `.\.venv\Scripts\pytest pipeline/tests` | 108 | **108** | 0 | 131.69s | Extraction, math, ratios, red flags, wording guard passed. |
| **Frontend Unit** | `npm --prefix frontend test` | 9 | **9** | 0 | 1.83s | Vitest suite for calculators, compliance, scoring contracts. |
| **Frontend Lint** | `npm --prefix frontend run lint` | — | **0 warnings** | 0 | 6.8s | ESLint passed cleanly. |
| **TypeScript Check** | `tsc -p frontend/tsconfig.json --noEmit` | — | **0 errors** | 0 | 10.2s | Type checker passed cleanly. |
| **Frontend Build** | `npm --prefix frontend run build` | 21 routes | **21 static** | 0 | 48.2s | Production Next.js build compiled successfully. |
| **Wording Check** | `python scripts/check_wording.py` | Full repo | **PASS** | 0 | 1.4s | Zero SEBI advice terms detected. |

---

## 7. Categorized Summary of Problems

### Confirmed Defects (Verified with Concrete Evidence)
1. **Missing CORS Configuration:** Django lacks `django-cors-headers` package and middleware. Cross-origin browser calls from Next.js fail.
2. **Silent Mock Fallback in API Client:** Network fetch failures are caught and silently routed to static mock data in development mode.
3. **Hardcoded Financial Figures in JSX:** Restated revenue, PAT, net worth, cash flow tables, and progress bars in `/reports/[id]` are static strings.
4. **Hardcoded Citation Page Numbers in JSX:** Citation drawer triggers pass hardcoded page integers (88, 168, 54, 145) rather than extracted page citations.
5. **Report Assembly Drops Extracted Financials:** `pipeline/src/ipo_pipeline/run.py` extracts 3-year financial statements and objects of issue, but omits them from `report.json`.
6. **Metric Schema Property Name Mismatch:** Backend serializes `pe_ratio_diluted: MetricResult`, frontend expects `pe_diluted: string`.
7. **Comparison Endpoint Contract Mismatch:** Backend returns document list; frontend expects metric row list.
8. **Exit Plan Serializer Rejection:** Frontend sends flat rule keys; backend serializer requires a nested `rules: {}` dictionary.
9. **Job Polling 404 Error:** Status page polls `/jobs/job_<id>/` which fails Django's `<uuid:pk>` route.
10. **PDF Download Header Forces Save:** `Content-Disposition: attachment` prevents inline viewing inside the Citation Drawer `<iframe>`.
11. **Database Unpopulated:** `data/db.sqlite3` contains 0 users, 0 documents, and 0 reports.

### Suspected Problems (High Probability, Pending Real Data Test)
1. **PDF Citation Highlighting:** PDF viewers inside standard browser iframes cannot highlight bounding boxes on physical PDF pages without a dedicated canvas renderer (e.g., PDF.js).
2. **DRHP Price-Dependent Metrics:** For DRHPs lacking a price band, multiple valuation metrics are rightly null; the UI needs dedicated visual indicators explaining why valuation multiples cannot be computed until the RHP price band is filed.

---

## 8. Prioritized Remediation Roadmap

```
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 1: Infrastructure & Backend Connectivity (CRITICAL)               │
│ - Install and configure django-cors-headers in backend settings        │
│ - Fix Content-Disposition to inline in DocumentDownloadView             │
│ - Disable silent mock fallback in api.ts when backend is configured    │
│ - Correct job status polling URL to use valid Job UUID                  │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 2: Pipeline Report Schema Harmonization (HIGH)                   │
│ - Update ipo_pipeline/run.py to bundle financial_years and             │
│   objects_of_issue into report.json                                    │
│ - Update serializers.py to serve extracted statements in ReportDetail   │
│ - Align compare endpoint output format with frontend matrix parser     │
│ - Wrap exit plan payload in rules: {} dictionary                        │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 3: Frontend Dynamic Data Wiring (HIGH)                           │
│ - Replace hardcoded table rows in reports/[id] with dynamic mapping    │
│ - Map MetricResult.value, unit, and inputs_used dynamically            │
│ - Read citation page numbers directly from extracted evidence          │
│ - Auto-populate Exit Planner inputs from document price band/lot size  │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 4: UI/UX & Responsive Refinement (MEDIUM)                        │
│ - Streamline duplicate disclaimer cards                                │
│ - Fix comparison table overflow on mobile viewports                    │
│ - Add @media print styles for executive report printing                │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 5: End-to-End Live Verification (VALIDATION)                     │
│ - Process data/raw/jio_ipo.pdf through full upload -> extraction -> UI │
│ - Verify real database persistence in data/db.sqlite3                  │
│ - Validate zero mock usage and zero hardcoded figures                  │
└────────────────────────────────────────────────────────────────────────┘
```

---
*End of Audit Report. No application code has been modified during this audit. Awaiting approval to proceed with Phase 1 fixes.*
