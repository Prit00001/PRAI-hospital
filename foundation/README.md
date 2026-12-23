Base workspace update: run python practice.py from the root as described in README.md. Versioned packet upload and synchronous evidence checks are now available at the API root. The notes below describe the earlier phase.

# PRAI v0.5 foundation | Phase 1

The FastAPI service in foundation/api.py is a standalone synthetic staging API. The v0.4 dashboard still uses its existing demo backend. The attached design targets Cognito, S3 and SQS in later deployment work.

## Run the integration test
Use Python 3.12 on Linux. From the repository root run:

    python -m pip install -r requirements-foundation.txt httpx pgserver==0.1.4
    python test_foundation.py

The test creates a short-lived PostgreSQL cluster on loopback, applies the Alembic migration, and runs two organizations through the real FastAPI endpoints using a non-owner database login. It checks cross-hospital denial, reviewer write denial, signed-in case access, row policies, duplicate references and exact evidence quotes.

## Start a development instance
1. Create an empty PostgreSQL database dedicated to PRAI in a local development cluster. Set PRAI_MIGRATION_URL to its SQLAlchemy postgresql+psycopg URL with a migration account that can create roles.
2. Run alembic -c foundation/alembic.ini upgrade head from the repository root.
3. As database administrator create a LOGIN role with membership in prai_client and a securely provisioned password. This login must be a non-owner without superuser or BYPASSRLS privileges. Set PRAI_DATABASE_URL to this restricted account's connection URL. Keep migration credentials out of the application process.
4. As the migration operator run python -m foundation.provision --new-organization Practice --email billing@example.invalid --role billing. It returns the organization ID and an eight-hour bearer token. To grant a colleague access, use --organization with the existing UUID. Tokens are local development credentials. Removing a membership immediately revokes that workspace access.
5. Start python -m uvicorn foundation.api:app --host 127.0.0.1 --port 8001 and open http://127.0.0.1:8001/docs. Use Authorize with the issued token. POST a case, GET it by ID and try practice-evidence with a short fictional page. Service date is recorded; effective-date validation requires manual review in this phase.

Example case body:

    {"reference":"CASE-1","scheme":"AB-PMJAY","region":"AS","package":"MO018F","stage":"Final","service_date":"2026-12-24"}

Example page body:

    {"text":"Chemotherapy chart"}

## Phase history
Phase 0 covers the product brief and the v0.4 source baseline. Phase 1 introduces organization membership, scoped case data, a versioned migration and the replaceable evidence provider. The next slice connects the dashboard to v1 and implements versioned uploads and background jobs. Live authentication, cloud provisioning and LLM inference are pending.
