import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class RoomTest(unittest.TestCase):
    def test_round_trip(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            subprocess.Popen(
                [sys.executable, "room.py"],
                env={**os.environ, "ROOM_PORT": "0", "ROOM_DATA": directory},
                stdout=subprocess.PIPE,
                text=True,
            ) as process,
        ):
            try:
                port = process.stdout.readline().strip()
                self.assertIn("127.0.0.1", port)

                def api(path="/api", data=None):
                    body = json.dumps(data).encode() if data else None
                    request = Request(
                        port + path,
                        data=body,
                        headers={"Content-Type": "application/json"},
                    )
                    with urlopen(request, timeout=10) as response:
                        return json.load(response)

                original = api()
                state = original["state"]
                self.assertNotIn("targets", state)
                self.assertEqual(
                    sum(q["group"] == "Basics" for q in state["requirements"]), 2
                )
                state["reviews"]["test"] = "first"
                change = {"state": state, "revision": 0}
                self.assertEqual(api(data=change)["revision"], 1)
                with self.assertRaises(HTTPError) as conflict:
                    api(data=change)
                self.assertEqual(conflict.exception.code, 409)
                state["reviews"]["test"] = "second"
                api(data={"state": state, "revision": 1})
                self.assertEqual(api()["state"]["reviews"]["test"], "second")
                self.assertEqual(api("/history/1")["state"]["reviews"]["test"], "first")
                if original["lines"]:
                    take = original["lines"][0]["takes"][0]
                    saved = api("/favorite", {"id": take["id"]})["saved"]
                    audio = (Path(directory) / "favorites" / saved).read_bytes()
                    with urlopen(
                        Request(port + take["url"], headers={"Range": "bytes=0-9"}),
                        timeout=5,
                    ) as response:
                        self.assertEqual(response.read(), audio[:10])
            finally:
                process.terminate()
