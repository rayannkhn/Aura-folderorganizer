"""
AI File Organizer - Main GUI (Part 1: Structure + Tabs 1-4)
"""
import sys, os, re
from pathlib import Path
from collections import Counter
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer
from PyQt5.QtGui import QColor, QBrush, QFont, QCursor
import qtawesome as qta
import matplotlib.pyplot as plt
import pyqtgraph as pg
import numpy as np
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from gui_widgets import (SuggestionCard, AnomalyCard, FutureJunkRow,
                         RenameRow, SchedulePanel, RadarWidget,
                         SecurityRiskCard, ArchiveSuggestionCard, SearchResultRow)

APP_THEME = """
QMainWindow,QDialog{background:#1E1E1E;}
QWidget{color:#CCC;font-family:'Inter','Segoe UI',sans-serif;font-size:13px;}
#Sidebar{background:#252526;border-right:1px solid #333;}
QPushButton#toolBtn{background:transparent;border:1px solid #444;border-radius:4px;padding:5px 10px;color:#CCC;}
QPushButton#toolBtn:hover{background:#333;border-color:#6C63FF;}
QTreeWidget{background:transparent;border:none;outline:none;}
QTreeWidget::item{padding:3px;}
QTreeWidget::item:selected{background:#37373D;}
QTabWidget::pane{border:none;background:#1E1E1E;}
QTabBar::tab{background:#252526;padding:10px 18px;border:none;color:#888;margin-right:2px;}
QTabBar::tab:selected{background:#1E1E1E;color:white;border-bottom:3px solid #6C63FF;}
QTabBar::tab:hover:!selected{background:#2D2D2D;color:#CCC;}
QPushButton{background:#6C63FF;color:white;border:none;padding:8px 16px;border-radius:5px;font-weight:bold;}
QPushButton:hover{background:#827AFC;}
QPushButton:pressed{background:#554DDB;}
QPushButton#accBtn{background:#6C63FF;}
QPushButton#accBtn:hover{background:#827AFC;}
QPushButton#rejBtn{background:transparent;border:1px solid #E81123;color:#E81123;}
QPushButton#rejBtn:hover{background:rgba(232,17,35,0.15);}
#SuggestionCard{background:#252526;border-radius:8px;border:1px solid #333;}
#SuggestionCard:hover{border-color:#6C63FF;}
QTableWidget{background:#1E1E1E;border:none;outline:none;}
QTableWidget::item{padding:5px;border-bottom:1px solid #2A2A2A;}
QTableWidget::item:selected{background:#37373D;}
QHeaderView::section{background:#252526;padding:8px;border:none;border-bottom:1px solid #333;font-weight:bold;color:#CCC;}
QProgressBar{border:none;background:#333;border-radius:3px;height:8px;}
QProgressBar::chunk{background:#6C63FF;border-radius:3px;}
#StatusBar{background:#6C63FF;color:white;}
#StatusBar QLabel{color:white;}
QLineEdit{background:#3C3C3C;border:1px solid #3C3C3C;border-radius:4px;padding:6px;color:#CCC;}
QLineEdit:focus{border-color:#6C63FF;}
QScrollArea{border:none;background:transparent;}
QScrollBar:vertical{border:none;background:#1E1E1E;width:8px;}
QScrollBar::handle:vertical{background:#444;border-radius:4px;min-height:20px;}
QScrollBar::handle:vertical:hover{background:#555;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
QLabel{color:#E0E0E0;}
QHeaderView::section{background:#252526;color:#CCC;}
"""


class ScannerThread(QThread):
    progress = pyqtSignal(int, str)
    file_found = pyqtSignal(dict)
    finished = pyqtSignal(object)

    def __init__(self, scanner, path):
        super().__init__()
        self.scanner = scanner
        self.path = path

    def run(self):
        self.progress.emit(5, "Starting scan...")
        self.scanner.scan_directory(self.path)
        self.progress.emit(60, "Detecting duplicates...")
        self.scanner.detect_duplicates()
        self.progress.emit(100, "Scan complete")
        self.finished.emit(self.scanner)


def _make_scroll_page(title, layout_ref_name, parent):
    """Helper: create a scrollable tab page with a header and return (page, scroll_layout)."""
    page = QWidget()
    outer = QVBoxLayout(page)
    outer.setContentsMargins(25, 25, 25, 15)
    hdr = QLabel(title)
    hdr.setFont(QFont("Inter", 18, QFont.Bold))
    hdr.setStyleSheet("color:white;")
    outer.addWidget(hdr)
    scroll = QScrollArea(); scroll.setWidgetResizable(True)
    container = QWidget()
    inner = QVBoxLayout(container)
    inner.setAlignment(Qt.AlignTop)
    inner.setSpacing(10)
    scroll.setWidget(container)
    outer.addWidget(scroll)
    return page, outer, inner


