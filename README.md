# PRAI Insurance Claim · base workspace

This is the hospital documentation project, continued from Git commit 4770a39. Use only fictional records. No insurer submission, payment or eligibility decision takes place.

## Open the base app

On a Mac with Python 3.12 installed, open Terminal in this folder and run `sh start-claims.command`. The first run downloads dependencies and initializes a local PostgreSQL cluster. Run as a normal user. Alternatively, install requirements-foundation.txt and pgserver==0.1.4 in a Python 3.12 environment and run `python practice.py`.

1. Once the server is ready open http://127.0.0.1:8001 and enter the organization ID and access token printed in Terminal. The token is valid for eight hours. Restart to issue another.
2. Enter CASE-001, leave AB-PMJAY, Assam, MO018F and Final selected, choose a fictional service date and create the case.
3. Upload sample-packet.txt. Compare suggested lines against the checklist. Upload another complete packet to create version 2. Switch versions to inspect earlier evidence or download the original.
4. Stop with Ctrl+C. Cases remain in data/claim-practice. Keep this directory private and out of source control.

The new workspace uses the existing FastAPI and PostgreSQL foundation. The older Next.js demo below remains independent. The local launcher opens a billing account. See foundation/README.md for separate operator-managed workspaces and reviewer provisioning.

## Boundaries

Checks run synchronously on UTF-8 TXT and text PDFs, up to 5 MiB, 20 pages and 25,000 characters per page. Scanned pages without text need manual review. The older demo’s OCR, sign-off and reports are not connected to this workspace. No background worker or AI integration. Checklists are historical practice material. A match is a suggestion and missing text does not establish that evidence is absent.

## Verification

Run `python test_foundation.py` with httpx and pgserver installed. Tests use a disposable PostgreSQL cluster and cover case isolation, roles, duplicate references, evidence, versioned uploads, invalid PDF rejection and download permissions. Local practice only. No production hosting, malware scanning or real patient-data controls.

---

# PRAI development

[Product brief](docs/PRAI-Product-Brief.md) · [v0.5 foundation API and setup](foundation/README.md)

The v0.4 dashboard below is the fictional-data demo. From a fresh source checkout, run `npm ci` and `npm run build` to produce the static frontend before starting it.

# PRAI 0.4 • Document intelligence and PM-JAY rehearsal

Use fictional data only. Extract to a fresh folder. Do not copy the original version's data directory. This build is a local training environment. The clinical records, package prices, identifiers and barcode labels in the practice files are artificial. It does not validate real barcode contents, clinical adequacy or entitlement.

## Hospital-neutral walkthrough

Open the Practice workspace as Admin with demo7. Choose Open example to resolve a missing procedure note and a date discrepancy. For a package-specific example, choose Scheme checklists → AB-PMJAY → a region → claim stage. Select a rehearsal and use its fictional practice packet. Human reviewers verify the source document, correct any flagged items and sign off within the demo. There is no live submission or automatic claim approval.

Assam AB-PMJAY includes MO018F and MO019A only. Switch stages and start a rehearsal. Upload the missing practice file from the packet. These examples assume transfusion and use illustrative amounts. AA-MMJAY and Atal Amrit Abhiyan (AAA) are directory references for manual verification only. Listing does not establish current scheme use. Do not apply AB-PMJAY rules to them. Reconfirm the live package, documents and hospital eligibility before considering any deployment.

- https://atalamritabhiyan.assam.gov.in/information-services/pmjay-package-master
- https://atalamritabhiyan.assam.gov.in/information-services/detail/pmjaymmjay-hospitals
- https://atalamritabhiyan.assam.gov.in/information-services/detail/aaa-hospitals

## Regional examples

Scheme checklists includes a partial national reference using the UP-hosted index, UP (12 mapped procedures each), Bihar Tier 2 (14 procedures including the cataract correction), Assam (2) and historical Kerala (6). A searchable index entry alone cannot run checks. The sources are snapshots with incomplete coverage. Bihar Tier 3 was unavailable. Use the in-app links to inspect originals. Run python test_regions.py with httpx for regional tests.

