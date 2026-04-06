import asyncio
import hashlib
import io
import time
from typing import AsyncGenerator

import mss
from PIL import Image


class ScreenCapture:
    def __init__(self, quality: int = 50, max_fps: int = 15, monitor_index: int = 1):
        self._quality = max(1, min(100, quality))
        self._max_fps = max(1, min(30, max_fps))
        self._monitor_index = monitor_index
        self._last_hash: bytes = b""
        self._running = False

    @property
    def quality(self) -> int:
        return self._quality

    @quality.setter
    def quality(self, value: int) -> None:
        self._quality = max(1, min(100, value))

    @property
    def max_fps(self) -> int:
        return self._max_fps

    @max_fps.setter
    def max_fps(self, value: int) -> None:
        self._max_fps = max(1, min(30, value))

    @property
    def monitor_index(self) -> int:
        return self._monitor_index

    @monitor_index.setter
    def monitor_index(self, value: int) -> None:
        count = self.list_monitors_count()
        self._monitor_index = max(1, min(count, value))

    def get_monitor_info(self) -> dict:
        """Return {"left", "top", "width", "height"} for the selected monitor."""
        with mss.mss() as sct:
            idx = min(self._monitor_index, len(sct.monitors) - 1)
            return dict(sct.monitors[idx])

    @staticmethod
    def list_monitors() -> list[dict]:
        """Return info for all real monitors (index 1+)."""
        with mss.mss() as sct:
            return [dict(m) for m in sct.monitors[1:]]

    @staticmethod
    def list_monitors_count() -> int:
        with mss.mss() as sct:
            return len(sct.monitors) - 1

    def capture_frame(self, quality: int | None = None) -> tuple[int, int, bytes] | None:
        """Capture a single frame. Returns (width, height, jpeg_bytes) or None if unchanged."""
        q = quality if quality is not None else self._quality
        with mss.mss() as sct:
            idx = min(self._monitor_index, len(sct.monitors) - 1)
            monitor = sct.monitors[idx]
            raw = sct.grab(monitor)
            frame_hash = hashlib.md5(raw.rgb).digest()
            if frame_hash == self._last_hash:
                return None
            self._last_hash = frame_hash

            width = raw.size.width
            height = raw.size.height
            img = Image.frombytes("RGB", (width, height), raw.rgb)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=q, optimize=False)
            return width, height, buf.getvalue()

    async def stream(self, quality_override: int | None = None) -> AsyncGenerator[tuple[int, int, bytes], None]:
        """Async generator yielding (width, height, jpeg_bytes) when screen changes."""
        self._running = True
        self._last_hash = b""
        loop = asyncio.get_event_loop()
        while self._running:
            interval = 1.0 / self._max_fps
            start = time.monotonic()
            result = await loop.run_in_executor(None, self.capture_frame, quality_override)
            if result is not None:
                yield result
            elapsed = time.monotonic() - start
            sleep_time = max(0.0, interval - elapsed)
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    def stop(self) -> None:
        self._running = False
