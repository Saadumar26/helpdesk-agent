# HR & IT Helpdesk Agent

A helpdesk assistant that answers company policy questions from documents and prepares leave requests that a manager must approve.

All company data here is fictional ("Nimbus Foods").

## Features

- Policy answers grounded in PDF documents (RAG), with a fixed reply when no rule is found
- Leave drafts from chat; nothing is saved until the user confirms
- Manager view to approve or reject requests
- Business rules enforced in code: probation, 14-day notice, overlapping dates, annual limit, no self-approval

## Architecture

```mermaid
flowchart LR
    E[Employee] --> UI[Streamlit app]
    UI --> A[Agent<br/>LangChain + LangGraph]
    A --> S[search_policy] --> C[(Chroma)]
    P[Policy PDFs] -->|ingest.py| C
    A --> D[draft_leave]
    D -->|user presses Submit| R[Leave rules<br/>leave_db.py]
    R --> DB[(SQLite)]
    M[Manager view] --> R
```

The model can search policies, list requests and prepare a draft. It has no tool that submits or approves a request.

## Tech stack

Python, LangChain, LangGraph, Groq (`openai/gpt-oss-20b`), Chroma, `all-MiniLM-L6-v2` embeddings, SQLite, Streamlit

## Setup (Windows)

```powershell
git clone https://github.com/Saadumar26/helpdesk-agent.git
cd helpdesk-agent
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file with your Groq API key:

```
GROQ_API_KEY=your_key_here
```

Then build the index and start the app:

```powershell
python ingest.py
streamlit run app.py
```

## Testing

```powershell
python test_leave.py       # 8 checks on leave and approval rules
python eval/run_eval.py    # 16 policy and refusal questions
```

### Evaluation results

The final run of the RAG pipeline (`rag.py`) passed 16/16 on manual review.

The first run failed one question: the right text was retrieved for "I lost my laptop", but the model said it could not find a rule. Loosening the prompt fixed that but made the model invent steps, and one answer dropped a deadline. A stricter grounding prompt fixed both.

**Read this score with care.** The prompt was tuned on these same questions, the set is small, and the wording is close to the documents. The evaluation covers `rag.py`, not the full agent conversation.

## Limitations

- No real login: the employee and manager are fixed demo users, and anyone can open the manager view
- Public holidays are not handled; weekends are Saturday and Sunday
- Sick leave requests and IT tickets are not implemented
- Leave limits are written in code and are not read from the policy document
- Chat memory is lost when the app restarts

## Next steps

- Evaluate on unseen, differently worded questions
- Add tracing for latency and token use
- Add authentication