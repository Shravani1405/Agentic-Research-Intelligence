# Agentic Research Intelligence Platform (ARI)

An AI-powered research workspace that combines **Agentic RAG, LangGraph, semantic search, and evidence verification** to help users explore and analyze technical documents.

ARI goes beyond basic document question-answering by using an agentic workflow to plan research, retrieve relevant evidence, analyze passages, verify answers, and perform additional retrieval when necessary.

## Features

- **PDF Document Ingestion:** Upload and process research papers and technical documents.
- **Semantic Search:** Retrieve relevant passages using FastEmbed embeddings and Qdrant.
- **AI Research Assistant:** Ask natural-language questions about uploaded documents.
- **Agentic Research Workflow:** Plan research tasks and coordinate retrieval, analysis, and verification using LangGraph.
- **Iterative Retrieval:** Retrieve additional evidence when the initial evidence is insufficient.
- **Evidence Verification:** Evaluate answer support and flag unsupported findings.
- **Source Citations:** Display document names, page numbers, and retrieved passages.
- **Document Management:** Upload, view, select, and delete documents.
- **Docker Support:** Run the frontend and backend as separate containers.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| Google Gemini | AI-powered generation and analysis |
| LangGraph | Agent workflow orchestration |
| FastAPI | Backend API |
| Streamlit | Interactive frontend |
| FastEmbed | Text embeddings |
| Qdrant | Vector database |
| PyPDF | PDF text extraction |
| Docker | Containerization |
| Pytest | Automated testing |

## Architecture

```text
ARI/
├── backend/
│   ├── agent/
│   │   ├── graph.py
│   │   ├── nodes.py
│   │   └── state.py
│   ├── rag/
│   │   ├── embedding_service.py
│   │   ├── pdf_processor.py
│   │   ├── rag_service.py
│   │   └── vector_store.py
│   ├── config.py
│   ├── gemini_service.py
│   └── main.py
├── frontend/
│   └── app.py
├── tests/
├── sample_documents/
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## How It Works

1. Upload a PDF research document.
2. Extract and split document text into chunks.
3. Generate embeddings using FastEmbed.
4. Store document vectors and metadata in Qdrant.
5. Submit a research question through the Streamlit interface.
6. LangGraph coordinates planning, retrieval, and evidence analysis.
7. The verification stage evaluates whether the answer is supported by retrieved evidence.
8. If more evidence is required, the workflow can perform another retrieval iteration.
9. Display the final research findings with source references and verification information.

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Agentic-Research-Intelligence
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Add your Google Gemini API key to `.env`.

**Never commit `.env` or expose your API key publicly.**

### 5. Start the backend

```bash
python -m uvicorn backend.main:app --reload
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### 6. Start the frontend

Open another terminal, activate the virtual environment, and run:

```bash
streamlit run frontend/app.py
```

Frontend: http://localhost:8501

### 7. Run automated tests

```bash
python -m pytest -v
```

## Docker Setup

Make sure Docker Desktop is installed and running.

Build and start the application:

```bash
docker compose up --build -d
```

Access the application:

- Frontend: http://localhost:8501
- Backend API: http://localhost:8000
- API documentation: http://localhost:8000/docs

Check running containers:

```bash
docker compose ps
```

Stop the containers:

```bash
docker compose down
```

Local Qdrant data and uploaded documents are maintained through persistent bind mounts.

## Security and Privacy

- API credentials are loaded from environment variables.
- `.env` is excluded from Git version control.
- `.env.example` contains placeholder values only.
- PDF processing, embeddings, and vector storage run locally.
- Retrieved document passages are sent to Google Gemini for AI generation and analysis.
- Therefore, the application is not fully offline or entirely locally hosted.

## Project Status

**Development Status: Functional Prototype**

Implemented:
- PDF ingestion and document management
- Semantic retrieval using FastEmbed and Qdrant
- Gemini-powered question answering
- LangGraph-based agentic research workflow
- Evidence verification and iterative retrieval
- Source references and page-level citations
- Automated tests
- Docker containerization

## Future Improvements

- Advanced retrieval evaluation and ranking
- Improved citation-level verification
- Research report export
- More document formats
- Deployment and production monitoring

## Author

**Shravani Sankpal**

Computer Science Engineering | AI/ML

---

*Built as a practical exploration of Agentic AI, Retrieval-Augmented Generation, and intelligent research workflows.*