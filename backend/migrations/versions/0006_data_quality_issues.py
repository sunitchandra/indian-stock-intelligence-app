from alembic import op
import sqlalchemy as sa

revision = "0006_data_quality_issues"
down_revision = "0005_quote_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "data_quality_issues",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("dataset", sa.String(length=50), nullable=False),
        sa.Column("instrument_id", sa.Integer(), sa.ForeignKey("instruments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("issue_type", sa.String(length=80), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("reference_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="open"),
        sa.Column("first_detected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_detected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_data_quality_issues_dataset", "data_quality_issues", ["dataset"])
    op.create_index("ix_data_quality_issues_instrument_id", "data_quality_issues", ["instrument_id"])
    op.create_index("ix_data_quality_issues_issue_type", "data_quality_issues", ["issue_type"])
    op.create_index("ix_data_quality_issues_status", "data_quality_issues", ["status"])


def downgrade() -> None:
    op.drop_index("ix_data_quality_issues_status", table_name="data_quality_issues")
    op.drop_index("ix_data_quality_issues_issue_type", table_name="data_quality_issues")
    op.drop_index("ix_data_quality_issues_instrument_id", table_name="data_quality_issues")
    op.drop_index("ix_data_quality_issues_dataset", table_name="data_quality_issues")
    op.drop_table("data_quality_issues")
