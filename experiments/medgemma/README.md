# PRAI MedGemma 2 evidence-locator experiment

This is a synthetic-data-only, read-only shadow experiment for the PRAI v0.5
foundation. It is **not** part of the application runtime. No API route,
provider factory, checklist, database schema, OCR pipeline or dependency of the
existing application is changed. The legacy v0.4 dashboard remains independent.

## Why test this?

`foundation/evidence.py` already defines `EvidenceProvider.locate(page, allowed)`.
The baseline uses a heading classifier in `intelligence.py`. Its exact-match
traceability is valuable, but some regional categories are not represented in
its examples (notably oncology terminology). A medical language model might
recognize document synonyms. It must not invent evidence, classify a missing
report as present, or decide eligibility, medical necessity, payable amount,
approval or denial. The model only proposes evidence candidates; staff verify
relevance and completeness separately. Google's HAI-DEF prohibited-use policy
restricts automated decisions in insurance.

## Run without a GPU

From the repository root, Python 3.10+:

    python -m unittest experiments.medgemma.test_experiment -v
    python -m experiments.medgemma.benchmark

No external model dependencies or credentials are needed. The 15 hand-written
synthetic pages use categories drawn from the existing historical practice
checklists (Assam oncology, Kerala cataract/cardiology, national dialysis).
They include missing, negated, out-of-scope, blank and instruction-injection
examples. They are NOT official scheme requirements or patient records.

At the original base commit 4206fb6 on this fixture set: baseline 6 true
positives, 0 false positives, 4 false negatives; precision 100%, recall 60%;
0 failed pages. This tiny deliberately challenging set is not a production metric.

## Run the GPU experiment

1. Open `PRAI_MedGemma_Colab.ipynb` in Google Colab (GitHub import or download).
2. Select a GPU runtime; the free T4 is a candidate, not guaranteed. No paid
   resources are provisioned by the notebook.
3. Read and accept Google's terms on the gated [E4B checkpoint](https://huggingface.co/google/medgemma-2-E4B-it).
   Store a read-only Hugging Face token in Colab Secrets as HF_TOKEN, and allow
   this notebook to access it. Do not paste it into cells or commit it.
4. Run setup and baseline. Then opt in to model loading by setting RUN_MODEL=True.
5. Review per-page metrics, including failed pages. Save the metrics JSON
   outside the repo if desired. Inspect package/model revisions before
   repeating an experiment.

GPU inference uses Transformers and a single GPU, automatically selecting BF16
on supported 24 GB-class hardware or experimental 4-bit NF4 quantization on
smaller GPUs, with FP16 compute where BF16 is unavailable. This is not the
official pre-converted LiteRT-LM checkpoint. The exact T4 fit and package/runtime
compatibility have **not** been verified; OOM or incompatible kernels are
possible. If GPU loading fails, retain the baseline results, restart the runtime,
and try another available GPU, or separately evaluate the official mixed 4/8-bit
LiteRT-LM build on adequate local hardware. No automatic paid fallback.

## Output validation and scoring

The adapter keeps the existing locate method contract. It returns only allowed
kinds and nonempty exact quotes. Malformed JSON, invented quotes, duplicates and
extra fields fail the whole page. No LLM confidence is generated, and no
classifier similarity is assigned to LLM candidates. Matching an exact quote
does not establish that it supports the category; the benchmark uses independent
labels to test this. Invalid responses are counted as failed pages and misses
for positive labels, not successful empty results. Report error count along with
precision and recall. Do not use this tiny fixture set to select a live model.

This first iteration evaluates *text* already extracted from pages, matching
v0.5's provider interface. Scanned/image-only PDF pages remain manual-review
items in v0.5; OCR/image inference is a separate future experiment. Raw patient
documents, actual case data and credentials are explicitly out of scope.
Do not expose Colab as a production service.

## Review / next steps (for maintainers and other agents)

- Validate inference on an actual free Colab GPU and record versions, model
  revision, VRAM and latency. Compare baseline and model on the same labels.
- Expand independently labeled synthetic cases, including multilingual text,
  noisy OCR, and contradictory documentation. Separate prompt-tuning and
  held-out fixtures.
- Require zero observed fabricated quotes, report failed-page rate, and
  examine false evidence before considering any integration.
- Only after a separate licensing, privacy and technical review, propose a
  new PR for a private, opt-in provider behind the existing factory. Keep the
  baseline default; do not add LLM output to persisted operational reports
  without an explicit reviewed contract. For now no live workflow is affected.

## Verified documentation (24 Dec 2026)

- https://developers.google.com/health-ai-developer-foundations/medgemma/get-started
- https://huggingface.co/google/medgemma-2-E4B-it
- https://huggingface.co/docs/transformers/en/quantization/bitsandbytes
- https://huggingface.co/litert-community/medgemma-2-e4b-it-litert-lm
- https://developers.google.com/health-ai-developer-foundations/terms
- https://developers.google.com/health-ai-developer-foundations/prohibited-use-policy
- https://research.google.com/colaboratory/faq.html
