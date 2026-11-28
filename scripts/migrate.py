"""Explicit additive schema bootstrap; validates existing columns before stamping."""
import os
import sys
from pathlib import Path
from sqlalchemy import create_engine,inspect,text
from dotenv import load_dotenv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from api.models import db
load_dotenv()
url=os.environ.get("DATABASE_URL")
if not url:raise SystemExit("Set DATABASE_URL explicitly")
engine=create_engine(url)
with engine.begin() as conn:
    existing=inspect(conn)
    for table in db.metadata.sorted_tables:
        if existing.has_table(table.name):
            actual={c["name"] for c in existing.get_columns(table.name)}
            missing=set(table.columns.keys())-actual
            if missing:raise RuntimeError(f"Existing table {table.name} needs a reviewed migration: {missing}")
    db.metadata.create_all(conn,checkfirst=True)
    conn.execute(text("CREATE TABLE IF NOT EXISTS rentcalc_schema_revision (revision VARCHAR(64) PRIMARY KEY)"))
    if not conn.execute(text("SELECT revision FROM rentcalc_schema_revision WHERE revision=:rev"),{"rev":"2026_11_additive_v2"}).first():
        conn.execute(text("INSERT INTO rentcalc_schema_revision(revision) VALUES (:rev)"),{"rev":"2026_11_additive_v2"})
print("Schema revision 2026_11_additive_v2 applied")
