import json
from uuid import UUID, uuid4

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.repository import create_document
from app.schemas.documents import AskResponse, Citation


def _embeddings() -> OpenAIEmbeddings:
    settings = get_settings()
    return OpenAIEmbeddings(
        api_key=settings.qwen_api_key,
        base_url=settings.qwen_base_url,
        model=settings.qwen_embedding_model,
        dimensions=settings.embedding_dimensions,
        # 关闭 tiktoken 分词路径：该路径会把整数 token 数组作为 input 发送，
        # OpenAI 官方接口接受，但 DashScope/Qwen 兼容模式只接受字符串数组（400）。
        # 本系统 chunk 长度远小于模型上下文上限，直接发送原始文本即可。
        check_embedding_ctx_length=False,
    )


def index_document(
    db: Session, tenant_id: str, filename: str, content_type: str, documents: list[Document]
) -> tuple[UUID, int]:
    settings = get_settings()
    document_id = create_document(db, tenant_id, filename, content_type)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", "。", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    if not chunks:
        raise ValueError("文档没有可索引的文本内容")

    vectors = _embeddings().embed_documents([chunk.page_content for chunk in chunks])
    rows = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        rows.append({
            "id": uuid4(),
            "document_id": document_id,
            "tenant_id": tenant_id,
            "content": chunk.page_content,
            "metadata": json.dumps(chunk.metadata, ensure_ascii=False),
            "embedding": "[" + ",".join(str(value) for value in vector) + "]",
        })
    db.execute(text("""
            INSERT INTO document_chunks
                (id, document_id, tenant_id, content, metadata, embedding)
            VALUES (:id, :document_id, :tenant_id, :content, CAST(:metadata AS jsonb),
                    CAST(:embedding AS vector))
        """), rows)
    db.commit()
    return document_id, len(rows)


def answer_question(db: Session, question: str, tenant_id: str, top_k: int | None = None) -> AskResponse:
    settings = get_settings()
    limit = top_k or settings.retrieval_top_k
    query_vector = _embeddings().embed_query(question)
    vector_literal = "[" + ",".join(str(value) for value in query_vector) + "]"
    result = db.execute(text("""
            SELECT chunk.id AS chunk_id, chunk.document_id, document.filename, chunk.content
            FROM document_chunks AS chunk
            JOIN documents AS document ON document.id = chunk.document_id
            WHERE chunk.tenant_id = :tenant_id
            ORDER BY chunk.embedding <=> CAST(:embedding AS vector)
            LIMIT :limit
        """), {"tenant_id": tenant_id, "embedding": vector_literal, "limit": limit})
    matches = [dict(row._mapping) for row in result]

    if not matches:
        return AskResponse(answer="知识库中没有找到相关内容。", citations=[])

    context = "\n\n".join(f"[来源 {index + 1}] {item['content']}" for index, item in enumerate(matches))
    settings = get_settings()
    llm = ChatOpenAI(
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        model=settings.deepseek_model,
        temperature=0,
    )
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "你是企业技术文档问答助手。仅根据给定资料回答；资料不足时明确说不知道。"
            "回答简洁准确，并在相关句末引用 [来源 N]。\n\n资料：\n{context}",
        ),
        ("human", "问题：{question}"),
    ])
    answer = (prompt | llm | StrOutputParser()).invoke({"context": context, "question": question})
    citations = [Citation(**item) for item in matches]
    return AskResponse(answer=str(answer), citations=citations)
