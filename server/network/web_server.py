import asyncio
import logging
import threading
from pathlib import Path

from aiohttp import web

from server.network.tls import TLSManager
from server.network.websocket_handler import WebSocketHandler
from server.security.auth import TokenAuth
from server.security.rate_limiter import RateLimiter
from server.security.session import SessionManager
from server.capture.screen import ScreenCapture

logger = logging.getLogger(__name__)

CLIENT_DIR = Path(__file__).resolve().parent.parent.parent / "client"


class WebServer:
    def __init__(
        self,
        auth: TokenAuth,
        rate_limiter: RateLimiter,
        session_mgr: SessionManager,
        tls: TLSManager,
        screen: ScreenCapture,
        port: int = 8443,
        on_client_connected=None,
        on_client_disconnected=None,
        on_stats_update=None,
        on_log=None,
        input_mode: str = "full",
    ):
        self._auth = auth
        self._rate_limiter = rate_limiter
        self._tls = tls
        self._port = port
        self._on_log = on_log

        self._ws_handler = WebSocketHandler(
            auth=auth,
            rate_limiter=rate_limiter,
            session_mgr=session_mgr,
            screen=screen,
            on_client_connected=on_client_connected,
            on_client_disconnected=on_client_disconnected,
            on_stats_update=on_stats_update,
            input_mode=input_mode,
        )

        self._app: web.Application | None = None
        self._runner: web.AppRunner | None = None
        self._site: web.TCPSite | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._started = threading.Event()

    @property
    def ws_handler(self) -> WebSocketHandler:
        return self._ws_handler

    @property
    def port(self) -> int:
        return self._port

    def set_input_mode(self, mode: str) -> None:
        self._ws_handler.input_mode = mode

    def set_accepting(self, value: bool) -> None:
        self._ws_handler.accepting = value

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._started.wait(timeout=10)

    def _run(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._start_server())
        self._started.set()
        try:
            self._loop.run_forever()
        finally:
            self._loop.run_until_complete(self._stop_server())
            self._loop.close()

    async def _start_server(self) -> None:
        self._app = web.Application()
        self._app.router.add_get("/", self._handle_index)
        self._app.router.add_get("/ws", self._ws_handler.handle)
        self._app.router.add_get("/favicon.ico", self._handle_favicon)

        ssl_ctx = self._tls.create_ssl_context()

        self._runner = web.AppRunner(self._app)
        await self._runner.setup()
        self._site = web.TCPSite(
            self._runner, "0.0.0.0", self._port, ssl_context=ssl_ctx
        )
        await self._site.start()
        self._log(f"HTTPS server listening on port {self._port}")

    async def _stop_server(self) -> None:
        await self._ws_handler.disconnect_all()
        if self._site:
            await self._site.stop()
        if self._runner:
            await self._runner.cleanup()
        self._log("Server stopped")

    async def _handle_index(self, request: web.Request) -> web.Response:
        token = request.query.get("token", "")
        peer = request.remote or "unknown"

        if self._rate_limiter.is_blocked(peer):
            raise web.HTTPTooManyRequests()

        if not self._auth.validate(token):
            self._rate_limiter.record_failure(peer)
            raise web.HTTPForbidden(text="Invalid or missing token")

        self._rate_limiter.record_success(peer)
        index_path = CLIENT_DIR / "index.html"
        if not index_path.exists():
            raise web.HTTPNotFound(text="Client not found")

        return web.FileResponse(index_path)

    async def _handle_favicon(self, request: web.Request) -> web.Response:
        favicon_path = CLIENT_DIR / "favicon.ico"
        if favicon_path.exists():
            return web.FileResponse(favicon_path)
        raise web.HTTPNotFound()

    def stop(self) -> None:
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread:
            self._thread.join(timeout=5)
        self._log("Server thread joined")

    def _log(self, message: str) -> None:
        logger.info(message)
        if self._on_log:
            self._on_log(message)

    async def async_disconnect_all(self, permanent: bool = False) -> None:
        await self._ws_handler.disconnect_all(permanent=permanent)

    def disconnect_all(self, permanent: bool = False) -> None:
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self.async_disconnect_all(permanent=permanent), self._loop
            ).result(timeout=5)
