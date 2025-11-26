"""
LangGraph workflow builder.
This file contains the graph structure and compilation logic.
"""
from dotenv import load_dotenv
load_dotenv()
import sys
from pathlib import Path

# Add parent directory to path to allow imports when running as script
if __name__ == "__main__":
    backend_dir = Path(__file__).parent.parent
    sys.path.insert(0, str(backend_dir))

from langgraph.graph import StateGraph, END
from graph.consts import RETRIEVE, GRADE_DOCUMENTS, GENERATE, WEB_SEARCH
from graph.nodes import generate_answer, grade_documents, retrieve_documents, web_search
from graph.state import GraphState


def decide_to_generate(state):
    """
    Conditional edge: Decide whether to perform web search or generate answer.
    
    Args:
        state: Current graph state
        
    Returns:
        Next node to execute: WEB_SEARCH or GENERATE
    """
    print("---ASSESS GRADED DOCUMENTS---")

    if state["web_search"]:
        print(
            "---DECISION: NOT ALL DOCUMENTS ARE NOT RELEVANT TO QUESTION, INCLUDE WEB SEARCH---"
        )
        return WEB_SEARCH
    else:
        print("---DECISION: GENERATE---")
        return GENERATE

workflow = StateGraph(GraphState)

workflow.add_node(RETRIEVE, retrieve_documents)
workflow.add_node(GRADE_DOCUMENTS, grade_documents)
workflow.add_node(GENERATE, generate_answer)
workflow.add_node(WEB_SEARCH, web_search)
workflow.set_entry_point(RETRIEVE)
workflow.add_edge(RETRIEVE, GRADE_DOCUMENTS)
workflow.add_conditional_edges(
        GRADE_DOCUMENTS, 
        decide_to_generate, 
        {
            WEB_SEARCH: WEB_SEARCH,
            GENERATE: GENERATE,
        }
    )
workflow.add_edge(WEB_SEARCH, GENERATE)
workflow.add_edge(GENERATE, END)

graph = workflow.compile()
graph.get_graph().draw_mermaid_png(output_file_path="graph.png")