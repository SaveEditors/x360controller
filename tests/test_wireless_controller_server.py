from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WINDOWS_DIR = ROOT / "windows"
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

import controller_runtime as runtime  # noqa: E402
import wireless_controller_server as server  # noqa: E402


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now


class WirelessControllerServerAutomationTest(unittest.TestCase):
    def test_parse_button_combo_normalizes_aliases_and_dedupes(self) -> None:
        self.assertEqual(
            server.parse_button_combo("left bumper+RB+left-bumper+menu"),
            ["LB", "RB", "START"],
        )

    def test_parse_wait_ms_accepts_colon_equals_and_clamps(self) -> None:
        self.assertEqual(server.parse_wait_ms("wait:250"), 250)
        self.assertEqual(server.parse_wait_ms("wait=75000"), 60000)
        self.assertIsNone(server.parse_wait_ms("A"))

    def test_manual_input_updates_runtime_state_until_duration_expires(self) -> None:
        clock = FakeClock()
        original_monotonic = runtime.time.monotonic
        runtime.time.monotonic = clock.monotonic
        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                config = runtime.RuntimeConfig(
                    settings=str(Path(tmp_dir) / "missing-settings.json"),
                    no_keyboard=True,
                    no_xinput=True,
                )
                controller = runtime.ControllerRuntime(config)

                payload = controller.inject_manual_input(["A", "left trigger"], ms=30, force=True)

                self.assertTrue(payload["ok"])
                self.assertEqual(payload["manual"]["actions"], ["A", "LT"])
                self.assertEqual(controller._active_manual_actions(), {"A", "LT"})
                self.assertTrue(controller.last_state.has_action("A"))
                self.assertTrue(controller.last_state.has_action("LT"))

                clock.now = 0.031

                self.assertEqual(controller._active_manual_actions(), set())
                self.assertEqual(controller.lean_state()["manual_active"], [])
        finally:
            runtime.time.monotonic = original_monotonic

    def test_manual_input_requires_running_server_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = runtime.RuntimeConfig(
                settings=str(Path(tmp_dir) / "missing-settings.json"),
                no_keyboard=True,
                no_xinput=True,
            )
            controller = runtime.ControllerRuntime(config)

            with self.assertRaisesRegex(ValueError, "Controller server is not running"):
                controller.inject_manual_input(["A"], ms=10)


if __name__ == "__main__":
    unittest.main()
