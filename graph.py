#update
from langgraph.graph import StateGraph, END
from typing import TypedDict

class State(TypedDict):
    message: str
    task: str          # chosen by the orchestrator
    result: str
    steps: list[str]

def orchestrator_node(state: State) -> State:
    # Decides which worker should handle the message.
    # In a real app this could be an LLM call, here it's just rules.
    msg = state["message"].strip().lower()
    if msg.startswith("rev:"):
        task = "reverse"
    elif msg.startswith("count:"):
        task = "count"
    elif msg == "":
        task = "skip"
    else:
        task = "process"

    return {
        "task": task,
        "steps": state.get("steps", []) + [f"orchestrator->{task}"],
    }

def process_worker(state: State) -> State:
    return {
        "result": f"Processed: {state['message']}",
        "steps": state["steps"] + ["process"],
    }

def reverse_worker(state: State) -> State:
    payload = state["message"].split(":", 1)[1].strip()
    return {
        "result": f"Reversed: {payload[::-1]}",
        "steps": state["steps"] + ["reverse"],
    }

def count_worker(state: State) -> State:
    payload = state["message"].split(":", 1)[1].strip()
    return {
        "result": f"WordCount: {len(payload.split())}",
        "steps": state["steps"] + ["count"],
    }

def format_node(state: State) -> State:
    # Convergence point: every worker funnels here for final formatting.
    return {
        "result": state["result"].upper(),
        "steps": state["steps"] + ["format"],
    }

def dispatch(state: State) -> str:
    # Translate the orchestrator's chosen task into the next node name.
    if state["task"] == "skip":
        return END
    return state["task"]

graph = StateGraph(State)
graph.add_node("orchestrator", orchestrator_node)
graph.add_node("process", process_worker)
graph.add_node("reverse", reverse_worker)
graph.add_node("count", count_worker)
graph.add_node("format", format_node)

graph.set_entry_point("orchestrator")
graph.add_conditional_edges(
    "orchestrator",
    dispatch,
    {"process": "process", "reverse": "reverse", "count": "count", END: END},
)

# All workers converge on the formatter
graph.add_edge("process", "format")
graph.add_edge("reverse", "format")
graph.add_edge("count", "format")
graph.add_edge("format", END)

app = graph.compile()

# Try a few inputs to see the orchestrator dispatch
for msg in ["hello world", "rev: langgraph", "count: one two three four", ""]:
    print(app.invoke({"message": msg, "task": "", "result": "", "steps": []}))
