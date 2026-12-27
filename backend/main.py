import logging
from pathlib import Path
from uuid import uuid4



from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.config import settings
from backend.gemini_service import get_gemini_service
from backend.rag.rag_service import RAGService
from backend.agent.graph import run_research_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""

    yield

    global rag_service_instance

    if rag_service_instance is not None:
        rag_service_instance.close()
        rag_service_instance = None


app = FastAPI(
    title=settings.app_name,
    description="Agentic Research Intelligence Platform API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ---------------- CONFIGURATION ----------------

UPLOAD_DIR = Path("uploaded_documents")
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


# ---------------- REQUEST MODELS ----------------

class PromptRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=5000)


class RAGQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    document_id: str | None = None


# ---------------- RAG SERVICE ----------------

rag_service_instance = None


def get_rag_service():
    global rag_service_instance

    if rag_service_instance is None:
        rag_service_instance = RAGService()

    return rag_service_instance


# ---------------- BASIC ENDPOINTS ----------------

@app.get("/")
def root():
    return {
        "message": "Agentic Research Intelligence API is running",
        "status": "online"
    }


@app.get("/api/v1/health")
def health():
    return {
        "status": "healthy",
        "application": settings.app_name,
        "environment": settings.app_env
    }


# ---------------- GEMINI TEST ----------------

@app.post("/api/v1/gemini-test")
def gemini_test(request: PromptRequest):
    try:
        service = get_gemini_service()
        answer = service.generate_response(request.prompt)

        return {
            "status": "success",
            "model": service.model,
            "response": answer
        }

    except ValueError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception as error:
        logger.exception("Gemini API request failed")

        raise HTTPException(
            status_code=502,
            detail=f"Gemini API error: {str(error)}"
        )


# ---------------- PDF DOCUMENT UPLOAD ----------------

@app.post("/api/v1/documents/upload")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename was provided."
        )

    # Check the file extension.
    filename = Path(
        file.filename.replace("\\", "/")
    ).name

    if Path(filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    # Read at most 20 MB plus one byte to detect oversized files.
    file_content = await file.read(MAX_FILE_SIZE + 1)

    if not file_content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 20 MB limit."
        )

    # Check the PDF file signature.
    if not file_content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid PDF."
        )

    document_id = str(uuid4())

    # Save using a generated filename, not the user's filename.
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    saved_path = UPLOAD_DIR / f"{document_id}.pdf"

    try:
        saved_path.write_bytes(file_content)

        service = get_rag_service()

        result = service.ingest_pdf(
            file_path=str(saved_path),
            source=filename,
            document_id=document_id
        )

        return {
            "status": "success",
            "message": "PDF uploaded and processed successfully.",
            **result
        }

    except ValueError as error:
        saved_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        saved_path.unlink(missing_ok=True)

        logger.exception("Document upload failed")

        raise HTTPException(
            status_code=500,
            detail="Document processing failed. Check the backend logs."
        )

    finally:
        await file.close()



# ---------------- DOCUMENT LIST ----------------

@app.get("/api/v1/documents")
def list_documents():
    try:
        service = get_rag_service()
        documents = service.vector_store.list_documents()

        return {
            "status": "success",
            "total_documents": len(documents),
            "documents": documents
        }

    except Exception:
        logger.exception("Document listing failed")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve uploaded documents."
        )



# ---------------- RAG QUESTION ANSWERING ----------------

@app.post("/api/v1/rag/ask")
def rag_ask(request: RAGQuestionRequest):
    try:
        service = get_rag_service()

        result = service.answer_question(
            question=request.question,
            document_id=request.document_id
        )

        return {
            "status": "success",
            "question": request.question,
            "answer": result["answer"],
            "sources": result["sources"]
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        logger.exception("RAG request failed")

        raise HTTPException(
            status_code=502,
            detail=f"RAG service error: {str(error)}"
        )


class AgentResearchRequest(BaseModel):
    question: str
    document_id: str | None = None

# ---------------- AGENTIC RESEARCH ----------------

@app.post("/api/v1/agent/research")
def agent_research(request: AgentResearchRequest):
    try:
        if not request.question.strip():
            raise HTTPException(
                status_code=400,
                detail="Research question cannot be empty."
            )

        result = run_research_agent(
            question=request.question,
            document_id=request.document_id
        )

        return {
            "status": "success",
            "message": "Agentic research completed successfully.",
            "question": request.question,
            "answer": result["answer"],
            "sources": result["sources"],
            "plan": result["plan"],
            "verification": result["verification"],
            "iterations": result["iterations"]
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Agentic research failed")

        raise HTTPException(
            status_code=500,
            detail="Agentic research could not be completed."
        )


# ---------------- DOCUMENT DELETE ----------------

@app.delete("/api/v1/documents/{document_id}")
def delete_document(document_id: str):
    try:
        service = get_rag_service()

        # Confirm that the document exists.
        documents = service.vector_store.list_documents()

        document = next(
            (
                item for item in documents
                if item["document_id"] == document_id
            ),
            None
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        # Delete all vector records belonging to this document.
        service.vector_store.delete_document(document_id)

        # Delete the corresponding uploaded PDF.
        file_path = UPLOAD_DIR / f"{document_id}.pdf"

        file_deleted = False

        if file_path.exists():
            file_path.unlink()
            file_deleted = True

        return {
            "status": "success",
            "message": "Document deleted successfully.",
            "document_id": document_id,
            "filename": document["filename"],
            "file_deleted": file_deleted
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Document deletion failed")

        raise HTTPException(
            status_code=500,
            detail="Could not delete the document."
        )

    # except Exception as error:
    #     print("DOCUMENT DELETE ERROR:", repr(error), flush=True)
    #     traceback.print_exc()

    #     raise HTTPException(
    #         status_code=500,
    #         detail=f"Document deletion failed: {str(error)}"
    #     )