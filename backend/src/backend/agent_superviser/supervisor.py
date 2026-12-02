from datetime import date
from typing import Literal

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import Command
from pydantic import BaseModel

from backend.agents.approval_agent import approval_agent
from backend.agents.database_agent import database_agent, get_llm
from backend.agents.email_agent import email_agent

AGENTS = {
    "database_agent": database_agent,
    "approval_agent": approval_agent,
    "email_agent": email_agent,
}

PROMPT = """You are the supervisor of an HR leave system.
Read the conversation and choose who acts next:

- database_agent: user asks about employee details or leave balance.
- approval_agent: user wants to apply leave or is giving leave details.
  It checks the balance and approves or rejects the leave.
- email_agent: approval_agent just approved OR rejected a leave (gave a request_id)
  and no email was sent yet for that request_id.
- FINISH: the user has their answer, or an agent asked the user for missing details.

Never send the same request to the same agent twice in a row.
"""


class Router(BaseModel):
    next: Literal["database_agent", "approval_agent", "email_agent", "FINISH"]


class UserRouter(BaseModel):  # a new user message always goes to an agent first
    next: Literal["database_agent", "approval_agent"]


llm = get_llm()
router = llm.with_structured_output(Router)
user_router = llm.with_structured_output(UserRouter)


async def supervisor_node(state: MessagesState) -> Command:
    from_user = state["messages"][-1].name not in AGENTS
    choice = (await (user_router if from_user else router).ainvoke(
        [{"role": "system", "content": PROMPT}, *state["messages"]]
    )).next
    return Command(goto="__end__" if choice == "FINISH" else choice)


def make_worker(name: str):
    async def worker_node(state: MessagesState) -> Command:
        result = await AGENTS[name].ainvoke({"messages": state["messages"]})
        reply = result["messages"][-1].text.strip()
        return Command(goto="supervisor", update={"messages": [HumanMessage(reply or "Done.", name=name)]})

    return worker_node


builder = StateGraph(MessagesState)
builder.add_node("supervisor", supervisor_node, destinations=(*AGENTS, "__end__"))
for name in AGENTS:
    builder.add_node(name, make_worker(name), destinations=("supervisor",))
builder.add_edge(START, "supervisor")

# Memory: keeps the conversation per thread_id
supervisor = builder.compile(checkpointer=InMemorySaver())


async def run_supervisor(query: str, thread_id: str = "default") -> str:
    """Send a message to the supervisor and return the agent replies for this turn."""
    result = await supervisor.ainvoke(
        {"messages": [{"role": "user", "content": f"(Today is {date.today()}) {query}"}]},
        config={"configurable": {"thread_id": thread_id}, "recursion_limit": 15},
    )
    messages = result["messages"]

    replies = []
    for message in reversed(messages):  # agent replies after the latest user message
        if message.name not in AGENTS:
            break
        replies.insert(0, message.text.strip())
    return "\n\n".join(replies)
