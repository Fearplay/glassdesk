from pynput.keyboard import Key, Controller

from server.input.validator import ALLOWED_KEYS

_SPECIAL_KEY_MAP: dict[str, Key] = {
    "ctrl": Key.ctrl_l,
    "alt": Key.alt_l,
    "shift": Key.shift_l,
    "meta": Key.cmd,
    "super": Key.cmd,
    "enter": Key.enter,
    "tab": Key.tab,
    "backspace": Key.backspace,
    "delete": Key.delete,
    "escape": Key.esc,
    "up": Key.up,
    "down": Key.down,
    "left": Key.left,
    "right": Key.right,
    "home": Key.home,
    "end": Key.end,
    "pageup": Key.page_up,
    "pagedown": Key.page_down,
    "space": Key.space,
    "insert": Key.insert,
    "printscreen": Key.print_screen,
    **{f"f{i}": getattr(Key, f"f{i}") for i in range(1, 13)},
}


class KeyboardController:
    def __init__(self):
        self._ctrl = Controller()

    @staticmethod
    def _resolve(key_str: str) -> Key | str | None:
        if key_str not in ALLOWED_KEYS:
            return None
        special = _SPECIAL_KEY_MAP.get(key_str)
        if special is not None:
            return special
        if len(key_str) == 1:
            return key_str
        return None

    def press_key(self, key_str: str) -> bool:
        resolved = self._resolve(key_str)
        if resolved is None:
            return False
        self._ctrl.press(resolved)
        self._ctrl.release(resolved)
        return True

    def press_combo(self, keys: list[str]) -> bool:
        resolved = []
        for k in keys:
            r = self._resolve(k)
            if r is None:
                return False
            resolved.append(r)

        for k in resolved:
            self._ctrl.press(k)
        for k in reversed(resolved):
            self._ctrl.release(k)
        return True
