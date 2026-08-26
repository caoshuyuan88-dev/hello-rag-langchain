"""Create the initial document and vector tables."""

from alembic import op

revision = "20260826_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("""
        CREATE TABLE documents (
            id UUID PRIMARY KEY,
            tenant_id VARCHAR(128) NOT NULL,
            filename VARCHAR(512) NOT NULL,
            content_type VARCHAR(128) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)
    op.execute("""
        CREATE TABLE document_chunks (
            id UUID PRIMARY KEY,
            document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            tenant_id VARCHAR(128) NOT NULL,
            content TEXT NOT NULL,
            metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            embedding vector(1024) NOT NULL
        )
    """)
    op.execute("""
        CREATE INDEX ix_document_chunks_tenant_id
            ON document_chunks (tenant_id)
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS document_chunks")
    op.execute("DROP TABLE IF EXISTS documents")
