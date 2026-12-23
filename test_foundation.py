"""Run against a fresh temporary PostgreSQL instance. Requires pgserver and httpx."""
import os
import tempfile
from pathlib import Path
from uuid import uuid4

import pgserver
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from foundation.provision import issue

with tempfile.TemporaryDirectory() as tmp:
    import atexit, socket, subprocess
    binaries = Path(pgserver.__file__).parent / "pginstall" / "bin"
    cluster = Path(tmp) / "db"
    subprocess.run([binaries / "initdb", "-D", cluster, "-U", "prai_test", "-A", "trust"], check=True, stdout=subprocess.DEVNULL)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    settings = cluster / "postgresql.auto.conf"
    settings.write_text(f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={port}\n")
    from contextlib import ExitStack
    lifecycle = ExitStack()
    atexit.register(lifecycle.close)
    subprocess.run([binaries / "pg_ctl", "-D", cluster, "-l", Path(tmp)/"pg.log", "-w", "start"], check=True)
    lifecycle.callback(subprocess.run, [binaries / "pg_ctl", "-D", cluster, "-m", "fast", "stop"])
    url = make_url(f"postgresql+psycopg://prai_test@127.0.0.1:{port}/postgres")
    os.environ["PRAI_MIGRATION_URL"] = url.render_as_string(hide_password=False)
    command.upgrade(Config('foundation/alembic.ini'), 'head')
    admin = create_engine(url)
    orgs = [uuid4(), uuid4()]
    with admin.begin() as conn:
        conn.exec_driver_sql("CREATE ROLE foundation_test LOGIN IN ROLE prai_client")
        for org in orgs:
            conn.execute(text("INSERT INTO organizations VALUES (:id,'Practice')"), {"id": org})
        token = issue(conn, 'billing@example.invalid', orgs[0], 'billing')
        other = issue(conn, 'other@example.invalid', orgs[1], 'billing')
        reviewer = issue(conn, 'reviewer@example.invalid', orgs[0], 'reviewer')
    os.environ["PRAI_DATABASE_URL"] = url.set(username='foundation_test').render_as_string(hide_password=False)
    from foundation.api import app
    from foundation.access import engine
    def auth(t): return {"Authorization": "Bearer "+t}
    with TestClient(app) as client:
        base, separate = [f'/v1/organizations/{o}/cases' for o in orgs]
        body = dict(reference='CASE-1', scheme='AB-PMJAY',region='AS',package='MO018F',
                    stage='Final',service_date='2026-12-24')
        created = client.post(base, json=body, headers=auth(token))
        assert created.status_code == 201, created.text
        cid = created.json()['id']
        assert client.post(base, json=body, headers=auth(token)).status_code == 409
        assert client.post(base, json=body, headers=auth(reviewer)).status_code == 403
        assert client.get(base+'/'+cid, headers=auth(other)).status_code == 403
        assert client.get(separate+'/'+cid, headers=auth(other)).status_code == 404
        assert client.get(base+'/'+cid, headers=auth(reviewer)).is_success
        assert client.get(base+'/'+cid).status_code in (401,403)
        assert client.post(separate, json=body, headers=auth(other)).is_success
        result=client.post(base+'/'+cid+'/practice-evidence',json={'text':'Chemotherapy chart'},headers=auth(token)).json()
        assert result['candidates'][0]['quote']=='Chemotherapy chart',result
        path=base+'/'+cid+'/packets'
        files={'file':('sample.txt',Path('sample-packet.txt').read_bytes())}
        assert client.get('/').is_success
        assert client.get(base,headers=auth(token)).json()['role']=='billing'
        assert client.post(path,files=files,headers=auth(reviewer)).status_code==403
        assert client.post(path,files={'file':('bad.pdf',b'bad')},headers=auth(token)).status_code==422
        assert client.post(path,files=files,headers=auth(token)).json()['version']==1
        import pymupdf
        with pymupdf.open() as pdf:
            pdf.new_page().insert_text((50,50),'Chemotherapy chart')
            binary=pdf.tobytes()
        assert client.post(path,files={'file':('practice.pdf',binary)},headers=auth(token)).json()['version']==2
        reports=client.get(path,headers=auth(reviewer)).json()
        assert len(reports)==2 and reports[0]['report']['matches'][0]['page']==1
        assert client.get(path+'/2',headers=auth(reviewer)).content==binary
        assert client.get(separate+'/'+cid+'/packets/2',headers=auth(other)).status_code==404
        unsupported=client.post(base,json=dict(body,reference='CASE-2',scheme='AAA'),headers=auth(token)).json()
        assert client.post(base+'/'+unsupported['id']+'/practice-evidence',json={'text':'Chemotherapy chart'},headers=auth(token)).json()['status']=='manual_review'
    with engine.begin() as conn:
        assert conn.execute(text('SELECT COUNT(*) FROM cases')).scalar()==0
        conn.execute(text("SELECT set_config('prai.organization',:id,true)"), {'id':str(orgs[1])})
        assert conn.execute(text('SELECT COUNT(*) FROM cases')).scalar()==1
    engine.dispose()
    admin.dispose()
    lifecycle.close()
print('PostgreSQL migration, isolated cases, roles, duplicate handling, row policies and evidence checks passed.')
