"""Small checks for the learning steps and the disabled-input regression."""

import unittest
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from app import get_current_datetime, run_conversation
from config import KNOWLEDGE_FILE, TASK_DIR, load_settings
from rag import VectorIndex, build_index, chunk_by_question, retrieve


class RAGTests(unittest.TestCase):
    def test_one_complete_chunk_per_faq(self):
        chunks = chunk_by_question(KNOWLEDGE_FILE.read_text(encoding="utf-8"))
        self.assertEqual(len(chunks), 9)
        self.assertIn("paper jams", chunks[6]["content"])
        self.assertEqual(chunks[6]["id"], "FAQ-07")

    def test_cosine_search_and_dimension_validation(self):
        store = VectorIndex()
        store.add_documents([{"content": "network"}, {"content": "printer"}], [[1, 0], [0, 1]])
        self.assertEqual(store.search([0, 1], 1)[0][0]["content"], "printer")
        self.assertEqual(store.search([0, 1], 1)[0][1], 0)
        with self.assertRaises(ValueError):
            store.search([0, 1, 2])

    def test_voyage_distinguishes_documents_and_queries(self):
        with patch("rag.generate_embedding", side_effect=[[[1, 0]], [1, 0]]) as embed:
            store = build_index("## VPN\nQ: How?\nA: Install the VPN client.", "test-key")
            result = retrieve("VPN setup?", store, "test-key")
        self.assertEqual(embed.call_args_list[0].args[-1], "document")
        self.assertEqual(embed.call_args_list[1].args[-1], "query")
        self.assertEqual(result[0][0]["topic"], "VPN")


class ConfigurationTests(unittest.TestCase):
    def test_blank_task_key_does_not_hide_root_keys(self):
        with patch("config.dotenv_values", side_effect=[
            {"ANTHROPIC_API_KEY": "test-claude", "VOYAGE_API_KEY": "test-voyage"},
            {"ANTHROPIC_API_KEY": "", "VOYAGE_API_KEY": " "},
        ]), patch.dict("os.environ", {}, clear=True):
            settings = load_settings()
        self.assertEqual(settings["ANTHROPIC_API_KEY"], "test-claude")
        self.assertEqual(settings["VOYAGE_API_KEY"], "test-voyage")

    def test_chat_input_stays_enabled_with_missing_keys(self):
        from streamlit.testing.v1 import AppTest
        settings = {"CLAUDE_MODEL": "test-model", "VOYAGE_MODEL": "test-voyage",
                    "MCP_SERVER_URL": "http://127.0.0.1:3001/mcp"}
        with patch("config.load_settings", return_value=settings):
            ui = AppTest.from_file(str(TASK_DIR / "streamlit_app.py")).run()
            self.assertFalse(ui.exception)
            self.assertFalse(ui.chat_input[0].disabled)
            ui.chat_input[0].set_value("My printer is not working").run()
        self.assertFalse(ui.exception)
        self.assertTrue(any("ANTHROPIC_API_KEY" in error.value for error in ui.error))


class ConversationTests(unittest.IsolatedAsyncioTestCase):
    async def test_mcp_ticket_creation_and_lookup_use_persistent_records(self):
        from mcp import Client
        import mcp_server
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(mcp_server, "DATA_DIR", Path(folder)), \
                 patch.object(mcp_server, "TICKET_FILE", Path(folder) / "tickets.json"):
                async with Client(mcp_server.mcp) as client:
                    created = await client.call_tool("create_ticket", {
                        "employee": "Training test", "issue": "VPN",
                        "description": "Cannot sign in", "priority": "High",
                    })
                    self.assertFalse(created.is_error)
                    ticket = json.loads(created.content[0].text)
                    saved = await client.call_tool("get_status_ticket", {"ticket_id": ticket["ticket_id"]})
                    self.assertFalse(saved.is_error)
                    self.assertEqual(json.loads(saved.content[0].text)["status"], "Open")
                    self.assertEqual(mcp_server.load_tickets()[-1]["employee"], "Training test")

    async def test_tool_result_is_sent_back_before_claude_answers(self):
        tool = SimpleNamespace(type="tool_use", id="clock-1", name="get_current_datetime", input={})
        tool.model_dump = lambda **kwargs: {"type": "tool_use", "id": tool.id, "name": tool.name, "input": {}}
        text = SimpleNamespace(type="text", text="The local clock was checked.")
        text.model_dump = lambda **kwargs: {"type": "text", "text": text.text}
        client = MagicMock()
        client.messages.create.side_effect = [
            SimpleNamespace(content=[tool], stop_reason="tool_use"),
            SimpleNamespace(content=[text], stop_reason="end_turn"),
        ]
        messages = [{"role": "user", "content": "What time is it?"}]
        settings = {"ANTHROPIC_API_KEY": "test", "CLAUDE_MODEL": "test", "MCP_SERVER_URL": "test"}
        with patch("app.Anthropic") as constructor, patch("app.get_mcp_tools", new=AsyncMock(return_value=[])):
            constructor.return_value.__enter__.return_value = client
            answer, activity = await run_conversation(messages, "", settings)
        self.assertEqual(answer, text.text)
        self.assertEqual(messages[2]["content"][0]["tool_use_id"], "clock-1")
        self.assertFalse(messages[2]["content"][0]["is_error"])
        self.assertEqual(activity[0]["tool"], "get_current_datetime")
        self.assertTrue(get_current_datetime("%Y-%m-%d"))


if __name__ == "__main__":
    unittest.main()