- https://www.sachis.in/assets/HBP-2022.pdf
- https://sachis.in/stg
- https://biswass.bihar.gov.in/pages/Downloads.aspx

## Kerala walkthrough

1. For the PaddleOCR version use Python 3.12 and run `bash start-paddle.command` from this folder on macOS or Linux. This installs a dedicated Python environment, downloads two pinned official PaddleOCR inference archives via setup_models.py and checks their hashes against the releases tested here. First start requires internet, significant free space and a compatible PaddlePaddle wheel. The model archives and Python environment are not in the ZIP. Local inference does not need an API key. If your platform cannot install Paddle, use the Tesseract instructions below. Both routes use the same sandbox files. Only run one server at a time.
2. Open http://127.0.0.1:8000 and use Practice / Admin / demo7. Choose Scheme checklists → Kerala → Claim submission → Start SE020A rehearsal. A new practice claim opens. Each new rehearsal uses one case slot.
3. Compare the two supplied pages with the three requirements. An unmatched lens barcode means PRAI has not located matching evidence. It is not a diagnosis of missing hospital documentation. Download the practice packet and unzip it. Upload only the missing Lens barcode.pdf or its PNG alternative to demonstrate OCR. The others are already loaded. The PNG contains a mock label reference. It is not a scannable implant barcode.
4. For scans select the new page, inspect Document intelligence, check the source fields and recognition scores, enter a reason, then verify fields. This confirms the transcription only. The first OCR pass can take time. Auto mode uses Paddle when both models are installed and tries Tesseract if Paddle fails. The page shows the actual engine used. Set PRAI_OCR=paddle for strict mode or PRAI_OCR=tesseract for a lightweight launch with the standard server command.
5. As Reviewer or Admin, inspect the suggested source for each checklist item, select its page, write a review note and confirm each check. Document edits reset evidence confirmations. Sign off the synthetic exercise and export the readiness PDF. The reference and version are in the case report. Reopen an item to invalidate readiness.
6. Try the same package under Pre-authorisation to see the different checklist. The other walkthroughs follow the same pattern. Each packet leaves out the last evidence category. These fixtures test the workflow, not genuine clinical content. Downloadable sample packets use fixed illustrative dates. Use the guided rehearsals for consistent metadata.

## Evidence boundaries

The Kerala source is SHA Kerala circular 64(1)/2020/HNQA/SHA dated 18 August 2020, sections 4–9.
https://sha.kerala.gov.in/wp-content/uploads/2020/08/Circular_STG_Hospitals_18082020.pdf

MC011A PTCA, MC020A thrombolysis, SV004A bypass, SV032A IABP, SE020A phaco and SE020B SICS each have separate pre-authorisation and final documentation lists. policy.py implements the historical document categories and displays finer checks for manual review, including the enzyme alternatives, routine lab components, flow documentation and device identifiers. The app checks candidate evidence, case IDs, procedure codes and conflicting dates. It cannot authenticate a document, identify all missing investigations, validate indications or determine approval. A reviewer may select another page if the classifier is wrong. Never treat a heading, demonstration attestation or summary score as proof of compliance. Current TMS questions, provider exceptions, pricing and state overrides have not been independently verified. Do not apply the snapshot to current claims or other states. See the NHA STG manual on state variation at https://nha.gov.in/img/pmjay-files/STG-Manual-Booklet-final.pdf.

Document intelligence uses a local character-trigram TF-IDF nearest-neighbour classifier over hand-written English headings. It suggests matching pages and reports text similarity. The label parser extracts IDs, dates, amounts and implant markers and withholds conflicting values. Field links and recognition scores allow review of errors. The visual recognition network is PaddleOCR v5 mobile detection plus English recognition. No cloud LLM, general clinical comprehension or trained denial predictor is included. The system has not been evaluated on real hospital formats. For compatibility the original DEMO-A and DEMO-B sandbox, scoring dataset and walkthrough remain separate from the historical policy definitions. New rehearsals count toward practice totals. Never use practice results as a performance benchmark.

