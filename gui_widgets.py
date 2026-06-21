"""GUI helpers and new-feature widgets for AI File Organizer."""
import os, re
from pathlib import Path
from datetime import datetime, timedelta
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QTimer
from PyQt5.QtGui import QColor, QBrush, QFont, QCursor
import qtawesome as qta
from scheduler import load_schedule, save_schedule

# ── Suggestion Card (existing) ────────────────────────────────────────────────
class SuggestionCard(QFrame):
    def __init__(self, suggestion, backend):
        super().__init__()
        self.setObjectName("SuggestionCard"); self.setFixedHeight(100)
        ly = QHBoxLayout(self); ly.setContentsMargins(15,12,15,12)
        ico = QLabel(); ico.setPixmap(qta.icon('fa5s.file-alt',color='#6C63FF').pixmap(32,32))
        ico.setFixedWidth(45); ly.addWidget(ico)
        info = QVBoxLayout()
        n = QLabel(Path(suggestion['file']['path']).name)
        n.setFont(QFont("Inter",11,QFont.Bold)); n.setStyleSheet("color:#E0E0E0;")
        r = QLabel(suggestion['reason']); r.setStyleSheet("color:#888;")
        conf = suggestion.get('file',{}).get('confidence',0)
        c = QLabel(f"Confidence: {conf:.1f}%"); c.setStyleSheet("color:#6C63FF;font-weight:bold;")
        info.addWidget(n); info.addWidget(r); info.addWidget(c)
        ly.addLayout(info,stretch=1)
        bts = QVBoxLayout()
        acc = QPushButton("Accept"); acc.setObjectName("accBtn")
        acc.clicked.connect(lambda: (backend.mark_suggestion(suggestion,"accept"), self.hide()))
        rej = QPushButton("Reject"); rej.setObjectName("rejBtn")
        rej.clicked.connect(lambda: (backend.mark_suggestion(suggestion,"reject"), self.hide()))
        bts.addWidget(acc); bts.addWidget(rej); ly.addLayout(bts)

# ── Anomaly Card ──────────────────────────────────────────────────────────────
class AnomalyCard(QFrame):
    def __init__(self, anomaly, backend):
        super().__init__()
        self.setObjectName("SuggestionCard"); self.setFixedHeight(80)
        ly = QHBoxLayout(self); ly.setContentsMargins(15,12,15,12)
        ico = QLabel(); ico.setPixmap(qta.icon('fa5s.exclamation-triangle',color='#facc15').pixmap(28,28))
        ico.setFixedWidth(40); ly.addWidget(ico)
        info = QVBoxLayout()
        n = QLabel(Path(anomaly['file']['path']).name)
        n.setFont(QFont("Inter",11,QFont.Bold)); n.setStyleSheet("color:#E0E0E0;")
        r = QLabel(f"⚠️ {anomaly['reason']}"); r.setStyleSheet("color:#facc15;")
        info.addWidget(n); info.addWidget(r); ly.addLayout(info, stretch=1)
        
        btn = QPushButton("Fix Now"); btn.setObjectName("accBtn")
        btn.clicked.connect(lambda: (backend.move_to_recovery([anomaly['file']['path']]), self.hide()))
        ly.addWidget(btn)

# ── Future Junk Row ───────────────────────────────────────────────────────────
class FutureJunkRow(QFrame):
    def __init__(self, item, backend):
        super().__init__()
        self.setObjectName("SuggestionCard"); self.setFixedHeight(75)
        ly = QHBoxLayout(self); ly.setContentsMargins(15,8,15,8)
        name = QLabel(Path(item['file']['path']).name)
        name.setFont(QFont("Inter",11,QFont.Bold)); name.setStyleSheet("color:#E0E0E0;"); name.setFixedWidth(200)
        ly.addWidget(name)
        pct = int(item['junk_score'])
        bar = QProgressBar(); bar.setValue(pct); bar.setTextVisible(True)
        bar.setFormat(f"Junk: {pct}%")
        if pct >= 70: bar.setStyleSheet("QProgressBar::chunk{background:#f87171;}")
        elif pct >= 40: bar.setStyleSheet("QProgressBar::chunk{background:#facc15;}")
        else: bar.setStyleSheet("QProgressBar::chunk{background:#4ade80;}")
        ly.addWidget(bar, stretch=1)
        
        btn = QPushButton("Delete"); btn.setObjectName("rejBtn")
        btn.clicked.connect(lambda: (backend.move_to_recovery([item['file']['path']]), self.hide()))
        ly.addWidget(btn)

