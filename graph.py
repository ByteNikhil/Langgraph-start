#graph.py
from langgraph.graph import StateGraph, END
from typing import TypedDict

class State(TypedDict):
    message: str
    result: str
    steps: list[str]

def process_node(state: State) -> State:
    # Pure Python logic, no LLM
    return {
        "result": f"Processed: {state['message']}",
        "steps": state.get("steps", []) + ["process"],
    }

def format_node(state: State) -> State:
    # Second node: transforms the result produced by process_node
    return {
        "result": state["result"].upper(),
        "steps": state["steps"] + ["format"],
    }

def router(state: State) -> str:
    # Skip formatting for empty messages, otherwise run format_node next
    if not state["message"].strip():
        return END
    return "format"

graph = StateGraph(State)
graph.add_node("process", process_node)
graph.add_node("format", format_node)
graph.set_entry_point("process")
graph.add_conditional_edges("process", router, {"format": "format", END: END})
graph.add_edge("format", END)

app = graph.compile()
print(app.invoke({"message": "hello", "result": "", "steps": []}))
