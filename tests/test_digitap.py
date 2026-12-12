"""Automated tests for Havells DigiTap Desktop."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from digitap.backend import DigiTapBackend
from digitap.models import (
    SceneItem,
    SceneTask,
    color_name_from_hsv,
    format_tuya_colour_v2,
    hsv_to_rgb,
    parse_tuya_colour,
    temp_pct_to_rgb,
)
from digitap.storage import ConfigStore
from digitap.ui.main_window import MainWindow


class TestColorAndModels(unittest.TestCase):
    def test_hsv_and_tuya_colour_roundtrip(self) -> None:
        encoded = format_tuya_colour_v2(120, 80, 90)
        h, s, v = parse_tuya_colour(encoded)
        self.assertEqual((h, s, v), (120.0, 80.0, 90.0))

        # Legacy 12-char hex format: h=0x00f0 (240), s=0x03e8 (1000->100%), v=0x01f4 (500->50%)
        lh, ls, lv = parse_tuya_colour("00f003e801f4")
        self.assertEqual((lh, ls, lv), (240.0, 100.0, 50.0))

    def test_color_names_and_temp(self) -> None:
        self.assertEqual(color_name_from_hsv(0, 100), "Red")
        self.assertEqual(color_name_from_hsv(240, 100), "Blue")
        self.assertEqual(color_name_from_hsv(120, 5), "Pure White")
        self.assertEqual(hsv_to_rgb(0, 100, 100), (255, 0, 0))
        warm = temp_pct_to_rgb(0)
        cool = temp_pct_to_rgb(100)
        self.assertGreater(warm[0], warm[2])
        self.assertGreater(cool[2], cool[0])


class TestStorageAndBackend(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = Path(self.tmp.name) / "config.json"
        self.store = ConfigStore(self.cfg)
        self.backend = DigiTapBackend(self.store)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_email_login_validation_and_persistence(self) -> None:
        ok, _ = self.backend.login_with_email("invalid-email", "India")
        self.assertFalse(ok)

        ok, msg = self.backend.login_with_email("anindita@example.com", "India", user_code="in12345")
        self.assertTrue(ok, msg)
        self.assertTrue(self.cfg.exists())

        reloaded = ConfigStore(self.cfg)
        self.assertTrue(reloaded.session.logged_in)
        self.assertEqual(reloaded.session.email, "anindita@example.com")
        self.assertEqual(reloaded.session.user_code, "in12345")

    def test_light_controls_and_dp_conversion(self) -> None:
        self.backend.login_with_email("user@example.com", "India")
        dev = self.backend.store.devices[0]

        self.backend.set_white(dev.id, brightness=84, color_temp=94)
        self.assertTrue(dev.power)
        self.assertEqual(dev.mode, "white")
        self.assertEqual(dev.brightness, 84)
        self.assertEqual(dev.color_temp, 94)

        self.backend.set_color(dev.id, hue=0.0, saturation=100.0, brightness=100)
        self.assertEqual(dev.mode, "colour")
        self.assertEqual(dev.brightness, 100)

        self.backend.set_power(dev.id, False)
        self.assertFalse(dev.power)

        converted = self.backend._build_light_from_dp_status(
            dev_id="abc123",
            name="Havells Bulb",
            category="dj",
            product_name="Smart Bulb",
            online=True,
            ip="192.168.1.20",
            local_key="1234567890abcdef",
            status={
                "switch_led": True,
                "work_mode": "white",
                "bright_value_v2": 840,
                "temp_value_v2": 940,
                "countdown_1": 30,
            },
            source="tuya_sharing",
        )
        self.assertTrue(converted.power)
        self.assertEqual(converted.brightness, 84)
        self.assertEqual(converted.color_temp, 94)
        self.assertEqual(converted.timer_seconds, 30)

    def test_timer_and_automation_tick(self) -> None:
        dev = self.backend.store.devices[0]
        self.backend.set_power(dev.id, True)
        self.backend.set_timer(dev.id, 1)
        events = self.backend.tick_timers_and_automations(datetime(2026, 12, 12, 10, 0))
        self.assertFalse(dev.power)
        self.assertEqual(dev.timer_seconds, 0)
        self.assertTrue(any("Timer completed" in e for e in events))

        auto = SceneItem(
            name="Evening Auto",
            kind="automation",
            enabled=True,
            schedule_time="19:45",
            tasks=[SceneTask(device_id=dev.id, device_name=dev.name, power=True, mode="colour", brightness=90, hue=200)],
        )
        self.backend.add_scene(auto)
        t = datetime(2026, 12, 12, 19, 45)
        events1 = self.backend.tick_timers_and_automations(t)
        events2 = self.backend.tick_timers_and_automations(t)
        self.assertEqual(len(events1), 1)
        self.assertEqual(len(events2), 0)  # Should not double-trigger same minute
        self.assertTrue(dev.power)
        self.assertEqual(dev.mode, "colour")
        self.assertEqual(dev.brightness, 90)


class TestPyQt6UI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_full_ui_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ConfigStore(Path(tmp) / "ui_config.json")
            backend = DigiTapBackend(store)
            win = MainWindow(backend)
            win.show()

            # Starts on LoginView
            self.assertIs(win.root_stack.currentWidget(), win.login_view)
            win.login_view.email_input.setText("havells.user@example.com")
            win.login_view.email_login_btn.click()

            # Transitions to authenticated shell & HomeView
            self.assertIs(win.root_stack.currentWidget(), win.shell_widget)
            self.assertEqual(win.page_stack.currentIndex(), 0)

            # Open Bedroom light 1 studio
            win._open_device_control("demo-bedroom-1")
            self.assertEqual(win.page_stack.currentIndex(), 4)
            win.control_view._switch_adjust_mode("colour")
            self.assertEqual(backend.get_device("demo-bedroom-1").mode, "colour")

            # Navigate Scene, Add Device, Me, then Logout
            win.navigate("scene")
            self.assertEqual(win.page_stack.currentIndex(), 1)
            win.navigate("add")
            win.add_view.radar.stop()
            self.assertEqual(win.page_stack.currentIndex(), 2)
            win.navigate("me")
            self.assertEqual(win.page_stack.currentIndex(), 3)

            win.me_view._logout()
            self.assertIs(win.root_stack.currentWidget(), win.login_view)
            win.close()


if __name__ == "__main__":
    unittest.main()