# ── Rename Row ────────────────────────────────────────────────────────────────
class RenameRow(QFrame):
    accepted = pyqtSignal(str, str)  # old_path, new_name
    def __init__(self, item, backend):
        super().__init__()
        self.item = item; self.backend = backend
        self.setObjectName("SuggestionCard"); self.setFixedHeight(90)
        ly = QHBoxLayout(self); ly.setContentsMargins(15,10,15,10)
        info = QVBoxLayout()
        info.addWidget(QLabel(f"Old: {item['old_name']}"))
        sub = QLabel(f"Reason: {item['reason']}"); sub.setStyleSheet("color:#888;font-size:11px;")
        info.addWidget(sub); ly.addLayout(info, stretch=1)
        self.name_edit = QLineEdit(item['suggested_name'])
        self.name_edit.setFixedWidth(280); ly.addWidget(self.name_edit)
        acc = QPushButton("Rename"); acc.setObjectName("accBtn")
        acc.clicked.connect(self._accept)
        skip = QPushButton("Skip"); skip.setObjectName("rejBtn")
        skip.clicked.connect(self.hide)
        ly.addWidget(acc); ly.addWidget(skip)
    def _accept(self):
        new_name = self.name_edit.text().strip()
        if new_name:
            self.backend.execute_renames([{'file': self.item['file'], 'new_name': new_name}])
            self.hide()

# ── Security Risk Card (Feature 1) ────────────────────────────────────────────
class SecurityRiskCard(QFrame):
    def __init__(self, risk_data, backend):
        super().__init__()
        self.setObjectName("SuggestionCard"); self.setFixedHeight(110)
        ly = QHBoxLayout(self); ly.setContentsMargins(15,10,15,10)
        ico = QLabel(); color = '#f87171' if any(r['severity']=='Critical' for r in risk_data['risks']) else '#facc15'
        ico.setPixmap(qta.icon('fa5s.lock', color=color).pixmap(32,32))
        ly.addWidget(ico)
        info = QVBoxLayout()
        n = QLabel(Path(risk_data['file']['path']).name)
        n.setFont(QFont("Inter",11,QFont.Bold)); n.setStyleSheet("color:#E0E0E0;")
        info.addWidget(n)
        types = ", ".join([r['type'] for r in risk_data['risks']])
        r = QLabel(f"Detected: {types}"); r.setStyleSheet("color:#888;font-size:11px;")
        info.addWidget(r)
        sev = "Critical" if any(r['severity']=='Critical' for r in risk_data['risks']) else "Warning"
        s = QLabel(f"Severity: {sev}"); s.setStyleSheet(f"color:{color};font-weight:bold;")
        info.addWidget(s)
        ly.addLayout(info, stretch=1)
        btn_ly = QVBoxLayout()
        enc = QPushButton("Encrypt"); enc.setObjectName("accBtn")
        enc.clicked.connect(lambda: self.hide())
        dele = QPushButton("Delete"); dele.setObjectName("rejBtn")
        dele.clicked.connect(lambda: (backend.move_to_recovery([risk_data['file']['path']]), self.hide()))
        btn_ly.addWidget(enc); btn_ly.addWidget(dele)
        ly.addLayout(btn_ly)

# ── Archive Suggestion Card (Feature 2) ───────────────────────────────────────
class ArchiveSuggestionCard(QFrame):
    def __init__(self, suggestion, backend):
        super().__init__()
        self.setObjectName("SuggestionCard"); self.setFixedHeight(95)
        ly = QHBoxLayout(self); ly.setContentsMargins(15,10,15,10)
        ico = QLabel(); ico.setPixmap(qta.icon('fa5s.file-archive', color='#a78bfa').pixmap(32,32))
        ly.addWidget(ico)
        info = QVBoxLayout()
        info.addWidget(QLabel(suggestion['reason']))
        c = QLabel(f"Category: {suggestion['category']}"); c.setStyleSheet("color:#888;font-size:11px;")
        info.addWidget(c)
        ly.addLayout(info, stretch=1)
        btn = QPushButton("Archive Now"); btn.setObjectName("accBtn")
        btn.clicked.connect(lambda: (backend.execute_archive(suggestion), self.hide()))
        ly.addWidget(btn)

# ── Search Result Row (Feature 5) ─────────────────────────────────────────────
class SearchResultRow(QFrame):
    def __init__(self, result, on_click_callback):
        super().__init__()
        self.setObjectName("SuggestionCard"); self.setFixedHeight(80)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        ly = QVBoxLayout(self); ly.setContentsMargins(15,8,15,8)
        header = QHBoxLayout()
        name = QLabel(Path(result['file']['path']).name)
        name.setFont(QFont("Inter",10,QFont.Bold)); name.setStyleSheet("color:#6C63FF;")
        header.addWidget(name); header.addStretch()
        ly.addLayout(header)
        m = result['matches'][0]
        ctx = QLabel(f"L{m['line_num']}: {m['context'][:100]}...")
        ctx.setStyleSheet("color:#888;font-size:11px;font-family:monospace;")
        ly.addWidget(ctx)
        self.mousePressEvent = lambda e: on_click_callback(result['file']['path'])

