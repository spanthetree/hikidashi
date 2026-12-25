"""The MCP endpoint and its stdio bridge (#54): one person's library, read-only."""

import dataclasses
import importlib.util
import io
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from unittest import mock

from app import accounts
from app.db import open_db
from app.mcp.__main__ import Bridge, main, serve
from app.places import worker
from app.places.geocoder import Located
from app.recipes import service as recipes
from tests import test_api
from tests.seed import CARBONARA

HAS_MCP = test_api.HAS_WEB and importlib.util.find_spec("mcp")
TOOLS = {
    "search_saves",
    "get_save",
    "list_recipes",
    "list_places",
    "list_tags",
    "list_collections",
}
NEW = "2026-07-28"
DELI = "Mabel's Deli — 118 Water St, New York, NY 10005"
CAFE = "Cafe Kitsune, Tokyo"


def setUpModule():
    test_api.setUpModule()


def rpc(method, params=None, msg_id=1):
    return {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}}


@unittest.skipUnless(HAS_MCP, "the web dependencies or the MCP SDK are not installed")
class McpCase(test_api.SignInCase):
    """Alice's SHARED is a carbonara with a transcript, and names two places."""

    def setUp(self):
        from fastapi.testclient import TestClient

        super().setUp()
        self.claim()
        self.anon = TestClient(self.main.app)  # no cookie
        conn = open_db(self.settings.db_path)
        recipes.register(conn)
        recipes.set_model(conn, "SHARED", CARBONARA)
        conn.execute(
            """UPDATE item SET transcript = 'Crack three eggs into the pecorino.',
                 primary_tag = 'Food', caption = ? WHERE shortcode = 'SHARED'""",
            (f"pasta night \U0001f4cd{DELI} \U0001f4cd{CAFE}",),
        )
        worker.read_all(conn)
        worker.store(conn, DELI, Located(40.72, -73.99, "Mabel's", "restaurant", 1.0, "q"))
        worker.store(conn, CAFE, Located(35.66, 139.71, "Kitsune", "cafe", 1.0, "q"))
        worker.store(conn, "Osaka", Located(34.69, 135.50, "Osaka, Japan", "city", 1.0, "q"))
        conn.close()
        self.alice = self.token("alice", "read:library")
        self.bobs = self.token("bob", "read:library")

    def token(self, username, *scopes, kind="api"):
        conn = open_db(self.settings.db_path)
        user = accounts.by_name(conn, username)
        assert user is not None
        if kind == "worker":
            token, _ = accounts.make_worker_token(conn, user, "desktop")
        else:
            token, _ = accounts.make_token(conn, user, "assistant", scopes)
        conn.close()
        return token

    def post(self, msg, token=None, **headers):
        headers = {"Accept": "application/json, text/event-stream", **headers}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return self.anon.post("/mcp", json=msg, headers=headers)

    def call(self, name, args=None, token=None):
        """The tool's result, as a client on the handshake protocol gets it."""
        msg = rpc("tools/call", {"name": name, "arguments": args or {}})
        r = self.post(msg, token or self.alice, **{"MCP-Protocol-Version": "2025-11-25"})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["result"]

    def ask(self, name, args=None, token=None):
        result = self.call(name, args, token)
        self.assertFalse(result.get("isError"), result)
        return json.loads(result["content"][0]["text"])

    def error(self, name, args=None, token=None):
        result = self.call(name, args, token)
        self.assertTrue(result.get("isError"), result)
        return result["content"][0]["text"]


class TestProtocol(McpCase):
    def test_with_a_handshake(self):
        r = self.post(
            rpc(
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "t", "version": "1"},
                },
            ),
            self.alice,
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(r.json()["result"]["serverInfo"]["name"], "hikidashi")
        self.assertNotIn("mcp-session-id", r.headers)

    def test_without_one(self):
        meta = {
            "io.modelcontextprotocol/protocolVersion": NEW,
            "io.modelcontextprotocol/clientInfo": {"name": "t", "version": "1"},
            "io.modelcontextprotocol/clientCapabilities": {},
        }
        headers = {"MCP-Protocol-Version": NEW, "Mcp-Method": "tools/list"}
        r = self.post(rpc("tools/list", {"_meta": meta}), self.alice, **headers)
        self.assertEqual(r.status_code, 200, r.text)
        tools = r.json()["result"]["tools"]
        self.assertEqual({t["name"] for t in tools}, TOOLS)
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))

    def test_there_are_no_sessions_to_open_or_close(self):
        headers = {"Authorization": f"Bearer {self.alice}", "Accept": "text/event-stream"}
        for method in ("GET", "DELETE"):
            self.assertEqual(self.anon.request(method, "/mcp", headers=headers).status_code, 405)

    def test_without_the_sdk_it_says_so(self):
        with mock.patch("app.api.mcp.importlib.util.find_spec", return_value=None):
            r = self.post(rpc("tools/list"), self.alice)
        self.assertEqual(r.status_code, 501)


