"""Compact two-column Fluent-inspired HUD, drawn in device-independent units."""
from __future__ import annotations

from collections import deque
from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QIcon
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

ICONS = {
    "logo": '<path d="M3 3h6l6 7-3 3L3 3zm18 0h-6l-6 7 3 3 9-10zM3 21h6l6-7-3-3-9 10zm18 0h-6l-6-7 3-3 9 10z" fill="#f97316" stroke="#fff" stroke-width=".7"/>',
    "cpu": '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M8 2v3m4-3v3m4-3v3M8 19v3m4-3v3m4-3v3M2 8h3m-3 4h3m-3 4h3m14-8h3m-3 4h3m-3 4h3"/>',
    "ram": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 9h3v6H6zm6 0h3v6h-3zm6 0h1v6h-1"/>',
    "disk": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 4 18 4 18 0V5M3 12c0 4 18 4 18 0"/>',
    "temp": '<path d="M9 14V5a3 3 0 0 1 6 0v9a5 5 0 1 1-6 0zM12 8v9m6-10h3m-3 4h3"/>',
    "vm": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M12 17v4m-5 0h10"/>',
    "lxc": '<path d="m12 2 10 5v10l-10 5-10-5V7zm-10 5 10 5 10-5m-10 5v10"/>',
    "pin": '<path d="m15 2 7 7-4 1-4 5-1 4-4-4-6 6 6-6-4-4 4-1 5-4z"/>',
    "close": '<path d="m5 5 14 14M19 5 5 19"/>',
    "external": '<path d="M13 3h8v8m0-8L10 14M10 5H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>',
    "refresh": '<path d="M20 5v6h-6M20 11a9 9 0 1 0-2 8"/>',
    "settings": '<path d="m10 2 4 0 1 3 3 1 3-1 2 4-2 3 2 3-2 4-3-1-3 1-1 3h-4l-1-3-3-1-3 1-2-4 2-3-2-3 2-4 3 1 3-1z"/><circle cx="12" cy="12" r="3"/>',
    "chevron": '<path d="m9 5 7 7-7 7"/>',
    "down": '<path d="m5 9 7 7 7-7"/>',
}

STYLE = """
QWidget { color: #eef2f8; font: 10pt "Segoe UI"; background: transparent; }
QFrame#panel { background: rgba(17, 24, 35, 247); border: 1px solid #394451; border-radius: 15px; }
QFrame#card, QFrame#guests { background: rgba(34, 43, 55, 205); border: 1px solid #303a47; border-radius: 12px; }
QFrame#line { background: #303a47; max-height: 1px; min-height: 1px; border: 0; }
QLabel#title { font-size: 15pt; font-weight: 650; }
QLabel#host { font-size: 14pt; font-weight: 600; }
QLabel#metric { font-size: 11pt; font-weight: 600; }
QLabel#value { font-size: 16pt; font-weight: 650; }
QLabel#muted { color: #abb6c5; font-size: 9.5pt; }
QLabel#count { font-size: 10pt; font-weight: 600; color: #45dc82; }
QPushButton { border: 1px solid transparent; border-radius: 8px; padding: 5px 8px; text-align: left; }
QPushButton:hover { background: #293545; border-color: #3c4959; }
QPushButton:checked { background: #354355; }
QPushButton:focus { border-color: #65bfff; }
QScrollArea { border: 0; }
QDialog { background: #171f2b; }
QLineEdit { background: #263345; border: 1px solid #465367; border-radius: 5px; padding: 6px; }
QCheckBox { spacing: 7px; }
QMenu { background: #1d2735; border: 1px solid #394451; padding: 4px; }
QMenu::item { padding: 6px 18px; }
QMenu::item:selected { background: #354355; }
"""


def vector_icon(name, size=32):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
           'stroke="#e0e7f1" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
           + ICONS[name] + '</svg>')
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    result = QIcon()
    for scale in (1, 2, 3):
        pix = QPixmap(size * scale, size * scale)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        renderer.render(p)
        p.end()
        pix.setDevicePixelRatio(scale)
        result.addPixmap(pix)
    return result


def icon_label(name, size=27):
    label = QLabel()
    label.setPixmap(vector_icon(name, size).pixmap(size, size))
    label.setFixedSize(size, size)
    return label


def button(name, text="", tooltip=""):
    from PySide6.QtCore import QSize
    b = QPushButton(vector_icon(name, 22), text)
    b.setIconSize(QSize(22, 22))
    b.setToolTip(tooltip or text)
    b.setAccessibleName(tooltip or text)
    if not text:
        b.setFixedSize(34, 34)
    return b


def label(text="", name=""):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    if name:
        widget.setObjectName(name)
    return widget


def divider():
    w = QFrame()
    w.setObjectName("line")
    return w


