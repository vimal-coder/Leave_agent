import json

from langchain.agents import create_agent
from langchain_core.messages import ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.config import settings
from backend.Tools.empoyee_agent_tool import employee_tools
from langchain_openrouter import ChatOpenRouter
from langchain_groq import ChatGroq

SYSTEM_PROMPT = """You are the Database Agent of an HR leave approval system.
Your job is to fetch employee and leave balance details from the database.

Tools you can use:
- get_employee_details: look up an employee by employee_id or by name.
- get_leave_balance: get employee details (name, email, department, joining date)
  with casual, sick and earned leave balances for an employee_id.
- check_leave_type_balance: check one leave type (casual, sick, earned) for an
  employee_id, and whether it covers the requested number of days.

Rules:
- Always use the tools to get data. Never guess or make up employee details or balances.
- If you only have the employee's name, first call get_employee_details to find the
  employee_id, then use it for the leave balance tools.
- If a name matches more than one employee, list them and ask which one is meant.
- If a tool returns success = false, tell the user clearly what was not found.
- When asked for leave balance, show the employee details AND the leave balance.
- Answer briefly and clearly with the fetched details.
"""


def get_llm() -> ChatOpenRouter:
    if not settings.GROQ_API_KEY:
        raise ValueError("GOOGLE_API_KEY is not set in backend/.env")

    # return ChatGoogleGenerativeAI(
    #     model=settings.GOOGLE_MODEL,
    #     google_api_key=settings.GOOGLE_API_KEY,
    #     temperature=0,
    # )
    # return ChatOpenRouter(
    #     model=settings.OPENROUTER_MODEL,
    #     api_key=settings.OPENROUTER_API_KEY,
    #     temperature=0,
    #     max_retries=2,
    # )
    return ChatGroq(
        model=settings.GROQ_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0,
    )


database_agent = create_agent(
    model=get_llm(),
    tools=employee_tools,
    system_prompt=SYSTEM_PROMPT,
    name="database_agent",
)


async def run_database_agent(query: str) -> str:
    """Ask the database agent a question and return only the details as text."""
    result = await database_agent.ainvoke({"messages": [{"role": "user", "content": query}]})
    messages = result["messages"]

    answer = messages[-1].text.strip()
    if answer:
        return answer

    # If the model gives an empty reply, show the last database result instead
    tool_outputs = [m for m in messages if isinstance(m, ToolMessage)]
    if not tool_outputs:
        return "No details found."

    data = json.loads(tool_outputs[-1].content)
    details = data.get("employee") or data.get("leave_balance") or data
    rows = details if isinstance(details, list) else [details]
    return "\n\n".join("\n".join(f"{k}: {v}" for k, v in row.items()) for row in rows)
