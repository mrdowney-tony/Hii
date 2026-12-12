"""Automated tests for Havells DigiTap Web API & WebSocket."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from starlette.testclient import TestClient

from digitap.storage import ConfigStore
from web.server import create_app


class TestDigiTapWeb(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.store = ConfigStore(Path(self.tmp.name) / "web_test.json")
        self.app = create_app(self.store)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_pages_health_and_auth_flow(self) -> None:
        with TestClient(self.app) as client:
            r_home = client.get("/")
            self.assertEqual(r_home.status_code, 200)
            self.assertIn("Havells DigiTap Web", r_home.text)

            r_health = client.get("/health")
            self.assertEqual(r_health.status_code, 200)
            self.assertEqual(r_health.json()["status"], "ok")

            # Invalid email rejected
            bad = client.post("/api/auth/login", json={"email": "not-an-email", "region": "India"})
            self.assertEqual(bad.status_code, 400)

            # Valid email login
            ok = client.post("/api/auth/login", json={"email": "anindita@example.com", "region": "India"})
            self.assertEqual(ok.status_code, 200)
            data = ok.json()["state"]
            self.assertTrue(data["session"]["logged_in"])
            self.assertEqual(data["session"]["email"], "anindita@example.com")

            # Control Bedroom light 1 (color + white + timer)
            ctrl_c = client.post(
                "/api/devices/demo-bedroom-1/control",
                json={"action": "color", "hue": 120, "saturation": 95, "brightness": 75},
            )
            self.assertEqual(ctrl_c.status_code, 200)
            dev = next(d for d in ctrl_c.json()["state"]["devices"] if d["id"] == "demo-bedroom-1")
            self.assertEqual(dev["mode"], "colour")
            self.assertEqual(dev["brightness"], 75)

            ctrl_w = client.post(
                "/api/devices/demo-bedroom-1/control",
                json={"action": "white", "brightness": 84, "color_temp": 94},
            )
            self.assertEqual(ctrl_w.status_code, 200)
            dev2 = next(d for d in ctrl_w.json()["state"]["devices"] if d["id"] == "demo-bedroom-1")
            self.assertEqual(dev2["mode"], "white")
            self.assertEqual(dev2["color_temp"], 94)

            # Add device & create scene & run scene
            add_res = client.post(
                "/api/devices",
                json={"name": "Living Room Bulb", "room": "Living Room", "brand": "Havells"},
            )
            self.assertEqual(add_res.status_code, 200)
            new_id = add_res.json()["device"]["id"]

            sc_res = client.post(
                "/api/scenes",
                json={
                    "name": "Movie Night",
                    "kind": "tap_to_run",
                    "tasks": [{"device_id": new_id, "device_name": "Living Room Bulb", "power": True, "mode": "colour", "brightness": 40, "hue": 260}],
                },
            )
            self.assertEqual(sc_res.status_code, 200)
            sid = sc_res.json()["scene"]["id"]

            run_res = client.post(f"/api/scenes/{sid}/run")
            self.assertEqual(run_res.status_code, 200)
            self.assertEqual(run_res.json()["executed"], 1)

            # WebSocket live state stream
            with client.websocket_connect("/ws") as ws:
                msg = ws.receive_json()
                self.assertEqual(msg["type"], "state")
                self.assertEqual(msg["data"]["session"]["email"], "anindita@example.com")

            # Logout
            lo = client.post("/api/auth/logout")
            self.assertEqual(lo.status_code, 200)
            self.assertFalse(lo.json()["state"]["session"]["logged_in"])


if __name__ == "__main__":
    unittest.main()
