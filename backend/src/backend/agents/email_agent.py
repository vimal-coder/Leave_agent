from langchain.agents import create_agent

from backend.agents.database_agent import get_llm
from backend.Tools.email_agent_tool import email_tools

SYSTEM_PROMPT = """You are the Email Agent of an HR leave system.
When given a request_id, call send_leave_status_email with it.
It sends the approved or rejected email based on the request's status.
Then reply with one line saying whether the email was sent.
If the tool returns success = false, say what went wrong.
"""

email_agent = create_agent(
    model=get_llm(),
    tools=email_tools,
    system_prompt=SYSTEM_PROMPT,
    name="email_agent",
)


async def run_email_agent(request_id: int) -> str:
    """Send the approved/rejected email for a leave request and return the result."""
    result = await email_agent.ainvoke(
        {"messages": [{"role": "user", "content": f"Send the leave status email for request_id {request_id}."}]}
    )
    return result["messages"][-1].text.strip() or "Email step finished."
