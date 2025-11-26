from typing import TypedDict, List
from langchain_core.documents import Document


class GraphState(TypedDict):
    """State for the LangGraph chat workflow."""

    question: str
    generation: str
    web_search: bool
    documents: List[Document]
    chat_history: List[dict]