## New tests

Use python test_policy.py in the activated environment with httpx installed. It checks six procedures at both stages, scanned evidence, staff roles, export and invalidation. Use PRAI_OCR=paddle to require Paddle without fallback. browser_policy.py uses the same disposable server setup as browser_test.py below. Docker uses the lightweight Tesseract configuration. macOS and Docker were not tested here.

# PRAI • Healthcare Intelligence | Azeel Technologies

Local working prototype for a seven-day simulation. Only use fictional documents. There is no real hospital workspace, official scheme validation, patient consent workflow, claim submission or email delivery. This demo does not determine whether a payer will approve a claim. Do not expose it to the Internet or store real patient data. The role selector and shared password are for a trusted local operator demonstrating different roles.

## Run on a Mac

Install Python 3.12 and Tesseract with English language files. If using Homebrew, run `brew install python@3.12 tesseract`. Open Terminal in the extracted project folder. Use `python3.12 -m venv .venv` then `bash start.command`. First start downloads Python dependencies. Wait for the startup message, open http://127.0.0.1:8000 and select Practice, Admin, password demo7. Stop with Ctrl+C. You can change the shared password with the PRAI_PASSWORD environment variable. The dashboard is prebuilt. Node is only needed to edit the interface.

On Linux or Windows, install Python 3.12 and the tesseract command with English data on PATH. In the project root create and activate a virtual environment, run `python -m pip install -r requirements.txt` and `python -m uvicorn server:app --port 8000`. Check OCR with `tesseract --list-langs`. Without it, typed PDFs still work. A broken scan produces a failed job.

Optional container route: Docker Compose v2, `docker compose up --build`. This defines PostgreSQL, FastAPI and a separate worker with a shared document volume. It uses the shipped out/ frontend. This container route is supplied for evaluation and was not run in the build environment. The tested route uses SQLite and an in-process worker. Do not run more than one worker for this prototype.

## Ten-minute walkthrough

1. Use the Practice Admin session, which can play both billing and reviewer roles. Sign out to switch roles. Evaluation is an isolated blank sandbox. Start it under Pilot if needed. Practice's first seed starts the trial automatically. Use Pilot → Reset and load 30 cases only if it is safe to erase the current sandbox.
2. Download Sample files and unzip them. Open the example RB-1042. Inspect both linked pages in the discharge-date finding. The summary reads 12 November and the lab report reads 13 November. A procedure note is missing. Signature presence needs staff confirmation.
3. Start Assisted timing. Under Upload action choose Replace 2 · Lab report. Choose Lab report.pdf from the sample packet. Wait for processing. Then leave Add documents selected and upload Procedure note.pdf. Confirm the signature after looking at the summary. Pause the timer. Verify the clean status and sign off. Export the saved report. A reviewer is required when using a Billing account.
4. For an OCR example, replace the lab report with Corrected scan.png. Check extracted values against the image, provide a reason, verify fields and confirm signature again. Observe invalidation of the earlier sign-off.
5. Open RB-1044 in Queries. Edit its query and save before preparing a response. Review and save the draft. No submission occurs. Open an OCR failure ticket, then sign out and use Support for the same hospital. Assign the ticket to Pratyush, add a response and resolve. Only the in-app inbox changes.
6. See Reports. Totals only appear for measured cases. sample-report.pdf is generated from the included test using 20 deliberately simple held-out synthetic examples. It is a software check, never evidence of hospital performance.

## Seven-day operator guide

