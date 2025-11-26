from typing import List, Dict, Optional, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from ingestion import get_retriever

# Initialize the LLM
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.7,
)


def format_docs(docs):
    """Format documents for the prompt."""
    return "\n\n".join(
        [
            f"Source: {doc.metadata.get('source', 'Unknown')}\n{doc.page_content}"
            for doc in docs
        ]
    )


def format_chat_history(history: List[Dict[str, str]]) -> str:
    """
    Format chat history for the prompt.

    Args:
        history: List of messages with 'role' and 'content' keys

    Returns:
        Formatted chat history string
    """
    if not history:
        return "No previous conversation."

    formatted = []
    for msg in history:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "user":
            formatted.append(f"User: {content}")
        elif role == "assistant":
            formatted.append(f"Assistant: {content}")

    return "\n".join(formatted)


def chat(
    message: str, chat_history: Optional[List[Dict[str, str]]] = None, k: int = 5
) -> Dict[str, Any]:
    """
    Process a chat message and return a response using RAG.

    Args:
        message: The user's message
        chat_history: Previous conversation history (list of dicts with 'role' and 'content')
        k: Number of documents to retrieve

    Returns:
        Dictionary with response and metadata
    """
    if chat_history is None:
        chat_history = []

    try:
        # Get retriever
        retriever = get_retriever(k=k)

        # Retrieve relevant documents
        docs = retriever.invoke(message)

        # Handle case when no documents are found
        if not docs:
            return {
                "response": "I couldn't find any relevant documents to answer your question. Please make sure you've uploaded a PDF document first.",
                "status": "success",
            }

        context = format_docs(docs)
        history_text = format_chat_history(chat_history)

        # Create a prompt template for RAG
        prompt_template = ChatPromptTemplate.from_template(
            """You are a helpful assistant that answers questions based on the provided context from documents.

Use the following pieces of retrieved context to answer the question. If you don't know the answer based on the context, 
say that you don't know. Don't make up information that isn't in the context.

Context:
{context}

Previous conversation:
{chat_history}

Question: {question}

Answer:"""
        )

        # Create the chain
        chain = prompt_template | llm | StrOutputParser()

        # Generate response
        response = chain.invoke(
            {
                "context": context,
                "chat_history": history_text,
                "question": message,
            }
        )

        return {
            "response": response,
            "status": "success",
        }
    except Exception as e:
        return {
            "response": None,
            "status": "error",
            "error": str(e),
        }
