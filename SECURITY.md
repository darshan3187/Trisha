# Security Policy

## Reporting Security Vulnerabilities

We take the security of this project seriously. If you discover a vulnerability or potential security risk, please report it privately.

**Contact:** `security@example.com` (PROVISIONAL / NEEDS HUMAN DECISION: Set primary security contact email address)

Please include:
- A description of the issue and potential impact
- Detailed steps to reproduce or a proof of concept
- Any potential remediations or mitigations you have identified

We will review your submission promptly and coordinate disclosure responsibly. Please do not open public GitHub issues for security vulnerabilities.

---

## Critical Repository Guidelines

1. **Never Commit Secrets or API Keys:**
   - All credentials (e.g., LLM API keys, database credentials, Django secret keys) must reside in local environment variables or `.env` files.
   - `.env` files and local secrets are excluded by `.gitignore`.
   - Automated secret scanners (such as `gitleaks`) must be run prior to committing changes.

2. **Never Commit Source Documents or Extracted Data:**
   - Raw offer documents (DRHP / RHP PDFs) and extracted data artifacts belong in `data/raw/` and `data/extracted/` respectively, which are gitignored.
   - Documents may be large or contain information that should not bloat the repository history.

3. **Data Protection and User Privacy:**
   - Do not log raw document contents, full LLM prompts, or sensitive user information in application logs.
   - For error tracking and telemetry, log only identifiers, operation counts, and sanitised messages.

4. **Product Compliance and Research Scope:**
   - This platform provides factual research and educational analysis from public regulatory filings.
   - It does not provide investment advice, trading calls, price targets, or financial recommendations.
