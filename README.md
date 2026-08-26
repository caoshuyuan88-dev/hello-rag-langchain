# 企业技术文档智能问答系统

## 项目需求

基于 FastAPI、LangChain 1.x、PostgreSQL + PGVector 的 RAG API。当前版本实现第一阶段需求：

- PDF、Markdown、TXT、DOCX 文档上传
- 文档切分与 Qwen 向量化
- 按租户（tenant_id）隔离的相似度检索
- DeepSeek 生成回答并提供引用来源（citations）

## 部署流程

### 1. 脚本执行：获取代码

```powershell
git clone <仓库地址>
cd hello-rag-langchain
```

### 2. 环境部署

#### 2.1 环境要求

- Python 3.14.x（当前使用 3.14.7）
- PostgreSQL（需安装 pgvector 扩展），或 Docker

#### 2.2 创建虚拟环境并安装依赖

Windows（PowerShell）：

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Linux / macOS：

```bash
python3.14 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

#### 2.3 部署 PostgreSQL（含 pgvector）

方式一：Docker 一键启动

```bash
docker run --name rag-postgres `
  -e POSTGRES_USER=rag_user `
  -e POSTGRES_PASSWORD=change-me `
  -e POSTGRES_DB=rag `
  -p 5432:5432 `
  -d pgvector/pgvector:pg16
```

方式二：本地安装 PostgreSQL，并启用 pgvector 扩展

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

#### 2.4 配置环境变量

```powershell
Copy-Item .env.example .env
```

编辑 `.env`，填入以下配置：

- `DATABASE_URL`：数据库连接串，指向第 2.3 步创建的数据库
- `DEEPSEEK_API_KEY` / `DEEPSEEK_BASE_URL` / `DEEPSEEK_MODEL`：DeepSeek 对话模型配置
- `QWEN_API_KEY` / `QWEN_BASE_URL` / `QWEN_EMBEDDING_MODEL`：Qwen 向量化模型配置
- `EMBEDDING_DIMENSIONS`：Embedding 维度，必须与 Qwen 模型实际维度一致（默认 1024）

> 说明：`.env` 不会被提交到 Git。程序启动不会执行任何 DDL，数据库结构由 Alembic 管理；如果更换 embedding 维度，请新增 Alembic migration 修改向量列，并同步修改 `EMBEDDING_DIMENSIONS`，不要直接修改已执行过的 migration。

#### 2.5 执行数据库迁移

数据库结构 SQL 位于 `migrations/versions/` 下的 Alembic 迁移脚本中（如 `20260826_0001_initial_schema.py`，脚本内通过 `op.execute()` 执行建表、建索引等原生 SQL）。程序启动不会执行任何 DDL，需手动执行迁移。

执行前确认：已激活虚拟环境、`.env` 中 `DATABASE_URL` 已指向目标数据库（`migrations/env.py` 会从 `.env` 读取该连接串）。

本地执行：

```bash
alembic upgrade head
```

- 按顺序执行 `migrations/versions/` 下所有未应用的迁移脚本中的 SQL
- 已应用的版本记录在数据库 `alembic_version` 表中，重复执行不会重复建表
- 查看当前迁移版本：`alembic current`

仅生成 SQL、不执行（离线模式，可先人工审查再执行）：

```bash
alembic upgrade head --sql
```

Docker 环境执行：

```bash
docker compose run --rm api alembic upgrade head
```

验证迁移结果（应能看到 `documents`、`document_chunks` 和 `alembic_version` 表）：

```bash
# Docker 方式部署的 PostgreSQL
docker exec -it rag-postgres psql -U rag_user -d rag -c "\dt"

# 本地 psql 客户端
psql -h 127.0.0.1 -U rag_user -d rag -c "\dt"
```

### 3. 项目启动

#### 3.1 本地开发启动

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 3.2 生产部署（Docker Compose）

```bash
docker compose build
docker compose run --rm api alembic upgrade head
docker compose up -d
```

### 4. 部署验证

```powershell
curl http://127.0.0.1:8000/api/v1/health
```

返回 `{"status":"ok"}` 即表示服务部署成功。