- Day 1. Select Admin → Pilot. Save billing contact alias, reviewer alias, target and case limit. Confirm the two fictional checklists. Set success criteria before seeing results. Agree what counts as a documentation error. No clinical content or real identifiers.
- Day 2. Use the ten Practice cases. Measure active work with the Manual and Assisted timers, pausing for interruptions. Use comparable sets and independent reviewers. These timers record self-reported active time. Practice cases already show findings so collect a manual baseline independently before opening the review.
- Day 3. Verify findings, compare them with independent reference issue IDs and record missed issues. An independently verified clean case uses a blank label list. The demo treats the signature review request as a reference check, not a rejected claim.
- Day 4. Adjust final document requirements using Pilot. Freeze once ready. This freezes the checklist until a destructive sandbox reset. The software does not freeze deployment code, so do not change the application during measurement.
- Day 5. Filter Claims → Held-out. Run checks for each unseen packet and lock predictions before correcting anything. Preserve your independent assessment separately. For a Shadow exercise create a synthetic case and record the independent review before upload. Shadow mode does not enforce blinding.
- Day 6. Reviewer or Admin can reveal seeded reference IDs or enter independently verified IDs separated by commas. Use rule identifiers from engine.py. For example missing-Lab report, mismatch-Discharge, signature. Locking and scoring are one-time actions for a case. Verify disagreements. Inspect the report for excluded labels, unresolved outcomes and sample sizes.
- Day 7. Export each cohort separately to PDF and CSV. Record decision and feedback. At expiry, processing is blocked. Export results before deleting cases or clearing a sandbox. Reset and clear affect only the selected hospital. Removal is local application deletion, not certified secure erasure of database pages or backups.

## Developer notes and limitations

- Next.js static export, TypeScript, Tailwind CSS. Rebuild with Node 24, npm ci and npm run build, then restart the API. No remote inference. Python uses PyMuPDF direct text, local Tesseract for image-only pages and labelled English fields plus explicit Python rules. Only a small set of English heading and field conventions is supported. OCR needs manual review. No automatic diagnosis, handwritten recognition, signature authentication, generative AI, official PM-JAY package recommendations, pixel highlights or reliable support for arbitrary hospital layouts. Source links point to pages. A check passing cannot establish completeness outside the configured rules.
- The API runs at /api and FastAPI documentation is at /docs. For API tests call login with X-PRAI set to 1 and keep session cookies. All POST requests require this header. Case IDs are opaque and scoped to the session tenant. No untrusted deployments. The demonstration password lets the operator select any demo role. No external support messages are generated.
- SQLite uses data/pilot.sqlite with private files under data/<hospital>/<case>. SQLAlchemy creates the two prototype tables on first start. Each tenant's versioned documents, extracted fields, runs, reference labels, queue and audit events live in one JSON aggregate guarded by a database lock. This is a small-scale prototype with no Alembic migration history. A slow OCR task may briefly delay access. Keep original fixtures and use a disposable dataset. There is no retention scheduler. Queue retries once. After failure supply a working file or retry. Supported inputs are PDF up to 15 pages, PNG and JPEG up to 10 MB each. CSV supports a strict six-column template without quoted commas. Payment history is manually logged. No automatic deadline notifications. Only selected conflicts can be dismissed with a reason. Versioned rule edits are limited to required final documents. Skip approval when evidence is uncertain.
- Before any hospital data, independently verify current checklist sources and governance, implement named accounts with MFA and stronger isolation, hardened file processing, TLS, managed encrypted storage, full audit history, retention enforcement, backup/restore and incident procedures. Hospital IT, privacy and legal review must precede any real-data evaluation. The present package has no real-data enable switch.
- Testing: install httpx and playwright in the environment. Run python test_api.py to regenerate sample-report.pdf and samples.zip against a disposable database. Run python -m playwright install chromium. For browser_test.py use a fresh disposable instance on port 8112 or set URL. The browser test changes the example and opens a ticket. CHROMIUM can point to a local browser binary. Never run tests against a workspace you wish to preserve.
