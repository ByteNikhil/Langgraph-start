#updated graph
from langgraph.graph import StateGraph, END
from typing import TypedDict
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

# One shared LLM client. Ollama must be running locally on its default port (11434).
llm = ChatOllama(model="llama3.2:1b", temperature=0.2)

class State(TypedDict):
    message: str
    task: str          # chosen by the orchestrator
    result: str
    steps: list[str]

def orchestrator_node(state: State) -> State:
    # Rule-based routing for now. Later you can let the LLM decide here too.
    msg = state["message"].strip().lower()
    if msg.startswith("rev:"):
        task = "reverse"
    elif msg.startswith("count:"):
        task = "count"
    elif msg.startswith("chat:"):
        task = "chat"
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

def chat_worker(state: State) -> State:
    # The LLM-powered worker. Strip the "chat:" prefix before sending.
    payload = state["message"].split(":", 1)[1].strip()
    response = llm.invoke([
        SystemMessage(content="You are a concise assistant. Reply in one short sentence."),
        HumanMessage(content=payload),
    ])
    return {
        "result": f"LLM: {response.content.strip()}",
        "steps": state["steps"] + ["chat"],
    }

def format_node(state: State) -> State:
    # Convergence point: every worker funnels here for final formatting.
    return {
        "result": state["result"].upper(),
        "steps": state["steps"] + ["format"],
    }

def dispatch(state: State) -> str:
    if state["task"] == "skip":
        return END
    return state["task"]

graph = StateGraph(State)
graph.add_node("orchestrator", orchestrator_node)
graph.add_node("process", process_worker)
graph.add_node("reverse", reverse_worker)
graph.add_node("count", count_worker)
graph.add_node("chat", chat_worker)
graph.add_node("format", format_node)

graph.set_entry_point("orchestrator")
graph.add_conditional_edges(
    "orchestrator",
    dispatch,
    {
        "process": "process",
        "reverse": "reverse",
        "count": "count",
        "chat": "chat",
        END: END,
    },
)

# All workers converge on the formatter
graph.add_edge("process", "format")
graph.add_edge("reverse", "format")
graph.add_edge("count", "format")
graph.add_edge("chat", "format")
graph.add_edge("format", END)

app = graph.compile()

# Try a mix of rule-based and LLM-backed inputs
for msg in [
    "hello world",
    "rev: langgraph",
    "count: one two three four",
    "chat: what is the capital of France?",
]:
    print(app.invoke({"message": msg, "task": "", "result": "", "steps": []}))
