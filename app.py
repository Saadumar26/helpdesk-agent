import uuid

import streamlit as st

import agent
import leave_db

MANAGER_ID = 3  # demo only, asli login nahi hai
leave_db.init_db()

state = st.session_state
state.setdefault("thread", str(uuid.uuid4()))
state.setdefault("chat", [])
state.setdefault("draft", None)

st.title("HR & IT Helpdesk")
role = st.sidebar.radio("View (demo)", ["Employee", "Manager"])

if role == "Employee":
    for who, text in state.chat:
        st.chat_message(who).write(text)

    if state.draft:
        d = state.draft
        st.info(f"Draft: {d['start']} to {d['end']} ({d['reason']})")
        if st.button("Submit request"):
            _, msg = leave_db.create_request(agent.EMPLOYEE_ID, **d)
            state.chat.append(("assistant", msg))
            state.draft = None
            st.rerun()

    if text := st.chat_input("Ask about policies or apply for leave"):
        state.chat.append(("user", text))
        agent.draft.clear()
        try:
            result = agent.agent.invoke(
                {"messages": [("user", text)]},
                {"configurable": {"thread_id": state.thread}},
            )
            reply = result["messages"][-1].content
        except Exception as e:
            print(e)
            reply = "Something went wrong. Please try again."
        state.chat.append(("assistant", "Draft ready. Press Submit request to send it." if agent.draft else reply))
        state.draft = dict(agent.draft) or None
        st.rerun()

else:
    if msg := state.pop("notice", None):
        st.success(msg)
    with leave_db.connect() as con:
        rows = con.execute(
            """SELECT r.id, e.name, r.start, r.end, r.days, r.reason
               FROM leave_requests r JOIN employees e ON e.id = r.employee_id
               WHERE r.status='Pending' AND e.manager_id=?""",
            (MANAGER_ID,),
        ).fetchall()
    if not rows:
        st.write("No pending requests.")
    for rid, name, start, end, days, reason in rows:
        st.write(f"**#{rid} {name}**: {start} to {end}, {days} days. {reason}")
        approve, reject = st.columns(2)
        if approve.button("Approve", key=f"a{rid}"):
            state.notice = leave_db.decide(rid, MANAGER_ID, True)[1]
            st.rerun()
        if reject.button("Reject", key=f"r{rid}"):
            state.notice = leave_db.decide(rid, MANAGER_ID, False)[1]
            st.rerun()
