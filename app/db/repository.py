from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

def create_document(db: Session, tenant_id: str, filename: str, content_type: str) -> UUID:
    document_id = uuid4()
    db.execute(
        text("INSERT INTO documents (id, tenant_id, filename, content_type) "
             "VALUES (:id, :tenant_id, :filename, :content_type)"),
        {"id": document_id, "tenant_id": tenant_id, "filename": filename, "content_type": content_type},
    )
    return document_id
