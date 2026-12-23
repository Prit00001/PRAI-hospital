"""Operator CLI for local, synthetic staging. Print the new bearer token once."""
import argparse
import hashlib
import os
import secrets
from uuid import uuid4

from sqlalchemy import create_engine, text


def issue(connection, email, org_id, role):
    staff_id = connection.execute(text("""
        INSERT INTO staff(id,email) VALUES (:id,:email)
        ON CONFLICT(email) DO UPDATE SET email=EXCLUDED.email RETURNING id
    """), {"id": uuid4(), "email": email.strip().lower()}).scalar_one()
    connection.execute(text("""
        INSERT INTO memberships(org_id,staff_id,role) VALUES (:org,:staff,:role)
        ON CONFLICT (org_id,staff_id) DO UPDATE SET role=EXCLUDED.role
    """), {"org": org_id, "staff": staff_id, "role": role})
    token = secrets.token_urlsafe(36)
    connection.execute(text("""
        INSERT INTO access_tokens(digest,staff_id,expires_at)
        VALUES (:digest,:staff,CURRENT_TIMESTAMP + INTERVAL '8 hours')
    """), {"digest": hashlib.sha256(token.encode()).hexdigest(), "staff": staff_id})
    return token


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--new-organization")
    scope.add_argument("--organization")
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", required=True, choices=["billing", "admin", "reviewer"])
    args = parser.parse_args()
    with create_engine(os.environ["PRAI_MIGRATION_URL"]).begin() as db:
        org = args.organization or uuid4()
        if args.new_organization:
            db.execute(text("INSERT INTO organizations VALUES (:id,:name)"), {"id": org,"name": args.new_organization})
        token = issue(db, args.email, org, args.role)
    print(f"Organization {org}\nBearer token {token}")
