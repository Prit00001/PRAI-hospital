import os
from alembic import context
from sqlalchemy import create_engine

engine = create_engine(os.environ["PRAI_MIGRATION_URL"])
with engine.begin() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
