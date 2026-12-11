import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import sys

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from src.proxmox_monitor.api import ProxmoxAPI
from src.proxmox_monitor import startup, config
from src.proxmox_monitor.app import MonitorWindow, initialize_startup, tls_option
from src.proxmox_monitor.smoke import fixture

APP = QApplication.instance() or QApplication([])


class ApiTests(unittest.TestCase):
    def test_snapshot_and_guest_lists(self):
        client = ProxmoxAPI("https://example.invalid:8006", "monitor@pve!test", "fixture")
        client.get = MagicMock(side_effect=[
            [{"node": "node"}],
            {"cpu": .12, "uptime": 100, "memory": {"used": 4, "total": 8},
             "rootfs": {"used": 3, "total": 10}},
            [{"vmid": 100, "name": "VM", "status": "running"}],
            [{"vmid": 200, "status": "stopped"}]])
        data = client.snapshot()
        self.assertEqual(data["cpu"], 12)
        self.assertEqual(data["vms_running"], 1)
        self.assertEqual(data["lxc"][0]["name"], "CT 200")
        self.assertIsNone(data["temperature"])

    def test_https_and_redirect(self):
        with self.assertRaises(ValueError):
            ProxmoxAPI("http://example.invalid", "id", "secret")
        client = ProxmoxAPI("https://example.invalid", "id", "secret")
        with patch.object(client.session, "get") as get:
            get.return_value.status_code = 302
            with self.assertRaises(RuntimeError):
                client.get("nodes")
            self.assertFalse(get.call_args.kwargs["allow_redirects"])
            self.assertTrue(get.call_args.kwargs["verify"])

    def test_ca_bundle(self):
        with tempfile.TemporaryDirectory() as folder:
            pem = Path(folder) / "ca.pem"
            pem.touch()
            self.assertEqual(tls_option(True, str(pem)), str(pem))
            with self.assertRaises(ValueError):
                tls_option(True, str(pem) + ".missing")


class StartupTests(unittest.TestCase):
    def test_portable_command(self):
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(Path.cwd() / "Portable App" / "Monitor.exe")):
            command = startup.startup_command()
            self.assertIn('Monitor.exe" --tray', command)

    @unittest.skipUnless(sys.platform == "win32", "Windows registry required")
    def test_windows_run_registry(self):
        # A separate value name ensures the user's real startup entry is untouched.
        with patch.object(startup, "VALUE_NAME", "ProxmoxDesktopMonitor-CI-Test"):
            try:
                startup.set_startup(True)
                self.assertTrue(startup.startup_enabled())
                startup.set_startup(False)
                self.assertFalse(startup.startup_enabled())
            finally:
                startup.set_startup(False)

    def test_settings_and_startup_default(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = str(Path(folder) / "test.ini")
            def store():
                return QSettings(filename, QSettings.Format.IniFormat)
            with patch("src.proxmox_monitor.app.settings", store), patch("src.proxmox_monitor.app.startup_enabled", return_value=False), patch("src.proxmox_monitor.app.set_startup") as register:
                initialize_startup()
                register.assert_called_with(True)
                self.assertTrue(store().value("start_with_windows", type=bool))
                stored = store()
                stored.setValue("start_with_windows", False)
                stored.setValue("url", "https://example.invalid")
                stored.sync()
                initialize_startup()
                register.assert_called_with(False)
                self.assertEqual(store().value("url"), "https://example.invalid")

    def test_credential_vault(self):
        with patch.object(config.keyring, "set_password") as save, patch.object(config.keyring, "get_password", return_value="fixture-secret"):
            config.save_token("https://example.invalid/", "test", "fixture-secret")
            save.assert_called_once_with(config.SERVICE_NAME, "https://example.invalid|test", "fixture-secret")
            self.assertEqual(config.load_token("https://example.invalid", "test"), "fixture-secret")


class MonitorTests(unittest.TestCase):
    def test_offline_retry_and_recovery(self):
        monitor = MonitorWindow()
        monitor.timer.stop()
        client = MagicMock()
        monitor.client = client
        with patch.object(monitor.pool, "start") as start:
            monitor.refresh()
            self.assertTrue(monitor.fetching)
            monitor.refresh()
            self.assertEqual(start.call_count, 1)
            monitor.show_error((client, "ConnectionError"))
            self.assertEqual(monitor.status.text(), "Offline")
            self.assertFalse(monitor.fetching)
            monitor.refresh()
            self.assertEqual(start.call_count, 2)
            monitor.show_snapshot((client, fixture()))
            self.assertEqual(monitor.status.text(), "Online")
            self.assertEqual(monitor.temp.value.text(), "N/A")
            self.assertEqual(monitor.vms.count.text(), "1 / 2 running")
            monitor.show_error((object(), "stale result"))
            self.assertEqual(monitor.status.text(), "Online")
        monitor.deleteLater()


if __name__ == "__main__":
    unittest.main()
