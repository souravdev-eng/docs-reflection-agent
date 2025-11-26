from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
from ingestion import ingest_pdf_from_bytes
from graph.graph import graph

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    chat_history: Optional[List[ChatMessage]] = None
    k: Optional[int] = 5  # Number of documents to retrieve


@app.get("/")
def read_root():
    return {"message": "Hello, World!"}


@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF file and ingest it into Pinecone vector database.
    """
    if not file.filename or not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    try:
        # Read PDF content
        content = await file.read()

        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        # Ingest PDF into Pinecone
        result = ingest_pdf_from_bytes(content, file.filename)

        if result["status"] == "error":
            error_msg = result.get("error", "Unknown error occurred")
            raise HTTPException(
                status_code=500, detail=f"Failed to ingest PDF: {error_msg}"
            )

        return JSONResponse(content=result)
    except HTTPException:
        raise
    except Exception as e:
        import traceback

        error_trace = traceback.format_exc()
        # Log the full traceback for debugging
        print(f"Error processing PDF: {error_trace}")
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(e)}")


@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    """
    Chat endpoint that uses LangGraph workflow to answer questions based on documents in Pinecone.

    Request body:
    - message: The user's message/question
    - chat_history: Optional list of previous messages (with 'role' and 'content')
    - k: Optional number of documents to retrieve (default: 5)
    """
    try:
        # Convert Pydantic models to dicts for graph invocation
        chat_history = None
        if request.chat_history:
            chat_history = [
                {"role": msg.role, "content": msg.content}
                for msg in request.chat_history
            ]

        # Prepare initial state for the graph
        from graph.state import GraphState
        
        initial_state: GraphState = {
            "question": request.message,
            "generation": "",
            "web_search": False,
            "documents": [],
            "chat_history": chat_history or [],
            "k": request.k or 5,
        }
        
        # Invoke the graph with the state
        result = graph.invoke(initial_state)
        
        # Extract the response from the final state
        response = result.get("generation", "")
        
        return JSONResponse(
            content={
                "response": response,
                "status": "success",
                "web_search_used": result.get("web_search", False),
                "documents_found": len(result.get("documents", [])),
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        import traceback

        error_trace = traceback.format_exc()
        print(f"Chat endpoint error: {error_trace}")
        raise HTTPException(
            status_code=500, detail=f"Failed to process chat message: {str(e)}"
        )


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
