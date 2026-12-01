"""Windows tray application for Proxmox VE monitoring."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta

from PySide6.QtCore import QObject, QPoint, QRunnable, QThreadPool, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMenu, QMessageBox, QProgressBar, QPushButton,
    QSystemTrayIcon, QVBoxLayout, QWidget,
)

from .api import ProxmoxAPI
from .config import delete_token, load_token, save_token, settings

STYLESHEET = """
QWidget { background: #111827; color: #e5e7eb; font: 11pt "Segoe UI"; }
QLabel#title { font-size: 15pt; font-weight: 700; }
QProgressBar { background: #374151; border: 0; border-radius: 6px; height: 12px; text-align: center; }
QProgressBar::chunk { background: #22c55e; border-radius: 6px; }
QPushButton { background: #253247; border: 1px solid #3b465c; border-radius: 6px; padding: 6px 12px; }
QPushButton:hover { background: #374151; }
QLineEdit { background: #253247; border: 1px solid #475569; border-radius: 5px; padding: 6px; }
QCheckBox { spacing: 8px; }
"""


def icon():
    image = QPixmap(64, 64)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#f97316"), 9))
    p.drawLine(13, 11, 51, 53)
    p.drawLine(51, 11, 13, 53)
    p.end()
    return QIcon(image)


def human_size(value):
    return f"{value / (1024 ** 3):.1f} GB"


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Proxmox Connection")
        self.setMinimumWidth(420)
        stored = settings()
        form = QFormLayout(self)
        self.url = QLineEdit(stored.value("url", "https://192.168.1.10:8006"))
        self.token_id = QLineEdit(stored.value("token_id", ""))
        self.secret = QLineEdit()
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        self.secret.setPlaceholderText("Leave blank to use saved token")
        self.remember = QCheckBox("Remember token securely on this PC")
        self.remember.setChecked(stored.value("remember", True, type=bool))
        self.verify = QCheckBox("Verify HTTPS certificate (recommended)")
        self.verify.setChecked(stored.value("verify_tls", True, type=bool))
        form.addRow("Server URL", self.url)
        form.addRow("Token ID", self.token_id)
        form.addRow("Token secret", self.secret)
        form.addRow(self.remember)
        form.addRow(self.verify)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def accept(self):
        url = self.url.text().strip().rstrip("/")
        token_id = self.token_id.text().strip()
        try:
            secret = self.secret.text().strip()
            if not secret:
                secret = load_token(url, token_id)
            self.client = ProxmoxAPI(url, token_id, secret, verify_tls=self.verify.isChecked())
            if self.remember.isChecked():
                save_token(url, token_id, secret)
            else:
                delete_token(url, token_id)
        except (ValueError, Exception) as exc:
            QMessageBox.warning(self, "Configuration error", str(exc))
            return
        stored = settings()
        stored.setValue("url", url)
        stored.setValue("token_id", token_id)
        stored.setValue("verify_tls", self.verify.isChecked())
        stored.setValue("remember", self.remember.isChecked())
        super().accept()


class WorkerSignals(QObject):
    completed = Signal(object)
    failed = Signal(str)


class SnapshotWorker(QRunnable):
    def __init__(self, client):
        super().__init__()
        self.client = client
        self.signals = WorkerSignals()

    def run(self):
        try:
            self.signals.completed.emit(self.client.snapshot())
        except Exception as exc:
            self.signals.failed.emit(str(exc))


class MonitorWindow(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setObjectName("monitor")
        self.setFixedWidth(410)
        self.setStyleSheet(STYLESHEET)
        self.client = None
        self.fetching = False
        self.pool = QThreadPool.globalInstance()
        main = QVBoxLayout(self)
        main.setContentsMargins(18, 18, 18, 18)
        main.setSpacing(12)
        heading = QHBoxLayout()
        title = QLabel("Proxmox Desktop Monitor")
        title.setObjectName("title")
        heading.addWidget(title)
        close_button = QPushButton("×")
        close_button.setFixedWidth(32)
        close_button.clicked.connect(self.hide)
        heading.addWidget(close_button)
        main.addLayout(heading)
        self.status = QLabel("Not connected")
        self.status.setStyleSheet("color: #fb7185; font-weight: bold;")
        main.addWidget(self.status)
        self.details = QLabel("Configure your server to start monitoring.")
        main.addWidget(self.details)
        self.bars = {}
        for name in ("CPU", "RAM", "Disk"):
            label = QLabel(f"{name}: —")
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(0)
            main.addWidget(label)
            main.addWidget(bar)
            self.bars[name] = (label, bar)
        self.guests = QLabel("Virtual machines: —\nLXC containers: —")
        main.addWidget(self.guests)
        self.updated = QLabel("Last update: —")
        main.addWidget(self.updated)
        controls = QHBoxLayout()
        configure = QPushButton("Settings")
        configure.clicked.connect(self.configure)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        controls.addWidget(configure)
        controls.addWidget(refresh)
        main.addLayout(controls)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(10000)

    def restore_connection(self):
        stored = settings()
        url = stored.value("url", "")
        token_id = stored.value("token_id", "")
        if not stored.value("remember", True, type=bool):
            return False
        try:
            secret = load_token(url, token_id)
            if not secret:
                return False
            self.client = ProxmoxAPI(
                url, token_id, secret,
                verify_tls=stored.value("verify_tls", True, type=bool),
            )
            self.refresh()
            return True
        except Exception as exc:
            self.show_error(f"Saved credentials could not be loaded: {exc}")
            return False

    def configure(self):
        dialog = SettingsDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.client = dialog.client
            self.refresh()

    def refresh(self):
        if self.client is None or self.fetching:
            return
        self.fetching = True
        worker = SnapshotWorker(self.client)
        worker.signals.completed.connect(self.show_snapshot)
        worker.signals.failed.connect(self.show_error)
        self.pool.start(worker)

    def show_snapshot(self, snapshot):
        self.fetching = False
        self.status.setStyleSheet("color: #34d399; font-weight: bold;")
        self.status.setText(f"● {snapshot['name']}  •  Online")
        uptime = str(timedelta(seconds=int(snapshot["uptime"]))).split(".")[0]
        self.details.setText(f"Uptime: {uptime}")
        cpu = snapshot["cpu"]
        self.bars["CPU"][0].setText(f"CPU: {cpu:.1f}%")
        self.bars["CPU"][1].setValue(min(100, max(0, int(cpu))))
        for label, key in (("RAM", "ram"), ("Disk", "disk")):
            used, total = snapshot[f"{key}_used"], snapshot[f"{key}_total"]
            percent = round(100 * used / total) if total else 0
            self.bars[label][0].setText(f"{label}: {human_size(used)} / {human_size(total)} ({percent}%)")
            self.bars[label][1].setValue(min(100, max(0, percent)))
        self.guests.setText(
            f"Virtual machines: {snapshot['vms_running']} / {snapshot['vms_total']} running\n"
            f"LXC containers: {snapshot['lxc_running']} / {snapshot['lxc_total']} running"
        )
        self.updated.setText(f"Last update: {datetime.now().strftime('%H:%M:%S')}")

    def show_error(self, message):
        self.fetching = False
        self.status.setStyleSheet("color: #fb7185; font-weight: bold;")
        self.status.setText("● Connection error")
        self.details.setText(message[:180])

    def popup_at_tray(self):
        screen = QApplication.primaryScreen().availableGeometry()
        x = screen.right() - self.width() - 12
        y = screen.bottom() - self.sizeHint().height() - 12
        self.move(QPoint(x, max(screen.top(), y)))
        self.show()
        self.raise_()
        self.activateWindow()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(icon())
    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.critical(None, "System tray unavailable", "A system tray is required.")
        return 1
    monitor = MonitorWindow()
    tray = QSystemTrayIcon(icon(), app)
    tray.setToolTip("Proxmox Desktop Monitor")
    menu = QMenu()
    menu.addAction("Open monitor", monitor.popup_at_tray)
    menu.addAction("Settings", monitor.configure)
    menu.addSeparator()
    menu.addAction("Quit", app.quit)
    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda reason: (monitor.hide() if monitor.isVisible() else monitor.popup_at_tray())
        if reason == QSystemTrayIcon.ActivationReason.Trigger else None
    )
    tray.show()
    monitor.popup_at_tray()
    if not monitor.restore_connection():
        QTimer.singleShot(100, monitor.configure)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