# ── Existing Widgets ──────────────────────────────────────────────────────────
class SchedulePanel(QWidget):
    def __init__(self):
        super().__init__()
        ly = QVBoxLayout(self)
        ly.addWidget(QLabel("📅 Scheduled Auto Scan"))
        self.enabled_cb = QCheckBox("Enable scheduled scanning")
        ly.addWidget(self.enabled_cb)
        fl = QFormLayout()
        self.folder_edit = QLineEdit(); self.folder_edit.setPlaceholderText("Folder to scan...")
        fl.addRow("Folder:", self.folder_edit)
        self.freq_combo = QComboBox(); self.freq_combo.addItems(["daily","weekly","monthly"])
        fl.addRow("Frequency:", self.freq_combo)
        self.time_edit = QLineEdit("09:00"); fl.addRow("Time (HH:MM):", self.time_edit)
        ly.addLayout(fl)
        btn = QPushButton("Save Schedule"); btn.clicked.connect(self._save)
        ly.addWidget(btn)
        self.status_lbl = QLabel(""); ly.addWidget(self.status_lbl)
        self._load()
    def _load(self):
        s = load_schedule()
        self.enabled_cb.setChecked(s.get('enabled', False))
        self.folder_edit.setText(s.get('folder', ''))
        idx = ["daily","weekly","monthly"].index(s.get('frequency','daily'))
        self.freq_combo.setCurrentIndex(idx)
        self.time_edit.setText(s.get('time_of_day','09:00'))
        last = s.get('last_scan','Never'); nxt = s.get('next_scan','Not set')
        self.status_lbl.setText(f"Last: {last[:16]} | Next: {nxt[:16]}")
    def _save(self):
        folder = self.folder_edit.text().strip(); freq = self.freq_combo.currentText(); tod = self.time_edit.text().strip()
        deltas = {'daily': timedelta(days=1), 'weekly': timedelta(weeks=1), 'monthly': timedelta(days=30)}
        nxt = (datetime.now() + deltas[freq]).isoformat()
        save_schedule({'enabled': self.enabled_cb.isChecked(), 'folder': folder, 'frequency': freq, 'time_of_day': tod, 'last_scan': 'Never', 'next_scan': nxt})
        self.status_lbl.setText("Schedule saved!")

class RadarWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(290, 200)
        self.dots = []; self.angle = 0
        self.timer = QTimer(self); self.timer.timeout.connect(self._update_sweep); self.timer.start(30)
    def _update_sweep(self):
        self.angle = (self.angle + 4) % 360
        self.update()
    def add_dot(self, color_hex='#6C63FF'):
        import random, numpy as np
        r = random.uniform(5, 85); a = random.uniform(0, 2*np.pi)
        self.dots.append({'x': 145 + r*np.cos(a), 'y': 100 + r*np.sin(a), 'color': color_hex})
        if len(self.dots) > 150: self.dots.pop(0)
        self.update()
    def clear(self): self.dots = []; self.update()
    def paintEvent(self, event):
        from PyQt5.QtGui import QPainter, QPen, QColor, QBrush, QRadialGradient
        from PyQt5.QtCore import QPointF
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        cx, cy = 145, 100; grad = QRadialGradient(QPointF(cx, cy), 90)
        grad.setColorAt(0, QColor(30, 30, 30)); grad.setColorAt(1, QColor(25, 25, 26))
        p.setBrush(QBrush(grad)); p.setPen(Qt.NoPen); p.drawEllipse(cx-90, cy-90, 180, 180)
        p.setPen(QPen(QColor(60, 60, 60, 100), 1))
        p.drawEllipse(cx-85, cy-85, 170, 170); p.drawEllipse(cx-55, cy-55, 110, 110); p.drawEllipse(cx-25, cy-25, 50, 50)
        import numpy as np
        p.setPen(QPen(QColor("#6C63FF"), 2)); rad = np.deg2rad(self.angle)
        p.drawLine(cx, cy, int(cx + 85*np.cos(rad)), int(cy + 85*np.sin(rad)))
        for d in self.dots:
            p.setBrush(QBrush(QColor(d['color']))); p.setPen(Qt.NoPen)
            p.drawEllipse(int(d['x']-2), int(d['y']-2), 4, 4)