class AIOrganizerGUI(QMainWindow):
    def __init__(self, backend):
        super().__init__()
        self.backend = backend
        self.setWindowTitle("AI File Organizer")
        self.resize(1350, 900)
        self._build()
        self.setStyleSheet(APP_THEME)
        self.showMaximized()

    # ─── Layout ───────────────────────────────────────────────────────────────
    def _build(self):
        root_widget = QWidget()
        self.setCentralWidget(root_widget)
        root = QVBoxLayout(root_widget)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # NLP Command Bar (Feature 9)
        self._build_nlp_bar(root)

        body = QHBoxLayout()
        body.setSpacing(0)

        # Left Sidebar
        self._build_sidebar(body)

        # Main tab area
        self.tabs = QTabWidget()
        self.tabs.setIconSize(QSize(20, 20))
        self._build_tab_suggestions()
        self._build_tab_restructure()
        self._build_tab_duplicates()
        self._build_tab_backup()
        self._build_tab_stats()
        self._build_tab_relationships()
        self._build_tab_rename()
        self._build_tab_before_after()
        self._build_tab_settings()
        body.addWidget(self.tabs)
        root.addLayout(body)

        # Status bar
        self.status_bar = QStatusBar(); self.status_bar.setObjectName("StatusBar")
        self.setStatusBar(self.status_bar)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200); self.progress_bar.setTextVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        self.status_label = QLabel("Ready")
        self.status_bar.addWidget(self.status_label)

    # ─── NLP Bar (Feature 9) ──────────────────────────────────────────────────
    def _build_nlp_bar(self, parent_layout):
        bar_frame = QFrame()
        bar_frame.setStyleSheet("background:#252526;border-bottom:1px solid #333;")
        bar_layout = QHBoxLayout(bar_frame)
        bar_layout.setContentsMargins(15, 8, 15, 8)
        ico = QLabel(); ico.setPixmap(qta.icon('fa5s.search', color='#6C63FF').pixmap(20, 20))
        bar_layout.addWidget(ico)
        self.nlp_input = QLineEdit()
        self.nlp_input.setPlaceholderText("Search content e.g. 'find files containing password AND key' or ask AI...")
        self.nlp_input.setStyleSheet("background:transparent;border:none;font-size:14px;color:#CCC;")
        self.nlp_input.returnPressed.connect(self._run_nlp)
        self.nlp_input.installEventFilter(self)
        bar_layout.addWidget(self.nlp_input)
        btn = QPushButton("Run"); btn.setFixedWidth(60); btn.clicked.connect(self._run_nlp)
        bar_layout.addWidget(btn)
        parent_layout.addWidget(bar_frame)

        # Results panel (hidden by default)
        self.nlp_results_frame = QFrame()
        self.nlp_results_frame.setStyleSheet("background:#1A1A2E;border-bottom:1px solid #333;")
        self.nlp_results_frame.setMaximumHeight(200)
        nl = QVBoxLayout(self.nlp_results_frame)
        nl.setContentsMargins(15, 8, 15, 8)
        self.nlp_result_label = QLabel("")
        self.nlp_result_label.setWordWrap(True)
        nl.addWidget(self.nlp_result_label)
        self.nlp_results_table = QTableWidget(0, 3)
        self.nlp_results_table.setHorizontalHeaderLabels(["Filename", "Size", "Path"])
        self.nlp_results_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.nlp_results_table.setShowGrid(False); self.nlp_results_table.setMaximumHeight(150)
        nl.addWidget(self.nlp_results_table)
        self.nlp_results_frame.hide()
        parent_layout.addWidget(self.nlp_results_frame)

    # ─── Sidebar ──────────────────────────────────────────────────────────────
    def _build_sidebar(self, parent_layout):
        sidebar = QFrame(); sidebar.setObjectName("Sidebar"); sidebar.setFixedWidth(310)
        sl = QVBoxLayout(sidebar); sl.setContentsMargins(10, 10, 10, 10); sl.setSpacing(8)
        title = QLabel("EXPLORER")
        title.setFont(QFont("Inter", 10, QFont.Bold))
        title.setStyleSheet("color:#888;letter-spacing:2px;")
        sl.addWidget(title)
        grid = QGridLayout()
        grid.setSpacing(6)
        buttons = [
            (" Select", 'fa5s.folder-open', self.select_folder, 0, 0),
            (" Scan",   'fa5s.play',        self.start_scan,    0, 1),
            (" Export", 'fa5s.file-pdf',    self.export_report, 1, 0),
            (" Recovery",'fa5s.box',        self.view_recovery, 1, 1),
            (" Undo",   'fa5s.undo',        self.undo_action,   2, 0),
        ]
        for lbl, ico, fn, r, c in buttons:
            b = QPushButton(qta.icon(ico, color='#CCC'), lbl)
            b.setObjectName("toolBtn")
            b.clicked.connect(fn)
            b.setMinimumHeight(35)
            grid.addWidget(b, r, c)
        sl.addLayout(grid)
        
        # Radar Visual (Feature 4)
        self.radar = RadarWidget()
        sl.addWidget(self.radar)
        
        # Live scan counter label
        self.live_counter = QLabel("")
        self.live_counter.setStyleSheet("color:#6C63FF;font-size:11px;")
        sl.addWidget(self.live_counter)
        self.tree_widget = QTreeWidget(); self.tree_widget.setHeaderHidden(True)
        self.tree_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree_widget.customContextMenuRequested.connect(self.show_context_menu)
        sl.addWidget(self.tree_widget)
        parent_layout.addWidget(sidebar)

    # ─── Tab: Suggestions (junk + anomalies + future junk) ───────────────────
    def _build_tab_suggestions(self):
        page = QWidget()
        outer = QVBoxLayout(page); outer.setContentsMargins(25, 20, 25, 15); outer.setSpacing(10)

        # Section: Junk Suggestions
        hdr = QLabel("🧹 Junk Suggestions")
        hdr.setFont(QFont("Inter", 16, QFont.Bold))
        outer.addWidget(hdr)
        self.scroll_sugg = QScrollArea(); self.scroll_sugg.setWidgetResizable(True)
        self.cards_container = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setAlignment(Qt.AlignTop); self.cards_layout.setSpacing(10)
        self.scroll_sugg.setWidget(self.cards_container); self.scroll_sugg.setMaximumHeight(200)
        outer.addWidget(self.scroll_sugg)
        
        btn_apply = QPushButton("Apply Accepted"); btn_apply.clicked.connect(self.apply_suggestions)
        outer.addWidget(btn_apply)

        # Section: Anomalies
        outer.addWidget(QLabel("⚠️ Anomalies"))
        self.scroll_anomaly = QScrollArea(); self.scroll_anomaly.setWidgetResizable(True)
        self.anomaly_container = QWidget(); self.anomaly_layout = QVBoxLayout(self.anomaly_container)
        self.anomaly_layout.setAlignment(Qt.AlignTop); self.scroll_anomaly.setWidget(self.anomaly_container)
        self.scroll_anomaly.setMaximumHeight(150); outer.addWidget(self.scroll_anomaly)
        btn_fix_anom = QPushButton("Resolve All Anomalies"); btn_fix_anom.clicked.connect(self._resolve_all_anomalies)
        outer.addWidget(btn_fix_anom)

        # Section: Future Junk
        outer.addWidget(QLabel("📈 Predicted Future Junk"))
        self.scroll_future = QScrollArea(); self.scroll_future.setWidgetResizable(True)
        self.future_container = QWidget(); self.future_layout = QVBoxLayout(self.future_container)
        self.future_layout.setAlignment(Qt.AlignTop); self.scroll_future.setWidget(self.future_container)
        self.scroll_future.setMaximumHeight(150); outer.addWidget(self.scroll_future)
        btn_fix_future = QPushButton("Clear All Future Junk"); btn_fix_future.clicked.connect(self._resolve_all_future_junk)
        outer.addWidget(btn_fix_future)

        # Section: Security
        outer.addWidget(QLabel("🔐 Security Risks"))
        self.scroll_security = QScrollArea(); self.scroll_security.setWidgetResizable(True)
        self.security_container = QWidget(); self.security_layout = QVBoxLayout(self.security_container)
        self.security_layout.setAlignment(Qt.AlignTop); self.scroll_security.setWidget(self.security_container)
        self.scroll_security.setMaximumHeight(150); outer.addWidget(self.scroll_security)

        # Section: Archive (Feature 2)
        outer.addWidget(QLabel("📦 Smart Archive"))
        self.scroll_archive = QScrollArea(); self.scroll_archive.setWidgetResizable(True)
        self.archive_container = QWidget(); self.archive_layout = QVBoxLayout(self.archive_container)
        self.archive_layout.setAlignment(Qt.AlignTop); self.scroll_archive.setWidget(self.archive_container)
        self.scroll_archive.setMaximumHeight(150); outer.addWidget(self.scroll_archive)

        self.tabs.addTab(page, qta.icon('fa5s.magic', color='#6366F1'), "Suggestions")

    # ─── Tab: Smart Restructure ────────────────────────────────────────────────
    def _build_tab_restructure(self):
        page = QWidget(); ly = QVBoxLayout(page); ly.setContentsMargins(25, 25, 25, 15)
        hdr = QLabel("📁 Smart Restructure")
        hdr.setFont(QFont("Inter", 18, QFont.Bold))
        ly.addWidget(hdr)
        self.restructure_table = QTableWidget(0, 2)
        self.restructure_table.setHorizontalHeaderLabels(["Source File", "Target Directory"])
        self.restructure_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.restructure_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.restructure_table.setShowGrid(False)
        ly.addWidget(self.restructure_table, stretch=1)
        btn = QPushButton("Execute Restructure")
        btn.clicked.connect(self.execute_restructure); ly.addWidget(btn)
        self.tabs.addTab(page, qta.icon('fa5s.sitemap', color='#6366F1'), "Restructure")

    # ─── Tab: Duplicates ──────────────────────────────────────────────────────
    def _build_tab_duplicates(self):
        page = QWidget(); ly = QVBoxLayout(page); ly.setContentsMargins(25, 25, 25, 15)
        hdr = QLabel("👯 Duplicate Files")
        hdr.setFont(QFont("Inter", 18, QFont.Bold)); hdr.setStyleSheet("color:white;")
        ly.addWidget(hdr)
        self.duplicates_tree = QTreeWidget()
        self.duplicates_tree.setHeaderLabels(["File (✓=Keep)", "Size", "Path", "Accessed"])
        self.duplicates_tree.setColumnWidth(0, 300); ly.addWidget(self.duplicates_tree)
        btn = QPushButton(qta.icon('fa5s.trash', color='white'), " Move Unchecked to Recovery")
        btn.clicked.connect(self.resolve_duplicates); ly.addWidget(btn)
        self.tabs.addTab(page, qta.icon('fa5s.copy', color='#6C63FF'), "Duplicates")

    # ─── Tab: Backup (Feature 3) ──────────────────────────────────────────────
    def _build_tab_backup(self):
        page = QWidget(); ly = QVBoxLayout(page); ly.setContentsMargins(25, 25, 25, 15)
        hdr = QLabel("🌐 Cloud Backup Suggester")
        hdr.setFont(QFont("Inter", 18, QFont.Bold)); hdr.setStyleSheet("color:white;")
        ly.addWidget(hdr)
        
        self.backup_tree = QTreeWidget()
        self.backup_tree.setHeaderLabels(["File Group", "Priority", "Size"])
        ly.addWidget(self.backup_tree)
        
        bl = QHBoxLayout()
        self.backup_dest_input = QLineEdit(); self.backup_dest_input.setPlaceholderText("Backup destination path...")
        bl.addWidget(self.backup_dest_input)
        btn = QPushButton(qta.icon('fa5s.file-code', color='white'), " Generate Backup Script")
        btn.clicked.connect(self.generate_backup_script)
        bl.addWidget(btn); ly.addLayout(bl)
        
        self.tabs.addTab(page, qta.icon('fa5s.cloud-upload-alt', color='#6C63FF'), "Backup")

    # ─── Tab: Statistics + Trends ─────────────────────────────────────────────
    def _build_tab_stats(self):
        page, outer, ly = _make_scroll_page("📊 Dashboard", "stats_ly", self)
        
        self.fig = plt.figure(figsize=(10, 8), facecolor='#1E1E1E')
        self.canvas = FigureCanvas(self.fig); ly.addWidget(self.canvas)
        self.ax_pie  = self.fig.add_subplot(221)
        self.ax_bar  = self.fig.add_subplot(222)
        self.ax_trend= self.fig.add_subplot(212)
        
        # Stats summary labels
        self.anomaly_stats_label = QLabel("")
        self.anomaly_stats_label.setStyleSheet("color:#facc15;font-size:12px;")
        ly.addWidget(self.anomaly_stats_label)
        self.trend_summary_label = QLabel("")
        self.trend_summary_label.setStyleSheet("color:#4ade80;font-size:12px;")
        ly.addWidget(self.trend_summary_label)

        # Heatmap Section (Feature 6)
        sep_h = QFrame(); sep_h.setFrameShape(QFrame.HLine); sep_h.setStyleSheet("color:#333;")
        ly.addWidget(sep_h)
        hdr_h = QLabel("📅 Activity Heatmap")
        hdr_h.setFont(QFont("Inter", 16, QFont.Bold)); ly.addWidget(hdr_h)
        
        self.heatmap_fig = plt.figure(figsize=(12, 4), facecolor='#1E1E1E')
        self.heatmap_canvas = FigureCanvas(self.heatmap_fig)
        ly.addWidget(self.heatmap_canvas)
        
        self.heatmap_stats_label = QLabel("")
        self.heatmap_stats_label.setStyleSheet("color:#6C63FF;font-size:12px;")
        ly.addWidget(self.heatmap_stats_label)
        
        self.security_score_label = QLabel("")
        self.security_score_label.setStyleSheet("color:#f87171;font-size:14px;font-weight:bold;")
        ly.addWidget(self.security_score_label)
        
        self.tabs.addTab(page, qta.icon('fa5s.chart-pie', color='#6C63FF'), "Statistics")

    # ─── Tab: Relationships (Feature 2) ───────────────────────────────────────
    def _build_tab_relationships(self):
        page = QWidget(); ly = QVBoxLayout(page); ly.setContentsMargins(25, 25, 25, 15)
        hdr = QLabel("🕸️ AI Sunburst Explorer")
        hdr.setFont(QFont("Inter", 18, QFont.Bold)); hdr.setStyleSheet("color:white;")
        ly.addWidget(hdr)
        ly.addWidget(QLabel("Hierarchical view of your files. Inner rings = Folders, Outer rings = Files. Size = Storage impact."))
        
        self.rel_fig = plt.figure(figsize=(10, 10), facecolor='#1E1E1E')
        self.rel_canvas = FigureCanvas(self.rel_fig)
        ly.addWidget(self.rel_canvas)
        self.ax_rel = self.rel_fig.add_subplot(111, polar=True)
        self.ax_rel.axis('off')
        
        self.tabs.addTab(page, qta.icon('fa5s.project-diagram', color='#6C63FF'), "Relationships")

    # ─── Tab: Rename (Feature 8) ──────────────────────────────────────────────
    def _build_tab_rename(self):
        page = QWidget(); ly = QVBoxLayout(page); ly.setContentsMargins(25, 25, 25, 15)
        hdr = QLabel("✏️ Smart Rename")
        hdr.setFont(QFont("Inter", 18, QFont.Bold)); hdr.setStyleSheet("color:white;")
        ly.addWidget(hdr)
        ly.addWidget(QLabel("Files with bad names detected. Review and accept/skip each suggestion."))
        self.rename_scroll = QScrollArea(); self.rename_scroll.setWidgetResizable(True)
        self.rename_container = QWidget()
        self.rename_layout = QVBoxLayout(self.rename_container)
        self.rename_layout.setAlignment(Qt.AlignTop); self.rename_layout.setSpacing(10)
        self.rename_scroll.setWidget(self.rename_container)
        ly.addWidget(self.rename_scroll)
        self.tabs.addTab(page, qta.icon('fa5s.edit', color='#6C63FF'), "Rename")

    # ─── Tab: Before / After (Feature 5) ──────────────────────────────────────
    def _build_tab_before_after(self):
        page = QWidget(); ly = QVBoxLayout(page); ly.setContentsMargins(25, 25, 25, 15)
        hdr = QLabel("🛤️ Migration Flow (Before → After)")
        hdr.setFont(QFont("Inter", 18, QFont.Bold)); hdr.setStyleSheet("color:white;")
        ly.addWidget(hdr)
        ly.addWidget(QLabel("Sankey diagram showing how files moved from Original to Suggested folders."))
        
        self.ba_fig = plt.figure(figsize=(12, 8), facecolor='#1E1E1E')
        self.ba_canvas = FigureCanvas(self.ba_fig)
        ly.addWidget(self.ba_canvas)
        self.ax_sankey = self.ba_fig.add_subplot(111)
        
        bl = QHBoxLayout()
        reset_btn = QPushButton("Reset Baseline Scan")
        reset_btn.setFixedWidth(180); reset_btn.clicked.connect(self._reset_baseline)
        bl.addWidget(reset_btn); ly.addLayout(bl)
        
        self.tabs.addTab(page, qta.icon('fa5s.columns', color='#6C63FF'), "Before/After")

    # ─── Tab: Settings ────────────────────────────────────────────────────────
    def _build_tab_settings(self):
        page = QWidget(); ly = QVBoxLayout(page); ly.setContentsMargins(25, 25, 25, 15)
        hdr = QLabel("⚙️ Settings & Exclusions")
        hdr.setFont(QFont("Inter", 18, QFont.Bold)); hdr.setStyleSheet("color:white;")
        ly.addWidget(hdr)
        # Exclusion table
        self.exclusion_table = QTableWidget(0, 1)
        self.exclusion_table.setHorizontalHeaderLabels(["Excluded Paths"])
        self.exclusion_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.exclusion_table.setMaximumHeight(200)
        ly.addWidget(self.exclusion_table)
        hl = QHBoxLayout(); self.exclusion_input = QLineEdit()
        self.exclusion_input.setPlaceholderText("Enter folder path to exclude...")
        hl.addWidget(self.exclusion_input)
        btn_add = QPushButton("Add"); btn_add.clicked.connect(self.add_manual_exclusion)
        hl.addWidget(btn_add)
        btn_rm = QPushButton("Remove"); btn_rm.setObjectName("rejBtn")
        btn_rm.clicked.connect(self.remove_exclusion); hl.addWidget(btn_rm)
        ly.addLayout(hl)
        # Schedule panel (Feature 6)
        sep = QFrame(); sep.setFrameShape(QFrame.HLine); sep.setStyleSheet("color:#333;")
        ly.addWidget(sep)
        self.schedule_panel = SchedulePanel(); ly.addWidget(self.schedule_panel)
        ly.addStretch()
        self.tabs.addTab(page, qta.icon('fa5s.cog', color='#6C63FF'), "Settings")

    # ═══════════════════════════════════════════════════════════════════════════
    # ACTIONS & POPULATE METHODS
    # ═══════════════════════════════════════════════════════════════════════════

    def eventFilter(self, obj, event):
        from PyQt5.QtCore import QEvent
        if obj is self.nlp_input and event.type() == QEvent.KeyPress:
            if event.key() == Qt.Key_Up and self.backend.nlp_parser.history:
                self.nlp_input.setText(self.backend.nlp_parser.history[-1])
                return True
        return super().eventFilter(obj, event)

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Directory")
        if folder:
            self.backend.current_folder = folder
            self.status_label.setText(f"Selected: {Path(folder).name}")

    def start_scan(self):
        if not self.backend.current_folder:
            QMessageBox.warning(self, "Warning", "Select a folder first.")
            return
        self.radar.clear()
        self.live_counter.setText("Scanning…  0 files")
        self._live_count = 0
        self.thread = ScannerThread(self.backend.scanner, self.backend.current_folder)
        self.thread.progress.connect(lambda v, m: (self.progress_bar.setValue(v), self.status_label.setText(m)))
        self.thread.file_found.connect(self._on_file_found)
        self.thread.finished.connect(self.on_scan_finished)
        self.thread.start()

    def _on_file_found(self, f):
        """Feature 4: Live scan animation."""
        self._live_count += 1
        self.live_counter.setText(f"Scanning…  {self._live_count} files found")
        # Color code dots by extension if possible
        ext = Path(f['path']).suffix.lower()
        color = '#6C63FF'
        if ext in ['.pdf', '.doc', '.docx']: color = '#60a5fa'
        elif ext in ['.jpg', '.png', '.mp4']: color = '#4ade80'
        elif ext in ['.exe', '.msi', '.sh']: color = '#f87171'
        self.radar.add_dot(color)

    def on_scan_finished(self, scanner):
        mb = scanner.total_size / 1024 / 1024
        self.status_label.setText(f"Scanned {scanner.total_files} files ({mb:.1f} MB)")
        self.live_counter.setText(f"✓ {scanner.total_files} files scanned")
        self.progress_bar.setValue(0)
        self.backend.process_scanned_data()
        self.populate_gui()

    def export_report(self):
        """Feature 4: PDF Report Generator."""
        if not self.backend.current_folder:
            QMessageBox.warning(self, "Error", "Scan a folder first.")
            return
        # Capture current charts as temporary images for the report
        try:
            self.fig.savefig("temp_stats.png")
            self.rel_fig.savefig("temp_rel.png")
            self.ba_fig.savefig("temp_ba.png")
            path = self.backend.generate_full_report()
            QMessageBox.information(self, "Success", f"Report saved to:\n{path}")
            # Open PDF
            import subprocess, platform
            if platform.system() == 'Darwin':       # macOS
                subprocess.call(('open', path))
            elif platform.system() == 'Windows':    # Windows
                os.startfile(path)
            else:                                   # linux variants
                subprocess.call(('xdg-open', path))
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not generate report: {e}")

    def populate_gui(self):
        self._pop_tree()
        self._pop_cards()
        self._pop_anomalies()
        self._pop_future_junk()
        self._pop_security()
        self._pop_archive()
        self._pop_backup()
        self._pop_smart()
        self._pop_dupes()
        self._pop_stats()
        self._pop_heatmap()
        self._pop_relationships()
        self._pop_rename()
        self._pop_before_after()
        self._pop_exclusions()

    def undo_action(self):
        self.backend.undo_last_action()
        self.populate_gui()

    def view_recovery(self):
        if self.backend.current_folder:
            rp = Path(self.backend.current_folder) / "AI_Recovery"
            if rp.exists():
                os.system(f'xdg-open "{rp}"')
            else:
                QMessageBox.information(self, "Info", "Recovery folder is empty.")

    def _pop_tree(self):
        self.tree_widget.clear()
        if not self.backend.current_folder:
            return
        root_path = Path(self.backend.current_folder).resolve()
        root_item = QTreeWidgetItem(self.tree_widget, [root_path.name])
        root_item.setIcon(0, qta.icon('fa5s.folder', color='#6C63FF'))
        root_item.setExpanded(True)
        path_map = {str(root_path): root_item}
        for f in sorted(self.backend.scanner.files_data, key=lambda x: len(Path(x['path']).parts)):
            p = Path(f['path']).resolve()
            if p == root_path:
                continue
            parent = path_map.get(str(p.parent), root_item)
            item = QTreeWidgetItem(parent, [f['filename']])
            item.setData(0, Qt.UserRole, str(p))
            item.setData(1, Qt.UserRole, f.get('is_dir', False))
            if f.get('is_excluded'):
                item.setIcon(0, qta.icon('fa5s.ban', color='#666'))
                item.setForeground(0, QBrush(QColor("#666")))
            elif f.get('is_dir'):
                item.setIcon(0, qta.icon('fa5s.folder', color='#E8A838'))
            else:
                imp = f.get('importance', '')
                c = {"Important":"#4ade80","Junk":"#f87171","Rarely Used":"#facc15","Archivable":"#60a5fa"}.get(imp,"#CCC")
                item.setIcon(0, qta.icon('fa5s.file', color=c))
                item.setForeground(0, QBrush(QColor(c)))
            path_map[str(p)] = item

    def show_context_menu(self, pos):
        item = self.tree_widget.itemAt(pos)
        if not item:
            return
        if item.data(1, Qt.UserRole) and item.data(0, Qt.UserRole):
            menu = QMenu()
            act = QAction(qta.icon('fa5s.ban', color='#E81123'), "Exclude from scan", self)
            act.triggered.connect(lambda: self._exclude(item.data(0, Qt.UserRole)))
            menu.addAction(act)
            menu.exec_(self.tree_widget.viewport().mapToGlobal(pos))

    def _exclude(self, path):
        self.backend.add_exclusion(path)
        self._pop_exclusions()
        self.start_scan()

    def _pop_cards(self):
        while self.cards_layout.count():
            w = self.cards_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        for s in self.backend.junk_suggestions:
            self.cards_layout.addWidget(SuggestionCard(s, self.backend))

    def apply_suggestions(self):
        if not self.backend.pending_actions:
            QMessageBox.information(self, "Info", "No accepted suggestions.")
            return
        if QMessageBox.question(self, "Confirm", "Apply accepted suggestions? Files go to AI_Recovery.",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.backend.execute_actions()
            self.populate_gui()

    def _pop_anomalies(self):
        while self.anomaly_layout.count():
            w = self.anomaly_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        for a in self.backend.anomalies:
            self.anomaly_layout.addWidget(AnomalyCard(a, self.backend))

    def _resolve_all_anomalies(self):
        if not self.backend.anomalies: return
        if QMessageBox.question(self, "Confirm", f"Resolve all {len(self.backend.anomalies)} anomalies?",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            paths = [a['file']['path'] for a in self.backend.anomalies]
            self.backend.move_to_recovery(paths)
            self.populate_gui()

    def _resolve_all_future_junk(self):
        if not self.backend.future_junk: return
        if QMessageBox.question(self, "Confirm", f"Delete all {len(self.backend.future_junk[:15])} predicted junk files?",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            paths = [j['file']['path'] for j in self.backend.future_junk[:15]]
            self.backend.move_to_recovery(paths)
            self.populate_gui()

    def _pop_future_junk(self):
        while self.future_layout.count():
            w = self.future_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        for item in self.backend.future_junk[:15]:
            self.future_layout.addWidget(FutureJunkRow(item, self.backend))

    def _pop_smart(self):
        self.restructure_table.setRowCount(0)
        for i, m in enumerate(self.backend.folder_suggestions):
            self.restructure_table.insertRow(i)
            self.restructure_table.setItem(i, 0, QTableWidgetItem(Path(m['source']).name))
            self.restructure_table.setItem(i, 1, QTableWidgetItem(m['target']))

    def execute_restructure(self):
        if not self.backend.folder_suggestions:
            QMessageBox.information(self, "Info", "No suggestions available.")
            return
        if QMessageBox.question(self, "Confirm", f"Reorganize {len(self.backend.folder_suggestions)} files?",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.backend.execute_folder_restructure(self.backend.folder_suggestions)
            self.populate_gui()

    def _pop_dupes(self):
        self.duplicates_tree.clear()
        for g in self.backend.scanner.duplicates:
            gi = QTreeWidgetItem(self.duplicates_tree, [f"Hash: {g['hash'][:8]}…"])
            gi.setIcon(0, qta.icon('fa5s.clone', color='#888'))
            for f in g['files']:
                it = QTreeWidgetItem(gi, [f['filename'], f"{f['size']/1024:.1f} KB", f['path'], str(f['accessed_at'])])
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(0, Qt.Checked if f['path'] == g['suggested_keep'] else Qt.Unchecked)
            gi.setExpanded(True)

    def resolve_duplicates(self):
        if QMessageBox.question(self, "Confirm", "Move unchecked duplicates to recovery?",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            to_move = []
            for i in range(self.duplicates_tree.topLevelItemCount()):
                g = self.duplicates_tree.topLevelItem(i)
                for j in range(g.childCount()):
                    c = g.child(j)
                    if c.checkState(0) == Qt.Unchecked:
                        to_move.append(c.text(2))
            if to_move:
                self.backend.move_to_recovery(to_move)
                self.populate_gui()

    def _pop_stats(self):
        for ax in [self.ax_pie, self.ax_bar, self.ax_trend]:
            ax.clear()
            ax.set_facecolor('#1E1E1E')
            ax.tick_params(colors='#888')
            for s in ax.spines.values():
                s.set_edgecolor('#333')
        files = [f for f in self.backend.scanner.files_data if not f.get('is_dir')]
        if files:
            exts = [f['extension'] for f in files if f.get('extension')]
            ec = Counter(exts).most_common(5)
            if ec:
                colors = ['#6C63FF','#4ade80','#facc15','#f87171','#a78bfa'][:len(ec)]
                self.ax_pie.pie([x[1] for x in ec], labels=[x[0] for x in ec],
                                autopct='%1.1f%%', textprops={'color':'w', 'fontsize':8}, 
                                colors=colors, startangle=140, pctdistance=0.75, labeldistance=1.1)
                self.ax_pie.set_title("File Types", color='white', pad=10, fontsize=10)
            cc = Counter(f.get('cluster_label','Misc') for f in files)
            if cc:
                labels = list(cc.keys())
                values = list(cc.values())
                self.ax_bar.bar(labels, values, color='#6C63FF')
                self.ax_bar.set_title("Clusters", color='white', pad=10, fontsize=10)
                plt.setp(self.ax_bar.get_xticklabels(), rotation=25, ha='right', fontsize=8)
        ts, totals, junks, dups = self.backend.trend_analyzer.get_trend_data()
        if len(ts) >= 2:
            self.ax_trend.plot(ts, totals, color='#6C63FF', marker='o', label='Total', linewidth=1.5, markersize=4)
            self.ax_trend.plot(ts, junks,  color='#f87171', marker='s', label='Junk', linewidth=1, markersize=4)
            self.ax_trend.plot(ts, dups,   color='#facc15', marker='^', label='Duplicates', linewidth=1, markersize=4)
            self.ax_trend.set_title("Storage Trends (MB)", color='white', pad=10, fontsize=10)
            self.ax_trend.legend(facecolor='#252526', labelcolor='white', fontsize=8, loc='upper left')
            plt.setp(self.ax_trend.get_xticklabels(), rotation=20, ha='right', fontsize=8)
            summary = self.backend.trend_analyzer.get_summary()
            if summary:
                sign = "grew" if summary['junk_delta_mb'] > 0 else "shrank"
                self.trend_summary_label.setText(
                    f"Junk {sign} by {abs(summary['junk_delta_mb']):.1f} MB | Freed: {summary['total_freed_mb']:.1f} MB total")
        else:
            self.ax_trend.text(0.5, 0.5, "Scan again later to see trends",
                               ha='center', va='center', color='#888', transform=self.ax_trend.transAxes)
        self.anomaly_stats_label.setText(
            f"⚠️ Anomalies: {len(self.backend.anomalies)}  |  📈 Future junk predictions: {len(self.backend.future_junk)}")
        self.fig.subplots_adjust(hspace=0.5, wspace=0.3, top=0.9, bottom=0.1, left=0.1, right=0.9)
        self.canvas.draw()

    def _pop_relationships(self):
        """Redesigned: Hierarchical Sunburst Map."""
        self.ax_rel.clear()
        self.ax_rel.axis('off')
        
        files = [f for f in self.backend.scanner.files_data if not f.get('is_dir')]
        if not files: return
        
        # Build hierarchy
        hierarchy = {}
        for f in files:
            parts = Path(f['path']).relative_to(self.backend.current_folder).parts
            curr = hierarchy
            for p in parts:
                if p not in curr: curr[p] = {'size': 0, 'children': {}}
                curr[p]['size'] += f['size']
                curr = curr[p]['children']

        def draw_rings(node, start_angle, end_angle, depth, max_depth):
            if depth > 4: return # limit depth for clarity
            
            # Draw wedges for children
            total_size = sum(c['size'] for c in node.values())
            if total_size == 0: return
            
            curr_angle = start_angle
            for name, data in node.items():
                width = (data['size'] / total_size) * (end_angle - start_angle)
                
                # Color by depth and type
                color = plt.cm.viridis(depth / 5.0)
                if not data['children']: color = '#6C63FF' # Leaf file
                
                self.ax_rel.bar(curr_angle + width/2, 1, width=width, bottom=depth, 
                                color=color, alpha=0.8, edgecolor='#1E1E1E')
                
                # Add label if big enough
                if width > 0.2:
                    self.ax_rel.text(curr_angle + width/2, depth + 0.5, name[:10], 
                                     ha='center', va='center', color='white', fontsize=7, rotation=np.rad2deg(curr_angle+width/2)-90)
                
                draw_rings(data['children'], curr_angle, curr_angle + width, depth + 1, max_depth)
                curr_angle += width

        draw_rings(hierarchy, 0, 2*np.pi, 0, 4)
        self.rel_canvas.draw()

    def _pop_rename(self):
        while self.rename_layout.count():
            w = self.rename_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        for item in self.backend.rename_suggestions:
            self.rename_layout.addWidget(RenameRow(item, self.backend))

    def _pop_before_after(self):
        """Sankey Migration Flow: Visualizes the journey from Old to New structure."""
        self.ax_sankey.clear()
        self.ax_sankey.set_facecolor('#1E1E1E')
        
        before = self.backend.before_snapshot
        after = self.backend.scanner.files_data
        if not before or not after: return

        def get_top_folders(data):
            folders = Counter()
            for f in data:
                if not f.get('is_dir'):
                    rel = Path(f['path']).parent.name or "Root"
                    folders[rel] += 1
            return dict(folders.most_common(6))

        f_before = get_top_folders(before)
        f_after = get_top_folders(after)
        
        total = sum(f_before.values()) or 1
        y_b = np.linspace(0.1, 0.9, len(f_before))
        y_a = np.linspace(0.1, 0.9, len(f_after))
        
        for i, (name, count) in enumerate(f_before.items()):
            h = (count / total) * 0.15
            self.ax_sankey.add_patch(plt.Rectangle((0.1, y_b[i]-h/2), 0.1, h, color='#555', alpha=0.8))
            self.ax_sankey.text(0.08, y_b[i], name, color='white', ha='right', va='center', fontsize=8)
            
        for i, (name, count) in enumerate(f_after.items()):
            h = (count / total) * 0.15
            self.ax_sankey.add_patch(plt.Rectangle((0.8, y_a[i]-h/2), 0.1, h, color='#6C63FF', alpha=0.8))
            self.ax_sankey.text(0.92, y_a[i], name, color='white', ha='left', va='center', fontsize=8)

        # Draw flows between identical or related folder names
        for i, name_b in enumerate(f_before.keys()):
            for j, name_a in enumerate(f_after.keys()):
                if name_b == name_a or name_a in name_b or name_b in name_a:
                    x = np.linspace(0.2, 0.8, 20)
                    y = y_b[i] + (y_a[j] - y_b[i]) * (1 - np.cos(np.pi * (x - 0.2) / 0.6)) / 2
                    self.ax_sankey.fill_between(x, y-0.02, y+0.02, color='#6C63FF', alpha=0.2)

        self.ax_sankey.set_xlim(0, 1); self.ax_sankey.set_ylim(0, 1); self.ax_sankey.axis('off')
        self.ba_canvas.draw()

    def _reset_baseline(self):
        self.backend.reset_before_snapshot()
        self._pop_before_after()
        self.status_label.setText("Baseline state updated.")

    def _pop_exclusions(self):
        self.exclusion_table.setRowCount(0)
        for i, p in enumerate(self.backend.get_exclusions()):
            self.exclusion_table.insertRow(i)
            self.exclusion_table.setItem(i, 0, QTableWidgetItem(p))

    def add_manual_exclusion(self):
        p = self.exclusion_input.text().strip()
        if p and os.path.exists(p):
            self.backend.add_exclusion(Path(p).resolve().as_posix())
            self.exclusion_input.clear()
            self._pop_exclusions()
        else:
            QMessageBox.warning(self, "Error", "Invalid folder path.")

    def remove_exclusion(self):
        sel = self.exclusion_table.selectedItems()
        if sel:
            self.backend.remove_exclusion(sel[0].text())
            self._pop_exclusions()

    def _run_nlp(self):
        query = self.nlp_input.text().strip()
        if not query: return
        results = self.backend.nlp_query(query)
        self.nlp_results_frame.show()
        
        # Clear existing results
        self.nlp_results_table.setRowCount(0)
        
        if results is None:
            self.nlp_result_label.setText("❓ I didn't understand. Try 'find all .pdf files' or 'search inside files for secret'")
            return

        # Check if it's a content search (returns list of {file, matches})
        if results and isinstance(results[0], dict) and 'matches' in results[0]:
            self.nlp_result_label.setText(f"🔍 Content Search: Found matches in {len(results)} files")
            self.nlp_results_table.hide() 
            if not hasattr(self, 'search_scroll'):
                self.search_scroll = QScrollArea()
                self.search_scroll.setWidgetResizable(True)
                self.search_scroll.setMaximumHeight(120)
                self.search_cont = QWidget()
                self.search_ly = QVBoxLayout(self.search_cont)
                self.search_ly.setAlignment(Qt.AlignTop)
                self.search_scroll.setWidget(self.search_cont)
                self.nlp_results_frame.layout().addWidget(self.search_scroll)
            
            self.search_scroll.show()
            while self.search_ly.count():
                w = self.search_ly.takeAt(0).widget()
                if w: w.deleteLater()
            
            for res in results[:20]:
                self.search_ly.addWidget(SearchResultRow(res, self._on_search_click))
            return

        if hasattr(self, 'search_scroll'): self.search_scroll.hide()
        self.nlp_results_table.show()

        if results and isinstance(results[0], dict) and 'summary' in results[0]:
            self.nlp_result_label.setText(f"💡 {results[0]['summary']}")
            return

        self.nlp_result_label.setText(f"Found {len(results)} matching files.")
        for i, f in enumerate(results[:50]):
            self.nlp_results_table.insertRow(i)
            self.nlp_results_table.setItem(i, 0, QTableWidgetItem(f.get('filename', '')))
            self.nlp_results_table.setItem(i, 1, QTableWidgetItem(f"{f.get('size',0)/1024:.1f} KB"))
            self.nlp_results_table.setItem(i, 2, QTableWidgetItem(f.get('path', '')))

    def _pop_security(self):
        while self.security_layout.count():
            w = self.security_layout.takeAt(0).widget()
            if w: w.deleteLater()
        for r in self.backend.security_risks:
            self.security_layout.addWidget(SecurityRiskCard(r, self.backend))
        self.security_score_label.setText(f"🔐 Security Risks Found: {len(self.backend.security_risks)}")

    def _pop_archive(self):
        while self.archive_layout.count():
            w = self.archive_layout.takeAt(0).widget()
            if w: w.deleteLater()
        for s in self.backend.archive_suggestions:
            self.archive_layout.addWidget(ArchiveSuggestionCard(s, self.backend))

    def _pop_backup(self):
        self.backup_tree.clear()
        data = self.backend.backup_data
        if not data: return
        for cat in ['Critical', 'Optional', 'Not Needed']:
            if cat not in data: continue
            parent = QTreeWidgetItem(self.backup_tree, [f"{cat} Backup", "", f"{sum(f['size'] for f in data[cat])/1024/1024:.1f} MB"])
            color = "#f87171" if cat == "Critical" else ("#facc15" if cat == "Optional" else "#888")
            parent.setForeground(0, QBrush(QColor(color)))
            for f in data[cat][:50]:
                QTreeWidgetItem(parent, [f['filename'], cat, f"{f['size']/1024:.1f} KB"])
        self.backup_tree.expandAll()

    def generate_backup_script(self):
        dest = self.backup_dest_input.text().strip()
        if not dest:
            QMessageBox.warning(self, "Error", "Provide a destination path.")
            return
        sh, bat = self.backend.backup_suggester.generate_script(self.backend.backup_data.get('Critical', []), dest)
        QMessageBox.information(self, "Success", f"Backup scripts generated: {sh}, {bat}")

    def _pop_heatmap(self):
        if not self.backend.heatmap_activity: return
        self.heatmap_fig.clear()
        self.backend.heatmap_gen.draw_heatmap(self.backend.heatmap_activity)
        self.heatmap_canvas.draw()
        day, month, streak = self.backend.heatmap_gen.get_stats(self.backend.heatmap_activity)
        self.heatmap_stats_label.setText(f"🔥 Current Streak: {streak} days | Busiest Day: {day} | Busiest Month: {month}")

    def _on_search_click(self, path):
        """Scroll to and select the file in the tree."""
        items = self.tree_widget.findItems(Path(path).name, Qt.MatchRecursive, 0)
        for it in items:
            if it.data(0, Qt.UserRole) == path:
                self.tree_widget.setCurrentItem(it)
                self.tree_widget.scrollToItem(it)
                break
        self.nlp_results_table.setRowCount(0)
        for i, f in enumerate(results[:50]):
            self.nlp_results_table.insertRow(i)
            self.nlp_results_table.setItem(i, 0, QTableWidgetItem(f.get('filename', '')))
            self.nlp_results_table.setItem(i, 1, QTableWidgetItem(f"{f.get('size',0)/1024:.1f} KB"))
            self.nlp_results_table.setItem(i, 2, QTableWidgetItem(f.get('path', '')))
