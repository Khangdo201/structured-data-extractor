# AI generation and audit log
## Initial request
User asked ChatGPT to build the assignment's invoice extraction pipeline: Pydantic v2 nested invoice schema, native OpenAI structured outputs, bounded reflection with validation traces, JSON repair and DLQ, Streamlit UI, and tests. The assignment prompt specifies the detailed field contract and failure cases.

## Initial output and actual corrections
1. Initial UI used `if st.button('Run extraction') or st.button('Simulate Edge Case Failure'):`. Short-circuit evaluation could omit the second widget, and clicking it did not force failure mode. Changed to two independent button calls and explicitly set hard-failure mode when the failure button is clicked.
2. Initial fallback module imported `json_repair` at module import time. Test collection failed in the build environment because that dependency was unavailable. Moved import inside `repair()` so normal extraction and validation can still run, and the failure is captured in the fallback log. Dependency remains required for actual heuristic repair; verify it locally.

## Additional design checks
- Pydantic v2 uses field_validator, model_validator and model_dump.
- Retry prompts are bounded to 12,000 source characters, 6,000 previous-output characters and 4,000 error characters; long documents can lose relevant context.
- Heuristic output must pass full schema validation; no partial record is returned as success.
- Ordinal dates are normalized before validation. Monetary reconciliation uses Decimal comparisons.
- Provider responses are mocked in automated tests. Live API and Streamlit not verified in build environment.

## Student verification (complete after running locally)
Record your actual test results, live extraction results, reflection/DLQ observations and any additional corrections here. Do not claim personal review until performed.

## Local verification - December 12, 2026
- Successfully installed dependencies using uv and Python 3.11.
- Tested live OpenAI extraction using invoice_messy.pdf.
- Live extraction succeeded on Attempt 1 with a validated total of $22.00.
- Reflection simulation rejected an incorrect total of $99.00 and recovered the correct $22.00 total on Attempt 2.
- Hard failure simulation stopped after 3 attempts, attempted heuristic JSON repair, and routed the invalid payload to the DLQ without crashing.
- Executed uv run pytest -v: all 6 tests passed in 0.47 seconds.
- Verified that the failure simulation button selects hard failure mode. Run extraction must then be clicked to execute the simulation.
- Live extraction uses OpenAI, while reflection and hard failure demonstrations use controlled simulated responses.
