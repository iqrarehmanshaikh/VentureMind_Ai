"""Create the VentureMind persistence schema."""
from alembic import op
from sqlalchemy import Column, String, Text, inspect, text
from sqlalchemy.types import JSON
from app.database import Base
from app.database import models  # noqa: F401

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)
    # The former app version created tables at startup before Alembic existed.
    # Preserve those installations and add the first versioned column safely.
    columns = {column["name"] for column in inspect(bind).get_columns("analyses")}
    if "agent_statuses" not in columns:
        op.add_column("analyses", Column("agent_statuses", JSON(), nullable=False, server_default=text("'{}'")))
    startup_columns = {column["name"] for column in inspect(bind).get_columns("startups")}
    if "preferred_business_model" not in startup_columns:
        op.add_column("startups", Column("preferred_business_model", String(120), nullable=False, server_default=""))
    if "additional_information" not in startup_columns:
        op.add_column("startups", Column("additional_information", Text(), nullable=False, server_default=""))


def downgrade():
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("analyses")}
    if "agent_statuses" in columns:
        op.drop_column("analyses", "agent_statuses")
    # Keep persisted application tables and user data on downgrade.
