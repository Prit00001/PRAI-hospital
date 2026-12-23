from datetime import date
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

import regions
from foundation.access import hospital_session
from foundation.evidence import BaselineProvider, EvidenceProvider

app = FastAPI(title="PRAI Foundation", version="0.5.0")
Session = Annotated[tuple, Depends(hospital_session, scope="function")]


class NewCase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reference: str = Field(pattern=r"^[A-Z0-9-]{3,40}$")
    scheme: Literal["AB-PMJAY", "AA-MMJAY", "AAA"]
    region: Literal["IN", "AS", "UP", "BR", "KL"]
    package: str = Field(pattern=r"^[A-Z0-9-]{1,30}$")
    stage: Literal["Pre-auth", "Final"]
    service_date: date


class PracticePage(BaseModel):
    text: str = Field(min_length=1, max_length=25000)


def get_case(connection, org_id, case_id):
    row = connection.execute(text("SELECT * FROM cases WHERE org_id=:org AND id=:id"),
                             {"org": org_id, "id": case_id}).mappings().first()
    if row is None:
        raise HTTPException(404, "Case unavailable")
    return dict(row)


@app.post("/v1/organizations/{org_id}/cases", status_code=201)
def create_case(org_id: UUID, case: NewCase, session: Session):
    connection, principal = session
    if principal["role"] not in {"admin", "billing"}:
        raise HTTPException(403, "Billing membership required")
    case_id = uuid4()
    inserted = connection.execute(text("""
        INSERT INTO cases(id,org_id,created_by,reference,scheme,region,package,stage,service_date)
        VALUES (:id,:org,:staff,:reference,:scheme,:region,:package,:stage,:service_date)
        ON CONFLICT(org_id,reference) DO NOTHING RETURNING id
    """), dict(case.model_dump(), id=case_id, org=org_id, staff=principal["staff_id"])).scalar_one_or_none()
    if inserted is None:
        raise HTTPException(409, "Reference already exists")
    return get_case(connection, org_id, case_id)


@app.get("/v1/organizations/{org_id}/cases/{case_id}")
def read_case(org_id: UUID, case_id: UUID, session: Session):
    return get_case(session[0], org_id, case_id)


def provider() -> EvidenceProvider:
    return BaselineProvider()


@app.post("/v1/organizations/{org_id}/cases/{case_id}/practice-evidence")
def practice_evidence(org_id: UUID, case_id: UUID, page: PracticePage, session: Session,
                      evidence: Annotated[EvidenceProvider, Depends(provider)]):
    case = get_case(session[0], org_id, case_id)
    if case["scheme"] != "AB-PMJAY" or not regions.supported(case):
        return {"status": "manual_review", "candidates": []}
    allowed = set(regions.pack(case)[case["stage"]])
    return {"status": "requires_reviewer", "source": regions.info(case),
            "coverage": "Historical training snapshot; confirm effective date manually",
            "candidates": evidence.locate(page.text, allowed)}


from pathlib import Path
import json
import pymupdf
from fastapi import UploadFile
from fastapi.responses import FileResponse, Response


@app.get("/", include_in_schema=False)
def workspace():
    return FileResponse(Path(__file__).with_name("workspace.html"))


@app.get("/v1/organizations/{org_id}/cases")
def list_cases(org_id: UUID, session: Session):
    db, user = session
    rows = db.execute(text("""
        SELECT c.*, (SELECT max(version) FROM packets WHERE case_id=c.id) latest
        FROM cases c WHERE org_id=:org ORDER BY service_date DESC, reference
    """), {"org": org_id}).mappings()
    return {"role": user["role"], "cases": [dict(row) for row in rows]}


def extract(raw, filename):
    try:
        if filename.lower().endswith(".txt"):
            pages = [raw.decode("utf-8-sig")]
        elif filename.lower().endswith(".pdf") and raw.startswith(b"%PDF-"):
            with pymupdf.open(stream=raw, filetype="pdf") as pdf:
                if pdf.needs_pass or not 1 <= len(pdf) <= 20:
                    raise ValueError()
                pages = [page.get_text() for page in pdf]
        else:
            raise ValueError()
        if not raw or any(len(p)>25000 or "\x00" in p for p in pages):
            raise ValueError()
        return pages
    except Exception:
        raise HTTPException(422, "Use UTF-8 text or an unlocked PDF up to 20 pages, 25,000 characters per page.")


@app.post("/v1/organizations/{org_id}/cases/{case_id}/packets", status_code=201)
def upload(org_id: UUID, case_id: UUID, file: UploadFile, session: Session,
           evidence: Annotated[EvidenceProvider, Depends(provider)]):
    db, user = session
    if user["role"] not in ("billing", "admin"):
        raise HTTPException(403, "Billing membership required")
    case = get_case(db, org_id, case_id)
    raw = file.file.read(5242881)
    if len(raw) > 5242880:
        raise HTTPException(413, "Maximum packet size is 5 MiB")
    name = (file.filename or "")[-120:]
    pages = extract(raw, name)
    supported = case["scheme"] == "AB-PMJAY" and regions.supported(case)
    required = list(regions.pack(case)[case["stage"]]) if supported else []
    matches = [dict(hit, page=i) for i,page in enumerate(pages,1)
               for hit in (evidence.locate(page,set(required)) if supported else [])]
    report = dict(required=required, matches=matches,
                  unreadable=[i for i,p in enumerate(pages,1) if not p.strip()],
                  source=regions.info(case)["version"] if supported else None)
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key":str(case_id)})
    version = db.execute(text("""
        INSERT INTO packets(org_id,case_id,version,staff_id,filename,content,report)
        SELECT :org,:cid,coalesce(max(version),0)+1,:staff,:name,:raw,CAST(:report AS jsonb)
        FROM packets WHERE case_id=:cid RETURNING version
    """), dict(org=org_id,cid=case_id,staff=user["staff_id"],name=name,
               raw=raw,report=json.dumps(report))).scalar_one()
    return {"version":version}


@app.get("/v1/organizations/{org_id}/cases/{case_id}/packets")
def versions(org_id: UUID, case_id: UUID, session: Session):
    db = session[0]
    get_case(db, org_id, case_id)
    return [dict(row) for row in db.execute(text("""
        SELECT version,filename,report,created_at FROM packets
        WHERE org_id=:org AND case_id=:cid ORDER BY version DESC
    """), dict(org=org_id,cid=case_id)).mappings()]


@app.get("/v1/organizations/{org_id}/cases/{case_id}/packets/{version}")
def original(org_id: UUID, case_id: UUID, version: int, session: Session):
    row = session[0].execute(text("""
        SELECT content FROM packets WHERE org_id=:org AND case_id=:cid AND version=:v
    """), dict(org=org_id,cid=case_id,v=version)).first()
    if not row:
        raise HTTPException(404,"Packet unavailable")
    return Response(bytes(row[0]),media_type="application/octet-stream",
                    headers={"Cache-Control":"no-store","Content-Disposition":"attachment"})
