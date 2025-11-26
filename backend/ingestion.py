import os
import tempfile
from dotenv import load_dotenv
from typing import List
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai.embeddings import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec
from langchain_core.documents import Document

load_dotenv()

# Initialize embeddings with 1024 dimensions to match Pinecone index
embedding = OpenAIEmbeddings(
    model="text-embedding-3-small", dimensions=1024  # Match Pinecone index dimension
)

# Initialize Pinecone
pinecone_api_key = os.getenv("PINECONE_API_KEY")
if not pinecone_api_key:
    raise ValueError("PINECONE_API_KEY environment variable is not set")

try:
    pc = Pinecone(api_key=pinecone_api_key)
except Exception as e:
    raise ValueError(f"Failed to initialize Pinecone client: {str(e)}")

index_name = os.getenv("PINECONE_INDEX_NAME", "doc-reflexion")


# Create index if it doesn't exist
def ensure_index_exists():
    """Ensure the Pinecone index exists, create it if it doesn't."""
    try:
        existing_indexes = [index.name for index in pc.list_indexes()]
        if index_name not in existing_indexes:
            # Create index with 1024 dimensions to match embedding model configuration
            pc.create_index(
                name=index_name,
                dimension=1024,  # Match embedding dimensions parameter
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            )
            print(f"Created Pinecone index '{index_name}' with dimension 1024")
        else:
            # Check if existing index has correct dimension
            index_info = pc.describe_index(index_name)
            if index_info.dimension != 1024:
                print(
                    f"Warning: Index '{index_name}' has dimension {index_info.dimension}, but embeddings are 1024-dimensional."
                )
                print(
                    f"Please delete the index '{index_name}' and recreate it, or use a different index name."
                )
    except Exception as e:
        # Log error but don't fail - index might already exist or be created later
        print(f"Warning: Could not ensure index exists: {str(e)}")


# Initialize index on module load (non-blocking)
try:
    ensure_index_exists()
except Exception as e:
    print(f"Warning: Index initialization failed: {str(e)}")

# Initialize text splitter
text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    chunk_size=1000, chunk_overlap=200
)


def ingest_pdf_from_bytes(pdf_bytes: bytes, filename: str) -> dict:
    """
    Ingest a PDF file from bytes and store it in Pinecone.

    Args:
        pdf_bytes: The PDF file content as bytes
        filename: The name of the PDF file

    Returns:
        dict with ingestion status and metadata
    """
    tmp_file_path = None
    try:
        # Validate PDF bytes
        if not pdf_bytes or len(pdf_bytes) == 0:
            return {
                "status": "error",
                "filename": filename,
                "error": "PDF file is empty",
                "message": f"Failed to ingest {filename}: File is empty",
            }

        # Ensure index exists and has correct dimension before ingesting
        try:
            ensure_index_exists()

            # Verify index dimension matches embedding dimension
            try:
                index_info = pc.describe_index(index_name)
                if index_info.dimension != 1024:
                    return {
                        "status": "error",
                        "filename": filename,
                        "error": f"Index dimension mismatch: Index '{index_name}' has dimension {index_info.dimension}, but embeddings are 1024-dimensional. Please delete the index and recreate it, or use a different index name.",
                        "message": f"Failed to ingest {filename}: Index dimension mismatch",
                    }
            except Exception as desc_error:
                return {
                    "status": "error",
                    "filename": filename,
                    "error": f"Could not verify index: {str(desc_error)}",
                    "message": f"Failed to ingest {filename}: Index verification failed",
                }
        except Exception as idx_error:
            return {
                "status": "error",
                "filename": filename,
                "error": f"Pinecone index error: {str(idx_error)}",
                "message": f"Failed to ingest {filename}: Index initialization failed",
            }

        # Create a temporary file to store PDF bytes
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            tmp_file.write(pdf_bytes)
            tmp_file_path = tmp_file.name

        try:
            # Load PDF documents
            loader = PyPDFLoader(tmp_file_path)
            documents = loader.load()

            if not documents or len(documents) == 0:
                return {
                    "status": "error",
                    "filename": filename,
                    "error": "PDF file contains no readable content",
                    "message": f"Failed to ingest {filename}: No content extracted",
                }

            # Add metadata to each document
            for doc in documents:
                doc.metadata["source"] = filename
                doc.metadata["file_type"] = "pdf"

            # Split documents into chunks
            doc_splits = text_splitter.split_documents(documents)

            if not doc_splits or len(doc_splits) == 0:
                return {
                    "status": "error",
                    "filename": filename,
                    "error": "No document chunks created after splitting",
                    "message": f"Failed to ingest {filename}: Document splitting failed",
                }

            # Store in Pinecone
            try:
                # Wait a bit for index to be ready if it was just created
                import time

                time.sleep(2)  # Give Pinecone time to initialize the index

                # Create or get vector store instance
                vector_store = PineconeVectorStore(
                    index_name=index_name,
                    embedding=embedding,
                )

                # Add documents to the vector store
                # This will work whether the index is empty or has existing documents
                vector_store.add_documents(doc_splits)
            except Exception as pinecone_error:
                import traceback

                error_trace = traceback.format_exc()
                print(f"Pinecone error details: {error_trace}")  # Log for debugging
                return {
                    "status": "error",
                    "filename": filename,
                    "error": f"Pinecone storage error: {str(pinecone_error)}",
                    "message": f"Failed to ingest {filename}: Could not store in Pinecone",
                }

            return {
                "status": "success",
                "filename": filename,
                "total_chunks": len(doc_splits),
                "total_pages": len(documents),
                "message": f"Successfully ingested {filename} into Pinecone",
            }
        finally:
            # Clean up temporary file
            if tmp_file_path and os.path.exists(tmp_file_path):
                try:
                    os.unlink(tmp_file_path)
                except Exception:
                    pass  # Ignore cleanup errors
    except Exception as e:
        import traceback

        error_trace = traceback.format_exc()
        return {
            "status": "error",
            "filename": filename,
            "error": f"{str(e)}\n\nTraceback:\n{error_trace}",
            "message": f"Failed to ingest {filename}",
        }


def get_retriever(k: int = 5):
    """
    Get a retriever from Pinecone vector store.

    Args:
        k: Number of documents to retrieve

    Returns:
        A retriever instance
    """
    vector_store = PineconeVectorStore(
        index_name=index_name,
        embedding=embedding,
    )
    return vector_store.as_retriever(search_kwargs={"k": k})


def search_documents(query: str, k: int = 5) -> List[Document]:
    """
    Search for documents in Pinecone.

    Args:
        query: The search query
        k: Number of results to return

    Returns:
        List of relevant documents
    """
    retriever = get_retriever(k=k)
    return retriever.invoke(query)
