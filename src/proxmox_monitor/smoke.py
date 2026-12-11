"""Opt-in packaged UI smoke check; never uses saved credentials or startup registration."""
from pathlib import Path
import traceback


def fixture():
    # Synthetic test values only. This is not a live-server screenshot.
    return dict(name="test-node", hostname="proxmox.example.invalid", uptime=390960,
        cpu=12, ram_used=int(3.2*2**30), ram_total=8*2**30,
        disk_used=120*2**30, disk_total=250*2**30, temperature=None,
        vms=[dict(id=100, name="Test VM", status="running"), dict(id=101, name="Test VM 2", status="stopped")],
        lxc=[dict(id=200, name="Test container", status="running")])


def run_smoke(app, output: Path):
    from .app import MonitorWindow
    output.mkdir(parents=True, exist_ok=True)
    try:
        from PySide6.QtGui import QFont, QRawFont
        font = QRawFont.fromFont(QFont('Segoe UI', 10))
        if not font.isValid() or not all(font.supportsCharacter(ord(c)) for c in 'Proxmox Monitor 0123456789'):
            raise RuntimeError('HUD font cannot render required characters')
        window = MonitorWindow()
        window.pinned = True
        window.timer.stop()
        window.adjustSize()
        window.show()
        for sample in (5, 6, 4, 9, 11, 8, 15, 13, 12):
            data = fixture()
            data["cpu"] = sample
            window.show_snapshot((None, data))
        app.processEvents()
        assert window.status.text() == "Online"
        assert window.temp.value.text() == "N/A"
        assert window.vms.count.text() == "1 / 2 running"
        assert len(window.cpu.chart.samples) == 9
        if not window.grab().save(str(output / "hud-online-fixture.png")):
            raise RuntimeError("Could not save HUD screenshot")
        window.vms.toggle.setChecked(True)
        app.processEvents()
        assert window.vms.scroll.isVisible()
        window.vms.toggle.setChecked(False)
        window.show_error((None, "ConnectionError"))
        app.processEvents()
        assert window.status.text() == "Offline"
        assert window.grab().save(str(output / "hud-offline-fixture.png"))
        window.show_snapshot((None, fixture()))
        assert window.status.text() == "Online"
        window.hide()
        (output / "smoke-result.txt").write_text("PASS: packaged HUD, fixture metrics, guest expansion and offline/online transitions.\nNo live server or Windows login test.\n", encoding="utf-8")
        return 0
    except Exception:
        (output / "smoke-result.txt").write_text(traceback.format_exc(), encoding="utf-8")
        return 1