class Sparkline(QWidget):
    def __init__(self, maximum=None):
        super().__init__()
        self.samples = deque(maxlen=60)
        self.maximum = maximum
        self.setFixedHeight(35)

    def append(self, value):
        if value is not None:
            self.samples.append(float(value))
        self.update()

    def paintEvent(self, event):
        if not self.samples:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        lo = 0 if self.maximum else min(self.samples) - 5
        hi = self.maximum or max(self.samples) + 5
        points = list(self.samples)
        path = QPainterPath()
        step = r.width() / max(1, len(points)-1)
        for i, value in enumerate(points):
            x = r.left() + i * step
            y = r.bottom() - r.height() * max(0, min(1, (value-lo)/max(1, hi-lo)))
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        if len(points) == 1:
            p.setPen(QPen(QColor("#42e681"), 3))
            p.drawPoint(path.currentPosition())
            return
        fill = QPainterPath(path)
        fill.lineTo(r.right(), r.bottom())
        fill.lineTo(r.left(), r.bottom())
        fill.closeSubpath()
        gradient = QLinearGradient(0, r.top(), 0, r.bottom())
        gradient.setColorAt(0, QColor(53, 223, 121, 80))
        gradient.setColorAt(1, QColor(53, 223, 121, 0))
        p.fillPath(fill, gradient)
        p.setPen(QPen(QColor("#42e681"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(path)


class Meter(QWidget):
    def __init__(self, color):
        super().__init__()
        self.color = QColor(color)
        self.value = 0
        self.setFixedHeight(16)

    def set_value(self, value):
        self.value = max(0, min(100, value))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#39414d"))
        p.drawRoundedRect(r, 8, 8)
        if self.value:
            fill = QRectF(r.x(), r.y(), r.width()*self.value/100, r.height())
            g = QLinearGradient(fill.topLeft(), fill.topRight())
            g.setColorAt(0, self.color)
            g.setColorAt(1, self.color.lighter(145))
            p.setBrush(g)
            p.drawRoundedRect(fill, min(8, fill.width()/2), 8)


class MetricCard(QFrame):
    def __init__(self, title, symbol, graph=False, color="#00b6e8", maximum=None):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumHeight(98)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 10)
        outer.setSpacing(5)
        row = QHBoxLayout()
        row.addWidget(icon_label(symbol, 28), 0, Qt.AlignmentFlag.AlignTop)
        content = QVBoxLayout()
        content.setSpacing(2)
        content.addWidget(label(title, "metric"))
        values = QHBoxLayout()
        self.value = label("N/A", "value" if graph else "")
        self.percent = label("")
        values.addWidget(self.value, 1)
        values.addWidget(self.percent)
        content.addLayout(values)
        row.addLayout(content, 1)
        outer.addLayout(row)
        self.chart = Sparkline(maximum) if graph else Meter(color)
        outer.addStretch()
        outer.addWidget(self.chart)

    def graph_value(self, value, suffix):
        self.value.setText("N/A" if value is None else f"{value:.0f}{suffix}")
        self.chart.append(value)

    def meter_value(self, used, total):
        pct = round(100 * used / total) if total else 0
        self.value.setText(f"{used/2**30:.1f} / {total/2**30:.1f} GB" if total else "N/A")
        self.percent.setText(f"{pct}%" if total else "")
        self.chart.set_value(pct)


class GuestSection(QWidget):
    def __init__(self, title, symbol, resized):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        row = QHBoxLayout()
        row.addWidget(icon_label(symbol, 28))
        texts = QVBoxLayout()
        texts.setSpacing(1)
        texts.addWidget(label(title, "metric"))
        self.count = label("N/A", "count")
        texts.addWidget(self.count)
        row.addLayout(texts, 1)
        self.toggle = button("chevron", tooltip="Expand " + title)
        self.toggle.setCheckable(True)
        row.addWidget(self.toggle)
        layout.addLayout(row)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setMaximumHeight(110)
        self.list = QWidget()
        self.rows = QVBoxLayout(self.list)
        self.rows.setContentsMargins(34, 3, 5, 3)
        self.rows.setSpacing(3)
        self.scroll.setWidget(self.list)
        self.scroll.hide()
        layout.addWidget(self.scroll)
        self.toggle.toggled.connect(self.scroll.setVisible)
        self.toggle.toggled.connect(lambda checked: self.toggle.setIcon(vector_icon("down" if checked else "chevron", 22)))
        self.toggle.toggled.connect(lambda _: resized())

    def update_guests(self, guests):
        running = sum(g["status"] == "running" for g in guests)
        self.count.setText(f"{running} / {len(guests)} running")
        self.count.setStyleSheet("color: " + ("#45dc82" if running == len(guests) else "#fbbf74"))
        while self.rows.count():
            item = self.rows.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for guest in sorted(guests, key=lambda g: g["id"]):
            line = label(f"{guest['id']}  {guest['name']}  ·  {guest['status'].capitalize()}", "muted")
            line.setWordWrap(True)
            self.rows.addWidget(line)
        if not guests:
            self.rows.addWidget(label("No guests", "muted"))
