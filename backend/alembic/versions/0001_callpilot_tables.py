"""Add optional CallPilot development tables without dropping existing records."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect, text

revision = "0001_callpilot"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    existing = set(inspector.get_table_names())
    if "customers" in existing:
        cols = {c["name"] for c in inspector.get_columns("customers")}
        for name, typ, default in [("channel", sa.String(30), "Phone call"), ("status", sa.String(20), "Active"), ("created_at", sa.DateTime(timezone=True), None), ("updated_at", sa.DateTime(timezone=True), None)]:
            if name not in cols:
                op.add_column("customers", sa.Column(name, typ, nullable=True, server_default=default))
        op.execute(text("UPDATE customers SET channel=COALESCE(channel,'Phone call'), status=COALESCE(status,'Active'), created_at=COALESCE(created_at,CURRENT_TIMESTAMP), updated_at=COALESCE(updated_at,CURRENT_TIMESTAMP)"))
        op.alter_column("customers", "channel", nullable=False, server_default="Phone call")
        op.alter_column("customers", "status", nullable=False, server_default="Active")
        op.alter_column("customers", "created_at", nullable=False, server_default=sa.func.now())
        op.alter_column("customers", "updated_at", nullable=False, server_default=sa.func.now())
    if "appointments" in existing:
        cols = {c["name"] for c in inspector.get_columns("appointments")}
        for name, typ, default in [("duration", sa.Integer(), 30), ("notes", sa.Text(), ""), ("created_at", sa.DateTime(timezone=True), None), ("updated_at", sa.DateTime(timezone=True), None)]:
            if name not in cols:
                op.add_column("appointments", sa.Column(name, typ, nullable=True, server_default=str(default) if default is not None else None))
        op.execute(text("UPDATE appointments SET duration=COALESCE(duration,30), notes=COALESCE(notes,''), created_at=COALESCE(created_at,CURRENT_TIMESTAMP), updated_at=COALESCE(updated_at,CURRENT_TIMESTAMP)"))
        for name, default in [("duration","30"),("notes","")]: op.alter_column("appointments",name,nullable=False,server_default=default)
        for name in ["created_at","updated_at"]: op.alter_column("appointments",name,nullable=False,server_default=sa.func.now())
    from app.database import Base
    from app import models  # noqa: F401
    # Keep this historical revision stable as later models are added.  Running
    # create_all against the full current metadata would pre-create future tables.
    original_tables = [Base.metadata.tables[name] for name in (
        "customers", "appointments", "reminders", "call_history", "assistant_settings", "business_settings",
    )]
    Base.metadata.create_all(bind=bind, tables=original_tables)
    if "call_records" in existing:
        cols = {c["name"] for c in inspect(bind).get_columns("call_records")}
        if {"customer_name", "appointment_id", "outcome"}.issubset(cols):
            op.execute(text("""INSERT INTO call_history (id,customer_name,appointment_id,occurred_at,duration,purpose,outcome,notes,simulated,created_at)
              SELECT 'CALL-LEGACY-'||id::text,customer_name,appointment_id,occurred_at,'0:45','Appointment confirmation',outcome,'',TRUE,CURRENT_TIMESTAMP
              FROM call_records cr WHERE EXISTS (SELECT 1 FROM customers c WHERE c.name=cr.customer_name)
              AND EXISTS (SELECT 1 FROM appointments a WHERE a.id=cr.appointment_id)
              ON CONFLICT (id) DO NOTHING"""))


def downgrade():
    # Data-preserving by design. Local optional backend tables are not dropped automatically.
    pass
