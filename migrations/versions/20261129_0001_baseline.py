"""Frozen additive baseline for original and v2 tables.

Existing tables are preserved; missing expected columns abort rather than
silently attempting destructive alterations. Future migrations must explicitly
describe schema changes and backfills. This baseline cannot be downgraded.
"""
from alembic import op
import sqlalchemy as sa

revision="20261129_0001"
down_revision=None
branch_labels=None
depends_on=None

def upgrade():
    md=sa.MetaData()
    def col(name,type_,*args,**kw):
        kw.setdefault("nullable",False)
        return sa.Column(name,type_,*args,**kw)
    def ident():
        return col("id",sa.Integer,primary_key=True)
    def fk(name,target,**kw):
        return col(name,sa.Integer,sa.ForeignKey(target),**kw)
    def table(name,*cols):
        return sa.Table(name,md,*cols)
    def string(name,n,**kw):
        return col(name,sa.String(n),**kw)
    table("calculations",ident(),col("created_at",sa.DateTime),col("total_rent",sa.Float),string("split_mode",50))
    table("roommates",ident(),fk("calculation_id","calculations.id"),string("name",100),col("split_percentage",sa.Float,nullable=True),col("total_owed",sa.Float))
    table("expenses",ident(),fk("calculation_id","calculations.id"),string("label",100),col("amount",sa.Float),col("split_equally",sa.Boolean))
    table("calculation_owners",fk("calculation_id","calculations.id",primary_key=True),string("owner_token",64,index=True))
    table("households",ident(),string("owner_token",64,index=True),string("name",100))
    table("household_members",ident(),fk("household_id","households.id",index=True),string("name",100),string("name_key",300),sa.UniqueConstraint("household_id","name_key"))
    table("ledger_entries",ident(),fk("household_id","households.id",index=True),fk("payer_id","household_members.id"),string("label",100),string("category",100),col("expense_date",sa.Date),col("amount_minor",sa.BigInteger),string("split_mode",20),col("shares",sa.JSON),sa.CheckConstraint("amount_minor > 0"))
    table("repayments",ident(),fk("household_id","households.id",index=True),fk("sender_id","household_members.id"),fk("receiver_id","household_members.id"),col("payment_date",sa.Date),col("amount_minor",sa.BigInteger),sa.CheckConstraint("amount_minor > 0"),sa.CheckConstraint("sender_id <> receiver_id"))
    table("ledger_details",fk("entry_id","ledger_entries.id",primary_key=True),col("inputs",sa.JSON))
    table("expense_activity",ident(),fk("household_id","households.id",index=True),string("action",20),col("created_at",sa.DateTime),col("before",sa.JSON,nullable=True),col("after",sa.JSON,nullable=True))
    table("monthly_budgets",ident(),fk("household_id","households.id",index=True),string("month",7),col("amount_minor",sa.BigInteger),sa.UniqueConstraint("household_id","month"),sa.CheckConstraint("amount_minor > 0"))
    table("recurring_bills",ident(),fk("household_id","households.id",index=True),string("label",100),string("category",100),fk("payer_id","household_members.id"),col("amount_minor",sa.BigInteger),col("day",sa.Integer),col("active",sa.Boolean))
    table("bill_occurrences",ident(),fk("bill_id","recurring_bills.id"),string("month",7),sa.UniqueConstraint("bill_id","month"))
    table("import_batches",ident(),fk("household_id","households.id",index=True),string("digest",64),sa.UniqueConstraint("household_id","digest"))
    table("accounts",ident(),string("username",64,unique=True),string("password_hash",255),string("owner_token",64,unique=True),col("session_version",sa.Integer))
    table("household_access",ident(),fk("household_id","households.id",index=True),fk("account_id","accounts.id",index=True),sa.UniqueConstraint("household_id","account_id"))
    table("household_invites",ident(),fk("household_id","households.id",index=True),string("digest",64,unique=True),col("expires_at",sa.DateTime),col("used",sa.Boolean))
    table("auth_attempts",string("key",64,primary_key=True),col("count",sa.Integer),col("window_start",sa.DateTime))
    conn=op.get_bind()
    inspector=sa.inspect(conn)
    for t in md.sorted_tables:
        if inspector.has_table(t.name):
            actual={c["name"] for c in inspector.get_columns(t.name)}
            missing=set(t.columns.keys())-actual
            if missing:
                raise RuntimeError(f"Existing table {t.name} needs manual migration: {sorted(missing)}")
    md.create_all(conn,checkfirst=True)

def downgrade():
    raise RuntimeError("Baseline downgrade is deliberately unsupported; restore a reviewed backup")
