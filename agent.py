from datetime import date

from langchain.agents import create_agent
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

import leave_db
from rag import db, llm

EMPLOYEE_ID = 1  # login ki jagah; model isay badal nahi sakta
draft = {}


@tool
def search_policy(query: str) -> str:
    """Search company HR and IT policies."""
    return "\n\n".join(d.page_content for d in db.similarity_search(query, k=4))


@tool
def draft_leave(start: str, end: str, reason: str) -> str:
    """Prepare an annual leave draft. Dates must be YYYY-MM-DD. Does not submit."""
    try:
        s, e = date.fromisoformat(start), date.fromisoformat(end)
    except ValueError:
        return "Invalid date format."
    draft.update(start=s, end=e, reason=reason)
    return (f"Draft: {s} to {e}, reason: {reason}. "
            "Ask the user to type 'yes' to submit. It is NOT submitted yet.")


@tool
def my_requests() -> str:
    """List the current employee's leave requests and their status."""
    with leave_db.connect() as con:
        rows = con.execute("SELECT id,start,end,status FROM leave_requests "
                           "WHERE employee_id=?", (EMPLOYEE_ID,)).fetchall()
    return str(rows) if rows else "No leave requests."


PROMPT = f"""You are an HR and IT helpdesk assistant.
Today is {date.today():%A, %Y-%m-%d}.
- For policy questions, always call search_policy. State only what it returns,
  include all conditions, and answer in 1 to 3 sentences. If it does not cover
  the question, say: "I could not find this in the company policies."
- For leave, ask for any missing dates or reason, then call draft_leave.
  Never guess them. Accept any reason the user gives, even a short one like personal work.
- You cannot approve requests. A manager must do that."""

agent = create_agent(llm, [search_policy, draft_leave, my_requests],
                     system_prompt=PROMPT, checkpointer=InMemorySaver())

if __name__ == "__main__":
    leave_db.init_db()
    config = {"configurable": {"thread_id": "cli"}}
    print("Type 'exit' to quit.")
    while True:
        text = input("\nYou: ").strip()
        if text.lower() == "exit":
            break
        if not text:
            continue
        if text.lower() == "yes" and draft:
            ok, msg = leave_db.create_request(EMPLOYEE_ID, **draft)
            draft.clear()
            print("System:", msg)
            continue
        draft.clear()
        result = agent.invoke({"messages": [("user", text)]}, config)
        print("Agent:", result["messages"][-1].content)
