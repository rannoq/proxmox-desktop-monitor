"""Windows tray application for Proxmox VE monitoring."""
from __future__ import annotations

import ctypes
import sys
from datetime import datetime, timedelta
from pathlib import Path

from PySide6.QtCore import (QEasingCurve, QEvent, QLockFile, QObject, QPoint,
                            QPropertyAnimation, QRunnable, QStandardPaths, QThreadPool,
                            QTimer, Qt, QUrl, Signal)
from PySide6.QtGui import QCursor, QDesktopServices, QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QDialogButtonBox,
    QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu,
    QMessageBox, QSystemTrayIcon, QVBoxLayout, QWidget)

from . import __version__
from .api import ProxmoxAPI
from .config import delete_token, load_token, save_token, settings
from .hud import STYLE, MetricCard, GuestSection, button, divider, icon_label, label, vector_icon
from .startup import set_startup, startup_enabled


def tls_option(verify, ca_path):
    if verify and ca_path:
        if not Path(ca_path).is_file():
            raise ValueError("The CA certificate file does not exist.")
        return ca_path
    return verify


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Proxmox Desktop Monitor — Settings")
        self.setMinimumWidth(440)
        stored = settings()
        form = QFormLayout(self)
        self.url = QLineEdit(stored.value("url", ""))
        self.url.setPlaceholderText("https://your-proxmox-host:8006")
        self.token_id = QLineEdit(stored.value("token_id", ""))
        self.secret = QLineEdit()
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        self.secret.setPlaceholderText("Leave blank to use saved token")
        self.remember = QCheckBox("Remember token securely on this PC")
        self.remember.setChecked(stored.value("remember", True, type=bool))
        self.verify = QCheckBox("Verify HTTPS certificate (recommended)")
        self.verify.setChecked(stored.value("verify_tls", True, type=bool))
        self.ca = QLineEdit(stored.value("ca_bundle", ""))
        self.ca.setPlaceholderText("Optional PEM CA certificate path")
        self.autostart = QCheckBox("Start with Windows")
        self.autostart.setChecked(stored.value("start_with_windows", True, type=bool))
        self.autostart.setEnabled(sys.platform == "win32")
        form.addRow("Server URL", self.url)
        form.addRow("Token ID", self.token_id)
        form.addRow("Token secret", self.secret)
        form.addRow(self.remember)
        form.addRow(self.verify)
        form.addRow("CA certificate", self.ca)
        form.addRow(self.autostart)
        note = label("Use a read-only API token. For a self-signed server, provide a trusted CA PEM file instead of disabling verification.", "muted")
        note.setWordWrap(True)
        form.addRow(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def accept(self):
        url = self.url.text().strip().rstrip("/")
        token_id = self.token_id.text().strip()
        stored = settings()
        old_url, old_id = stored.value("url", ""), stored.value("token_id", "")
        try:
            secret = self.secret.text().strip() or load_token(url, token_id)
            self.client = ProxmoxAPI(url, token_id, secret,
                verify_tls=tls_option(self.verify.isChecked(), self.ca.text().strip()))
            if not self.verify.isChecked():
                answer = QMessageBox.question(self, "Unverified HTTPS",
                    "Disabling verification can expose your API token to interception. Continue only on a trusted lab network.")
                if answer != QMessageBox.StandardButton.Yes:
                    return
            if self.remember.isChecked():
                save_token(url, token_id, secret)
            else:
                delete_token(url, token_id)
            if (old_url, old_id) != (url, token_id):
                delete_token(old_url, old_id)
            set_startup(self.autostart.isChecked())
        except Exception:
            QMessageBox.warning(self, "Configuration error",
                "Check the HTTPS URL, token, certificate file, credential vault and Windows startup permissions.")
            return
        stored.setValue("url", url)
        stored.setValue("token_id", token_id)
        stored.setValue("verify_tls", self.verify.isChecked())
        stored.setValue("ca_bundle", self.ca.text().strip())
        stored.setValue("remember", self.remember.isChecked())
        stored.setValue("start_with_windows", self.autostart.isChecked())
        stored.sync()
        super().accept()


class WorkerSignals(QObject):
    completed = Signal(object)
    failed = Signal(object)


class SnapshotWorker(QRunnable):
    def __init__(self, client):
        super().__init__()
        self.client = client
        self.signals = WorkerSignals()

    def run(self):
        try:
            self.signals.completed.emit((self.client, self.client.snapshot()))
        except Exception as exc:
            # Do not expose request headers, tokens, response bodies or private URLs.
            self.signals.failed.emit((self.client, type(exc).__name__))


class MonitorWindow(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Proxmox Desktop Monitor")
        self.setFixedWidth(480)
        self.client = None
        self.fetching = False
        self.configuring = False
        self.pinned = False
        self.tray = None
        self.arrow_x = 240
        self.arrow_visible = True
        self.pool = QThreadPool.globalInstance()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(2, 2, 2, 16)
        self.panel = QFrame()
        self.panel.setObjectName("panel")
        outer.addWidget(self.panel)
        main = QVBoxLayout(self.panel)
        main.setContentsMargins(14, 12, 14, 12)
        main.setSpacing(11)
        heading = QHBoxLayout()
        heading.addWidget(icon_label("logo", 31))
        heading.addWidget(label("Proxmox Desktop Monitor", "title"), 1)
        pin = button("pin", tooltip="Keep popup open")
        pin.setCheckable(True)
        pin.toggled.connect(self.set_pinned)
        heading.addWidget(pin)
        close = button("close", tooltip="Close popup")
        close.clicked.connect(self.dismiss)
        heading.addWidget(close)
        main.addLayout(heading)
        main.addWidget(divider())

        host = QHBoxLayout()
        self.dot = label("●")
        self.dot.setStyleSheet("color: #fb7185; font-size: 19pt;")
        host.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignTop)
        host_text = QVBoxLayout()
        status_row = QHBoxLayout()
        status_row.addWidget(label("Proxmox VE", "host"))
        self.status = label("Offline")
        self.status.setStyleSheet("color: #fb7185; font-weight: 600;")
        status_row.addWidget(self.status)
        status_row.addStretch()
        host_text.addLayout(status_row)
        self.details = label("Configure your server to start monitoring.", "muted")
        self.details.setWordWrap(True)
        host_text.addWidget(self.details)
        host.addLayout(host_text, 1)
        self.open_button = button("external", tooltip="Open Proxmox web interface")
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self.open_web)
        host.addWidget(self.open_button)
        main.addLayout(host)

        grid = QGridLayout()
        grid.setSpacing(10)
        self.cpu = MetricCard("CPU", "cpu", graph=True, maximum=100)
        self.ram = MetricCard("RAM", "ram", color="#00b6e8")
        self.disk = MetricCard("Storage", "disk", color="#8964f5")
        self.disk.setToolTip("Proxmox node root filesystem (not the VM thin pool).")
        self.temp = MetricCard("Temperature", "temp", graph=True)
        self.temp.setToolTip("N/A unless the API exposes a supported temperature reading.")
        for card, row, col in ((self.cpu, 0, 0), (self.ram, 0, 1), (self.disk, 1, 0), (self.temp, 1, 1)):
            grid.addWidget(card, row, col)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        main.addLayout(grid)

        guests = QFrame()
        guests.setObjectName("guests")
        guest_layout = QVBoxLayout(guests)
        guest_layout.setContentsMargins(12, 7, 9, 7)
        guest_layout.setSpacing(4)
        self.vms = GuestSection("Virtual Machines", "vm", self.resize_popup)
        self.lxc = GuestSection("LXC Containers", "lxc", self.resize_popup)
        guest_layout.addWidget(self.vms)
        guest_layout.addWidget(divider())
        guest_layout.addWidget(self.lxc)
        main.addWidget(guests)

        footer = QHBoxLayout()
        refresh = button("refresh", tooltip="Refresh now")
        refresh.clicked.connect(self.refresh)
        footer.addWidget(refresh)
        self.updated = label("Updated: —", "muted")
        footer.addWidget(self.updated, 1)
        configure = button("settings", "Settings")
        configure.clicked.connect(self.configure)
        footer.addWidget(configure)
        main.addLayout(footer)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(10000)
        self.animation = QPropertyAnimation(self, b"windowOpacity", self)
        self.animation.setDuration(140)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.finished.connect(self.animation_finished)
        self.closing = False

    def set_pinned(self, checked):
        self.pinned = checked

    def event(self, event):
        if event.type() == QEvent.Type.WindowDeactivate and getattr(self, "pinned", True) is False:
            if not self.configuring:
                QTimer.singleShot(100, self.hide_if_inactive)
        return super().event(event)

    def hide_if_inactive(self):
        if self.isVisible() and not self.isActiveWindow() and not self.pinned and not self.configuring:
            self.dismiss()

    def paintEvent(self, event):
        if not self.arrow_visible:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        y = self.height() - 17
        path.moveTo(self.arrow_x - 12, y)
        path.lineTo(self.arrow_x, self.height() - 2)
        path.lineTo(self.arrow_x + 12, y)
        path.closeSubpath()
        p.setPen(QPen(QColor("#394451"), 1))
        p.setBrush(QColor(17, 24, 35, 247))
        p.drawPath(path)

    def native_backdrop(self):
        if sys.platform != "win32" or sys.getwindowsversion().build < 22621:
            return
        try:
            dwm = ctypes.windll.dwmapi
            hwnd = ctypes.c_void_p(int(self.winId()))
            for attribute, value in ((20, 1), (33, 2), (38, 3)):
                data = ctypes.c_int(value)
                dwm.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data))
        except (OSError, AttributeError):
            pass  # The painted translucent panel remains the fallback.

    def open_web(self):
        if self.client:
            QDesktopServices.openUrl(QUrl(self.client.base_url))

    def restore_connection(self):
        stored = settings()
        if not stored.value("remember", True, type=bool):
            return False
        try:
            url, token_id = stored.value("url", ""), stored.value("token_id", "")
            secret = load_token(url, token_id)
            if not secret:
                return False
            self.client = ProxmoxAPI(url, token_id, secret, verify_tls=tls_option(
                stored.value("verify_tls", True, type=bool), stored.value("ca_bundle", "")))
            self.open_button.setEnabled(True)
            self.refresh()
            return True
        except Exception:
            self.show_error((self.client, "Saved credentials unavailable"))
            return False

    def configure(self):
        self.configuring = True
        try:
            dialog = SettingsDialog(self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.client = dialog.client
                self.fetching = False
                self.open_button.setEnabled(True)
                self.cpu.chart.samples.clear()
                self.temp.chart.samples.clear()
                self.refresh()
        finally:
            self.configuring = False

    def refresh(self):
        if self.client is None or self.fetching:
            return
        self.fetching = True
        worker = SnapshotWorker(self.client)
        worker.signals.completed.connect(self.show_snapshot, Qt.ConnectionType.QueuedConnection)
        worker.signals.failed.connect(self.show_error, Qt.ConnectionType.QueuedConnection)
        self.pool.start(worker)

    def show_snapshot(self, result):
        client, snapshot = result
        if client is not self.client:
            return
        self.fetching = False
        self.dot.setStyleSheet("color: #42e681; font-size: 19pt;")
        self.status.setText("Online")
        self.status.setStyleSheet("color: #42e681; background: #153b29; border-radius: 9px; padding: 3px 8px; font-weight: 600;")
        uptime = str(timedelta(seconds=int(snapshot["uptime"])))
        self.details.setText(f"{snapshot.get('hostname') or snapshot['name']}  ·  Uptime: {uptime}")
        self.cpu.graph_value(snapshot["cpu"], "%")
        self.ram.meter_value(snapshot["ram_used"], snapshot["ram_total"])
        self.disk.meter_value(snapshot["disk_used"], snapshot["disk_total"])
        self.temp.graph_value(snapshot.get("temperature"), " °C")
        self.vms.update_guests(snapshot["vms"])
        self.lxc.update_guests(snapshot["lxc"])
        self.updated.setText("Updated: " + datetime.now().strftime("%H:%M:%S"))
        self.resize_popup()

    def show_error(self, result):
        client, message = result
        if client is not self.client:
            return
        self.fetching = False
        self.dot.setStyleSheet("color: #fb7185; font-size: 19pt;")
        self.status.setStyleSheet("color: #fb7185; font-weight: 600;")
        self.status.setText("Offline")
        self.details.setText(f"{message} · Retrying every 10 seconds")
        # Previous values remain visible with their last successful update time.
        self.resize_popup()

    def resize_popup(self):
        if self.isVisible():
            self.adjustSize()
            self.position_at_tray()

    def position_at_tray(self):
        geometry = self.tray.geometry() if self.tray else None
        point = geometry.center() if geometry and geometry.isValid() else QCursor.pos()
        screen = QApplication.screenAt(point) or QApplication.primaryScreen()
        available = screen.availableGeometry()
        full = screen.geometry()
        self.arrow_visible = not geometry or not geometry.isValid() or point.y() > available.bottom()
        if self.arrow_visible:
            y = available.bottom() - self.height() - 3
        elif point.y() < available.top():
            y = available.top() + 4
        else:
            y = point.y() - self.height() // 2
        x = point.x() - self.width() // 2 if geometry and geometry.isValid() else available.right() - self.width() - 8
        x = max(available.left(), min(x, available.right() - self.width() + 1))
        y = max(available.top(), min(y, available.bottom() - self.height() + 1))
        self.arrow_x = max(28, min(self.width()-28, point.x()-x)) if geometry and geometry.isValid() else self.width()-65
        self.move(QPoint(x, y))
        self.update()

    def popup_at_tray(self):
        self.animation.stop()
        self.closing = False
        self.adjustSize()
        self.position_at_tray()
        self.setWindowOpacity(0.0)
        self.show()
        self.native_backdrop()
        self.raise_()
        self.activateWindow()
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.start()

    def dismiss(self):
        if not self.isVisible() or self.closing:
            return
        self.animation.stop()
        self.closing = True
        self.animation.setStartValue(self.windowOpacity())
        self.animation.setEndValue(0.0)
        self.animation.start()

    def animation_finished(self):
        if self.closing:
            self.hide()
            self.setWindowOpacity(1.0)
            self.closing = False

    def closeEvent(self, event):
        event.ignore()
        self.dismiss()


def initialize_startup():
    stored = settings()
    enabled = stored.value("start_with_windows", True, type=bool)
    # Repair the Run entry if the portable executable was moved.
    if enabled and not startup_enabled():
        set_startup(True)
    elif not enabled:
        set_startup(False)
    stored.setValue("start_with_windows", enabled)
    stored.sync()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ProxmoxDesktopMonitor")
    app.setOrganizationName("ProxmoxDesktopMonitor")
    app.setApplicationVersion(__version__)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(vector_icon("logo", 48))
    if "--self-test" in sys.argv:
        from .smoke import run_smoke
        index = sys.argv.index("--self-test")
        return run_smoke(app, Path(sys.argv[index+1]))
    lock_dir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(lock_dir / "instance.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        return 0
    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.critical(None, "System tray unavailable", "A system tray is required.")
        return 1
    monitor = MonitorWindow()
    tray = QSystemTrayIcon(vector_icon("logo", 48), app)
    monitor.tray = tray
    tray.setToolTip("Proxmox Desktop Monitor")
    menu = QMenu()
    menu.setStyleSheet(STYLE)
    menu.addAction("Open monitor", monitor.popup_at_tray)
    menu.addAction("Settings", monitor.configure)
    menu.addSeparator()
    menu.addAction("Quit", app.quit)
    tray.setContextMenu(menu)
    tray.activated.connect(lambda reason: (monitor.dismiss() if monitor.isVisible() and not monitor.closing else monitor.popup_at_tray())
        if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
    tray.show()
    try:
        initialize_startup()
    except OSError:
        tray.showMessage("Proxmox Desktop Monitor", "Could not register Windows startup. Check Settings.")
    monitor.restore_connection()
    if "--tray" not in sys.argv:
        monitor.popup_at_tray()
    result = app.exec()
    monitor.timer.stop()
    monitor.pool.waitForDone()
    lock.unlock()
    return result


if __name__ == "__main__":
    sys.exit(main())
