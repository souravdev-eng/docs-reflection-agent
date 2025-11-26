from typing import Any, Dict

from graph.nodes.chains.generation import generation_chain
from graph.state import GraphState


def generate_answer(state: GraphState) -> Dict[str, Any]:
    print("---GENERATE---")
    question = state["question"]
    documents = state["documents"]

    generation = generation_chain.invoke({"context": documents, "question": question})
    return {"documents": documents, "question": question, "generation": generation}
