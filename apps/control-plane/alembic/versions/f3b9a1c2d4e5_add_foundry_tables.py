"""Add Software Intelligence Foundry tables (jobs, repositories, DNA, capabilities, memory)."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "f3b9a1c2d4e5"
down_revision = "e8a104425786"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = set(insp.get_table_names())

    if "jobs" not in existing:
        op.create_table(
            "jobs",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("job_type", sa.String(64), nullable=False),
            sa.Column("target", sa.String(255), nullable=False, server_default=""),
            sa.Column("status", sa.String(32), nullable=False, server_default="QUEUED"),
            sa.Column("commit_sha", sa.String(64), nullable=False, server_default=""),
            sa.Column("image_digest", sa.String(128), nullable=False, server_default=""),
            sa.Column("logs", sa.Text(), nullable=False, server_default=""),
            sa.Column("artifact_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True)),
            sa.Column("updated_at", sa.DateTime(timezone=True)),
        )

    if "repositories" not in existing:
        op.create_table(
            "repositories",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("name", sa.String(128), nullable=False),
            sa.Column("source_url", sa.String(512), nullable=False, server_default=""),
            sa.Column("local_path", sa.String(512), nullable=False, server_default=""),
            sa.Column("commit_sha", sa.String(64), nullable=False, server_default="HEAD"),
            sa.Column("license", sa.String(64), nullable=False, server_default="unknown"),
            sa.Column("status", sa.String(32), nullable=False, server_default="REGISTERED"),
            sa.Column("created_at", sa.DateTime(timezone=True)),
        )

    if "software_dna_records" not in existing:
        op.create_table(
            "software_dna_records",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("repository_id", sa.String(36), sa.ForeignKey("repositories.id")),
            sa.Column("commit_sha", sa.String(64), nullable=False),
            sa.Column("analyzer_version", sa.String(32), nullable=False),
            sa.Column("dna_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True)),
        )

    if "capabilities" not in existing:
        op.create_table(
            "capabilities",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("name", sa.String(128), nullable=False),
            sa.Column("version", sa.String(32), nullable=False, server_default="1.0.0"),
            sa.Column("level", sa.String(32), nullable=False, server_default="component"),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("source_repo", sa.String(512), nullable=False, server_default=""),
            sa.Column("source_commit", sa.String(64), nullable=False, server_default=""),
            sa.Column("license", sa.String(64), nullable=False, server_default="unknown"),
            sa.Column("maturity", sa.String(8), nullable=False, server_default="L0"),
            sa.Column("tests_passed", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("critical_findings", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("quarantined", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("quarantine_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("contract_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True)),
        )

    if "engineering_memory" not in existing:
        op.create_table(
            "engineering_memory",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("category", sa.String(32), nullable=False),
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("summary", sa.Text(), nullable=False),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("status", sa.String(32), nullable=False, server_default="ACTIVE"),
            sa.Column("reviewed", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(timezone=True)),
        )


def downgrade() -> None:
    for tbl in (
        "engineering_memory",
        "capabilities",
        "software_dna_records",
        "repositories",
        "jobs",
    ):
        op.drop_table(tbl)
