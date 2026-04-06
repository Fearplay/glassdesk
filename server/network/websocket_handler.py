import asyncio
import struct
import time
import uuid
import logging

import aiohttp
from aiohttp import web

from server.capture.screen import ScreenCapture
from server.input.mouse import MouseController
from server.input.keyboard import KeyboardController
from server.input.validator import InputValidator
from server.security.auth import TokenAuth
from server.security.rate_limiter import RateLimiter
from server.security.session import SessionManager

logger = logging.getLogger(__name__)

FRAME_TYPE_SCREEN = 0x01


class WebSocketHandler:
    def __init__(
        self,
        auth: TokenAuth,
        rate_limiter: RateLimiter,
        session_mgr: SessionManager,
        screen: ScreenCapture,
        on_client_connected=None,
        on_client_disconnected=None,
        on_stats_update=None,
        input_mode: str = "full",
    ):
        self._auth = auth
        self._rate_limiter = rate_limiter
        self._session_mgr = session_mgr
        self._screen = screen
        self._mouse = MouseController(screen)
        self._keyboard = KeyboardController()
        self._validator = InputValidator()
        self._on_connected = on_client_connected
        self._on_disconnected = on_client_disconnected
        self._on_stats = on_stats_update
        self._input_mode = input_mode
        self._accepting = True
        self._active_ws: dict[str, web.WebSocketResponse] = {}
        self._frames_sent = 0
        self._bytes_sent = 0
        self._last_stats_time = time.monotonic()

    @property
    def input_mode(self) -> str:
        return self._input_mode

    @input_mode.setter
    def input_mode(self, value: str) -> None:
        self._input_mode = value

    @property
    def accepting(self) -> bool:
        return self._accepting

    @accepting.setter
    def accepting(self, value: bool) -> None:
        self._accepting = value

    async def handle(self, request: web.Request) -> web.WebSocketResponse:
        if not self._accepting:
            raise web.HTTPServiceUnavailable(text="Server is not accepting connections")

        token = request.query.get("token", "")
        peer = request.remote or "unknown"

        if not self._auth.validate(token):
            self._rate_limiter.record_failure(peer)
            logger.warning("WS auth failed from %s", peer)
            raise web.HTTPForbidden()

        if self._rate_limiter.is_blocked(peer):
            logger.warning("WS blocked (rate limit) from %s", peer)
            raise web.HTTPTooManyRequests()

        origin = request.headers.get("Origin", "")
        host = request.host
        if origin and not _origin_matches_host(origin, host):
            logger.warning("WS origin mismatch: %s vs %s", origin, host)
            raise web.HTTPForbidden()

        session_id = uuid.uuid4().hex
        if not self._session_mgr.try_connect(session_id, peer):
            logger.warning("WS max clients reached, rejecting %s", peer)
            raise web.HTTPServiceUnavailable(text="Max clients reached")

        ws = web.WebSocketResponse(max_msg_size=1024)
        await ws.prepare(request)
        self._active_ws[session_id] = ws
        self._rate_limiter.record_success(peer)

        logger.info("Client connected: %s (session %s)", peer, session_id[:8])
        if self._on_connected:
            self._on_connected(peer, session_id)

        stream_task = asyncio.current_task()
        sender = asyncio.ensure_future(self._stream_frames(ws, session_id))

        try:
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    await self._handle_message(msg.data, session_id)
                elif msg.type == aiohttp.WSMsgType.BINARY:
                    await self._handle_message(msg.data, session_id)
                elif msg.type in (aiohttp.WSMsgType.ERROR, aiohttp.WSMsgType.CLOSE):
                    break
        finally:
            sender.cancel()
            try:
                await sender
            except asyncio.CancelledError:
                pass
            self._active_ws.pop(session_id, None)
            self._session_mgr.disconnect(session_id)
            self._validator.remove_client(session_id)
            logger.info("Client disconnected: %s (session %s)", peer, session_id[:8])
            if self._on_disconnected:
                self._on_disconnected(peer, session_id)

        return ws

    async def _stream_frames(self, ws: web.WebSocketResponse, session_id: str) -> None:
        try:
            async for width, height, jpeg_data in self._screen.stream():
                if ws.closed:
                    break
                header = struct.pack(">BII", FRAME_TYPE_SCREEN, width, height)
                frame = header + jpeg_data
                try:
                    await ws.send_bytes(frame)
                    self._frames_sent += 1
                    self._bytes_sent += len(frame)
                    self._emit_stats()
                except (ConnectionResetError, asyncio.CancelledError):
                    break
        except asyncio.CancelledError:
            pass

    async def _handle_message(self, raw: str | bytes, session_id: str) -> None:
        if not self._validator.check_rate(session_id):
            logger.warning("Rate limit exceeded for session %s", session_id[:8])
            return

        msg = InputValidator.validate(raw)
        if msg is None:
            return

        msg_type = msg["type"]

        if msg_type == "ping":
            ws = self._active_ws.get(session_id)
            if ws and not ws.closed:
                await ws.send_json({"type": "pong", "timestamp": time.time()})
            return

        if msg_type == "get_monitors":
            ws = self._active_ws.get(session_id)
            if ws and not ws.closed:
                await ws.send_json(self._monitors_payload())
            return

        if msg_type == "set_monitor":
            idx = msg.get("index", 1)
            self._screen.monitor_index = idx
            payload = {"type": "monitor_changed", "index": self._screen.monitor_index}
            for sid, w in list(self._active_ws.items()):
                if not w.closed:
                    try:
                        await w.send_json(payload)
                    except Exception:
                        pass
            return

        if self._input_mode == "view":
            return

        loop = asyncio.get_event_loop()

        if msg_type == "mouse_move":
            await loop.run_in_executor(None, self._mouse.move, msg["x"], msg["y"])
        elif msg_type == "mouse_click":
            await loop.run_in_executor(
                None, self._mouse.click, msg["x"], msg["y"], msg.get("button", "left")
            )
        elif msg_type == "mouse_down":
            await loop.run_in_executor(
                None, self._mouse.mouse_down, msg["x"], msg["y"], msg.get("button", "left")
            )
        elif msg_type == "mouse_up":
            await loop.run_in_executor(
                None, self._mouse.mouse_up, msg["x"], msg["y"], msg.get("button", "left")
            )
        elif msg_type == "mouse_scroll":
            await loop.run_in_executor(
                None, self._mouse.scroll, msg["x"], msg["y"],
                msg.get("dx", 0), msg.get("dy", 0)
            )
        elif msg_type == "key_press":
            await loop.run_in_executor(None, self._keyboard.press_key, msg["key"])
        elif msg_type == "key_combo":
            await loop.run_in_executor(None, self._keyboard.press_combo, msg["keys"])

    def _emit_stats(self) -> None:
        now = time.monotonic()
        dt = now - self._last_stats_time
        if dt >= 1.0 and self._on_stats:
            fps = self._frames_sent / dt
            bw = self._bytes_sent / dt
            self._on_stats(fps, bw, self._session_mgr.count)
            self._frames_sent = 0
            self._bytes_sent = 0
            self._last_stats_time = now

    def _monitors_payload(self) -> dict:
        mons = self._screen.list_monitors()
        return {
            "type": "monitors",
            "list": [
                {"index": i + 1, "width": m["width"], "height": m["height"]}
                for i, m in enumerate(mons)
            ],
            "active": self._screen.monitor_index,
        }

    async def disconnect_all(self, permanent: bool = False) -> None:
        if permanent:
            self._accepting = False
        for sid, ws in list(self._active_ws.items()):
            if not ws.closed:
                try:
                    await ws.close(code=4001, message=b"Server disconnected")
                except Exception:
                    pass


def _origin_matches_host(origin: str, host: str) -> bool:
    from urllib.parse import urlparse
    parsed = urlparse(origin)
    origin_host = parsed.hostname or ""
    host_part = host.split(":")[0] if ":" in host else host
    return origin_host == host_part
