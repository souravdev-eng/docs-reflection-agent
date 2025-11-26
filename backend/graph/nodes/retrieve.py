from graph.state import GraphState
from ingestion import search_documents


def retrieve_documents(state: GraphState) -> GraphState:
    """
    Node: Retrieve relevant documents from Pinecone based on the question.
    """
    question = state["question"]
    print(f"----------Retrieving documents for question----------\n: {question}")
    documents = search_documents(question, k=state.get("k", 5))
    return {"documents": documents, "question": question}
