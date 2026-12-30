from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from server import LocalStore
from backend.tickets import respond, new_ticket, change, Conflict, IMPACTS


SAMPLE = {"action": "create", "requester": "Sam Roy", "subject": "Wi-Fi unavailable",
          "category": "Network", "impact": "Several people", "description": "Wired network works."}


class DeskTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"
        self.store = LocalStore(self.path)

    def test_priority_and_default_status(self):
        for impact, priority in zip(IMPACTS, ("Low", "Medium", "High")):
            ticket = new_ticket({**SAMPLE, "impact": impact, "priority": "override"})
            self.assertEqual((ticket["priority"], ticket["status"]), (priority, "Open"))
            self.assertEqual(new_ticket({**SAMPLE, "impact": impact, "category": "Security"})["priority"], "High")

    def test_invalid_requests_are_rejected(self):
        for bad in [None, [], {}, {"action": "unrecognized"}, {**SAMPLE, "subject": "   "},
                    {**SAMPLE, "description": "x"*1001}, {**SAMPLE, "requester": 42},
                    {**SAMPLE, "impact": "other"}, {**SAMPLE, "category": "<script>"},
                    {"action": "update", "id": "missing", "status": "Resolved"}]:
            self.assertEqual(respond(bad, self.store)["code"], 400)
        self.assertFalse(self.store.all())

    def test_create_and_reopen_database(self):
        result = respond(SAMPLE, self.store)
        self.assertEqual(result["notification"], "preview")
        self.assertNotIn("Sam Roy", result["preview"])
        self.assertEqual(respond({"action":"list"}, LocalStore(self.path))["tickets"], [result["ticket"]])

    def test_status_history_and_repeated_updates(self):
        t = respond(SAMPLE, self.store)["ticket"]
        for status in ["Open", "In progress", "Resolved", "Resolved", "Open"]:
            t = respond({"action":"update", "id":t["id"], "status":status}, self.store)["ticket"]
        self.assertEqual([h["status"] for h in t["history"]], ["Open", "In progress", "Resolved", "Open"])
        self.assertEqual(respond({"action":"update", "id":t["id"], "status":"Bogus"}, self.store)["code"], 400)
        self.assertEqual(self.store.get(t["id"]), t)

    def test_concurrent_and_duplicate_writes(self):
        old = new_ticket(SAMPLE)
        self.store.save(old)
        with self.assertRaises(Conflict):
            self.store.save(old)
        self.store.save(change(old, "Resolved"), old)
        with self.assertRaises(Conflict):
            self.store.save(change(old, "In progress"), old)

    def test_notification_failure_keeps_ticket(self):
        def unavailable(message):
            raise RuntimeError("sensitive details")
        with self.assertLogs("relay") as logs:
            result = respond(SAMPLE, self.store, unavailable)
        self.assertEqual(result["notification"], "failed")
        self.assertEqual(len(self.store.all()), 1)
        self.assertIn("notification_failed", str(logs.output))
        for private in ("Sam Roy", SAMPLE["description"], "sensitive details"):
            self.assertNotIn(private, str(logs.output))

    def test_storage_failure_hides_details(self):
        with self.assertLogs("relay", level="ERROR"):
            body = respond(SAMPLE, None)
        self.assertEqual(body["code"],500)
        self.assertNotIn("AttributeError",body["error"])
