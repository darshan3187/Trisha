# IPO Analyzer

An educational and research web platform that parses Indian IPO offer documents (DRHP/RHP PDFs), extracts structured factual data using an LLM, calculates financial ratios using deterministic Python code, and generates an objective, cited analysis with page-level source references.

> **Disclaimer:** This software is designed strictly for research, analysis, and educational purposes. It does not provide investment advice, trading calls, price targets, or financial recommendations. Users conduct their own evaluation against official filings.

---

## Repository Structure

```
ipo-analyzer/
  backend/            Django REST API and background workers (skeleton in Phase 0)
  frontend/           Next.js web application (placeholder in Phase 0)
  pipeline/           Pure-Python pipeline package (parsing, extraction, validation, metrics)
    src/ipo_pipeline/ Core pipeline package source code
    tests/            Unit and integration tests for the pipeline
    pyproject.toml    Pipeline package configuration, dependencies, and tool settings
  eval/
    answer_keys/      Hand-verified answer keys for benchmark documents
    reports/          Evaluation run outputs and metric reports (gitignored)
  data/
    raw/              Source offer documents / PDFs (gitignored)
    extracted/        Extracted intermediate JSON artifacts (gitignored)
  docs/               Architecture, design, security, and compliance documentation
  prompts/            Prompt series definitions and phase workflows
  scripts/            Operational and automation scripts
```

---

## Documentation Links

Detailed design documents are located in the [docs/](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs) folder:
- [About](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/About.md): Overview and problem statement
- [Architecture](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/Architecture.md): System components, data flows, and build phases
- [Business](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/Business.md): Project goals, target audience, and operating metrics
- [Functions](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/Functions.md): Functional and non-functional requirements catalog
- [Tech Stack](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/Tech_Stack.md): Technology choices and justifications
- [Security](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/Security.md): Security architecture, threat model, and phase checklists
- [Scalability](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/Scalability.md): Performance and growth management plan
- [Legal Compliance](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/Legal_Compliance.md): Regulatory boundaries and data protection planning
- [Reference Mapping](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/Reference_Mapping.md): UI/UX reference design patterns
- [Decisions Log](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/DECISIONS.md): Architectural and technical decisions record
- [Project Status](file:///c:/Users/darsh/OneDrive/Desktop/FIntech/Trisha/docs/PROJECT_STATUS.md): Roadmap and phase tracking

---

## Setup and Development

### Prerequisites
- Python 3.11+ (Python 3.13 tested)
- Git

### 1. Set Up Python Virtual Environment

Create and activate a virtual environment for development (do not commit virtual environment directories):

```bash
# From the repository root
python -m venv .venv

# On Windows (PowerShell)
.venv\Scripts\Activate.ps1

# On macOS/Linux
source .venv/bin/activate
```

### 2. Install the Pipeline Package in Editable Mode

Install the pure-Python pipeline package along with development dependencies:

```bash
pip install --upgrade pip
pip install -e "./pipeline[dev]"
```

Alternatively, `uv` can be used to run commands or install dependencies quickly:

```bash
python -m uv pip install -e "./pipeline[dev]"
```

### 3. Configure Local Environment

Copy the example environment template:

```bash
cp .env.example .env
```

Review `.env` and fill in local service settings. Never commit real credentials or `.env` to git.

### 4. Set Up Pre-Commit and Secret Scanning

Install `pre-commit` to run linting and secret scanning automatically before each commit:

```bash
pip install pre-commit
pre-commit install
```

To install `gitleaks` locally for secret scanning:
- Windows: `winget install Gitleaks.Gitleaks` or `scoop install gitleaks`
- macOS: `brew install gitleaks`
- Linux: Download release binary from `https://github.com/gitleaks/gitleaks/releases`

---

## Running Quality and Validation Checks

All checks can be run directly inside the `pipeline/` directory:

```bash
# Navigate to the pipeline directory
cd pipeline

# 1. Run Ruff linting
ruff check .

# 2. Run Ruff format check
ruff format --check .

# 3. Run Mypy type checks
mypy src tests

# 4. Run Pytest suite
pytest
```

If using `uv` without activating a virtual environment:

```bash
# From pipeline/
python -m uv tool run ruff check .
python -m uv tool run ruff format --check .
python -m uv tool run mypy src tests
python -m pytest
```
