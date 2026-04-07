# <div align="center"><img src="configs/logo.png" alt="RAG Workspace logo" width="120" /></div>

# <div align="center">RAG Workspace</div>

<div align="center">
  A local-first conversational RAG workspace for PDF knowledge bases, with both a CLI chatbot and a polished Streamlit web app.
</div>

<br />

<div align="center">

[English](#english) | [Tiếng Việt](#tiếng-việt)

</div>

<div align="center">

[Contributing Guide](CONTRIBUTING.md) | [MIT License](LICENSE)

</div>

---

## Demo

![RAG Workspace demo](assets/demo.gif)

- Demo video: [assets/demo.mp4](assets/demo.mp4)
- Runtime flow diagram: [assets/runtime_flow.png](assets/runtime_flow.png)
- Vector store lifecycle diagram: [assets/vectorstore.png](assets/vectorstore.png)

---

## English

### 1. Overview

**RAG Workspace** is a local PDF-based conversational retrieval-augmented generation (RAG) system designed for practical document-grounded question answering.

This project currently supports:

- A **CLI chatbot** for iterative document-grounded Q&A
- A **Streamlit web app** that feels much closer to a production chatbot experience
- **Persistent chat memory** stored as JSON sessions
- **Document library management** with upload, delete, and re-index flows
- **Semantic retrieval + reranking** over a FAISS vector store
- **Citations** linked to source file names and page numbers

The current knowledge base in this repository is centered around entrepreneurship, business planning, market analysis, finance, fundraising, and startup execution materials stored as PDFs.

### 2. What The Project Is Built For

This repository is meant to solve a very practical workflow:

1. Keep a local PDF knowledge base
2. Index that corpus into a vector store
3. Ask questions in natural language
4. Rewrite follow-up questions using chat history
5. Retrieve and rerank the most relevant chunks
6. Answer strictly from grounded context
7. Preserve the chat session for later reuse

In other words, this is more than a simple ask-a-PDF demo. It already contains the essential moving parts of a reusable local RAG workspace.

### 3. Core Capabilities

#### CLI experience

- Load or build the FAISS index from local PDFs
- Start a persistent chat session
- Rewrite contextual follow-up questions
- Retrieve and rerank relevant chunks
- Generate answers with citations
- Store every turn in `memory/*.json`

#### Streamlit web app

- Chat-first interface with recent sessions in the sidebar
- Session creation, rename, export, and deletion
- Library page for document upload, staged deletion, and index updates
- Semantic search across the corpus
- Keyword search inside a selected PDF
- Runtime tools for cache clearing and environment verification
- Local logo/branding support through `configs/logo.png`

### 4. Architecture Summary

At a high level, the project is split into two layers:

- **Core RAG layer**
  - Lives in `core/`
  - Handles embeddings, vector store lifecycle, reranking, session persistence, and helper utilities
- **Application layer**
  - CLI entrypoint in `main.py`
  - Streamlit application in `web_app/`
  - Reuses the same core logic without changing the main project structure

### 5. Runtime Flow

#### Chat runtime flow

![Runtime flow](assets/runtime_flow.png)

The chat flow is:

1. Load session history
2. Rewrite the latest question into a standalone query when needed
3. Retrieve candidate chunks from FAISS
4. Rerank them with a cross-encoder
5. Build grounded context from the final documents
6. Generate the answer with Ollama
7. Persist the full turn back to session JSON

#### Vector store lifecycle

![Vector store lifecycle](assets/vectorstore.png)

The vector store flow is:

1. Read PDFs from `documents/`
2. Split them into chunks
3. Embed chunks with `BAAI/bge-m3`
4. Save/load a FAISS index in `faiss_index/`
5. Track indexed documents via `documents/file_list.txt`
6. Rebuild or refresh artifacts when the library changes

### 6. Tech Stack

#### Languages and framework

- Python
- Streamlit

#### LLM / retrieval stack

- Ollama
- `qwen2.5:3b`
- LangChain
- FAISS
- `BAAI/bge-m3`
- `BAAI/bge-reranker-v2-m3`
- PyTorch
- `PyPDFLoader` / `DirectoryLoader`

#### Persistence / configuration

- YAML
- JSON

### 7. Project Structure

```text
Basic_RAG/
├─ assets/                  # Demo media and architecture diagrams used in documentation
├─ configs/
│  ├─ config.yaml           # Path config, prompt templates, text split separators
│  └─ logo.png              # Product logo used by the web app and README
├─ core/
│  ├─ embedding.py          # Embedding wrapper for BGE-M3
│  ├─ rerank.py             # Cross-encoder reranking helpers
│  ├─ session.py            # JSON-based persistent chat sessions
│  ├─ utils.py              # History serialization, context building, source helpers
│  └─ vector_store.py       # PDF loading, chunking, FAISS build/load/update logic
├─ documents/               # Local PDF corpus (user-managed, not meant for Git by default)
├─ faiss_index/             # Generated FAISS artifacts
├─ memory/                  # Stored chat sessions
├─ web_app/
│  ├─ app.py                # Streamlit entrypoint
│  ├─ bootstrap.py          # Project-root bootstrap and path normalization
│  ├─ components/           # Shared UI building blocks
│  ├─ services/             # RAG, documents, sessions, and search service layer
│  ├─ views/                # Chat and library screens
│  ├─ assets/               # Web app CSS/theme assets
│  └─ .streamlit/           # Streamlit configuration
├─ main.py                  # CLI entrypoint
├─ requirements.txt         # Main dependency file for the whole project
└─ README.md
```

### 8. How The Current Code Works

#### `main.py`

`main.py` is the CLI entrypoint. It wires together:

- configuration loading from `configs/config.yaml`
- vector store loading/building
- retriever creation
- reranker initialization
- Ollama LLM setup
- prompt chains for question rewriting and final answering
- session persistence

The `PersistentChatbot.ask()` workflow is the backbone of the project.

#### `core/vector_store.py`

This module is responsible for:

- discovering PDFs in `documents/`
- chunking them with `RecursiveCharacterTextSplitter`
- filtering out very small chunks
- generating embeddings
- saving/loading FAISS
- detecting newly added or deleted files using `file_list.txt`

#### `core/session.py`

This module stores conversation history in JSON. Each session contains:

- `session_id`
- `created_at`
- `turns`

Each turn stores:

- timestamp
- original question
- rewritten query
- answer
- list of sources

#### `web_app/`

The web app is not a separate backend. It is a UI and service layer that reuses the project’s RAG building blocks while keeping all new app-specific code inside `web_app/`.

### 9. Setup

### Prerequisites

- Python 3.10 recommended
- Ollama installed locally
- Enough disk space for local models and embeddings

### Tested baseline

This repository is currently pinned against the environment that has already been running the project successfully:

- Python `3.10.19`
- Windows
- Streamlit `1.56.0`
- Pandas `2.3.3`
- PyTorch `2.11.0`
- Sentence Transformers `5.3.0`
- LangChain Core `1.2.23`
- LangChain Community `0.4.1`
- LangChain Ollama `1.0.1`
- FlagEmbedding `1.3.5`
- FAISS `1.12.0`

### Install dependencies

```bash
pip install -r requirements.txt
```

The root `requirements.txt` is the single dependency file for the whole repository, covering both the web layer and the reused RAG core imports.

It is now **version-pinned** to the working environment that has already been used successfully with this project, so installs are more reproducible and less exposed to upstream breaking changes.

### Install / pull the local LLM

```bash
ollama pull qwen2.5:3b
```

Make sure Ollama is running before you start the app.

### 10. Running The Project

#### Run the Streamlit web app

```bash
streamlit run web_app/app.py
```

#### Run the CLI chatbot

```bash
python main.py
```

### 11. Configuration

The primary configuration file is:

- `configs/config.yaml`

It defines:

- project paths
- chunk splitting separators
- rewrite prompt template
- answer prompt template

Important implementation details that are currently hardcoded in source:

- Ollama model: `qwen2.5:3b`
- Embedding model: `BAAI/bge-m3`
- Reranker: `BAAI/bge-reranker-v2-m3`

If you want to change those later, you would update:

- `main.py`
- `web_app/services/rag_service.py`
- `core/embedding.py`

### 12. Data Directories

#### `documents/`

- Stores the local PDF knowledge base
- Managed manually or via the Streamlit library UI
- Intended to contain user-provided documents

#### `faiss_index/`

- Stores generated FAISS artifacts
- Rebuilt when the document library changes

#### `memory/`

- Stores persisted chat sessions as JSON

#### `web_app/data/`

- Stores app-specific metadata such as session display titles

### 13. Repository Hygiene For GitHub

This repository is prepared so that **source code and documentation are committed**, while **runtime artifacts and local/private knowledge-base data are not committed by default**.

The default ignore policy excludes:

- PDF files inside `documents/`
- generated FAISS index files
- persisted chat memory JSON files
- web app runtime metadata
- caches, local IDE folders, and Python artifacts

This makes the repository safer and cleaner to publish while keeping the project structure understandable for collaborators.

### 14. Notes About The Included Assets

The `assets/` directory contains presentation assets intended for the repository:

- `demo.gif`
  - Short product/demo preview for GitHub visitors
- `demo.mp4`
  - Higher-quality demo video version
- `runtime_flow.png`
  - Runtime flow diagram for the chat pipeline
- `vectorstore.png`
  - Vector store/index lifecycle diagram

These are intentionally useful for the public-facing README.

### 15. Troubleshooting

#### Ollama errors

If the app cannot answer questions:

- make sure Ollama is installed
- make sure the Ollama service is running
- make sure `qwen2.5:3b` has been pulled locally

#### No documents found

If the chat is disabled or retrieval returns nothing:

- add PDFs into `documents/`
- or upload them via the Library page in the Streamlit app
- then apply changes so the index can be rebuilt

#### First run is slow

The first run can take noticeably longer because:

- the embedding model may be downloaded
- the reranker may be downloaded
- the vector store may need to be built from scratch

#### Empty or reset index

If all documents are deleted, the web app is designed to remove the old FAISS artifacts and leave the project in a clean “no documents yet” state.

### 16. License

This project is released under the [MIT License](LICENSE).

---

## Tiếng Việt

### 1. Tổng quan

**RAG Workspace** là một hệ thống RAG hội thoại chạy local trên bộ tài liệu PDF, được xây dựng để trả lời câu hỏi dựa trên ngữ cảnh tài liệu một cách thực tế và có thể tái sử dụng.

Dự án hiện có:

- **CLI chatbot** để hỏi đáp trên tài liệu
- **Ứng dụng Streamlit** với trải nghiệm gần với chatbot sản phẩm hơn
- **Bộ nhớ hội thoại bền vững** lưu dưới dạng JSON
- **Quản lý thư viện tài liệu** với luồng thêm, xóa và re-index
- **Semantic retrieval + reranking** trên FAISS
- **Citation** hiển thị nguồn theo tên file và số trang

Bộ tài liệu hiện tại trong repo tập trung vào các chủ đề khởi nghiệp, kế hoạch kinh doanh, phân tích thị trường, tài chính, gọi vốn và vận hành startup.

### 2. Dự án này phục vụ điều gì

Repo này giải quyết một flow làm việc rất thực tế:

1. Có một kho PDF local
2. Index kho đó thành vector store
3. Đặt câu hỏi bằng ngôn ngữ tự nhiên
4. Rewrite câu hỏi follow-up theo lịch sử hội thoại
5. Retrieve và rerank các chunk liên quan nhất
6. Chỉ trả lời dựa trên context đã grounding
7. Lưu lại toàn bộ phiên chat để dùng tiếp về sau

Nói cách khác, đây không chỉ là một demo hỏi PDF đơn giản, mà đã có đầy đủ các thành phần cốt lõi của một local RAG workspace có thể dùng lại.

### 3. Tính năng chính

#### Trải nghiệm CLI

- Load hoặc build FAISS index từ PDF local
- Bắt đầu một session chat có lưu vết
- Rewrite câu hỏi có ngữ cảnh
- Retrieve và rerank chunk liên quan
- Sinh câu trả lời kèm nguồn
- Lưu từng turn vào `memory/*.json`

#### Trải nghiệm web app Streamlit

- Giao diện chat-first với recent chats ở sidebar
- Tạo, đổi tên, export và xóa session
- Trang Thư viện để upload tài liệu, stage xóa và cập nhật index
- Semantic search trên toàn bộ corpus
- Keyword search trong từng PDF
- Công cụ runtime để clear cache và kiểm tra môi trường
- Nhận diện thương hiệu bằng `configs/logo.png`

### 4. Tóm tắt kiến trúc

Dự án được chia thành hai lớp chính:

- **Lớp lõi RAG**
  - Nằm trong `core/`
  - Xử lý embedding, vòng đời vector store, rerank, lưu session và các utility
- **Lớp ứng dụng**
  - CLI entrypoint ở `main.py`
  - Streamlit app ở `web_app/`
  - Tái sử dụng cùng logic lõi mà không phá cấu trúc chính của project

### 5. Luồng hoạt động

#### Luồng runtime của chatbot

![Luồng runtime](assets/runtime_flow.png)

Flow chat gồm:

1. Nạp lịch sử session
2. Rewrite câu hỏi mới thành standalone query khi cần
3. Retrieve các chunk ứng viên từ FAISS
4. Rerank bằng cross-encoder
5. Build grounded context từ các document cuối cùng
6. Gọi Ollama để sinh câu trả lời
7. Persist toàn bộ turn trở lại file JSON của session

#### Luồng vòng đời vector store

![Luồng vector store](assets/vectorstore.png)

Flow vector store gồm:

1. Đọc PDF từ `documents/`
2. Chia chunk
3. Tạo embedding bằng `BAAI/bge-m3`
4. Lưu/load FAISS ở `faiss_index/`
5. Theo dõi danh sách tài liệu bằng `documents/file_list.txt`
6. Rebuild hoặc refresh artifact khi thư viện tài liệu thay đổi

### 6. Công nghệ sử dụng

#### Ngôn ngữ và framework

- Python
- Streamlit

#### LLM / retrieval stack

- Ollama
- `qwen2.5:3b`
- LangChain
- FAISS
- `BAAI/bge-m3`
- `BAAI/bge-reranker-v2-m3`
- PyTorch
- `PyPDFLoader` / `DirectoryLoader`

#### Lưu trữ / cấu hình

- YAML
- JSON

### 7. Cấu trúc project

```text
Basic_RAG/
├─ assets/                  # Media demo và sơ đồ kiến trúc dùng trong tài liệu
├─ configs/
│  ├─ config.yaml           # Cấu hình path, prompt template, separator để split text
│  └─ logo.png              # Logo dùng cho web app và README
├─ core/
│  ├─ embedding.py          # Wrapper embedding BGE-M3
│  ├─ rerank.py             # Helper rerank bằng cross-encoder
│  ├─ session.py            # Lưu phiên chat bền vững bằng JSON
│  ├─ utils.py              # Serialize history, build context, xử lý nguồn
│  └─ vector_store.py       # Load PDF, chunking, build/load/update FAISS
├─ documents/               # Kho PDF local do người dùng quản lý
├─ faiss_index/             # Artifact FAISS được sinh ra
├─ memory/                  # Session chat đã lưu
├─ web_app/
│  ├─ app.py                # Entrypoint Streamlit
│  ├─ bootstrap.py          # Đồng bộ root path và môi trường chạy
│  ├─ components/           # Các UI component dùng chung
│  ├─ services/             # Service layer cho RAG, tài liệu, session, search
│  ├─ views/                # Màn hình chat và thư viện
│  ├─ assets/               # CSS/theme của web app
│  └─ .streamlit/           # Cấu hình Streamlit
├─ main.py                  # Entrypoint CLI
├─ requirements.txt         # File dependency chính cho toàn bộ project
└─ README.md
```

### 8. Cách code hiện tại hoạt động

#### `main.py`

`main.py` là điểm vào của CLI. File này ghép các thành phần:

- nạp config từ `configs/config.yaml`
- build/load vector store
- tạo retriever
- khởi tạo reranker
- cấu hình Ollama LLM
- tạo prompt chain cho rewrite và answer
- lưu session

Flow `PersistentChatbot.ask()` là xương sống của toàn bộ dự án.

#### `core/vector_store.py`

Module này chịu trách nhiệm:

- quét PDF trong `documents/`
- chunk tài liệu bằng `RecursiveCharacterTextSplitter`
- loại bỏ chunk quá nhỏ
- tạo embedding
- lưu/load FAISS
- phát hiện file mới hoặc file đã bị xóa thông qua `file_list.txt`

#### `core/session.py`

Module này lưu lịch sử hội thoại thành JSON. Mỗi session gồm:

- `session_id`
- `created_at`
- `turns`

Mỗi turn gồm:

- timestamp
- câu hỏi gốc
- rewritten query
- answer
- danh sách nguồn

#### `web_app/`

Web app không phải backend tách rời. Đây là lớp giao diện và service layer tái sử dụng trực tiếp các thành phần RAG hiện có của project, đồng thời giữ toàn bộ code mới bên trong `web_app/`.

### 9. Cài đặt

### Yêu cầu trước khi chạy

- Khuyến nghị Python 3.10
- Đã cài Ollama trên máy
- Có đủ dung lượng cho model local và embedding model

### Baseline đã kiểm thử

Repo hiện được khóa dependency theo đúng môi trường đã chạy ổn với project này:

- Python `3.10.19`
- Windows
- Streamlit `1.56.0`
- Pandas `2.3.3`
- PyTorch `2.11.0`
- Sentence Transformers `5.3.0`
- LangChain Core `1.2.23`
- LangChain Community `0.4.1`
- LangChain Ollama `1.0.1`
- FlagEmbedding `1.3.5`
- FAISS `1.12.0`

### Cài dependency

```bash
pip install -r requirements.txt
```

File `requirements.txt` ở root là file dependency duy nhất cho toàn bộ repo, bao gồm cả web layer và phần import lại của lõi RAG.

Hiện file này đã được **khóa version cụ thể** theo bộ môi trường đang chạy ổn với project, để giảm rủi ro phát sinh từ các bản nâng cấp upstream.

### Tải model local

```bash
ollama pull qwen2.5:3b
```

Hãy chắc rằng Ollama đang chạy trước khi mở app.

### 10. Chạy dự án

#### Chạy web app Streamlit

```bash
streamlit run web_app/app.py
```

#### Chạy CLI chatbot

```bash
python main.py
```

### 11. Cấu hình

File cấu hình chính là:

- `configs/config.yaml`

File này định nghĩa:

- các path chính
- separator dùng để chia chunk
- prompt template để rewrite câu hỏi
- prompt template để trả lời

Một số thành phần hiện đang hardcode trong source:

- Ollama model: `qwen2.5:3b`
- Embedding model: `BAAI/bge-m3`
- Reranker: `BAAI/bge-reranker-v2-m3`

Nếu sau này muốn thay đổi, cần xem:

- `main.py`
- `web_app/services/rag_service.py`
- `core/embedding.py`

### 12. Các thư mục dữ liệu

#### `documents/`

- Chứa kho PDF local
- Có thể quản lý thủ công hoặc qua giao diện Streamlit
- Dành cho tài liệu người dùng cung cấp

#### `faiss_index/`

- Chứa artifact FAISS đã sinh
- Sẽ được rebuild khi thư viện tài liệu thay đổi

#### `memory/`

- Chứa session chat dưới dạng JSON

#### `web_app/data/`

- Chứa metadata riêng của web app, ví dụ title map cho session

### 13. Quy tắc làm sạch repo trước khi đưa lên GitHub

Repo này được chuẩn bị theo hướng **commit source code và tài liệu**, còn **artifact runtime và dữ liệu local/private** thì không commit mặc định.

Chính sách ignore hiện tại loại trừ:

- file PDF trong `documents/`
- file FAISS được sinh ra
- JSON memory của các phiên chat
- metadata runtime của web app
- cache, folder IDE cục bộ và artifact Python

Cách này giúp repo sạch hơn, an toàn hơn khi public, nhưng vẫn giữ cấu trúc đủ rõ để người khác clone về là hiểu project.

### 14. Ghi chú về các asset đi kèm

Thư mục `assets/` chứa các asset để phục vụ phần trình bày repo:

- `demo.gif`
  - preview ngắn để người xem GitHub thấy sản phẩm ngay
- `demo.mp4`
  - bản video chất lượng cao hơn
- `runtime_flow.png`
  - sơ đồ flow runtime của chatbot
- `vectorstore.png`
  - sơ đồ vòng đời vector store/index

Các file này được giữ lại có chủ đích để README nhìn chuyên nghiệp và dễ hiểu hơn.

### 15. Xử lý lỗi thường gặp

#### Lỗi Ollama

Nếu app không trả lời được:

- kiểm tra đã cài Ollama chưa
- kiểm tra Ollama service đang chạy chưa
- kiểm tra đã pull `qwen2.5:3b` về local chưa

#### Không có tài liệu

Nếu chat bị disable hoặc retrieval không ra kết quả:

- thêm PDF vào `documents/`
- hoặc upload qua trang Thư viện trên Streamlit app
- sau đó apply thay đổi để hệ thống rebuild index

#### Lần chạy đầu chậm

Lần chạy đầu có thể chậm hơn do:

- embedding model có thể đang được tải
- reranker có thể đang được tải
- vector store có thể phải build lại từ đầu

#### Index trống hoặc reset

Nếu toàn bộ tài liệu bị xóa, web app được thiết kế để xóa artifact FAISS cũ và đưa project về trạng thái sạch “chưa có tài liệu”.

### 16. License

Project này được phát hành theo [MIT License](LICENSE).

---

Nếu bạn đang chuẩn bị public repository này, README này được viết để vừa giúp người dùng cuối hiểu sản phẩm, vừa giúp kỹ sư khác đọc repo là nắm được kiến trúc, flow runtime và cách chạy dự án ngay.
