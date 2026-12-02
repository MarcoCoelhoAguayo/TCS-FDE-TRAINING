"""Two HTTP MCP tools, following the server activity in 04_claude_anthropic/12_MCP."""

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from config import REPO_DIR, TASK_DIR

mcp = MCPServer("IT Support Tickets", version="1.0.0", log_level="WARNING")
DATA_DIR = Path(os.getenv("TASK_DATA_DIR", str(TASK_DIR / ".data")))
TICKET_FILE = DATA_DIR / "tickets.json"
ticket_lock = Lock()


def load_tickets():
    if TICKET_FILE.exists():
        return json.loads(TICKET_FILE.read_text(encoding="utf-8"))
    # Keep any tickets already created with the earlier version of this activity.
    old_db = DATA_DIR / "tickets.sqlite3"
    if old_db.exists():
        db = sqlite3.connect(old_db)
        try:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT * FROM tickets").fetchall()
            return [{"ticket_id": f"IT-{row['id']}", **{key: row[key] for key in
                     ("employee", "issue", "description", "priority", "status", "created_at")}} for row in rows]
        finally:
            db.close()
    seed_file = REPO_DIR / "Docs/Assessments/Day-12/mcp_tool_data.json"
    return json.loads(seed_file.read_text(encoding="utf-8-sig"))


@mcp.tool()
def create_ticket(employee: str, issue: str, description: str,
                  priority: Literal["Low", "Medium", "High", "Critical"] = "Medium") -> dict:
    """Create an IT ticket when requested. Require employee name, issue title, and description."""
    if not all(value.strip() for value in (employee, issue, description)):
        raise ToolError("Employee, issue, and description cannot be empty.")
    with ticket_lock:
        tickets = load_tickets()
        number = max((int(ticket["ticket_id"].split("-")[1]) for ticket in tickets), default=100) + 1
        ticket = {"ticket_id": f"IT-{number}", "employee": employee.strip(), "issue": issue.strip(),
                  "description": description.strip(), "priority": priority, "status": "Open",
                  "created_at": datetime.now().astimezone().isoformat()}
        tickets.append(ticket)
        TICKET_FILE.parent.mkdir(parents=True, exist_ok=True)
        temp_file = TICKET_FILE.with_suffix(".tmp")
        temp_file.write_text(json.dumps(tickets, indent=2), encoding="utf-8")
        temp_file.replace(TICKET_FILE)
    return ticket


@mcp.tool()
def get_status_ticket(ticket_id: str) -> dict:
    """Find an IT ticket by its ID, such as IT-102, and return its actual saved status."""
    with ticket_lock:
        for ticket in load_tickets():
            if ticket["ticket_id"] == ticket_id.strip().upper():
                return {"found": True, **ticket}
    return {"found": False, "ticket_id": ticket_id, "message": "Ticket not found."}


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=3001)
