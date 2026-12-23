from alembic import op

revision = "001_foundation"
down_revision = None


def upgrade():
    op.execute("""
        CREATE ROLE prai_client NOLOGIN;
        CREATE TABLE organizations (id uuid PRIMARY KEY, name text NOT NULL);
        CREATE TABLE staff (id uuid PRIMARY KEY, email text UNIQUE NOT NULL);
        CREATE TABLE memberships (
            org_id uuid REFERENCES organizations, staff_id uuid REFERENCES staff,
            role text NOT NULL CHECK (role IN ('billing','reviewer','admin')),
            PRIMARY KEY (org_id, staff_id));
        CREATE TABLE access_tokens (
            digest text PRIMARY KEY, staff_id uuid NOT NULL REFERENCES staff,
            expires_at timestamptz NOT NULL);
        CREATE TABLE cases (
            id uuid PRIMARY KEY, org_id uuid NOT NULL REFERENCES organizations,
            created_by uuid NOT NULL, reference text NOT NULL, scheme text NOT NULL,
            region text NOT NULL, package text NOT NULL, stage text NOT NULL,
            service_date date NOT NULL, UNIQUE(org_id,reference),
            FOREIGN KEY(org_id,created_by) REFERENCES memberships(org_id,staff_id));
        ALTER TABLE cases ENABLE ROW LEVEL SECURITY;
        ALTER TABLE cases FORCE ROW LEVEL SECURITY;
        CREATE POLICY hospital_scope ON cases TO prai_client
          USING (org_id = nullif(current_setting('prai.organization', true),'')::uuid)
          WITH CHECK (org_id = nullif(current_setting('prai.organization', true),'')::uuid);
        GRANT SELECT ON memberships,access_tokens TO prai_client;
        GRANT SELECT,INSERT ON cases TO prai_client;
    """)


def downgrade():
    op.execute("DROP TABLE cases, access_tokens, memberships, staff, organizations; DROP ROLE prai_client")
