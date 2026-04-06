import secrets
import threading


class TokenAuth:
    def __init__(self):
        self._lock = threading.Lock()
        self._token: str = self._generate()

    @staticmethod
    def _generate() -> str:
        return secrets.token_urlsafe(32)

    @property
    def token(self) -> str:
        with self._lock:
            return self._token

    def validate(self, token: str) -> bool:
        with self._lock:
            return secrets.compare_digest(self._token, token)

    def regenerate(self) -> str:
        with self._lock:
            self._token = self._generate()
            return self._token
