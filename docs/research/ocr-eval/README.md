# OCR evaluation harness

This directory contains a self-authored, project-owned evaluation corpus. It is **not** a measured accuracy result.

## What is separated

- OCR text exact match
- JSON/schema parsing
- whitespace-normalized LaTeX exact match
- KaTeX rendering with `trust: false`
- independent semantic correctness
- manual correction rate
- diagram semantics, reviewed separately

Every proportion includes its sample count and a Wilson 95% confidence interval. Diagram understanding is never inferred from successful formula rendering.

## Fail-closed gates

Live paid requests require all of the following:

1. `corpus-review.json` has `status: VERIFIED`, a matching `corpusSha256`, an independent reviewer and a review date (`reviewedAt`).
2. `--approval-file` names a pinned provider, endpoint, model, request limit, approved budget and authorization reference.
3. `LGXT_OCR_EVAL_API_KEY` is supplied at runtime, unless the approved provider is `Local`. Verify the endpoint itself before sending data.
4. `--allow-paid` is passed explicitly.

The harness makes one sequential request per case and never retries a paid call. Model keys are not written to results.

Independent review of model outputs is supplied separately with `--review-file`; without it, semantic and manual-correction metrics remain `NOT_VERIFIED`.

## Commands

Run from the repository root with the [test dependencies](../../../CONTRIBUTING.md),
Playwright Chromium and the frontend packages (`npm ci --prefix frontend`).
The default renderer reads KaTeX from the local frontend installation.
The first command writes to a separate directory to preserve the checked-in
example. Use a private output path for any real responses.

```bash
# Synthetic harness regression only; never an accuracy claim
python scripts/evaluate_ocr.py --mode mock --output work/ocr-eval/results.json

# Evaluate archived outputs without making requests
python scripts/evaluate_ocr.py --mode replay --responses path/to/live-responses.jsonl --review-file path/to/manual-review.json --output path/to/private-results.json

# Authorized live run; refused until the corpus review and provider approval are complete
python scripts/evaluate_ocr.py --mode live --approval-file path/to/approval.json --allow-paid --output path/to/private-results.json
```

Without `--output`, the script overwrites `docs/research/ocr-eval/results.json`. Current state remains **BLOCKED** pending independent ground-truth review, an approved provider/model and request budget, and live responses.

The independent reviewer must not be the coding agent that authored the harness or the model prompt. That separation is required before live-output semantic metrics can be treated as reviewed evidence.
