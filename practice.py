"""Local synthetic workspace. Run from the repository root as a normal user."""
import os, secrets, subprocess, socket
from pathlib import Path
from uuid import UUID
import pgserver
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from foundation.provision import issue
import uvicorn

os.umask(0o077)
root = Path("data/claim-practice").resolve()
root.mkdir(parents=True,exist_ok=True)
password = root/"password"
cluster = root/"postgres"
bin_dir = Path(pgserver.__file__).parent/"pginstall"/"bin"
if not password.exists():
    password.write_text(secrets.token_hex(24))
secret = password.read_text().strip()
if not (cluster/"PG_VERSION").exists():
    subprocess.run([bin_dir/"initdb","-D",cluster,"-U","operator","-A","scram-sha-256","--pwfile",password],check=True)
with socket.socket() as sock:
    sock.bind(("127.0.0.1",0))
    port=sock.getsockname()[1]
ctl=[bin_dir/"pg_ctl","-D",cluster,"-w"]
subprocess.run(ctl+["-l",root/"postgres.log","-o",f"-h 127.0.0.1 -p {port} -k ''","start"],check=True)
try:
    url=f"postgresql+psycopg://operator:{secret}@127.0.0.1:{port}/postgres"
    os.environ["PRAI_MIGRATION_URL"]=url
    command.upgrade(Config("foundation/alembic.ini"),"head")
    org=UUID("fd3cbcba-a19a-4cc1-9f91-410be78b0d72")
    key=secrets.token_hex(24)
    with create_engine(url).begin() as db:
        if not db.execute(text("SELECT 1 FROM pg_roles WHERE rolname='practice_app'")).first():
            db.exec_driver_sql("CREATE ROLE practice_app LOGIN IN ROLE prai_client")
        db.exec_driver_sql(f"ALTER ROLE practice_app PASSWORD '{key}'")
        db.execute(text("INSERT INTO organizations VALUES (:id,'Practice') ON CONFLICT DO NOTHING"),{"id":org})
        token=issue(db,"billing@example.invalid",org,"billing")
    del os.environ["PRAI_MIGRATION_URL"]
    os.environ["PRAI_DATABASE_URL"]=f"postgresql+psycopg://practice_app:{key}@127.0.0.1:{port}/postgres"
    print(f"\nhttp://127.0.0.1:8001\nOrganization ID: {org}\nAccess token: {token}\n",flush=True)
    uvicorn.run("foundation.api:app",host="127.0.0.1",port=8001)
finally:
    subprocess.run(ctl+["-m","fast","stop"],check=True)
