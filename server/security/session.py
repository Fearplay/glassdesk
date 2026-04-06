import time
import threading
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ClientSession:
    ip: str
    connected_at: float = field(default_factory=time.time)
    ws: Any = None


class SessionManager:
    def __init__(self, max_clients: int = 2):
        self._max_clients = max_clients
        self._sessions: dict[str, ClientSession] = {}
        self._lock = threading.Lock()

    @property
    def max_clients(self) -> int:
        return self._max_clients

    @max_clients.setter
    def max_clients(self, value: int) -> None:
        self._max_clients = max(1, value)

    def try_connect(self, session_id: str, ip: str, ws: Any = None) -> bool:
        """Register a new client. Returns False if at capacity."""
        with self._lock:
            if len(self._sessions) >= self._max_clients:
                return False
            self._sessions[session_id] = ClientSession(ip=ip, ws=ws)
            return True

    def disconnect(self, session_id: str) -> ClientSession | None:
        with self._lock:
            return self._sessions.pop(session_id, None)

    def disconnect_all(self) -> list[ClientSession]:
        with self._lock:
            sessions = list(self._sessions.values())
            self._sessions.clear()
            return sessions

    def list_sessions(self) -> list[ClientSession]:
        with self._lock:
            return list(self._sessions.values())

    @property
    def count(self) -> int:
        with self._lock:
            return len(self._sessions)