class TestWhose(McpCase):
    """The token says whose library it is, and nothing gets past it."""

    def test_one_persons_token_never_reaches_anothers(self):
        def codes(token):
            return {s["shortcode"] for s in self.ask("search_saves", {"query": ""}, token)["saves"]}

        self.assertEqual(codes(self.alice), {"SHARED", "ALICE1"})
        self.assertEqual(codes(self.bobs), {"SHARED", "BOBBY1"})
        self.assertEqual(self.ask("search_saves", {"query": "brake pads"}, self.bobs)["saves"], [])
        self.assertIn(
            "No reel with that shortcode", self.error("get_save", {"shortcode": "BOBBY1"})
        )
        self.assertEqual(
            self.ask("list_collections", token=self.bobs), [{"name": "Food", "count": 1}]
        )
        self.assertEqual(self.ask("get_save", {"shortcode": "SHARED"})["collections"], [])

    def test_a_bad_expired_or_missing_token_is_a_401(self):
        conn = open_db(self.settings.db_path)
        conn.execute(
            "UPDATE api_token SET expires_at = ? WHERE user_id = 2", (int(time.time()) - 1,)
        )
        conn.close()
        for token in (None, "hk_api_nonsense", self.bobs, self.token("alice", kind="worker")):
            r = self.post(rpc("tools/list"), token)
            self.assertEqual(r.status_code, 401, token)
            self.assertIn("Bearer", r.headers["www-authenticate"])

    def test_it_needs_read_library(self):
        r = self.post(rpc("tools/list"), self.token("alice", "read:admin"))
        self.assertEqual(r.status_code, 403)
        self.assertIn('scope="read:library"', r.headers["www-authenticate"])
        # write includes read, as everywhere.
        r = self.post(rpc("tools/list"), self.token("alice", "write:library"))
        self.assertEqual(r.status_code, 200, r.text)

    def test_another_site_cannot_ask(self):
        r = self.post(rpc("tools/list"), self.alice, Origin="https://evil.example")
        self.assertEqual(r.status_code, 403)

    def test_without_accounts_it_is_the_owners(self):
        with mock.patch.object(
            self.main, "settings", dataclasses.replace(self.settings, auth="none")
        ):
            r = self.post(
                rpc("tools/call", {"name": "list_collections", "arguments": {}}),
                **{"MCP-Protocol-Version": "2025-11-25"},
            )
        self.assertEqual(
            json.loads(r.json()["result"]["content"][0]["text"]), [{"name": "Cars", "count": 1}]
        )


