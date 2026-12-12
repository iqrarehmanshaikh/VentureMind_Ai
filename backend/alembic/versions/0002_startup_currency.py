"""Save the currency selected for a startup budget."""
from alembic import op
from sqlalchemy import Column, String, inspect

revision = "0002_startup_currency"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("startups")}
    if "currency" not in columns:
        # The previous form displayed its budget as USD, so preserve that meaning
        # for existing rows, then use PKR as the default for newly created records.
        op.add_column("startups", Column("currency", String(3), nullable=False, server_default="USD"))
        op.execute("UPDATE startups SET currency = 'USD'")
        if op.get_bind().dialect.name == "postgresql":
            op.alter_column("startups", "currency", existing_type=String(3), server_default="PKR")


def downgrade():
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("startups")}
    if "currency" in columns:
        op.drop_column("startups", "currency")
