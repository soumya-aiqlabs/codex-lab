import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from app.main import app


class TaskFilterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.data_file = Path(temporary_directory.name) / "tasks.json"
        tasks = [
            {
                "id": 1,
                "title": "Write launch recap",
                "description": "Draft a product summary.",
                "status": "open",
                "priority": "high",
                "created_at": "2026-02-25T16:00:00+00:00",
                "completed_at": None,
            },
            {
                "id": 2,
                "title": "Fix login redirect",
                "description": "Resolve the launch callback.",
                "status": "done",
                "priority": "high",
                "created_at": "2026-02-20T14:30:00+00:00",
                "completed_at": "2026-02-21T09:15:00+00:00",
            },
            {
                "id": 3,
                "title": "Plan workshop agenda",
                "description": "Outline partner onboarding.",
                "status": "open",
                "priority": "medium",
                "created_at": "2026-02-27T11:45:00+00:00",
                "completed_at": None,
            },
        ]
        self.data_file.write_text(json.dumps(tasks), encoding="utf-8")
        data_patch = patch("app.store.DATA_FILE", self.data_file)
        data_patch.start()
        self.addCleanup(data_patch.stop)

    async def request(self, method, path, params=None, payload=None):
        """Exercise FastAPI directly without an HTTP client dependency."""
        body = json.dumps(payload).encode() if payload is not None else b""
        messages = []
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": path,
            "raw_path": path.encode(),
            "query_string": urlencode(params or {}).encode(),
            "root_path": "",
            "headers": [(b"content-type", b"application/json")],
            "client": ("127.0.0.1", 12345),
            "server": ("test", 80),
        }

        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        async def send(message):
            messages.append(message)

        await app(scope, receive, send)
        status = next(
            message["status"] for message in messages
            if message["type"] == "http.response.start"
        )
        response_body = b"".join(
            message.get("body", b"") for message in messages
            if message["type"] == "http.response.body"
        )
        return status, json.loads(response_body)

    async def assert_task_ids(self, params, expected):
        status, tasks = await self.request("GET", "/tasks", params)
        self.assertEqual(status, 200, tasks)
        self.assertEqual([task["id"] for task in tasks], expected)

    async def test_each_field_and_unfiltered_listing(self):
        cases = [
            ({}, [1, 2, 3]),
            ({"id": "2"}, [2]),
            ({"title": "LAUNCH"}, [1]),
            ({"description": "OnBoArDiNg"}, [3]),
            ({"status": "open"}, [1, 3]),
            ({"status": "done"}, [2]),
            ({"priority": "high"}, [1, 2]),
            ({"priority": "low"}, []),
            ({"created_at": "2026-02-25T16:00:00Z"}, [1]),
            ({"created_at": "2026-02-25T21:30:00+05:30"}, [1]),
            ({"completed_at": "2026-02-21T04:15:00-05:00"}, [2]),
            ({"completed_at": "null"}, [1, 3]),
            ({"id": "999"}, []),
        ]
        for params, expected in cases:
            with self.subTest(params=params):
                await self.assert_task_ids(params, expected)

    async def test_multiple_filters_use_and(self):
        await self.assert_task_ids({"status": "open", "priority": "high"}, [1])
        await self.assert_task_ids({"id": "1", "status": "done"}, [])
        await self.assert_task_ids(
            {
                "id": "2",
                "title": "LOGIN",
                "description": "CALLBACK",
                "status": "done",
                "priority": "high",
                "created_at": "2026-02-20T14:30:00Z",
                "completed_at": "2026-02-21T09:15:00Z",
                "q": "launch",
            },
            [2],
        )
        await self.assert_task_ids(
            {"status": "open", "completed_at": "null", "title": "WORKSHOP"}, [3]
        )

    async def test_search_matches_either_text_field_and_combines_with_filters(self):
        await self.assert_task_ids({"q": "LaUnCh"}, [1, 2])
        await self.assert_task_ids({"q": "LaUnCh", "status": "done"}, [2])
        await self.assert_task_ids({"q": "missing text"}, [])
        await self.assert_task_ids({"q": "launch", "priority": "medium"}, [])

    async def test_invalid_filters_return_422(self):
        cases = [
            {"status": "invalid"}, {"status": ""}, {"priority": "urgent"},
            {"id": "abc"}, {"id": "1.5"}, {"created_at": "yesterday"},
            {"created_at": "2026-02-25T16:00:00"},
            {"completed_at": "invalid"}, {"completed_at": "2026-02-21T09:15:00"},
            {"q": ""}, {"title": ""}, {"description": ""}, {"unknown": "value"},
        ]
        for params in cases:
            with self.subTest(params=params):
                status, _ = await self.request("GET", "/tasks", params)
                self.assertEqual(status, 422)

    async def test_filtering_does_not_modify_storage(self):
        before = self.data_file.read_bytes()
        await self.assert_task_ids({"status": "open", "priority": "high"}, [1])
        await self.assert_task_ids({"completed_at": "null"}, [1, 3])
        self.assertEqual(self.data_file.read_bytes(), before)

    async def test_created_and_completed_tasks_can_be_filtered(self):
        status, created = await self.request(
            "POST", "/tasks", payload={"title": "New launch task"}
        )
        self.assertEqual(status, 201)
        task_id = str(created["id"])
        await self.assert_task_ids(
            {"id": task_id, "status": "open", "priority": "medium"}, [created["id"]]
        )
        status, completed = await self.request("POST", f"/tasks/{task_id}/complete")
        self.assertEqual(status, 200)
        self.assertIsNotNone(completed["completed_at"])
        await self.assert_task_ids(
            {"id": task_id, "status": "done", "completed_at": completed["completed_at"]},
            [created["id"]],
        )
        await self.assert_task_ids({"id": task_id, "completed_at": "null"}, [])


if __name__ == "__main__":
    unittest.main()
