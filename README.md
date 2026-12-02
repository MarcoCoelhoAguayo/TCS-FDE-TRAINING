# Task 12 — IT Support Chatbot

This exercise combines the examples in `04_claude_anthropic`. It uses the same Claude/Voyage clients, `messages` list, `VectorIndex`, and tool loop as the notebooks.

## Run it

Your **repository-root `.env`** should contain:

```dotenv
ANTHROPIC_API_KEY=your_claude_key
VOYAGE_API_KEY=your_voyage_key
```

The app reads those keys automatically. A nonempty value in `mine/task_12/.env` overrides the root value; empty entries do not hide your root keys. Key changes are picked up on the next Streamlit rerun. Keys are never displayed in the UI.

The training repository is located automatically using its FAQ file. Both the original `TCS_FDE_Training/mine/task_12` layout and a standalone `task_12` folder beside `TCS_FDE_Training` are supported. A local `task_12/.env` overrides repository values in either layout.

From PowerShell:

```powershell
cd "C:\Users\MARCO\Desktop\TCS - CLAUDE\task_12"
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Terminal 1 — start the MCP ticket server**, like the MCP server activity:

```powershell
.\.venv\Scripts\python.exe mcp_server.py
```

It listens at `http://127.0.0.1:3001/mcp`.

**Terminal 2 — start Streamlit**, from the same folder:

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

If you are setting up a fresh checkout, first create the virtual environment with `py -3.14 -m venv .venv`. The environment already exists on this machine.

The interface is one chat screen and a small sidebar. Type a question; it loads and embeds the FAQ automatically the first time. **New conversation** clears the chat but keeps the loaded FAQ. Turn on **Allow web search** when you need current guidance. Ticket operations need the MCP server running; other questions can still be answered if it is offline.

## How it follows the lessons

| Lesson | Where it appears in this task |
| --- | --- |
| `01-Basic-Api-Call.ipynb` | `Anthropic()` and `client.messages.create()` in `app.py`; default model `claude-haiku-5-5` |
| `02-multiturnconversations.ipynb` | The `messages` list, `add_user_message`, and `add_assistant_message` |
| `04-systemprompts.ipynb` | IT support instructions passed through `system=` |
| `10_RAG/01_RAG.ipynb` | Voyage `voyage-4-lite`, `generate_embedding`, `VectorIndex`, and cosine search in `rag.py` |
| `11_Tools/01_ToolUse.ipynb` | `get_current_datetime`, its schema, server web search, and `tool_use`/`tool_result` |
| `12_MCP/02_client.ipynb` | `mcp_call`, `ClientSession`, schema conversion, and HTTP ticket calls in `app.py` |
| `12_MCP/01_Server/server.py` | `MCPServer` and two decorated ticket tools in `mcp_server.py` |

The app focuses on the lessons this task needs. Streaming, structured output, and prompt evaluation remain separate notebook exercises.

## The four RAG steps

1. **Chunking:** read `../../Docs/Assessments/Day-12/it_sector.txt`. Keep each question with its answer and heading: nine chunks.
2. **Embeddings:** call Voyage once for all chunks using `input_type="document"`.
3. **Vector store:** put the vectors and their chunks into the small **in-memory `VectorIndex` from the lesson**. This is a teaching substitute for a vector database; it does not run or persist a separate database.
4. **Semantic search:** embed the question with `input_type="query"`, find the three nearest vectors by cosine distance, and pass their text to Claude as context. The answer can cite `[FAQ-03]`; open **FAQ sources** to see what was retrieved.

The index lives in the current Streamlit session. Reloading the browser starts a new session and embeds the nine chunks again. Voyage handles embeddings and Claude handles answers; Ollama is not used in this version.

## Tools and MCP

- **Server web search:** Anthropic's `web_search_20250305` tool runs on Anthropic's servers. The sidebar toggle controls whether it is offered to Claude.
- **Client date/time:** `get_current_datetime` runs in the Streamlit Python application, using the computer's local timezone.
- **MCP `create_ticket`:** collect employee, issue, description, and optional priority, then save a ticket.
- **MCP `get_status_ticket`:** look up the actual saved ticket by ID.

The MCP server starts with `Docs/Assessments/Day-12/mcp_tool_data.json`. New tickets are stored in `.data/tickets.json`, so restarting the server preserves them. Tickets from the earlier SQLite version are read when initializing the JSON file. This is a local training demo with shared ticket data and no employee login or status-update workflow.

Try:

- “My laptop is running slowly. What should I check?”
- “What is the current date and time?”
- “Create a High priority ticket for Marco. Issue: VPN not connecting. Description: it disconnects after I sign in.”
- “What is the status of IT-102?”
- With web search enabled: “Find Microsoft's current guidance for troubleshooting Windows printing. Include the source.”

## Files and checks

Read `rag.py` first, then `app.py`, then `mcp_server.py`. `streamlit_app.py` only connects those functions to the interface. `config.py` reads paths and keys; `styles.py` holds the visual styling.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
postman mcp tools list --url http://127.0.0.1:3001/mcp --json
postman mcp tools call get_status_ticket --arg ticket_id=IT-102 --url http://127.0.0.1:3001/mcp --json
```

If a provider reports an authentication, credit, or quota error, check that provider's account. If the ticket server is offline, start Terminal 1 above. Chat input stays enabled even when a key is missing; submitting shows the missing variable name.

[Voyage embedding reference](https://docs.voyageai.com/docs/embeddings) · [Anthropic tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)
