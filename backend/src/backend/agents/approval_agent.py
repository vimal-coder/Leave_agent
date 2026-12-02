import json
from datetime import date

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from backend.agents.database_agent import get_llm
from backend.agents.email_agent import run_email_agent
from backend.Tools.approval_agent_tool import approval_tools
from backend.Tools.empoyee_agent_tool import get_employee_details, get_leave_balance

SYSTEM_PROMPT = """You are the Leave Approval Agent of an HR system.
You help employees apply for leave and save it in the database.

To apply leave you need ALL of these from the employee:
1. employee_id (or name - then find the id with get_employee_details)
2. leave_type: casual, sick or earned
3. start_date
4. end_date
5. reason

Steps:
- If any detail is missing, ask the employee for it. Never guess missing details.
- Convert dates like "tomorrow" or "5 Dec" to YYYY-MM-DD using today's date.
- When you have all details, call apply_leave. It checks the balance itself:
  - status "approved": the leave is saved and the balance is reduced.
  - status "rejected": not enough balance, the balance is not changed.
- Tell the user clearly if the leave was APPROVED or REJECTED, with the request_id
  and the remaining balance of that leave type.
- If a tool returns success = false, explain the problem simply.
- Keep replies short and clear.
"""

def build_approval_agent(checkpointer=None):
    return create_agent(
        model=get_llm(),
        tools=[*approval_tools, get_employee_details, get_leave_balance],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
        name="approval_agent",
    )


# Used by the supervisor (the supervisor graph holds the memory)
approval_agent = build_approval_agent()

# Used on its own by run_approval_agent; has its own memory so details can come in several messages
approval_chat_agent = build_approval_agent(InMemorySaver())


async def run_approval_agent(query: str, thread_id: str = "default") -> str:
    """Send a message to the approval agent. If leave is approved or rejected, email the employee."""
    result = await approval_chat_agent.ainvoke(
        {"messages": [{"role": "user", "content": f"(Today is {date.today()}) {query}"}]},
        config={"configurable": {"thread_id": thread_id}},
    )
    messages = result["messages"]
    reply = messages[-1].text.strip() or "Done."

    # Only look at tool results from this turn (after the latest user message)
    last_user = max(i for i, m in enumerate(messages) if isinstance(m, HumanMessage))
    for m in messages[last_user:]:
        if isinstance(m, ToolMessage) and m.name == "apply_leave":
            data = json.loads(m.content)
            if data.get("success"):
                reply += f"\n\n{await run_email_agent(data['request_id'])}"

    return reply
