import time

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QTextEdit, QToolBar, QSplitter,
)
from PyQt6.QtCore import Qt, pyqtSignal, pyqtSlot, QMetaObject, Q_ARG
from PyQt6.QtGui import QAction

from server.gui.qr_widget import QRWidget
from server.gui.status_panel import StatusPanel
from server.gui.settings_dialog import SettingsDialog


class MainWindow(QMainWindow):
    log_signal = pyqtSignal(str)
    stats_signal = pyqtSignal(float, float, int)
    client_connected_signal = pyqtSignal(str, str)
    client_disconnected_signal = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("LAN Remote Desktop")
        self.setMinimumSize(700, 500)
        self._apply_dark_theme()

        self._settings = {
            "monitor": 1,
            "port": 8443,
            "quality": 50,
            "max_fps": 15,
            "input_mode": "full",
            "max_clients": 2,
        }

        self._on_start = None
        self._on_stop = None
        self._on_regenerate = None
        self._on_disconnect_all = None
        self._on_allow_connections = None
        self._on_settings_changed = None
        self._running = False
        self._connections_blocked = False

        self._build_toolbar()
        self._build_ui()
        self._connect_signals()

    def _apply_dark_theme(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #0f0f13; color: #e0e0e8; }
            QToolBar { background: #1a1a24; border-bottom: 1px solid #2a2a3a; spacing: 6px; padding: 4px; }
            QPushButton {
                background: #2a2a3a; color: #e0e0e8; border: 1px solid #3a3a4a;
                border-radius: 6px; padding: 6px 14px; font-size: 13px;
            }
            QPushButton:hover { background: #6c8cff; border-color: #6c8cff; }
            QPushButton:pressed { opacity: 0.8; }
            QPushButton:disabled { background: #1a1a24; color: #555; }
            QTextEdit {
                background: #12121a; color: #a0a0b8; border: 1px solid #2a2a3a;
                border-radius: 6px; font-family: Consolas, monospace; font-size: 12px;
                padding: 6px;
            }
            QSplitter::handle { background: #2a2a3a; }
        """)

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Actions")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self._btn_start = QPushButton("Start Server")
        self._btn_start.clicked.connect(self._on_start_clicked)
        toolbar.addWidget(self._btn_start)

        self._btn_regenerate = QPushButton("New Token")
        self._btn_regenerate.setEnabled(False)
        self._btn_regenerate.clicked.connect(self._on_regenerate_clicked)
        toolbar.addWidget(self._btn_regenerate)

        self._btn_disconnect = QPushButton("Disconnect All")
        self._btn_disconnect.setEnabled(False)
        self._btn_disconnect.clicked.connect(self._on_disconnect_clicked)
        toolbar.addWidget(self._btn_disconnect)

        spacer = QWidget()
        spacer.setFixedWidth(20)
        toolbar.addWidget(spacer)

        self._btn_settings = QPushButton("Settings")
        self._btn_settings.clicked.connect(self._on_settings_clicked)
        toolbar.addWidget(self._btn_settings)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Orientation.Vertical)

        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        top_layout.setContentsMargins(16, 16, 16, 8)

        self._qr_widget = QRWidget()
        top_layout.addWidget(self._qr_widget, stretch=1)

        self._status_panel = StatusPanel()
        top_layout.addWidget(self._status_panel, stretch=1)

        splitter.addWidget(top_widget)

        self._log_edit = QTextEdit()
        self._log_edit.setReadOnly(True)
        self._log_edit.setPlaceholderText("Server log...")
        splitter.addWidget(self._log_edit)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        root_layout.addWidget(splitter)

    def _connect_signals(self) -> None:
        self.log_signal.connect(self._append_log)
        self.stats_signal.connect(self._update_stats)
        self.client_connected_signal.connect(self._on_client_connected)
        self.client_disconnected_signal.connect(self._on_client_disconnected)

    @pyqtSlot(str)
    def _append_log(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        self._log_edit.append(f"[{ts}] {msg}")
        sb = self._log_edit.verticalScrollBar()
        sb.setValue(sb.maximum())

    @pyqtSlot(float, float, int)
    def _update_stats(self, fps: float, bw: float, clients: int) -> None:
        self._status_panel.set_fps(fps)
        self._status_panel.set_bandwidth(bw)
        self._status_panel.set_clients(clients)

    @pyqtSlot(str, str)
    def _on_client_connected(self, peer: str, session_id: str) -> None:
        self._append_log(f"Client connected: {peer}")

    @pyqtSlot(str, str)
    def _on_client_disconnected(self, peer: str, session_id: str) -> None:
        self._append_log(f"Client disconnected: {peer}")

    def _on_start_clicked(self) -> None:
        if not self._running:
            self._running = True
            self._btn_start.setText("Stop Server")
            self._btn_regenerate.setEnabled(True)
            self._btn_disconnect.setEnabled(True)
            if self._on_start:
                self._on_start()
        else:
            self._running = False
            self._btn_start.setText("Start Server")
            self._btn_regenerate.setEnabled(False)
            self._btn_disconnect.setEnabled(False)
            self._qr_widget.clear()
            self._status_panel.set_address("Not started")
            if self._on_stop:
                self._on_stop()

    def _on_regenerate_clicked(self) -> None:
        if self._on_regenerate:
            self._on_regenerate()

    def _on_disconnect_clicked(self) -> None:
        if not self._connections_blocked:
            if self._on_disconnect_all:
                self._on_disconnect_all()
            self._connections_blocked = True
            self._btn_disconnect.setText("Allow Connections")
        else:
            if self._on_allow_connections:
                self._on_allow_connections()
            self._connections_blocked = False
            self._btn_disconnect.setText("Disconnect All")

    def _on_settings_clicked(self) -> None:
        dlg = SettingsDialog(self._settings, self)
        if dlg.exec():
            self._settings = dlg.get_values()
            self._append_log(f"Settings updated: {self._settings}")
            if self._on_settings_changed:
                self._on_settings_changed(self._settings)

    # --- Public API for the orchestrator ---

    def set_callbacks(self, on_start=None, on_stop=None, on_regenerate=None,
                      on_disconnect_all=None, on_allow_connections=None,
                      on_settings_changed=None):
        self._on_start = on_start
        self._on_stop = on_stop
        self._on_regenerate = on_regenerate
        self._on_disconnect_all = on_disconnect_all
        self._on_allow_connections = on_allow_connections
        self._on_settings_changed = on_settings_changed

    def display_url(self, url: str) -> None:
        self._qr_widget.set_url(url)
        self._status_panel.set_address(url.split("?")[0])
        self._append_log(f"Server URL: {url}")

    def thread_safe_log(self, msg: str) -> None:
        self.log_signal.emit(msg)

    def thread_safe_stats(self, fps: float, bw: float, clients: int) -> None:
        self.stats_signal.emit(fps, bw, clients)

    def thread_safe_client_connected(self, peer: str, session_id: str) -> None:
        self.client_connected_signal.emit(peer, session_id)

    def thread_safe_client_disconnected(self, peer: str, session_id: str) -> None:
        self.client_disconnected_signal.emit(peer, session_id)

    @property
    def settings(self) -> dict:
        return dict(self._settings)

    def closeEvent(self, event) -> None:
        if self._running and self._on_stop:
            self._on_stop()
        event.accept()
