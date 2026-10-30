# Ground-Truth Answer Keys

This directory contains human-verified ground-truth answer keys used by the automated evaluation harness (`eval/run_eval.py`) to measure LLM extraction accuracy.

## How to Create an Answer Key

1. **Copy the Template:**
   Copy `TEMPLATE.yaml` to a new file named after the document SHA-256 hash or company slug (e.g., `2c526ad4cf1336220b3034d3dd5f3a7dae1b28528ed5133327caa0393071fa6e.yaml` or `jio_ipo.yaml`).

2. **Ground Rules for Human Reviewers:**
   - **Do NOT convert units:** If the financial table states numbers in "Lakhs", enter the exact number printed and specify `unit: "INR Lakh"`. Do not convert to Crores.
   - **Do NOT calculate values:** If a ratio or total is not explicitly printed in the document, leave `value: null`.
   - **Record 1-based PDF physical page numbers:** Note the physical page number shown in the PDF viewer (1-indexed), so citation verification can match it.
   - **Absent fields:** If a field does not appear in the document (for example, `price_band` in a DRHP), leave `value: null`.

3. **Running Evaluation:**
   Once an answer key is placed in this directory, run:
   ```bash
   python eval/run_eval.py
   ```
   The evaluation harness will compare field-by-field and generate a markdown accuracy report in `eval/reports/`.