class TestTools(McpCase):
    def test_search_says_what_matched(self):
        found = self.ask("search_saves", {"query": "pecorino"})
        self.assertEqual(found["total"], 1)
        [save] = found["saves"]
        self.assertEqual(save["shortcode"], "SHARED")
        self.assertEqual(save["tag"], "Food")
        self.assertTrue(save["permalink"].endswith("/reel/SHARED/"))
        self.assertEqual(save["matched"]["in"], "transcript")
        self.assertIn("pecorino", save["matched"]["text"])

    def test_search_narrows_and_stops_at_its_limit(self):
        def codes(**args):
            found = self.ask("search_saves", {"query": "", **args})
            return found["total"], [s["shortcode"] for s in found["saves"]]

        self.assertEqual(codes(collection="Cars"), (1, ["ALICE1"]))
        self.assertEqual(codes(tag="Food"), (1, ["SHARED"]))
        self.assertEqual(codes(limit=1), (2, ["SHARED"]))
        self.assertIn(
            "less than or equal to 100", self.error("search_saves", {"query": "", "limit": 101})
        )

    def test_a_save_is_short_until_asked_for_its_texts(self):
        save = self.ask("get_save", {"shortcode": "SHARED"})
        self.assertNotIn("transcript", save)
        self.assertEqual(save["text_lengths"]["transcript"], 35)
        self.assertEqual(save["recipe"]["title"], "Carbonara")
        self.assertEqual(
            save["recipe"]["ingredients"][0], {"item": "spaghetti", "quantity": "200", "unit": "g"}
        )
        self.assertEqual(len(save["places"]), 2)
        save = self.ask("get_save", {"shortcode": "SHARED", "include": ["transcript"]})
        self.assertEqual(save["transcript"], "Crack three eggs into the pecorino.")
        self.assertNotIn("caption", save)

    def test_recipes_by_ingredient_and_time(self):
        def total(**args):
            return self.ask("list_recipes", args)["total"]

        [recipe] = self.ask("list_recipes")["recipes"]
        self.assertEqual((recipe["title"], recipe["time_minutes"]), ("Carbonara", 20))
        self.assertEqual(total(include_ingredient=["Dairy", "spaghetti"]), 1)
        self.assertEqual(total(exclude_ingredient=["Eggs"]), 0)
        self.assertEqual(total(max_minutes=20), 1)
        self.assertEqual(total(max_minutes=19), 0)

    def test_a_recipe_its_owner_hid_is_not_one(self):
        r = self.client.put(
            "/api/items/SHARED/recipe",
            json={"title": "Carbonara", "ingredients": [], "steps": [], "hidden": True},
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.ask("list_recipes")["total"], 0)
        self.assertIsNone(self.ask("get_save", {"shortcode": "SHARED"})["recipe"])

    def test_places_nearest_first(self):
        found = self.ask("list_places", {"near": "Osaka"})
        self.assertEqual(found["near"], "Osaka, Japan")
        self.assertEqual([p["place"] for p in found["places"]], [CAFE, DELI])
        self.assertAlmostEqual(found["places"][0]["distance_km"], 395, delta=10)
        self.assertEqual(self.ask("list_places", {"tag": "Travel"})["total"], 0)
        self.assertIn("No geocoder is set up", self.error("list_places", {"near": "Nowhere"}))

    def test_tags_in_use(self):
        r = self.client.put("/api/items/SHARED/tag", json={"name": "Food"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn({"name": "Food", "count": 1}, self.ask("list_tags"))
        self.assertTrue(all(t["count"] for t in self.ask("list_tags")))


@unittest.skipUnless(HAS_MCP, "the web dependencies or the MCP SDK are not installed")
class TestMatched(unittest.TestCase):
    def test_the_text_with_most_of_the_words(self):
        from app.api.mcp_tools import matched

        texts = {"caption": "miso", "transcript": "x " * 200 + "miso ramen here", "ocr_text": None}
        got = matched(texts, "miso ramen")
        assert got is not None
        self.assertEqual(got["in"], "transcript")
        self.assertTrue(got["text"].startswith("…"))
        self.assertTrue(got["text"].endswith("miso ramen here"))
        self.assertIsNone(matched(texts, "carburettor"))


class TestBridge(unittest.TestCase):
    """`hikidashi mcp`, against a server that says what it is told to."""

    def setUp(self):
        self.replies: list[tuple[int, Any]] = [(200, {"jsonrpc": "2.0", "id": 1, "result": {}})]
        self.seen: list[tuple[str, dict[str, str], str]] = []
        case = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                case.seen.append((self.path, dict(self.headers), body.decode()))
                code, reply = case.replies.pop(0)
                self.send_response(code)
                self.end_headers()
                if reply is not None:
                    self.wfile.write(json.dumps(reply).encode())

            def log_message(self, *args):
                pass

        self.http = HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.http.server_port}"

    def run_lines(self, *msgs, token="hk_api_x"):
        out = io.StringIO()
        lines = [m if isinstance(m, str) else json.dumps(m, ensure_ascii=False) for m in msgs]
        serve(Bridge(self.url + "/", token), lines, out)
        return [json.loads(line) for line in out.getvalue().splitlines()]

    def test_a_message_goes_through_as_it_came(self):
        msg = rpc("tools/call", {"name": "get_save", "arguments": {"shortcode": "日本"}})
        self.assertEqual(self.run_lines(msg), [{"jsonrpc": "2.0", "id": 1, "result": {}}])
        [(path, headers, body)] = self.seen
        self.assertEqual((path, json.loads(body)), ("/mcp", msg))
        headers = {k.lower(): v for k, v in headers.items()}
        self.assertEqual(headers["authorization"], "Bearer hk_api_x")
        self.assertEqual(headers["mcp-method"], "tools/call")
        self.assertEqual(headers["mcp-name"], "get_save")

    def test_the_agreed_version_is_sent_from_then_on(self):
        settled = {"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-06-18"}}
        self.replies = [(200, settled), (202, None), (200, settled)]
        note = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        out = self.run_lines(rpc("initialize"), note, rpc("tools/list"))
        self.assertEqual(len(out), 2, "a notification has no answer")
        versions = [
            {k.lower(): v for k, v in h.items()}.get("mcp-protocol-version")
            for _, h, _ in self.seen
        ]
        self.assertEqual(versions, [None, "2025-06-18", "2025-06-18"])

    def test_a_refusal_is_an_error_with_the_servers_words(self):
        self.replies = [(401, {"detail": "That token has expired."}), (502, None)]
        refused, down = self.run_lines(rpc("tools/list", msg_id=7), rpc("tools/list", msg_id=8))
        self.assertEqual(refused["id"], 7)
        self.assertIn("401: That token has expired.", refused["error"]["message"])
        self.assertIn("HIKIDASHI_API_TOKEN", refused["error"]["message"])
        self.assertTrue(down["error"]["message"].startswith("502"))

    def test_no_server_and_no_json(self):
        self.http.shutdown()
        self.http.server_close()
        bad, gone = self.run_lines("not json", rpc("tools/list"))
        self.assertEqual(bad["error"]["code"], -32700)
        self.assertIn(f"No answer from Hikidashi at {self.url}/mcp", gone["error"]["message"])

    def test_the_command_takes_its_token_from_the_environment(self):
        out = io.StringIO()
        with (
            mock.patch("sys.stdin", io.StringIO(json.dumps(rpc("tools/list")) + "\n")),
            mock.patch("sys.stdout", out),
            mock.patch.dict("os.environ", HIKIDASHI_API_TOKEN="hk_api_env"),
        ):
            self.assertEqual(main(["--server", self.url]), 0)
        self.assertEqual(self.seen[0][1]["Authorization"], "Bearer hk_api_env")
        self.assertEqual(json.loads(out.getvalue())["id"], 1)


if __name__ == "__main__":
    unittest.main()
