"""Database URL comes from environment; no credentials in migration files."""
import os
from alembic import context
from sqlalchemy import create_engine,pool
url=os.environ.get("DATABASE_URL")
if not url: raise RuntimeError("DATABASE_URL is required")
if context.is_offline_mode():
    raise RuntimeError("Online migration required to inspect existing legacy schema")
engine=create_engine(url,poolclass=pool.NullPool)
with engine.connect() as conn:
    context.configure(connection=conn)
    with context.begin_transaction():
        context.run_migrations()
