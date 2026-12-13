# Structured Data Extractor
Commercial invoice extraction with OpenAI Structured Outputs, Pydantic v2 and bounded reflection.

```mermaid
flowchart TD
 A[PDF or HTML] --> B[Text extraction]
 B --> C[Constrained OpenAI decoding]
 C --> D{Pydantic validation}
 D -->|Pass| E[Validated JSON and reconciliation]
 D -->|Fail and attempts remain| F[Corrective prompt and backoff]
 F --> C
 D -->|Exhausted| G[JSON repair and revalidation]
 G -->|Pass| E
 G -->|Fail| H[Dead-letter queue]
```

## Setup (Windows PowerShell)
Python 3.11+ and uv required. From project root:
```powershell
uv python pin 3.11
uv sync
Copy-Item .env.example .env
# Edit .env locally and set OPENAI_API_KEY
uv run python -m pytest -v
uv run streamlit run src/app.py
```
Deploy on Streamlit Community Cloud with `src/app.py` as entrypoint and `OPENAI_API_KEY` in Secrets. Never commit `.env`. Use synthetic invoices only; cloud DLQ files are ephemeral and may contain document contents. No OCR support for image-only PDFs.

## Schema
Invoice number (regex string), vendor (nonempty string), date (ISO date or supported ordinal date), line items (nonempty list), subtotal, tax and total (nonnegative finite floats), currency (USD/EUR/GBP). Each item contains description, positive integer quantity, positive unit price and nonnegative line total. Decimal-based comparisons enforce item multiplication, subtotal and grand total within 0.02. The provider wire schema enforces shape; local validators enforce semantics.

## Demo
Upload `samples/invoice_messy.pdf` in live mode. Expected total USD 22. Select simulated reflection recovery to demonstrate a deterministic injected mismatch followed by a corrected response. Click Simulate Edge Case Failure to demonstrate DLQ. Simulations are mocked, not live model calls. The tests use mocked provider responses. Live API and UI require verification after installing dependencies.

## AI audit
See `ai_prompt_log.md` for baseline defects and corrections. Review the code and add your own verification notes before submission.

## Live Deployment
https://khang-structured-data-extractor.streamlit.app/

## Verification Results
- Local automated tests: 6/6 passed.
- Local and cloud OpenAI extraction: successful.
- Simulated reflection recovery: successful after 2 attempts.
- Simulated hard failure: routed to DLQ after 3 attempts.
