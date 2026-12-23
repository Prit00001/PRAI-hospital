from alembic import op

revision = "002_packets"
down_revision = "001_foundation"


def upgrade():
    op.execute("""
        ALTER TABLE cases ADD UNIQUE(org_id,id);
        CREATE TABLE packets (
            org_id uuid NOT NULL, case_id uuid NOT NULL, version integer NOT NULL,
            staff_id uuid NOT NULL, filename text NOT NULL, content bytea NOT NULL,
            report jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (case_id,version),
            FOREIGN KEY(org_id,case_id) REFERENCES cases(org_id,id),
            FOREIGN KEY(org_id,staff_id) REFERENCES memberships(org_id,staff_id));
        ALTER TABLE packets ENABLE ROW LEVEL SECURITY;
        ALTER TABLE packets FORCE ROW LEVEL SECURITY;
        CREATE POLICY packet_scope ON packets TO prai_client
            USING (org_id=nullif(current_setting('prai.organization',true),'')::uuid);
        GRANT SELECT,INSERT ON packets TO prai_client;
    """)


def downgrade():
    op.execute("DROP TABLE packets; ALTER TABLE cases DROP CONSTRAINT cases_org_id_id_key")
