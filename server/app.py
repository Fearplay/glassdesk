import atexit
import logging
import socket
import sys

from PyQt6.QtWidgets import QApplication

from server.gui.main_window import MainWindow
from server.network.web_server import WebServer
from server.network.tls import TLSManager
from server.security.auth import TokenAuth
from server.security.rate_limiter import RateLimiter
from server.security.session import SessionManager
from server.capture.screen import ScreenCapture

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def detect_lan_ip() -> str:
    """Detect the LAN IP using a UDP socket trick (no traffic sent)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        pass
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return "127.0.0.1"


class Application:
    def __init__(self):
        self._auth = TokenAuth()
        self._rate_limiter = RateLimiter()
        self._session_mgr = SessionManager()
        self._tls = TLSManager()
        self._screen = ScreenCapture()
        self._web_server: WebServer | None = None
        self._window: MainWindow | None = None
        self._lan_ip: str = ""

        atexit.register(self._cleanup)

    def _build_url(self) -> str:
        port = self._window.settings["port"] if self._window else 8443
        return f"https://{self._lan_ip}:{port}/?token={self._auth.token}"

    def start_server(self) -> None:
        if self._web_server:
            return

        settings = self._window.settings if self._window else {}
        port = settings.get("port", 8443)
        quality = settings.get("quality", 50)
        max_fps = settings.get("max_fps", 15)
        input_mode = settings.get("input_mode", "full")
        max_clients = settings.get("max_clients", 2)
        monitor = settings.get("monitor", 1)

        self._screen.quality = quality
        self._screen.max_fps = max_fps
        self._screen.monitor_index = monitor
        self._session_mgr.max_clients = max_clients

        self._lan_ip = detect_lan_ip()

        cert_path, key_path = self._tls.generate(self._lan_ip)
        self._log(f"TLS cert generated at {cert_path}")

        self._web_server = WebServer(
            auth=self._auth,
            rate_limiter=self._rate_limiter,
            session_mgr=self._session_mgr,
            tls=self._tls,
            screen=self._screen,
            port=port,
            on_client_connected=self._on_client_connected,
            on_client_disconnected=self._on_client_disconnected,
            on_stats_update=self._on_stats_update,
            on_log=self._log,
            input_mode=input_mode,
        )
        self._web_server.start()

        url = self._build_url()
        if self._window:
            self._window.display_url(url)
        self._log(f"Server started on {self._lan_ip}:{port}")

    def stop_server(self) -> None:
        if self._web_server:
            self._screen.stop()
            self._web_server.stop()
            self._web_server = None
            self._tls.cleanup()
            self._log("Server stopped and TLS cleaned up")

    def regenerate_token(self) -> None:
        new_token = self._auth.regenerate()
        self._log("Token regenerated — old connections will be rejected")
        if self._web_server:
            self._web_server.disconnect_all()
        if self._window and self._lan_ip:
            self._window.display_url(self._build_url())

    def disconnect_all(self) -> None:
        if self._web_server:
            self._web_server.disconnect_all(permanent=True)
            self._log("All clients disconnected — new connections blocked")

    def allow_connections(self) -> None:
        if self._web_server:
            self._web_server.set_accepting(True)
            self._log("Connections re-enabled")

    def on_settings_changed(self, settings: dict) -> None:
        self._screen.quality = settings.get("quality", 50)
        self._screen.max_fps = settings.get("max_fps", 15)
        self._screen.monitor_index = settings.get("monitor", 1)
        self._session_mgr.max_clients = settings.get("max_clients", 2)
        if self._web_server:
            self._web_server.set_input_mode(settings.get("input_mode", "full"))
        self._log(f"Settings applied: monitor={self._screen.monitor_index}, "
                   f"quality={self._screen.quality}, "
                   f"fps={self._screen.max_fps}, "
                   f"mode={settings.get('input_mode', 'full')}")

    def _on_client_connected(self, peer: str, session_id: str) -> None:
        if self._window:
            self._window.thread_safe_client_connected(peer, session_id)

    def _on_client_disconnected(self, peer: str, session_id: str) -> None:
        if self._window:
            self._window.thread_safe_client_disconnected(peer, session_id)

    def _on_stats_update(self, fps: float, bw: float, clients: int) -> None:
        if self._window:
            self._window.thread_safe_stats(fps, bw, clients)

    def _log(self, msg: str) -> None:
        logger.info(msg)
        if self._window:
            self._window.thread_safe_log(msg)

    def _cleanup(self) -> None:
        self.stop_server()

    def run(self, app: QApplication) -> int:
        self._window = MainWindow()
        self._window.set_callbacks(
            on_start=self.start_server,
            on_stop=self.stop_server,
            on_regenerate=self.regenerate_token,
            on_disconnect_all=self.disconnect_all,
            on_allow_connections=self.allow_connections,
            on_settings_changed=self.on_settings_changed,
        )
        self._window.show()
        return app.exec()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("LAN Remote Desktop")
    application = Application()
    return application.run(app)
