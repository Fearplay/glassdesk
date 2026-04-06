import json
import time
import threading
from collections import defaultdict
from dataclasses import dataclass, field


ALLOWED_KEYS = {
    *[chr(c) for c in range(ord('a'), ord('z') + 1)],
    *[chr(c) for c in range(ord('A'), ord('Z') + 1)],
    *[str(d) for d in range(10)],
    "ctrl", "alt", "shift", "meta", "super",
    "enter", "tab", "backspace", "delete", "escape",
    "up", "down", "left", "right",
    "home", "end", "pageup", "pagedown",
    "space", "insert", "printscreen",
    *[f"f{i}" for i in range(1, 13)],
    ".", ",", ";", ":", "'", '"', "/", "\\",
    "[", "]", "{", "}", "(", ")",
    "-", "=", "+", "_", "`", "~",
    "!", "@", "#", "$", "%", "^", "&", "*",
}

VALID_TYPES = {
    "mouse_move", "mouse_click", "mouse_down", "mouse_up",
    "mouse_scroll", "key_press", "key_combo", "ping",
    "get_monitors", "set_monitor",
}

VALID_BUTTONS = {"left", "right", "middle"}

MAX_MESSAGE_SIZE = 1024
MAX_MESSAGES_PER_SECOND = 100
MAX_TIMESTAMP_AGE = 5.0


@dataclass
class _ClientRate:
    timestamps: list = field(default_factory=list)


class InputValidator:
    def __init__(self):
        self._rates: dict[str, _ClientRate] = defaultdict(_ClientRate)
        self._lock = threading.Lock()

    def check_rate(self, client_id: str) -> bool:
        """Returns True if the client is within rate limits."""
        with self._lock:
            rec = self._rates[client_id]
            now = time.monotonic()
            rec.timestamps = [t for t in rec.timestamps if now - t < 1.0]
            if len(rec.timestamps) >= MAX_MESSAGES_PER_SECOND:
                return False
            rec.timestamps.append(now)
            return True

    def remove_client(self, client_id: str) -> None:
        with self._lock:
            self._rates.pop(client_id, None)

    @staticmethod
    def validate(raw: bytes | str) -> dict | None:
        """Validate a raw message. Returns parsed dict or None if invalid."""
        if isinstance(raw, bytes):
            if len(raw) > MAX_MESSAGE_SIZE:
                return None
            try:
                raw = raw.decode("utf-8")
            except UnicodeDecodeError:
                return None
        elif len(raw) > MAX_MESSAGE_SIZE:
            return None

        try:
            msg = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            return None

        if not isinstance(msg, dict):
            return None

        msg_type = msg.get("type")
        if msg_type not in VALID_TYPES:
            return None

        if msg_type in ("ping", "get_monitors"):
            return msg

        if msg_type == "set_monitor":
            idx = msg.get("index")
            if not isinstance(idx, int) or idx < 1:
                return None
            return msg

        if msg_type in ("mouse_move", "mouse_click", "mouse_down", "mouse_up", "mouse_scroll"):
            x = msg.get("x")
            y = msg.get("y")
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                return None
            msg["x"] = max(0.0, min(1.0, float(x)))
            msg["y"] = max(0.0, min(1.0, float(y)))

            if msg_type == "mouse_click":
                if msg.get("button") not in VALID_BUTTONS:
                    return None

            if msg_type in ("mouse_down", "mouse_up"):
                if msg.get("button") not in VALID_BUTTONS:
                    return None

            if msg_type == "mouse_scroll":
                dx = msg.get("dx", 0)
                dy = msg.get("dy", 0)
                if not isinstance(dx, (int, float)) or not isinstance(dy, (int, float)):
                    return None
                msg["dx"] = int(dx)
                msg["dy"] = int(dy)

        elif msg_type == "key_press":
            key = msg.get("key")
            if not isinstance(key, str) or key not in ALLOWED_KEYS:
                return None

        elif msg_type == "key_combo":
            keys = msg.get("keys")
            if not isinstance(keys, list) or not keys:
                return None
            for k in keys:
                if not isinstance(k, str) or k not in ALLOWED_KEYS:
                    return None

        return msg
