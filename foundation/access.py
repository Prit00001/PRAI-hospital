import hashlib
import os
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import create_engine, text

engine = create_engine(os.environ["PRAI_DATABASE_URL"], pool_pre_ping=True)
bearer = HTTPBearer()


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def hospital_session(org_id: UUID, auth: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]):
    with engine.begin() as connection:
        # The login provisioned for the app must be a non-owner without BYPASSRLS.
        principal = connection.execute(text("""
            SELECT t.staff_id, m.role FROM access_tokens t
            JOIN memberships m ON m.staff_id = t.staff_id
            WHERE t.digest = :digest AND t.expires_at > CURRENT_TIMESTAMP AND m.org_id = :org
        """), {"digest": token_digest(auth.credentials), "org": org_id}).mappings().first()
        if principal is None:
            raise HTTPException(403, "Workspace access denied")
        connection.execute(text("SELECT set_config('prai.organization', :org, true)"), {"org": str(org_id)})
        yield connection, principal
